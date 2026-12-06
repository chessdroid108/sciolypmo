"""Generate docs/opus/PRINT_MANIFEST.md and docs/opus/VALIDATION.md from the data files."""
from __future__ import annotations

import csv
import json

from common import DOCS, OPUS_DATA


def j(name):
    return json.loads((OPUS_DATA / name).read_text())


def manifest():
    s = j("slice_results.json")
    L = ["# Opus print manifest (component level)", "",
         f"Slicer: {s['slicer']}.  ", f"**Limitation:** {s['limitation']}  ",
         "Times/masses below are real slicer outputs for these exact meshes with that profile (0.20 mm, 2 walls, "
         "15 % gyroid unless noted). They are not Bambu Studio numbers; expect roughly +/-15 %.", "",
         "Plate 3MFs (arranged, slicer-ready geometry) are in `exports/opus/plates/`; per-part STL/3MF in "
         "`exports/opus/{jig,hardware,display,coupons,aids}/`.", "",
         "| Plate | Priority | Contents (qty) | Material / colour | Supports | Est. time | Filament | Role |",
         "|---|---|---|---|---|---|---|---|"]
    for p in s["plates"]:
        cont = "<br>".join(f"{c['file'].split('/')[-1]} x{c['qty']}" for c in p["contents"])
        L.append(f"| {p['plate']} | {p['priority']} | {cont} | {p['material']} / {p['colour']} | "
                 f"{'organic (auto)' if p['supports'] else 'none'}{' + brim' if '--brim-width' in p.get('extra_slicer_args', []) else ''} | "
                 f"{p.get('estimated_time')} | {p.get('filament_g')} g | {p['stage']} |")
    L += ["", f"**Standard set total (P01-P12, excluding the optional fast jig variants P04F/P05F):** "
          f"{s['total_estimated_minutes'] / 60:.1f} h, {s['total_filament_g']:.0f} g.", "",
          "## Per-model quantities (submitted model only)", "",
          "| ID | Part | Qty on model | Colour (fallback) |", "|---|---|---|---|",
          "| F02 | N-terminus endcap | 1 | blue PLA |",
          "| F03 | C-terminus endcap | 1 | red PLA |",
          "| F04/F06 | Universal socket collar at Cys205, Cys220 (property collar = green) | 2 | green PLA (white PLA + green paint marker) |",
          "| F06 | Cys side-chain body + sulfur atom | 2 + 2 | gray PLA + yellow PLA (paint the gray ball yellow) |",
          "| F05 | Sialic-acid receptor analog, full chain M (or SIA4-only variant) | 1 | green PLA (white + green paint marker) |",
          "| F05 | Tether socket collars (mounts, not property markers) | 2 | gray PLA or gray PETG |",
          "| F07 | Landmark tag plates '190 HELIX', '220 LOOP' | 2 | black PLA, white raised text (AMS or white paint pen) |",
          "| F07 | Tag socket collars | 2 | black PLA |",
          "| F08-F10 | Pending student approval - generated on demand with `sidechain_tool.py` | 0 | property colour of each residue |",
          "", "Construction aids (never impounded): jig base + bridge, marking comb, half-scale reference, all coupons.",
          "", "## Colour fallbacks", "",
          "* Yellow/green PLA not delivered: print green parts in white PLA and colour fully with a green paint marker; "
          "print sulfur balls in gray/white and colour yellow.",
          "* No white for tag text: print tags in black only and dab the raised letter tops with a white paint pen.",
          "* PETG unavailable for collars: PLA collars work if the clip coupon shows they snap on without cracking; "
          "otherwise use the 0.3 mm interference variant.",
          "* Do not paint the gray backbone; paint only printed parts."]
    (DOCS / "PRINT_MANIFEST.md").write_text("\n".join(L) + "\n")


def validation():
    c = j("centerline_metrics.json")
    v = j("jig_validation_OD10p0.json")
    seq = j("folding_sequence.json")
    parts = j("parts_mesh_report_OD10p0.json")
    meta = j("parts_metadata_OD10p0.json")
    ref = j("reference_report.json")
    hints = j("attachment_roll_hints.json")
    L = ["# Opus numerical validation", "",
         "> Everything in this file is **numerical** (computed from the 3UBE coordinates and the exported meshes). "
         "**No physical print, fit, bend or folding test has been performed.** Physical tests required before "
         "production are listed in `README.md` section 6.", "",
         "## 1. Continuous backbone path and residue-mark registration", "",
         "Model: 1980 mm inextensible rod (2 mm links), 20 mm marks, min centreline bend radius R, optimised to "
         "minimise 3D distance between each mark and its C-alpha (`scripts/opus/centerline.py`).", "",
         "| R centreline (mm) | inner R @10 mm OD | arc length (mm) | mark error RMS / p95 / max (mm) | along-arc drift max (mm) | min non-local centreline gap (mm) | air gap @12.5 mm OD |",
         "|---|---|---|---|---|---|---|"]
    for k in c["cases"]:
        L.append(f"| {k['design_min_bend_radius_centreline_mm']} | {k['inner_bend_radius_at_10mm_od_mm']} | {k['arc_length_mm']} | "
                 f"{k['mark_3d_error_rms_mm']} / {k['mark_3d_error_p95_mm']} / {k['mark_3d_error_max_mm']} | "
                 f"{k['along_arc_drift_max_abs_mm']} | {k['min_nonlocal_centreline_distance_mm']} | {k['air_gap_at_12p5mm_od_mm']} |")
    nb = c["neon_length_matched_reference"]
    L += ["", f"Baseline (shared spec, length-matched blend): mark error RMS {nb['mark_3d_error_rms_mm']} / max "
          f"{nb['mark_3d_error_max_mm']} mm. At the design radius R = 12.5 mm the optimised rod improves this to "
          f"RMS {[k for k in c['cases'] if k['design_min_bend_radius_centreline_mm'] == 12.5][0]['mark_3d_error_rms_mm']} / "
          f"max {[k for k in c['cases'] if k['design_min_bend_radius_centreline_mm'] == 12.5][0]['mark_3d_error_max_mm']} mm "
          "with the exact 1980 mm length (uniform 20 mm marks, no re-marking).", "",
          "**Bend-radius requirement (key physical constraint):** registration is ~1 mm for R <= 12.5 mm but degrades "
          "sharply above ~13 mm (the tightest C-alpha turn, ARG224, has a 13.3 mm circumradius). At R = 17.5 mm the "
          "best rod self-contacts. The rod must reach centreline R <= 12.5 mm without its OD dropping below 7.5 mm.",
          "", "## 2. Folding jig (OD 10.0 mm build)", "", "| Check | Result |", "|---|---|"]
    rows = [
        ("Stations held (base / bridge / free)", f"{v['stations_base']} / {v['stations_bridge']} / {len(v['stations_unsupported'])}"),
        ("Free residues", ", ".join(map(str, v["stations_unsupported"]))),
        ("Max consecutive free residues / longest unsupported rod span", f"{v['max_consecutive_unsupported']} / {v['max_unsupported_rod_span_mm']} mm"),
        ("Notch -> true C-alpha, held stations (RMS / max)", f"{v['notch_to_CA_error_supported_rms_mm']} / {v['notch_to_CA_error_supported_max_mm']} mm"),
        ("Min air gap jig <-> any other rod part @ measured OD + 0.4 mm", f"{v['min_foreign_gap_measured_od_plus_tol_mm']} mm"),
        ("Same @ 12.5 mm rule-maximum OD", f"{v['min_foreign_gap_at_12p5mm_od_mm']} mm"),
        ("Own-trough clearance (min, nominal OD; polygonisation ~0.03 mm)", f"{v['min_own_trough_clearance_mm']} mm"),
        ("Lift model off base: rod-surface rays (+Z) hitting base", f"{v['model_lift_off_base_ray_hits']} of {v['extraction_rays']}"),
        ("Lift bridge off model: rod-surface rays (-Z) hitting bridge", f"{v['bridge_lift_off_model_ray_hits']} of {v['extraction_rays']}"),
        ("Base/bridge static overlap; lowering-path ray hits", f"{v['base_bridge_static_overlap_mm3']} mm^3; {v['bridge_lowering_ray_hits']}"),
        ("Post tilt max / tilted posts", f"{v['post_tilt_deg_max']} deg / {v['posts_tilted']}"),
        ("Base print envelope / fits P1S", f"{v['jig_base_extents_mm']} mm / {v['jig_base_fits_p1s']}"),
        ("Bridge print envelope / fits P1S", f"{v['jig_bridge_extents_mm']} mm / {v['jig_bridge_fits_p1s']}"),
        ("Base mesh: watertight / bodies / volume", f"{v['jig_base_mesh']['watertight']} / {v['jig_base_mesh']['bodies']} / {v['jig_base_mesh']['volume_cm3']} cm^3"),
        ("Bridge mesh: watertight / bodies / volume", f"{v['jig_bridge_mesh']['watertight']} / {v['jig_bridge_mesh']['bodies']} / {v['jig_bridge_mesh']['volume_cm3']} cm^3"),
        ("Folding order thread-under count (N->C / C->N / best middle-out)",
         f"{seq['counts']['N_to_C']} / {seq['counts']['C_to_N']} / {seq['counts']['middle_out']} -> use {seq['recommended_order']}"),
        ("Thread-under residues (recommended order)", ", ".join(map(str, seq["recommended_thread_under"]))),
    ]
    L += [f"| {a} | {b} |" for a, b in rows]
    L += ["", "Extraction is verified by casting rays from 16 points around the rod surface every 1 mm: a hit means a "
          "jig solid lies directly above (base) / below (bridge) the rod and would block a straight lift. Every saddle "
          "wall is a vertical plane by construction, so all saddles also print without supports.", "",
          "## 3. Printable parts", "", "| File | watertight | bodies | extents (mm) | volume (cm^3) |", "|---|---|---|---|---|"]
    for k, r in parts.items():
        L.append(f"| {k} | {r['watertight']} | {r['bodies']} | {r['extents_mm']} | {r['volume_cm3']} |")
    h = ref["half_scale_trace"]
    L.append(f"| aids/reference_half_scale_trace | {h['watertight']} | {h['bodies']} | {h['extents_mm']} | {h['volume_cm3']} |")
    L += ["", "Clip/coupon files with 2-3 bodies are intentional (separate small test pieces on one plate).", "",
          "## 4. Display-addition placement", ""]
    for key in ("F05_chainM_full", "F05_SIA4_only"):
        for t in meta[key]["tethers"]:
            L.append(f"* {key} tether to {t['atom']}: gray socket collar at stock {t['collar_stock_mark_mm']} mm "
                     f"(between residues {t['between_residues'][0]}/{t['between_residues'][1]}), tether {t['tether_length_mm']} mm, "
                     f"clearance to other rod {t['tether_clearance_to_rod_mm']} mm.")
    for key in ("F06_CYS205", "F06_CYS220"):
        m = meta[key]
        L.append(f"* {key}: green socket collar at stock {m['collar_stock_mark_mm']} mm; CA->CB at "
                 f"{m['CA_CB_angle_to_rod_tangent_deg']} deg to rod; prints with max {m['print_overhang_deg_peg']} deg lean (no supports needed by geometry).")
    for key in ("F07_190_HELIX", "F07_220_LOOP"):
        m = meta[key]
        L.append(f"* {key}: black socket collar at stock {m['collar_stock_mark_mm']} mm; best flag direction clearance {m['flag_clearance_mm']} mm.")
    L += ["", "Roll-alignment hints (socket/flag points toward this residue's C-alpha):", ""]
    for k, hh in hints.items():
        L.append(f"* {k}: toward residue {hh['point_toward_residue']} (within {hh['angle_error_deg']} deg)")
    L += ["", "## 5. Landmark caliper targets", "", "| From | To | C-alpha target (mm) | design-rod marks (mm) | accept +/- (mm) |", "|---|---|---|---|---|"]
    for r in ref["landmarks"]:
        L.append(f"| {r['from']} | {r['to']} | {r['target_CA_mm']} | {r['design_rod_mark_mm']} | {r['accept_pm_mm']} |")
    L += ["", "Right-handed 190-helix check on the design marks (C-alpha pseudo-dihedrals 187-196): all positive.", ""]
    (DOCS / "VALIDATION.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    manifest()
    validation()
    print("docs written")
