"""PNG renders and charts for the Opus manufacturing package (matplotlib, headless)."""
from __future__ import annotations

import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

from common import EXPORTS, OPUS_DATA, RENDERS, ROOT, load_centerline, point_at_s
from meshlib import circle_pts

LIGHT = np.array([0.4, -0.5, 0.75]) / np.linalg.norm([0.4, -0.5, 0.75])


def dec(tm, faces=40000):
    if len(tm.faces) > faces:
        try:
            tm = tm.simplify_quadric_decimation(face_count=faces)
        except Exception:
            pass
    return tm


def add_mesh(ax, tm, color, alpha=1.0, faces=40000):
    tm = dec(tm, faces)
    tri = tm.vertices[tm.faces]
    n = tm.face_normals
    shade = 0.35 + 0.65 * np.clip(n @ LIGHT, 0, 1)
    base = np.array(matplotlib.colors.to_rgb(color))
    cols = np.clip(base[None] * shade[:, None], 0, 1)
    pc = Poly3DCollection(tri, facecolors=np.column_stack([cols, np.full(len(cols), alpha)]), linewidths=0)
    ax.add_collection3d(pc)


def rod_tube(curve, r=5.0, step=4):
    c = curve[::step]
    t = np.gradient(c, axis=0)
    rings = [circle_pts(p, tt, r, 14) for p, tt in zip(c, t)]
    V = np.vstack(rings)
    F = []
    n = 14
    for i in range(len(rings) - 1):
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            c2, d = a + n, b + n
            F += [[a, b, d], [a, d, c2]]
    return trimesh.Trimesh(V, F, process=False)


def setup(ax, pts, elev=22, azim=-58):
    lo, hi = pts.min(0), pts.max(0)
    c = 0.5 * (lo + hi)
    r = 0.5 * (hi - lo).max()
    ax.set_xlim(c[0] - r, c[0] + r); ax.set_ylim(c[1] - r, c[1] + r); ax.set_zlim(c[2] - r, c[2] + r)
    ax.set_box_aspect((1, 1, 1))
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()


def jig_views():
    asm = OPUS_DATA / "jig_assembly"
    base = trimesh.load(asm / "base_assembly_frame.ply", process=False)
    bridge = trimesh.load(asm / "bridge_assembly_frame.ply", process=False)
    curve = np.loadtxt(asm / "centerline_jig_frame.csv", delimiter=",", skiprows=1)
    rod = rod_tube(curve)
    fig = plt.figure(figsize=(16, 8), dpi=130)
    ax = fig.add_subplot(1, 2, 1, projection="3d")
    lift = np.array([0, 0, 90.0])
    br = bridge.copy(); br.apply_translation(lift)
    add_mesh(ax, base, "#9e9e9e"); add_mesh(ax, rod, "#4a4a4a"); add_mesh(ax, br, "#64b5f6", 0.85)
    setup(ax, np.vstack([base.vertices, br.vertices]))
    ax.set_title("Exploded: base (gray) + folded 10 mm rod + bridge lifted 90 mm (blue)", fontsize=10)
    ax2 = fig.add_subplot(1, 2, 2, projection="3d")
    add_mesh(ax2, base, "#9e9e9e"); add_mesh(ax2, rod, "#4a4a4a")
    setup(ax2, base.vertices, elev=58, azim=-35)
    ax2.set_title("Base only with rod: open saddles, notches, engraved residue numbers", fontsize=10)
    fig.tight_layout()
    fig.savefig(RENDERS / "jig_assembly.png")
    plt.close(fig)
    # top view with station labels
    import csv
    with open(OPUS_DATA / "jig_stations.csv") as fh:
        st = list(csv.DictReader(fh))
    fig, ax = plt.subplots(figsize=(10, 10), dpi=130)
    for i in range(0, len(curve) - 1):
        ax.plot(curve[i:i + 2, 0], curve[i:i + 2, 1], color="#bdbdbd", lw=6, solid_capstyle="round", zorder=1)
    col = {"base": "#1b5e20", "bridge": "#0d47a1", "free": "#c62828"}
    mk = {"base": "^", "bridge": "v", "free": "x"}
    for s in st:
        p = np.array([float(s["jig_x"]), float(s["jig_y"])])
        ax.plot(*p, mk[s["support"]], color=col[s["support"]], ms=6, zorder=3)
        ax.text(p[0] + 2, p[1] + 2, s["residue"], fontsize=6.5, color=col[s["support"]], zorder=4)
    tw = json.loads((OPUS_DATA / "jig_frame_transform.json").read_text())["towers_xy"]
    for t in tw:
        ax.add_patch(plt.Circle(t, 6, color="k", alpha=0.5))
    ax.set_aspect("equal"); ax.set_title("Jig plan view: ^ base saddle (51)  v bridge saddle (30)  x free (19)  ● alignment towers")
    ax.set_xlabel("jig X (mm)"); ax.set_ylabel("jig Y (mm)")
    fig.savefig(RENDERS / "jig_plan_stations.png", bbox_inches="tight")
    plt.close(fig)


def closeup():
    base = trimesh.load(OPUS_DATA / "jig_assembly" / "base_assembly_frame.ply", process=False)
    curve = np.loadtxt(OPUS_DATA / "jig_assembly" / "centerline_jig_frame.csv", delimiter=",", skiprows=1)
    import csv
    st = [s for s in csv.DictReader(open(OPUS_DATA / "jig_stations.csv")) if s["support"] == "base"]
    s = st[len(st) // 3]
    c = np.array([float(s["jig_x"]), float(s["jig_y"]), float(s["jig_z"])])
    box = trimesh.creation.box(extents=[46, 46, 46])
    box.apply_translation(c)
    part = base.slice_plane(c - [0, 0, 23], [0, 0, 1])
    for ax_, sgn in ((0, 1), (0, -1), (1, 1), (1, -1)):
        n = np.zeros(3); n[ax_] = -sgn
        part = part.slice_plane(c + sgn * 23 * np.eye(3)[ax_], n)
    k = int(round((int(s["residue"]) - 153) * 10))
    seg = curve[max(k - 15, 0):k + 16]
    fig = plt.figure(figsize=(12, 6), dpi=140)
    for j, (el, az) in enumerate(((30, -60), (75, -90))):
        ax = fig.add_subplot(1, 2, j + 1, projection="3d")
        add_mesh(ax, part, "#9e9e9e", faces=60000)
        add_mesh(ax, rod_tube(seg, 5.0, 1), "#424242", 0.55)
        setup(ax, np.vstack([part.vertices, seg]), elev=el, azim=az)
    fig.suptitle(f"Saddle close-up, residue {s['residue']}: curved trough, capture flares, V notch over the mark, engraved number")
    fig.savefig(RENDERS / "saddle_closeup.png", bbox_inches="tight")
    plt.close(fig)


def lineup():
    items = [("hardware/F02_endcap_N_blue_OD10p0.stl", "#1565c0", "F02 N cap"),
             ("hardware/F03_endcap_C_red_OD10p0.stl", "#c62828", "F03 C cap"),
             ("hardware/F04_property_collar_OD10p0.stl", "#d4b000", "F04 property collar"),
             ("hardware/USC_universal_socket_collar_OD10p0.stl", "#2e7d32", "USC socket collar"),
             ("display/F06_CYS205_sidechain_gray_OD10p0.stl", "#9e9e9e", "F06 Cys205"),
             ("display/F07_tag_190_HELIX_black.stl", "#212121", "F07 tag"),
             ("display/F05_sugar_chainM_full_green_OD10p0.stl", "#43a047", "F05 sugar (full chain M)"),
             ("coupons/coupon_saddle_D10.stl", "#bdbdbd", "saddle coupon D10"),
             ("coupons/coupon_bend_radius_gauge.stl", "#bdbdbd", "bend-radius gauge")]
    fig = plt.figure(figsize=(18, 8), dpi=120)
    for i, (f, c, lab) in enumerate(items):
        tm = trimesh.load(EXPORTS / f, process=False)
        ax = fig.add_subplot(2, 5, i + 1, projection="3d")
        add_mesh(ax, tm, c, faces=25000)
        if "F06" in lab:
            add_mesh(ax, trimesh.load(EXPORTS / "display/F06_CYS205_sulfur_yellow_OD10p0.stl", process=False), "#fdd835")
        if "F07" in lab:
            add_mesh(ax, trimesh.load(EXPORTS / "display/F07_tag_190_HELIX_text_white.stl", process=False), "#fafafa")
        setup(ax, tm.vertices, elev=35, azim=-50)
        ax.set_title(f"{lab}\n{tm.extents[0]:.0f}x{tm.extents[1]:.0f}x{tm.extents[2]:.0f} mm", fontsize=9)
    fig.tight_layout()
    fig.savefig(RENDERS / "hardware_lineup.png")
    plt.close(fig)


def charts():
    m = json.loads((OPUS_DATA / "centerline_metrics.json").read_text())
    R = [c["design_min_bend_radius_centreline_mm"] for c in m["cases"]]
    rms = [c["mark_3d_error_rms_mm"] for c in m["cases"]]
    mx = [c["mark_3d_error_max_mm"] for c in m["cases"]]
    fig, axs = plt.subplots(1, 2, figsize=(14, 5), dpi=130)
    ax = axs[0]
    ax.plot(R, rms, "o-", label="optimised: RMS mark error")
    ax.plot(R, mx, "s-", label="optimised: max mark error")
    ax.axhline(3.57, color="gray", ls="--", lw=1, label="baseline length-matched curve RMS (3.57)")
    ax.axhline(7.48, color="gray", ls=":", lw=1, label="baseline max (7.48)")
    ax.axvline(12.5, color="k", lw=0.8)
    ax.text(12.7, max(mx) * 0.9, "jig design\nR = 12.5 mm", fontsize=8)
    ax.set_xlabel("rod centreline minimum bend radius R (mm)  [inner radius = R - OD/2]")
    ax.set_ylabel("3D distance, 20 mm mark -> C-alpha (mm)")
    ax.set_title("Residue-mark registration vs achievable bend radius")
    ax.legend(fontsize=8)
    ax = axs[1]
    per = m["per_residue"]
    res = [p["residue"] for p in per]
    for key, lab in (("mark_err_R10_mm", "R 10"), ("mark_err_R12p5_mm", "R 12.5"), ("mark_err_R15_mm", "R 15")):
        ax.plot(res, [p[key] for p in per], lw=1, label=lab)
    for a, b, lab in ((187, 196, "190-helix"), (214, 228, "220-loop")):
        ax.axvspan(a, b, color="orange", alpha=0.15)
        ax.text(a, ax.get_ylim()[1] * 0.92 if ax.get_ylim()[1] else 5, lab, fontsize=8)
    ax.set_xlabel("residue"); ax.set_ylabel("mark -> C-alpha (mm)")
    ax.set_title("Per-residue registration error")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(RENDERS / "registration_vs_bend_radius.png")
    plt.close(fig)


if __name__ == "__main__":
    RENDERS.mkdir(parents=True, exist_ok=True)
    charts(); lineup(); closeup(); jig_views()
    print("renders done")
