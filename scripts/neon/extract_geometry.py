#!/usr/bin/env python3
"""Extract, verify, and transform the 2027 Science Olympiad Protein Modeling C
target structure (PDB 3UBE, chain A, author residues 153-252) into the shared
physical manufacturing coordinate system (mm).

Reproducibly verifies:
  - Chain A author residues 153-252 (all 812 heavy atoms) vs optional 3UBE-edited.pdb
  - Chain M sialic-acid analog (all 57 heavy atoms) vs optional 3UBE-edited.pdb
  - Deposited HELIX/SHEET secondary-structure assignments on 153-252 vs optional 3UBE-edited.pdb
  - Continuous rounded-bend (C1 fillet) and interpolating cubic-spline backbone arc lengths
  - Continuous swept-backbone segment-to-segment and filleted-curve clearances at 8-12.5 mm OD

Outputs:
  - data/neon/residues.csv
  - data/neon/coordinate_transform.json
  - data/neon/geometry_metrics.json
  - data/neon/ligand_chain_m.json
  - data/neon/trimer_cysteines.json
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
from typing import Any

import gemmi
import numpy as np
from scipy.interpolate import CubicSpline

SCALE_MM_PER_ANGSTROM = 20.0 / 3.8  # 5.263157894736842 mm/A
NOMINAL_STEP_MM = 20.0
STOCK_LENGTH_MM = 2000.0
START_RES = 153
END_RES = 252
TARGET_CHAIN = "A"

# Rule 3.Part I.d chemical property classification (2027 Div C Rules Manual, p. C48)
AA_INFO: dict[str, tuple[str, str, str]] = {
    "ALA": ("A", "hydrophobic", "yellow"),
    "VAL": ("V", "hydrophobic", "yellow"),
    "ILE": ("I", "hydrophobic", "yellow"),
    "LEU": ("L", "hydrophobic", "yellow"),
    "MET": ("M", "hydrophobic", "yellow"),
    "PHE": ("F", "hydrophobic", "yellow"),
    "TRP": ("W", "hydrophobic", "yellow"),
    "PRO": ("P", "hydrophobic", "yellow"),
    "GLY": ("G", "hydrophobic", "yellow"),
    "SER": ("S", "hydrophilic", "white"),
    "THR": ("T", "hydrophilic", "white"),
    "ASN": ("N", "hydrophilic", "white"),
    "GLN": ("Q", "hydrophilic", "white"),
    "TYR": ("Y", "hydrophilic", "white"),
    "ASP": ("D", "acidic", "red"),
    "GLU": ("E", "acidic", "red"),
    "LYS": ("K", "basic", "blue"),
    "ARG": ("R", "basic", "blue"),
    "HIS": ("H", "basic", "blue"),
    "CYS": ("C", "cysteine", "green"),
}


def extract_secondary_structure(st: gemmi.Structure, chain: str) -> dict[int, tuple[str, str]]:
    """Return author_seq_num -> (ss_code, ss_record_id) from deposited HELIX/SHEET records."""
    ss: dict[int, tuple[str, str]] = {}
    for h_idx, h in enumerate(st.helices, start=1):
        if h.start.chain_name == chain and h.end.chain_name == chain:
            for r in range(h.start.res_id.seqid.num, h.end.res_id.seqid.num + 1):
                ss[r] = ("H", f"HELIX_{h_idx}")
    for s in st.sheets:
        for st_idx, strand in enumerate(s.strands, start=1):
            if strand.start.chain_name == chain and strand.end.chain_name == chain:
                for r in range(strand.start.res_id.seqid.num, strand.end.res_id.seqid.num + 1):
                    if r not in ss:
                        ss[r] = ("E", f"SHEET_{s.name}_{st_idx}")
                    else:
                        code, prev = ss[r]
                        if code == "E" and f"SHEET_{s.name}_{st_idx}" not in prev:
                            ss[r] = ("E", f"{prev};SHEET_{s.name}_{st_idx}")
    return ss


def compute_pca_frame(ca_pdb: np.ndarray, res_nums: list[int]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Build a deterministic right-handed rigid transform from PDB A to physical mm."""
    centroid = ca_pdb.mean(axis=0)
    centered = ca_pdb - centroid
    _, _, vt = np.linalg.svd(centered, full_matrices=False)

    idx_190 = res_nums.index(190)
    idx_220 = res_nums.index(220)

    x_axis = vt[0].copy()
    if float(np.dot(centered[idx_190], x_axis)) < 0:
        x_axis = -x_axis

    y_axis = vt[1].copy()
    if float(np.dot(centered[idx_220], y_axis)) < 0:
        y_axis = -y_axis

    x_axis = x_axis / np.linalg.norm(x_axis)
    y_axis = y_axis - np.dot(y_axis, x_axis) * x_axis
    y_axis = y_axis / np.linalg.norm(y_axis)
    z_axis = np.cross(x_axis, y_axis)
    z_axis = z_axis / np.linalg.norm(z_axis)

    R = np.vstack([x_axis, y_axis, z_axis])
    det_r = float(np.linalg.det(R))
    if abs(det_r - 1.0) > 1e-12:
        raise RuntimeError(f"Rotation matrix determinant is not +1: {det_r}")

    ca_rot_mm = SCALE_MM_PER_ANGSTROM * (centered @ R.T)
    min_corner = ca_rot_mm.min(axis=0)
    t_mm = -min_corner
    b_mm = t_mm - SCALE_MM_PER_ANGSTROM * (R @ centroid)
    return R, centroid, b_mm


def transform_points(pts_pdb: np.ndarray, R: np.ndarray, b_mm: np.ndarray) -> np.ndarray:
    return SCALE_MM_PER_ANGSTROM * (pts_pdb @ R.T) + b_mm


def inverse_transform_points(pts_mm: np.ndarray, R: np.ndarray, b_mm: np.ndarray) -> np.ndarray:
    return ((pts_mm - b_mm) / SCALE_MM_PER_ANGSTROM) @ R


def dihedral_deg(p0: np.ndarray, p1: np.ndarray, p2: np.ndarray, p3: np.ndarray) -> float:
    b0 = -(p1 - p0)
    b1 = p2 - p1
    b2 = p3 - p2
    b1 = b1 / np.linalg.norm(b1)
    v = b0 - np.dot(b0, b1) * b1
    w = b2 - np.dot(b2, b1) * b1
    return math.degrees(math.atan2(np.dot(np.cross(b1, v), w), np.dot(v, w)))


def circumradius(p0: np.ndarray, p1: np.ndarray, p2: np.ndarray) -> float:
    a = float(np.linalg.norm(p1 - p0))
    b = float(np.linalg.norm(p2 - p1))
    c = float(np.linalg.norm(p2 - p0))
    cross_norm = float(np.linalg.norm(np.cross(p1 - p0, p2 - p0)))
    if cross_norm < 1e-9:
        return float("inf")
    return (a * b * c) / (2.0 * cross_norm)


def seg_to_seg_distance(p1: np.ndarray, q1: np.ndarray, p2: np.ndarray, q2: np.ndarray) -> float:
    """Exact minimum Euclidean distance between two 3D line segments [p1,q1] and [p2,q2]."""
    d1 = q1 - p1
    d2 = q2 - p2
    r = p1 - p2
    a = float(np.dot(d1, d1))
    e = float(np.dot(d2, d2))
    f = float(np.dot(d2, r))
    eps = 1e-12
    if a <= eps and e <= eps:
        return float(np.linalg.norm(p1 - p2))
    if a <= eps:
        s = 0.0
        t = float(np.clip(f / e, 0.0, 1.0))
    else:
        c = float(np.dot(d1, r))
        if e <= eps:
            t = 0.0
            s = float(np.clip(-c / a, 0.0, 1.0))
        else:
            b = float(np.dot(d1, d2))
            denom = a * e - b * b
            if denom != 0.0:
                s = float(np.clip((b * f - c * e) / denom, 0.0, 1.0))
            else:
                s = 0.0
            t = (b * s + f) / e
            if t < 0.0:
                t = 0.0
                s = float(np.clip(-c / a, 0.0, 1.0))
            elif t > 1.0:
                t = 1.0
                s = float(np.clip((b - c) / a, 0.0, 1.0))
    c1 = p1 + s * d1
    c2 = p2 + t * d2
    return float(np.linalg.norm(c1 - c2))


def analyze_filleted_backbone(pts: np.ndarray, bend_radius_mm: float, samples_per_arc: int = 8) -> dict[str, Any]:
    """Compute exact C1 circular-arc corner-filleted centerline for a target bend radius."""
    n = len(pts)
    seg_vecs = np.diff(pts, axis=0)
    seg_lens = np.linalg.norm(seg_vecs, axis=1)
    seg_dirs = seg_vecs / seg_lens[:, None]

    # Tangent trim distance at each interior vertex i=1..n-2
    trim = np.zeros(n, dtype=float)
    r_eff = np.zeros(n, dtype=float)
    theta = np.zeros(n, dtype=float)
    vertex_dev = np.zeros(n, dtype=float)
    for i in range(1, n - 1):
        cos_th = float(np.clip(np.dot(seg_dirs[i - 1], seg_dirs[i]), -1.0, 1.0))
        th = math.acos(cos_th)  # exterior turning angle in [0, pi]
        theta[i] = th
        if th < 1e-6:
            continue
        tan_half = math.tan(0.5 * th)
        max_trim = 0.45 * min(seg_lens[i - 1], seg_lens[i])
        t_req = bend_radius_mm * tan_half
        t_use = min(t_req, max_trim)
        r_use = t_use / tan_half
        trim[i] = t_use
        r_eff[i] = r_use
        # Radial distance from sharp CA vertex to midpoint of circular fillet arc
        vertex_dev[i] = r_use * (1.0 / math.cos(0.5 * th) - 1.0)

    # Build sampled C1 curve and exact analytical arc length
    curve_pts = [pts[0]]
    arc_len = 0.0
    for i in range(n - 1):
        p_start = pts[i] + trim[i] * seg_dirs[i]
        p_end = pts[i + 1] - trim[i + 1] * seg_dirs[i]
        straight_len = float(np.linalg.norm(p_end - p_start))
        arc_len += straight_len
        if i == 0:
            curve_pts.append(p_end)
        else:
            curve_pts.append(p_start)
            curve_pts.append(p_end)

        # Add circular fillet arc at vertex i+1
        if i + 1 < n - 1 and theta[i + 1] > 1e-6 and r_eff[i + 1] > 1e-6:
            j = i + 1
            th = theta[j]
            arc_len += r_eff[j] * th
            # Arc center lies along interior angle bisector
            u_in = -seg_dirs[j - 1]
            u_out = seg_dirs[j]
            bis = u_in + u_out
            bis = bis / np.linalg.norm(bis)
            center = pts[j] + (r_eff[j] / math.cos(0.5 * th)) * bis
            p_a = pts[j] - trim[j] * seg_dirs[j - 1]
            p_b = pts[j] + trim[j] * seg_dirs[j]
            va = p_a - center
            vb = p_b - center
            # Orthonormal basis in fillet plane
            e1 = va / np.linalg.norm(va)
            vb_perp = vb - np.dot(vb, e1) * e1
            e2 = vb_perp / np.linalg.norm(vb_perp)
            for k in range(1, samples_per_arc):
                ang = th * (k / samples_per_arc)
                curve_pts.append(center + r_eff[j] * (math.cos(ang) * e1 + math.sin(ang) * e2))

    curve_pts.append(pts[-1])
    curve = np.vstack(curve_pts)
    poly_len = float(seg_lens.sum())
    return {
        "target_bend_radius_mm": bend_radius_mm,
        "effective_radius_min_mm": round(float(r_eff[1:-1].min()), 2),
        "clamped_vertex_count": int(np.sum(r_eff[1:-1] < bend_radius_mm - 1e-4)),
        "continuous_arc_length_mm": round(arc_len, 2),
        "delta_vs_polygonal_chord_mm": round(arc_len - poly_len, 2),
        "delta_vs_1980mm_nominal_mm": round(arc_len - 1980.0, 2),
        "vertex_deviation_rms_mm": round(float(np.sqrt(np.mean(vertex_dev[1:-1] ** 2))), 2),
        "vertex_deviation_max_mm": round(float(vertex_dev.max()), 2),
        "curve_points": curve,
    }


def analyze_interpolating_spline(pts: np.ndarray) -> tuple[dict[str, Any], np.ndarray]:
    """Cubic spline passing strictly through all 100 CA points (upper-bound smooth path length)."""
    seg_lens = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    s_param = np.concatenate([[0.0], np.cumsum(seg_lens)])
    cs = CubicSpline(s_param, pts, bc_type="natural")
    s_dense = np.linspace(0.0, s_param[-1], 4000)
    dense_pts = cs(s_dense)
    spline_len = float(np.sum(np.linalg.norm(np.diff(dense_pts, axis=0), axis=1)))
    poly_len = float(seg_lens.sum())
    return (
        {
            "spline_arc_length_mm": round(spline_len, 2),
            "delta_vs_polygonal_chord_mm": round(spline_len - poly_len, 2),
            "delta_vs_1980mm_nominal_mm": round(spline_len - 1980.0, 2),
            "max_ca_vertex_error_mm": 0.0,
        },
        dense_pts,
    )


def resample_polyline_uniform(curve: np.ndarray, n_samples: int = 1981) -> np.ndarray:
    """Resample a 3D curve to n_samples uniformly spaced in normalized arc length [0, 1]."""
    ds = np.linalg.norm(np.diff(curve, axis=0), axis=1)
    cum = np.concatenate([[0.0], np.cumsum(ds)])
    u_target = np.linspace(0.0, cum[-1], n_samples)
    return np.column_stack([np.interp(u_target, cum, curve[:, k]) for k in range(3)])


def solve_length_matched_curve(
    pts: np.ndarray, filleted_curve: np.ndarray, spline_curve: np.ndarray, target_len_mm: float = 1980.0
) -> tuple[dict[str, Any], np.ndarray]:
    """Solve convex blend alpha in [0, 1] between inscribed R=8mm fillet and cubic spline
    such that continuous arc length equals target_len_mm (1980.00 mm = exact 20 mm residue marks).
    """
    n_u = 1981  # 1.0 mm nominal step along 1980 mm
    f_u = resample_polyline_uniform(filleted_curve, n_u)
    s_u = resample_polyline_uniform(spline_curve, n_u)

    def curve_len(alpha: float) -> tuple[float, np.ndarray]:
        c = (1.0 - alpha) * f_u + alpha * s_u
        L = float(np.sum(np.linalg.norm(np.diff(c, axis=0), axis=1)))
        return L, c

    lo, hi = 0.0, 1.0
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        L_mid, _ = curve_len(mid)
        if L_mid < target_len_mm:
            lo = mid
        else:
            hi = mid
    alpha = 0.5 * (lo + hi)
    L_opt, c_opt = curve_len(alpha)

    # Arc-length coordinate along length-matched curve
    ds = np.linalg.norm(np.diff(c_opt, axis=0), axis=1)
    cum_s = np.concatenate([[0.0], np.cumsum(ds)])

    # Evaluate exact residue-mark alignment: at exact stock tick s_mark = 20*i mm on the rod,
    # how far is the rod centerline from the ideal PDB CA[i] point?
    mark_s = np.array([20.0 * i for i in range(len(pts))], dtype=float)
    rod_at_marks = np.column_stack([np.interp(mark_s, cum_s, c_opt[:, k]) for k in range(3)])
    mark_3d_err = np.linalg.norm(rod_at_marks - pts, axis=1)

    # Also evaluate nearest-point radial deviation from each CA vertex to the continuous curve
    d_mat = np.linalg.norm(pts[:, None, :] - c_opt[None, :, :], axis=-1)
    nearest_idx = np.argmin(d_mat, axis=1)
    radial_dev = d_mat[np.arange(len(pts)), nearest_idx]
    along_s_drift = cum_s[nearest_idx] - mark_s

    return (
        {
            "target_arc_length_mm": target_len_mm,
            "achieved_arc_length_mm": round(L_opt, 3),
            "blend_alpha_between_R8_fillet_and_spline": round(alpha, 4),
            "radial_deviation_from_ca_rms_mm": round(float(np.sqrt(np.mean(radial_dev ** 2))), 2),
            "radial_deviation_from_ca_max_mm": round(float(radial_dev.max()), 2),
            "mark_position_3d_error_rms_mm": round(float(np.sqrt(np.mean(mark_3d_err ** 2))), 2),
            "mark_position_3d_error_max_mm": round(float(mark_3d_err.max()), 2),
            "along_arc_mark_drift_max_abs_mm": round(float(np.max(np.abs(along_s_drift))), 2),
        },
        c_opt,
    )


def min_nonlocal_curve_dist(curve: np.ndarray, min_arc_sep_mm: float = 45.0, step_mm: float = 2.0) -> float:
    ds = np.linalg.norm(np.diff(curve, axis=0), axis=1)
    cum_s = np.concatenate([[0.0], np.cumsum(ds)])
    s_u = np.arange(0.0, cum_s[-1], step_mm)
    u_pts = np.column_stack([np.interp(s_u, cum_s, curve[:, k]) for k in range(3)])
    dmat = np.linalg.norm(u_pts[:, None, :] - u_pts[None, :, :], axis=-1)
    mask = np.abs(s_u[:, None] - s_u[None, :]) >= min_arc_sep_mm
    return float(dmat[mask].min())


def analyze_swept_clearance(
    pts: np.ndarray,
    res_nums: list[int],
    filleted_curve: np.ndarray,
    matched_curve: np.ndarray,
    spline_curve: np.ndarray,
) -> dict[str, Any]:
    """Continuous segment-to-segment and smooth-curve swept tube clearances."""
    n_seg = len(pts) - 1
    seg_pairs_ge3 = []
    seg_pairs_eq2 = []
    for i in range(n_seg):
        for j in range(i + 2, n_seg):
            d = seg_to_seg_distance(pts[i], pts[i + 1], pts[j], pts[j + 1])
            rec = (d, res_nums[i], res_nums[i + 1], res_nums[j], res_nums[j + 1], j - i)
            if j - i >= 3:
                seg_pairs_ge3.append(rec)
            else:
                seg_pairs_eq2.append(rec)
    seg_pairs_ge3.sort(key=lambda x: x[0])
    seg_pairs_eq2.sort(key=lambda x: x[0])

    d_fillet = min_nonlocal_curve_dist(filleted_curve, 45.0, 2.0)
    d_matched = min_nonlocal_curve_dist(matched_curve, 45.0, 2.0)
    d_spline = min_nonlocal_curve_dist(spline_curve, 45.0, 2.0)

    worst3 = seg_pairs_ge3[0]
    worst2 = seg_pairs_eq2[0]
    return {
        "non_adjacent_segments_sep_ge_3": {
            "min_centerline_dist_mm": round(worst3[0], 2),
            "pair": f"seg({worst3[1]}-{worst3[2]}) vs seg({worst3[3]}-{worst3[4]})",
            "seq_sep_segments": worst3[5],
            "surface_gap_at_8mm_od_mm": round(worst3[0] - 8.0, 2),
            "surface_gap_at_10mm_od_mm": round(worst3[0] - 10.0, 2),
            "surface_gap_at_12_5mm_od_mm": round(worst3[0] - 12.5, 2),
            "top_5_closest": [
                {
                    "pair": f"seg({r[1]}-{r[2]}) vs seg({r[3]}-{r[4]})",
                    "centerline_dist_mm": round(r[0], 2),
                    "gap_at_10mm_od_mm": round(r[0] - 10.0, 2),
                    "gap_at_12_5mm_od_mm": round(r[0] - 12.5, 2),
                }
                for r in seg_pairs_ge3[:5]
            ],
        },
        "near_turn_segments_sep_eq_2": {
            "note": "Segments separated by 1 intervening 20 mm residue segment (tight local U-turns/helix turns).",
            "min_centerline_dist_mm": round(worst2[0], 2),
            "pair": f"seg({worst2[1]}-{worst2[2]}) vs seg({worst2[3]}-{worst2[4]})",
            "surface_gap_at_10mm_od_mm": round(worst2[0] - 10.0, 2),
            "surface_gap_at_12_5mm_od_mm": round(worst2[0] - 12.5, 2),
        },
        "filleted_R8mm_continuous_curve_nonlocal_sep_ge_45mm": {
            "min_centerline_dist_mm": round(d_fillet, 2),
            "surface_gap_at_10mm_od_mm": round(d_fillet - 10.0, 2),
            "surface_gap_at_12_5mm_od_mm": round(d_fillet - 12.5, 2),
        },
        "length_matched_1980mm_curve_nonlocal_sep_ge_45mm": {
            "min_centerline_dist_mm": round(d_matched, 2),
            "surface_gap_at_10mm_od_mm": round(d_matched - 10.0, 2),
            "surface_gap_at_12_5mm_od_mm": round(d_matched - 12.5, 2),
        },
        "interpolating_spline_curve_nonlocal_sep_ge_45mm": {
            "min_centerline_dist_mm": round(d_spline, 2),
            "surface_gap_at_10mm_od_mm": round(d_spline - 10.0, 2),
            "surface_gap_at_12_5mm_od_mm": round(d_spline - 12.5, 2),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract 3UBE chain A 153-252 geometric reference.")
    parser.add_argument("--cif", type=Path, default=Path("data/neon/raw/3UBE.cif"))
    parser.add_argument("--edited-pdb", type=Path, default=None, help="Optional local 3UBE-edited.pdb for direct verification")
    parser.add_argument("--out-dir", type=Path, default=Path("data/neon"))
    args = parser.parse_args()

    st = gemmi.read_structure(str(args.cif))
    ss_map = extract_secondary_structure(st, TARGET_CHAIN)

    chain = st[0][TARGET_CHAIN]
    residues: list[dict[str, Any]] = []
    ca_pdb_list: list[np.ndarray] = []

    for res in chain:
        if res.entity_type != gemmi.EntityType.Polymer:
            continue
        num = res.seqid.num
        if START_RES <= num <= END_RES:
            if res.seqid.icode != " ":
                raise RuntimeError(f"Unexpected insertion code at {res.seqid}")
            ca = res.find_atom("CA", "*")
            if ca is None:
                raise RuntimeError(f"Missing CA atom at residue {num}")
            pos = np.array([ca.pos.x, ca.pos.y, ca.pos.z], dtype=float)
            ca_pdb_list.append(pos)
            one_letter, prop_class, prop_color = AA_INFO[res.name]
            ss_code, ss_rec = ss_map.get(num, ("C", "COIL"))
            residues.append(
                {
                    "index_1based": len(residues) + 1,
                    "chain": TARGET_CHAIN,
                    "author_seq_num": num,
                    "label_seq_id": res.label_seq,
                    "res_name": res.name,
                    "aa1": one_letter,
                    "property_class": prop_class,
                    "property_color": prop_color,
                    "ss_code": ss_code,
                    "ss_record": ss_rec,
                    "pdb_x_A": float(pos[0]),
                    "pdb_y_A": float(pos[1]),
                    "pdb_z_A": float(pos[2]),
                }
            )

    if len(residues) != 100:
        raise RuntimeError(f"Expected 100 residues, found {len(residues)}")
    res_nums = [r["author_seq_num"] for r in residues]
    if res_nums != list(range(START_RES, END_RES + 1)):
        raise RuntimeError("Residue numbering is not contiguous 153..252")

    # Full reproducible verification against local 3UBE-edited.pdb (Chain A 153-252, Chain M, and HELIX/SHEET)
    edited_check: dict[str, Any] = {"performed": False}
    if args.edited_pdb and args.edited_pdb.exists():
        st_ed = gemmi.read_structure(str(args.edited_pdb))
        max_ca_diff = 0.0
        max_all_diff = 0.0
        n_chain_a_atoms = 0
        for res_cif in chain:
            if res_cif.entity_type == gemmi.EntityType.Polymer and START_RES <= res_cif.seqid.num <= END_RES:
                res_ed = st_ed[0][TARGET_CHAIN][str(res_cif.seqid)][0]
                assert res_ed.name == res_cif.name
                for a in res_cif:
                    a2 = res_ed.find_atom(a.name, a.altloc)
                    assert a2 is not None
                    d = a.pos.dist(a2.pos)
                    max_all_diff = max(max_all_diff, d)
                    if a.name == "CA":
                        max_ca_diff = max(max_ca_diff, d)
                    n_chain_a_atoms += 1

        # Compare Chain M ligand atoms
        max_lig_diff = 0.0
        n_lig_atoms = 0
        for r_cif, r_ed in zip(st[0]["M"], st_ed[0]["M"]):
            assert r_cif.name == r_ed.name and len(r_cif) == len(r_ed)
            for a1 in r_cif:
                a2 = r_ed.find_atom(a1.name, a1.altloc)
                assert a2 is not None
                max_lig_diff = max(max_lig_diff, a1.pos.dist(a2.pos))
                n_lig_atoms += 1

        # Compare secondary structure codes on Chain A 153-252
        ss_ed = extract_secondary_structure(st_ed, TARGET_CHAIN)
        ss_mismatches = [
            rn for rn in res_nums if ss_map.get(rn, ("C", "COIL"))[0] != ss_ed.get(rn, ("C", "COIL"))[0]
        ]

        # Compare SSBOND inter-chain disulfides involving Chain A 153-252 (CYS 205 & CYS 220)
        def get_disulfides_on_A_fragment(struct: gemmi.Structure) -> list[tuple[str, int, str, int]]:
            out = []
            for conn in struct.connections:
                if conn.type == gemmi.ConnectionType.Disulf:
                    p1, p2 = conn.partner1, conn.partner2
                    pair = sorted([(p1.chain_name, p1.res_id.seqid.num), (p2.chain_name, p2.res_id.seqid.num)])
                    if any(ch == TARGET_CHAIN and START_RES <= rn <= END_RES for ch, rn in pair):
                        out.append((pair[0][0], pair[0][1], pair[1][0], pair[1][1]))
            return sorted(out)

        ssb_cif = get_disulfides_on_A_fragment(st)
        ssb_ed = get_disulfides_on_A_fragment(st_ed)

        edited_check = {
            "performed": True,
            "chain_A_153_252_atom_count": n_chain_a_atoms,
            "max_ca_diff_A": max_ca_diff,
            "max_all_atom_diff_A": max_all_diff,
            "chain_M_ligand_atom_count": n_lig_atoms,
            "chain_M_max_atom_diff_A": max_lig_diff,
            "secondary_structure_mismatch_count": len(ss_mismatches),
            "secondary_structure_exact_match": len(ss_mismatches) == 0,
            "fragment_disulfides_cif": ssb_cif,
            "fragment_disulfides_edited": ssb_ed,
            "fragment_disulfides_exact_match": ssb_cif == ssb_ed,
            "edited_pdb_chains": [c.name for c in st_ed[0]],
            "public_cif_chains": [c.name for c in st[0]],
        }

    ca_pdb = np.vstack(ca_pdb_list)
    R, centroid_pdb, b_mm = compute_pca_frame(ca_pdb, res_nums)
    ca_mm = transform_points(ca_pdb, R, b_mm)

    ca_roundtrip = inverse_transform_points(ca_mm, R, b_mm)
    roundtrip_err_A = float(np.max(np.linalg.norm(ca_roundtrip - ca_pdb, axis=1)))
    assert roundtrip_err_A < 1e-11, f"Roundtrip error too high: {roundtrip_err_A}"

    h_start_idx = res_nums.index(187)
    h_end_idx = res_nums.index(196)
    helix_dihedrals_pdb = [
        dihedral_deg(ca_pdb[i], ca_pdb[i + 1], ca_pdb[i + 2], ca_pdb[i + 3])
        for i in range(h_start_idx, h_end_idx - 2)
    ]
    helix_dihedrals_mm = [
        dihedral_deg(ca_mm[i], ca_mm[i + 1], ca_mm[i + 2], ca_mm[i + 3])
        for i in range(h_start_idx, h_end_idx - 2)
    ]
    assert all(d > 0 for d in helix_dihedrals_mm), f"Helix dihedrals not right-handed: {helix_dihedrals_mm}"

    seg_vecs_A = np.diff(ca_pdb, axis=0)
    seg_lens_A = np.linalg.norm(seg_vecs_A, axis=1)
    seg_lens_mm = seg_lens_A * SCALE_MM_PER_ANGSTROM

    cum_phys_mm = np.concatenate([[0.0], np.cumsum(seg_lens_mm)])
    linear_mark_mm = np.array([10.0 + NOMINAL_STEP_MM * i for i in range(100)], dtype=float)
    cum_material_from_153_mm = linear_mark_mm - 10.0
    cum_drift_mm = cum_phys_mm - cum_material_from_153_mm

    bend_angles_deg = [None] + [
        math.degrees(
            math.acos(
                float(
                    np.clip(
                        np.dot(ca_mm[i] - ca_mm[i - 1], ca_mm[i + 1] - ca_mm[i])
                        / (np.linalg.norm(ca_mm[i] - ca_mm[i - 1]) * np.linalg.norm(ca_mm[i + 1] - ca_mm[i])),
                        -1.0,
                        1.0,
                    )
                )
            )
        )
        for i in range(1, 99)
    ] + [None]

    local_radii_mm = [None] + [circumradius(ca_mm[i - 1], ca_mm[i], ca_mm[i + 1]) for i in range(1, 99)] + [None]

    for i, r in enumerate(residues):
        r["phys_x_mm"] = round(float(ca_mm[i, 0]), 4)
        r["phys_y_mm"] = round(float(ca_mm[i, 1]), 4)
        r["phys_z_mm"] = round(float(ca_mm[i, 2]), 4)
        r["material_mark_mm"] = round(float(linear_mark_mm[i]), 1)
        r["seg_to_next_A"] = round(float(seg_lens_A[i]), 4) if i < 99 else ""
        r["seg_to_next_mm"] = round(float(seg_lens_mm[i]), 4) if i < 99 else ""
        r["cum_chord_mm"] = round(float(cum_phys_mm[i]), 3)
        r["cum_drift_vs_20mm_grid_mm"] = round(float(cum_drift_mm[i]), 3)
        r["turn_angle_deg"] = round(float(bend_angles_deg[i]), 2) if bend_angles_deg[i] is not None else ""
        r["circumradius_mm"] = round(float(local_radii_mm[i]), 2) if local_radii_mm[i] is not None else ""

    # Continuous rounded-bend path length & swept-backbone clearance analyses
    fillet_cases = []
    fillet_R8_curve = None
    for rb in (6.0, 8.0, 10.0, 12.0):
        res_f = analyze_filleted_backbone(ca_mm, rb)
        if abs(rb - 8.0) < 1e-6:
            fillet_R8_curve = res_f["curve_points"]
        fillet_cases.append({k: v for k, v in res_f.items() if k != "curve_points"})
    spline_stats, spline_curve = analyze_interpolating_spline(ca_mm)
    length_matched_stats, matched_curve = solve_length_matched_curve(ca_mm, fillet_R8_curve, spline_curve, 1980.0)
    swept_clearance = analyze_swept_clearance(ca_mm, res_nums, fillet_R8_curve, matched_curve, spline_curve)

    # Closest non-adjacent discrete CA pairs
    non_adj_pairs = []
    for i in range(100):
        for j in range(i + 3, 100):
            d_mm = float(np.linalg.norm(ca_mm[i] - ca_mm[j]))
            non_adj_pairs.append((d_mm, res_nums[i], res_nums[j], residues[i]["res_name"], residues[j]["res_name"]))
    non_adj_pairs.sort(key=lambda x: x[0])

    def dist_res(r1: int, r2: int) -> dict[str, Any]:
        i1, i2 = res_nums.index(r1), res_nums.index(r2)
        d_mm = float(np.linalg.norm(ca_mm[i1] - ca_mm[i2]))
        return {
            "from": f"{residues[i1]['res_name']}{r1}",
            "to": f"{residues[i2]['res_name']}{r2}",
            "distance_A": round(d_mm / SCALE_MM_PER_ANGSTROM, 3),
            "distance_mm": round(d_mm, 2),
        }

    landmarks = [
        dist_res(153, 252),
        dist_res(187, 196),
        dist_res(153, 190),
        dist_res(153, 220),
        dist_res(190, 220),
        dist_res(205, 220),
        dist_res(164, 169),
        dist_res(175, 184),
        dist_res(229, 237),
        dist_res(242, 247),
        dist_res(169, 220),
        dist_res(175, 220),
    ]

    lig_atoms = []
    for res in st[0]["M"]:
        for a in res:
            p_pdb = np.array([a.pos.x, a.pos.y, a.pos.z], dtype=float)
            p_mm = transform_points(p_pdb[None, :], R, b_mm)[0]
            lig_atoms.append(
                {
                    "chain": "M",
                    "seq_num": res.seqid.num,
                    "res_name": res.name,
                    "atom_name": a.name,
                    "element": a.element.name,
                    "pdb_A": [round(float(v), 4) for v in p_pdb],
                    "phys_mm": [round(float(v), 4) for v in p_mm],
                }
            )
    lig_pts_mm = np.array([a["phys_mm"] for a in lig_atoms])
    sia_pts_mm = np.array([a["phys_mm"] for a in lig_atoms if a["res_name"] == "SIA"])

    cys_data = {}
    for target_num in (205, 220):
        r_obj = chain[str(target_num)][0]
        atoms = {}
        for aname in ("CA", "CB", "SG"):
            a = r_obj.find_atom(aname, "*")
            p_pdb = np.array([a.pos.x, a.pos.y, a.pos.z], dtype=float)
            p_mm = transform_points(p_pdb[None, :], R, b_mm)[0]
            atoms[aname] = {
                "pdb_A": [round(float(v), 4) for v in p_pdb],
                "phys_mm": [round(float(v), 4) for v in p_mm],
            }
        cys_data[f"CYS{target_num}"] = atoms

    bb_min = ca_mm.min(axis=0)
    bb_max = ca_mm.max(axis=0)
    bb_ext = bb_max - bb_min
    all_pts_with_lig = np.vstack([ca_mm, lig_pts_mm])
    bb_with_lig_ext = all_pts_with_lig.max(axis=0) - all_pts_with_lig.min(axis=0)

    ss_segments = []
    cur_code = residues[0]["ss_code"]
    seg_start = residues[0]["author_seq_num"]
    for i in range(1, len(residues)):
        if residues[i]["ss_code"] != cur_code:
            ss_segments.append(
                {
                    "ss_code": cur_code,
                    "start_res": seg_start,
                    "end_res": residues[i - 1]["author_seq_num"],
                    "length_residues": residues[i - 1]["author_seq_num"] - seg_start + 1,
                }
            )
            cur_code = residues[i]["ss_code"]
            seg_start = residues[i]["author_seq_num"]
    ss_segments.append(
        {
            "ss_code": cur_code,
            "start_res": seg_start,
            "end_res": residues[-1]["author_seq_num"],
            "length_residues": residues[-1]["author_seq_num"] - seg_start + 1,
        }
    )

    args.out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = args.out_dir / "residues.csv"
    with csv_path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(residues[0].keys()))
        w.writeheader()
        w.writerows(residues)

    transform_doc = {
        "description": "Shared physical coordinate system (mm) for 2027 Science Olympiad Protein Modeling C (PDB 3UBE, chain A, author residues 153-252).",
        "source_structure": str(args.cif),
        "chain": TARGET_CHAIN,
        "author_residue_range": [START_RES, END_RES],
        "residue_count": 100,
        "units_source": "angstrom",
        "units_physical": "millimeter",
        "scale_mm_per_angstrom": SCALE_MM_PER_ANGSTROM,
        "scale_definition": "20.0 mm / 3.8 A",
        "handedness": "right-handed",
        "rotation_determinant": float(np.linalg.det(R)),
        "orthogonality_error_frobenius": float(np.linalg.norm(R.T @ R - np.eye(3))),
        "roundtrip_max_error_A": roundtrip_err_A,
        "axis_definitions": {
            "X_plus": "1st PCA axis of CA(153-252), oriented toward residue 190 (190-helix / sialic acid binding pocket end)",
            "Y_plus": "2nd PCA axis of CA(153-252), oriented toward residue 220 (220-loop apex)",
            "Z_plus": "X_plus cross Y_plus (strictly right-handed; preserves alpha-helix chirality)",
            "origin": "Shifted so minimum CA coordinate in physical mm is (0.0, 0.0, 0.0)",
        },
        "forward_equation": "p_mm = scale_mm_per_angstrom * (R @ p_pdb_A) + b_mm",
        "inverse_equation": "p_pdb_A = (1 / scale_mm_per_angstrom) * (R.T @ (p_mm - b_mm))",
        "pdb_centroid_A": [float(v) for v in centroid_pdb],
        "rotation_matrix_R": [[float(x) for x in row] for row in R],
        "translation_b_mm": [float(v) for v in b_mm],
    }
    (args.out_dir / "coordinate_transform.json").write_text(json.dumps(transform_doc, indent=2) + "\n")

    valid_turns = [(bend_angles_deg[i], res_nums[i], residues[i]["res_name"], local_radii_mm[i]) for i in range(1, 99)]
    tightest_turns = sorted(valid_turns, key=lambda x: x[3])[:12]

    metrics_doc = {
        "edited_pdb_comparison": edited_check,
        "numbering_reconciliation": {
            "author_153_res_name": residues[0]["res_name"],
            "author_153_label_seq_id": residues[0]["label_seq_id"],
            "author_154_res_name": residues[1]["res_name"],
            "author_154_label_seq_id": residues[1]["label_seq_id"],
            "author_252_res_name": residues[-1]["res_name"],
            "author_252_label_seq_id": residues[-1]["label_seq_id"],
        },
        "ca_bounding_box_mm": {
            "min": [round(float(v), 3) for v in bb_min],
            "max": [round(float(v), 3) for v in bb_max],
            "extents_xyz": [round(float(v), 3) for v in bb_ext],
            "extents_with_12_5mm_backbone_od_xyz": [round(float(v + 12.5), 2) for v in bb_ext],
            "extents_with_chain_M_ligand_xyz": [round(float(v), 2) for v in bb_with_lig_ext],
            "rule_500mm_cube_margin_mm": [round(float(500.0 - (v + 12.5)), 2) for v in bb_ext],
        },
        "segment_length_stats": {
            "count": int(len(seg_lens_A)),
            "min_A": round(float(seg_lens_A.min()), 4),
            "max_A": round(float(seg_lens_A.max()), 4),
            "mean_A": round(float(seg_lens_A.mean()), 4),
            "std_A": round(float(seg_lens_A.std()), 4),
            "min_mm": round(float(seg_lens_mm.min()), 3),
            "max_mm": round(float(seg_lens_mm.max()), 3),
            "mean_mm": round(float(seg_lens_mm.mean()), 3),
            "std_mm": round(float(seg_lens_mm.std()), 3),
            "total_ca_chord_length_mm": round(float(seg_lens_mm.sum()), 3),
            "nominal_center_to_center_length_mm": 1980.0,
            "total_chord_minus_nominal_mm": round(float(seg_lens_mm.sum() - 1980.0), 3),
            "max_abs_cumulative_drift_mm": round(float(np.max(np.abs(cum_drift_mm))), 3),
            "min_cumulative_drift_mm": round(float(cum_drift_mm.min()), 3),
            "max_cumulative_drift_mm": round(float(cum_drift_mm.max()), 3),
            "nominal_stock_length_mm": STOCK_LENGTH_MM,
            "end_allowances_mm": [10.0, 10.0],
        },
        "continuous_rounded_backbone_analysis": {
            "corner_filleted_C1_cases": fillet_cases,
            "length_matched_1980mm_smooth_curve": length_matched_stats,
            "interpolating_cubic_spline": spline_stats,
        },
        "swept_backbone_clearance": swept_clearance,
        "helix_187_196_chirality_check": {
            "ca_dihedrals_pdb_deg": [round(d, 2) for d in helix_dihedrals_pdb],
            "ca_dihedrals_phys_mm_deg": [round(d, 2) for d in helix_dihedrals_mm],
            "handedness": "right-handed (all CA-CA-CA-CA dihedrals positive)",
        },
        "secondary_structure_segments": ss_segments,
        "secondary_structure_counts": {
            "H_alpha_helix": sum(1 for r in residues if r["ss_code"] == "H"),
            "E_beta_strand": sum(1 for r in residues if r["ss_code"] == "E"),
            "C_loop_or_coil": sum(1 for r in residues if r["ss_code"] == "C"),
        },
        "tightest_local_turns": [
            {
                "residue": f"{nm}{rn}",
                "author_seq_num": rn,
                "turn_angle_deg": round(ang, 2),
                "circumradius_mm": round(rad, 2),
            }
            for ang, rn, nm, rad in tightest_turns
        ],
        "closest_non_adjacent_ca_pairs_mm": [
            {
                "res_i": f"{nm1}{r1}",
                "res_j": f"{nm2}{r2}",
                "seq_sep": r2 - r1,
                "centerline_dist_mm": round(d, 2),
                "clearance_at_10mm_od_mm": round(d - 10.0, 2),
                "clearance_at_12_5mm_od_mm": round(d - 12.5, 2),
            }
            for d, r1, r2, nm1, nm2 in non_adj_pairs[:15]
        ],
        "geometric_landmarks": landmarks,
        "ligand_chain_M_summary": {
            "residues": ["GAL1", "NAG2", "GAL3", "SIA4"],
            "total_heavy_atoms": len(lig_atoms),
            "all_atoms_bbox_extents_mm": [round(float(v), 2) for v in (lig_pts_mm.max(axis=0) - lig_pts_mm.min(axis=0))],
            "sia4_only_bbox_extents_mm": [round(float(v), 2) for v in (sia_pts_mm.max(axis=0) - sia_pts_mm.min(axis=0))],
            "min_dist_to_ca_mm": round(
                float(np.min(np.linalg.norm(ca_mm[:, None, :] - lig_pts_mm[None, :, :], axis=-1))), 2
            ),
        },
    }
    (args.out_dir / "geometry_metrics.json").write_text(json.dumps(metrics_doc, indent=2) + "\n")
    (args.out_dir / "ligand_chain_m.json").write_text(json.dumps(lig_atoms, indent=2) + "\n")
    (args.out_dir / "trimer_cysteines.json").write_text(json.dumps(cys_data, indent=2) + "\n")

    print("Numbering reconciliation:", metrics_doc["numbering_reconciliation"])
    print("Edited PDB check:", edited_check)
    print("Filleted C1 lengths:", [(c["target_bend_radius_mm"], c["continuous_arc_length_mm"], c["delta_vs_1980mm_nominal_mm"], c["vertex_deviation_rms_mm"]) for c in fillet_cases])
    print("Length-matched 1980mm curve:", length_matched_stats)
    print("Interpolating spline:", spline_stats)
    print("Swept clearance (sep>=3):", swept_clearance["non_adjacent_segments_sep_ge_3"]["min_centerline_dist_mm"], swept_clearance["non_adjacent_segments_sep_ge_3"]["pair"])
    print("Swept clearance (sep==2):", swept_clearance["near_turn_segments_sep_eq_2"]["min_centerline_dist_mm"], swept_clearance["near_turn_segments_sep_eq_2"]["pair"])
    print("Swept clearance (R8 / 1980mm / spline):",
          swept_clearance["filleted_R8mm_continuous_curve_nonlocal_sep_ge_45mm"]["min_centerline_dist_mm"],
          swept_clearance["length_matched_1980mm_curve_nonlocal_sep_ge_45mm"]["min_centerline_dist_mm"],
          swept_clearance["interpolating_spline_curve_nonlocal_sep_ge_45mm"]["min_centerline_dist_mm"])


if __name__ == "__main__":
    main()
