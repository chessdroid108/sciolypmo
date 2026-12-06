#!/usr/bin/env python3
"""Extract, verify, and transform the 2027 Science Olympiad Protein Modeling C
target structure (PDB 3UBE, chain A, author residues 153-252) into the shared
physical manufacturing coordinate system (mm).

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

SCALE_MM_PER_ANGSTROM = 20.0 / 3.8  # 5.263157894736842 mm/A
NOMINAL_STEP_MM = 20.0
STOCK_LENGTH_MM = 2000.0
START_RES = 153
END_RES = 252
TARGET_CHAIN = "A"

# Rule 3.Part I.d chemical property classification (2027 Div C Rules Manual, p. C48)
AA_INFO: dict[str, tuple[str, str, str]] = {
    # 3-letter: (1-letter, property_class, rule_color)
    "ALA": ("A", "hydrophobic", "yellow"),
    "VAL": ("V", "hydrophobic", "yellow"),
    "ILE": ("I", "hydrophobic", "yellow"),
    "LEU": ("L", "hydrophobic", "yellow"),
    "MET": ("M", "hydrophobic", "yellow"),
    "PHE": ("F", "hydrophobic", "yellow"),
    "TRP": ("W", "hydrophobic", "yellow"),
    "PRO": ("P", "hydrophobic", "yellow"),
    "GLY": ("G", "hydrophobic", "yellow"),  # Note: Glycine often classed hydrophobic/neutral; flagged in spec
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
                    # Preserve earlier sheet tag if shared by sheet G and H (e.g. 175-184)
                    if r not in ss:
                        ss[r] = ("E", f"SHEET_{s.name}_{st_idx}")
                    else:
                        code, prev = ss[r]
                        if code == "E" and f"SHEET_{s.name}_{st_idx}" not in prev:
                            ss[r] = ("E", f"{prev};SHEET_{s.name}_{st_idx}")
    return ss


def compute_pca_frame(ca_pdb: np.ndarray, res_nums: list[int]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Build a deterministic right-handed rigid transform from PDB Å to physical mm.

    +X: 1st principal axis oriented toward residue 190 (190-helix / sialic acid pocket).
    +Y: 2nd principal axis oriented toward residue 220 (220-loop).
    +Z: X x Y (det(R) = +1, preserves chirality / right-handed alpha helix).
    Origin in mm: shifted so physical bounding box minimum is (0, 0, 0).
    """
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

    # Re-orthogonalize and enforce strict right-handedness
    x_axis = x_axis / np.linalg.norm(x_axis)
    y_axis = y_axis - np.dot(y_axis, x_axis) * x_axis
    y_axis = y_axis / np.linalg.norm(y_axis)
    z_axis = np.cross(x_axis, y_axis)
    z_axis = z_axis / np.linalg.norm(z_axis)

    R = np.vstack([x_axis, y_axis, z_axis])  # rows are new basis vectors in PDB coords
    det_r = float(np.linalg.det(R))
    if abs(det_r - 1.0) > 1e-12:
        raise RuntimeError(f"Rotation matrix determinant is not +1: {det_r}")

    ca_rot_mm = SCALE_MM_PER_ANGSTROM * (centered @ R.T)
    min_corner = ca_rot_mm.min(axis=0)
    t_mm = -min_corner  # translation after scaling & rotating centered coords
    # Combined affine offset: p_mm = s * (R @ p_pdb) + b_mm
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
    x = np.dot(v, w)
    y = np.dot(np.cross(b1, v), w)
    return math.degrees(math.atan2(y, x))


def circumradius(p0: np.ndarray, p1: np.ndarray, p2: np.ndarray) -> float:
    a = float(np.linalg.norm(p1 - p0))
    b = float(np.linalg.norm(p2 - p1))
    c = float(np.linalg.norm(p2 - p0))
    cross_norm = float(np.linalg.norm(np.cross(p1 - p0, p2 - p0)))
    if cross_norm < 1e-9:
        return float("inf")
    return (a * b * c) / (2.0 * cross_norm)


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

    # Optional direct check against local 3UBE-edited.pdb
    edited_check: dict[str, Any] = {"performed": False}
    if args.edited_pdb and args.edited_pdb.exists():
        st_ed = gemmi.read_structure(str(args.edited_pdb))
        max_ca_diff = 0.0
        max_all_diff = 0.0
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
        edited_check = {
            "performed": True,
            "max_ca_diff_A": max_ca_diff,
            "max_all_atom_diff_A": max_all_diff,
        }

    ca_pdb = np.vstack(ca_pdb_list)
    R, centroid_pdb, b_mm = compute_pca_frame(ca_pdb, res_nums)
    ca_mm = transform_points(ca_pdb, R, b_mm)

    # Verify invertibility & handedness
    ca_roundtrip = inverse_transform_points(ca_mm, R, b_mm)
    roundtrip_err_A = float(np.max(np.linalg.norm(ca_roundtrip - ca_pdb, axis=1)))
    assert roundtrip_err_A < 1e-11, f"Roundtrip error too high: {roundtrip_err_A}"

    # Verify right-handed alpha helix (187-196) signed CA-CA-CA-CA dihedrals (+40 to +70 deg for right-handed alpha helix)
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

    # Segment lengths, cumulative arc lengths, bend angles, circumradii
    seg_vecs_A = np.diff(ca_pdb, axis=0)
    seg_lens_A = np.linalg.norm(seg_vecs_A, axis=1)
    seg_lens_mm = seg_lens_A * SCALE_MM_PER_ANGSTROM

    cum_phys_mm = np.concatenate([[0.0], np.cumsum(seg_lens_mm)])
    linear_mark_mm = np.array([10.0 + NOMINAL_STEP_MM * i for i in range(100)], dtype=float)
    # Material distance from first CA center (10 mm mark)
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

    # Closest non-adjacent C-alpha pairs (|i-j| >= 3)
    non_adj_pairs = []
    for i in range(100):
        for j in range(i + 3, 100):
            d_mm = float(np.linalg.norm(ca_mm[i] - ca_mm[j]))
            non_adj_pairs.append((d_mm, res_nums[i], res_nums[j], residues[i]["res_name"], residues[j]["res_name"]))
    non_adj_pairs.sort(key=lambda x: x[0])

    # Key geometric landmarks (purely geometric / sponsor-referenced)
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
        dist_res(153, 252),  # N-terminus to C-terminus
        dist_res(187, 196),  # 190-helix length (CA187 to CA196)
        dist_res(153, 190),  # N-terminus to 190-helix center
        dist_res(153, 220),  # N-terminus to Cys220 / 220-loop
        dist_res(190, 220),  # 190-helix to 220-loop (binding pocket width)
        dist_res(205, 220),  # Cys205 to Cys220 (trimer disulfide sites on monomer A)
        dist_res(164, 169),  # Strand J1 length
        dist_res(175, 184),  # Long beta strand G3/H3 length
        dist_res(229, 237),  # Beta strand H4 length
        dist_res(242, 247),  # Beta strand J2 length
        dist_res(169, 220),  # Beta turn end to 220-loop apex
        dist_res(175, 220),  # Long-axis span across fold
    ]

    # Extract Chain M oligosaccharide (sialic acid analog LSTc) in physical mm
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

    # Extract CYS 205 and CYS 220 sidechain heavy atoms (CA, CB, SG) in physical mm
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

    # Bounding boxes
    bb_min = ca_mm.min(axis=0)
    bb_max = ca_mm.max(axis=0)
    bb_ext = bb_max - bb_min

    all_pts_with_lig = np.vstack([ca_mm, lig_pts_mm])
    bb_with_lig_ext = all_pts_with_lig.max(axis=0) - all_pts_with_lig.min(axis=0)

    # Secondary structure segments summary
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

    # Write outputs
    args.out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = args.out_dir / "residues.csv"
    fieldnames = list(residues[0].keys())
    with csv_path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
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
        "helix_187_196_chirality_check": {
            "ca_dihedrals_pdb_deg": [round(d, 2) for d in helix_dihedrals_pdb],
            "ca_dihedrals_phys_mm_deg": [round(d, 2) for d in helix_dihedrals_mm],
            "handedness": "right-handed (all CA-CA-CA-CA dihedrals positive, ~+45 to +55 deg)",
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

    print(f"Wrote {csv_path}, coordinate_transform.json, geometry_metrics.json, ligand_chain_m.json, trimer_cysteines.json")
    print("CA bounding box (mm):", metrics_doc["ca_bounding_box_mm"]["extents_xyz"])
    print("Segment stats (mm):", metrics_doc["segment_length_stats"])
    print("Closest non-adjacent CA pair (mm):", metrics_doc["closest_non_adjacent_ca_pairs_mm"][0])
    print("Tightest turn circumradius (mm):", metrics_doc["tightest_local_turns"][0])


if __name__ == "__main__":
    main()
