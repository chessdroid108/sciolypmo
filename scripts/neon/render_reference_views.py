#!/usr/bin/env python3
"""Generate labeled orthogonal reference views, enlarged difficult turns,
landmark measurement diagrams, and a 2000 mm linear folding map for
PDB 3UBE Chain A (author residues 153-252).
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Rectangle
import numpy as np


DATA_DIR = Path("data/neon")
RENDER_DIR = Path("renders/neon")


def load_data():
    rows = list(csv.DictReader((DATA_DIR / "residues.csv").open()))
    pts = np.array([[float(r["phys_x_mm"]), float(r["phys_y_mm"]), float(r["phys_z_mm"])] for r in rows])
    res_nums = [int(r["author_seq_num"]) for r in rows]
    ss_codes = [r["ss_code"] for r in rows]
    metrics = json.loads((DATA_DIR / "geometry_metrics.json").read_text())
    lig = json.loads((DATA_DIR / "ligand_chain_m.json").read_text())
    lig_pts = np.array([a["phys_mm"] for a in lig])
    sia_pts = np.array([a["phys_mm"] for a in lig if a["res_name"] == "SIA"])
    return rows, pts, res_nums, ss_codes, metrics, lig_pts, sia_pts


def seg_color(ss_a: str, ss_b: str) -> str:
    if ss_a == "H" and ss_b == "H":
        return "#d96b6b"  # salmon/red alpha helix (matches sponsor figure 6-3)
    if ss_a == "E" and ss_b == "E":
        return "#d4b73f"  # warm yellow beta strand
    return "#70757d"      # neutral gray loop/coil


def draw_scale_bar(ax, x0: float, y0: float, length: float = 50.0, label: str = "50 mm"):
    ax.plot([x0, x0 + length], [y0, y0], color="black", lw=2.5, zorder=20)
    ax.plot([x0, x0], [y0 - 2.5, y0 + 2.5], color="black", lw=1.8, zorder=20)
    ax.plot([x0 + length, x0 + length], [y0 - 2.5, y0 + 2.5], color="black", lw=1.8, zorder=20)
    ax.text(x0 + length / 2.0, y0 + 4.5, label, ha="center", va="bottom", fontsize=8.5, fontweight="bold")


def plot_projection(ax, pts, res_nums, ss_codes, lig_pts, sia_pts, ix, iy, xlabel, ylabel, title):
    # Draw backbone segments
    for i in range(len(pts) - 1):
        c = seg_color(ss_codes[i], ss_codes[i + 1])
        ax.plot(
            [pts[i, ix], pts[i + 1, ix]],
            [pts[i, iy], pts[i + 1, iy]],
            color=c,
            lw=3.4,
            solid_capstyle="round",
            zorder=5,
        )
    # Small CA nodes
    ax.scatter(pts[:, ix], pts[:, iy], s=14, color="#222222", zorder=6)

    # Ligand Chain M (GAL-NAG-GAL-SIA) outline
    ax.scatter(lig_pts[:, ix], lig_pts[:, iy], s=26, color="#6ac97d", edgecolor="#1e6b30", lw=0.6, alpha=0.85, zorder=4, label="Chain M (LSTc)")
    ax.scatter(sia_pts[:, ix], sia_pts[:, iy], s=36, color="#2ea043", edgecolor="#0f3d1a", lw=0.8, alpha=0.95, zorder=7)

    # Highlight N-term (153) blue, C-term (252) red, CYS205/CYS220 green
    idx_153, idx_252 = 0, 99
    idx_205, idx_220 = res_nums.index(205), res_nums.index(220)
    ax.scatter([pts[idx_153, ix]], [pts[idx_153, iy]], s=95, color="#1f6feb", edgecolor="black", lw=1.0, zorder=12)
    ax.scatter([pts[idx_252, ix]], [pts[idx_252, iy]], s=95, color="#d73a49", edgecolor="black", lw=1.0, zorder=12)
    ax.scatter([pts[idx_205, ix], pts[idx_220, ix]], [pts[idx_205, iy], pts[idx_220, iy]], s=75, color="#2da44e", edgecolor="black", lw=1.0, marker="D", zorder=11)

    # Sparse residue labels for clear orientation
    key_labels = {
        153: ("N:W153", (6, -12), "#1f6feb"),
        252: ("C:V252", (-36, 9), "#d73a49"),
        169: ("169", (-18, -10), "#333333"),
        175: ("175", (-18, 6), "#333333"),
        187: ("187", (5, -11), "#9c2b2b"),
        196: ("196", (5, 7), "#9c2b2b"),
        205: ("C205", (6, -12), "#116329"),
        220: ("C220", (-28, 8), "#116329"),
        224: ("R224", (6, 6), "#555555"),
        237: ("237", (-20, -10), "#333333"),
    }
    for rn, (txt, offset, col) in key_labels.items():
        idx = res_nums.index(rn)
        ax.annotate(
            txt,
            xy=(pts[idx, ix], pts[idx, iy]),
            xytext=offset,
            textcoords="offset points",
            fontsize=7.5,
            fontweight="bold",
            color=col,
            arrowprops=dict(arrowstyle="-", color=col, lw=0.6, alpha=0.7),
            zorder=15,
        )

    ax.set_aspect("equal", adjustable="box")
    ax.grid(True, linestyle=":", alpha=0.45)
    ax.set_xlabel(xlabel, fontsize=9.5, fontweight="bold")
    ax.set_ylabel(ylabel, fontsize=9.5, fontweight="bold")
    ax.set_title(title, fontsize=10.5, fontweight="bold")


def make_orthogonal_views(rows, pts, res_nums, ss_codes, metrics, lig_pts, sia_pts):
    fig = plt.figure(figsize=(15, 11), dpi=200)
    gs = fig.add_gridspec(2, 2, hspace=0.28, wspace=0.22)

    ax_xy = fig.add_subplot(gs[0, 0])
    plot_projection(ax_xy, pts, res_nums, ss_codes, lig_pts, sia_pts, 0, 1, "X (mm) -> toward 190-Helix", "Y (mm) -> toward 220-Loop", "Front / Top Orthogonal View (XY Plane)")
    ax_xy.set_xlim(-20, 265)
    ax_xy.set_ylim(-25, 175)
    draw_scale_bar(ax_xy, 5, -18, 50.0, "50 mm (2.5 residues)")
    # Add two key landmark dimension dashed lines on XY
    i153, i252 = 0, 99
    i190, i220 = res_nums.index(190), res_nums.index(220)
    ax_xy.plot([pts[i190, 0], pts[i220, 0]], [pts[i190, 1], pts[i220, 1]], ls="--", color="#6f42c1", lw=1.2, zorder=8)
    mid = 0.5 * (pts[i190] + pts[i220])
    ax_xy.text(mid[0] - 28, mid[1] + 5, "D190-C220\n72.3 mm (3D)", fontsize=7.5, color="#6f42c1", fontweight="bold")

    ax_xz = fig.add_subplot(gs[0, 1])
    plot_projection(ax_xz, pts, res_nums, ss_codes, lig_pts, sia_pts, 0, 2, "X (mm)", "Z (mm) [Right-handed X×Y]", "Side Orthogonal View (XZ Plane)")
    ax_xz.set_xlim(-20, 265)
    ax_xz.set_ylim(-25, 125)
    draw_scale_bar(ax_xz, 5, -18, 50.0, "50 mm")

    ax_yz = fig.add_subplot(gs[1, 0])
    plot_projection(ax_yz, pts, res_nums, ss_codes, lig_pts, sia_pts, 1, 2, "Y (mm)", "Z (mm)", "End Orthogonal View (YZ Plane)")
    ax_yz.set_xlim(-20, 175)
    ax_yz.set_ylim(-25, 125)
    draw_scale_bar(ax_yz, 5, -18, 50.0, "50 mm")

    # 3D Isometric view
    ax3 = fig.add_subplot(gs[1, 1], projection="3d")
    for i in range(len(pts) - 1):
        c = seg_color(ss_codes[i], ss_codes[i + 1])
        ax3.plot(pts[i:i+2, 0], pts[i:i+2, 1], pts[i:i+2, 2], color=c, lw=3.0)
    ax3.scatter(lig_pts[:, 0], lig_pts[:, 1], lig_pts[:, 2], s=14, color="#6ac97d", alpha=0.7)
    ax3.scatter(sia_pts[:, 0], sia_pts[:, 1], sia_pts[:, 2], s=22, color="#2ea043", edgecolor="#0f3d1a", lw=0.5)
    ax3.scatter([pts[0, 0]], [pts[0, 1]], [pts[0, 2]], s=75, color="#1f6feb", edgecolor="black")
    ax3.scatter([pts[99, 0]], [pts[99, 1]], [pts[99, 2]], s=75, color="#d73a49", edgecolor="black")
    ax3.set_xlabel("X (mm)")
    ax3.set_ylabel("Y (mm)")
    ax3.set_zlabel("Z (mm)")
    ax3.set_title("3D Isometric Reference (Right-Handed, 20 mm / 3.8 Å)", fontsize=10.5, fontweight="bold")
    ax3.view_init(elev=24, azim=-58)
    ax3.set_box_aspect(pts.max(axis=0) - pts.min(axis=0))

    legend_handles = [
        Patch(facecolor="#d96b6b", edgecolor="black", label="Alpha Helix (187–196, right-handed)"),
        Patch(facecolor="#d4b73f", edgecolor="black", label="Beta Strands (42 residues)"),
        Patch(facecolor="#70757d", edgecolor="black", label="Loops / Coil (48 residues)"),
        Patch(facecolor="#1f6feb", edgecolor="black", label="N-Terminus (TRP 153, blue)"),
        Patch(facecolor="#d73a49", edgecolor="black", label="C-Terminus (VAL 252, red)"),
        Patch(facecolor="#2da44e", edgecolor="black", label="Trimer Disulfide Cysteines (CYS 205, CYS 220)"),
        Patch(facecolor="#6ac97d", edgecolor="#1e6b30", label="Bound Sialic Acid Oligosaccharide (Chain M)"),
    ]
    fig.legend(handles=legend_handles, loc="lower center", ncol=4, fontsize=8.5, frameon=True, bbox_to_anchor=(0.5, 0.005))
    fig.suptitle(
        "PDB 3UBE Chain A (Author Residues 153–252) — Shared Physical Reference Frame (mm)\n"
        f"CA Envelope: {metrics['ca_bounding_box_mm']['extents_xyz'][0]:.1f} × "
        f"{metrics['ca_bounding_box_mm']['extents_xyz'][1]:.1f} × "
        f"{metrics['ca_bounding_box_mm']['extents_xyz'][2]:.1f} mm | "
        f"Total CA Chord: {metrics['segment_length_stats']['total_ca_chord_length_mm']:.1f} mm (vs 1980.0 mm nominal)",
        fontsize=12.5,
        fontweight="bold",
        y=0.98,
    )
    plt.subplots_adjust(bottom=0.10, top=0.90)
    out = RENDER_DIR / "orthogonal_views.png"
    fig.savefig(out, dpi=200)
    plt.close(fig)
    print(f"Saved {out}")


def make_enlarged_turns(rows, pts, res_nums, ss_codes, metrics, lig_pts, sia_pts):
    fig, axes = plt.subplots(2, 2, figsize=(15, 11), dpi=200)

    # Panel A: 190-Helix zoom (184-199) in XY
    ax = axes[0, 0]
    idxs = [res_nums.index(r) for r in range(184, 200)]
    sub = pts[idxs]
    for k in range(len(idxs) - 1):
        i, j = idxs[k], idxs[k + 1]
        ax.plot([pts[i, 0], pts[j, 0]], [pts[i, 1], pts[j, 1]], color=seg_color(ss_codes[i], ss_codes[j]), lw=4.0)
    ax.scatter(sub[:, 0], sub[:, 1], s=42, color="#222222", zorder=6)
    for idx in idxs:
        rn = res_nums[idx]
        lbl = f"{rows[idx]['aa1']}{rn}"
        ax.annotate(lbl, (pts[idx, 0], pts[idx, 1]), xytext=(4, 4), textcoords="offset points", fontsize=8, fontweight="bold")
    i187, i196 = res_nums.index(187), res_nums.index(196)
    ax.plot([pts[i187, 0], pts[i196, 0]], [pts[i187, 1], pts[i196, 1]], ls="--", color="#9c2b2b", lw=1.3)
    ax.set_aspect("equal", adjustable="box")
    ax.grid(True, ls=":", alpha=0.5)
    ax.set_title("Enlarged Zone A: 190-Helix (THR187–GLN196, Right-Handed)\nCA187–CA196 = 65.94 mm | Min turn radius = 14.9 mm", fontsize=10, fontweight="bold")
    ax.set_xlabel("X (mm)")
    ax.set_ylabel("Y (mm)")
    x0, y0 = sub[:, 0].min(), sub[:, 1].min() - 12
    draw_scale_bar(ax, x0, y0, 20.0, "20 mm (1 aa)")

    # Panel B: 220-Loop zoom (213-230) in XY
    ax = axes[0, 1]
    idxs = [res_nums.index(r) for r in range(213, 231)]
    sub = pts[idxs]
    for k in range(len(idxs) - 1):
        i, j = idxs[k], idxs[k + 1]
        ax.plot([pts[i, 0], pts[j, 0]], [pts[i, 1], pts[j, 1]], color=seg_color(ss_codes[i], ss_codes[j]), lw=4.0)
    ax.scatter(sub[:, 0], sub[:, 1], s=42, color="#222222", zorder=6)
    i220 = res_nums.index(220)
    ax.scatter([pts[i220, 0]], [pts[i220, 1]], s=110, color="#2da44e", edgecolor="black", marker="D", zorder=10)
    for idx in idxs:
        rn = res_nums[idx]
        lbl = f"{rows[idx]['aa1']}{rn}"
        off = (4, 4)
        if rn == 224:
            lbl = "R224 (97° / R13.3)"
            off = (-92, -12)
        elif rn == 221:
            off = (6, -8)
        elif rn == 222:
            off = (6, 2)
        elif rn == 223:
            off = (-8, 6)
        elif rn == 225:
            off = (6, -2)
        elif rn == 220:
            off = (7, -10)
        ax.annotate(lbl, (pts[idx, 0], pts[idx, 1]), xytext=off, textcoords="offset points", fontsize=7.6, fontweight="bold")
    ax.set_aspect("equal", adjustable="box")
    ax.grid(True, ls=":", alpha=0.5)
    ax.set_title("Enlarged Zone B: 220-Loop (214–228) & CYS220\nTightest turn in structure at ARG224 (circumradius 13.31 mm)", fontsize=10, fontweight="bold")
    ax.set_xlabel("X (mm)")
    ax.set_ylabel("Y (mm)")
    draw_scale_bar(ax, sub[:, 0].min(), sub[:, 1].min() - 12, 20.0, "20 mm")

    # Panel C: Beta-hairpin tail (164-177, 202-213, 236-252) & N/C Termini
    ax = axes[1, 0]
    for r_start, r_end in [(153, 177), (202, 213), (236, 252)]:
        idxs = [res_nums.index(r) for r in range(r_start, r_end + 1)]
        for k in range(len(idxs) - 1):
            i, j = idxs[k], idxs[k + 1]
            ax.plot([pts[i, 0], pts[j, 0]], [pts[i, 1], pts[j, 1]], color=seg_color(ss_codes[i], ss_codes[j]), lw=3.6)
        ax.scatter(pts[idxs, 0], pts[idxs, 1], s=26, color="#222222", zorder=6)
    ax.scatter([pts[0, 0]], [pts[0, 1]], s=110, color="#1f6feb", edgecolor="black", zorder=10)
    ax.scatter([pts[99, 0]], [pts[99, 1]], s=110, color="#d73a49", edgecolor="black", zorder=10)
    i205 = res_nums.index(205)
    ax.scatter([pts[i205, 0]], [pts[i205, 1]], s=100, color="#2da44e", edgecolor="black", marker="D", zorder=10)
    ax.plot([pts[0, 0], pts[99, 0]], [pts[0, 1], pts[99, 1]], ls="--", color="#111111", lw=1.4)
    for rn in [153, 164, 169, 175, 202, 205, 210, 242, 247, 252]:
        idx = res_nums.index(rn)
        off = (-28, 7) if rn == 252 else (5, -10) if rn == 153 else (4, 4)
        ax.annotate(f"{rows[idx]['aa1']}{rn}", (pts[idx, 0], pts[idx, 1]), xytext=off, textcoords="offset points", fontsize=7.5, fontweight="bold")
    ax.set_aspect("equal", adjustable="box")
    ax.grid(True, ls=":", alpha=0.5)
    ax.set_title("Enlarged Zone C: Beta-Sheet Tail, CYS205 & N/C Termini\nTRP153–VAL252 = 23.35 mm (3D) | CYS205–SER210 = 21.72 mm", fontsize=10, fontweight="bold")
    ax.set_xlabel("X (mm)")
    ax.set_ylabel("Y (mm)")
    draw_scale_bar(ax, 5, 5, 50.0, "50 mm")

    # Panel D: Turn angle & cumulative drift along 2000 mm stock
    ax = axes[1, 1]
    marks = np.array([float(r["material_mark_mm"]) for r in rows])
    turns = np.array([float(r["turn_angle_deg"]) if r["turn_angle_deg"] != "" else np.nan for r in rows])
    drift = np.array([float(r["cum_drift_vs_20mm_grid_mm"]) for r in rows])

    # Shade secondary structures
    for seg in metrics["secondary_structure_segments"]:
        s0 = 10.0 + 20.0 * (seg["start_res"] - 153) - 10.0
        s1 = 10.0 + 20.0 * (seg["end_res"] - 153) + 10.0
        if seg["ss_code"] == "H":
            ax.axvspan(s0, s1, color="#d96b6b", alpha=0.22)
        elif seg["ss_code"] == "E":
            ax.axvspan(s0, s1, color="#d4b73f", alpha=0.22)

    l1 = ax.plot(marks, turns, color="#1f6feb", lw=1.8, label="Local Turn Angle (°)")
    ax.set_xlabel("Linear Stock Position (mm, 0–2000 mm; CA centers at 10–1990 mm)", fontsize=9, fontweight="bold")
    ax.set_ylabel("Local Turn Angle (°)", color="#1f6feb", fontsize=9, fontweight="bold")
    ax.tick_params(axis="y", labelcolor="#1f6feb")
    ax.set_xlim(0, 2000)
    ax.set_ylim(0, 115)
    ax.grid(True, ls=":", alpha=0.5)

    ax2 = ax.twinx()
    l2 = ax2.plot(marks, drift, color="#d73a49", lw=1.8, ls="--", label="Cumulative Chord Drift vs 20 mm Grid (mm)")
    ax2.set_ylabel("Cumulative Drift vs 20 mm Grid (mm)", color="#d73a49", fontsize=9, fontweight="bold")
    ax2.tick_params(axis="y", labelcolor="#d73a49")
    ax2.set_ylim(-2.5, 1.0)

    ax.set_title("Bend Severity & Cumulative Length Drift Along 2000 mm Stock\nMax |Drift| = 1.25 mm across 100 residues (0.063%)", fontsize=10, fontweight="bold")
    lines = l1 + l2
    ax.legend(lines, [l.get_label() for l in lines], loc="lower left", fontsize=8)

    fig.suptitle("3UBE Chain A (153–252) — Enlarged Difficult Turns & Linear Stock Geometry", fontsize=12.5, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.95])
    out = RENDER_DIR / "enlarged_turns_and_landmarks.png"
    fig.savefig(out, dpi=200)
    plt.close(fig)
    print(f"Saved {out}")


def make_ruler_map(rows, metrics):
    """Create a printable 4-row 500 mm/row linear marking guide for the 2000 mm rod."""
    fig, axes = plt.subplots(4, 1, figsize=(15, 7.5), dpi=200)
    prop_colors = {
        "yellow": "#f2d04e",
        "white": "#f5f5f5",
        "red": "#e55353",
        "blue": "#4b8bf4",
        "green": "#3fb950",
    }
    ss_colors = {"H": "#d96b6b", "E": "#d4b73f", "C": "#b0b6be"}

    for row_idx, ax in enumerate(axes):
        start_i = row_idx * 25
        end_i = start_i + 25
        x_start = start_i * 20.0
        x_end = end_i * 20.0
        ax.set_xlim(x_start - 10, x_end + 10)
        ax.set_ylim(-1.3, 1.55)
        ax.axis("off")

        # Draw rod strip
        for i in range(start_i, end_i):
            r = rows[i]
            x_center = float(r["material_mark_mm"])
            x_left = x_center - 10.0
            ax.add_patch(Rectangle((x_left, -0.35), 20.0, 0.7, facecolor=ss_colors[r["ss_code"]], edgecolor="#333333", lw=0.6))
            # Chemical property dot at CA center
            ax.scatter([x_center], [0.0], s=48, color=prop_colors[r["property_color"]], edgecolor="black", lw=0.7, zorder=5)
            # Residue label above
            ax.text(x_center, 0.50, f"{r['aa1']}{r['author_seq_num']}", ha="center", va="bottom", fontsize=7.5, fontweight="bold", rotation=45)
            # Millimeter tick below
            if i % 2 == 0 or i in (0, 99):
                ax.text(x_center, -0.55, f"{int(x_center)}", ha="center", va="top", fontsize=6.5, color="#333333")
            # Highlight N/C caps and CYS205/220
            rn = int(r["author_seq_num"])
            if rn == 153:
                ax.add_patch(Rectangle((x_left - 8, -0.35), 8, 0.7, facecolor="#1f6feb", edgecolor="black", lw=0.8))
                ax.text(x_left - 4, 0.50, "N-CAP", ha="center", va="bottom", fontsize=7, fontweight="bold", color="#1f6feb")
            elif rn == 252:
                ax.add_patch(Rectangle((x_left + 20, -0.35), 8, 0.7, facecolor="#d73a49", edgecolor="black", lw=0.8))
                ax.text(x_left + 24, 0.50, "C-CAP", ha="center", va="bottom", fontsize=7, fontweight="bold", color="#d73a49")
            if rn in (205, 220):
                ax.annotate("CYS", xy=(x_center, -0.35), xytext=(x_center, -1.15), ha="center", fontsize=7, fontweight="bold", color="#116329", arrowprops=dict(arrowstyle="->", color="#116329", lw=0.9))

        ax.text(x_start - 8, 1.25, f"Segment {row_idx+1}: {int(x_start)}–{int(x_end)} mm (Res {rows[start_i]['author_seq_num']}–{rows[end_i-1]['author_seq_num']})", fontsize=9, fontweight="bold")

    legend_handles = [
        Patch(facecolor="#d96b6b", edgecolor="black", label="Helix (H: 187–196)"),
        Patch(facecolor="#d4b73f", edgecolor="black", label="Beta Strand (E)"),
        Patch(facecolor="#b0b6be", edgecolor="black", label="Loop / Coil (C)"),
        Patch(facecolor="#f2d04e", edgecolor="black", label="CA Dot: Hydrophobic (yellow)"),
        Patch(facecolor="#f5f5f5", edgecolor="black", label="CA Dot: Hydrophilic (white)"),
        Patch(facecolor="#e55353", edgecolor="black", label="CA Dot: Acidic (red)"),
        Patch(facecolor="#4b8bf4", edgecolor="black", label="CA Dot: Basic (blue)"),
        Patch(facecolor="#3fb950", edgecolor="black", label="CA Dot: Cysteine (green)"),
    ]
    fig.legend(handles=legend_handles, loc="lower center", ncol=4, fontsize=8, frameon=True)
    fig.suptitle("2000 mm Backbone Linear Marking & Secondary-Structure Guide (CA Centers at 10–1990 mm, 20 mm Pitch)", fontsize=12, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0, 0.08, 1, 0.95])
    out = RENDER_DIR / "ruler_folding_map.png"
    fig.savefig(out, dpi=200)
    plt.close(fig)
    print(f"Saved {out}")


def main():
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    rows, pts, res_nums, ss_codes, metrics, lig_pts, sia_pts = load_data()
    make_orthogonal_views(rows, pts, res_nums, ss_codes, metrics, lig_pts, sia_pts)
    make_enlarged_turns(rows, pts, res_nums, ss_codes, metrics, lig_pts, sia_pts)
    make_ruler_map(rows, metrics)


if __name__ == "__main__":
    main()
