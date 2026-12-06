#!/usr/bin/env python3
"""Parametric CAD generator for Neon's National-Level Educational Display Expansion
(separate from Queue A/B critical path — zero backbone or jig redesign).

100% mechanically compatible with the existing Neon production interface:
  - Collars: F04 snap collar with standardized 3.25 mm hexagonal anti-rotation socket
  - Pegs: 3.0 mm hex root plug (fits F04 collars without glue) + 3.8 mm cylindrical neck
  - Noncovalent interaction markers: single-end open snap-hook clipping lightly onto
    any 3.8 mm peg neck (cantilevered / non-bridging -> CANNOT act as structural support
    and visually unmistakable from solid covalent sticks).

Exports STL + STEP under exports/neon/national_expansion/ (NO residue-specific F08-F10
biological pieces are generated; those remain pending student review).
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import build123d as bd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_model_additions import add_fused_text, build_ca_property_clip


EXPORT_DIR = Path("exports/neon/national_expansion")
DATA_DIR = Path("data/neon")


def _peg_base_and_stem(stem_len: float, neck_r: float = 1.9) -> bd.BuildPart:
    """Shared hex plug + shoulder + horizontal cylindrical stem laid flat for zero-support FDM."""
    z_axis = 2.2
    with bd.BuildPart() as p:
        # 3.0 mm hex plug (mates cleanly with 3.25 mm hex socket in F04 collars)
        with bd.BuildSketch(bd.Plane.YZ.offset(-5.5)) as sk:
            with bd.Locations((0.0, z_axis)):
                bd.RegularPolygon(radius=1.70, side_count=6)
        bd.extrude(sk.sketch, amount=7.5)
        # Collar stop shoulder
        with bd.Locations((0.5, 0.0, z_axis)):
            with bd.Locations(bd.Rotation(0, 90, 0)):
                bd.Cylinder(radius=2.7, height=2.2)
        # Cylindrical neck/stem (3.8 mm dia -> standard clip point for noncovalent markers!)
        with bd.Locations((stem_len / 2.0, 0.0, z_axis)):
            with bd.Locations(bd.Rotation(0, 90, 0)):
                bd.Cylinder(radius=neck_r, height=stem_len + 1.4)
    return p


def build_generic_peg(stem_len: float, tip_r: float = 3.0) -> bd.Part:
    """Generic reusable sidechain peg (short 10 mm, medium 16 mm, or long 22 mm)."""
    with bd.BuildPart() as p:
        bd.add(_peg_base_and_stem(stem_len).part)
        # Chamfered domed tip (vertical cylinder + cone -> 0 OpenCASCADE sphere-pole artifacts!)
        with bd.Locations((stem_len, 0.0, 0.45)):
            bd.Cylinder(radius=tip_r, height=3.8, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        with bd.Locations((stem_len, 0.0, 4.25)):
            bd.Cone(bottom_radius=tip_r, top_radius=tip_r * 0.56, height=1.1, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        with bd.Locations((stem_len / 2.0, 0.0, -10.0)):
            bd.Box(stem_len + 40.0, 30.0, 10.45, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
    return p.part.moved(bd.Location((0.0, 0.0, -0.45)))


def build_charged_peg(stem_len: float, sign: str) -> bd.Part:
    """Electrostatic/salt-bridge generic sidechain peg with crisp raised '+' or '-' cue on head."""
    head_r = 4.6
    head_h = 4.0
    with bd.BuildPart() as p:
        bd.add(_peg_base_and_stem(stem_len).part)
        with bd.Locations((stem_len + 1.0, 0.0, 0.45)):
            bd.Cylinder(radius=head_r, height=head_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        # Raised '+' or '-' sign sunk 0.35 mm into top face (z = 4.45) for guaranteed single-shell fusion
        z_top = 0.45 + head_h
        with bd.Locations((stem_len + 1.0, 0.0, z_top - 0.35)):
            bd.Box(5.2, 1.4, 1.15, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
            if sign == "+":
                bd.Box(1.4, 5.2, 1.15, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        with bd.Locations((stem_len / 2.0, 0.0, -10.0)):
            bd.Box(stem_len + 40.0, 30.0, 10.45, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
    return p.part.moved(bd.Location((0.0, 0.0, -0.45)))


def build_hydrophobic_packing_peg(stem_len: float = 14.0) -> bd.Part:
    """Generic nonpolar/hydrophobic packing peg with flat hexagonal disk head."""
    with bd.BuildPart() as p:
        bd.add(_peg_base_and_stem(stem_len).part)
        with bd.Locations((stem_len + 0.8, 0.0, 0.45)):
            with bd.BuildSketch() as sk:
                bd.RegularPolygon(radius=4.6, side_count=6)
            bd.extrude(sk.sketch, amount=3.8)
        with bd.Locations((stem_len / 2.0, 0.0, -10.0)):
            bd.Box(stem_len + 40.0, 30.0, 10.45, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
    return p.part.moved(bd.Location((0.0, 0.0, -0.45)))


def _peg_neck_snap_hook(h: float = 3.2) -> bd.BuildPart:
    """Single-end open C-hook snapping lightly onto a 3.8 mm peg neck (non-structural, removable)."""
    r_in = 2.05  # +0.15 mm radial clearance on 3.8 mm dia peg neck
    r_out = 3.55
    with bd.BuildPart() as p:
        bd.Cylinder(radius=r_out, height=h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        bd.Cylinder(radius=r_in, height=h + 2.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
        # Open snap mouth on -X side (width = 3.2 mm < 4.1 mm ID -> light thumb snap)
        with bd.Locations((-r_out * 0.85, 0.0, -1.0)):
            bd.Box(r_out * 1.4, 3.2, h + 2.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
    return p


def build_hbond_dashed_marker() -> bd.Part:
    """Hydrogen-bond noncovalent indicator: 3 discrete round dots on a thin 1.2 mm spine,
    attached at ONE end only (cannot act as a structural support or be mistaken for a covalent stick).
    """
    h = 3.0
    with bd.BuildPart() as p:
        bd.add(_peg_neck_snap_hook(h=h).part)
        # Thin 1.2 mm connecting spine along +X (length 15 mm)
        with bd.Locations((3.0, 0.0, 0.0)):
            bd.Box(15.0, 1.2, 1.6, align=(bd.Align.MIN, bd.Align.CENTER, bd.Align.MIN))
        # 3 clearly separated circular dots (dia 3.2 mm, 5 mm pitch -> visual '• • •' H-bond pattern!)
        for dx in (6.5, 11.5, 16.5):
            with bd.Locations((dx, 0.0, 0.0)):
                bd.Cylinder(radius=1.6, height=h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    return p.part


def build_saltbridge_marker() -> bd.Part:
    """Electrostatic / salt-bridge noncovalent indicator: 3 open-diamond chevrons on a thin spine,
    attached at ONE end only (visually distinct from both solid covalent sticks and round H-bond dots).
    """
    h = 3.0
    with bd.BuildPart() as p:
        bd.add(_peg_neck_snap_hook(h=h).part)
        with bd.Locations((3.0, 0.0, 0.0)):
            bd.Box(16.5, 1.2, 1.6, align=(bd.Align.MIN, bd.Align.CENTER, bd.Align.MIN))
        # 3 rotated square diamonds (distinct visual grammar from round H-bond dots!)
        for dx in (7.0, 12.5, 18.0):
            with bd.Locations(bd.Location((dx, 0.0, 0.0), (0, 0, 45))):
                bd.Box(3.0, 3.0, h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    return p.part


def build_hydrophobic_halo_clip() -> bd.Part:
    """Hydrophobic packing noncovalent cue: scalloped half-ring halo clipping onto a peg neck."""
    h = 2.6
    with bd.BuildPart() as p:
        bd.add(_peg_neck_snap_hook(h=h).part)
        # Small scalloped arc / 3-lobe nonpolar cloud cuff extending +X
        with bd.Locations((3.2, 0.0, 0.0)):
            bd.Box(4.0, 1.6, h, align=(bd.Align.MIN, bd.Align.CENTER, bd.Align.MIN))
        for dx, dy in ((7.8, -3.0), (9.2, 0.0), (7.8, 3.0)):
            with bd.Locations((dx, dy, 0.0)):
                bd.Cylinder(radius=2.2, height=h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    return p.part


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate National-level generic educational display expansion CAD.")
    parser.add_argument("--backbone-od", type=float, default=10.0)
    parser.add_argument("--clip-clearance", type=float, default=0.25)
    parser.add_argument("--export-dir", type=Path, default=EXPORT_DIR)
    args = parser.parse_args()

    od = args.backbone_od
    od_tag = f"OD{od:.1f}mm".replace(".0mm", "mm").replace(".", "p")
    exp = args.export_dir
    exp.mkdir(parents=True, exist_ok=True)

    # Clean stale OD-tagged collar batches
    for old in exp.glob("model_E_collars_4pack_*.stl"):
        old.unlink()

    # 1. Compact 4-pack single-color C-alpha property collar batch (reuses exact F04 hex-socket collar!)
    collar = build_ca_property_clip(od, clearance=args.clip_clearance, with_socket=True)
    collars_4 = bd.Compound(
        children=[
            collar.moved(bd.Location(((k % 2) * 28.0, (k // 2) * 24.0, 0.0)))
            for k in range(4)
        ]
    )
    bd.export_stl(collars_4, str(exp / f"model_E_collars_4pack_{od_tag}.stl"))

    # 2. Generic Sidechain Mounting Pegs Assortment (100% OD-independent!)
    peg_short = build_generic_peg(10.0, tip_r=2.8)
    peg_med = build_generic_peg(16.0, tip_r=3.1)
    peg_long = build_generic_peg(22.0, tip_r=3.3)
    peg_plus = build_charged_peg(16.0, "+")
    peg_minus = build_charged_peg(16.0, "-")
    peg_hydro = build_hydrophobic_packing_peg(14.0)

    indiv_pegs = [
        ("model_E_peg_short_10mm", peg_short),
        ("model_E_peg_medium_16mm", peg_med),
        ("model_E_peg_long_22mm", peg_long),
        ("model_E_peg_charged_plus_16mm", peg_plus),
        ("model_E_peg_charged_minus_16mm", peg_minus),
        ("model_E_peg_hydrophobic_pack_14mm", peg_hydro),
    ]
    for name, part in indiv_pegs:
        bd.export_stl(part, str(exp / f"{name}.stl"))
        bd.export_step(part, str(exp / f"{name}.step"))

    # 10-piece assorted pegs plate (2 short, 2 med, 2 long, 2 hydrophobic, 1 +, 1 -)
    peg_plate_items = [
        peg_short, peg_short,
        peg_med, peg_med,
        peg_long, peg_long,
        peg_hydro, peg_hydro,
        peg_plus, peg_minus,
    ]
    placed_pegs = [
        p.moved(bd.Location(((k % 2) * 38.0, (k // 2) * 16.0, 0.0)))
        for k, p in enumerate(peg_plate_items)
    ]
    bd.export_stl(bd.Compound(children=placed_pegs), str(exp / "model_E_pegs_assortment_10pc_plate.stl"))

    # 3. Visually Distinguishable Noncovalent Interaction Markers (100% OD-independent, one-end non-structural!)
    mk_hbond = build_hbond_dashed_marker()
    mk_salt = build_saltbridge_marker()
    mk_halo = build_hydrophobic_halo_clip()

    for name, part in [
        ("model_E_marker_hbond_dashed", mk_hbond),
        ("model_E_marker_saltbridge_diamond", mk_salt),
        ("model_E_marker_hydrophobic_halo", mk_halo),
    ]:
        bd.export_stl(part, str(exp / f"{name}.stl"))
        bd.export_step(part, str(exp / f"{name}.step"))

    # 10-piece noncovalent markers plate (4 H-bond, 3 salt-bridge, 3 hydrophobic halo)
    mk_items = [mk_hbond] * 4 + [mk_salt] * 3 + [mk_halo] * 3
    placed_mks = [
        m.moved(bd.Location(((k % 2) * 30.0, (k // 2) * 14.0, 0.0)))
        for k, m in enumerate(mk_items)
    ]
    bd.export_stl(bd.Compound(children=placed_mks), str(exp / "model_E_noncovalent_markers_10pc_plate.stl"))

    print(f"Generated National-level generic display expansion CAD ({od_tag}) in {exp}.")


if __name__ == "__main__":
    main()
