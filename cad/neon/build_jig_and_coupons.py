#!/usr/bin/env python3
"""Parametric CAD generator for Neon's independent 2027 Protein Modeling C
construction aids (prefix: aid_ — NEVER impounded).

Generates watertight, 2-manifold, Bambu Lab P1S-ready STL + STEP files:
  1. Fit Coupon Kit (8.0, 10.0, 12.0 mm nominal OD x 4 clearances: +0.0, +0.2, +0.4, +0.6 mm)
  2. Modular Open-Saddle Folding Jig (configurable --backbone-od, default 10.0 mm):
       - Two lightweight open-truss interlocking baseboards (Left & Right, split at X=116 mm)
       - 20 collision-verified removable open-saddle towers (8 mm cylindrical shaft,
         keyed square bottom peg, +Z zero-trap U-saddle with 1.2 mm CA mark V-notch)
  3. Dedicated Right-Handed 190-Helix Winding Mandrel (THR 187 - GLN 196, true helical B-rep rib)
  4. Low-Filament Backup Kit: 200 mm 10-residue Marking Comb + 4 Go/No-Go Landmark Gauges
  5. Single-Piece Full-Scale 5.0 mm Construction-Aid Reference Skeleton (fits 1 P1S plate!)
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

# 20 collision-verified straight-drop station residues (>= 3.0 mm air gap @ 12.5 mm max OD; >= 15 mm socket pitch)
STATION_RESIDUES = [
    156, 165, 174, 181, 187, 191, 196, 200, 205, 209,
    213, 217, 220, 224, 228, 232, 236, 240, 244, 248,
]
Z_LIFT_MM = 15.0        # Protein min CA Z sits 15.0 mm above baseboard top face
BASE_THICK_MM = 7.0     # Rigid open-truss PLA baseboard thickness
SPLIT_X_MM = 116.0      # Clean socket-free split corridor (T02 at 104.8, T16 at 127.6)
SOCKET_SIZE_MM = 8.4    # Baseboard square socket width (+0.2 mm/side clearance for 8.0 mm peg)
PEG_SIZE_MM = 8.0       # Tower square bottom peg width
PEG_DEPTH_MM = 6.5      # Socket engagement depth
SHAFT_DIA_MM = 8.0      # Cylindrical tower shaft OD (maximizes radial clearance, cuts filament 21%)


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
    """Emboss text sunk 0.35 mm into top face so OpenCASCADE always fuses into 1 single shell."""
    sink = 0.35
    with bd.Locations((x, y, z_top - sink)):
        with bd.BuildSketch() as sk:
            bd.Text(text, font_size=font_size)
        bd.extrude(sk.sketch, amount=sink + raise_h)


def build_fit_coupon(nominal_od: float, clearances: tuple[float, ...] = (0.0, 0.2, 0.4, 0.6)) -> bd.Part:
    """Compact test bar with 4 open U-saddles (jig cradle test) and 4 snap C-clips (attachment test)."""
    pitch = nominal_od + 12.0
    n = len(clearances)
    bar_len = pitch * n + 8.0
    bar_w = 18.0
    bar_h = 5.0
    clip_h = 8.0

    with bd.BuildPart() as p:
        bd.Box(bar_len, bar_w, bar_h, align=(bd.Align.MIN, bd.Align.CENTER, bd.Align.MIN))
        for i, clr in enumerate(clearances):
            cx = 4.0 + (i + 0.5) * pitch
            d = nominal_od + clr
            r = d / 2.0
            # Open U-saddle block on top (sunk 1 mm into spine for clean single-shell fusion)
            saddle_h = r * 0.9 + 4.0
            saddle_w = d + 5.0
            with bd.Locations((cx, 0.0, bar_h - 1.0)):
                bd.Box(saddle_w, 10.0, saddle_h + 1.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
            cz = bar_h + saddle_h
            with bd.Locations((cx, 0.0, cz)):
                with bd.Locations(bd.Rotation(90, 0, 0)):
                    bd.Cylinder(radius=r, height=14.0, mode=bd.Mode.SUBTRACT)

            # Snap C-clip ring extending on -Y side
            ring_r_out = r + 2.4
            ring_cy = -(bar_w / 2.0 + ring_r_out - 2.0)
            with bd.Locations((cx, ring_cy, 0.0)):
                bd.Cylinder(radius=ring_r_out, height=clip_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
                bd.Cylinder(radius=r, height=clip_h + 2.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
            mouth_w = d * 0.78
            with bd.Locations((cx, ring_cy - ring_r_out * 0.85, -1.0)):
                bd.Box(mouth_w, ring_r_out * 1.4, clip_h + 2.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)

        add_fused_text(f"D{int(nominal_od)} +0/.2/.4/.6", bar_len / 2.0, bar_w / 2.0 - 2.6, bar_h, 3.8)
    return p.part


def build_truss_baseboard(
    stations: list[dict[str, Any]],
    x_min: float,
    x_max: float,
    y_min: float,
    y_max: float,
    is_left: bool,
) -> bd.Part:
    """Lightweight open-truss baseboard with perimeter rails, socket bosses, cross-ribs, and dovetail joinery."""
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
        # 1. Perimeter frame (4 connected rails)
        # Bottom & top horizontal rails
        with bd.Locations((x_min, y_min, 0.0)):
            bd.Box(x_max - x_min, rail_w, h, align=(bd.Align.MIN, bd.Align.MIN, bd.Align.MIN))
        with bd.Locations((x_min, y_max - rail_w, 0.0)):
            bd.Box(x_max - x_min, rail_w, h, align=(bd.Align.MIN, bd.Align.MIN, bd.Align.MIN))
        # Left & right vertical rails (wider spine on the dovetail split edge!)
        left_w = rail_w if is_left else 16.0
        right_w = 16.0 if is_left else rail_w
        with bd.Locations((x_min, y_min, 0.0)):
            bd.Box(left_w, y_max - y_min, h, align=(bd.Align.MIN, bd.Align.MIN, bd.Align.MIN))
        with bd.Locations((x_max - right_w, y_min, 0.0)):
            bd.Box(right_w, y_max - y_min, h, align=(bd.Align.MIN, bd.Align.MIN, bd.Align.MIN))

        # 2. Dovetail tenons (left) or mortise reinforcement (right)
        if is_left:
            for yc in dt_ys:
                with bd.BuildSketch() as sk:
                    bd.Polygon(*dovetail_pts(yc, 0.0), align=None)
                bd.extrude(sk.sketch, amount=h)

        # 3. Socket bosses + orthogonal truss ribs tying every socket cleanly to perimeter rails
        for s in my_stations:
            sx, sy = s["x"], s["y"]
            # Boss around socket
            with bd.Locations((sx, sy, 0.0)):
                bd.Box(boss_w, boss_w, h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
            # Horizontal rib spanning from x_min+2 to x_max-2 at Y = sy
            with bd.Locations((x_min + 2.0, sy, 0.0)):
                bd.Box((x_max - x_min) - 4.0, rib_w, h, align=(bd.Align.MIN, bd.Align.CENTER, bd.Align.MIN))
            # Vertical rib spanning from y_min+2 to y_max-2 at X = sx
            with bd.Locations((sx, y_min + 2.0, 0.0)):
                bd.Box(rib_w, (y_max - y_min) - 4.0, h, align=(bd.Align.CENTER, bd.Align.MIN, bd.Align.MIN))

        # 4. Subtract dovetail mortises on right baseboard
        if not is_left:
            for yc in dt_ys:
                with bd.BuildSketch() as sk:
                    bd.Polygon(*dovetail_pts(yc, dt_clr), align=None)
                bd.extrude(sk.sketch, amount=h + 2.0, both=True, mode=bd.Mode.SUBTRACT)

        # 5. Cut keyed square through-sockets + polarity corner rib
        for s in my_stations:
            sx, sy = s["x"], s["y"]
            with bd.Locations((sx, sy, -1.0)):
                bd.Box(SOCKET_SIZE_MM, SOCKET_SIZE_MM, h + 2.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
            # Polarity corner key rib at (+X, +Y) corner of socket (fused cleanly into boss!)
            with bd.Locations((sx + SOCKET_SIZE_MM / 2.0 - 0.6, sy + SOCKET_SIZE_MM / 2.0 - 0.6, 0.0)):
                bd.Box(2.2, 2.2, h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # 6. Fused board ID label on bottom perimeter rail (sunk 0.35 mm -> guaranteed single shell!)
        lbl = "NEON 3UBE-A BASE-L" if is_left else "NEON 3UBE-A BASE-R"
        add_fused_text(lbl, 0.5 * (x_min + x_max), y_min + rail_w / 2.0, h, 4.6)

    return p.part


def build_tower(station: dict[str, Any], backbone_od: float, clearance: float = 0.4) -> bd.Part:
    """Removable keyed standoff tower with 8 mm cylindrical shaft, upward-opening U-saddle,
    and 1.2 mm centerline V-notch for exact 20 mm residue-mark registration.
    """
    d = backbone_od + clearance
    r = d / 2.0
    z_ca = PEG_DEPTH_MM + station["z_lifted"]
    saddle_wall = 3.0
    saddle_len = 11.0
    saddle_w = d + 2.0 * saddle_wall
    saddle_top = z_ca + 0.05 * r  # Strictly <= equator (+Z zero-trap release!)
    saddle_bot = max(PEG_DEPTH_MM + 3.0, z_ca - r - 3.5)
    az_deg = station["azimuth_deg"]

    with bd.BuildPart() as p:
        # 1. Keyed bottom peg (matches baseboard polarity corner rib at +X,+Y)
        bd.Box(PEG_SIZE_MM, PEG_SIZE_MM, PEG_DEPTH_MM + 0.5, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        with bd.Locations((PEG_SIZE_MM / 2.0 - 0.8, PEG_SIZE_MM / 2.0 - 0.8, -0.5)):
            bd.Box(2.4, 2.4, PEG_DEPTH_MM + 1.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)

        # 2. Resting collar flange (sits flush on baseboard top face at z = PEG_DEPTH_MM)
        with bd.Locations((0.0, 0.0, PEG_DEPTH_MM)):
            bd.Cylinder(radius=6.2, height=2.6, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # 3. Cylindrical shaft (8.0 mm OD) overlapping cleanly into collar and saddle block
        shaft_h = max(2.0, saddle_bot - (PEG_DEPTH_MM + 2.0) + 2.0)
        with bd.Locations((0.0, 0.0, PEG_DEPTH_MM + 2.0)):
            bd.Cylinder(radius=SHAFT_DIA_MM / 2.0, height=shaft_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # 4. Top open-U saddle rotated to exact XY tangent azimuth
        with bd.Locations(bd.Location((0.0, 0.0, saddle_bot), (0, 0, az_deg))):
            bd.Box(saddle_len, saddle_w, saddle_top - saddle_bot, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        # Subtract horizontal bore along local tangent X axis
        with bd.Locations(bd.Location((0.0, 0.0, z_ca), (0, 0, az_deg))):
            with bd.Locations(bd.Rotation(0, 90, 0)):
                bd.Cylinder(radius=r, height=saddle_len + 4.0, mode=bd.Mode.SUBTRACT)
        # Ensure open +Z mouth
        with bd.Locations(bd.Location((0.0, 0.0, z_ca), (0, 0, az_deg))):
            bd.Box(saddle_len + 4.0, d, r + 4.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
        # 1.2 mm CA residue-mark registration V-notch across both saddle lips at local X = 0
        with bd.Locations(bd.Location((0.0, 0.0, saddle_top), (0, 0, az_deg))):
            with bd.Locations(bd.Rotation(0, 45, 0)):
                bd.Box(1.8, saddle_w + 2.0, 1.8, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.CENTER), mode=bd.Mode.SUBTRACT)

    return p.part


def build_helix_mandrel(backbone_od: float, springback_scale: float = 0.90) -> bd.Part:
    """Dedicated right-handed 190-Helix (THR 187 - GLN 196) winding mandrel.

    Uses a true continuous B-rep helical swept rib (100% single watertight shell, 0 non-manifold edges).
    Exact PDB helix: R_center = 12.94 mm, pitch = 27.33 mm, +2.33 right-handed turns.
    """
    r_center = 12.94 * springback_scale
    r_core = max(5.5, r_center - backbone_od / 2.0)
    pitch = 27.33
    hel_h = pitch * 2.45  # ~67 mm helix zone covering 187-196
    total_h = hel_h + 18.0

    # Continuous right-handed helical ridge swept around core (embedded 1.0 mm into core for clean fusion)
    helix_wire = bd.Helix(pitch=pitch, height=hel_h, radius=r_core + 0.4, center=(0, 0, 10.0), lefthand=False)
    ridge_plane = bd.Plane(origin=helix_wire @ 0, z_dir=helix_wire % 0)
    with bd.BuildPart() as ridge_bp:
        with bd.BuildSketch(ridge_plane):
            bd.Circle(radius=1.8)
        bd.sweep(path=helix_wire)

    with bd.BuildPart() as p:
        # Base flange
        bd.Cylinder(radius=r_core + 10.5, height=6.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        # Core mandrel cylinder (sunk into flange)
        with bd.Locations((0.0, 0.0, 5.0)):
            bd.Cylinder(radius=r_core, height=total_h - 5.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        # Union continuous right-handed helical guide rib
        bd.add(ridge_bp.part)
        # Central thumb/dowel bore for easy unscrewing
        bd.Cylinder(radius=3.5, height=total_h + 10.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
        # Fused label on base flange
        add_fused_text("190-HELIX RH", 0.0, -(r_core + 5.4), 6.0, 3.6)

    return p.part


def build_marking_comb_200mm() -> bd.Part:
    """Low-filament 200 mm 10-residue linear stock marking comb (slots at 10, 30, ..., 190 mm)."""
    length = 204.0
    width = 24.0
    height = 10.0
    with bd.BuildPart() as p:
        bd.Box(length, width, height, align=(bd.Align.MIN, bd.Align.CENTER, bd.Align.MIN))
        # End stop face at X = 4.0 mm; channel runs X = 4.0..204.0 mm (200.0 mm exact)
        with bd.Locations((4.0, 0.0, 4.0)):
            bd.Box(202.0, 14.0, 8.0, align=(bd.Align.MIN, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
        # 10 exact pen/pencil tick slots at 10, 30, ..., 190 mm from inner stop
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
    """Build a 100% watertight, single-shell full-scale 5.0 mm OD reference skeleton
    fitting on ONE Bambu Lab P1S 256x256x256 mm build plate (no split or glue!).

    Strictly a separate visual construction aid (NEVER impounded).
    """
    m_list = []
    for i in range(len(pts)):
        sp = trimesh.creation.icosphere(subdivisions=2, radius=tube_radius * 1.04)
        sp.apply_translation(pts[i])
        m_list.append(manifold3d.Manifold(manifold3d.Mesh(np.asarray(sp.vertices, dtype=np.float32), np.asarray(sp.faces, dtype=np.uint32))))
    for i in range(len(pts) - 1):
        p0, p1 = pts[i], pts[i + 1]
        v = p1 - p0
        L = float(np.linalg.norm(v))
        # Extend cylinder 0.3 mm into each end sphere to guarantee clean overlap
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

    # Add a small flat underside foot pad under lowest residue (R212, Z=0) for flat bed contact
    min_i = int(np.argmin(pts[:, 2]))
    foot = trimesh.creation.cylinder(radius=8.0, height=3.0, sections=24)
    foot.apply_translation([pts[min_i, 0], pts[min_i, 1], -tube_radius + 1.5])
    m_list.append(manifold3d.Manifold(manifold3d.Mesh(np.asarray(foot.vertices, dtype=np.float32), np.asarray(foot.faces, dtype=np.uint32))))

    full = manifold3d.Manifold.batch_boolean(m_list, manifold3d.OpType.Add)
    mm = full.to_mesh()
    tm = trimesh.Trimesh(vertices=np.asarray(mm.vert_properties)[:, :3], faces=np.asarray(mm.tri_verts), process=True)
    # Shift bottom cleanly to Z = 0.0
    tm.apply_translation([0.0, 0.0, -tm.bounds[0, 2]])
    return tm


def verify_towers_and_registration(
    stations: list[dict[str, Any]], pts: np.ndarray, pts_lifted: np.ndarray, res_nums: list[int]
) -> dict[str, Any]:
    """Numerically verify both shaft-to-backbone clearances and piecewise residue-mark registration error."""
    samples, sample_r = [], []
    for i in range(99):
        for t in np.linspace(0, 1, 11):
            samples.append((1.0 - t) * pts_lifted[i] + t * pts_lifted[i + 1])
            sample_r.append(res_nums[i] + t)
    samples = np.array(samples)
    sample_r = np.array(sample_r)

    r_shaft = SHAFT_DIA_MM / 2.0  # 4.0 mm cylindrical shaft radius
    clearances = []
    for s in stations:
        rn = s["residue"]
        px, py, pz = s["x"], s["y"], s["z_lifted"]
        mask = (np.abs(sample_r - rn) >= 2.2) & (samples[:, 2] <= pz + 5.0)
        xy_d = np.linalg.norm(samples[mask, :2] - np.array([px, py]), axis=1)
        min_center_d = float(xy_d.min())
        worst_r = float(sample_r[mask][np.argmin(xy_d)])
        gap_10 = min_center_d - r_shaft - 5.0
        gap_12_5 = min_center_d - r_shaft - 6.25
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
                "surface_gap_vs_10mm_od_mm": round(gap_10, 2),
                "surface_gap_vs_12_5mm_od_mm": round(gap_12_5, 2),
                "collision_free_at_12_5mm_od": gap_12_5 >= 3.0,
            }
        )

    # Piecewise residue-mark registration accuracy on the length-matched 1980.00 mm smooth curve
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
    max_interior_err = 0.0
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
                "span_diff_mm": round(true_span - nom_span, 2),
            }
        )
        for k in range(ia, ib + 1):
            local_e = abs(float(s_ca[k] - s_ca[ia]) - 20.0 * (k - ia))
            max_interior_err = max(max_interior_err, local_e)

    rms_span_err = math.sqrt(sum(r["span_diff_mm"] ** 2 for r in span_records) / len(span_records))
    return {
        "clearance_verification": clearances,
        "min_tower_surface_gap_vs_10mm_od_mm": round(min(r["surface_gap_vs_10mm_od_mm"] for r in clearances), 2),
        "min_tower_surface_gap_vs_12_5mm_od_mm": round(min(r["surface_gap_vs_12_5mm_od_mm"] for r in clearances), 2),
        "all_towers_collision_free_at_12_5mm_od": all(r["collision_free_at_12_5mm_od"] for r in clearances),
        "residue_mark_registration": {
            "unanchored_max_along_arc_drift_mm": lm_stats["along_arc_mark_drift_max_abs_mm"],
            "anchored_20_station_span_rms_mm": round(rms_span_err, 2),
            "anchored_20_station_max_interior_drift_mm": round(max_interior_err, 2),
            "drift_reduction_pct": round(100.0 * (1.0 - max_interior_err / lm_stats["along_arc_mark_drift_max_abs_mm"]), 1),
            "piecewise_spans": span_records,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Neon folding jig, fit coupons, backup kit, and reference skeleton.")
    parser.add_argument("--backbone-od", type=float, default=10.0, help="Configured nominal backbone OD in mm (7.5-12.5)")
    args = parser.parse_args()
    od = args.backbone_od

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

    verif = verify_towers_and_registration(stations, pts, pts_lifted, res_nums)
    assert verif["all_towers_collision_free_at_12_5mm_od"], "Tower clearance failure!"

    # 1. Fit Coupons (8, 10, 12 mm)
    fc_dir = EXPORT_DIR / "aid_fit_coupons"
    fc_dir.mkdir(parents=True, exist_ok=True)
    coupon_parts = []
    y_cursor = 0.0
    for nom in (8.0, 10.0, 12.0):
        part = build_fit_coupon(nom)
        bd.export_stl(part, str(fc_dir / f"aid_fit_coupon_{int(nom)}mm.stl"))
        bd.export_step(part, str(fc_dir / f"aid_fit_coupon_{int(nom)}mm.step"))
        coupon_parts.append(part.moved(bd.Location((0.0, y_cursor, 0.0))))
        y_cursor += 42.0
    bd.export_stl(bd.Compound(children=coupon_parts), str(fc_dir / "aid_fit_coupons_all_plate.stl"))

    # 2. Open-Truss Interlocking Baseboards + 20 Removable Towers + 190-Helix Mandrel
    jig_dir = EXPORT_DIR / "aid_folding_jig"
    jig_dir.mkdir(parents=True, exist_ok=True)
    base_l = build_truss_baseboard(stations, -4.0, SPLIT_X_MM, 0.0, 162.0, is_left=True)
    base_r = build_truss_baseboard(stations, SPLIT_X_MM, 238.0, 0.0, 162.0, is_left=False)
    bd.export_stl(base_l, str(jig_dir / "aid_jig_base_left.stl"))
    bd.export_step(base_l, str(jig_dir / "aid_jig_base_left.step"))
    bd.export_stl(base_r, str(jig_dir / "aid_jig_base_right.stl"))
    bd.export_step(base_r, str(jig_dir / "aid_jig_base_right.step"))

    tower_dir = jig_dir / "towers"
    tower_dir.mkdir(parents=True, exist_ok=True)
    plated_towers = []
    for k, s in enumerate(stations):
        t_part = build_tower(s, backbone_od=od)
        t_name = f"aid_jig_tower_T{s['id']:02d}_R{s['residue']}_OD{int(round(od))}mm"
        bd.export_stl(t_part, str(tower_dir / f"{t_name}.stl"))
        bd.export_step(t_part, str(tower_dir / f"{t_name}.step"))
        gx = (k % 5) * 34.0
        gy = (k // 5) * 34.0
        plated_towers.append(t_part.moved(bd.Location((gx, gy, 0.0))))
    bd.export_stl(bd.Compound(children=plated_towers), str(jig_dir / f"aid_jig_towers_all_20_plate_OD{int(round(od))}mm.stl"))

    # 3. Right-Handed 190-Helix Winding Mandrel (continuous helical rib)
    mandrel = build_helix_mandrel(backbone_od=od, springback_scale=0.90)
    bd.export_stl(mandrel, str(jig_dir / f"aid_helix_mandrel_187_196_OD{int(round(od))}mm.stl"))
    bd.export_step(mandrel, str(jig_dir / f"aid_helix_mandrel_187_196_OD{int(round(od))}mm.step"))

    # 4. Low-Filament Backup Kit (200 mm Marking Comb + 4 Landmark Gauges)
    bk_dir = EXPORT_DIR / "aid_low_filament_backup"
    bk_dir.mkdir(parents=True, exist_ok=True)
    comb = build_marking_comb_200mm()
    gauges = build_landmark_gauges()
    bd.export_stl(comb, str(bk_dir / "aid_backup_marking_comb_200mm.stl"))
    bd.export_step(comb, str(bk_dir / "aid_backup_marking_comb_200mm.step"))
    bd.export_stl(gauges, str(bk_dir / "aid_backup_landmark_gauges.stl"))
    bd.export_step(gauges, str(bk_dir / "aid_backup_landmark_gauges.step"))

    # 5. Single-Piece Full-Scale 5.0 mm Reference Skeleton (1 P1S plate, zero split!)
    ref_dir = EXPORT_DIR / "aid_reference_skeleton"
    ref_dir.mkdir(parents=True, exist_ok=True)
    ref_mesh = build_single_plate_reference_skeleton(pts, tube_radius=2.5)
    ref_mesh.export(str(ref_dir / "aid_ref_skeleton_1to1_NOT_FOR_IMPOUND.stl"))

    jig_meta = {
        "configured_backbone_od_mm": od,
        "z_lift_above_baseboard_mm": Z_LIFT_MM,
        "baseboard_thickness_mm": BASE_THICK_MM,
        "split_x_mm": SPLIT_X_MM,
        "tower_shaft_diameter_mm": SHAFT_DIA_MM,
        "station_count": len(stations),
        "lower_layer_towers": [f"T{s['id']:02d} (R{s['residue']} @ {int(s['stock_mark_mm'])}mm)" for s in stations if s["layer"] == "lower"],
        "upper_layer_towers": [f"T{s['id']:02d} (R{s['residue']} @ {int(s['stock_mark_mm'])}mm)" for s in stations if s["layer"] == "upper"],
        "reference_skeleton_bbox_mm": [round(float(v), 2) for v in ref_mesh.extents],
        "reference_skeleton_watertight": bool(ref_mesh.is_watertight),
        "stations": stations,
        **verif,
    }
    (DATA_DIR / "jig_design_metrics.json").write_text(json.dumps(jig_meta, indent=2) + "\n")
    print(f"Done! 20 collision-verified towers (min gap @12.5mm OD = +{verif['min_tower_surface_gap_vs_12_5mm_od_mm']} mm), "
          f"mark RMS = {verif['residue_mark_registration']['anchored_20_station_span_rms_mm']} mm "
          f"(down {verif['residue_mark_registration']['drift_reduction_pct']}% from {verif['residue_mark_registration']['unanchored_max_along_arc_drift_mm']} mm). "
          f"Single-plate reference skeleton watertight={ref_mesh.is_watertight}, bbox={jig_meta['reference_skeleton_bbox_mm']}.")


if __name__ == "__main__":
    main()
