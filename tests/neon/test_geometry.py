"""Automated verification tests for 3UBE Chain A (153-252) geometric reference
and educational display manifest.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

DATA = Path("data/neon")


def test_residue_table_completeness_and_identities():
    rows = list(csv.DictReader((DATA / "residues.csv").open()))
    assert len(rows) == 100
    nums = [int(r["author_seq_num"]) for r in rows]
    assert nums == list(range(153, 253))
    assert rows[0]["res_name"] == "TRP" and rows[0]["aa1"] == "W"
    assert rows[-1]["res_name"] == "VAL" and rows[-1]["aa1"] == "V"
    # Verify CYS 205 and CYS 220 identities (sponsor Fig 10-1)
    by_num = {int(r["author_seq_num"]): r for r in rows}
    assert by_num[205]["res_name"] == "CYS" and by_num[205]["property_color"] == "green"
    assert by_num[220]["res_name"] == "CYS" and by_num[220]["property_color"] == "green"
    # Linear marks at 10, 30, ..., 1990 mm
    marks = [float(r["material_mark_mm"]) for r in rows]
    assert marks[0] == 10.0 and marks[-1] == 1990.0
    assert np.allclose(np.diff(marks), 20.0)


def test_rigid_transform_handedness_and_invertibility():
    tf = json.loads((DATA / "coordinate_transform.json").read_text())
    R = np.array(tf["rotation_matrix_R"], dtype=float)
    b = np.array(tf["translation_b_mm"], dtype=float)
    s = float(tf["scale_mm_per_angstrom"])

    assert abs(s - 20.0 / 3.8) < 1e-12
    assert abs(np.linalg.det(R) - 1.0) < 1e-12
    assert np.linalg.norm(R.T @ R - np.eye(3)) < 1e-12
    assert tf["roundtrip_max_error_A"] < 1e-11

    rows = list(csv.DictReader((DATA / "residues.csv").open()))
    pdb_pts = np.array([[float(r["pdb_x_A"]), float(r["pdb_y_A"]), float(r["pdb_z_A"])] for r in rows])
    phys_pts = np.array([[float(r["phys_x_mm"]), float(r["phys_y_mm"]), float(r["phys_z_mm"])] for r in rows])

    reproj = s * (pdb_pts @ R.T) + b
    assert np.max(np.linalg.norm(reproj - phys_pts, axis=1)) < 1e-3  # rounded to 4 decimals in CSV
    inv = ((reproj - b) / s) @ R
    assert np.max(np.linalg.norm(inv - pdb_pts, axis=1)) < 1e-11


def test_helix_chirality_and_clearance_metrics():
    m = json.loads((DATA / "geometry_metrics.json").read_text())
    # All 190-helix CA-CA-CA-CA dihedrals must be positive (right-handed)
    dihedrals = m["helix_187_196_chirality_check"]["ca_dihedrals_phys_mm_deg"]
    assert len(dihedrals) == 7
    assert all(d > 0 for d in dihedrals)

    # Fits inside 500 mm rule cube with wide margin
    ext_max = m["ca_bounding_box_mm"]["extents_with_12_5mm_backbone_od_xyz"]
    assert all(v < 300.0 for v in ext_max)

    # Total chord length matches 1980 mm center-to-center within 2 mm
    assert abs(m["segment_length_stats"]["total_chord_minus_nominal_mm"]) < 2.0

    # Zero backbone self-collision even at 12.5 mm max rule OD
    min_pair = m["closest_non_adjacent_ca_pairs_mm"][0]
    assert min_pair["centerline_dist_mm"] > 12.5
    assert min_pair["clearance_at_12_5mm_od_mm"] > 5.0


def test_feature_manifest_gate_and_legend_contract():
    fm = json.loads((DATA / "feature_manifest.json").read_text())
    assert fm["approval_gate_status"] == "PENDING_USER_REVIEW_FOR_RESIDUE_SPECIFIC_ADDITIONS"
    features = fm["ranked_display_features"]
    assert len(features) >= 7
    # Ensure paper-dependent categories remain placeholders, not fabricated residue sets
    by_id = {f["id"]: f for f in features}
    for pid in ("F08", "F09", "F10"):
        assert by_id[pid]["approval_status"] == "placeholder_pending_human_review"
        assert by_id[pid]["quantity"] == 0
    # Ensure source-grounded additions (F05-F07) are held pending approval
    for gid in ("F05", "F06", "F07"):
        assert by_id[gid]["approval_status"] == "source_grounded_pending_user_approval"
    # Verify exact required legend headings appear in SCIENTIFIC_SPEC.md
    spec_text = Path("docs/neon/SCIENTIFIC_SPEC.md").read_text()
    assert "| What is displayed? | How is it displayed? | Why is it displayed? |" in spec_text
