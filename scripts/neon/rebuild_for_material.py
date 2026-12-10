#!/usr/bin/env python3
"""Single-command Tuesday material-dependent rebuild & production plate slicer
for Neon's integrated 2027 Protein Modeling C manufacturing package.

Usage (Tuesday after measuring backbone stock on Queue A fit coupons & bend gauge):
  uv run python scripts/neon/rebuild_for_material.py \
    --backbone-od 9.6 \
    --saddle-clearance 0.35 \
    --clip-clearance 0.20 \
    --endcap-clearance 0.25 \
    --mandrel-springback 0.88

Use --all-queues to build and slice Queue A (PRINT_FIRST), Queue B (PRINT_AFTER_MEASUREMENT),
and OPTIONAL plates together.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

# Reuse Bambu Studio offline profile resolver & 3MF parser from scripts/neon/slice_plates.py
sys.path.insert(0, str(Path(__file__).resolve().parent))
import slice_plates as sp


DATA_DIR = Path("data/neon")
EXPORT_DIR = Path("exports/neon")
PROD_DIR = Path("production")


def format_od_tag(od: float) -> str:
    return f"OD{od:.1f}mm".replace(".0mm", "mm").replace(".", "p")


def slice_plate_list(
    plate_specs: list[tuple[str, list[str], str, str, str, str]],
    out_3mf_dir: Path,
    profiles: dict[str, Path],
    pla_density: float,
    petg_density: float,
    skip_slice: bool = False,
) -> list[dict[str, Any]]:
    out_3mf_dir.mkdir(parents=True, exist_ok=True)
    # Remove stale 3MF files in destination queue dir before writing fresh ones
    for old in out_3mf_dir.glob("*.3mf"):
        old.unlink()

    records: list[dict[str, Any]] = []
    if skip_slice or not sp.BAMBU_BIN.exists():
        for pid, stls, mat_key, proc_key, queue_name, desc in plate_specs:
            records.append(
                {
                    "plate_id": pid,
                    "queue": queue_name,
                    "material": "PLA" if mat_key == "pla" else "PETG",
                    "profile_process": "0.20mm Standard + Tree Auto Supports" if proc_key == "proc_tree" else "0.20mm Standard (No Supports)",
                    "description": desc,
                    "source_stls": stls,
                    "sliced": False,
                }
            )
        return records

    with tempfile.TemporaryDirectory(prefix="neon_prod_bambu_") as tmpdir:
        tmp = Path(tmpdir)
        datadir = tmp / "datadir"
        datadir.mkdir()
        for pid, stls, mat_key, proc_key, queue_name, desc in plate_specs:
            raw_3mf = tmp / f"{pid}_raw.3mf"
            abs_stls = [str(Path(s).resolve()) for s in stls]
            cmd = [
                str(sp.BAMBU_BIN),
                "--datadir", str(datadir),
                "--load-settings", f"{profiles['machine'].resolve()};{profiles[proc_key].resolve()}",
                "--load-filaments", str(profiles[mat_key].resolve()),
                "--arrange", "1",
                "--slice", "0",
                "--export-3mf", str(raw_3mf),
                *abs_stls,
            ]
            proc = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True)
            if proc.returncode != 0 or not raw_3mf.exists():
                raise RuntimeError(f"Bambu Studio slicing failed for {pid}:\n{proc.stdout}\n{proc.stderr}")

            dens = pla_density if mat_key == "pla" else petg_density
            metrics = sp.parse_sliced_3mf(raw_3mf, dens)
            clean_3mf = out_3mf_dir / f"{pid}.3mf"
            sp.strip_gcode_from_3mf(raw_3mf, clean_3mf)

            rec = {
                "plate_id": pid,
                "queue": queue_name,
                "material": "PLA" if mat_key == "pla" else "PETG",
                "profile_process": "0.20mm Standard + Tree Auto Supports" if proc_key == "proc_tree" else "0.20mm Standard (No Supports)",
                "description": desc,
                "source_stls": stls,
                "project_3mf": str(clean_3mf),
                "sliced": True,
                **metrics,
            }
            records.append(rec)
            print(f"  SLICED [{queue_name:8s}] {pid:42s} | {rec['material']:4s} | {rec['prediction_minutes']:6.1f} min | {rec['filament_used_g']:6.2f} g | sup={rec['support_used']}")
    return records


def copy_stls(stls: list[str], dst_dir: Path) -> None:
    stl_dir = dst_dir / "stls"
    stl_dir.mkdir(parents=True, exist_ok=True)
    for s in stls:
        p = Path(s)
        if p.exists():
            shutil.copy2(p, stl_dir / p.name)


def main() -> None:
    parser = argparse.ArgumentParser(description="Rebuild OD-dependent parts and package Queue A/B production plates.")
    parser.add_argument("--backbone-od", type=float, default=10.0, help="Measured backbone OD in mm (Rule: 7.5-12.5)")
    parser.add_argument("--saddle-clearance", type=float, default=0.40, help="Jig U-saddle diametral clearance in mm")
    parser.add_argument("--clip-clearance", type=float, default=0.25, help="Snap-clip & tag diametral clearance in mm")
    parser.add_argument("--endcap-clearance", type=float, default=0.25, help="Terminal endcap diametral clearance in mm")
    parser.add_argument("--mandrel-springback", type=float, default=0.90, help="190-Helix mandrel diameter scale (e.g. 0.90)")
    parser.add_argument("--all-queues", action="store_true", help="Also regenerate & slice Queue A (PRINT_FIRST) and OPTIONAL")
    parser.add_argument("--include-expansion", action="store_true", help="Also rebuild OD-dependent E01-E04 National expansion collars")
    parser.add_argument("--skip-slice", action="store_true", help="Skip Bambu Studio CLI slicing (CAD + QA only)")
    parser.add_argument("--prod-dir", type=Path, default=PROD_DIR)
    parser.add_argument("--export-dir", type=Path, default=EXPORT_DIR)
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    args = parser.parse_args()

    if not (7.5 <= args.backbone_od <= 12.5):
        raise ValueError(f"Rule violation (R2 3.Part I.a / R3 Q3): backbone OD {args.backbone_od} mm is outside 7.5-12.5 mm!")

    py = sys.executable
    od_tag = format_od_tag(args.backbone_od)
    exp = args.export_dir
    data = args.data_dir
    prod = args.prod_dir

    # 1. Regenerate CAD (Queue B only by default; Queue A + B if --all-queues)
    jig_cmd = [
        py, "cad/neon/build_jig_and_coupons.py",
        "--backbone-od", str(args.backbone_od),
        "--saddle-clearance", str(args.saddle_clearance),
        "--mandrel-springback", str(args.mandrel_springback),
        "--export-dir", str(exp),
        "--data-dir", str(data),
    ]
    add_cmd = [
        py, "cad/neon/build_model_additions.py",
        "--backbone-od", str(args.backbone_od),
        "--clip-clearance", str(args.clip_clearance),
        "--endcap-clearance", str(args.endcap_clearance),
        "--export-dir", str(exp / "model_additions"),
        "--data-dir", str(data),
    ]
    if not args.all_queues:
        jig_cmd.append("--only-od-dependent")
        add_cmd.append("--only-od-dependent")

    subprocess.run(jig_cmd, check=True)
    subprocess.run(add_cmd, check=True)

    # 2. Full-fixture 3D clearance & +Z extraction verification
    subprocess.run(
        [
            py, "scripts/neon/verify_assembled_jig.py",
            "--backbone-od", str(args.backbone_od),
            "--tower-dir", str(exp / "aid_folding_jig/towers"),
            "--out-json", str(data / "jig_full_fixture_verification.json"),
        ],
        check=True,
    )
    ff = json.loads((data / "jig_full_fixture_verification.json").read_text())
    if not ff["all_full_fixtures_clear_at_configured_od"]:
        raise RuntimeError(f"Full-fixture clearance check failed at OD={args.backbone_od} mm!")

    # 3. Topological & dimensional STL QA on updated exports (when using default export_dir)
    if exp.resolve() == EXPORT_DIR.resolve():
        subprocess.run([py, "scripts/neon/qa_and_render_cad.py"], check=True)
        qa = json.loads((DATA_DIR / "cad_qa_report.json").read_text())
        if not qa["all_passed"]:
            raise RuntimeError(f"STL QA failed: {qa['failed']} file(s) failed!")

    # 4. Prepare Bambu Studio offline profiles
    profiles = sp.prepare_offline_profiles() if not args.skip_slice and sp.BAMBU_BIN.exists() else {}
    pla_dens = float(json.loads(profiles["pla"].read_text())["filament_density"][0]) if profiles else 1.24
    petg_dens = float(json.loads(profiles["petg"].read_text())["filament_density"][0]) if profiles else 1.27

    # Define Queue A (PRINT_FIRST — OD-independent), Queue B (PRINT_AFTER_MEASUREMENT — OD-dependent), and OPTIONAL
    queue_a_specs = [
        (
            "A01_fit_coupons_and_bend_gauge_PLA",
            [
                str(exp / "aid_fit_coupons/aid_fit_coupons_all_plate.stl"),
                str(exp / "aid_fit_coupons/aid_bend_radius_gauge_compact.stl"),
            ],
            "pla", "proc_nosup", "Queue_A",
            "8/10/12mm PLA fit coupons (+0.15/.35/.55) + compact bend-radius/springback gauge (R5-R10)",
        ),
        (
            "A02_fit_coupon_clips_PETG",
            [str(exp / "aid_fit_coupons/aid_fit_coupon_PETG_clips_8_10_12mm.stl")],
            "petg", "proc_nosup", "Queue_A",
            "Compact 8/10/12mm PETG flex snap-clip & 3.25mm hex-socket test coupon",
        ),
        (
            "A03_marking_comb_and_landmark_gauges_PLA",
            [
                str(exp / "aid_low_filament_backup/aid_backup_marking_comb_200mm.stl"),
                str(exp / "aid_low_filament_backup/aid_backup_landmark_gauges.stl"),
            ],
            "pla", "proc_nosup", "Queue_A",
            "200mm 10-residue linear marking comb + 4 Go/No-Go landmark gauges",
        ),
        (
            "A04_jig_base_left_PLA",
            [str(exp / "aid_folding_jig/aid_jig_base_left.stl")],
            "pla", "proc_nosup", "Queue_A",
            "Open-truss interlocking jig baseboard Left (X=-4..116mm)",
        ),
        (
            "A05_jig_base_right_PLA",
            [str(exp / "aid_folding_jig/aid_jig_base_right.stl")],
            "pla", "proc_nosup", "Queue_A",
            "Open-truss interlocking jig baseboard Right (X=116..238mm)",
        ),
        (
            "A06_model_F05_sialic_acid_chainM_PLA",
            [str(exp / "model_additions/model_F05_sialic_acid_chainM_full.stl")],
            "pla", "proc_tree", "Queue_A",
            "F05 Approved Sialic Acid Sugar (full 4-sugar Chain M, green or white+marker PLA)",
        ),
        (
            "A07_model_F06_cysteines_and_peg_PLA",
            [
                str(exp / "model_additions/model_F06_cysteine_pair_205_220_plate.stl"),
                str(exp / "model_additions/model_F04_universal_sidechain_peg_blank.stl"),
            ],
            "pla", "proc_nosup", "Queue_A",
            "F06 Approved CYS 205 & CYS 220 pegs + universal peg blank (white PLA + yellow SG tip)",
        ),
    ]

    queue_b_specs = [
        (
            f"B01_jig_towers_20_{od_tag}_PLA",
            [str(exp / f"aid_folding_jig/aid_jig_towers_all_20_plate_{od_tag}.stl")],
            "pla", "proc_nosup", "Queue_B",
            f"20 full-fixture-verified removable open-saddle towers ({od_tag}, clr=+{args.saddle_clearance}mm)",
        ),
        (
            f"B02_helix_mandrel_{od_tag}_PLA",
            [str(exp / f"aid_folding_jig/aid_helix_mandrel_187_196_{od_tag}.stl")],
            "pla", "proc_nosup", "Queue_B",
            f"Right-handed 190-Helix winding mandrel ({od_tag}, springback={args.mandrel_springback})",
        ),
        (
            f"B03_model_F02_endcap_N_blue_{od_tag}_PLA",
            [str(exp / f"model_additions/model_F02_endcap_N_blue_{od_tag}.stl")],
            "pla", "proc_nosup", "Queue_B",
            f"F02 Blue N-terminus endcap ({od_tag}, TRP 153)",
        ),
        (
            f"B04_model_F03_endcap_C_red_{od_tag}_PLA",
            [str(exp / f"model_additions/model_F03_endcap_C_red_{od_tag}.stl")],
            "pla", "proc_nosup", "Queue_B",
            f"F03 Red C-terminus endcap ({od_tag}, VAL 252)",
        ),
        (
            f"B05_model_F04_clips_8pack_{od_tag}_PETG",
            [str(exp / f"model_additions/model_F04_ca_property_clips_8pack_with_tight_{od_tag}.stl")],
            "petg", "proc_nosup", "Queue_B",
            f"F04 8x chamfered Gray PETG snap clips ({od_tag}: 6x 10.8mm + 2x 10.5mm tight backups)",
        ),
        (
            f"B06_model_F04_cys_collars_4pack_{od_tag}_PETG",
            [str(exp / f"model_additions/model_F04_ca_property_clips_4pack_{od_tag}.stl")],
            "petg", "proc_nosup", "Queue_B",
            f"F04 4x chamfered PETG C-alpha collars for F06 CYS 205/220 ({od_tag}; Green PETG or Gray PETG + green marker)",
        ),
        (
            f"B07_model_F07_landmark_tags_{od_tag}_PETG",
            [str(exp / f"model_additions/model_F07_landmark_tags_pair_{od_tag}.stl")],
            "petg", "proc_nosup", "Queue_B",
            f"F07 190-HELIX & 220-LOOP chamfered PETG clip tags ({od_tag}; Black PETG or Gray PETG + marker)",
        ),
    ]

    optional_specs = [
        (
            "OPT01_ref_skeleton_1to1_NOT_FOR_IMPOUND_PLA",
            [str(exp / "aid_reference_skeleton/aid_ref_skeleton_1to1_NOT_FOR_IMPOUND.stl")],
            "pla", "proc_tree", "Optional",
            "Optional 1:1 visual reference skeleton (5.1h; SKIPPED by default — replaced by paper templates)",
        ),
        (
            "OPT02_model_F05_sialic_acid_SIA4_alt_PLA",
            [str(exp / "model_additions/model_F05_sialic_acid_SIA4_only.stl")],
            "pla", "proc_tree", "Optional",
            "Optional compact F05 alternative (terminal SIA 4 monosaccharide only)",
        ),
    ]

    # Load previous report if doing Queue-B-only rebuild so Queue A & Optional totals stay intact
    report_path = data / "production_slicer_report.json"
    prev_report = json.loads(report_path.read_text()) if report_path.exists() else {}

    dir_a = prod / "PRINT_FIRST"
    dir_b = prod / "PRINT_AFTER_MEASUREMENT"
    dir_opt = prod / "OPTIONAL"

    if args.all_queues:
        recs_a = slice_plate_list(queue_a_specs, dir_a, profiles, pla_dens, petg_dens, args.skip_slice)
        recs_opt = slice_plate_list(optional_specs, dir_opt, profiles, pla_dens, petg_dens, args.skip_slice)
        # Copy source STLs into PRINT_FIRST/stls and OPTIONAL/stls for direct slicer access
        for _, stls, *_ in queue_a_specs:
            copy_stls(stls, dir_a)
        for _, stls, *_ in optional_specs:
            copy_stls(stls, dir_opt)
    else:
        recs_a = [r for r in prev_report.get("plates", []) if r.get("queue") == "Queue_A"]
        recs_opt = [r for r in prev_report.get("plates", []) if r.get("queue") == "Optional"]

    # Always slice & refresh Queue B (PRINT_AFTER_MEASUREMENT)
    if (dir_b / "stls").exists():
        shutil.rmtree(dir_b / "stls")
    recs_b = slice_plate_list(queue_b_specs, dir_b, profiles, pla_dens, petg_dens, args.skip_slice)
    for _, stls, *_ in queue_b_specs:
        copy_stls(stls, dir_b)

    def summarize(recs: list[dict[str, Any]]) -> dict[str, Any]:
        sliced = [r for r in recs if r.get("sliced")]
        mins = round(sum(r["prediction_minutes"] for r in sliced), 1)
        grams = round(sum(r["filament_used_g"] for r in sliced), 2)
        return {
            "plate_count": len(recs),
            "sliced_count": len(sliced),
            "total_minutes": mins,
            "total_hours": round(mins / 60.0, 2),
            "total_filament_g": grams,
        }

    summary_a = summarize(recs_a)
    summary_b = summarize(recs_b)
    summary_opt = summarize(recs_opt)

    final_report = {
        "slicer_version": "BambuStudio-02.09.02.62",
        "printer_profile": "Bambu Lab P1S 0.4 nozzle (Textured PEI Plate, assumed)",
        "active_material_parameters": {
            "backbone_od_mm": args.backbone_od,
            "od_tag": od_tag,
            "saddle_clearance_mm": args.saddle_clearance,
            "clip_clearance_mm": args.clip_clearance,
            "endcap_clearance_mm": args.endcap_clearance,
            "mandrel_springback_factor": args.mandrel_springback,
            "status": "PROVISIONAL_DEFAULT_PENDING_TUESDAY_PHYSICAL_TEST" if args.backbone_od == 10.0 else "PHYSICALLY_CALIBRATED_SILICONE_TAPED_ARMS_WIRE",
        },
        "full_fixture_clearance_mm": ff["min_full_fixture_gap_at_configured_od_mm"],
        "direct_vertical_lift_clear": ff["direct_vertical_lift_all_20_installed"]["clear_at_configured_od"],
        "queue_a_print_first_summary": summary_a,
        "queue_b_print_after_measurement_summary": summary_b,
        "required_critical_path_total": {
            "plate_count": summary_a["plate_count"] + summary_b["plate_count"],
            "total_minutes": round(summary_a["total_minutes"] + summary_b["total_minutes"], 1),
            "total_hours": round((summary_a["total_minutes"] + summary_b["total_minutes"]) / 60.0, 2),
            "total_filament_g": round(summary_a["total_filament_g"] + summary_b["total_filament_g"], 2),
        },
        "optional_summary": summary_opt,
        "plates": recs_a + recs_b + recs_opt,
    }
    report_path.write_text(json.dumps(final_report, indent=2) + "\n")

    print("\n=== PRODUCTION QUEUE SUMMARY ===")
    print(f"Queue A (PRINT_FIRST, Sun-Mon):             {summary_a['plate_count']} plates | {summary_a['total_hours']:.2f} hr ({summary_a['total_minutes']:.1f} min) | {summary_a['total_filament_g']:.2f} g")
    print(f"Queue B (PRINT_AFTER_MEASUREMENT, Tue):     {summary_b['plate_count']} plates | {summary_b['total_hours']:.2f} hr ({summary_b['total_minutes']:.1f} min) | {summary_b['total_filament_g']:.2f} g")
    print(f"Critical Path Total (Queue A + Queue B):    {final_report['required_critical_path_total']['plate_count']} plates | {final_report['required_critical_path_total']['total_hours']:.2f} hr | {final_report['required_critical_path_total']['total_filament_g']:.2f} g")
    print(f"Optional (SKIPPED for Wed assembly):        {summary_opt['plate_count']} plates | {summary_opt['total_hours']:.2f} hr | {summary_opt['total_filament_g']:.2f} g")
    if args.include_expansion:
        subprocess.run(
            [py, "cad/neon/build_national_expansion.py", "--backbone-od", str(args.backbone_od), "--clip-clearance", str(args.clip_clearance)],
            check=True,
        )
        if not args.skip_slice and sp.BAMBU_BIN.exists():
            subprocess.run([py, "scripts/neon/slice_national_expansion.py", "--backbone-od", str(args.backbone_od)], check=True)

    print(f"Full-fixture clearance @ {args.backbone_od} mm OD: +{ff['min_full_fixture_gap_at_configured_od_mm']} mm | Direct +Z lift clear: {ff['direct_vertical_lift_all_20_installed']['clear_at_configured_od']}")


if __name__ == "__main__":
    main()
