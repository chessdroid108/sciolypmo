#!/usr/bin/env python3
"""Dimensional, topological, and visual QA verification for all exported Neon STL files.

Verifies every STL in exports/neon/ for:
  - Watertightness (zero holes)
  - Consistent outward winding & positive volume
  - Strict 2-manifold edges (zero non-manifold edges)
  - Exact expected connected shell count
  - Dimensions (mm) & Bambu Lab P1S 256x256x256 mm build-volume fit

Generates:
  - data/neon/cad_qa_report.json
  - renders/neon/jig_assembly_overview.png
  - renders/neon/cad_parts_gallery.png
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np
import trimesh


EXPORT_DIR = Path("exports/neon")
DATA_DIR = Path("data/neon")
RENDER_DIR = Path("renders/neon")

EXPECTED_MULTI_SHELLS: dict[str, int] = {
    "aid_fit_coupons_all_plate.stl": 3,
    "aid_backup_landmark_gauges.stl": 4,
    "model_F06_cysteine_pair_205_220_plate.stl": 2,
    "model_E_pegs_assortment_10pc_plate.stl": 10,
    "model_E_noncovalent_markers_10pc_plate.stl": 10,
}

EXPECTED_MULTI_SHELL_PREFIXES: tuple[tuple[str, int], ...] = (
    ("aid_jig_towers_all_20_plate_", 20),
    ("model_F04_ca_property_clips_8pack_with_tight_", 8),
    ("model_F04_ca_property_clips_6pack_", 6),
    ("model_F04_ca_property_clips_4pack_", 4),
    ("model_F07_landmark_tags_pair_", 2),
    ("model_E_collars_4pack_", 4),
)


def expected_shell_count(filename: str) -> int:
    if filename in EXPECTED_MULTI_SHELLS:
        return EXPECTED_MULTI_SHELLS[filename]
    for pref, cnt in EXPECTED_MULTI_SHELL_PREFIXES:
        if filename.startswith(pref):
            return cnt
    return 1


def inspect_stl(path: Path) -> dict[str, Any]:
    mesh = trimesh.load(str(path), force="mesh")
    ext = [round(float(v), 2) for v in mesh.extents]
    vol_cm3 = round(float(mesh.volume) / 1000.0, 3)

    edges_sorted = np.sort(mesh.edges, axis=1)
    _, counts = np.unique(edges_sorted, axis=0, return_counts=True)
    non_manifold_edges = int(np.sum(counts != 2))

    bodies = mesh.split(only_watertight=False)
    n_bodies = len(bodies)
    expected = expected_shell_count(path.name)
    shell_ok = (n_bodies == expected)

    # P1S build-volume check (256 x 256 x 256 mm, leaving margin for exclusion zone & brim)
    p1s_fit = (ext[0] <= 245.0 and ext[1] <= 245.0 and ext[2] <= 250.0) or (
        ext[1] <= 245.0 and ext[0] <= 245.0 and ext[2] <= 250.0
    )

    passed = bool(
        mesh.is_watertight
        and mesh.is_winding_consistent
        and mesh.volume > 0.0
        and non_manifold_edges == 0
        and shell_ok
        and p1s_fit
    )
    return {
        "file": str(path),
        "category": "construction_aid" if path.name.startswith("aid_") else "submitted_model_addition",
        "triangles": int(len(mesh.faces)),
        "extents_xyz_mm": ext,
        "volume_cm3": vol_cm3,
        "is_watertight": bool(mesh.is_watertight),
        "is_winding_consistent": bool(mesh.is_winding_consistent),
        "non_manifold_edges": non_manifold_edges,
        "connected_shells": n_bodies,
        "expected_shells": expected,
        "shell_count_ok": shell_ok,
        "fits_p1s_build_plate": p1s_fit,
        "qa_pass": passed,
    }


def render_mesh_panel(ax, stl_path: Path, title: str, color: str = "#4c8bf5", elev: float = 28, azim: float = -48):
    mesh = trimesh.load(str(stl_path), force="mesh")
    verts = mesh.vertices - mesh.bounding_box.centroid
    faces = mesh.faces
    if len(faces) > 6500:
        idx = np.linspace(0, len(faces) - 1, 6500, dtype=int)
        tris = verts[faces[idx]]
    else:
        tris = verts[faces]
    poly = Poly3DCollection(tris, facecolor=color, edgecolor="#1c2430", linewidths=0.05, alpha=0.92)
    ax.add_collection3d(poly)
    ext = mesh.extents
    r = max(ext) * 0.56
    ax.set_xlim(-r, r)
    ax.set_ylim(-r, r)
    ax.set_zlim(-r, r)
    ax.view_init(elev=elev, azim=azim)
    ax.set_title(f"{title}\n{ext[0]:.1f} × {ext[1]:.1f} × {ext[2]:.1f} mm", fontsize=8.3, fontweight="bold")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_zticks([])


def make_jig_assembly_render():
    rows = list(csv.DictReader((DATA_DIR / "residues.csv").open()))
    pts = np.array([[float(r["phys_x_mm"]), float(r["phys_y_mm"]), float(r["phys_z_mm"])] for r in rows])
    jig_meta = json.loads((DATA_DIR / "jig_design_metrics.json").read_text())
    z_lift = float(jig_meta["z_lift_above_baseboard_mm"])
    pts_l = pts + np.array([0.0, 0.0, z_lift])
    stations = jig_meta["stations"]
    reg = jig_meta["arc_length_span_registration"]

    fig = plt.figure(figsize=(15, 7), dpi=200)
    ax1 = fig.add_subplot(1, 2, 1, projection="3d")
    for x0, x1 in [(-4, 116), (116, 238)]:
        ax1.plot([x0, x1, x1, x0, x0], [0, 0, 162, 162, 0], [0, 0, 0, 0, 0], color="#475569", lw=1.6)
    for s in stations:
        col = "#2563eb" if s["layer"] == "lower" else "#ea580c"
        ax1.plot([s["x"], s["x"]], [s["y"], s["y"]], [0.0, s["z_lifted"] - 5.0], color=col, lw=3.0, alpha=0.85)
        ax1.scatter([s["x"]], [s["y"]], [s["z_lifted"] - 4.0], color=col, s=26, edgecolor="black", lw=0.4)
    ax1.plot(pts_l[:, 0], pts_l[:, 1], pts_l[:, 2], color="#374151", lw=3.8)
    ax1.scatter([pts_l[0, 0]], [pts_l[0, 1]], [pts_l[0, 2]], color="#1f6feb", s=70, edgecolor="black")
    ax1.scatter([pts_l[99, 0]], [pts_l[99, 1]], [pts_l[99, 2]], color="#d73a49", s=70, edgecolor="black")
    ax1.set_xlabel("X (mm)")
    ax1.set_ylabel("Y (mm)")
    ax1.set_zlabel("Z above Baseboard (mm)")
    ax1.set_title("Neon Open-Truss Modular Folding Jig (20 Removable Towers)\nBlue = Stage-1 Lower Towers | Orange = Stage-2 Upper Towers", fontsize=10, fontweight="bold")
    ax1.view_init(elev=25, azim=-55)
    ax1.set_box_aspect([245, 165, 125])

    ax2 = fig.add_subplot(1, 2, 2)
    ax2.axvline(116.0, color="#64748b", ls="--", lw=1.5, label="Baseboard Split (X=116 mm, dovetail joint)")
    ax2.plot(pts_l[:, 0], pts_l[:, 1], color="#6b7280", lw=5.0, alpha=0.50, solid_capstyle="round", label="Swept 10 mm OD Backbone")
    ax2.plot(pts_l[:, 0], pts_l[:, 1], color="#111827", lw=1.4)
    for s, clr in zip(stations, jig_meta["clearance_verification"]):
        col = "#2563eb" if s["layer"] == "lower" else "#ea580c"
        ax2.scatter([s["x"]], [s["y"]], s=72, color=col, edgecolor="black", marker="s", zorder=10)
        ax2.annotate(
            f"T{s['id']}:R{s['residue']}",
            (s["x"], s["y"]),
            xytext=(4, 4),
            textcoords="offset points",
            fontsize=6.4,
            fontweight="bold",
            color=col,
        )
    ax2.set_aspect("equal", adjustable="box")
    ax2.set_xlim(-12, 246)
    ax2.set_ylim(-10, 170)
    ax2.grid(True, ls=":", alpha=0.45)
    ax2.set_xlabel("X (mm)")
    ax2.set_ylabel("Y (mm)")
    ax2.set_title(
        f"Socket Map, Clearance & Arc-Span Registration\nMin shaft gap @ 12.5 mm OD = +{jig_meta['min_tower_shaft_gap_vs_12_5mm_od_mm']:.2f} mm | "
        f"Arc-Span RMS = {reg['anchored_20_station_arc_span_rms_mm']:.2f} mm (down {reg['arc_drift_reduction_pct']}%)",
        fontsize=9.5,
        fontweight="bold",
    )
    ax2.legend(loc="lower left", fontsize=8)

    plt.tight_layout()
    out = RENDER_DIR / "jig_assembly_overview.png"
    fig.savefig(out, dpi=200)
    plt.close(fig)
    print(f"Saved {out}")


def make_parts_gallery():
    jm = json.loads((DATA_DIR / "jig_design_metrics.json").read_text())
    od_tag = jm.get("od_tag", "OD10mm")
    gallery = [
        (EXPORT_DIR / "aid_fit_coupons/aid_fit_coupon_12mm.stl", "Aid: Fit Coupon (12 mm OD)", "#64748b"),
        (EXPORT_DIR / "aid_folding_jig/aid_jig_base_left.stl", "Aid: Open-Truss Base-L", "#94a3b8"),
        (EXPORT_DIR / "aid_folding_jig/aid_jig_base_right.stl", "Aid: Open-Truss Base-R", "#94a3b8"),
        (EXPORT_DIR / f"aid_folding_jig/towers/aid_jig_tower_T13_R220_{od_tag}.stl", f"Aid: Open-Saddle Tower T13 ({od_tag})", "#ea580c"),
        (EXPORT_DIR / f"aid_folding_jig/aid_helix_mandrel_187_196_{od_tag}.stl", f"Aid: 190-Helix Mandrel ({od_tag})", "#dc2626"),
        (EXPORT_DIR / "aid_fit_coupons/aid_fit_coupon_PETG_micro_10p4_to_11p3.stl", "Aid: PETG Micro-Fit (10.4–11.3 mm)", "#0ea5e9"),
        (EXPORT_DIR / f"model_additions/model_F02_endcap_N_blue_{od_tag}.stl", f"Model F02: Blue N-Cap ({od_tag})", "#2563eb"),
        (EXPORT_DIR / f"model_additions/model_F04_ca_property_clip_{od_tag}.stl", f"Model F04: Chamfered PETG Clip ({od_tag})", "#eab308"),
        (EXPORT_DIR / "model_additions/model_F05_sialic_acid_chainM_full.stl", "Model F05: Sialic Acid (Chain M)", "#16a34a"),
        (EXPORT_DIR / "model_additions/model_F06_cys205_sidechain_peg.stl", "Model F06: CYS 205 Peg", "#22c55e"),
        (EXPORT_DIR / f"model_additions/model_F07_tag_190_helix_{od_tag}.stl", f"Model F07: 190-HELIX PETG Tag ({od_tag})", "#334155"),
        (EXPORT_DIR / "aid_low_filament_backup/aid_backup_marking_comb_200mm.stl", "Aid: 200 mm Marking Comb", "#475569"),
    ]
    fig = plt.figure(figsize=(16, 10.5), dpi=180)
    for idx, (path, title, col) in enumerate(gallery, start=1):
        ax = fig.add_subplot(3, 4, idx, projection="3d")
        render_mesh_panel(ax, path, title, color=col)
    fig.suptitle("Neon Manufacturing CAD Gallery — Construction Aids & Submitted-Model Additions (F02–F07)", fontsize=12.5, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.95])
    out = RENDER_DIR / "cad_parts_gallery.png"
    fig.savefig(out, dpi=180)
    plt.close(fig)
    print(f"Saved {out}")


def main() -> None:
    stls = sorted(EXPORT_DIR.rglob("*.stl"))
    records = [inspect_stl(p) for p in stls]
    n_pass = sum(1 for r in records if r["qa_pass"])
    n_fail = len(records) - n_pass

    report = {
        "total_stl_files": len(records),
        "passed": n_pass,
        "failed": n_fail,
        "all_passed": n_fail == 0,
        "files": records,
    }
    (DATA_DIR / "cad_qa_report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"CAD QA complete: {n_pass}/{len(records)} STL files PASSED.")
    for r in records:
        if not r["qa_pass"]:
            print("  FAIL:", r)

    make_jig_assembly_render()
    make_parts_gallery()


if __name__ == "__main__":
    main()
