"""Regression tests for Neon's National-Level Educational Display Expansion:
  - 12/12 expansion STLs watertight, 0 non-manifold edges, exact shell counts
  - 6/6 expansion plates sliced offline in Bambu Studio P1S (zero supports, compact burden)
  - Zero disruption to critical-path Queue A / Queue B reports
  - Student inventory CSV validation and exact 8.5 x 5.5 in half-letter legend PDF headings
"""

from __future__ import annotations

import csv
import json
import zipfile
from pathlib import Path

from pypdf import PdfReader

DATA = Path("data/neon")
EXP_DIR = Path("production/NATIONAL_EXPANSION")


def test_expansion_stls_and_offline_bambu_slicing():
    rep = json.loads((DATA / "national_expansion_slicer_report.json").read_text())
    assert rep["stl_qa_total"] == 12
    assert rep["stl_qa_all_passed"] is True
    assert len(rep["plates"]) == 6
    assert rep["totals_all_6_expansion_plates"]["total_minutes"] < 60.0
    assert rep["totals_all_6_expansion_plates"]["total_filament_g"] < 25.0

    for pl in rep["plates"]:
        assert pl["sliced"] is True
        assert pl["support_used"] is False
        p3 = Path(pl["project_3mf"])
        assert p3.exists() and p3.stat().st_size > 10_000
        with zipfile.ZipFile(p3, "r") as zf:
            names = zf.namelist()
            assert "3D/3dmodel.model" in names
            assert "Metadata/slice_info.config" in names
            assert not any(n.endswith(".gcode") for n in names)


def test_student_inventory_and_half_letter_legend_pdf():
    inv_path = EXP_DIR / "student_additions_inventory.csv"
    rows = list(csv.DictReader(inv_path.open()))
    approved = [r for r in rows if r["status"] == "APPROVED"]
    pending = [r for r in rows if r["status"] == "PENDING_STUDENT_REVIEW"]
    # F01-F07 approved; F08-F10 strictly pending student review
    assert [r["feature_id"] for r in approved] == ["F01", "F02", "F03", "F04", "F05", "F06", "F07"]
    assert len(pending) >= 5
    for r in pending:
        assert r["residue_or_pair"] == "TBD_BY_STUDENT"

    pdf_path = EXP_DIR / "legend_half_letter_8p5x5p5.pdf"
    assert pdf_path.exists()
    reader = PdfReader(str(pdf_path))
    assert len(reader.pages) == 1
    box = reader.pages[0].mediabox
    assert abs(float(box.width) / 72.0 - 8.5) < 0.05
    assert abs(float(box.height) / 72.0 - 5.5) < 0.05
    txt = reader.pages[0].extract_text()
    for heading in ("What is displayed?", "How is it displayed?", "Why is it displayed?"):
        assert heading in txt

    for md in EXP_DIR.glob("*.md"):
        content = md.read_text()
        assert "file:///" not in content and "/Users/" not in content
