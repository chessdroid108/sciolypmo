"""Automated verification tests for 3UBE Chain A (153-252) geometric reference,
continuous rounded-bend arc length, swept-backbone clearance, reproducible source
comparison, and repository-relative documentation links.
"""

from __future__ import annotations

import csv
import importlib.util
import json
import re
from pathlib import Path

import numpy as np

DATA = Path("data/neon")
DOCS = Path("docs/neon")


def _load_extract_module():
    spec = importlib.util.spec_from_file_location("extract_geometry", Path("scripts/neon/extract_geometry.py"))
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def test_residue_table_completeness_and_numbering_reconciliation():
    rows = list(csv.DictReader((DATA / "residues.csv").open()))
    assert len(rows) == 100
    nums = [int(r["author_seq_num"]) for r in rows]
    assert nums == list(range(153, 253))
    # Verify exact author_seq_num vs label_seq_id offset across all 100 residues
    for r in rows:
        assert int(r["label_seq_id"]) == int(r["author_seq_num"]) - 1
    assert rows[0]["res_name"] == "TRP" and int(rows[0]["label_seq_id"]) == 152
    assert rows[1]["res_name"] == "LEU" and int(rows[1]["label_seq_id"]) == 153
    assert rows[-1]["res_name"] == "VAL" and int(rows[-1]["label_seq_id"]) == 251

    by_num = {int(r["author_seq_num"]): r for r in rows}
    assert by_num[205]["res_name"] == "CYS" and by_num[205]["property_color"] == "green"
    assert by_num[220]["res_name"] == "CYS" and by_num[220]["property_color"] == "green"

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
    assert np.max(np.linalg.norm(reproj - phys_pts, axis=1)) < 1e-3
    inv = ((reproj - b) / s) @ R
    assert np.max(np.linalg.norm(inv - pdb_pts, axis=1)) < 1e-11


def test_continuous_rounded_length_and_swept_clearance():
    m = json.loads((DATA / "geometry_metrics.json").read_text())
    # Chirality
    dihedrals = m["helix_187_196_chirality_check"]["ca_dihedrals_phys_mm_deg"]
    assert len(dihedrals) == 7 and all(d > 0 for d in dihedrals)

    # Envelope vs 500 mm rule cube
    assert all(v < 300.0 for v in m["ca_bounding_box_mm"]["extents_with_12_5mm_backbone_od_xyz"])

    # Continuous rounded-bend path brackets 1980 mm between inscribed fillets and cubic spline
    cb = m["continuous_rounded_backbone_analysis"]
    assert all(c["continuous_arc_length_mm"] < 1980.0 for c in cb["corner_filleted_C1_cases"])
    assert cb["interpolating_cubic_spline"]["spline_arc_length_mm"] > 1980.0
    lm = cb["length_matched_1980mm_smooth_curve"]
    assert abs(lm["achieved_arc_length_mm"] - 1980.0) < 0.05
    assert lm["radial_deviation_from_ca_rms_mm"] < 1.5

    # All 5 continuous swept-backbone clearance checks exceed max 12.5 mm OD with >7 mm air gap
    sc = m["swept_backbone_clearance"]
    for key in (
        "non_adjacent_segments_sep_ge_3",
        "near_turn_segments_sep_eq_2",
        "filleted_R8mm_continuous_curve_nonlocal_sep_ge_45mm",
        "length_matched_1980mm_curve_nonlocal_sep_ge_45mm",
        "interpolating_spline_curve_nonlocal_sep_ge_45mm",
    ):
        assert sc[key]["surface_gap_at_12_5mm_od_mm"] > 7.0, f"Insufficient clearance in {key}"


def test_reproducible_metrics_recomputation_and_source_comparison():
    mod = _load_extract_module()
    rows = list(csv.DictReader((DATA / "residues.csv").open()))
    pts = np.array([[float(r["phys_x_mm"]), float(r["phys_y_mm"]), float(r["phys_z_mm"])] for r in rows])
    res_nums = [int(r["author_seq_num"]) for r in rows]
    m = json.loads((DATA / "geometry_metrics.json").read_text())

    # Recompute R=8 mm fillet, cubic spline, length-matched curve, and swept clearance live
    f8 = mod.analyze_filleted_backbone(pts, 8.0)
    sp_stats, sp_curve = mod.analyze_interpolating_spline(pts)
    lm_stats, lm_curve = mod.solve_length_matched_curve(pts, f8["curve_points"], sp_curve, 1980.0)
    sc_live = mod.analyze_swept_clearance(pts, res_nums, f8["curve_points"], lm_curve, sp_curve)

    assert abs(f8["continuous_arc_length_mm"] - m["continuous_rounded_backbone_analysis"]["corner_filleted_C1_cases"][1]["continuous_arc_length_mm"]) < 0.1
    assert abs(sp_stats["spline_arc_length_mm"] - m["continuous_rounded_backbone_analysis"]["interpolating_cubic_spline"]["spline_arc_length_mm"]) < 0.1
    assert abs(lm_stats["achieved_arc_length_mm"] - 1980.0) < 0.05
    assert abs(sc_live["non_adjacent_segments_sep_ge_3"]["min_centerline_dist_mm"] - m["swept_backbone_clearance"]["non_adjacent_segments_sep_ge_3"]["min_centerline_dist_mm"]) < 0.05

    # Verify full edited-PDB comparison record covers Chain A, Chain M, SS, and SSBOND
    ed = m["edited_pdb_comparison"]
    assert ed["performed"] is True
    assert ed["chain_A_153_252_atom_count"] == 812
    assert ed["max_ca_diff_A"] == 0.0
    assert ed["max_all_atom_diff_A"] == 0.0
    assert ed["chain_M_ligand_atom_count"] == 57
    assert ed["chain_M_max_atom_diff_A"] == 0.0
    assert ed["secondary_structure_exact_match"] is True
    assert ed["fragment_disulfides_exact_match"] is True
    assert ed["fragment_disulfides_edited"] == [["A", 205, "C", 220], ["A", 220, "E", 205]]


def test_feature_manifest_and_portable_relative_doc_links():
    fm = json.loads((DATA / "feature_manifest.json").read_text())
    by_id = {f["id"]: f for f in fm["ranked_display_features"]}
    for aid in ("F05", "F06", "F07"):
        assert by_id[aid]["approval_status"] == "approved_for_manufacturing"
    for pid in ("F08", "F09", "F10"):
        assert by_id[pid]["approval_status"] == "placeholder_pending_human_review"
        assert by_id[pid]["quantity"] == 0

    spec_text = (DOCS / "SCIENTIFIC_SPEC.md").read_text()
    assert "| What is displayed? | How is it displayed? | Why is it displayed? |" in spec_text
    assert "`label_seq_id = 152`" in spec_text
    assert "`label_seq_id = 153`" in spec_text

    # Zero machine-local links or absolute user paths in docs/neon/ or data/neon/
    md_link_re = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
    for md in DOCS.glob("*.md"):
        content = md.read_text()
        assert "file:///" not in content, f"Machine-local file:/// link found in {md}"
        assert "/Users/" not in content, f"Machine-local /Users/ path found in {md}"
        for target in md_link_re.findall(content):
            if target.startswith(("http://", "https://", "#")):
                continue
            resolved = (md.parent / target).resolve()
            assert resolved.exists(), f"Broken relative link {target} in {md} -> {resolved}"
    for jf in DATA.glob("*.json"):
        text = jf.read_text()
        assert "/Users/" not in text, f"Machine-local /Users/ path found in {jf}"
