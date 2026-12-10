#!/usr/bin/env python3
"""Parametric CAD generator for Neon's submitted-model display additions
(prefix: model_ — strictly distinct from aid_ construction tools).

Implements the approved post-review manifest:
  - F02: Blue N-terminus endcap (TRP 153)
  - F03: Red C-terminus endcap (VAL 252)
  - F04: Generic C-alpha chemical-property snap collars (with 3.25 mm hex socket; PETG or PLA)
  - F05: Approved Sialic Acid Sugar (3UBE Chain M: full GAL1-NAG2-GAL3-SIA4 & SIA4-only option)
  - F06: Approved Trimer Cysteines (CYS 205 & CYS 220 sidechain pegs, 100% single-shell watertight)
  - F07: Approved Structural Landmark Clip Tags ('190-HELIX' & '220-LOOP')
  - F08-F10: NOT generated (strictly retained as placeholders pending student review).
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
from typing import Any

import build123d as bd
import manifold3d
import numpy as np
import trimesh


DATA_DIR = Path("data/neon")
EXPORT_DIR = Path("exports/neon/model_additions")


def add_fused_text(text: str, x: float, y: float, z_top: float, font_size: float, raise_h: float = 0.8) -> None:
    sink = 0.35
    with bd.Locations((x, y, z_top - sink)):
        with bd.BuildSketch() as sk:
            bd.Text(text, font_size=font_size)
        bd.extrude(sk.sketch, amount=sink + raise_h)


def make_cylinder_manifold(p0: np.ndarray, p1: np.ndarray, radius: float, sections: int = 18) -> manifold3d.Manifold:
    v = p1 - p0
    L = float(np.linalg.norm(v))
    if L < 1e-6:
        return make_sphere_manifold(p0, radius)
    # Slight 0.25 mm overlap at ends guarantees clean manifold boolean fusion
    cyl = trimesh.creation.cylinder(radius=radius, height=L + 0.5, sections=sections)
    u = v / L
    z = np.array([0.0, 0.0, 1.0])
    axis = np.cross(z, u)
    an = np.linalg.norm(axis)
    if an > 1e-8:
        ang = math.acos(float(np.clip(np.dot(z, u), -1.0, 1.0)))
        cyl.apply_transform(trimesh.transformations.rotation_matrix(ang, axis / an))
    elif np.dot(z, u) < 0:
        cyl.apply_transform(trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0]))
    cyl.apply_translation(0.5 * (p0 + p1))
    return manifold3d.Manifold(
        manifold3d.Mesh(np.asarray(cyl.vertices, dtype=np.float32), np.asarray(cyl.faces, dtype=np.uint32))
    )


def make_sphere_manifold(center: np.ndarray, radius: float, subdivisions: int = 2) -> manifold3d.Manifold:
    sp = trimesh.creation.icosphere(subdivisions=subdivisions, radius=radius)
    sp.apply_translation(center)
    return manifold3d.Manifold(
        manifold3d.Mesh(np.asarray(sp.vertices, dtype=np.float32), np.asarray(sp.faces, dtype=np.uint32))
    )


def manifold_to_trimesh(m: manifold3d.Manifold) -> trimesh.Trimesh:
    mm = m.to_mesh()
    return trimesh.Trimesh(
        vertices=np.asarray(mm.vert_properties)[:, :3],
        faces=np.asarray(mm.tri_verts),
        process=True,
    )


def build_endcap(backbone_od: float, label: str, clearance: float = 0.40) -> bd.Part:
    """Slip-on domed terminal endcap with 3 gentle internal grip ribs and an anti-peel
    chamfered entry cone for silicone-taped stock (zero adhesive).
    """
    r_in = (backbone_od + clearance) / 2.0
    wall = 2.2
    r_out = r_in + wall
    sleeve_h = 15.0
    dome_h = 4.5
    total_h = sleeve_h + dome_h

    with bd.BuildPart() as p:
        bd.Cylinder(radius=r_out, height=total_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        bd.chamfer(p.edges().filter_by(bd.GeomType.CIRCLE).sort_by(bd.Axis.Z)[0], length=2.2)
        with bd.Locations((0.0, 0.0, dome_h)):
            bd.Cylinder(radius=r_in, height=sleeve_h + 1.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
        # Gentle 0.35 mm radial grip ribs (inscribed dia = d_in - 0.70 mm) stop 2.5 mm below mouth
        for k in range(3):
            ang = math.radians(120.0 * k)
            rx = r_in * math.cos(ang)
            ry = r_in * math.sin(ang)
            with bd.Locations((rx, ry, dome_h + 1.2)):
                bd.Cylinder(radius=0.35, height=sleeve_h - 3.7, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        # Smooth 1.8 mm internal entry flare cone at open mouth so self-fusing silicone tape never peels
        with bd.Locations((0.0, 0.0, total_h - 1.8)):
            bd.Cone(
                bottom_radius=r_in,
                top_radius=r_in + 1.15,
                height=1.9,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                mode=bd.Mode.SUBTRACT,
            )
        with bd.Locations((0.0, 0.0, -0.1)):
            with bd.BuildSketch() as sk:
                bd.Text(label, font_size=6.5)
            bd.extrude(sk.sketch, amount=0.7, mode=bd.Mode.SUBTRACT)
    return p.part


def _subtract_chamfered_snap_mouth(d_in: float, r_out: float, height: float) -> None:
    """Subtract open C-clip throat plus a flared 45-deg anti-scratch entry funnel on the -X jaw tips.
    Eliminates sharp 90-deg inner corners that scratch soft silicone tape during snap-on.
    """
    r_in = d_in / 2.0
    mouth_w = d_in * 0.80
    # 1. Straight throat slot
    with bd.Locations((-(r_out * 0.85), 0.0, -1.0)):
        bd.Box(r_out * 1.4, mouth_w, height + 2.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
    # 2. Flared V-funnel lead-in bevel across outer jaw wall (smooth ramp from throat to outer edge)
    x_inner = -(r_in * 0.62)
    x_outer = -(r_out + 1.2)
    w_inner = mouth_w * 0.50
    w_outer = d_in * 0.60
    with bd.Locations((0.0, 0.0, -1.0)):
        with bd.BuildSketch() as sk_flare:
            bd.Polygon(
                (x_inner, -w_inner),
                (x_outer, -w_outer),
                (x_outer, w_outer),
                (x_inner, w_inner),
                align=None,
            )
        bd.extrude(sk_flare.sketch, amount=height + 2.0, mode=bd.Mode.SUBTRACT)


def build_ca_property_clip(backbone_od: float, clearance: float = -1.00, with_socket: bool = True) -> bd.Part:
    """Low-profile snap-on C-alpha property collar (5.5 mm axial width, 3.25 mm hex peg socket,
    anti-scratch chamfered lead-in jaw mouth for silicone-taped stock; print in PETG).
    """
    d_in = backbone_od + clearance
    r_in = d_in / 2.0
    wall = 2.2
    r_out = r_in + wall
    width = 5.5

    with bd.BuildPart() as p:
        bd.Cylinder(radius=r_out, height=width, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        if with_socket:
            with bd.Locations((r_out + 2.2, 0.0, 0.0)):
                bd.Box(7.4, 7.6, width, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        bd.Cylinder(radius=r_in, height=width + 2.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
        _subtract_chamfered_snap_mouth(d_in, r_out, width)
        if with_socket:
            # Horizontal 3.25 mm hex socket cut from X = r_out+0.5 out through +X face of boss (5.4 mm deep!)
            with bd.BuildSketch(bd.Plane.YZ.offset(r_out + 0.5)) as sk:
                with bd.Locations((0.0, width / 2.0)):
                    bd.RegularPolygon(radius=1.88, side_count=6)
            bd.extrude(sk.sketch, amount=6.5, mode=bd.Mode.SUBTRACT)
    return p.part


def build_landmark_tag(backbone_od: float, text_label: str, clearance: float = -1.00) -> bd.Part:
    """F07: Compact embossed clip-on structural landmark tag ('190-HELIX' or '220-LOOP')
    with anti-scratch chamfered snap mouth (print in PETG for anti-rotation grip).
    """
    d_in = backbone_od + clearance
    r_in = d_in / 2.0
    wall = 2.1
    r_out = r_in + wall
    clip_h = 6.0
    flag_len = 30.0
    flag_w = 10.0
    flag_t = 2.4

    with bd.BuildPart() as p:
        bd.Cylinder(radius=r_out, height=clip_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        with bd.Locations((r_out + flag_len / 2.0 - 2.0, 0.0, 0.0)):
            bd.Box(flag_len + 1.0, flag_w, flag_t, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        bd.Cylinder(radius=r_in, height=clip_h + 2.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
        _subtract_chamfered_snap_mouth(d_in, r_out, clip_h)
        add_fused_text(text_label, r_out + flag_len / 2.0 - 0.8, 0.0, flag_t, 4.5, raise_h=0.8)
    return p.part


def build_cysteine_sidechain_peg(ca_mm: np.ndarray, cb_mm: np.ndarray, sg_mm: np.ndarray) -> bd.Part:
    """F06: Rugged 100% single-shell watertight cysteine sidechain peg (CYS 205 or CYS 220).

    Preserves scaled PDB CA->CB and CB->SG lengths & CA-CB-SG angle (~114 deg), laid flat on XY
    with deep primitive overlaps so B-rep boolean union yields 1 single manifold shell (0 supports).
    """
    l1 = float(np.linalg.norm(cb_mm - ca_mm))
    l2 = float(np.linalg.norm(sg_mm - cb_mm))
    v1 = (cb_mm - ca_mm) / l1
    v2 = (sg_mm - cb_mm) / l2
    bend_rad = math.acos(float(np.clip(np.dot(v1, v2), -1.0, 1.0)))

    p_cb = (l1, 0.0)
    p_sg = (l1 + l2 * math.cos(bend_rad), l2 * math.sin(bend_rad))
    stick_r = 2.0
    sulfur_r = 3.6
    z_axis = 2.2  # Centerline height; flat bottom cut cleanly at z=0.0 leaves >=2.2 mm flat bed contact

    with bd.BuildPart() as p:
        # 1. Hex mounting plug extruded along +X from X = -5.5 into collar (Plane.YZ local u=Y, v=Z)
        with bd.BuildSketch(bd.Plane.YZ.offset(-5.5)) as sk:
            with bd.Locations((0.0, z_axis)):
                bd.RegularPolygon(radius=1.70, side_count=6)
        bd.extrude(sk.sketch, amount=7.5)
        # 2. Collar stop shoulder centered at X = 0.5
        with bd.Locations((0.5, 0.0, z_axis)):
            with bd.Locations(bd.Rotation(0, 90, 0)):
                bd.Cylinder(radius=2.7, height=2.2)
        # 3. CA-CB stick (overlaps collar at X=0 and CB sphere at X=l1)
        with bd.Locations((l1 / 2.0, 0.0, z_axis)):
            with bd.Locations(bd.Rotation(0, 90, 0)):
                bd.Cylinder(radius=stick_r, height=l1 + 1.6)
        # 4. CB joint rounded hub (vertical cylinder -> zero sphere-pole artifacts, flat bed contact!)
        with bd.Locations((p_cb[0], p_cb[1], 0.45)):
            bd.Cylinder(radius=stick_r * 1.18, height=4.1, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        # 5. CB-SG stick (overlaps CB hub and SG sulfur head cleanly)
        mid_2 = ((p_cb[0] + p_sg[0]) / 2.0, (p_cb[1] + p_sg[1]) / 2.0)
        az2 = math.degrees(bend_rad)
        with bd.Locations(bd.Location((mid_2[0], mid_2[1], z_axis), (0, 0, az2))):
            with bd.Locations(bd.Rotation(0, 90, 0)):
                bd.Cylinder(radius=stick_r, height=l2 + 1.6)
        # 6. Prominent Sulfur (SG) domed bead (stepped/chamfered cylindrical dome -> 0 pole artifacts, crisp FDM print!)
        with bd.Locations((p_sg[0], p_sg[1], 0.45)):
            bd.Cylinder(radius=sulfur_r, height=4.2, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
            bd.Cone(bottom_radius=sulfur_r, top_radius=sulfur_r * 0.58, height=1.5, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        with bd.Locations((p_sg[0], p_sg[1], 4.65)):
            bd.Cone(bottom_radius=sulfur_r, top_radius=sulfur_r * 0.55, height=1.4, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        # 7. Flat print-bed slice cleanly at z = 0.45 so the hex plug stays hexagonal above bed while spheres/sticks print flat!
        with bd.Locations((5.0, 5.0, -10.0)):
            bd.Box(80.0, 80.0, 10.45, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
    # Shift bottom to exact Z = 0.0
    return p.part.moved(bd.Location((0.0, 0.0, -0.45)))


def build_universal_sidechain_peg_blank(stem_len: float = 16.0) -> bd.Part:
    """Zero-rebuild modular sidechain peg blank (3.0 mm hex plug -> 4 mm stick -> 6.4 mm tip).
    Snaps directly into any F04 C-alpha property collar without modifying the folded backbone.
    """
    z_axis = 2.2
    with bd.BuildPart() as p:
        with bd.BuildSketch(bd.Plane.YZ.offset(-5.5)) as sk:
            with bd.Locations((0.0, z_axis)):
                bd.RegularPolygon(radius=1.70, side_count=6)
        bd.extrude(sk.sketch, amount=7.5)
        with bd.Locations((0.5, 0.0, z_axis)):
            with bd.Locations(bd.Rotation(0, 90, 0)):
                bd.Cylinder(radius=2.7, height=2.2)
        with bd.Locations((stem_len / 2.0, 0.0, z_axis)):
            with bd.Locations(bd.Rotation(0, 90, 0)):
                bd.Cylinder(radius=1.9, height=stem_len + 1.4)
        with bd.Locations((stem_len, 0.0, 0.45)):
            bd.Cylinder(radius=3.2, height=3.8, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        with bd.Locations((stem_len, 0.0, 4.25)):
            bd.Cone(bottom_radius=3.2, top_radius=1.8, height=1.2, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        with bd.Locations((6.0, 0.0, -10.0)):
            bd.Box(60.0, 40.0, 10.45, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
    return p.part.moved(bd.Location((0.0, 0.0, -0.45)))


def build_sialic_acid_ligand(
    lig_atoms: list[dict[str, Any]],
    ca_pts: np.ndarray,
    res_nums: list[int],
    sia_only: bool = False,
) -> tuple[trimesh.Trimesh, dict[str, Any]]:
    """F05: Printable thickened ball-and-stick model of 3UBE Chain M (Sialic Acid Sugar)
    at exact 20 mm / 3.8 A scale, with 2 integral mounting struts engaging PETG clips on
    the 190-helix (SER 193) and 220-loop (GLY 228).
    """
    atoms = [a for a in lig_atoms if (not sia_only or a["res_name"] == "SIA")]
    pts_A = np.array([a["pdb_A"] for a in atoms])
    pts_mm = np.array([a["phys_mm"] for a in atoms])

    bonds = []
    n = len(atoms)
    for i in range(n):
        for j in range(i + 1, n):
            d_A = float(np.linalg.norm(pts_A[i] - pts_A[j]))
            if 0.8 < d_A < 1.85:
                bonds.append((i, j))

    atom_r = 2.2
    bond_r = 1.45
    m_parts = [make_sphere_manifold(pts_mm[i], atom_r, subdivisions=2) for i in range(n)]
    for i, j in bonds:
        m_parts.append(make_cylinder_manifold(pts_mm[i], pts_mm[j], bond_r, sections=16))

    anchors = []
    for candidate_range, tag in [(range(188, 196), "helix190_anchor"), (range(222, 229), "loop220_anchor")]:
        best = None
        for rn in candidate_range:
            idx_ca = res_nums.index(rn)
            dists = np.linalg.norm(pts_mm - ca_pts[idx_ca], axis=1)
            k_min = int(np.argmin(dists))
            d_min = float(dists[k_min])
            if best is None or d_min < best[0]:
                best = (d_min, rn, k_min, ca_pts[idx_ca], pts_mm[k_min])
        d_min, rn, k_min, p_ca, p_atom = best
        u = (p_ca - p_atom) / d_min
        p_peg_tip = p_ca - u * 7.5
        if float(np.linalg.norm(p_peg_tip - p_atom)) > 4.0:
            m_parts.append(make_cylinder_manifold(p_atom, p_peg_tip, 1.45, sections=6))
        anchors.append(
            {
                "role": tag,
                "backbone_residue": rn,
                "ligand_atom": f"{atoms[k_min]['res_name']}{atoms[k_min]['seq_num']}:{atoms[k_min]['atom_name']}",
                "ca_to_atom_dist_mm": round(d_min, 2),
                "strut_length_mm": round(float(np.linalg.norm(p_peg_tip - p_atom)), 2),
            }
        )

    union_m = manifold3d.Manifold.batch_boolean(m_parts, manifold3d.OpType.Add)
    tm_world = manifold_to_trimesh(union_m)

    all_dists = np.linalg.norm(ca_pts[:, None, :] - pts_mm[None, :, :], axis=-1)
    min_ca_to_atom = float(all_dists.min())
    min_surface_gap_10mm = min_ca_to_atom - 5.0 - atom_r
    min_surface_gap_12_5mm = min_ca_to_atom - 6.25 - atom_r

    # Orient cleanly for lowest-height FDM printing (PCA minimum extent along Z, Z_min = 0)
    centered = tm_world.vertices - tm_world.vertices.mean(axis=0)
    _, _, vt = np.linalg.svd(centered, full_matrices=False)
    R_print = vt
    if np.linalg.det(R_print) < 0:
        R_print[2] *= -1.0
    tm_print = tm_world.copy()
    tm_print.vertices = centered @ R_print.T
    tm_print.apply_translation(-tm_print.bounds[0])

    info = {
        "mode": "SIA4_only" if sia_only else "ChainM_full_GAL1_NAG2_GAL3_SIA4",
        "atom_count": n,
        "bond_count": len(bonds),
        "stick_diameter_mm": round(bond_r * 2.0, 2),
        "atom_diameter_mm": round(atom_r * 2.0, 2),
        "min_ca_to_ligand_atom_mm": round(min_ca_to_atom, 2),
        "surface_clearance_vs_10mm_od_backbone_mm": round(min_surface_gap_10mm, 2),
        "surface_clearance_vs_12_5mm_od_backbone_mm": round(min_surface_gap_12_5mm, 2),
        "anchors": anchors,
        "print_bbox_mm": [round(float(v), 2) for v in tm_print.extents],
        "is_watertight": bool(tm_print.is_watertight),
    }
    return tm_print, info


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Neon submitted-model display additions.")
    parser.add_argument("--backbone-od", type=float, default=10.0)
    parser.add_argument("--clip-clearance", type=float, default=0.25, help="Diametral clearance for snap clips & tags (mm)")
    parser.add_argument("--endcap-clearance", type=float, default=0.25, help="Diametral clearance for N/C endcaps (mm)")
    parser.add_argument("--only-od-dependent", action="store_true", help="Skip Queue A F05/F06 parts (fast Tuesday rebuild)")
    parser.add_argument("--export-dir", type=Path, default=EXPORT_DIR)
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    args = parser.parse_args()
    od = args.backbone_od
    od_tag = f"OD{od:.1f}mm".replace(".0mm", "mm").replace(".", "p")
    exp_dir = args.export_dir

    exp_dir.mkdir(parents=True, exist_ok=True)
    rows = list(csv.DictReader((DATA_DIR / "residues.csv").open()))
    ca_pts = np.array([[float(r["phys_x_mm"]), float(r["phys_y_mm"]), float(r["phys_z_mm"])] for r in rows])
    res_nums = [int(r["author_seq_num"]) for r in rows]
    lig_atoms = json.loads((DATA_DIR / "ligand_chain_m.json").read_text())
    cys_data = json.loads((DATA_DIR / "trimer_cysteines.json").read_text())

    # Clean stale OD-tagged files so directory reflects exact current material OD
    for pat in ("model_F02_endcap_N_blue_*.stl", "model_F02_endcap_N_blue_*.step",
                "model_F03_endcap_C_red_*.stl", "model_F03_endcap_C_red_*.step",
                "model_F04_ca_property_*.stl", "model_F04_ca_property_*.step",
                "model_F07_*.stl", "model_F07_*.step"):
        for old in exp_dir.glob(pat):
            old.unlink()

    # 1. F02 & F03: Blue N-cap and Red C-cap (OD-dependent)
    n_cap = build_endcap(od, "N", clearance=args.endcap_clearance)
    c_cap = build_endcap(od, "C", clearance=args.endcap_clearance)
    bd.export_stl(n_cap, str(exp_dir / f"model_F02_endcap_N_blue_{od_tag}.stl"))
    bd.export_step(n_cap, str(exp_dir / f"model_F02_endcap_N_blue_{od_tag}.step"))
    bd.export_stl(c_cap, str(exp_dir / f"model_F03_endcap_C_red_{od_tag}.stl"))
    bd.export_step(c_cap, str(exp_dir / f"model_F03_endcap_C_red_{od_tag}.step"))

    # 2. F04: Generic C-alpha chemical-property snap collars (OD-dependent, PETG)
    clip_single = build_ca_property_clip(od, clearance=args.clip_clearance, with_socket=True)
    bd.export_stl(clip_single, str(exp_dir / f"model_F04_ca_property_clip_{od_tag}.stl"))
    bd.export_step(clip_single, str(exp_dir / f"model_F04_ca_property_clip_{od_tag}.step"))

    # 6-pack primary clips (10.80 mm actual bore at OD=11.8, clr=-1.00) + 2 extra-tight backups (-0.30 mm tighter -> 10.50 mm)
    clip_tight = build_ca_property_clip(od, clearance=args.clip_clearance - 0.30, with_socket=True)
    clips_6 = bd.Compound(
        children=[
            clip_single.moved(bd.Location(((k % 3) * 28.0, (k // 3) * 24.0, 0.0)))
            for k in range(6)
        ]
    )
    bd.export_stl(clips_6, str(exp_dir / f"model_F04_ca_property_clips_6pack_{od_tag}.stl"))

    # 8-pack Gray PETG F04 clip batch (6x primary bore + 2x extra-tight -0.30mm backups for thin tape valleys)
    clips_8_list = [clip_single.moved(bd.Location(((k % 4) * 28.0, (k // 4) * 24.0, 0.0))) for k in range(6)]
    clips_8_list.append(clip_tight.moved(bd.Location((2 * 28.0, 24.0, 0.0))))
    clips_8_list.append(clip_tight.moved(bd.Location((3 * 28.0, 24.0, 0.0))))
    bd.export_stl(bd.Compound(children=clips_8_list), str(exp_dir / f"model_F04_ca_property_clips_8pack_with_tight_{od_tag}.stl"))

    # 4-pack F06 CYS C-alpha property collars (2 needed for CYS 205/220 + 2 spares; PETG)
    clips_4 = bd.Compound(
        children=[
            clip_single.moved(bd.Location(((k % 2) * 28.0, (k // 2) * 24.0, 0.0)))
            for k in range(4)
        ]
    )
    bd.export_stl(clips_4, str(exp_dir / f"model_F04_ca_property_clips_4pack_{od_tag}.stl"))

    band_plain = build_ca_property_clip(od, clearance=args.clip_clearance, with_socket=False)
    bd.export_stl(band_plain, str(exp_dir / f"model_F04_ca_property_band_plain_{od_tag}.stl"))
    bd.export_step(band_plain, str(exp_dir / f"model_F04_ca_property_band_plain_{od_tag}.step"))

    # 5. F07: Approved 190-Helix & 220-Loop Landmark Clip Tags (OD-dependent)
    tag_190 = build_landmark_tag(od, "190-HELIX", clearance=args.clip_clearance)
    tag_220 = build_landmark_tag(od, "220-LOOP", clearance=args.clip_clearance)
    bd.export_stl(tag_190, str(exp_dir / f"model_F07_tag_190_helix_{od_tag}.stl"))
    bd.export_step(tag_190, str(exp_dir / f"model_F07_tag_190_helix_{od_tag}.step"))
    bd.export_stl(tag_220, str(exp_dir / f"model_F07_tag_220_loop_{od_tag}.stl"))
    bd.export_step(tag_220, str(exp_dir / f"model_F07_tag_220_loop_{od_tag}.step"))
    tags_plate = bd.Compound(children=[tag_190, tag_220.moved(bd.Location((0.0, 26.0, 0.0)))])
    bd.export_stl(tags_plate, str(exp_dir / f"model_F07_landmark_tags_pair_{od_tag}.stl"))

    info_full, info_sia, cys_info = None, None, None
    if not args.only_od_dependent:
        peg_blank = build_universal_sidechain_peg_blank(16.0)
        bd.export_stl(peg_blank, str(exp_dir / "model_F04_universal_sidechain_peg_blank.stl"))
        bd.export_step(peg_blank, str(exp_dir / "model_F04_universal_sidechain_peg_blank.step"))

        # 3. F05: Approved Sialic Acid Sugar (OD-independent!)
        tm_full, info_full = build_sialic_acid_ligand(lig_atoms, ca_pts, res_nums, sia_only=False)
        tm_full.export(str(exp_dir / "model_F05_sialic_acid_chainM_full.stl"))
        tm_sia, info_sia = build_sialic_acid_ligand(lig_atoms, ca_pts, res_nums, sia_only=True)
        tm_sia.export(str(exp_dir / "model_F05_sialic_acid_SIA4_only.stl"))

        # 4. F06: Approved Trimer Cysteines (OD-independent!)
        cys_parts = []
        cys_info = {}
        for idx_c, cname in enumerate(("CYS205", "CYS220")):
            d = cys_data[cname]
            ca = np.array(d["CA"]["phys_mm"])
            cb = np.array(d["CB"]["phys_mm"])
            sg = np.array(d["SG"]["phys_mm"])
            peg = build_cysteine_sidechain_peg(ca, cb, sg)
            bd.export_stl(peg, str(exp_dir / f"model_F06_{cname.lower()}_sidechain_peg.stl"))
            bd.export_step(peg, str(exp_dir / f"model_F06_{cname.lower()}_sidechain_peg.step"))
            cys_parts.append(peg.moved(bd.Location((0.0, idx_c * 24.0, 0.0))))
            cys_info[cname] = {
                "ca_cb_mm": round(float(np.linalg.norm(cb - ca)), 2),
                "cb_sg_mm": round(float(np.linalg.norm(sg - cb)), 2),
            }
        bd.export_stl(bd.Compound(children=cys_parts), str(exp_dir / "model_F06_cysteine_pair_205_220_plate.stl"))
    else:
        prev = json.loads((DATA_DIR / "model_additions_metrics.json").read_text())
        info_full, info_sia, cys_info = prev["F05_chainM_full"], prev["F05_SIA4_only"], prev["F06_cysteines"]

    meta = {
        "configured_backbone_od_mm": od,
        "clip_clearance_mm": args.clip_clearance,
        "clip_actual_bore_mm": round(od + args.clip_clearance, 2),
        "clip_tight_backup_bore_mm": round(od + args.clip_clearance - 0.30, 2),
        "endcap_clearance_mm": args.endcap_clearance,
        "endcap_main_bore_mm": round(od + args.endcap_clearance, 2),
        "endcap_rib_inscribed_dia_mm": round(od + args.endcap_clearance - 0.70, 2),
        "od_tag": od_tag,
        "approved_features_exported": ["F02", "F03", "F04", "F05", "F06", "F07"],
        "pending_student_review_not_exported": ["F08", "F09", "F10"],
        "F05_chainM_full": info_full,
        "F05_SIA4_only": info_sia,
        "F06_cysteines": cys_info,
    }
    args.data_dir.mkdir(parents=True, exist_ok=True)
    (args.data_dir / "model_additions_metrics.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"Generated submitted-model additions ({od_tag}, clip_clr={args.clip_clearance}, endcap_clr={args.endcap_clearance}).")


if __name__ == "__main__":
    main()
