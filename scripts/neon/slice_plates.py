#!/usr/bin/env python3
"""Offline Bambu Studio CLI slicing pipeline for Neon's Bambu Lab P1S (0.4 mm nozzle) plates.

1. Flattens official Bambu Studio JSON profile inheritance chains (machine, process, PLA, PETG)
   into reproducible offline profile JSONs under cad/neon/slicer_profiles/.
2. Slices every production plate offline with BambuStudio CLI (no printer login or cloud needed).
3. Parses exact measured slicer outputs (print time, filament meters, filament grams, layers,
   support usage) directly from Metadata/slice_info.config and Metadata/plate_1.gcode.
4. Saves compact slicer-ready .3mf project files (with embedded P1S settings & arrangement,
   stripped of large raw gcode blobs for clean Git storage) to exports/neon/plates_3mf/.
5. Writes measured metrics to data/neon/slicer_report.json.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any


BAMBU_BIN = Path("/Applications/BambuStudio.app/Contents/MacOS/BambuStudio")
BBL_ROOT = Path("/Applications/BambuStudio.app/Contents/Resources/profiles/BBL")
PROFILE_OUT = Path("cad/neon/slicer_profiles")
PLATES_3MF_DIR = Path("exports/neon/plates_3mf")
DATA_DIR = Path("data/neon")


def resolve_bbl_profile(subdir: str, filename: str) -> dict[str, Any]:
    """Recursively flatten a Bambu Studio JSON profile's `inherits` chain."""
    p = BBL_ROOT / subdir / filename
    data = json.loads(p.read_text())
    parent_name = data.get("inherits")
    if parent_name:
        parent_file = parent_name if parent_name.endswith(".json") else f"{parent_name}.json"
        if (BBL_ROOT / subdir / parent_file).exists():
            base = resolve_bbl_profile(subdir, parent_file)
            merged = dict(base)
            merged.update(data)
            merged.pop("inherits", None)
            return merged
    data.pop("inherits", None)
    return data


def prepare_offline_profiles() -> dict[str, Path]:
    PROFILE_OUT.mkdir(parents=True, exist_ok=True)

    machine = resolve_bbl_profile("machine", "Bambu Lab P1S 0.4 nozzle.json")
    machine["from"] = "system"

    proc_nosup = resolve_bbl_profile("process", "0.20mm Standard @BBL X1C.json")
    proc_nosup["enable_support"] = "0"
    proc_nosup["brim_type"] = "auto_brim"
    proc_nosup["curr_bed_type"] = "Textured PEI Plate"

    proc_tree = dict(proc_nosup)
    proc_tree["name"] = "0.20mm Standard @BBL X1C TreeSupport"
    proc_tree["enable_support"] = "1"
    proc_tree["support_type"] = "tree(auto)"
    proc_tree["support_on_build_plate_only"] = "1"
    proc_tree["support_threshold_angle"] = "30"

    pla = resolve_bbl_profile("filament", "Bambu PLA Basic @BBL P1S 0.4 nozzle.json")
    petg = resolve_bbl_profile("filament", "Bambu PETG HF @BBL P1S 0.4 nozzle.json")

    out = {
        "machine": PROFILE_OUT / "p1s_04_machine.json",
        "proc_nosup": PROFILE_OUT / "p1s_020_standard_nosupport.json",
        "proc_tree": PROFILE_OUT / "p1s_020_standard_tree_support.json",
        "pla": PROFILE_OUT / "p1s_pla_basic.json",
        "petg": PROFILE_OUT / "p1s_petg_hf.json",
    }
    out["machine"].write_text(json.dumps(machine, indent=2) + "\n")
    out["proc_nosup"].write_text(json.dumps(proc_nosup, indent=2) + "\n")
    out["proc_tree"].write_text(json.dumps(proc_tree, indent=2) + "\n")
    out["pla"].write_text(json.dumps(pla, indent=2) + "\n")
    out["petg"].write_text(json.dumps(petg, indent=2) + "\n")
    return out


def parse_sliced_3mf(path_3mf: Path, filament_density_g_cm3: float) -> dict[str, Any]:
    with zipfile.ZipFile(path_3mf, "r") as zf:
        slice_xml = zf.read("Metadata/slice_info.config").decode("utf-8", errors="ignore")
        gcode_bytes = zf.read("Metadata/plate_1.gcode") if "Metadata/plate_1.gcode" in zf.namelist() else b""

    root = ET.fromstring(slice_xml)
    plate = root.find("plate")
    meta = {m.attrib["key"]: m.attrib["value"] for m in plate.findall("metadata")}
    fil = plate.find("filament")
    used_m = float(fil.attrib.get("used_m", "0.0")) if fil is not None else 0.0
    used_g_xml = float(fil.attrib.get("used_g", "0.0")) if fil is not None else 0.0
    pred_s = int(float(meta.get("prediction", "0")))
    support_used = meta.get("support_used", "false") == "true"

    # Extract exact gcode header stats (total filament weight, model printing time, total layers)
    gcode_head = gcode_bytes[:12000].decode("utf-8", errors="ignore")
    gcode_tail = gcode_bytes[-12000:].decode("utf-8", errors="ignore")
    combined = gcode_head + "\n" + gcode_tail

    m_layers = re.search(r"total layer number:\s*(\d+)", combined, re.I)
    layers = int(m_layers.group(1)) if m_layers else None

    m_weight = re.search(r"total filament weight \[g\]\s*[:=]\s*([0-9.]+)", combined, re.I)
    used_g_gcode = float(m_weight.group(1)) if m_weight else None

    m_time = re.search(r"total estimated time:\s*([^\r\n;]+)", combined, re.I)
    time_str = m_time.group(1).strip() if m_time else f"{pred_s // 3600}h {(pred_s % 3600) // 60}m {pred_s % 60}s"

    # Cross-check gram mass from exact sliced filament length (1.75 mm dia = 2.40528 mm^2 area)
    # 1 m of 1.75 mm filament = 2.40528 cm^3
    calc_g = round(used_m * 2.405281875 * filament_density_g_cm3, 2)
    final_g = used_g_gcode if (used_g_gcode and used_g_gcode > 0) else (used_g_xml if used_g_xml > 0 else calc_g)

    return {
        "prediction_seconds": pred_s,
        "prediction_minutes": round(pred_s / 60.0, 1),
        "estimated_time_str": time_str,
        "filament_used_m": round(used_m, 2),
        "filament_used_g": round(final_g, 2),
        "filament_used_g_from_xml": round(used_g_xml, 2),
        "filament_used_g_from_gcode": round(used_g_gcode, 2) if used_g_gcode is not None else None,
        "filament_used_g_length_crosscheck": calc_g,
        "layer_count": layers,
        "support_used": support_used,
    }


def strip_gcode_from_3mf(src: Path, dst: Path) -> None:
    """Copy a sliced 3MF into a compact project 3MF (keeps geometry, P1S settings, slice_info,
    and previews, drops multi-MB raw gcode so Git stays clean)."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(src, "r") as zin, zipfile.ZipFile(dst, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            if item.filename.endswith((".gcode", ".gcode.md5")):
                continue
            zout.writestr(item, zin.read(item.filename))


def main() -> None:
    assert BAMBU_BIN.exists(), f"Bambu Studio not found at {BAMBU_BIN}"
    profiles = prepare_offline_profiles()
    PLATES_3MF_DIR.mkdir(parents=True, exist_ok=True)

    # Read actual Bambu filament densities from resolved JSONs
    pla_density = float(json.loads(profiles["pla"].read_text())["filament_density"][0])
    petg_density = float(json.loads(profiles["petg"].read_text())["filament_density"][0])

    plate_specs = [
        ("P01a_aid_fit_coupons_PLA", ["exports/neon/aid_fit_coupons/aid_fit_coupons_all_plate.stl"], "pla", "proc_nosup", "construction_aid", False, "Priority 1: 8/10/12mm OD fit coupons (PLA)"),
        ("P01b_aid_fit_coupons_PETG", ["exports/neon/aid_fit_coupons/aid_fit_coupons_all_plate.stl"], "petg", "proc_nosup", "construction_aid", False, "Priority 1: 8/10/12mm OD fit coupons (PETG flex)"),
        ("P02_aid_backup_comb_and_gauges_PLA", ["exports/neon/aid_low_filament_backup/aid_backup_marking_comb_200mm.stl", "exports/neon/aid_low_filament_backup/aid_backup_landmark_gauges.stl"], "pla", "proc_nosup", "construction_aid", False, "Low-filament backup: 200mm comb + 4 landmark gauges"),
        ("P03_aid_jig_base_left_PLA", ["exports/neon/aid_folding_jig/aid_jig_base_left.stl"], "pla", "proc_nosup", "construction_aid", False, "Open-truss jig baseboard Left (pre-Dec 8)"),
        ("P04_aid_jig_base_right_PLA", ["exports/neon/aid_folding_jig/aid_jig_base_right.stl"], "pla", "proc_nosup", "construction_aid", False, "Open-truss jig baseboard Right (pre-Dec 8)"),
        ("P05_aid_jig_towers_20_OD10mm_PLA", ["exports/neon/aid_folding_jig/aid_jig_towers_all_20_plate_OD10mm.stl"], "pla", "proc_nosup", "construction_aid", True, "20 collision-verified removable open-saddle towers"),
        ("P06_aid_helix_mandrel_OD10mm_PLA", ["exports/neon/aid_folding_jig/aid_helix_mandrel_187_196_OD10mm.stl"], "pla", "proc_nosup", "construction_aid", True, "Right-handed 190-Helix winding mandrel"),
        ("P07_aid_ref_skeleton_1to1_PLA", ["exports/neon/aid_reference_skeleton/aid_ref_skeleton_1to1_NOT_FOR_IMPOUND.stl"], "pla", "proc_tree", "construction_aid", False, "1:1 single-plate visual reference skeleton (NEVER impounded)"),
        ("P08a_model_F02_endcap_N_blue_PLA", ["exports/neon/model_additions/model_F02_endcap_N_blue_OD10mm.stl"], "pla", "proc_nosup", "submitted_model_addition", True, "F02 Blue N-terminus endcap (TRP 153)"),
        ("P08b_model_F03_endcap_C_red_PLA", ["exports/neon/model_additions/model_F03_endcap_C_red_OD10mm.stl"], "pla", "proc_nosup", "submitted_model_addition", True, "F03 Red C-terminus endcap (VAL 252)"),
        ("P09a_model_F04_clips_6pack_PETG", ["exports/neon/model_additions/model_F04_ca_property_clips_6pack_OD10mm.stl"], "petg", "proc_nosup", "submitted_model_addition", True, "F04 Flexible gray PETG snap clips (6-pack: F05 tethers + spares)"),
        ("P09b_model_F04_clips_6pack_PLA", ["exports/neon/model_additions/model_F04_ca_property_clips_6pack_OD10mm.stl"], "pla", "proc_nosup", "submitted_model_addition", True, "F04 C-alpha property collars (6-pack: green/white/color PLA)"),
        ("P10a_model_F05_sialic_acid_chainM_PLA", ["exports/neon/model_additions/model_F05_sialic_acid_chainM_full.stl"], "pla", "proc_tree", "submitted_model_addition", False, "F05 Approved Sialic Acid Sugar (full 4-sugar Chain M, green/white PLA)"),
        ("P10b_model_F05_sialic_acid_SIA4_alt_PLA", ["exports/neon/model_additions/model_F05_sialic_acid_SIA4_only.stl"], "pla", "proc_tree", "submitted_model_addition", False, "F05 Alternative compact SIA4 monosaccharide only"),
        ("P11_model_F06_cysteines_and_peg_PLA", ["exports/neon/model_additions/model_F06_cysteine_pair_205_220_plate.stl", "exports/neon/model_additions/model_F04_universal_sidechain_peg_blank.stl"], "pla", "proc_nosup", "submitted_model_addition", False, "F06 Approved CYS 205 & CYS 220 pegs + universal peg blank"),
        ("P12_model_F07_landmark_tags_PLA", ["exports/neon/model_additions/model_F07_landmark_tags_pair_OD10mm.stl"], "pla", "proc_nosup", "submitted_model_addition", True, "F07 Approved 190-HELIX & 220-LOOP embossed clip tags"),
    ]

    results = []
    with tempfile.TemporaryDirectory(prefix="neon_bambu_") as tmpdir:
        tmp = Path(tmpdir)
        datadir = tmp / "datadir"
        datadir.mkdir()
        for plate_id, stls, mat_key, proc_key, cat, od_dep, desc in plate_specs:
            raw_3mf = tmp / f"{plate_id}_raw.3mf"
            abs_stls = [str(Path(s).resolve()) for s in stls]
            cmd = [
                str(BAMBU_BIN),
                "--datadir", str(datadir),
                "--load-settings", f"{profiles['machine'].resolve()};{profiles[proc_key].resolve()}",
                "--load-filaments", str(profiles[mat_key].resolve()),
                "--arrange", "1",
                "--slice", "0",
                "--export-3mf", str(raw_3mf),
                *abs_stls,
            ]
            # Run from tmp so BambuStudio's result.json does not dirty repo root
            proc = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True)
            if proc.returncode != 0 or not raw_3mf.exists():
                raise RuntimeError(f"Bambu Studio slicing failed for {plate_id}:\n{proc.stdout}\n{proc.stderr}")

            dens = pla_density if mat_key == "pla" else petg_density
            metrics = parse_sliced_3mf(raw_3mf, dens)
            clean_3mf = PLATES_3MF_DIR / f"{plate_id}.3mf"
            strip_gcode_from_3mf(raw_3mf, clean_3mf)

            rec = {
                "plate_id": plate_id,
                "category": cat,
                "material": "PLA" if mat_key == "pla" else "PETG",
                "profile_process": "0.20mm Standard + Tree Auto Supports" if proc_key == "proc_tree" else "0.20mm Standard (No Supports)",
                "od_dependent": od_dep,
                "description": desc,
                "source_stls": stls,
                "project_3mf": str(clean_3mf),
                **metrics,
            }
            results.append(rec)
            print(f"  SLICED {plate_id:42s} | {rec['material']:4s} | {rec['prediction_minutes']:6.1f} min | {rec['filament_used_g']:6.2f} g | sup={rec['support_used']}")

    # Summaries (excluding optional P10b alternative from primary total)
    primary = [r for r in results if r["plate_id"] != "P10b_model_F05_sialic_acid_SIA4_alt_PLA"]
    aids = [r for r in primary if r["category"] == "construction_aid"]
    models = [r for r in primary if r["category"] == "submitted_model_addition"]
    pre_dec8 = [r for r in primary if not r["od_dependent"]]
    post_dec8 = [r for r in primary if r["od_dependent"]]

    summary = {
        "slicer_binary": str(BAMBU_BIN),
        "slicer_version": "BambuStudio-02.09.02.62",
        "printer_profile": "Bambu Lab P1S 0.4 nozzle (assumed)",
        "pla_density_g_cm3": pla_density,
        "petg_density_g_cm3": petg_density,
        "totals_primary_package": {
            "plate_count": len(primary),
            "total_time_minutes": round(sum(r["prediction_minutes"] for r in primary), 1),
            "total_time_hours": round(sum(r["prediction_minutes"] for r in primary) / 60.0, 2),
            "total_filament_g": round(sum(r["filament_used_g"] for r in primary), 2),
            "construction_aids_time_hours": round(sum(r["prediction_minutes"] for r in aids) / 60.0, 2),
            "construction_aids_filament_g": round(sum(r["filament_used_g"] for r in aids), 2),
            "submitted_model_additions_time_hours": round(sum(r["prediction_minutes"] for r in models) / 60.0, 2),
            "submitted_model_additions_filament_g": round(sum(r["filament_used_g"] for r in models), 2),
            "pre_dec8_od_independent_time_hours": round(sum(r["prediction_minutes"] for r in pre_dec8) / 60.0, 2),
            "pre_dec8_od_independent_filament_g": round(sum(r["filament_used_g"] for r in pre_dec8), 2),
            "post_dec8_od_dependent_time_hours": round(sum(r["prediction_minutes"] for r in post_dec8) / 60.0, 2),
            "post_dec8_od_dependent_filament_g": round(sum(r["filament_used_g"] for r in post_dec8), 2),
        },
        "plates": results,
    }
    (DATA_DIR / "slicer_report.json").write_text(json.dumps(summary, indent=2) + "\n")
    print("\n=== REAL BAMBU STUDIO P1S SLICING TOTALS (PRIMARY PACKAGE) ===")
    print(json.dumps(summary["totals_primary_package"], indent=2))


if __name__ == "__main__":
    main()
