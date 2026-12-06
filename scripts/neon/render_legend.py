#!/usr/bin/env python3
"""Validate student_additions_inventory.csv and generate a print-ready 8.5 x 5.5 inch
half-letter landscape Model Description Legend PDF (Rule 3.Part I.e exact 3-column headings)
plus editable Markdown template.

Usage:
  uv run python scripts/neon/render_legend.py
  uv run python scripts/neon/render_legend.py --include-pending   # default: shows APPROVED + subtle pending slots
  uv run python scripts/neon/render_legend.py --approved-only     # for final competition print!
"""

from __future__ import annotations

import argparse
import csv
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle


INV_CSV = Path("production/NATIONAL_EXPANSION/student_additions_inventory.csv")
OUT_PDF = Path("production/NATIONAL_EXPANSION/legend_half_letter_8p5x5p5.pdf")
OUT_MD = Path("production/NATIONAL_EXPANSION/LEGEND_TEMPLATE.md")

VALID_STATUSES = {"APPROVED", "PENDING_STUDENT_REVIEW"}
REQUIRED_HEADINGS = ("What is displayed?", "How is it displayed?", "Why is it displayed?")


def validate_inventory(rows: list[dict[str, str]]) -> None:
    for r in rows:
        fid = r["feature_id"].strip()
        st = r["status"].strip()
        assert st in VALID_STATUSES, f"Invalid status '{st}' on {fid}"
        if st == "APPROVED":
            assert r["source_citation"].strip(), f"APPROVED feature {fid} missing source_citation"
            assert r["legend_what"].strip() and r["legend_how"].strip() and r["legend_why"].strip(), (
                f"APPROVED feature {fid} missing legend text"
            )
            assert "PENDING" not in r["legend_what"].upper(), f"APPROVED feature {fid} still contains PENDING text"


def render_half_letter_pdf(rows: list[dict[str, str]], pdf_path: Path, approved_only: bool) -> None:
    """Render exact 8.5 x 5.5 inch half-letter landscape Model Description Legend PDF."""
    display_rows = [r for r in rows if (r["status"] == "APPROVED" or not approved_only)]

    fig = plt.figure(figsize=(8.5, 5.5), dpi=300)
    ax = fig.add_axes([0.03, 0.04, 0.94, 0.92])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Compact title line at top
    ax.text(
        0.0, 0.985,
        "Model Description Legend — PDB 3UBE Chain A (Res 153–252) | 2027 Protein Modeling C",
        fontsize=8.5, fontweight="bold", va="top", ha="left", color="#111827",
    )
    ax.text(
        1.0, 0.985,
        "8.5\" × 5.5\" Half-Letter | Print 100%",
        fontsize=6.5, va="top", ha="right", color="#64748b",
    )

    # Column X boundaries (What: 24%, How: 34%, Why: 42%)
    cols = [0.0, 0.24, 0.58, 1.0]
    y_top = 0.945
    hdr_h = 0.052

    # Header bar
    ax.add_patch(Rectangle((0.0, y_top - hdr_h), 1.0, hdr_h, facecolor="#1e293b", edgecolor="#0f172a", lw=0.8))
    for i, heading in enumerate(REQUIRED_HEADINGS):
        ax.text(cols[i] + 0.008, y_top - hdr_h / 2.0, heading, fontsize=7.6, fontweight="bold", color="white", va="center", ha="left")
        if i > 0:
            ax.plot([cols[i], cols[i]], [0.02, y_top], color="#94a3b8", lw=0.6, zorder=5)

    # Compute row heights dynamically so 12-14 rows fit crisply with zero overlap
    avail_h = (y_top - hdr_h) - 0.025
    n_rows = max(len(display_rows), 10)
    row_h = avail_h / n_rows

    wrap_widths = (31, 44, 56)
    y_cur = y_top - hdr_h
    for idx, r in enumerate(display_rows):
        is_pending = r["status"] != "APPROVED"
        bg = "#f8fafc" if (idx % 2 == 0 and not is_pending) else ("#ffffff" if not is_pending else "#fefce8")
        ax.add_patch(Rectangle((0.0, y_cur - row_h), 1.0, row_h, facecolor=bg, edgecolor="#cbd5e1", lw=0.45))

        texts = (r["legend_what"], r["legend_how"], r["legend_why"])
        txt_col = "#64748b" if is_pending else "#0f172a"
        font_sz = 5.9 if n_rows >= 11 else 6.4
        for ci, (t, w) in enumerate(zip(texts, wrap_widths)):
            wrapped = "\n".join(textwrap.wrap(t, width=w)[:3])
            ax.text(
                cols[ci] + 0.007, y_cur - row_h / 2.0, wrapped,
                fontsize=font_sz, va="center", ha="left", color=txt_col,
                style="italic" if is_pending else "normal",
                linespacing=1.12,
            )
        y_cur -= row_h

    # Outer table border
    ax.add_patch(Rectangle((0.0, y_cur), 1.0, y_top - y_cur, facecolor="none", edgecolor="#0f172a", lw=0.9, zorder=10))
    ax.text(
        0.0, 0.006,
        "Noncovalent markers (dashed dots • • • = H-bond; diamonds = salt bridge; halo = hydrophobic packing) attach at one end only and are non-structural.",
        fontsize=5.4, color="#475569", va="bottom", ha="left",
    )

    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(pdf_path, format="pdf")
    plt.close(fig)


def render_markdown(rows: list[dict[str, str]], md_path: Path) -> None:
    lines = [
        "# Model Description Legend Template (8.5\" × 5.5\" Half-Letter)\n\n",
        "Generated directly from [student_additions_inventory.csv](student_additions_inventory.csv) via `uv run python scripts/neon/render_legend.py`.\n\n",
        "- **Rule `3.Part I.e` required paper size:** `8.5\" × 5.5\"` (half-letter landscape; print [legend_half_letter_8p5x5p5.pdf](legend_half_letter_8p5x5p5.pdf) at 100%).\n",
        "- **For final tournament print:** Update student-approved rows in `student_additions_inventory.csv` from `PENDING_STUDENT_REVIEW` to `APPROVED` (with source citations) and run `uv run python scripts/neon/render_legend.py --approved-only`.\n\n",
        "| What is displayed? | How is it displayed? | Why is it displayed? |\n",
        "|---|---|---|\n",
    ]
    for r in rows:
        lines.append(f"| {r['legend_what']} | {r['legend_how']} | {r['legend_why']} |\n")
    md_path.write_text("".join(lines))


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate student inventory and render 8.5x5.5 half-letter legend PDF.")
    parser.add_argument("--inventory", type=Path, default=INV_CSV)
    parser.add_argument("--out-pdf", type=Path, default=OUT_PDF)
    parser.add_argument("--out-md", type=Path, default=OUT_MD)
    parser.add_argument("--approved-only", action="store_true", help="Exclude PENDING_STUDENT_REVIEW placeholder rows")
    args = parser.parse_args()

    rows = list(csv.DictReader(args.inventory.open()))
    validate_inventory(rows)
    render_half_letter_pdf(rows, args.out_pdf, approved_only=args.approved_only)
    render_markdown(rows, args.out_md)
    n_app = sum(1 for r in rows if r["status"] == "APPROVED")
    n_pend = sum(1 for r in rows if r["status"] == "PENDING_STUDENT_REVIEW")
    print(f"Validated inventory ({n_app} APPROVED, {n_pend} PENDING_STUDENT_REVIEW) -> {args.out_pdf} & {args.out_md}")


if __name__ == "__main__":
    main()
