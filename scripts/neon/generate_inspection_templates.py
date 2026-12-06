#!/usr/bin/env python3
"""Generate calibrated 1:1 full-scale printable inspection templates (US Letter & Tabloid),
landmark caliper check table, and 100-residue marking table in Neon's shared coordinate frame
(exact coordinate/orientation match to BASE-L/BASE-R and towers T01-T20).

Outputs under production/INSPECTION/:
  - template_1to1_letter_3pages.pdf   (11 x 8.5 in landscape — prints at 100% on any home printer!)
  - template_1to1_tabloid_3pages.pdf  (11 x 17 in portrait — school/print-shop tabloid option)
  - landmark_checks.csv               (12 caliper check pairs with +/-5 mm / +/-8 mm tolerances)
  - marking_table.csv                 (100-residue stock mark & tower station lookup table)
"""

from __future__ import annotations

import csv
import importlib.util
import json
import shutil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle
import numpy as np


DATA_DIR = Path("data/neon")
RENDER_DIR = Path("renders/neon")
OUT_DIR = Path("production/INSPECTION")

PROP_COLORS = {
    "hydrophobic": "#f2d04e",
    "hydrophilic": "#f5f5f5",
    "acidic": "#e55353",
    "basic": "#4b8bf4",
    "cysteine": "#3fb950",
}


def _load_extract_module():
    spec = importlib.util.spec_from_file_location("extract_geometry", Path("scripts/neon/extract_geometry.py"))
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def render_1to1_pdf(
    pdf_path: Path,
    page_w_in: float,
    page_h_in: float,
    pts_ca: np.ndarray,
    curve_1980: np.ndarray,
    rows: list[dict],
    station_map: dict[int, dict],
) -> None:
    """Create a 3-page 1:1 PDF where 1 data unit == EXACTLY 1.000 mm on printed paper."""
    page_w_mm = page_w_in * 25.4
    page_h_mm = page_h_in * 25.4

    views = [
        ("TOP View (XY Plane — matches baseboard looking down -Z)", 0, 1, 2, 1),
        ("FRONT / SIDE View (XZ Plane — looking along +Y)", 0, 2, 1, -1),
        ("END View (YZ Plane — looking along -X)", 1, 2, 0, -1),
    ]

    ds = np.linalg.norm(np.diff(curve_1980, axis=0), axis=1)
    cum_s = np.concatenate([[0.0], np.cumsum(ds)])
    rod_at_marks = np.column_stack([np.interp(np.arange(100) * 20.0, cum_s, curve_1980[:, k]) for k in range(3)])
    # Coarsen curve to ~250 segments for crisp fast vector PDF
    s_vec = np.linspace(0.0, cum_s[-1], 250)
    c_vec = np.column_stack([np.interp(s_vec, cum_s, curve_1980[:, k]) for k in range(3)])

    with PdfPages(pdf_path) as pdf:
        for title, ia, ib, depth_ax, depth_sgn in views:
            fig = plt.figure(figsize=(page_w_in, page_h_in))
            lo = pts_ca[:, [ia, ib]].min(axis=0) - 12.0
            hi = pts_ca[:, [ia, ib]].max(axis=0) + 12.0
            w_mm, h_mm = float(hi[0] - lo[0]), float(hi[1] - lo[1])

            # Center horizontally and leave room for header (top 24 mm) and calibration bars (bottom 26 mm)
            x0_mm = max(12.0, 0.5 * (page_w_mm - w_mm))
            y0_mm = max(28.0, 26.0 + 0.5 * ((page_h_mm - 52.0) - h_mm))
            ax = fig.add_axes([x0_mm / page_w_mm, y0_mm / page_h_mm, w_mm / page_w_mm, h_mm / page_h_mm])
            ax.set_xlim(lo[0], hi[0])
            ax.set_ylim(lo[1], hi[1])
            ax.set_aspect("equal")
            ax.axis("off")

            # Depth-sorted 10.0 mm wide gray rod band (10 mm = 10/25.4*72 = 28.346 pt)
            segs = np.stack([c_vec[:-1], c_vec[1:]], axis=1)
            order = np.argsort(depth_sgn * segs[:, :, depth_ax].mean(axis=1))
            lw_pt = (10.0 / 25.4) * 72.0
            for k in order:
                p = segs[k]
                ax.plot(p[:, ia], p[:, ib], color="#c4c9d0", lw=lw_pt, solid_capstyle="round", zorder=1)
                ax.plot(p[:, ia], p[:, ib], color="#475569", lw=0.65, zorder=2)

            # Plot exact CA points (+), 20 mm rod marks (property colored), and T01-T20 jig stations
            for i, r in enumerate(rows):
                rn = int(r["author_seq_num"])
                p_ca = pts_ca[i]
                p_m = rod_at_marks[i]
                ax.plot(p_ca[ia], p_ca[ib], "+", ms=3.2, color="#c026d3", mew=0.5, zorder=3)
                st = station_map.get(rn)
                if st is not None:
                    mk = "s" if st["layer"] == "lower" else "^"
                    ec = "#1d4ed8" if st["layer"] == "lower" else "#c2410c"
                    ax.plot(p_ca[ia], p_ca[ib], mk, ms=5.5, color=PROP_COLORS[r["property_class"]], mec=ec, mew=0.9, zorder=5)
                    ax.text(p_ca[ia] + 2.5, p_ca[ib] + 2.2, f"T{st['id']}:{rn}", fontsize=5.8, fontweight="bold", color=ec, zorder=6)
                elif rn in (153, 252) or rn % 5 == 0:
                    col = "#1d4ed8" if rn == 153 else "#dc2626" if rn == 252 else "#1e293b"
                    ax.plot(p_m[ia], p_m[ib], "o", ms=4.2 if rn in (153, 252) else 2.8, color=col if rn in (153, 252) else PROP_COLORS[r["property_class"]], mec="black", mew=0.4, zorder=4)
                    lbl = "N:153" if rn == 153 else "C:252" if rn == 252 else str(rn)
                    ax.text(p_m[ia] + 2.0, p_m[ib] - 3.5, lbl, fontsize=5.5, fontweight="bold" if rn in (153, 252) else "normal", color=col, zorder=6)

            # Baseboard split line reference on XY & XZ views
            if ia == 0:
                ax.axvline(116.0, color="#64748b", ls="--", lw=0.8, alpha=0.65)
                ax.text(117.5, lo[1] + 2.0, "BASE-L | BASE-R split (X=116 mm)", fontsize=5.8, color="#475569")

            # Header
            fig.text(14.0 / page_w_mm, 1.0 - 11.0 / page_h_mm, f"3UBE Chain A (153–252) | 1:1 Inspection Template | {title}", fontsize=10.5, weight="bold")
            fig.text(14.0 / page_w_mm, 1.0 - 17.0 / page_h_mm,
                     "PRINT AT 100% / ACTUAL SIZE (disable Fit-to-Page). Verify BOTH check bars (100 mm & 50 mm) with calipers/ruler within +/-0.5 mm before use.",
                     fontsize=7.5, color="#b91c1c", weight="bold")
            fig.text(14.0 / page_w_mm, 1.0 - 22.0 / page_h_mm,
                     "Gray band = 10 mm OD rod. Blue square = Stage-1 lower tower; Orange triangle = Stage-2 upper tower; Magenta + = exact PDB C-alpha; Fill = AA property class.",
                     fontsize=6.6, color="#334155")

            # Horizontal 100 mm checker bar (exact 100.0 mm!)
            bx = fig.add_axes([14.0 / page_w_mm, 9.0 / page_h_mm, 100.0 / page_w_mm, 9.0 / page_h_mm])
            bx.set_xlim(0, 100)
            bx.set_ylim(0, 9)
            bx.axis("off")
            for xk in range(0, 100, 10):
                bx.add_patch(Rectangle((xk, 3.5), 10, 3.5, facecolor="black" if (xk // 10) % 2 == 0 else "white", edgecolor="black", lw=0.5))
            bx.text(0, 0.2, "0", fontsize=6.5)
            bx.text(46, 0.2, "50 mm", fontsize=6.5, weight="bold")
            bx.text(90, 0.2, "100 mm", fontsize=6.5, weight="bold")

            # Vertical 50 mm checker bar (exact 50.0 mm!)
            vx = fig.add_axes([(page_w_mm - 18.0) / page_w_mm, 14.0 / page_h_mm, 10.0 / page_w_mm, 50.0 / page_h_mm])
            vx.set_xlim(0, 10)
            vx.set_ylim(0, 50)
            vx.axis("off")
            for yk in range(0, 50, 10):
                vx.add_patch(Rectangle((2.0, yk), 3.0, 10.0, facecolor="black" if (yk // 10) % 2 == 0 else "white", edgecolor="black", lw=0.5))
            vx.text(6.0, 18.0, "50 mm", fontsize=6.5, weight="bold", rotation=90)

            pdf.savefig(fig)
            plt.close(fig)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rows = list(csv.DictReader((DATA_DIR / "residues.csv").open()))
    pts_ca = np.array([[float(r["phys_x_mm"]), float(r["phys_y_mm"]), float(r["phys_z_mm"])] for r in rows])
    jm = json.loads((DATA_DIR / "jig_design_metrics.json").read_text())
    gm = json.loads((DATA_DIR / "geometry_metrics.json").read_text())
    station_map = {s["residue"]: s for s in jm["stations"]}

    mod = _load_extract_module()
    f8 = mod.analyze_filleted_backbone(pts_ca, 8.0)
    _, sp_curve = mod.analyze_interpolating_spline(pts_ca)
    _, curve_1980 = mod.solve_length_matched_curve(pts_ca, f8["curve_points"], sp_curve, 1980.0)

    # 1. US Letter 11 x 8.5 in Landscape (prints 1:1 on any standard home printer!)
    letter_pdf = OUT_DIR / "template_1to1_letter_3pages.pdf"
    render_1to1_pdf(letter_pdf, 11.0, 8.5, pts_ca, curve_1980, rows, station_map)

    # 2. US Tabloid 11 x 17 in Portrait (school/print-shop option)
    tabloid_pdf = OUT_DIR / "template_1to1_tabloid_3pages.pdf"
    render_1to1_pdf(tabloid_pdf, 11.0, 17.0, pts_ca, curve_1980, rows, station_map)

    # 3. Landmark caliper check CSV (12 verified check distances)
    lm_csv = OUT_DIR / "landmark_checks.csv"
    with lm_csv.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["from", "to", "target_CA_mm", "accept_pm_mm", "notes"])
        w.writeheader()
        notes = [
            "N-to-C terminus closure (check with NC 23.4 gauge)",
            "190-Helix axial span (check with H190 65.9 gauge + right-handed check)",
            "N-terminus to 190-Helix center",
            "N-terminus to 220-Loop CYS220",
            "Sialic-acid binding pocket width (check with PKT 72.3 gauge)",
            "Trimer disulfide cysteines span (check with CYS 152.6 gauge)",
            "Beta strand J1 span",
            "Longest beta strand (G3/H3) span",
            "Beta strand H4 span",
            "Beta strand J2 span",
            "Beta hairpin to 220-loop diagonal",
            "Overall long-axis diagonal across fold",
        ]
        for lm, note in zip(gm["geometric_landmarks"], notes):
            d = float(lm["distance_mm"])
            w.writerow(
                {
                    "from": lm["from"],
                    "to": lm["to"],
                    "target_CA_mm": round(d, 1),
                    "accept_pm_mm": 5.0 if d < 100.0 else 8.0,
                    "notes": note,
                }
            )

    # 4. 100-residue marking & tower-station lookup table CSV
    mk_csv = OUT_DIR / "marking_table.csv"
    with mk_csv.open("w", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=["author_seq_num", "res_name", "aa1", "stock_mark_mm", "ss_code", "property_class", "property_color", "jig_tower_id", "jig_stage"],
        )
        w.writeheader()
        for r in rows:
            rn = int(r["author_seq_num"])
            st = station_map.get(rn)
            w.writerow(
                {
                    "author_seq_num": rn,
                    "res_name": r["res_name"],
                    "aa1": r["aa1"],
                    "stock_mark_mm": int(float(r["material_mark_mm"])),
                    "ss_code": r["ss_code"],
                    "property_class": r["property_class"],
                    "property_color": r["property_color"],
                    "jig_tower_id": f"T{st['id']:02d}" if st else "",
                    "jig_stage": ("Stage-1 Lower" if st["layer"] == "lower" else "Stage-2 Upper") if st else "Free",
                }
            )

    # 5. Copy visual reference PNGs into production/INSPECTION/ for one-folder teammate convenience
    for png in ("ruler_folding_map.png", "orthogonal_views.png", "enlarged_turns_and_landmarks.png", "jig_assembly_overview.png"):
        src = RENDER_DIR / png
        if src.exists():
            shutil.copy2(src, OUT_DIR / png)

    print(f"Generated 1:1 inspection templates ({letter_pdf.name}, {tabloid_pdf.name}), landmark_checks.csv, marking_table.csv, and PNGs in {OUT_DIR}.")


if __name__ == "__main__":
    main()
