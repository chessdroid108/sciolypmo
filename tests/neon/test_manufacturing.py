"""Automated verification tests for Neon's manufacturing package:
  - 100% STL watertightness, winding, 2-manifoldness, exact shell counts, and P1S fit
  - 20-station modular folding jig shaft clearances (>= 3.0 mm @ 12.5 mm max OD) & mark error reduction
  - Approved F02-F07 submitted-model additions exported; pending F08-F10 strictly withheld
  - Offline Bambu Studio P1S slicing metrics & valid compact 3MF project archives
"""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

DATA = Path("data/neon")
EXPORTS = Path("exports/neon")


def test_all_exported_stls_pass_topological_and_dimensional_qa():
    qa = json.loads((DATA / "cad_qa_report.json").read_text())
    assert qa["total_stl_files"] >= 45
    assert qa["failed"] == 0, f"Failed STLs: {[f for f in qa['files'] if not f['qa_pass']]}"
    assert qa["all_passed"] is True
    for rec in qa["files"]:
        assert rec["is_watertight"] is True
        assert rec["is_winding_consistent"] is True
        assert rec["non_manifold_edges"] == 0
        assert rec["shell_count_ok"] is True
        assert rec["fits_p1s_build_plate"] is True


def test_jig_tower_clearances_and_residue_mark_registration():
    jm = json.loads((DATA / "jig_design_metrics.json").read_text())
    assert jm["station_count"] == 20
    assert jm["all_towers_collision_free_at_12_5mm_od"] is True
    assert jm["min_tower_surface_gap_vs_12_5mm_od_mm"] >= 3.0
    assert jm["min_tower_surface_gap_vs_10mm_od_mm"] >= 4.0
    assert jm["reference_skeleton_watertight"] is True
    # Single-plate P1S fit for 1:1 reference skeleton
    rx, ry, rz = jm["reference_skeleton_bbox_mm"]
    assert rx < 245.0 and ry < 220.0 and rz < 250.0

    reg = jm["residue_mark_registration"]
    assert reg["anchored_20_station_span_rms_mm"] < 2.0
    assert reg["anchored_20_station_max_interior_drift_mm"] < reg["unanchored_max_along_arc_drift_mm"]
    assert reg["drift_reduction_pct"] >= 40.0


def test_approved_model_additions_and_pending_gate_enforcement():
    mm = json.loads((DATA / "model_additions_metrics.json").read_text())
    assert mm["approved_features_exported"] == ["F02", "F03", "F04", "F05", "F06", "F07"]
    assert mm["pending_student_review_not_exported"] == ["F08", "F09", "F10"]
    assert mm["F05_chainM_full"]["is_watertight"] is True
    assert mm["F05_chainM_full"]["surface_clearance_vs_12_5mm_od_backbone_mm"] > 10.0

    # Ensure no F08/F09/F10 STLs were prematurely generated
    exported_names = [p.name.lower() for p in EXPORTS.rglob("*")]
    for forbidden in ("f08", "f09", "f10"):
        assert not any(forbidden in name for name in exported_names)


def test_offline_bambu_studio_slicing_report_and_3mf_plates():
    sr = json.loads((DATA / "slicer_report.json").read_text())
    assert "BambuStudio" in sr["slicer_version"]
    assert len(sr["plates"]) == 16
    for pl in sr["plates"]:
        assert pl["prediction_seconds"] > 60
        assert pl["filament_used_g"] > 0.5
        assert pl["filament_used_m"] > 0.1
        p3 = Path(pl["project_3mf"])
        assert p3.exists() and p3.stat().st_size > 10_000
        with zipfile.ZipFile(p3, "r") as zf:
            names = zf.namelist()
            assert "3D/3dmodel.model" in names
            assert "Metadata/slice_info.config" in names
            # Ensure bulky raw gcode was stripped cleanly
            assert not any(n.endswith(".gcode") for n in names)
