"""Offline slicing of every production plate with PrusaSlicer (P1S-equivalent profile).

Bambu Studio could not be installed in the build environment, so these are PrusaSlicer 2.7.2
estimates with P1S kinematics/volumetric limits; re-slice in Bambu Studio before printing.
Outputs: exports/opus/plates/*.3mf (arranged plates) and data/opus/slice_results.json.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from common import EXPORTS, OPUS_DATA, write_json

HERE = Path(__file__).resolve().parent
PLA = HERE / "slicer" / "p1s_equiv_pla.ini"
OD = next((a for a in sys.argv[1:] if a.startswith("OD")), "OD10p0")
ONLY = [a for a in sys.argv[1:] if a.startswith("P")]


def plates():
    hw, dp, cp, ai, jg = (f"hardware", "display", "coupons", "aids", "jig")
    return [
        # id, title, material, colour, supports, [(relpath, qty)], priority, stage
        ("P01", "Fit coupons A: bend-radius gauge, bore gauges, socket/peg", "PLA", "any (white/gray)", False,
         [(f"{cp}/coupon_bend_radius_gauge.stl", 1), (f"{cp}/coupon_bore_gauge_D8.stl", 1),
          (f"{cp}/coupon_bore_gauge_D10.stl", 1), (f"{cp}/coupon_bore_gauge_D12.stl", 1),
          (f"{cp}/coupon_socket_peg.stl", 1)], 1, "construction aid / test"),
        ("P02", "Fit coupons B: saddle + PLA clip coupons 8/10/12", "PLA", "any (white/gray)", False,
         [(f"{cp}/coupon_saddle_D8.stl", 1), (f"{cp}/coupon_saddle_D10.stl", 1), (f"{cp}/coupon_saddle_D12.stl", 1),
          (f"{cp}/coupon_clip_D8.stl", 1), (f"{cp}/coupon_clip_D10.stl", 1), (f"{cp}/coupon_clip_D12.stl", 1)],
         1, "construction aid / test"),
        ("P03", "Fit coupons C: PETG clip coupons 8/10/12", "PETG", "gray PETG", False,
         [(f"{cp}/coupon_clip_D8.stl", 1), (f"{cp}/coupon_clip_D10.stl", 1), (f"{cp}/coupon_clip_D12.stl", 1)],
         1, "construction aid / test"),
        ("P04", "Folding jig BASE", "PLA", "any one colour (gray/white)", False,
         [(f"{jg}/jig_base_{OD}.stl", 1)], 2, "construction aid (removed before impound)"),
        ("P05", "Folding jig BRIDGE", "PLA", "any one colour, contrasting with base", False,
         [(f"{jg}/jig_bridge_{OD}.stl", 1)], 2, "construction aid (removed before impound)"),
        ("P04F", "Folding jig BASE - fast 0.28 mm layers", "PLA", "same as P04 (choose P04 or P04F)", False,
         [(f"{jg}/jig_base_{OD}.stl", 1)], 2, "construction aid (alternative)", ["--layer-height", "0.28", "--first-layer-height", "0.28"]),
        ("P05F", "Folding jig BRIDGE - fast 0.28 mm layers", "PLA", "same as P05 (choose P05 or P05F)", False,
         [(f"{jg}/jig_bridge_{OD}.stl", 1)], 2, "construction aid (alternative)", ["--layer-height", "0.28", "--first-layer-height", "0.28"]),
        ("P06", "Marking comb + half-scale reference", "PLA", "any", True,
         [(f"{ai}/marking_comb_{OD}.stl", 1), (f"{ai}/reference_half_scale_trace.stl", 1)], 2,
         "construction aid / reference (never impounded)"),
        ("P07", "Blue: N-terminus endcap (+1 spare)", "PLA", "blue", False,
         [(f"{hw}/F02_endcap_N_blue_{OD}.stl", 2)], 3, "model addition F02"),
        ("P08", "Red: C-terminus endcap (+1 spare)", "PLA", "red", False,
         [(f"{hw}/F03_endcap_C_red_{OD}.stl", 2)], 3, "model addition F03"),
        ("P09", "Green: sialic-acid analog (full chain M) + 2 cysteine socket collars (+1 spare)", "PLA",
         "green (fallback white + green paint marker)", True,
         [(f"display/F05_sugar_chainM_full_green_{OD}.stl", 1), (f"{hw}/USC_universal_socket_collar_{OD}.stl", 3)],
         3, "model additions F05, F04/F06"),
        ("P10", "Gray: 2 Cys sidechain bodies + 2 tether socket collars (+1 spare)", "PLA (collars may be PETG)",
         "gray", True,
         [(f"display/F06_CYS205_sidechain_gray_{OD}.stl", 1), (f"display/F06_CYS220_sidechain_gray_{OD}.stl", 1),
          (f"{hw}/USC_universal_socket_collar_{OD}.stl", 3)], 3, "model additions F05 mounts, F06", ["--brim-width", "4"]),
        ("P11", "Yellow: 2 sulfur atoms (or paint gray balls yellow)", "PLA", "yellow (fallback paint marker)", False,
         [(f"display/F06_CYS205_sulfur_yellow_{OD}.stl", 1), (f"display/F06_CYS220_sulfur_yellow_{OD}.stl", 1)],
         3, "model addition F06"),
        ("P12", "Black: 2 landmark tags + 2 tag socket collars", "PLA", "black (+white text, AMS or paint)", False,
         [(f"display/F07_tag_190_HELIX_black.stl", 1), (f"display/F07_tag_220_LOOP_black.stl", 1),
          (f"{hw}/USC_universal_socket_collar_{OD}.stl", 2)], 3, "model addition F07"),
    ]


def slice_plate(pid, files, supports, material, extra=()):
    out3mf = EXPORTS / "plates" / f"{pid}.3mf"
    out3mf.parent.mkdir(parents=True, exist_ok=True)
    args = ["prusa-slicer", "--load", str(PLA), "--merge", "--center", "128,128"]
    if supports:
        args += ["--support-material", "--support-material-auto"]
    if material.startswith("PETG"):
        args += ["--temperature", "245", "--first-layer-temperature", "245", "--bed-temperature", "70",
                 "--first-layer-bed-temperature", "70", "--filament-density", "1.27",
                 "--filament-max-volumetric-speed", "12"]
    args += list(extra)
    inputs = []
    for rel, q in files:
        inputs += [str(EXPORTS / rel)] * q
    with tempfile.TemporaryDirectory() as td:
        g = Path(td) / "p.gcode"
        r = subprocess.run(args + ["--export-gcode", "-o", str(g)] + inputs, capture_output=True, text=True)
        if r.returncode != 0:
            return {"error": (r.stdout + r.stderr)[-800:]}
        txt = g.read_text(errors="ignore")
        subprocess.run(args + ["--export-3mf", "-o", str(out3mf)] + inputs, capture_output=True, text=True)
    def grab(pat):
        m = re.search(pat, txt)
        return m.group(1).strip() if m else None
    layers = len(re.findall(r"^;LAYER_CHANGE", txt, flags=re.M))
    return {"estimated_time": grab(r"; estimated printing time \(normal mode\) = (.*)"),
            "filament_g": float(grab(r"; total filament used \[g\] = ([\d.]+)") or 0),
            "filament_m": round(float(grab(r"; filament used \[mm\] = ([\d.]+)") or 0) / 1000, 2),
            "layers": layers, "plate_3mf": str(out3mf.relative_to(EXPORTS.parents[1]))}


def to_min(s):
    if not s:
        return 0
    d = dict((u, int(v)) for v, u in re.findall(r"(\d+)([dhms])", s))
    return d.get("d", 0) * 1440 + d.get("h", 0) * 60 + d.get("m", 0) + d.get("s", 0) / 60


def main():
    res = []
    prev = {}
    if ONLY and (OPUS_DATA / "slice_results.json").exists():
        prev = {p["plate"]: p for p in json.loads((OPUS_DATA / "slice_results.json").read_text())["plates"]}
    for row in plates():
        pid, title, mat, col, sup, files, prio, stage = row[:8]
        if ONLY and pid not in ONLY and pid in prev:
            res.append(prev[pid])
            continue
        extra = row[8] if len(row) > 8 else ()
        r = slice_plate(pid, files, sup, mat, extra)
        r["extra_slicer_args"] = list(extra)
        r.update({"plate": pid, "title": title, "material": mat, "colour": col, "supports": sup,
                  "priority": prio, "stage": stage, "contents": [{"file": f, "qty": q} for f, q in files]})
        res.append(r)
        print(pid, title[:50], r.get("estimated_time"), r.get("filament_g"), r.get("error", "")[:300])
    std = [r for r in res if not r["plate"].endswith("F")]
    tot_min = sum(to_min(r.get("estimated_time")) for r in std)
    tot_g = sum(r.get("filament_g", 0) for r in std)
    write_json(OPUS_DATA / "slice_results.json", {
        "slicer": "PrusaSlicer 2.7.2 (Ubuntu noble package) CLI, profile scripts/opus/slicer/p1s_equiv_pla.ini",
        "limitation": "Bambu Studio unavailable offline in this environment; estimates use P1S-equivalent limits.",
        "plates": res, "total_estimated_minutes": round(tot_min), "total_filament_g": round(tot_g, 1)})
    print("TOTAL", round(tot_min / 60, 1), "h", round(tot_g), "g")


if __name__ == "__main__":
    main()
