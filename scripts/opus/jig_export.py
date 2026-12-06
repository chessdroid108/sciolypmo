"""Assemble, validate and export the two-part folding jig."""
from __future__ import annotations

import argparse
import csv
import math

import numpy as np
import trimesh

from common import EXPORTS, OPUS_DATA, P1S_USABLE_XY, ca_points, point_at_s, write_json
from jig_build import (ray_engine, FOOT_R, PIN_H, PIN_R, RIB_H, RIB_W, TOWER_R, build, foot_pad, rib_solid, ribs_graph)
from meshlib import (M_from_trimesh, Manifold, box, circle_pts, export_3mf, export_stl, hull_pts, mesh_report, text_solid,
                     to_trimesh, union)

TOWER_CLEAR = 3.0


def place_towers(B, n=3):
    curve, dense = B["curve"], B["dense"]
    r = 0.5 * (B["P"]["backbone_od_mm"] + B["P"]["od_tolerance_mm"])
    feet = np.array([s.foot[:2] for s in B["stations"] if s.side])
    lo = np.minimum(dense[:, :2].min(0), feet.min(0))
    hi = np.maximum(dense[:, :2].max(0), feet.max(0))
    # candidate ring of points just outside / on the footprint boundary
    cands = []
    for x in np.linspace(lo[0], hi[0], 25):
        for y in np.linspace(lo[1], hi[1], 25):
            cands.append([x, y])
    cands = np.array(cands)
    d = np.min(np.linalg.norm(cands[:, None, :] - dense[None, ::8, :2], axis=-1), axis=1)
    ok = d >= TOWER_R + r + TOWER_CLEAR
    cands = cands[ok]
    # choose n points maximising triangle area (kinematic stability)
    best, bestA = None, -1
    idx = np.arange(len(cands))
    rng = np.random.default_rng(0)
    for _ in range(4000):
        tri = cands[rng.choice(idx, 3, replace=False)]
        u, v = tri[1] - tri[0], tri[2] - tri[0]
        A = 0.5 * abs(u[0] * v[1] - u[1] * v[0])
        if A > bestA:
            best, bestA = tri, A
    return best


def frame_parts(nodes, z0, h, label_txt=None):
    edges = ribs_graph(nodes, max_len=55.0)
    parts = [rib_solid(nodes[i], nodes[j], z0, h, RIB_W) for i, j in edges]
    parts += [foot_pad(p, z0, h, FOOT_R) for p in nodes]
    return union(parts), edges


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--od", type=float, default=None)
    a = ap.parse_args()
    B = build(a.od, verbose=True)
    P, st = B["P"], B["stations"]
    z_lo, z_hi = B["z_lo"], B["z_hi"]
    towers = B["towers"]
    od_tag = f"OD{P['backbone_od_mm']:.1f}".replace(".", "p")

    # ---------------- base
    base_st = [s for s in st if s.side == "base"]
    bridge_st = [s for s in st if s.side == "bridge"]
    base_nodes = np.vstack([np.array([s.foot[:2] for s in base_st]), towers])
    base_frame, base_edges = frame_parts(base_nodes, z_lo - RIB_H, RIB_H)
    tower_solids = []
    for tx, ty in towers:
        col = Manifold.cylinder(z_hi - (z_lo - RIB_H), TOWER_R, TOWER_R, 48).translate((tx, ty, z_lo - RIB_H))
        pin = Manifold.cylinder(PIN_H - 1.0, PIN_R, PIN_R, 32).translate((tx, ty, z_hi))
        tip = Manifold.cylinder(1.0, PIN_R, PIN_R - 0.8, 32).translate((tx, ty, z_hi + PIN_H - 1.0))
        tower_solids.append(col + pin + tip)
    base = union([base_frame] + tower_solids + [s.solid for s in base_st])
    # nameplate on the frame: fixed text near first tower
    # ---------------- bridge
    br_nodes = np.vstack([np.array([s.foot[:2] for s in bridge_st]), towers])
    br_frame, br_edges = frame_parts(br_nodes, z_hi, RIB_H)
    sockets = []
    for tx, ty in towers:
        boss = Manifold.cylinder(RIB_H + 5.0, TOWER_R + 0.5, TOWER_R + 0.5, 48).translate((tx, ty, z_hi))
        hole = Manifold.cylinder(PIN_H + 6, PIN_R + 0.2, PIN_R + 0.2, 32).translate((tx, ty, z_hi - 1))
        sockets.append((boss, hole))
    bridge = union([br_frame] + [b for b, _ in sockets] + [s.solid for s in bridge_st])
    for _, h in sockets:
        bridge = bridge - h
    # ---------------- labels (engraved into one tower top surface region of frames)
    lab_b = text_solid(f"BASE {od_tag}", 3.2, 0.8)
    lab_r = text_solid(f"BRIDGE {od_tag}", 3.2, 0.8)
    # place on the longest rib midpoints (top surface)
    def long_rib(nodes, edges):
        e = max(edges, key=lambda ij: np.linalg.norm(nodes[ij[0]] - nodes[ij[1]]))
        p0, p1 = nodes[e[0]], nodes[e[1]]
        ang = math.degrees(math.atan2(*(p1 - p0)[::-1]))
        return 0.5 * (p0 + p1), ang
    c, ang = long_rib(base_nodes, base_edges)
    base = base + lab_b.rotate((0, 0, ang)).translate((c[0], c[1], z_lo - 0.2))
    c, ang = long_rib(br_nodes, br_edges)
    # engraved into the frame face seen from above when assembled (the bed face when printed)
    bridge = bridge - lab_r.rotate((0, 0, ang)).translate((c[0], c[1], z_hi + RIB_H - 0.6))

    # remove sub-0.02 mm slivers that become non-manifold after float32 STL rounding
    # snap to float32 (what STL/3MF store) and only then collapse <0.02 mm slivers, so the exported files stay watertight
    base = M_from_trimesh(to_trimesh(base)).simplify(0.02)
    bridge = M_from_trimesh(to_trimesh(bridge)).simplify(0.02)
    # ---------------- validation
    rep = {"od_mm": P["backbone_od_mm"], "design_bend_radius_mm": P["design_bend_radius_mm"],
           "stations_total": 100, "stations_base": len(base_st), "stations_bridge": len(bridge_st),
           "stations_unsupported": [s.residue for s in st if s.side is None]}
    run, mx = 0, 0
    for s in st:
        run = 0 if s.side else run + 1
        mx = max(mx, run)
    rep["max_consecutive_unsupported"] = mx
    sup = [s.s for s in st if s.side]
    rep["max_unsupported_rod_span_mm"] = round(float(np.max(np.diff(sup))), 1)
    rep["min_foreign_gap_measured_od_plus_tol_mm"] = round(min(s.gap_foreign for s in st if s.side), 2)
    rep["min_foreign_gap_at_12p5mm_od_mm"] = round(min(s.gap_max_od for s in st if s.side), 2)
    rep["stations_interfering_at_12p5mm_od"] = [s.residue for s in st if s.side and s.gap_max_od < 0]
    rep["min_own_trough_clearance_mm"] = round(min(s.gap_own for s in st if s.side), 3)
    tilts = [math.degrees(math.acos(abs(s.dir[2]))) for s in st if s.side]
    rep["post_tilt_deg_max"] = round(max(tilts), 1)
    rep["posts_tilted"] = int(sum(t > 1 for t in tilts))
    # rod surface rays
    r = 0.5 * P["backbone_od_mm"] - 0.05
    dense = B["dense"][::4]  # 1 mm
    tang = np.gradient(dense, axis=0)
    tang /= np.linalg.norm(tang, axis=1)[:, None]
    pts = []
    for p, t in zip(dense, tang):
        pts.append(circle_pts(p, t, r, 16))
    pts = np.vstack(pts)
    tb, tr = to_trimesh(base), to_trimesh(bridge)
    def hits(mesh, origins, direction):
        inter = ray_engine(mesh)
        dirs = np.tile(direction, (len(origins), 1))
        return int(np.sum(inter.intersects_any(origins, dirs)))
    rep["extraction_rays"] = int(len(pts))
    rep["model_lift_off_base_ray_hits"] = hits(tb, pts, np.array([0, 0, 1.0]))
    rep["bridge_lift_off_model_ray_hits"] = hits(tr, pts, np.array([0, 0, -1.0]))
    # base <-> bridge interference (static) and lowering path
    inter = base ^ bridge
    rep["base_bridge_static_overlap_mm3"] = round(float(inter.volume()), 3)
    bverts = np.vstack([tb.vertices, trimesh.sample.sample_surface(tb, 40000, seed=1)[0]])
    # lowering the bridge onto the base: a collision needs a bridge surface BELOW a base surface
    rep["bridge_lowering_ray_hits"] = hits(tr, bverts - np.array([0, 0, 0.01]), np.array([0, 0, -1.0]))
    rep["build_rejections"] = B["build_stats"]
    # registration: notch positions vs C-alpha
    ca = ca_points() @ B["Rj"].T + B["tj"]
    err = np.array([np.linalg.norm(s.p - ca[s.idx]) for s in st])
    sup_mask = np.array([s.side is not None for s in st])
    rep["notch_to_CA_error_supported_rms_mm"] = round(float(np.sqrt(np.mean(err[sup_mask] ** 2))), 3)
    rep["notch_to_CA_error_supported_max_mm"] = round(float(err[sup_mask].max()), 3)

    # ---------------- export (print orientation)
    out = EXPORTS / "jig"
    tb_print = tb.copy()
    tb_print.apply_translation(-np.array([*tb_print.bounds[0][:2], tb_print.bounds[0][2]]))
    tr_print = tr.copy()
    tr_print.apply_transform(trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0]))
    tr_print.apply_translation(-tr_print.bounds[0])
    for name, m in (("jig_base", tb_print), ("jig_bridge", tr_print)):
        ext = m.extents
        rep[f"{name}_extents_mm"] = [round(float(e), 1) for e in ext]
        rep[f"{name}_fits_p1s"] = bool(max(ext[:2]) <= P1S_USABLE_XY and ext[2] <= 250)
        rep[f"{name}_mesh"] = mesh_report(m)
        export_stl(m, out / f"{name}_{od_tag}.stl")
        export_3mf([(f"{name}_{od_tag}", m)], out / f"{name}_{od_tag}.3mf", title=f"Opus folding jig {name}")
    # assembly-position meshes for renders / QA (not for printing)
    asm = OPUS_DATA / "jig_assembly"
    asm.mkdir(parents=True, exist_ok=True)
    tb.export(asm / "base_assembly_frame.ply")
    tr.export(asm / "bridge_assembly_frame.ply")
    np.savetxt(asm / "centerline_jig_frame.csv", B["curve"], delimiter=",", header="x,y,z", comments="", fmt="%.4f")
    write_json(OPUS_DATA / "jig_frame_transform.json", {
        "description": "p_jig = R @ p_shared + t (shared Neon physical frame, mm). Base print = jig frame shifted so base min corner at origin.",
        "R": B["Rj"], "t": B["tj"], "up_vector_shared_frame": B["up"], "yaw_deg": B["yaw"],
        "z_base_rib_top": z_lo, "z_bridge_rib_bottom": z_hi, "towers_xy": towers,
        "base_print_offset": (-np.array([*tb.bounds[0][:2], tb.bounds[0][2]])).tolist()})
    with open(OPUS_DATA / "jig_stations.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["residue", "index", "stock_mark_mm", "support", "jig_x", "jig_y", "jig_z", "notch_to_CA_mm",
                    "post_tilt_deg", "own_clear_mm", "foreign_gap_mm", "gap_at_12p5_od_mm"])
        for s, e in zip(st, err):
            w.writerow([s.residue, s.idx + 1, 10 + 20 * s.idx, s.side or "free", *np.round(s.p, 2), round(float(e), 2),
                        round(math.degrees(math.acos(abs(s.dir[2]))), 1) if s.side else "",
                        round(s.gap_own, 3) if s.side else "", round(s.gap_foreign, 2) if s.side else "",
                        round(s.gap_max_od, 2) if s.side else ""])
    write_json(OPUS_DATA / f"jig_validation_{od_tag}.json", rep)
    for k, v in rep.items():
        if not isinstance(v, dict):
            print(k, v)


if __name__ == "__main__":
    main()
