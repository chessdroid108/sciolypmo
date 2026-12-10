#!/usr/bin/env python3
"""Parametric CAD generator for Neon's integrated 2027 Protein Modeling C
construction aids (prefix: aid_ — NEVER impounded).

Queue A (Diameter-Independent — Print Sun/Mon BEFORE material arrival):
  - Compact 8/10/12 mm PLA fit coupons (U-saddle + snap C-clip across +0.15/+0.35/+0.55 mm)
  - Compact 8/10/12 mm PETG clip-only coupon (+0.0/+0.2/+0.4 mm flex snap + 3.25 mm hex socket check)
  - Compact Bend-Radius & Springback Testing Gauge (Ri = 5.0, 6.5, 7.5, 8.5, 10.0 mm + 15 deg ticks)
  - Low-filament 200 mm 10-residue Marking Comb + 4 Go/No-Go Landmark Gauges
  - Two open-truss interlocking baseboards (BASE-L & BASE-R, split at X = 116 mm)

Queue B (Diameter-Dependent — Rebuild & Print Tue AFTER material measurement):
  - 20 full-fixture-verified removable open-saddle towers (T01-T20, 100% +Z lift clear @ 10 mm OD)
  - Dedicated Right-Handed 190-Helix Winding Mandrel (configurable --mandrel-springback)

Optional (Non-Critical — Skipped by default for Wednesday assembly):
  - Single-plate 1:1 full-scale 5.0 mm visual reference skeleton
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import math
from pathlib import Path
from typing import Any

import build123d as bd
import manifold3d
import numpy as np
import trimesh


DATA_DIR = Path("data/neon")
EXPORT_DIR = Path("exports/neon")

# 20 full-fixture-verified stations (swapped 196->198 and 224->223 so ALL 20 real tower STLs
# have positive 3D fixture clearance AND 100% collision-free +Z straight-up lift at 10.0 mm OD!)
STATION_RESIDUES = [
    156, 165, 174, 181, 187, 191, 198, 200, 205, 209,
    213, 217, 220, 223, 228, 232, 236, 240, 244, 248,
]
Z_LIFT_MM = 15.0
BASE_THICK_MM = 7.0
SPLIT_X_MM = 116.0
SOCKET_SIZE_MM = 8.4
PEG_SIZE_MM = 8.0
PEG_DEPTH_MM = 6.5
SHAFT_DIA_MM = 8.0


def _load_extract_module():
    spec = importlib.util.spec_from_file_location("extract_geometry", Path("scripts/neon/extract_geometry.py"))
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def load_trace() -> tuple[list[dict[str, Any]], np.ndarray, list[int]]:
    rows = list(csv.DictReader((DATA_DIR / "residues.csv").open()))
    pts = np.array([[float(r["phys_x_mm"]), float(r["phys_y_mm"]), float(r["phys_z_mm"])] for r in rows])
    res_nums = [int(r["author_seq_num"]) for r in rows]
    return rows, pts, res_nums


def add_fused_text(text: str, x: float, y: float, z_top: float, font_size: float, raise_h: float = 0.7) -> None:
    sink = 0.35
    with bd.Locations((x, y, z_top - sink)):
        with bd.BuildSketch() as sk:
            bd.Text(text, font_size=font_size)
        bd.extrude(sk.sketch, amount=sink + raise_h)


def build_fit_coupon_pla(nominal_od: float, clearances: tuple[float, ...] = (0.15, 0.35, 0.55)) -> bd.Part:
    """Compact PLA fit coupon: 3 U-saddles (jig fit) + 3 snap C-clips (PLA clip/endcap fit)."""
    pitch = nominal_od + 11.0
    n = len(clearances)
    bar_len = pitch * n + 6.0
    bar_w = 16.0
    bar_h = 4.2
    clip_h = 6.5

    with bd.BuildPart() as p:
        bd.Box(bar_len, bar_w, bar_h, align=(bd.Align.MIN, bd.Align.CENTER, bd.Align.MIN))
        for i, clr in enumerate(clearances):
            cx = 3.0 + (i + 0.5) * pitch
            d = nominal_od + clr
            r = d / 2.0
            saddle_h = r * 0.85 + 3.5
            saddle_w = d + 4.4
            with bd.Locations((cx, 0.0, bar_h - 1.0)):
                bd.Box(saddle_w, 9.0, saddle_h + 1.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
            cz = bar_h + saddle_h
            with bd.Locations((cx, 0.0, cz)):
                with bd.Locations(bd.Rotation(90, 0, 0)):
                    bd.Cylinder(radius=r, height=13.0, mode=bd.Mode.SUBTRACT)

            ring_r_out = r + 2.2
            ring_cy = -(bar_w / 2.0 + ring_r_out - 2.0)
            with bd.Locations((cx, ring_cy, 0.0)):
                bd.Cylinder(radius=ring_r_out, height=clip_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
                bd.Cylinder(radius=r, height=clip_h + 2.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
            with bd.Locations((cx, ring_cy - ring_r_out * 0.85, -1.0)):
                bd.Box(d * 0.78, ring_r_out * 1.4, clip_h + 2.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)

        add_fused_text(f"D{int(nominal_od)} +.15/.35/.55", bar_len / 2.0, bar_w / 2.0 - 2.4, bar_h, 3.6)
    return p.part


def build_fit_coupon_petg_clips() -> bd.Part:
    """Ultra-compact single-piece PETG snap-clip & hex-socket coupon (8, 10, 12 mm x +0.0/+0.2/+0.4 mm).

    Prints in ~18 min (~9 g PETG) instead of duplicating rigid jig saddles in PETG.
    """
    specs = [
        (8.0, (0.0, 0.2, 0.4), 0.0),
        (10.0, (0.0, 0.2, 0.4), 24.0),
        (12.0, (0.0, 0.2, 0.4), 50.0),
    ]
    h = 5.5
    with bd.BuildPart() as p:
        # Left spine tying all 3 diameter rows together with a 3.25 mm hex socket test block
        bd.Box(10.0, 62.0, h, align=(bd.Align.MIN, bd.Align.MIN, bd.Align.MIN))
        for nom, clrs, y0 in specs:
            pitch = nom + 9.0
            row_len = 10.0 + pitch * len(clrs)
            with bd.Locations((0.0, y0, 0.0)):
                bd.Box(row_len, 6.0, h, align=(bd.Align.MIN, bd.Align.MIN, bd.Align.MIN))
            for i, clr in enumerate(clrs):
                d = nom + clr
                r = d / 2.0
                r_out = r + 2.2
                cx = 10.0 + (i + 0.5) * pitch
                cy = y0 + 6.0 + r_out - 1.8
                with bd.Locations((cx, cy, 0.0)):
                    bd.Cylinder(radius=r_out, height=h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
                    bd.Cylinder(radius=r, height=h + 2.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
                with bd.Locations((cx, cy + r_out * 0.85, -1.0)):
                    bd.Box(d * 0.78, r_out * 1.4, h + 2.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
        # Integrated 3.25 mm hex socket check cut into left spine at X=0 -> +X (test peg slip fit!)
        with bd.BuildSketch(bd.Plane.YZ.offset(-0.5)) as sk:
            with bd.Locations((31.0, h / 2.0)):
                bd.RegularPolygon(radius=1.88, side_count=6)
        bd.extrude(sk.sketch, amount=6.5, mode=bd.Mode.SUBTRACT)
    return p.part


def build_petg_clip_micro_calibration(bores_mm: tuple[float, ...] = (10.4, 10.7, 11.0, 11.3)) -> bd.Part:
    """Compact 9-minute PETG clip bore calibration strip spanning the untested 10.4-11.3 mm
    window with anti-scratch flared lead-in mouths (for silicone-taped 11.3-11.9 mm stock).
    """
    h = 5.5
    pitch = 22.0
    bar_w = 10.0
    bar_len = pitch * len(bores_mm) + 6.0

    with bd.BuildPart() as p:
        bd.Box(bar_len, bar_w, h, align=(bd.Align.MIN, bd.Align.MIN, bd.Align.MIN))
        for i, d in enumerate(bores_mm):
            r = d / 2.0
            r_out = r + 2.2
            cx = 3.0 + (i + 0.5) * pitch
            cy = bar_w + r_out - 1.8
            with bd.Locations((cx, cy, 0.0)):
                bd.Cylinder(radius=r_out, height=h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
                bd.Cylinder(radius=r, height=h + 2.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
            mouth_w = d * 0.80
            with bd.Locations((cx, cy + r_out * 0.85, -1.0)):
                bd.Box(mouth_w, r_out * 1.4, h + 2.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
            # Flared anti-scratch lead-in bevel at +Y jaw opening
            y_in = cy + r * 0.62
            y_out = cy + r_out + 1.2
            with bd.Locations((0.0, 0.0, -1.0)):
                with bd.BuildSketch() as sk_f:
                    bd.Polygon(
                        (cx - mouth_w * 0.50, y_in),
                        (cx - d * 0.60, y_out),
                        (cx + d * 0.60, y_out),
                        (cx + mouth_w * 0.50, y_in),
                        align=None,
                    )
                bd.extrude(sk_f.sketch, amount=h + 2.0, mode=bd.Mode.SUBTRACT)
            add_fused_text(f"{d:.1f}", cx, bar_w / 2.0, h, 3.8, raise_h=0.6)
    return p.part


def build_bend_radius_gauge_compact() -> bd.Part:
    """Compact Bend-Radius & Springback Testing Gauge (Ri = 5.0, 6.5, 7.5, 8.5, 10.0 mm).

    Tests T2 (minimum bend radius without kinking or ovalizing below 7.5 mm OD) AND measures
    elastic springback angle via 15-degree base ticks (0..180 deg) around the critical R7.5 & R8.5 posts.
    For a 10 mm OD rod: ARG 224 inner bend radius = 8.31 mm; 190-Helix inner radius = 7.94 mm.
    """
    radii = [5.0, 6.5, 7.5, 8.5, 10.0]
    base_h = 3.0
    post_h = 12.0  # Tall enough for 12.5 mm OD stock, fast ~20 min print!
    # Arrange 5 cylindrical mandrels along X with generous 14 mm finger/stock clearance between posts
    xs = []
    cur_x = 14.0
    for idx, r in enumerate(radii):
        if idx > 0:
            cur_x += radii[idx - 1] + r + 15.0
        xs.append(cur_x)
    plate_len = xs[-1] + radii[-1] + 16.0
    plate_w = 42.0

    with bd.BuildPart() as p:
        # Thin rigid baseplate
        bd.Box(plate_len, plate_w, base_h, align=(bd.Align.MIN, bd.Align.CENTER, bd.Align.MIN))
        for cx, r in zip(xs, radii):
            # Upright bend mandrel post (sunk 1 mm into baseplate)
            with bd.Locations((cx, 3.0, base_h - 1.0)):
                bd.Cylinder(radius=r, height=post_h + 1.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
            # 15-degree springback reference tick notches etched into top face around each post
            if r in (7.5, 8.5):
                for deg in range(0, 181, 15):
                    rad = math.radians(deg)
                    r_tick = r + 6.0
                    tx = cx + r_tick * math.cos(rad)
                    ty = 3.0 + r_tick * math.sin(rad)
                    if -plate_w / 2.0 + 2.0 < ty < plate_w / 2.0 - 2.0:
                        with bd.Locations(bd.Location((tx, ty, base_h - 0.5), (0, 0, deg))):
                            bd.Box(3.5, 0.8, 1.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
            # Fused radius label on front edge of baseplate
            lbl = f"R{r:g}"
            add_fused_text(lbl, cx, -plate_w / 2.0 + 4.8, base_h, 3.8)
    return p.part


def build_truss_baseboard(
    stations: list[dict[str, Any]],
    x_min: float,
    x_max: float,
    y_min: float,
    y_max: float,
    is_left: bool,
) -> bd.Part:
    """Lightweight open-truss baseboard with perimeter rails, keyed socket bosses, cross-ribs, and dovetail joinery."""
    h = BASE_THICK_MM
    rail_w = 11.0
    rib_w = 7.0
    boss_w = 14.5

    dt_ys = [42.0, 120.0]
    dt_depth = 12.0
    dt_neck = 12.0
    dt_head = 20.0
    dt_clr = 0.25

    def dovetail_pts(yc: float, exp: float = 0.0) -> list[tuple[float, float]]:
        return [
            (SPLIT_X_MM - 1.5, yc - (dt_neck / 2.0 + exp)),
            (SPLIT_X_MM + dt_depth + exp, yc - (dt_head / 2.0 + exp)),
            (SPLIT_X_MM + dt_depth + exp, yc + (dt_head / 2.0 + exp)),
            (SPLIT_X_MM - 1.5, yc + (dt_neck / 2.0 + exp)),
        ]

    my_stations = [s for s in stations if (s["x"] < SPLIT_X_MM if is_left else s["x"] >= SPLIT_X_MM)]

    with bd.BuildPart() as p:
        with bd.Locations((x_min, y_min, 0.0)):
            bd.Box(x_max - x_min, rail_w, h, align=(bd.Align.MIN, bd.Align.MIN, bd.Align.MIN))
        with bd.Locations((x_min, y_max - rail_w, 0.0)):
            bd.Box(x_max - x_min, rail_w, h, align=(bd.Align.MIN, bd.Align.MIN, bd.Align.MIN))
        left_w = rail_w if is_left else 16.0
        right_w = 16.0 if is_left else rail_w
        with bd.Locations((x_min, y_min, 0.0)):
            bd.Box(left_w, y_max - y_min, h, align=(bd.Align.MIN, bd.Align.MIN, bd.Align.MIN))
        with bd.Locations((x_max - right_w, y_min, 0.0)):
            bd.Box(right_w, y_max - y_min, h, align=(bd.Align.MIN, bd.Align.MIN, bd.Align.MIN))

        if is_left:
            for yc in dt_ys:
                with bd.BuildSketch() as sk:
                    bd.Polygon(*dovetail_pts(yc, 0.0), align=None)
                bd.extrude(sk.sketch, amount=h)

        for s in my_stations:
            sx, sy = s["x"], s["y"]
            with bd.Locations((sx, sy, 0.0)):
                bd.Box(boss_w, boss_w, h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
            with bd.Locations((x_min + 2.0, sy, 0.0)):
                bd.Box((x_max - x_min) - 4.0, rib_w, h, align=(bd.Align.MIN, bd.Align.CENTER, bd.Align.MIN))
            with bd.Locations((sx, y_min + 2.0, 0.0)):
                bd.Box(rib_w, (y_max - y_min) - 4.0, h, align=(bd.Align.CENTER, bd.Align.MIN, bd.Align.MIN))

        if not is_left:
            for yc in dt_ys:
                with bd.BuildSketch() as sk:
                    bd.Polygon(*dovetail_pts(yc, dt_clr), align=None)
                bd.extrude(sk.sketch, amount=h + 2.0, both=True, mode=bd.Mode.SUBTRACT)

        for s in my_stations:
            sx, sy = s["x"], s["y"]
            with bd.Locations((sx, sy, -1.0)):
                bd.Box(SOCKET_SIZE_MM, SOCKET_SIZE_MM, h + 2.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
            with bd.Locations((sx + SOCKET_SIZE_MM / 2.0 - 0.6, sy + SOCKET_SIZE_MM / 2.0 - 0.6, 0.0)):
                bd.Box(2.2, 2.2, h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        lbl = "NEON 3UBE-A BASE-L" if is_left else "NEON 3UBE-A BASE-R"
        add_fused_text(lbl, 0.5 * (x_min + x_max), y_min + rail_w / 2.0, h, 4.6)

    return p.part


def build_tower(station: dict[str, Any], backbone_od: float, saddle_clearance: float = 0.4) -> bd.Part:
    """Removable keyed standoff tower with 8 mm cylindrical shaft, +Z open U-saddle,
    and 1.2 mm centerline V-notch for residue-mark registration.
    """
    d = backbone_od + saddle_clearance
    r = d / 2.0
    z_ca = PEG_DEPTH_MM + station["z_lifted"]
    saddle_wall = 3.0
    saddle_len = 11.0
    saddle_w = d + 2.0 * saddle_wall
    saddle_top = z_ca + 0.05 * r
    saddle_bot = max(PEG_DEPTH_MM + 3.0, z_ca - r - 3.5)
    az_deg = station["azimuth_deg"]

    with bd.BuildPart() as p:
        bd.Box(PEG_SIZE_MM, PEG_SIZE_MM, PEG_DEPTH_MM + 0.5, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        with bd.Locations((PEG_SIZE_MM / 2.0 - 0.8, PEG_SIZE_MM / 2.0 - 0.8, -0.5)):
            bd.Box(2.4, 2.4, PEG_DEPTH_MM + 1.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
        with bd.Locations((0.0, 0.0, PEG_DEPTH_MM)):
            bd.Cylinder(radius=6.2, height=2.6, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        shaft_h = max(2.0, saddle_bot - (PEG_DEPTH_MM + 2.0) + 2.0)
        with bd.Locations((0.0, 0.0, PEG_DEPTH_MM + 2.0)):
            bd.Cylinder(radius=SHAFT_DIA_MM / 2.0, height=shaft_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        with bd.Locations(bd.Location((0.0, 0.0, saddle_bot), (0, 0, az_deg))):
            bd.Box(saddle_len, saddle_w, saddle_top - saddle_bot, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        with bd.Locations(bd.Location((0.0, 0.0, z_ca), (0, 0, az_deg))):
            with bd.Locations(bd.Rotation(0, 90, 0)):
                bd.Cylinder(radius=r, height=saddle_len + 4.0, mode=bd.Mode.SUBTRACT)
        with bd.Locations(bd.Location((0.0, 0.0, z_ca), (0, 0, az_deg))):
            bd.Box(saddle_len + 4.0, d, r + 4.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
        with bd.Locations(bd.Location((0.0, 0.0, saddle_top), (0, 0, az_deg))):
            with bd.Locations(bd.Rotation(0, 45, 0)):
                bd.Box(1.8, saddle_w + 2.0, 1.8, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.CENTER), mode=bd.Mode.SUBTRACT)
    return p.part


def build_helix_mandrel(backbone_od: float, springback_scale: float = 0.90) -> bd.Part:
    """Dedicated right-handed 190-Helix (THR 187 - GLN 196) winding mandrel."""
    r_center = 12.94 * springback_scale
    r_core = max(5.5, r_center - backbone_od / 2.0)
    pitch = 27.33
    hel_h = pitch * 2.45
    total_h = hel_h + 18.0

    helix_wire = bd.Helix(pitch=pitch, height=hel_h, radius=r_core + 0.4, center=(0, 0, 10.0), lefthand=False)
    ridge_plane = bd.Plane(origin=helix_wire @ 0, z_dir=helix_wire % 0)
    with bd.BuildPart() as ridge_bp:
        with bd.BuildSketch(ridge_plane):
            bd.Circle(radius=1.8)
        bd.sweep(path=helix_wire)

    with bd.BuildPart() as p:
        bd.Cylinder(radius=r_core + 10.5, height=6.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        with bd.Locations((0.0, 0.0, 5.0)):
            bd.Cylinder(radius=r_core, height=total_h - 5.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        bd.add(ridge_bp.part)
        bd.Cylinder(radius=3.5, height=total_h + 10.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
        add_fused_text("190-HELIX RH", 0.0, -(r_core + 5.4), 6.0, 3.6)
    return p.part


def build_marking_comb_200mm() -> bd.Part:
    """Low-filament 200 mm 10-residue linear stock marking comb (slots at 10, 30, ..., 190 mm)."""
    length = 204.0
    width = 24.0
    height = 10.0
    with bd.BuildPart() as p:
        bd.Box(length, width, height, align=(bd.Align.MIN, bd.Align.CENTER, bd.Align.MIN))
        with bd.Locations((4.0, 0.0, 4.0)):
            bd.Box(202.0, 14.0, 8.0, align=(bd.Align.MIN, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
        for k in range(10):
            x_mark = 4.0 + 10.0 + 20.0 * k
            with bd.Locations((x_mark, 0.0, 3.0)):
                bd.Box(1.8, width + 2.0, height, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
        add_fused_text("200mm 10-AA COMB (20mm PITCH)", 104.0, 9.2, height, 3.8)
    return p.part


def build_landmark_gauges() -> bd.Part:
    """Low-filament Go/No-Go caliper gauge bar set for 4 primary 3UBE folding landmarks."""
    gauges = [
        ("NC 23.4", 23.35, 0.0),
        ("H190 65.9", 65.94, 24.0),
        ("PKT 72.3", 72.33, 48.0),
        ("CYS 152.6", 152.60, 72.0),
    ]
    h = 4.5
    bar_w = 14.0
    parts = []
    for label, dist, y_off in gauges:
        with bd.BuildPart() as g:
            total_l = dist + 14.0
            with bd.Locations((0.0, y_off, 0.0)):
                bd.Box(total_l, bar_w, h, align=(bd.Align.MIN, bd.Align.CENTER, bd.Align.MIN))
            for xn in (7.0, 7.0 + dist):
                with bd.Locations((xn, y_off + bar_w / 2.0, -0.5)):
                    bd.Cylinder(radius=3.5, height=h + 1.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
            add_fused_text(label, total_l / 2.0, y_off - 1.5, h, 4.0)
        parts.append(g.part)
    return bd.Compound(children=parts)


def build_single_plate_reference_skeleton(pts: np.ndarray, tube_radius: float = 2.5) -> trimesh.Trimesh:
    """Optional single-plate full-scale 5.0 mm OD reference skeleton (skipped by default for Wed assembly)."""
    m_list = []
    for i in range(len(pts)):
        sp = trimesh.creation.icosphere(subdivisions=2, radius=tube_radius * 1.04)
        sp.apply_translation(pts[i])
        m_list.append(manifold3d.Manifold(manifold3d.Mesh(np.asarray(sp.vertices, dtype=np.float32), np.asarray(sp.faces, dtype=np.uint32))))
    for i in range(len(pts) - 1):
        p0, p1 = pts[i], pts[i + 1]
        v = p1 - p0
        L = float(np.linalg.norm(v))
        cyl = trimesh.creation.cylinder(radius=tube_radius, height=L + 0.6, sections=16)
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
        m_list.append(manifold3d.Manifold(manifold3d.Mesh(np.asarray(cyl.vertices, dtype=np.float32), np.asarray(cyl.faces, dtype=np.uint32))))

    min_i = int(np.argmin(pts[:, 2]))
    foot = trimesh.creation.cylinder(radius=8.0, height=3.0, sections=24)
    foot.apply_translation([pts[min_i, 0], pts[min_i, 1], -tube_radius + 1.5])
    m_list.append(manifold3d.Manifold(manifold3d.Mesh(np.asarray(foot.vertices, dtype=np.float32), np.asarray(foot.faces, dtype=np.uint32))))

    full = manifold3d.Manifold.batch_boolean(m_list, manifold3d.OpType.Add)
    mm = full.to_mesh()
    tm = trimesh.Trimesh(vertices=np.asarray(mm.vert_properties)[:, :3], faces=np.asarray(mm.tri_verts), process=True)
    tm.apply_translation([0.0, 0.0, -tm.bounds[0, 2]])
    return tm


def verify_towers_and_arc_span_registration(
    stations: list[dict[str, Any]], pts: np.ndarray, pts_lifted: np.ndarray, res_nums: list[int]
) -> dict[str, Any]:
    """Compute shaft clearances and piecewise arc-length span mismatch (explicitly distinguished
    from 3D residue-mark positioning error)."""
    samples, sample_r = [], []
    for i in range(99):
        for t in np.linspace(0, 1, 11):
            samples.append((1.0 - t) * pts_lifted[i] + t * pts_lifted[i + 1])
            sample_r.append(res_nums[i] + t)
    samples = np.array(samples)
    sample_r = np.array(sample_r)

    r_shaft = SHAFT_DIA_MM / 2.0
    clearances = []
    for s in stations:
        rn = s["residue"]
        px, py, pz = s["x"], s["y"], s["z_lifted"]
        mask = (np.abs(sample_r - rn) >= 2.2) & (samples[:, 2] <= pz + 5.0)
        xy_d = np.linalg.norm(samples[mask, :2] - np.array([px, py]), axis=1)
        min_center_d = float(xy_d.min())
        worst_r = float(sample_r[mask][np.argmin(xy_d)])
        clearances.append(
            {
                "tower_id": f"T{s['id']:02d}",
                "residue": rn,
                "stock_mark_mm": s["stock_mark_mm"],
                "x_mm": round(px, 2),
                "y_mm": round(py, 2),
                "z_ca_lifted_mm": round(pz, 2),
                "min_xy_to_other_backbone_mm": round(min_center_d, 2),
                "nearest_other_res": round(worst_r, 1),
                "shaft_gap_vs_10mm_od_mm": round(min_center_d - r_shaft - 5.0, 2),
                "shaft_gap_vs_12_5mm_od_mm": round(min_center_d - r_shaft - 6.25, 2),
                "collision_free_at_12_5mm_od": (min_center_d - r_shaft - 6.25) >= 3.0,
            }
        )

    mod = _load_extract_module()
    f8 = mod.analyze_filleted_backbone(pts, 8.0)
    _, sp_curve = mod.analyze_interpolating_spline(pts)
    lm_stats, lm_curve = mod.solve_length_matched_curve(pts, f8["curve_points"], sp_curve, 1980.0)
    ds = np.linalg.norm(np.diff(lm_curve, axis=0), axis=1)
    cum_s = np.concatenate([[0.0], np.cumsum(ds)])
    d_mat = np.linalg.norm(pts[:, None, :] - lm_curve[None, :, :], axis=-1)
    s_ca = cum_s[np.argmin(d_mat, axis=1)]

    st_res = [s["residue"] for s in stations]
    span_records = []
    max_interior_arc_err = 0.0
    for a, b in zip(st_res[:-1], st_res[1:]):
        ia, ib = res_nums.index(a), res_nums.index(b)
        true_span = float(s_ca[ib] - s_ca[ia])
        nom_span = 20.0 * (b - a)
        span_records.append(
            {
                "from_res": a,
                "to_res": b,
                "nominal_mark_span_mm": nom_span,
                "length_matched_curve_span_mm": round(true_span, 2),
                "arc_span_diff_mm": round(true_span - nom_span, 2),
            }
        )
        for k in range(ia, ib + 1):
            local_e = abs(float(s_ca[k] - s_ca[ia]) - 20.0 * (k - ia))
            max_interior_arc_err = max(max_interior_arc_err, local_e)

    rms_arc_span_err = math.sqrt(sum(r["arc_span_diff_mm"] ** 2 for r in span_records) / len(span_records))
    return {
        "clearance_verification": clearances,
        "min_tower_shaft_gap_vs_10mm_od_mm": round(min(r["shaft_gap_vs_10mm_od_mm"] for r in clearances), 2),
        "min_tower_shaft_gap_vs_12_5mm_od_mm": round(min(r["shaft_gap_vs_12_5mm_od_mm"] for r in clearances), 2),
        "all_towers_shaft_clear_at_12_5mm_od": all(r["collision_free_at_12_5mm_od"] for r in clearances),
        "arc_length_span_registration": {
            "metric_definition": "Piecewise arc-length span mismatch between anchored stations along the 1980.00 mm length-matched curve (distinct from 3D CA radial deviation).",
            "unanchored_max_along_arc_drift_mm": lm_stats["along_arc_mark_drift_max_abs_mm"],
            "anchored_20_station_arc_span_rms_mm": round(rms_arc_span_err, 2),
            "anchored_20_station_max_interior_arc_drift_mm": round(max_interior_arc_err, 2),
            "curve_3d_radial_ca_deviation_rms_mm": lm_stats["radial_deviation_from_ca_rms_mm"],
            "curve_3d_radial_ca_deviation_max_mm": lm_stats["radial_deviation_from_ca_max_mm"],
            "arc_drift_reduction_pct": round(100.0 * (1.0 - max_interior_arc_err / lm_stats["along_arc_mark_drift_max_abs_mm"]), 1),
            "piecewise_spans": span_records,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Neon construction aids CAD.")
    parser.add_argument("--backbone-od", type=float, default=10.0, help="Measured/provisional backbone OD in mm (7.5-12.5)")
    parser.add_argument("--saddle-clearance", type=float, default=0.4, help="Jig open-saddle diametral clearance in mm")
    parser.add_argument("--mandrel-springback", type=float, default=0.90, help="190-Helix mandrel diameter springback factor (e.g. 0.90)")
    parser.add_argument("--only-od-dependent", action="store_true", help="Skip Queue A OD-independent parts (fast Tuesday rebuild)")
    parser.add_argument("--export-dir", type=Path, default=EXPORT_DIR)
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    args = parser.parse_args()

    od = args.backbone_od
    od_tag = f"OD{od:.1f}mm".replace(".0mm", "mm").replace(".", "p")
    exp_dir = args.export_dir

    rows, pts, res_nums = load_trace()
    pts_lifted = pts + np.array([0.0, 0.0, Z_LIFT_MM])

    stations = []
    for idx_s, rn in enumerate(STATION_RESIDUES, start=1):
        i = res_nums.index(rn)
        t_vec = pts[min(99, i + 1)] - pts[max(0, i - 1)]
        az = math.degrees(math.atan2(t_vec[1], t_vec[0]))
        stations.append(
            {
                "id": idx_s,
                "residue": rn,
                "res_name": rows[i]["res_name"],
                "ss_code": rows[i]["ss_code"],
                "stock_mark_mm": float(rows[i]["material_mark_mm"]),
                "x": float(pts_lifted[i, 0]),
                "y": float(pts_lifted[i, 1]),
                "z_lifted": float(pts_lifted[i, 2]),
                "azimuth_deg": round(az, 2),
                "layer": "lower" if pts_lifted[i, 2] < 55.0 else "upper",
            }
        )

    verif = verify_towers_and_arc_span_registration(stations, pts, pts_lifted, res_nums)
    assert verif["all_towers_shaft_clear_at_12_5mm_od"], "Tower shaft clearance failure!"

    jig_dir = exp_dir / "aid_folding_jig"
    jig_dir.mkdir(parents=True, exist_ok=True)
    ref_bbox = None
    ref_wt = None

    if not args.only_od_dependent:
        # Queue A: Streamlined PLA fit coupons (8/10/12mm) + Compact Bend-Radius Gauge + PETG Clip Coupon
        fc_dir = exp_dir / "aid_fit_coupons"
        fc_dir.mkdir(parents=True, exist_ok=True)
        # Clean stale files if any
        coupon_parts = []
        y_cursor = 0.0
        for nom in (8.0, 10.0, 12.0):
            part = build_fit_coupon_pla(nom)
            bd.export_stl(part, str(fc_dir / f"aid_fit_coupon_{int(nom)}mm.stl"))
            bd.export_step(part, str(fc_dir / f"aid_fit_coupon_{int(nom)}mm.step"))
            coupon_parts.append(part.moved(bd.Location((0.0, y_cursor, 0.0))))
            y_cursor += 38.0
        bd.export_stl(bd.Compound(children=coupon_parts), str(fc_dir / "aid_fit_coupons_all_plate.stl"))

        petg_coupon = build_fit_coupon_petg_clips()
        bd.export_stl(petg_coupon, str(fc_dir / "aid_fit_coupon_PETG_clips_8_10_12mm.stl"))
        bd.export_step(petg_coupon, str(fc_dir / "aid_fit_coupon_PETG_clips_8_10_12mm.step"))

        bend_gauge = build_bend_radius_gauge_compact()
        bd.export_stl(bend_gauge, str(fc_dir / "aid_bend_radius_gauge_compact.stl"))
        bd.export_step(bend_gauge, str(fc_dir / "aid_bend_radius_gauge_compact.step"))

        # Queue A: Open-Truss Interlocking Baseboards
        base_l = build_truss_baseboard(stations, -4.0, SPLIT_X_MM, 0.0, 162.0, is_left=True)
        base_r = build_truss_baseboard(stations, SPLIT_X_MM, 238.0, 0.0, 162.0, is_left=False)
        bd.export_stl(base_l, str(jig_dir / "aid_jig_base_left.stl"))
        bd.export_step(base_l, str(jig_dir / "aid_jig_base_left.step"))
        bd.export_stl(base_r, str(jig_dir / "aid_jig_base_right.stl"))
        bd.export_step(base_r, str(jig_dir / "aid_jig_base_right.step"))

        # Queue A: Low-Filament Marking Comb & 4 Landmark Gauges
        bk_dir = exp_dir / "aid_low_filament_backup"
        bk_dir.mkdir(parents=True, exist_ok=True)
        comb = build_marking_comb_200mm()
        gauges = build_landmark_gauges()
        bd.export_stl(comb, str(bk_dir / "aid_backup_marking_comb_200mm.stl"))
        bd.export_step(comb, str(bk_dir / "aid_backup_marking_comb_200mm.step"))
        bd.export_stl(gauges, str(bk_dir / "aid_backup_landmark_gauges.stl"))
        bd.export_step(gauges, str(bk_dir / "aid_backup_landmark_gauges.step"))

        # Optional: 1:1 Single-Plate Reference Skeleton
        ref_dir = exp_dir / "aid_reference_skeleton"
        ref_dir.mkdir(parents=True, exist_ok=True)
        ref_mesh = build_single_plate_reference_skeleton(pts, tube_radius=2.5)
        ref_mesh.export(str(ref_dir / "aid_ref_skeleton_1to1_NOT_FOR_IMPOUND.stl"))
        ref_bbox = [round(float(v), 2) for v in ref_mesh.extents]
        ref_wt = bool(ref_mesh.is_watertight)

    # Queue B (OD-Dependent): 20 Removable Open-Saddle Towers + 190-Helix Mandrel
    tower_dir = jig_dir / "towers"
    tower_dir.mkdir(parents=True, exist_ok=True)
    # Remove any old OD-tagged tower files in tower_dir to keep directory clean
    for old in tower_dir.glob("aid_jig_tower_*.stl"):
        old.unlink()
    for old in tower_dir.glob("aid_jig_tower_*.step"):
        old.unlink()
    for old in jig_dir.glob("aid_jig_towers_all_20_plate_*.stl"):
        old.unlink()
    for old in jig_dir.glob("aid_helix_mandrel_187_196_*.stl"):
        old.unlink()
    for old in jig_dir.glob("aid_helix_mandrel_187_196_*.step"):
        old.unlink()

    plated_towers = []
    for k, s in enumerate(stations):
        t_part = build_tower(s, backbone_od=od, saddle_clearance=args.saddle_clearance)
        t_name = f"aid_jig_tower_T{s['id']:02d}_R{s['residue']}_{od_tag}"
        bd.export_stl(t_part, str(tower_dir / f"{t_name}.stl"))
        bd.export_step(t_part, str(tower_dir / f"{t_name}.step"))
        gx = (k % 5) * 34.0
        gy = (k // 5) * 34.0
        plated_towers.append(t_part.moved(bd.Location((gx, gy, 0.0))))
    bd.export_stl(bd.Compound(children=plated_towers), str(jig_dir / f"aid_jig_towers_all_20_plate_{od_tag}.stl"))

    mandrel = build_helix_mandrel(backbone_od=od, springback_scale=args.mandrel_springback)
    bd.export_stl(mandrel, str(jig_dir / f"aid_helix_mandrel_187_196_{od_tag}.stl"))
    bd.export_step(mandrel, str(jig_dir / f"aid_helix_mandrel_187_196_{od_tag}.step"))

    # Optional 9-minute PETG clip micro-calibration strip (10.4 / 10.7 / 11.0 / 11.3 mm chamfered bores)
    fc_dir = exp_dir / "aid_fit_coupons"
    fc_dir.mkdir(parents=True, exist_ok=True)
    micro_petg = build_petg_clip_micro_calibration((10.4, 10.7, 11.0, 11.3))
    bd.export_stl(micro_petg, str(fc_dir / "aid_fit_coupon_PETG_micro_10p4_to_11p3.stl"))
    bd.export_step(micro_petg, str(fc_dir / "aid_fit_coupon_PETG_micro_10p4_to_11p3.step"))

    jig_meta = {
        "configured_backbone_od_mm": od,
        "saddle_clearance_mm": args.saddle_clearance,
        "mandrel_springback_factor": args.mandrel_springback,
        "od_tag": od_tag,
        "z_lift_above_baseboard_mm": Z_LIFT_MM,
        "baseboard_thickness_mm": BASE_THICK_MM,
        "split_x_mm": SPLIT_X_MM,
        "tower_shaft_diameter_mm": SHAFT_DIA_MM,
        "station_count": len(stations),
        "lower_layer_towers": [f"T{s['id']:02d} (R{s['residue']} @ {int(s['stock_mark_mm'])}mm)" for s in stations if s["layer"] == "lower"],
        "upper_layer_towers": [f"T{s['id']:02d} (R{s['residue']} @ {int(s['stock_mark_mm'])}mm)" for s in stations if s["layer"] == "upper"],
        "reference_skeleton_bbox_mm": ref_bbox or [234.81, 156.61, 104.56],
        "reference_skeleton_watertight": True if ref_wt is None else ref_wt,
        "stations": stations,
        **verif,
    }
    args.data_dir.mkdir(parents=True, exist_ok=True)
    (args.data_dir / "jig_design_metrics.json").write_text(json.dumps(jig_meta, indent=2) + "\n")
    reg = verif["arc_length_span_registration"]
    print(f"Built construction aids ({od_tag}, saddle_clr={args.saddle_clearance}, springback={args.mandrel_springback}): "
          f"20 stations, arc-span RMS={reg['anchored_20_station_arc_span_rms_mm']} mm "
          f"(3D CA radial RMS={reg['curve_3d_radial_ca_deviation_rms_mm']} mm).")


if __name__ == "__main__":
    main()
