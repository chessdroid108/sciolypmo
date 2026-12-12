#!/usr/bin/env python3
"""Package existing approved CAD STLs and reference inspection data into a single
offline-ready JS data bundle (production/VIEWER/scene_data.js) for the interactive
Three.js assembly & inspection viewer.

Strictly READ-ONLY on all existing production CAD files, scientific data, and manifests.
Zero modifications to exports/neon/ or any CAD geometry.
"""

from __future__ import annotations

import base64
import csv
import importlib.util
import json
import math
import zlib
from pathlib import Path
from typing import Any

import numpy as np
import trimesh


DATA_DIR = Path("data/neon")
EXPORT_DIR = Path("exports/neon")
INSP_DIR = Path("production/INSPECTION")
VIEWER_DIR = Path("production/VIEWER")

Z_LIFT_MM = 15.0
BASE_THICK_MM = 7.0
PEG_DEPTH_MM = 6.5


def normalize(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-9 else np.array([1.0, 0.0, 0.0])


def basis_from_xz(ex: np.ndarray, ez: np.ndarray) -> np.ndarray:
    """Right-handed 3x3 rotation matrix [ex, ey, ez] with ez exact and ex orthogonalized."""
    z = normalize(ez)
    x_proj = ex - float(np.dot(ex, z)) * z
    if float(np.linalg.norm(x_proj)) < 1e-6:
        fallback = np.array([1.0, 0.0, 0.0]) if abs(z[0]) < 0.8 else np.array([0.0, 1.0, 0.0])
        x_proj = fallback - float(np.dot(fallback, z)) * z
    x = normalize(x_proj)
    y = normalize(np.cross(z, x))
    return np.column_stack([x, y, z])


def basis_from_xy(ex: np.ndarray, ey_hint: np.ndarray) -> np.ndarray:
    """Right-handed 3x3 rotation matrix [ex, ey, ez] with ex exact and ey orthogonalized."""
    x = normalize(ex)
    y_proj = ey_hint - float(np.dot(ey_hint, x)) * x
    if float(np.linalg.norm(y_proj)) < 1e-6:
        fallback = np.array([0.0, 1.0, 0.0]) if abs(x[1]) < 0.8 else np.array([0.0, 0.0, 1.0])
        y_proj = fallback - float(np.dot(fallback, x)) * x
    y = normalize(y_proj)
    z = normalize(np.cross(x, y))
    return np.column_stack([x, y, z])


def basis_from_z(ez: np.ndarray) -> np.ndarray:
    z = normalize(ez)
    hint = np.array([1.0, 0.0, 0.0]) if abs(z[0]) < 0.85 else np.array([0.0, 1.0, 0.0])
    return basis_from_xz(hint, z)


def make_mat4(R: np.ndarray, t: np.ndarray) -> list[float]:
    """Column-major 16-element matrix (Three.js Matrix4.fromArray convention)."""
    M = np.eye(4, dtype=float)
    M[:3, :3] = R
    M[:3, 3] = t
    # Three.js Matrix4.fromArray expects column-major order
    return [round(float(x), 6) for x in M.T.ravel()]


def encode_mesh(stl_path: Path, pre_transform: np.ndarray | None = None) -> dict[str, Any]:
    """Load an existing STL mesh (read-only) and pack indexed Float32 positions + Uint32 indices
    as compact base64 for zero-CORS offline file:// loading in Three.js.
    """
    mesh = trimesh.load(str(stl_path), force="mesh")
    verts = np.asarray(mesh.vertices, dtype=np.float64)
    if pre_transform is not None:
        verts_h = np.hstack([verts, np.ones((len(verts), 1))])
        verts = (verts_h @ pre_transform.T)[:, :3]
    verts_f32 = np.asarray(verts, dtype=np.float32)
    faces_u32 = np.asarray(mesh.faces, dtype=np.uint32)

    return {
        "source": str(stl_path),
        "vertexCount": int(len(verts_f32)),
        "faceCount": int(len(faces_u32)),
        "bounds": [
            [round(float(v), 2) for v in verts_f32.min(axis=0)],
            [round(float(v), 2) for v in verts_f32.max(axis=0)],
        ],
        "positionsB64": base64.b64encode(verts_f32.tobytes()).decode("ascii"),
        "indicesB64": base64.b64encode(faces_u32.tobytes()).decode("ascii"),
    }


def compute_f05_world_transform(
    lig_atoms: list[dict[str, Any]],
    ca_pts: np.ndarray,
    res_nums: list[int],
) -> np.ndarray:
    """Recover the EXACT rigid 4x4 transform mapping model_F05_sialic_acid_chainM_full.stl
    (which was PCA-flattened for FDM printing in build_model_additions.py) back into the
    exact assembled PDB world frame (+Z_LIFT_MM), without modifying any CAD file.
    """
    spec = importlib.util.spec_from_file_location("build_model_additions", Path("cad/neon/build_model_additions.py"))
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)

    # Reconstruct the identical unrotated world manifold vertices to obtain exact mean, R_print, and min_bound
    pts_A = np.array([a["pdb_A"] for a in lig_atoms])
    pts_mm = np.array([a["phys_mm"] for a in lig_atoms])
    n = len(lig_atoms)
    bonds = []
    for i in range(n):
        for j in range(i + 1, n):
            d_A = float(np.linalg.norm(pts_A[i] - pts_A[j]))
            if 0.8 < d_A < 1.85:
                bonds.append((i, j))

    atom_r = 2.2
    bond_r = 1.45
    m_parts = [mod.make_sphere_manifold(pts_mm[i], atom_r, subdivisions=2) for i in range(n)]
    for i, j in bonds:
        m_parts.append(mod.make_cylinder_manifold(pts_mm[i], pts_mm[j], bond_r, sections=16))

    for candidate_range in (range(188, 196), range(222, 229)):
        best = None
        for rn in candidate_range:
            idx_ca = res_nums.index(rn)
            dists = np.linalg.norm(pts_mm - ca_pts[idx_ca], axis=1)
            k_min = int(np.argmin(dists))
            d_min = float(dists[k_min])
            if best is None or d_min < best[0]:
                best = (d_min, rn, k_min, ca_pts[idx_ca], pts_mm[k_min])
        d_min, _rn, _k_min, p_ca, p_atom = best
        u = (p_ca - p_atom) / d_min
        p_peg_tip = p_ca - u * 7.5
        if float(np.linalg.norm(p_peg_tip - p_atom)) > 4.0:
            m_parts.append(mod.make_cylinder_manifold(p_atom, p_peg_tip, 1.45, sections=6))

    import manifold3d
    union_m = manifold3d.Manifold.batch_boolean(m_parts, manifold3d.OpType.Add)
    tm_world = mod.manifold_to_trimesh(union_m)

    mean_w = tm_world.vertices.mean(axis=0)
    centered = tm_world.vertices - mean_w
    _, _, vt = np.linalg.svd(centered, full_matrices=False)
    R_print = vt.copy()
    if np.linalg.det(R_print) < 0:
        R_print[2] *= -1.0
    rot_verts = centered @ R_print.T
    bmin = rot_verts.min(axis=0)

    # Forward print transform was: v_print = (v_world - mean_w) @ R_print.T - bmin
    # Exact inverse back to lifted world frame: v_world_lifted = (v_print + bmin) @ R_print + mean_w + [0,0,Z_LIFT]
    T = np.eye(4, dtype=float)
    T[:3, :3] = R_print.T
    T[:3, 3] = (bmin @ R_print) + mean_w + np.array([0.0, 0.0, Z_LIFT_MM])

    # Verify accuracy against the actual saved STL file on disk!
    stl_disk = trimesh.load(str(EXPORT_DIR / "model_additions/model_F05_sialic_acid_chainM_full.stl"), force="mesh")
    v_disk = np.asarray(stl_disk.vertices)
    v_back = (v_disk @ T[:3, :3].T) + T[:3, 3]
    err = float(np.max(np.abs(v_back.min(axis=0) - (tm_world.vertices.min(axis=0) + np.array([0, 0, Z_LIFT_MM])))))
    assert err < 0.05, f"F05 inverse transform mismatch: {err:.4f} mm"
    return T


def main() -> None:
    jm = json.loads((DATA_DIR / "jig_design_metrics.json").read_text())
    ff = json.loads((DATA_DIR / "jig_full_fixture_verification.json").read_text())
    mm = json.loads((DATA_DIR / "model_additions_metrics.json").read_text())
    dev_rep = json.loads((DATA_DIR / "dev_consolidated_slicer_report.json").read_text())
    cys_data = json.loads((DATA_DIR / "trimer_cysteines.json").read_text())
    lig_atoms = json.loads((DATA_DIR / "ligand_chain_m.json").read_text())

    od = float(jm["configured_backbone_od_mm"])  # 11.8
    od_tag = jm["od_tag"]  # OD11p8mm
    clip_bore = float(mm.get("clip_actual_bore_mm", 10.80))
    clip_r_out = clip_bore / 2.0 + 2.2  # 7.60 mm

    rows = list(csv.DictReader((DATA_DIR / "residues.csv").open()))
    res_nums = [int(r["author_seq_num"]) for r in rows]
    ca_pts = np.array([[float(r["phys_x_mm"]), float(r["phys_y_mm"]), float(r["phys_z_mm"])] for r in rows])
    ca_lifted = ca_pts + np.array([0.0, 0.0, Z_LIFT_MM])
    centroid = ca_lifted.mean(axis=0)

    marking_rows = list(csv.DictReader((INSP_DIR / "marking_table.csv").open()))
    landmark_rows = list(csv.DictReader((INSP_DIR / "landmark_checks.csv").open()))

    blocking_ids = {
        b["tower_id"] for b in ff["direct_vertical_lift_all_20_installed"]["blocking_towers_at_configured_od"]
    }
    tower_clr_by_id = {t["tower_id"]: t for t in ff["per_tower_full_fixture_clearance"]}

    # -------------------------------------------------------------------------
    # 1. Encode all real approved CAD STLs (READ-ONLY from exports/neon/)
    # -------------------------------------------------------------------------
    meshes: dict[str, Any] = {}
    meshes["base_left"] = encode_mesh(EXPORT_DIR / "aid_folding_jig/aid_jig_base_left.stl")
    meshes["base_right"] = encode_mesh(EXPORT_DIR / "aid_folding_jig/aid_jig_base_right.stl")
    meshes["helix_mandrel"] = encode_mesh(EXPORT_DIR / f"aid_folding_jig/aid_helix_mandrel_187_196_{od_tag}.stl")

    for s in jm["stations"]:
        tid = f"T{s['id']:02d}"
        t_stl = EXPORT_DIR / f"aid_folding_jig/towers/aid_jig_tower_{tid}_R{s['residue']}_{od_tag}.stl"
        meshes[f"tower_{tid}"] = encode_mesh(t_stl)

    meshes["f02_ncap"] = encode_mesh(EXPORT_DIR / f"model_additions/model_F02_endcap_N_blue_{od_tag}.stl")
    meshes["f03_ccap"] = encode_mesh(EXPORT_DIR / f"model_additions/model_F03_endcap_C_red_{od_tag}.stl")
    meshes["f04_clip"] = encode_mesh(EXPORT_DIR / f"model_additions/model_F04_ca_property_clip_{od_tag}.stl")

    # Pre-transform F05 back into exact crystallographic world frame (+Z_LIFT)
    T_f05_world = compute_f05_world_transform(lig_atoms, ca_pts, res_nums)
    meshes["f05_chainm"] = encode_mesh(
        EXPORT_DIR / "model_additions/model_F05_sialic_acid_chainM_full.stl",
        pre_transform=T_f05_world,
    )
    meshes["f06_cys205"] = encode_mesh(EXPORT_DIR / "model_additions/model_F06_cys205_sidechain_peg.stl")
    meshes["f06_cys220"] = encode_mesh(EXPORT_DIR / "model_additions/model_F06_cys220_sidechain_peg.stl")
    meshes["f07_190helix"] = encode_mesh(EXPORT_DIR / f"model_additions/model_F07_tag_190_helix_{od_tag}.stl")
    meshes["f07_220loop"] = encode_mesh(EXPORT_DIR / f"model_additions/model_F07_tag_220_loop_{od_tag}.stl")

    # -------------------------------------------------------------------------
    # 2. Compute exact world transforms & explode vectors for every component
    # -------------------------------------------------------------------------
    parts: list[dict[str, Any]] = []

    # Baseboards (Temporary Construction Aids — NEVER IMPOUND)
    parts.append({
        "id": "aid_base_left",
        "code": "BASE-L",
        "name": "Open-Truss Baseboard Left",
        "meshKey": "base_left",
        "kind": "aid",
        "layer": "jig_base",
        "plate": "A04 (Already Printed)",
        "material": "Gray PLA",
        "colorHex": "#64748b",
        "residue": None,
        "markMm": None,
        "matrix": make_mat4(np.eye(3), np.array([0.0, 0.0, -BASE_THICK_MM])),
        "explode": {"jig": [-22.0, 0.0, -18.0], "all": [-18.0, 0.0, -14.0]},
        "labelPos": [56.0, 8.0, 2.0],
        "notes": "X = -4..116 mm with dovetail tenons. Join flat to BASE-R before inserting Stage-1 towers. NEVER impound.",
    })
    parts.append({
        "id": "aid_base_right",
        "code": "BASE-R",
        "name": "Open-Truss Baseboard Right",
        "meshKey": "base_right",
        "kind": "aid",
        "layer": "jig_base",
        "plate": "A05 (Already Printed)",
        "material": "Gray PLA",
        "colorHex": "#6e7f96",
        "residue": None,
        "markMm": None,
        "matrix": make_mat4(np.eye(3), np.array([0.0, 0.0, -BASE_THICK_MM])),
        "explode": {"jig": [22.0, 0.0, -18.0], "all": [18.0, 0.0, -14.0]},
        "labelPos": [178.0, 8.0, 2.0],
        "notes": "X = 116..238 mm with dovetail mortises. Open through-sockets allow downward tower pull-out. NEVER impound.",
    })

    # 20 Removable Open-Saddle Towers (Stage-1 Lower vs Stage-2 Upper)
    for s in jm["stations"]:
        tid = f"T{s['id']:02d}"
        rn = int(s["residue"])
        is_lower = s["layer"] == "lower"
        is_pulldown = tid in blocking_ids
        clr_info = tower_clr_by_id[tid]
        parts.append({
            "id": f"aid_tower_{tid}",
            "code": f"{tid}:R{rn}",
            "name": f"Tower {tid} — {s['res_name']} {rn} ({int(s['stock_mark_mm'])} mm)",
            "meshKey": f"tower_{tid}",
            "kind": "aid",
            "layer": "jig_lower" if is_lower else "jig_upper",
            "stage": "Stage 1 — Lower" if is_lower else "Stage 2 — Upper",
            "pulldownFirst": is_pulldown,
            "plate": f"P1 REQUIRED (B01, {od_tag})",
            "material": "Gray PLA (12.15 mm U-saddle)",
            "colorHex": "#3b82f6" if is_lower else "#f97316",
            "residue": rn,
            "markMm": float(s["stock_mark_mm"]),
            "matrix": make_mat4(np.eye(3), np.array([float(s["x"]), float(s["y"]), -PEG_DEPTH_MM])),
            "explode": {
                "jig": [0.0, 0.0, -38.0 if is_pulldown else -12.0],
                "all": [0.0, 0.0, -32.0 if is_pulldown else -10.0],
            },
            "labelPos": [float(s["x"]), float(s["y"]), float(s["z_lifted"]) + 9.0],
            "notes": (
                f"Keyed square peg enforces unique azimuth ({s['azimuth_deg']} deg). "
                f"Center stock mark {int(s['stock_mark_mm'])} mm in the 1.2 mm saddle V-notch. "
                f"Full-fixture gap @ 11.8 mm OD: +{clr_info['full_fixture_gap_at_configured_od_mm']} mm. "
                + ("PULL DOWN FIRST through open baseboard socket before +Z model lift!" if is_pulldown else "Clear during +Z lift after pulling the 5 flagged towers.")
            ),
        })

    # 190-Helix Winding Mandrel (positioned directly along THR 187 -> GLN 196 helix axis!)
    i187, i196 = res_nums.index(187), res_nums.index(196)
    hel_pts = ca_lifted[i187 : i196 + 1]
    u_hel = normalize(ca_lifted[i196] - ca_lifted[i187])
    hel_mid = hel_pts.mean(axis=0)
    R_hel = basis_from_z(u_hel)
    # Mandrel helical ridge runs z = 10..77 (center z = 43.5)
    t_hel = hel_mid - R_hel @ np.array([0.0, 0.0, 43.5])
    parts.append({
        "id": "aid_helix_mandrel",
        "code": "MANDREL",
        "name": "Right-Handed 190-Helix Mandrel (THR 187–GLN 196)",
        "meshKey": "helix_mandrel",
        "kind": "aid",
        "layer": "jig_mandrel",
        "plate": f"P1 REQUIRED (B02, {od_tag})",
        "material": "Gray PLA (r_core = 6.78 mm, 0.98 springback)",
        "colorHex": "#a855f7",
        "residue": 191,
        "markMm": 690.0,
        "matrix": make_mat4(R_hel, t_hel),
        "explode": {
            "jig": [round(float(-u_hel[k] * 55.0), 2) for k in range(3)],
            "all": [round(float(-u_hel[k] * 48.0), 2) for k in range(3)],
        },
        "labelPos": [round(float(v), 2) for v in (hel_mid + u_hel * 44.0)],
        "notes": "Pre-wind right-handed from 690 mm (THR 187) to 870 mm (GLN 196, ~2.33 turns), then slide/unscrew straight out along the helix axis. NEVER impound.",
    })

    # F02 Blue N-Terminus Endcap (TRP 153)
    t_n = normalize(ca_lifted[1] - ca_lifted[0])
    R_n = basis_from_z(t_n)
    # Open sleeve extends z=4.5..19.5; put sleeve covering 0..10 mm tip (ca_lifted[0] is at 10 mm)
    pos_n = ca_lifted[0] - t_n * 17.5
    parts.append({
        "id": "model_f02_ncap",
        "code": "F02 N-CAP",
        "name": "F02 Blue N-Terminus Endcap (TRP 153)",
        "meshKey": "f02_ncap",
        "kind": "model",
        "layer": "model_endcaps",
        "interface": "endcaps",
        "plate": f"P3 REQUIRED (B03, {od_tag})",
        "material": "Blue PLA (12.20 mm bore / 11.50 mm gentle ribs)",
        "colorHex": "#2563eb",
        "residue": 153,
        "markMm": 10.0,
        "matrix": make_mat4(R_n, pos_n),
        "explode": {
            "endcaps": [round(float(-t_n[k] * 28.0), 2) for k in range(3)],
            "all": [round(float(-t_n[k] * 24.0), 2) for k in range(3)],
        },
        "labelPos": [round(float(v), 2) for v in (pos_n - t_n * 6.0)],
        "notes": "Submitted model addition (R3 Q4). Push firmly onto 0–10 mm N-terminal end (TRP 153) with anti-peel flare. Add 1/2 turn of gray silicone tape if end is ~11.3 mm.",
    })

    # F03 Red C-Terminus Endcap (VAL 252)
    t_c = normalize(ca_lifted[98] - ca_lifted[99])
    R_c = basis_from_z(t_c)
    pos_c = ca_lifted[99] - t_c * 17.5
    parts.append({
        "id": "model_f03_ccap",
        "code": "F03 C-CAP",
        "name": "F03 Red C-Terminus Endcap (VAL 252)",
        "meshKey": "f03_ccap",
        "kind": "model",
        "layer": "model_endcaps",
        "interface": "endcaps",
        "plate": f"P3 REQUIRED (B04, {od_tag})",
        "material": "Red PLA (12.20 mm bore / 11.50 mm gentle ribs)",
        "colorHex": "#dc2626",
        "residue": 252,
        "markMm": 1990.0,
        "matrix": make_mat4(R_c, pos_c),
        "explode": {
            "endcaps": [round(float(-t_c[k] * 28.0), 2) for k in range(3)],
            "all": [round(float(-t_c[k] * 24.0), 2) for k in range(3)],
        },
        "labelPos": [round(float(v), 2) for v in (pos_c - t_c * 6.0)],
        "notes": "Submitted model addition (R3 Q4). Push firmly onto 1990–2000 mm C-terminal end (VAL 252). Zero glue required.",
    })

    # F05 Sialic Acid Sugar (Chain M) + 2x Gray PETG F04 Clips (SER 193 & GLY 228)
    lig_pts_lifted = np.array([a["phys_mm"] for a in lig_atoms]) + np.array([0.0, 0.0, Z_LIFT_MM])
    lig_centroid = lig_pts_lifted.mean(axis=0)
    anchor_normals = []
    for anchor in mm["F05_chainM_full"]["anchors"]:
        rn = int(anchor["backbone_residue"])
        idx = res_nums.index(rn)
        p_ca = ca_lifted[idx]
        res_atom_tag = anchor["ligand_atom"]  # e.g. GAL1:C1 or SIA4:O9
        r_tag, a_name = res_atom_tag.split(":")
        match_atom = next(
            a for a in lig_atoms if f"{a['res_name']}{a['seq_num']}" == r_tag and a["atom_name"] == a_name
        )
        p_atom = np.array(match_atom["phys_mm"]) + np.array([0.0, 0.0, Z_LIFT_MM])

        e_z = normalize(ca_lifted[min(99, idx + 1)] - ca_lifted[max(0, idx - 1)])
        R_clip = basis_from_xz(p_atom - p_ca, e_z)
        e_x = R_clip[:, 0]
        anchor_normals.append(e_x)
        t_clip = p_ca - 2.75 * R_clip[:, 2]
        mark_mm = float(rows[idx]["material_mark_mm"])
        parts.append({
            "id": f"model_f04_clip_R{rn}",
            "code": f"F04 CLIP R{rn}",
            "name": f"F04 Gray PETG Clip — {rows[idx]['res_name']} {rn} ({int(mark_mm)} mm)",
            "meshKey": "f04_clip",
            "kind": "model",
            "layer": "model_f05",
            "interface": "f05",
            "plate": f"P4 REQUIRED (B05, {od_tag})",
            "material": "Gray PETG (10.80 mm chamfered bore; 10.50 mm backups on plate)",
            "colorHex": "#6b7280",
            "residue": rn,
            "markMm": mark_mm,
            "matrix": make_mat4(R_clip, t_clip),
            "explode": {
                "f05": [round(float(e_x[k] * 16.0), 2) for k in range(3)],
                "all": [round(float(e_x[k] * 14.0), 2) for k in range(3)],
            },
            "labelPos": [round(float(v), 2) for v in (p_ca + e_x * 13.0)],
            "notes": f"3.25 mm hex socket accepts F05 integral strut ({res_atom_tag}). Engage F05 strut into loose PETG clip first, then snap onto {rows[idx]['res_name']} {rn} ({int(mark_mm)} mm).",
        })

    f05_dir = normalize(np.mean(anchor_normals, axis=0) + 0.35 * normalize(lig_centroid - centroid))
    parts.append({
        "id": "model_f05_sialic_acid",
        "code": "F05 CHAIN M",
        "name": "F05 Sialic Acid Sugar (3UBE Chain M, 4-Sugar)",
        "meshKey": "f05_chainm",
        "kind": "model",
        "layer": "model_f05",
        "interface": "f05",
        "plate": "P2 REQUIRED (A06, Tree Auto Supports)",
        "material": "Green PLA (or White PLA + green paint marker)",
        "colorHex": "#16a34a",
        "residue": 193,
        "markMm": 810.0,
        "matrix": make_mat4(np.eye(3), np.zeros(3)),
        "explode": {
            "f05": [round(float(f05_dir[k] * 40.0), 2) for k in range(3)],
            "all": [round(float(f05_dir[k] * 34.0), 2) for k in range(3)],
        },
        "labelPos": [round(float(v), 2) for v in (lig_centroid + np.array([0.0, 0.0, 14.0]))],
        "notes": "Submitted model addition (57 atoms, 60 bonds, 2 integral hex struts engaging SER 193 & GLY 228 PETG clips). Clear gap ~15 mm around backbone; optionally snip ~1 mm off strut tips for 11.8 mm OD.",
    })

    # F06 Trimer Cysteines (CYS 205 & CYS 220) + 2x Green PETG F04 C-alpha Collars
    for cname, rn, mkey in (("CYS205", 205, "f06_cys205"), ("CYS220", 220, "f06_cys220")):
        idx = res_nums.index(rn)
        p_ca = ca_lifted[idx]
        p_cb = np.array(cys_data[cname]["CB"]["phys_mm"]) + np.array([0.0, 0.0, Z_LIFT_MM])
        p_sg = np.array(cys_data[cname]["SG"]["phys_mm"]) + np.array([0.0, 0.0, Z_LIFT_MM])
        mark_mm = float(rows[idx]["material_mark_mm"])

        e_z = normalize(ca_lifted[min(99, idx + 1)] - ca_lifted[max(0, idx - 1)])
        R_col = basis_from_xz(p_cb - p_ca, e_z)
        e_x = R_col[:, 0]
        t_col = p_ca - 2.75 * R_col[:, 2]

        parts.append({
            "id": f"model_f04_collar_CYS{rn}",
            "code": f"F04 CYS{rn}",
            "name": f"F04 Green PETG C-alpha Collar — CYS {rn} ({int(mark_mm)} mm)",
            "meshKey": "f04_clip",
            "kind": "model",
            "layer": "model_f06",
            "interface": "f06",
            "plate": f"P4 REQUIRED (B06, {od_tag})",
            "material": "Green PETG (or Gray PETG + green marker — PETG required for grip)",
            "colorHex": "#10b981",
            "residue": rn,
            "markMm": mark_mm,
            "matrix": make_mat4(R_col, t_col),
            "explode": {
                "f06": [round(float(e_x[k] * 14.0), 2) for k in range(3)],
                "all": [round(float(e_x[k] * 12.0), 2) for k in range(3)],
            },
            "labelPos": [round(float(v), 2) for v in (p_ca + e_x * 11.0 + np.array([0.0, 0.0, 7.0]))],
            "notes": f"Green C-alpha chemical-property collar (R2 3.Part I.d) at CYS {rn} ({int(mark_mm)} mm). 3.25 mm hex socket receives F06 {cname} sidechain peg.",
        })

        # Peg local frame: hex plug X=-5.5..+2.0, collar stop shoulder X=0.5, axis center Z=1.75, CA->CB along +X, CB->SG in +XY
        R_peg = basis_from_xy(e_x, p_sg - p_cb)
        # Seat shoulder (local x=0.5, y=0, z=1.75) right at socket outer face (p_ca + (clip_r_out + 5.9)*e_x)
        socket_face = p_ca + (clip_r_out + 5.9) * e_x
        t_peg = socket_face - R_peg @ np.array([0.5, 0.0, 1.75])
        parts.append({
            "id": f"model_f06_cys{rn}",
            "code": f"F06 CYS{rn}",
            "name": f"F06 Cysteine Sidechain Peg — CYS {rn}",
            "meshKey": mkey,
            "kind": "model",
            "layer": "model_f06",
            "interface": "f06",
            "plate": "P3 REQUIRED (A07, White PLA + Yellow SG Tip)",
            "material": "White PLA (+ yellow permanent marker on domed SG sulfur bead)",
            "colorHex": "#facc15",
            "residue": rn,
            "markMm": mark_mm,
            "matrix": make_mat4(R_peg, t_peg),
            "explode": {
                "f06": [round(float(e_x[k] * 34.0), 2) for k in range(3)],
                "all": [round(float(e_x[k] * 28.0), 2) for k in range(3)],
            },
            "labelPos": [round(float(v), 2) for v in (socket_face + e_x * 17.0)],
            "notes": f"3.0 mm hex root plugs firmly into green F04 collar at CYS {rn} (no glue on backbone; optional tiny CA drop inside hex socket only). Coat domed SG tip yellow.",
        })

    # F07 Structural Landmark Clip Tags (190-HELIX @ ASP 190, 220-LOOP @ LYS 222)
    for tag_id, code, title, rn, mkey in (
        ("model_f07_190helix", "F07 190-HELIX", "F07 Landmark Tag — 190-HELIX", 190, "f07_190helix"),
        ("model_f07_220loop", "F07 220-LOOP", "F07 Landmark Tag — 220-LOOP", 222, "f07_220loop"),
    ):
        idx = res_nums.index(rn)
        p_ca = ca_lifted[idx]
        mark_mm = float(rows[idx]["material_mark_mm"])
        e_z = normalize(ca_lifted[min(99, idx + 1)] - ca_lifted[max(0, idx - 1)])
        outward = p_ca - centroid
        R_tag = basis_from_xz(outward, e_z)
        e_x = R_tag[:, 0]
        t_tag = p_ca - 3.0 * R_tag[:, 2]
        parts.append({
            "id": tag_id,
            "code": code,
            "name": f"{title} ({rows[idx]['res_name']} {rn}, {int(mark_mm)} mm)",
            "meshKey": mkey,
            "kind": "model",
            "layer": "model_f07",
            "interface": "f07",
            "plate": f"P4 REQUIRED (B07, {od_tag})",
            "material": "Black PETG (or Gray PETG + black/white paint marker on raised letters)",
            "colorHex": "#1e293b",
            "residue": rn,
            "markMm": mark_mm,
            "matrix": make_mat4(R_tag, t_tag),
            "explode": {
                "f07": [round(float(e_x[k] * 22.0), 2) for k in range(3)],
                "all": [round(float(e_x[k] * 18.0), 2) for k in range(3)],
            },
            "labelPos": [round(float(v), 2) for v in (p_ca + e_x * 26.0)],
            "notes": f"Embossed clip tag printed in PETG for anti-rotation grip. Snap near {rows[idx]['res_name']} {rn} ({int(mark_mm)} mm) angled outward for judge legibility.",
        })

    # -------------------------------------------------------------------------
    # 3. Backbone reference trace + 12 Caliper Landmark vectors
    # -------------------------------------------------------------------------
    station_by_res = {int(s["residue"]): f"T{s['id']:02d}" for s in jm["stations"]}
    backbone_residues = []
    for r, pt in zip(rows, ca_lifted):
        rn = int(r["author_seq_num"])
        backbone_residues.append({
            "seq": rn,
            "res": r["res_name"],
            "aa1": r["aa1"],
            "markMm": float(r["material_mark_mm"]),
            "ss": r["ss_code"],
            "prop": r["property_class"],
            "tower": station_by_res.get(rn),
            "pos": [round(float(pt[0]), 2), round(float(pt[1]), 2), round(float(pt[2]), 2)],
        })

    def res_pos(code_str: str) -> list[float]:
        rn = int("".join(ch for ch in code_str if ch.isdigit()))
        idx = res_nums.index(rn)
        p = ca_lifted[idx]
        return [round(float(p[0]), 2), round(float(p[1]), 2), round(float(p[2]), 2)]

    landmarks = []
    for idx_l, row in enumerate(landmark_rows, start=1):
        landmarks.append({
            "id": f"LM{idx_l:02d}",
            "from": row["from"],
            "to": row["to"],
            "targetMm": float(row["target_CA_mm"]),
            "tolMm": float(row["accept_pm_mm"]),
            "notes": row["notes"],
            "p1": res_pos(row["from"]),
            "p2": res_pos(row["to"]),
            "primaryGauge": idx_l in (1, 2, 5, 6),
        })

    # Station summary table for Inspection tab
    station_table = [
        {
            "tower": f"T{s['id']:02d}",
            "residue": int(s["residue"]),
            "resName": s["res_name"],
            "markMm": int(s["stock_mark_mm"]),
            "stage": "Stage 1 (Lower)" if s["layer"] == "lower" else "Stage 2 (Upper)",
            "pulldownFirst": f"T{s['id']:02d}" in blocking_ids,
            "zMm": round(float(s["z_lifted"]), 1),
        }
        for s in jm["stations"]
    ]

    # Integrated concise assembly steps & persistent checklist (directly mirroring production/ASSEMBLY.md)
    assembly_steps = [
        {
            "step": 1,
            "title": "Cut & Mark 2000 mm Gray Backbone (~15 min)",
            "action": "backbone",
            "summary": "Cut aluminum+silicone+gray-tape rod to 2000.0 +/- 1.0 mm. Label 0 mm end 'N'. Mark all 100 residue centers (10..1990 mm) with A03 comb; circle the 20 jig station marks.",
            "checks": [
                {"id": "s1_cut", "text": "Cut stock to 2000.0 +/- 1.0 mm; verify OD 7.5-12.5 mm everywhere"},
                {"id": "s1_mark", "text": "Mark all 100 C-alpha ticks (10-1990 mm) and circle 20 station ticks"},
            ],
        },
        {
            "step": 2,
            "title": "Pre-Wind Right-Handed 190-Helix (~10 min)",
            "action": "mandrel",
            "summary": "Hold 690 mm (THR 187) at B02 mandrel base; wind right-handed (~2.33 turns) to 870 mm (GLN 196). Negligible springback (0.98 mandrel). Slide mandrel straight out and check with H190 65.9 gauge.",
            "checks": [
                {"id": "s2_wind", "text": "Wind right-handed 190-Helix (690-870 mm) on B02 mandrel & verify chirality"},
                {"id": "s2_gauge", "text": "Verify THR 187 <-> GLN 196 = 65.9 +/- 5.0 mm (H190 gauge)"},
            ],
        },
        {
            "step": 3,
            "title": "Stage 1 — Lower-Layer Towers (10 Blue Towers)",
            "action": "stage1",
            "summary": "Join BASE-L (A04) + BASE-R (A05) flat. Insert ONLY the 10 lower towers (T05, T07-T13, T19-T20). Seat helix exit and lower beta strands into 12.15 mm U-saddles with circled marks centered in V-notches.",
            "checks": [
                {"id": "s3_base", "text": "Join BASE-L + BASE-R dovetails flat; plug in 10 Stage-1 lower towers"},
                {"id": "s3_fold1", "text": "Seat lower strands (187, 198-220, 244-248) centered on saddle V-notches"},
            ],
        },
        {
            "step": 4,
            "title": "Stage 2 — Upper-Layer Towers (10 Orange Towers)",
            "action": "stage2",
            "summary": "Insert the 10 upper towers (T01-T04, T06, T14-T18). Fold upper beta sheet, tight 220-Loop apex (T14: VAL 223 @ 1410 mm, smooth ARG 224 bend), and both terminal tails. Caliper-check bent apex <= 12.5 mm.",
            "checks": [
                {"id": "s4_fold2", "text": "Install 10 Stage-2 upper towers & seat upper sheet + 220-loop apex"},
                {"id": "s4_caliper", "text": "Confirm tightest bends (ARG 224, 190-Helix) stay <= 12.5 mm OD"},
            ],
        },
        {
            "step": 5,
            "title": "Pull-Down Extraction & 1:1 Inspection (~20 min)",
            "action": "extract",
            "summary": "Pull 5 flagged towers (T01, T03, T07, T09, T15) straight DOWNWARD through open baseboard sockets first, then lift model straight UP (+Z). Set ALL aid_ tools aside! Check 1:1 paper templates & 12 caliper landmarks.",
            "checks": [
                {"id": "s5_pull", "text": "Pull T01, T03, T07, T09, T15 downward -> lift model +Z; remove ALL aids"},
                {"id": "s5_tpl", "text": "Verify fold on 1:1 paper templates (XY/XZ/YZ) & 4 Go/No-Go gauges"},
            ],
        },
        {
            "step": 6,
            "title": "Install F02-F07 Model Hardware & Pre-Impound QA",
            "action": "attachments",
            "summary": "Push F02 Blue N-Cap & F03 Red C-Cap (1/2-turn tape shim if ~11.3 mm). Snap PETG F04 clips for F05 Chain M (SER 193 & GLY 228), Green PETG collars + F06 CYS 205/220 pegs, and PETG F07 tags. Shake/360-deg test.",
            "checks": [
                {"id": "s6_caps", "text": "Install F02 Blue N-Cap (TRP 153) & F03 Red C-Cap (VAL 252) — zero glue"},
                {"id": "s6_f05", "text": "Mount F05 Chain M via Gray PETG clips at SER 193 & GLY 228 (~15 mm gap)"},
                {"id": "s6_f06", "text": "Mount Green PETG collars + F06 CYS 205 & CYS 220 pegs (yellow SG tips)"},
                {"id": "s6_f07", "text": "Snap PETG F07 tags (190-HELIX @ 190, 220-LOOP @ 222); highlight letters"},
                {"id": "s6_qa", "text": "360-deg unsupported handling test, <= 50 cm box, ZERO aids, 8.5x5.5 legend"},
            ],
        },
    ]

    payload = {
        "meta": {
            "title": "3UBE Chain A (153–252) Assembly & Inspection Viewer",
            "subtitle": "2027 Protein Modeling C · StuySO National-Level Package · Calibrated OD 11.8 mm",
            "backboneOdMm": od,
            "odTag": od_tag,
            "zLiftMm": Z_LIFT_MM,
            "centroid": [round(float(v), 2) for v in centroid],
            "pulldownTowers": sorted(blocking_ids),
            "fullFixtureMinGapMm": ff["min_full_fixture_gap_at_configured_od_mm"],
            "reqPrintHours": dev_rep["required_consolidated_project"]["total_hours"],
            "reqPrintGrams": dev_rep["required_consolidated_project"]["total_filament_g"],
        },
        "meshes": meshes,
        "parts": parts,
        "backbone": {
            "radiusMm": od / 2.0,
            "residues": backbone_residues,
        },
        "landmarks": landmarks,
        "stations": station_table,
        "assemblySteps": assembly_steps,
    }

    VIEWER_DIR.mkdir(parents=True, exist_ok=True)
    out_js = VIEWER_DIR / "scene_data.js"
    # Compact single-line JSON assigned to window.SCIOLY_VIEWER_DATA (works over file:// AND HTTP!)
    js_str = "window.SCIOLY_VIEWER_DATA = " + json.dumps(payload, separators=(",", ":")) + ";\n"
    out_js.write_text(js_str, encoding="utf-8")
    size_mb = out_js.stat().st_size / (1024.0 * 1024.0)
    print(f"Wrote {out_js} ({size_mb:.2f} MB) — {len(meshes)} unique CAD meshes, {len(parts)} selectable components, {len(landmarks)} landmarks.")


if __name__ == "__main__":
    main()
