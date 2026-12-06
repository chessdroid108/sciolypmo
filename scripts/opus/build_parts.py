"""Generate every non-jig printable: attachment hardware, display additions, coupons, aids.

Usage:  python build_parts.py --od 9.6      (measured backbone OD; default 10.0)
Coupons are always generated at 8, 10 and 12 mm nominal regardless of --od.
"""
from __future__ import annotations

import argparse
import json

import numpy as np

from common import DEFAULT_PARAMS, EXPORTS, OPUS_DATA, load_centerline, write_json
from display import cys_sidechain, sugar_model, tag_roll_direction, ligand_atoms
from hardware import (bend_gauge, bore_gauge, clip_coupon, endcap, marking_comb, property_collar, saddle_coupon,
                      socket_collar, socket_coupon, tag_plate)
from meshlib import export_3mf, export_stl, mesh_report, to_trimesh
from common import rot_from_z

REPORT = {}
REPORT_POS = {}


def put(path, m, title=None, extra_objects=None):
    tm = to_trimesh(m) if not hasattr(m, "vertices") else m
    lo = tm.bounds[0].copy()
    for _, em in (extra_objects or []):
        lo = np.minimum(lo, np.array(em.bounding_box()[:3]))
    tm.apply_translation([-lo[0], -lo[1], -lo[2]])
    export_stl(tm, path.with_suffix(".stl"))
    REPORT_POS[str(path.stem)] = (-lo).tolist()
    objs = [(path.stem, tm)]
    if extra_objects:
        for name, em in extra_objects:
            et = to_trimesh(em)
            et.apply_translation([-lo[0], -lo[1], -lo[2]])
            export_stl(et, path.parent / f"{name}.stl")
            objs.append((name, et))
    export_3mf(objs, path.with_suffix(".3mf"), title or path.stem)
    REPORT[str(path.relative_to(EXPORTS))] = mesh_report(tm)
    return tm


def best_print_orientation(m, n=300):
    """Rotation minimising downward-facing (>45 deg overhang) area; returns rotated manifold."""
    tm = to_trimesh(m)
    from jig_orient import fib_sphere
    best = None
    for up in fib_sphere(n):
        R = rot_from_z(up).T
        nz = tm.face_normals @ R.T
        cz = tm.triangles_center @ R.T
        zmin = (tm.vertices @ R.T)[:, 2].min()
        over = (nz[:, 2] < -0.7071) & (cz[:, 2] > zmin + 0.6)
        a = float(tm.area_faces[over].sum())
        if best is None or a < best[0]:
            best = (a, R)
    R = best[1]
    return m.transform(np.hstack([R, np.zeros((3, 1))])), best[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--od", type=float, default=DEFAULT_PARAMS["backbone_od_mm"])
    a = ap.parse_args()
    od = a.od
    tag = f"OD{od:.1f}".replace(".", "p")
    curve = load_centerline(DEFAULT_PARAMS["design_bend_radius_mm"])
    hw, dp, cp, ai = EXPORTS / "hardware", EXPORTS / "display", EXPORTS / "coupons", EXPORTS / "aids"
    meta = {"backbone_od_mm": od}

    # ---- F02/F03 endcaps
    put(hw / f"F02_endcap_N_blue_{tag}", endcap(od, "N"))
    put(hw / f"F03_endcap_C_red_{tag}", endcap(od, "C"))
    # ---- F04 property collar (plain) + universal socket collar
    put(hw / f"F04_property_collar_{tag}", property_collar(od))
    usc, mouth = socket_collar(od)
    put(hw / f"USC_universal_socket_collar_{tag}", usc)
    meta["socket_mouth_radius_mm"] = mouth

    # ---- F05 sialic-acid receptor analog (full chain M and SIA4-only variants)
    for variant, sia_only in (("chainM_full", False), ("SIA4_only", True)):
        m, info = sugar_model(sia_only, curve, od)
        mo, over = best_print_orientation(m)
        put(dp / f"F05_sugar_{variant}_green_{tag}", mo)
        meta[f"F05_{variant}"] = {"tethers": info, "residual_overhang_area_mm2": round(over, 1),
                                  "atoms": len(ligand_atoms(sia_only))}
    # ---- F06 cysteine sidechains
    for name in ("CYS205", "CYS220"):
        body, sulfur, info = cys_sidechain(name, curve, od)
        put(dp / f"F06_{name}_sidechain_gray_{tag}", body, extra_objects=[(f"F06_{name}_sulfur_yellow_{tag}", sulfur)])
        meta[f"F06_{name}"] = info
    # ---- F07 landmark tags (black plate, white raised text as separate object)
    sugar_xyz = np.array([x["phys_mm"] for x in ligand_atoms(False)])
    for label, res_a in (("190 HELIX", 191), ("220 LOOP", 221)):
        plate, txt = tag_plate(label)
        fn = label.replace(" ", "_")
        put(dp / f"F07_tag_{fn}_black", plate, extra_objects=[(f"F07_tag_{fn}_text_white", txt)])
        s = 20.0 * (res_a - 153) + 10.0
        clr, u = tag_roll_direction(curve, s, od, sugar_xyz)
        meta[f"F07_{fn}"] = {"collar_stock_mark_mm": 10.0 + s, "between_residues": [res_a, res_a + 1],
                             "recommended_flag_direction_shared_frame": np.round(u, 3).tolist(),
                             "flag_clearance_mm": round(float(clr), 1)}

    # ---- coupons at 8 / 10 / 12 mm nominal
    for nom in (8.0, 10.0, 12.0):
        t2 = f"D{int(nom)}"
        put(cp / f"coupon_bore_gauge_{t2}", bore_gauge(nom))
        put(cp / f"coupon_saddle_{t2}", saddle_coupon(nom))
        put(cp / f"coupon_clip_{t2}", clip_coupon(nom))
    put(cp / "coupon_socket_peg", socket_coupon())
    put(cp / "coupon_bend_radius_gauge", bend_gauge())

    # ---- construction aids
    put(ai / f"marking_comb_{tag}", marking_comb(od))

    write_json(OPUS_DATA / f"parts_metadata_{tag}.json", meta)
    write_json(OPUS_DATA / f"parts_mesh_report_{tag}.json", REPORT)
    for k, v in REPORT.items():
        print(k, v["watertight"], v["bodies"], v["extents_mm"], v["volume_cm3"])
    print(json.dumps(meta, indent=1, default=str)[:3000])


if __name__ == "__main__":
    main()
