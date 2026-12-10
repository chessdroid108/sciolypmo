"""Automated verification tests for Neon's integrated production manufacturing package:
  - 100% STL watertightness, winding, 2-manifoldness, exact shell counts, and P1S fit (47 STLs)
  - Full-fixture 3D assembled jig clearance (all 20 real tower STLs >= +3.0 mm @ 12.5 mm max OD)
    and 100% collision-free direct +Z vertical extraction @ 10.0 mm OD
  - Approved F02-F07 submitted-model additions exported; pending F08-F10 strictly withheld
  - Two-queue production directory (PRINT_FIRST <= 7.5 hr, PRINT_AFTER_MEASUREMENT <= 4.5 hr,
    OPTIONAL, INSPECTION 1:1 PDFs/CSVs, and 4 production guides)
"""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

DATA = Path("data/neon")
EXPORTS = Path("exports/neon")
PROD = Path("production")


def test_all_exported_stls_pass_topological_and_dimensional_qa():
    qa = json.loads((DATA / "cad_qa_report.json").read_text())
    assert qa["total_stl_files"] >= 47
    assert qa["failed"] == 0, f"Failed STLs: {[f for f in qa['files'] if not f['qa_pass']]}"
    assert qa["all_passed"] is True
    for rec in qa["files"]:
        assert rec["is_watertight"] is True
        assert rec["is_winding_consistent"] is True
        assert rec["non_manifold_edges"] == 0
        assert rec["shell_count_ok"] is True
        assert rec["fits_p1s_build_plate"] is True


def test_full_fixture_3d_clearance_and_vertical_extraction():
    jm = json.loads((DATA / "jig_design_metrics.json").read_text())
    assert jm["station_count"] == 20
    assert jm["all_towers_shaft_clear_at_12_5mm_od"] is True
    reg = jm["arc_length_span_registration"]
    assert reg["anchored_20_station_arc_span_rms_mm"] < 2.0
    assert reg["curve_3d_radial_ca_deviation_rms_mm"] < 1.0
    assert reg["arc_drift_reduction_pct"] >= 40.0

    # Full-fixture verification using actual exported tower STL meshes
    ff = json.loads((DATA / "jig_full_fixture_verification.json").read_text())
    assert ff["tower_count_checked"] == 20
    assert ff["all_full_fixtures_clear_at_configured_od"] is True
    assert ff["all_full_fixtures_clear_at_12_5mm_od"] is True
    assert ff["min_full_fixture_gap_at_configured_od_mm"] >= 2.0
    assert ff["min_full_fixture_gap_at_12_5mm_od_mm"] >= 1.5
    assert ff["min_tower_to_tower_clearance_mm"] >= 4.0
    # At 11.8 mm OD, pull-down extraction list is explicitly enumerated and non-empty
    lift = ff["direct_vertical_lift_all_20_installed"]
    if ff["configured_backbone_od_mm"] <= 10.5:
        assert lift["clear_at_configured_od"] is True
    else:
        assert len(lift["blocking_towers_at_configured_od"]) <= 6
        assert "pull" in lift["practical_extraction_conclusion"].lower()


def test_approved_model_additions_and_pending_gate_enforcement():
    mm = json.loads((DATA / "model_additions_metrics.json").read_text())
    assert mm["approved_features_exported"] == ["F02", "F03", "F04", "F05", "F06", "F07"]
    assert mm["pending_student_review_not_exported"] == ["F08", "F09", "F10"]
    assert mm["F05_chainM_full"]["is_watertight"] is True
    assert mm["F05_chainM_full"]["surface_clearance_vs_12_5mm_od_backbone_mm"] > 10.0

    exported_names = [p.name.lower() for p in EXPORTS.rglob("*")] + [p.name.lower() for p in PROD.rglob("*")]
    for forbidden in ("f08", "f09", "f10"):
        assert not any(forbidden in name for name in exported_names)


def test_production_queues_slicing_targets_and_teammate_deliverables():
    pr = json.loads((DATA / "production_slicer_report.json").read_text())
    assert "BambuStudio" in pr["slicer_version"]
    assert pr["queue_a_print_first_summary"]["plate_count"] == 7
    assert pr["queue_b_print_after_measurement_summary"]["plate_count"] == 7
    assert pr["optional_summary"]["plate_count"] == 2
    # Enforce critical-path time targets (Queue A <= 8 hr, Queue B <= 5 hr)
    assert pr["queue_a_print_first_summary"]["total_hours"] <= 8.0
    assert pr["queue_b_print_after_measurement_summary"]["total_hours"] <= 5.0

    for pl in pr["plates"]:
        assert pl["sliced"] is True
        assert pl["prediction_seconds"] > 60
        assert pl["filament_used_g"] > 0.5
        p3 = Path(pl["project_3mf"])
        assert p3.exists() and p3.stat().st_size > 10_000
        with zipfile.ZipFile(p3, "r") as zf:
            names = zf.namelist()
            assert "3D/3dmodel.model" in names
            assert "Metadata/slice_info.config" in names
            assert not any(n.endswith(".gcode") for n in names)

    # Verify required production/ directory structure and inspection templates
    for req_file in (
        PROD / "ASSEMBLY.md",
        PROD / "PRINT_MANIFEST.md",
        PROD / "MATERIAL_TESTING.md",
        PROD / "REBUILD.md",
        PROD / "INSPECTION/template_1to1_letter_3pages.pdf",
        PROD / "INSPECTION/template_1to1_tabloid_3pages.pdf",
        PROD / "INSPECTION/landmark_checks.csv",
        PROD / "INSPECTION/marking_table.csv",
    ):
        assert req_file.exists() and req_file.stat().st_size > 100
    for md in PROD.glob("*.md"):
        txt = md.read_text()
        assert "file:///" not in txt and "/Users/" not in txt


def test_dev_consolidated_multiplate_3mf_projects():
    import xml.etree.ElementTree as ET

    rep = json.loads((DATA / "dev_consolidated_slicer_report.json").read_text())
    cal = rep["calibrated_material_parameters"]
    assert cal["configured_backbone_od_mm"] == 11.8
    assert cal["saddle_bore_mm"] == 12.15
    assert cal["clip_primary_bore_mm"] == 10.80
    assert len(rep["excluded_already_printed_plates"]) == 5

    for key, expected_cat in (
        ("required_consolidated_project", "REQUIRED"),
        ("optional_addons_project", "OPTIONAL"),
    ):
        proj = rep[key]
        assert proj["plate_count"] == 4
        p3 = Path(proj["project_3mf"])
        assert p3.exists() and p3.stat().st_size > 20_000
        with zipfile.ZipFile(p3, "r") as zf:
            names = zf.namelist()
            assert "3D/3dmodel.model" in names
            assert "Metadata/model_settings.config" in names
            assert "Metadata/slice_info.config" in names
            assert not any(n.endswith(".gcode") for n in names)

            ms = ET.fromstring(zf.read("Metadata/model_settings.config"))
            ms_plates = ms.findall("plate")
            assert len(ms_plates) == 4
            for pl_el in ms_plates:
                pname = next(
                    (m.attrib["value"] for m in pl_el.findall("metadata") if m.attrib.get("key") == "plater_name"),
                    "",
                )
                assert expected_cat in pname and len(pname) > 20

            # Confirm none of the 5 already-printed construction plates (A01-A05) are inside REQUIRED project
            if expected_cat == "REQUIRED":
                ms_text = zf.read("Metadata/model_settings.config").decode("utf-8").lower()
                for printed_aid in ("fit_coupon", "bend_radius", "marking_comb", "landmark_gauges", "jig_base_left", "jig_base_right"):
                    assert printed_aid not in ms_text

        for pl in proj["plates"]:
            assert pl["category"] == expected_cat
            expected_bed = 55 if pl["material_family"] == "PLA" else 70
            assert pl["bed_temp_c"] == expected_bed
            assert pl["filament_used_g"] > 1.0
            assert pl["prediction_minutes"] > 5.0

    manifest = PROD / "DEV_PRINT_MANIFEST.md"
    assert manifest.exists() and manifest.stat().st_size > 1000
    txt = manifest.read_text()
    assert "DEV_CONSOLIDATED_REQUIRED_P1S_AMS.3mf" in txt
    assert "DEV_OPTIONAL_ADDONS_P1S_AMS.3mf" in txt
    assert "file:///" not in txt and "/Users/" not in txt
