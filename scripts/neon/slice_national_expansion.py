#!/usr/bin/env python3
"""Validate all National-level expansion STLs (watertightness, 0 non-manifold edges, shell counts),
slice the 6 compact expansion batches (E01-E06) offline in Bambu Studio P1S (0.4 mm Textured PEI),
render a clean visual QA gallery, and populate production/NATIONAL_EXPANSION/.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qa_and_render_cad as qa
import rebuild_for_material as rbm
import slice_plates as sp


EXP_STL_DIR = Path("exports/neon/national_expansion")
OUT_DIR = Path("production/NATIONAL_EXPANSION")
DATA_DIR = Path("data/neon")
RENDER_DIR = Path("renders/neon")

EXPECTED_EXP_SHELLS = {
    "model_E_pegs_assortment_10pc_plate.stl": 10,
    "model_E_noncovalent_markers_10pc_plate.stl": 10,
}


def main() -> None:
    parser = argparse.ArgumentParser(description="QA and slice National-level display expansion plates.")
    parser.add_argument("--backbone-od", type=float, default=10.0)
    args = parser.parse_args()
    od_tag = rbm.format_od_tag(args.backbone_od)

    # 1. Topological & dimensional QA on every expansion STL
    qa.EXPECTED_MULTI_SHELLS[f"model_E_collars_4pack_{od_tag}.stl"] = 4
    qa.EXPECTED_MULTI_SHELLS.update(EXPECTED_EXP_SHELLS)

    stls = sorted(EXP_STL_DIR.glob("*.stl"))
    qa_recs = [qa.inspect_stl(p) for p in stls]
    n_pass = sum(1 for r in qa_recs if r["qa_pass"])
    n_fail = len(qa_recs) - n_pass
    print(f"Expansion STL QA: {n_pass}/{len(qa_recs)} PASSED.")
    for r in qa_recs:
        if not r["qa_pass"]:
            print("  FAIL:", r)
    assert n_fail == 0, "Expansion STL QA failed!"

    # 2. Slice 6 compact single-color expansion plates offline in Bambu Studio P1S
    profiles = sp.prepare_offline_profiles()
    pla_dens = float(json.loads(profiles["pla"].read_text())["filament_density"][0])
    petg_dens = float(json.loads(profiles["petg"].read_text())["filament_density"][0])

    collar_stl = str(EXP_STL_DIR / f"model_E_collars_4pack_{od_tag}.stl")
    pegs_stl = str(EXP_STL_DIR / "model_E_pegs_assortment_10pc_plate.stl")
    markers_stl = str(EXP_STL_DIR / "model_E_noncovalent_markers_10pc_plate.stl")

    expansion_specs = [
        (f"E01_collars_4pack_hydrophobic_yellow_{od_tag}_PETG", [collar_stl], "petg", "proc_nosup", "Expansion",
         f"4x Yellow hydrophobic chamfered PETG collars ({od_tag}; fallback: Gray/White PETG + yellow marker)"),
        (f"E02_collars_4pack_hydrophilic_white_{od_tag}_PETG", [collar_stl], "petg", "proc_nosup", "Expansion",
         f"4x White hydrophilic chamfered PETG collars ({od_tag}; fallback: Gray PETG + white marker)"),
        (f"E03_collars_4pack_acidic_red_{od_tag}_PETG", [collar_stl], "petg", "proc_nosup", "Expansion",
         f"4x Red acidic chamfered PETG collars ({od_tag}; fallback: Gray PETG + red marker)"),
        (f"E04_collars_4pack_basic_blue_{od_tag}_PETG", [collar_stl], "petg", "proc_nosup", "Expansion",
         f"4x Blue basic chamfered PETG collars ({od_tag}; fallback: Gray PETG + blue marker)"),
        ("E05_generic_sidechain_pegs_10pc_PLA", [pegs_stl], "pla", "proc_nosup", "Expansion",
         "10x generic hex-plug sidechain pegs (2x short/med/long/hydrophobic + 1x '+' + 1x '-'; OD-independent)"),
        ("E06_noncovalent_markers_10pc_PLA", [markers_stl], "pla", "proc_nosup", "Expansion",
         "10x one-end non-structural noncovalent markers (4x H-bond dots, 3x salt-bridge diamonds, 3x hydrophobic halos; OD-independent)"),
    ]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    recs = rbm.slice_plate_list(expansion_specs, OUT_DIR, profiles, pla_dens, petg_dens, skip_slice=False)

    # Copy individual & plate STLs into production/NATIONAL_EXPANSION/stls/
    stl_out = OUT_DIR / "stls"
    if stl_out.exists():
        shutil.rmtree(stl_out)
    stl_out.mkdir(parents=True, exist_ok=True)
    for p in stls:
        shutil.copy2(p, stl_out / p.name)

    tot_min = round(sum(r["prediction_minutes"] for r in recs), 1)
    tot_g = round(sum(r["filament_used_g"] for r in recs), 2)
    od_indep = [r for r in recs if r["plate_id"].startswith(("E05_", "E06_"))]
    od_dep = [r for r in recs if not r["plate_id"].startswith(("E05_", "E06_"))]

    report = {
        "slicer_version": "BambuStudio-02.09.02.62",
        "printer_profile": "Bambu Lab P1S 0.4 nozzle (Textured PEI Plate, assumed)",
        "configured_backbone_od_mm": args.backbone_od,
        "od_tag": od_tag,
        "stl_qa_total": len(qa_recs),
        "stl_qa_all_passed": True,
        "totals_all_6_expansion_plates": {
            "plate_count": len(recs),
            "total_minutes": tot_min,
            "total_hours": round(tot_min / 60.0, 2),
            "total_filament_g": tot_g,
        },
        "od_independent_pegs_and_markers_E05_E06": {
            "plate_count": len(od_indep),
            "total_minutes": round(sum(r["prediction_minutes"] for r in od_indep), 1),
            "total_filament_g": round(sum(r["filament_used_g"] for r in od_indep), 2),
        },
        "od_dependent_property_collars_E01_E04": {
            "plate_count": len(od_dep),
            "total_minutes": round(sum(r["prediction_minutes"] for r in od_dep), 1),
            "total_filament_g": round(sum(r["filament_used_g"] for r in od_dep), 2),
        },
        "stl_qa_files": qa_recs,
        "plates": recs,
    }
    (DATA_DIR / "national_expansion_slicer_report.json").write_text(json.dumps(report, indent=2) + "\n")

    # 3. Render compact visual gallery of expansion hardware
    gallery = [
        (EXP_STL_DIR / f"model_E_collars_4pack_{od_tag}.stl", "E01–E04: 4-Pack Property Collars", "#eab308"),
        (EXP_STL_DIR / "model_E_peg_short_10mm.stl", "E05: Short Sidechain Peg (10 mm)", "#64748b"),
        (EXP_STL_DIR / "model_E_peg_long_22mm.stl", "E05: Long Sidechain Peg (22 mm)", "#64748b"),
        (EXP_STL_DIR / "model_E_peg_charged_plus_16mm.stl", "E05: Electrostatic '+' Peg", "#2563eb"),
        (EXP_STL_DIR / "model_E_peg_charged_minus_16mm.stl", "E05: Electrostatic '-' Peg", "#dc2626"),
        (EXP_STL_DIR / "model_E_peg_hydrophobic_pack_14mm.stl", "E05: Hydrophobic Packing Peg", "#ca8a04"),
        (EXP_STL_DIR / "model_E_marker_hbond_dashed.stl", "E06: H-Bond Dashed Marker (• • •)", "#0ea5e9"),
        (EXP_STL_DIR / "model_E_marker_saltbridge_diamond.stl", "E06: Salt-Bridge Diamond Marker", "#7c3aed"),
        (EXP_STL_DIR / "model_E_marker_hydrophobic_halo.stl", "E06: Hydrophobic Packing Halo", "#d97706"),
    ]
    fig = plt.figure(figsize=(14, 9), dpi=180)
    for idx, (path, title, col) in enumerate(gallery, start=1):
        ax = fig.add_subplot(3, 3, idx, projection="3d")
        qa.render_mesh_panel(ax, path, title, color=col)
    fig.suptitle("National-Level Display Expansion — Generic Property Collars, Sidechain Pegs & Non-Structural Interaction Markers", fontsize=11.5, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.95])
    render_out = RENDER_DIR / "national_expansion_gallery.png"
    fig.savefig(render_out, dpi=180)
    plt.close(fig)
    shutil.copy2(render_out, OUT_DIR / "national_expansion_gallery.png")

    print(f"\nExpansion totals (all 6 plates): {tot_min} min ({round(tot_min/60, 2)} hr) | {tot_g} g")
    print(f"  OD-independent (E05-E06): {report['od_independent_pegs_and_markers_E05_E06']}")
    print(f"  OD-dependent (E01-E04):   {report['od_dependent_property_collars_E01_E04']}")


if __name__ == "__main__":
    main()
