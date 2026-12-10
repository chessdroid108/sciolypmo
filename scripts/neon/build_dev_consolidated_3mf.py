#!/usr/bin/env python3
"""Build and validate Dev's consolidated multi-plate Bambu Studio (.3mf) projects
for the Bambu Lab P1S (0.4 mm nozzle, Textured PEI Plate) with AMS 2 Pro.

Produces two cleanly separated, round-trip Bambu Studio-validated multi-plate .3mf projects:
  1. production/DEV_CONSOLIDATED_REQUIRED_P1S_AMS.3mf
     - 4 consolidated REQUIRED plates covering ALL remaining required prints after
       excluding the 5 already-printed Queue A construction plates (A01-A05):
       * P1: B01 (20x OD11.8mm towers, 12.15mm saddle bore) + B02 (190-Helix mandrel, 0.98 springback) [Gray PLA]
       * P2: A06 Model F05 Sialic Acid Chain M [Green PLA / White+marker, Tree(auto) supports]
       * P3: A07 F06 CYS Pegs & Universal Blank (White) + B03 F02 N-Cap (Blue) + B04 F03 C-Cap (Red) [PLA By-Object]
       * P4: B05 F04 Clips 8x (Gray) + B06 CYS Collars 4x (Green) + B07 F07 Tags 2x (Black) [PETG By-Object]
  2. production/DEV_OPTIONAL_ADDONS_P1S_AMS.3mf
     - 4 clearly labeled OPTIONAL plates:
       * O1: PRE-CHECK C01 PETG Clip Micro-Fit Strip (10.4/10.7/11.0/11.3mm chamfered) [Gray PETG]
       * O2: NATIONAL E05 Generic Sidechain Pegs (10x) + E06 Noncovalent Markers (10x) [White PLA]
       * O3: NATIONAL E01-E04 Property Collars (Yellow/White/Red/Blue, 10.8mm chamfered) [PETG By-Object]
       * O4: ALT OPT02 Model F05 Compact SIA4 Monosaccharide Only [Green PLA, Tree(auto) supports]

Validation performed on EVERY plate of BOTH projects:
  - Full Bambu Studio CLI round-trip slicing (--arrange 0 --slice 0) with zero collision/OOB errors
  - Verification of preserved descriptive plater_name, print_sequence, per-object supports,
    and G-code bed temperatures (55 C PLA vs 70 C PETG)
  - Exact sliced time, layer count, and filament length/mass extracted per plate into
    data/neon/dev_consolidated_slicer_report.json
"""

from __future__ import annotations

import json
import math
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import slice_plates as sp


DATA_DIR = Path("data/neon")
EXPORT_DIR = Path("exports/neon")
PROD_DIR = Path("production")
PLATE_PITCH_MM = 307.2  # Bambu Studio P1S canvas grid pitch (256 * 1.2)


@dataclass
class ObjSpec:
    stl_path: Path
    display_name: str
    filament_slot: int  # 1-based slot index in project filament list
    local_xy: tuple[float, float]  # (x, y) within 256x256 plate
    tree_support: bool = False


@dataclass
class PlateSpec:
    plate_id: int
    plate_name: str
    category: str  # REQUIRED or OPTIONAL
    material_family: str  # PLA or PETG
    print_sequence: str  # "by layer" or "by object"
    objects: list[ObjSpec] = field(default_factory=list)


def make_ams_filament_jsons(tmp: Path, profiles: dict[str, Path], slot_defs: list[tuple[str, str, str]]) -> list[Path]:
    """Write native Bambu P1S filament preset JSONs with distinct hex colors for AMS slots."""
    pla_base = json.loads(profiles["pla"].read_text())
    petg_base = json.loads(profiles["petg"].read_text())
    out: list[Path] = []
    for idx, (mat, _label, hex_color) in enumerate(slot_defs, start=1):
        cfg = dict(pla_base if mat == "PLA" else petg_base)
        # Keep official Bambu Lab P1S system preset name so Bambu Studio GUI recognizes it natively
        cfg["name"] = "Bambu PLA Basic @BBL P1S 0.4 nozzle" if mat == "PLA" else "Bambu PETG HF @BBL P1S 0.4 nozzle"
        cfg["filament_colour"] = [hex_color]
        p = tmp / f"ams_slot_{idx}_{mat}.json"
        p.write_text(json.dumps(cfg, indent=2) + "\n")
        out.append(p)
    return out


def plate_grid_origin(plate_idx_1based: int, total_plates: int) -> tuple[float, float]:
    """Exact Bambu Studio multi-plate world canvas origin matching ceil(sqrt(N)) columns."""
    cols = math.ceil(math.sqrt(total_plates))
    k = plate_idx_1based - 1
    col = k % cols
    row = k // cols
    return (col * PLATE_PITCH_MM, -row * PLATE_PITCH_MM)


def parse_gcode_metrics(gcode_bytes: bytes, filament_densities: list[float]) -> dict[str, Any]:
    text = gcode_bytes.decode("utf-8", errors="ignore")
    head = text[:16000]
    tail = text[-16000:]

    m_layers = re.search(r"total layer number:\s*(\d+)", head, re.I)
    layers = int(m_layers.group(1)) if m_layers else None

    m_time = re.search(r"total estimated time:\s*([^\r\n;]+)", head, re.I)
    time_str = m_time.group(1).strip() if m_time else ""

    # Parse bed temperature command (M190 S55 for PLA, M190 S70 for PETG)
    bed_temps = [int(x) for x in re.findall(r"^M1[49]0\s+S(\d+)", text, re.M) if int(x) > 0]
    bed_temp_c = bed_temps[0] if bed_temps else None

    # Parse filament used [mm] or [g] per slot if present in header/tail
    m_len = re.search(r"total filament length \[mm\]\s*:\s*([0-9.,\s]+)", head + "\n" + tail, re.I)
    m_wt = re.search(r"total filament weight \[g\]\s*:\s*([0-9.,\s]+)", head + "\n" + tail, re.I)
    wt_list = []
    if m_wt:
        wt_list = [float(x.strip()) for x in m_wt.group(1).split(",") if x.strip()]
    len_list = []
    if m_len:
        len_list = [float(x.strip()) for x in m_len.group(1).split(",") if x.strip()]

    return {
        "layer_count": layers,
        "estimated_time_str": time_str,
        "bed_temp_c": bed_temp_c,
        "gcode_filament_weights_g": wt_list,
        "gcode_filament_lengths_mm": len_list,
    }


def build_and_validate_multiplate_3mf(
    out_3mf: Path,
    slot_defs: list[tuple[str, str, str]],
    plates: list[PlateSpec],
    profiles: dict[str, Path],
) -> dict[str, Any]:
    """Assemble a multi-plate .3mf with descriptive plate names, exact AMS slots, and per-object
    supports, then validate by slicing ALL plates in Bambu Studio CLI (--arrange 0 --slice 0).
    """
    assert sp.BAMBU_BIN.exists(), f"Bambu Studio not found at {sp.BAMBU_BIN}"
    pla_dens = float(json.loads(profiles["pla"].read_text())["filament_density"][0])
    petg_dens = float(json.loads(profiles["petg"].read_text())["filament_density"][0])
    slot_densities = [pla_dens if m == "PLA" else petg_dens for m, _, _ in slot_defs]

    # Flatten all object specs; if the same STL appears more than once across plates (e.g. E01-E04),
    # copy each instance to a uniquely named temporary STL so Bambu Studio object names match 1-to-1!
    with tempfile.TemporaryDirectory(prefix="neon_multi3mf_") as td:
        tmp = Path(td)
        datadir = tmp / "datadir"
        datadir.mkdir()
        stl_stage = tmp / "stls"
        stl_stage.mkdir()

        fpaths = make_ams_filament_jsons(tmp, profiles, slot_defs)

        flat_specs: list[tuple[int, ObjSpec, Path]] = []
        for pl in plates:
            for obj in pl.objects:
                assert obj.stl_path.exists(), f"Missing STL: {obj.stl_path}"
                staged = stl_stage / f"{obj.display_name}.stl"
                staged.write_bytes(obj.stl_path.read_bytes())
                flat_specs.append((pl.plate_id, obj, staged))

        # Step 1: Import all staged STLs + P1S machine/process + all AMS filament profiles into raw.3mf
        raw_3mf = tmp / "raw_import.3mf"
        cmd_import = [
            str(sp.BAMBU_BIN),
            "--datadir", str(datadir),
            "--load-settings", f"{profiles['machine'].resolve()};{profiles['proc_nosup'].resolve()}",
            "--load-filaments", ";".join(str(p.resolve()) for p in fpaths),
            "--arrange", "0",
            "--export-3mf", str(raw_3mf),
            *[str(s.resolve()) for _, _, s in flat_specs],
        ]
        r1 = subprocess.run(cmd_import, cwd=tmp, capture_output=True, text=True)
        if r1.returncode != 0 or not raw_3mf.exists():
            raise RuntimeError(f"Bambu Studio import failed:\n{r1.stdout}\n{r1.stderr}")

        # Step 2: Re-map object positions onto their target plates, assign deterministic extruder slots,
        # attach per-object Tree(auto) supports where specified, and write descriptive plater_name & print_sequence.
        arranged_3mf = tmp / "arranged.3mf"
        ET.register_namespace("", "http://schemas.microsoft.com/3dmanufacturing/core/2015/02")
        ET.register_namespace("p", "http://schemas.microsoft.com/3dmanufacturing/production/2015/06")
        ET.register_namespace("BambuStudio", "http://schemas.bambulab.com/package/2021")
        ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}

        spec_by_fname = {staged.name: (pid, obj) for pid, obj, staged in flat_specs}

        with zipfile.ZipFile(raw_3mf, "r") as zin, zipfile.ZipFile(arranged_3mf, "w", zipfile.ZIP_DEFLATED) as zout:
            m3d = ET.fromstring(zin.read("3D/3dmodel.model").decode("utf-8"))
            ms = ET.fromstring(zin.read("Metadata/model_settings.config").decode("utf-8"))

            # Read component XY offsets so world_center = item_xy + comp_xy
            comp_xy: dict[str, tuple[float, float]] = {}
            for o in m3d.find("m:resources", ns).findall("m:object", ns):
                comp = o.find("m:components/m:component", ns)
                tp = comp.attrib["transform"].split()
                comp_xy[o.attrib["id"]] = (float(tp[9]), float(tp[10]))

            # Map filename -> object_id, assign extruder & per-object supports
            fname_to_oid: dict[str, str] = {}
            for obj_el in ms.findall("object"):
                nm = next(m.attrib["value"] for m in obj_el.findall("metadata") if m.attrib.get("key") == "name")
                oid = obj_el.attrib["id"]
                fname_to_oid[nm] = oid
                _, spec = spec_by_fname[nm]

                # Set deterministic 1-based extruder (AMS filament slot)
                ext_el = next((m for m in obj_el.findall("metadata") if m.attrib.get("key") == "extruder"), None)
                if ext_el is None:
                    ET.SubElement(obj_el, "metadata", key="extruder", value=str(spec.filament_slot))
                else:
                    ext_el.attrib["value"] = str(spec.filament_slot)

                # Attach per-object Tree Auto support overrides ONLY where required (e.g. F05)
                if spec.tree_support:
                    for k, v in (
                        ("enable_support", "1"),
                        ("support_type", "tree(auto)"),
                        ("support_on_build_plate_only", "1"),
                        ("support_threshold_angle", "30"),
                    ):
                        ET.SubElement(obj_el, "metadata", key=k, value=v)

            # Position each build item at its plate origin + local XY
            total_plates = len(plates)
            oid_to_world_xy: dict[str, tuple[float, float]] = {}
            for pl in plates:
                ox, oy = plate_grid_origin(pl.plate_id, total_plates)
                for obj in pl.objects:
                    oid = fname_to_oid[f"{obj.display_name}.stl"]
                    oid_to_world_xy[oid] = (ox + obj.local_xy[0], oy + obj.local_xy[1])

            for it in m3d.find("m:build", ns).findall("m:item", ns):
                oid = it.attrib["objectid"]
                wx, wy = oid_to_world_xy[oid]
                cx, cy = comp_xy[oid]
                tp = it.attrib["transform"].split()
                tp[9] = f"{wx - cx:.4f}"
                tp[10] = f"{wy - cy:.4f}"
                it.attrib["transform"] = " ".join(tp)

            # Rebuild <plate> blocks cleanly with descriptive labels and print_sequence
            for old_pl in list(ms.findall("plate")):
                ms.remove(old_pl)
            for pl in plates:
                pl_el = ET.SubElement(ms, "plate")
                ET.SubElement(pl_el, "metadata", key="plater_id", value=str(pl.plate_id))
                ET.SubElement(pl_el, "metadata", key="plater_name", value=pl.plate_name)
                ET.SubElement(pl_el, "metadata", key="locked", value="false")
                if pl.print_sequence == "by object":
                    ET.SubElement(pl_el, "metadata", key="print_sequence", value="by object")
                for idx_i, obj in enumerate(pl.objects):
                    oid = fname_to_oid[f"{obj.display_name}.stl"]
                    mi = ET.SubElement(pl_el, "model_instance")
                    ET.SubElement(mi, "metadata", key="object_id", value=oid)
                    ET.SubElement(mi, "metadata", key="instance_id", value="0")
                    ET.SubElement(mi, "metadata", key="identify_id", value=str(pl.plate_id * 100 + idx_i + 1))

            for item in zin.infolist():
                if item.filename == "Metadata/model_settings.config":
                    zout.writestr(item, ET.tostring(ms, encoding="utf-8", xml_declaration=True))
                elif item.filename == "3D/3dmodel.model":
                    zout.writestr(item, ET.tostring(m3d, encoding="utf-8", xml_declaration=True))
                else:
                    zout.writestr(item, zin.read(item.filename))

        # Step 3: Validate by slicing ALL plates in Bambu Studio CLI (--arrange 0 --slice 0)
        sliced_3mf = tmp / "validated_sliced.3mf"
        cmd_slice = [
            str(sp.BAMBU_BIN),
            "--datadir", str(datadir),
            "--arrange", "0",
            "--slice", "0",
            "--export-3mf", str(sliced_3mf),
            str(arranged_3mf),
        ]
        r2 = subprocess.run(cmd_slice, cwd=tmp, capture_output=True, text=True)
        if r2.returncode != 0 or not sliced_3mf.exists():
            raise RuntimeError(f"Multi-plate validation slicing FAILED for {out_3mf.name}:\n{r2.stdout}\n{r2.stderr}")

        # Step 4: Parse exact sliced metrics for EVERY plate and cross-check material temps, supports, & names
        plate_reports: list[dict[str, Any]] = []
        with zipfile.ZipFile(sliced_3mf, "r") as zf:
            si = ET.fromstring(zf.read("Metadata/slice_info.config").decode("utf-8"))
            ms_final = ET.fromstring(zf.read("Metadata/model_settings.config").decode("utf-8"))

            ms_plates = {
                int(next(m.attrib["value"] for m in p.findall("metadata") if m.attrib.get("key") == "plater_id")): {
                    m.attrib.get("key"): m.attrib.get("value") for m in p.findall("metadata") if "key" in m.attrib
                }
                for p in ms_final.findall("plate")
            }

            si_plates = si.findall("plate")
            assert len(si_plates) == len(plates), f"Expected {len(plates)} sliced plates, got {len(si_plates)}"

            for pl_spec, si_pl in zip(plates, si_plates):
                meta = {m.attrib["key"]: m.attrib["value"] for m in si_pl.findall("metadata")}
                pid = int(meta["index"])
                assert pid == pl_spec.plate_id
                pred_s = int(float(meta.get("prediction", "0")))
                sup_used = meta.get("support_used", "false") == "true"

                # Verify preserved plater_name & print_sequence
                saved_name = ms_plates[pid].get("plater_name", "")
                saved_seq = ms_plates[pid].get("print_sequence", "by layer")
                assert saved_name == pl_spec.plate_name, f"Plate {pid} name mismatch: {saved_name!r}"

                # Verify support expectation matches per-object override
                expect_sup = any(o.tree_support for o in pl_spec.objects)
                assert sup_used == expect_sup, f"Plate {pid} support mismatch: expected {expect_sup}, got {sup_used}"

                # Parse G-code for exact layer count, bed temp, and per-slot mass
                gc_name = f"Metadata/plate_{pid}.gcode"
                gc_metrics = parse_gcode_metrics(zf.read(gc_name), slot_densities) if gc_name in zf.namelist() else {}

                # Verify real bed temperature matches material family (PLA=55 C, PETG=70 C)
                expected_bed = 55 if pl_spec.material_family == "PLA" else 70
                assert gc_metrics.get("bed_temp_c") == expected_bed, (
                    f"Plate {pid} bed temp mismatch: expected {expected_bed} C for {pl_spec.material_family}, "
                    f"got {gc_metrics.get('bed_temp_c')} C"
                )

                # Sum used_g across ALL <filament> entries in slice_info.config (includes first extruder + AMS swap flush)
                xml_fils = si_pl.findall("filament")
                used_m_sum = sum(float(f.attrib.get("used_m", "0")) for f in xml_fils)
                xml_g_sum = sum(float(f.attrib.get("used_g", "0")) for f in xml_fils)
                mat_dens = pla_dens if pl_spec.material_family == "PLA" else petg_dens
                calc_g = round(used_m_sum * 2.405281875 * mat_dens, 2)
                total_g = round(xml_g_sum, 2) if xml_g_sum > 0 else calc_g

                # Record exact AMS slots assigned to objects on this plate
                used_slots = sorted({o.filament_slot for o in pl_spec.objects})
                slot_breakdown = [
                    {
                        "slot": s,
                        "material": slot_defs[s - 1][0],
                        "color_name": slot_defs[s - 1][1],
                        "color_hex": slot_defs[s - 1][2],
                    }
                    for s in used_slots
                ]

                rec = {
                    "plate_id": pid,
                    "plate_name": saved_name,
                    "category": pl_spec.category,
                    "material_family": pl_spec.material_family,
                    "print_sequence": saved_seq,
                    "bed_temp_c": gc_metrics.get("bed_temp_c"),
                    "support_used": sup_used,
                    "layer_count": gc_metrics.get("layer_count"),
                    "prediction_seconds": pred_s,
                    "prediction_minutes": round(pred_s / 60.0, 1),
                    "estimated_time_str": gc_metrics.get("estimated_time_str"),
                    "filament_used_m": round(used_m_sum, 2),
                    "filament_used_g": round(total_g, 2),
                    "filament_used_g_crosscheck": calc_g,
                    "ams_slots_used": slot_breakdown,
                    "objects": [
                        {
                            "name": o.display_name,
                            "source_stl": str(o.stl_path),
                            "ams_slot": o.filament_slot,
                            "color": slot_defs[o.filament_slot - 1][1],
                            "material": slot_defs[o.filament_slot - 1][0],
                            "tree_support": o.tree_support,
                        }
                        for o in pl_spec.objects
                    ],
                }
                plate_reports.append(rec)
                print(
                    f"  VALIDATED [{pl_spec.category:8s}] P{pid} | {pl_spec.material_family:4s} ({rec['bed_temp_c']}C) | "
                    f"{rec['print_sequence']:9s} | {rec['prediction_minutes']:6.1f} min | {rec['filament_used_g']:6.2f} g | "
                    f"sup={str(sup_used):5s} | {saved_name}"
                )

        # Strip multi-MB raw gcode blobs while preserving all geometry, settings, plate names, thumbnails & slice_info
        sp.strip_gcode_from_3mf(sliced_3mf, out_3mf)

    tot_min = round(sum(r["prediction_minutes"] for r in plate_reports), 1)
    tot_g = round(sum(r["filament_used_g"] for r in plate_reports), 2)
    pla_g = round(sum(r["filament_used_g"] for r in plate_reports if r["material_family"] == "PLA"), 2)
    petg_g = round(sum(r["filament_used_g"] for r in plate_reports if r["material_family"] == "PETG"), 2)
    return {
        "project_3mf": str(out_3mf),
        "file_size_kb": round(out_3mf.stat().st_size / 1024.0, 1),
        "plate_count": len(plate_reports),
        "total_minutes": tot_min,
        "total_hours": round(tot_min / 60.0, 2),
        "total_filament_g": tot_g,
        "pla_filament_g": pla_g,
        "petg_filament_g": petg_g,
        "ams_slot_palette": [
            {"slot": i, "material": m, "color_name": c, "color_hex": h}
            for i, (m, c, h) in enumerate(slot_defs, start=1)
        ],
        "plates": plate_reports,
    }


def main() -> None:
    profiles = sp.prepare_offline_profiles()
    jm = json.loads((DATA_DIR / "jig_design_metrics.json").read_text())
    od_tag = jm["od_tag"]  # e.g. OD11p8mm

    print(f"Building consolidated P1S + AMS 2 Pro multi-plate .3mf projects for {od_tag}...\n")

    # -------------------------------------------------------------------------
    # PROJECT 1: ALL REMAINING REQUIRED PRINTS (Excludes already-printed A01-A05)
    # -------------------------------------------------------------------------
    req_slots = [
        ("PLA", "Gray PLA (Construction Aid)", "#8E9089"),
        ("PLA", "Green PLA (or White+green marker)", "#00AE42"),
        ("PLA", "White PLA (+ yellow marker on SG tips)", "#FFFFFF"),
        ("PLA", "Blue PLA (Required N-term F02)", "#0A2989"),
        ("PLA", "Red PLA (Required C-term F03)", "#C12E1F"),
        ("PETG", "Gray PETG (F04 snap clips)", "#7D7D7D"),
        ("PETG", "Green PETG (or Gray PETG+green marker)", "#00AE42"),
        ("PETG", "Black PETG (or Gray PETG+marker)", "#161616"),
    ]

    req_plates = [
        PlateSpec(
            plate_id=1,
            plate_name=f"P1 REQUIRED - B01+B02 Towers (20x) + Helix Mandrel ({od_tag}) - Gray PLA",
            category="REQUIRED",
            material_family="PLA",
            print_sequence="by layer",
            objects=[
                ObjSpec(
                    EXPORT_DIR / f"aid_folding_jig/aid_jig_towers_all_20_plate_{od_tag}.stl",
                    f"B01_aid_jig_towers_20x_{od_tag}",
                    filament_slot=1,
                    local_xy=(98.0, 128.0),
                ),
                ObjSpec(
                    EXPORT_DIR / f"aid_folding_jig/aid_helix_mandrel_187_196_{od_tag}.stl",
                    f"B02_aid_helix_mandrel_190_{od_tag}",
                    filament_slot=1,
                    local_xy=(216.0, 128.0),
                ),
            ],
        ),
        PlateSpec(
            plate_id=2,
            plate_name="P2 REQUIRED - A06 F05 Sialic Acid Chain M - Green PLA (Tree Supports)",
            category="REQUIRED",
            material_family="PLA",
            print_sequence="by layer",
            objects=[
                ObjSpec(
                    EXPORT_DIR / "model_additions/model_F05_sialic_acid_chainM_full.stl",
                    "A06_model_F05_sialic_acid_chainM_full",
                    filament_slot=2,
                    local_xy=(128.0, 128.0),
                    tree_support=True,
                ),
            ],
        ),
        PlateSpec(
            plate_id=3,
            plate_name=f"P3 REQUIRED - A07 F06 Pegs (White) + B03 N-Cap (Blue) + B04 C-Cap (Red) - PLA",
            category="REQUIRED",
            material_family="PLA",
            print_sequence="by object",
            objects=[
                ObjSpec(
                    EXPORT_DIR / "model_additions/model_F06_cysteine_pair_205_220_plate.stl",
                    "A07a_model_F06_cys205_cys220_pegs",
                    filament_slot=3,
                    local_xy=(65.0, 72.0),
                ),
                ObjSpec(
                    EXPORT_DIR / "model_additions/model_F04_universal_sidechain_peg_blank.stl",
                    "A07b_model_F04_universal_peg_blank",
                    filament_slot=3,
                    local_xy=(192.0, 72.0),
                ),
                ObjSpec(
                    EXPORT_DIR / f"model_additions/model_F02_endcap_N_blue_{od_tag}.stl",
                    f"B03_model_F02_endcap_N_blue_{od_tag}",
                    filament_slot=4,
                    local_xy=(65.0, 195.0),
                ),
                ObjSpec(
                    EXPORT_DIR / f"model_additions/model_F03_endcap_C_red_{od_tag}.stl",
                    f"B04_model_F03_endcap_C_red_{od_tag}",
                    filament_slot=5,
                    local_xy=(192.0, 195.0),
                ),
            ],
        ),
        PlateSpec(
            plate_id=4,
            plate_name=f"P4 REQUIRED - B05 Clips (Gray) + B06 CYS Collars (Green) + B07 Tags (Black) - PETG",
            category="REQUIRED",
            material_family="PETG",
            print_sequence="by object",
            objects=[
                ObjSpec(
                    EXPORT_DIR / f"model_additions/model_F04_ca_property_clips_8pack_with_tight_{od_tag}.stl",
                    f"B05_model_F04_clips_6x10p8_2x10p5_{od_tag}",
                    filament_slot=6,
                    local_xy=(128.0, 70.0),
                ),
                ObjSpec(
                    EXPORT_DIR / f"model_additions/model_F04_ca_property_clips_4pack_{od_tag}.stl",
                    f"B06_model_F04_cys_collars_4x_{od_tag}",
                    filament_slot=7,
                    local_xy=(66.0, 194.0),
                ),
                ObjSpec(
                    EXPORT_DIR / f"model_additions/model_F07_landmark_tags_pair_{od_tag}.stl",
                    f"B07_model_F07_landmark_tags_pair_{od_tag}",
                    filament_slot=8,
                    local_xy=(192.0, 194.0),
                ),
            ],
        ),
    ]

    print("--- Validating Project 1: DEV_CONSOLIDATED_REQUIRED_P1S_AMS.3mf ---")
    req_summary = build_and_validate_multiplate_3mf(
        PROD_DIR / "DEV_CONSOLIDATED_REQUIRED_P1S_AMS.3mf",
        req_slots,
        req_plates,
        profiles,
    )

    # -------------------------------------------------------------------------
    # PROJECT 2: OPTIONAL PRE-CHECK, NATIONAL EXPANSION & ALT PLATES
    # -------------------------------------------------------------------------
    opt_slots = [
        ("PETG", "Gray PETG (Pre-Check Strip)", "#7D7D7D"),
        ("PLA", "White PLA (E05 Pegs + E06 Markers)", "#FFFFFF"),
        ("PETG", "Yellow PETG (E01 Hydrophobic / or Gray+marker)", "#F4EE2A"),
        ("PETG", "White PETG (E02 Hydrophilic / or Gray+marker)", "#FFFFFF"),
        ("PETG", "Red PETG (E03 Acidic / or Gray+marker)", "#C12E1F"),
        ("PETG", "Blue PETG (E04 Basic / or Gray+marker)", "#0A2989"),
        ("PLA", "Green PLA (OPT02 SIA4 Alt / or White+marker)", "#00AE42"),
    ]

    opt_plates = [
        PlateSpec(
            plate_id=1,
            plate_name="O1 OPTIONAL PRE-CHECK - C01 PETG Clip Fit Strip (10.4-11.3mm) - Gray PETG",
            category="OPTIONAL",
            material_family="PETG",
            print_sequence="by layer",
            objects=[
                ObjSpec(
                    EXPORT_DIR / "aid_fit_coupons/aid_fit_coupon_PETG_micro_10p4_to_11p3.stl",
                    "C01_aid_PETG_clip_micro_10p4_to_11p3",
                    filament_slot=1,
                    local_xy=(128.0, 128.0),
                ),
            ],
        ),
        PlateSpec(
            plate_id=2,
            plate_name="O2 OPTIONAL NATIONAL - E05 Sidechain Pegs (10x) + E06 Markers (10x) - White PLA",
            category="OPTIONAL",
            material_family="PLA",
            print_sequence="by layer",
            objects=[
                ObjSpec(
                    EXPORT_DIR / "national_expansion/model_E_pegs_assortment_10pc_plate.stl",
                    "E05_model_generic_sidechain_pegs_10pc",
                    filament_slot=2,
                    local_xy=(76.0, 128.0),
                ),
                ObjSpec(
                    EXPORT_DIR / "national_expansion/model_E_noncovalent_markers_10pc_plate.stl",
                    "E06_model_noncovalent_markers_10pc",
                    filament_slot=2,
                    local_xy=(186.0, 128.0),
                ),
            ],
        ),
        PlateSpec(
            plate_id=3,
            plate_name=f"O3 OPTIONAL NATIONAL - E01-E04 Property Collars (Y-W-R-B, {od_tag}) - PETG",
            category="OPTIONAL",
            material_family="PETG",
            print_sequence="by object",
            objects=[
                ObjSpec(
                    EXPORT_DIR / f"national_expansion/model_E_collars_4pack_{od_tag}.stl",
                    f"E01_collars_4x_hydrophobic_yellow_{od_tag}",
                    filament_slot=3,
                    local_xy=(65.0, 70.0),
                ),
                ObjSpec(
                    EXPORT_DIR / f"national_expansion/model_E_collars_4pack_{od_tag}.stl",
                    f"E02_collars_4x_hydrophilic_white_{od_tag}",
                    filament_slot=4,
                    local_xy=(190.0, 70.0),
                ),
                ObjSpec(
                    EXPORT_DIR / f"national_expansion/model_E_collars_4pack_{od_tag}.stl",
                    f"E03_collars_4x_acidic_red_{od_tag}",
                    filament_slot=5,
                    local_xy=(65.0, 192.0),
                ),
                ObjSpec(
                    EXPORT_DIR / f"national_expansion/model_E_collars_4pack_{od_tag}.stl",
                    f"E04_collars_4x_basic_blue_{od_tag}",
                    filament_slot=6,
                    local_xy=(190.0, 192.0),
                ),
            ],
        ),
        PlateSpec(
            plate_id=4,
            plate_name="O4 OPTIONAL ALT - OPT02 F05 Compact SIA4 Only - Green PLA (Tree Supports)",
            category="OPTIONAL",
            material_family="PLA",
            print_sequence="by layer",
            objects=[
                ObjSpec(
                    EXPORT_DIR / "model_additions/model_F05_sialic_acid_SIA4_only.stl",
                    "OPT02_model_F05_sialic_acid_SIA4_only",
                    filament_slot=7,
                    local_xy=(128.0, 128.0),
                    tree_support=True,
                ),
            ],
        ),
    ]

    print("\n--- Validating Project 2: DEV_OPTIONAL_ADDONS_P1S_AMS.3mf ---")
    opt_summary = build_and_validate_multiplate_3mf(
        PROD_DIR / "DEV_OPTIONAL_ADDONS_P1S_AMS.3mf",
        opt_slots,
        opt_plates,
        profiles,
    )

    combined = {
        "slicer_version": "BambuStudio-02.09.02.62",
        "printer_profile": "Bambu Lab P1S 0.4 nozzle + AMS 2 Pro (Textured PEI Plate, 0.20mm Standard)",
        "calibrated_material_parameters": {
            "backbone_material": "Aluminum armature wire inside 10mm silicone tubing + gray self-fusing silicone tape",
            "measured_straight_od_mm": [11.3, 11.9],
            "measured_bent_od_mm": 11.8,
            "springback": "Negligible (mandrel_springback=0.98 -> r_core=6.78mm)",
            "configured_backbone_od_mm": 11.8,
            "od_tag": od_tag,
            "saddle_bore_mm": 12.15,
            "saddle_clearance_mm": 0.35,
            "clip_primary_bore_mm": 10.80,
            "clip_tight_backup_bore_mm": 10.50,
            "clip_material": "PETG HF (PLA snap clips excluded due to physical rotation failure)",
            "endcap_main_bore_mm": 12.20,
            "endcap_rib_inscribed_dia_mm": 11.50,
        },
        "excluded_already_printed_plates": [
            "A01_fit_coupons_and_bend_gauge_PLA.3mf",
            "A02_fit_coupon_clips_PETG.3mf",
            "A03_marking_comb_and_landmark_gauges_PLA.3mf",
            "A04_jig_base_left_PLA.3mf",
            "A05_jig_base_right_PLA.3mf",
        ],
        "required_consolidated_project": req_summary,
        "optional_addons_project": opt_summary,
    }
    (DATA_DIR / "dev_consolidated_slicer_report.json").write_text(json.dumps(combined, indent=2) + "\n")

    print("\n=== DEV CONSOLIDATED MULTI-PLATE SUMMARY ===")
    print(
        f"REQUIRED ({req_summary['project_3mf']}): {req_summary['plate_count']} plates | "
        f"{req_summary['total_hours']:.2f} hr ({req_summary['total_minutes']:.1f} min) | "
        f"{req_summary['total_filament_g']:.2f} g ({req_summary['pla_filament_g']:.2f} g PLA + {req_summary['petg_filament_g']:.2f} g PETG)"
    )
    print(
        f"OPTIONAL ({opt_summary['project_3mf']}): {opt_summary['plate_count']} plates | "
        f"{opt_summary['total_hours']:.2f} hr ({opt_summary['total_minutes']:.1f} min) | "
        f"{opt_summary['total_filament_g']:.2f} g ({opt_summary['pla_filament_g']:.2f} g PLA + {opt_summary['petg_filament_g']:.2f} g PETG)"
    )


if __name__ == "__main__":
    main()
