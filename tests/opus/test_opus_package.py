"""Numerical acceptance tests for the Opus manufacturing package (no physical testing implied)."""
import csv
import json
import sys
from pathlib import Path

import numpy as np
import pytest
import trimesh

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "opus"))
D = ROOT / "data" / "opus"
E = ROOT / "exports" / "opus"


def test_centerline_exact_length_and_registration():
    m = json.loads((D / "centerline_metrics.json").read_text())
    c = {x["design_min_bend_radius_centreline_mm"]: x for x in m["cases"]}[12.5]
    assert abs(c["arc_length_mm"] - 1980.0) < 0.05
    assert c["achieved_min_radius_mm"] >= 12.45
    assert c["mark_3d_error_rms_mm"] < 1.5 and c["mark_3d_error_max_mm"] < 3.0
    assert c["mark_3d_error_rms_mm"] < m["neon_length_matched_reference"]["mark_3d_error_rms_mm"]
    assert c["air_gap_at_12p5mm_od_mm"] > 5.0


def test_centerline_files_match_metrics():
    from common import load_centerline, ca_points
    P = load_centerline(12.5)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    assert abs(s[-1] - 1980) < 0.05
    err = np.linalg.norm(P[::10] - ca_points(), axis=1)
    assert err.max() < 3.0


def test_jig_validation():
    v = json.loads((D / "jig_validation_OD10p0.json").read_text())
    assert v["model_lift_off_base_ray_hits"] == 0
    assert v["bridge_lift_off_model_ray_hits"] == 0
    assert v["base_bridge_static_overlap_mm3"] == 0
    assert v["bridge_lowering_ray_hits"] == 0
    assert v["jig_base_fits_p1s"] and v["jig_bridge_fits_p1s"]
    assert v["stations_base"] + v["stations_bridge"] >= 80
    assert v["max_consecutive_unsupported"] <= 3
    assert v["min_foreign_gap_measured_od_plus_tol_mm"] >= 1.0
    assert v["jig_base_mesh"]["watertight"] and v["jig_bridge_mesh"]["watertight"]


@pytest.mark.parametrize("path", sorted(E.rglob("*.stl")), ids=lambda p: p.name)
def test_every_stl_is_watertight_and_fits_p1s(path):
    tm = trimesh.load(path, process=False)
    tm.merge_vertices(merge_tex=True, merge_norm=True, digits_vertex=6)  # STL stores per-face vertices
    assert tm.is_watertight and tm.is_winding_consistent and tm.volume > 0
    assert max(tm.extents[:2]) <= 240 and tm.extents[2] <= 250
    assert tm.bounds[0][2] > -1e-6  # sits on the bed


def test_stations_table_complete():
    rows = list(csv.DictReader(open(D / "jig_stations.csv")))
    assert [int(r["residue"]) for r in rows] == list(range(153, 253))
    assert {r["support"] for r in rows} <= {"base", "bridge", "free"}


def test_slicer_results_present():
    s = json.loads((D / "slice_results.json").read_text())
    assert all("error" not in p for p in s["plates"])
    assert s["total_filament_g"] > 0
