"""Folding-order analysis and marking table.

* Threading analysis: if an earlier-placed part of the rod lies above a later part (overlapping
  in plan, jig frame), the later part must be threaded underneath. We count such residues for
  N->C, C->N and every middle-out start (both arms laid alternately) and pick the best.
* Marking table: stock position, residue, property, support type, collar plan.
"""
from __future__ import annotations

import csv
import json

import numpy as np

from common import DEFAULT_PARAMS, DOCS, OPUS_DATA, load_residues, point_at_s, write_json


def load():
    c = np.loadtxt(OPUS_DATA / "jig_assembly" / "centerline_jig_frame.csv", delimiter=",", skiprows=1)
    with open(OPUS_DATA / "jig_stations.csv") as fh:
        st = list(csv.DictReader(fh))
    return c, st


def threading(curve, order_key, od):
    s = np.arange(0, 1980.01, 2.0)
    P = point_at_s(curve, s)
    dxy = np.linalg.norm(P[:, None, :2] - P[None, :, :2], axis=-1)
    over = (dxy < od + 2.0) & (np.abs(s[:, None] - s[None]) > 30)
    above = P[:, None, 2] > P[None, :, 2] + od  # i above j
    k = order_key(s)
    earlier = k[:, None] < k[None, :]
    bad = over & above & earlier  # i earlier & above later j -> j threads under i
    js = np.unique(np.nonzero(bad)[1])
    residues = sorted({int(round(x / 20.0)) + 153 for x in s[js]})
    return residues


def main():
    od = DEFAULT_PARAMS["backbone_od_mm"]
    curve, st = load()
    res = load_residues()
    results = {}
    results["N_to_C"] = threading(curve, lambda s: s, od)
    results["C_to_N"] = threading(curve, lambda s: -s, od)
    best = None
    for k in range(0, 100, 2):
        sk = 20.0 * k
        r = threading(curve, lambda s, sk=sk: np.abs(s - sk), od)
        if best is None or len(r) < len(best[1]):
            best = (k + 153, r)
    results["middle_out_best_start"] = best[0]
    results["middle_out"] = best[1]
    choice = min((("N_to_C", results["N_to_C"]), ("C_to_N", results["C_to_N"]),
                  (f"middle_out_from_{best[0]}", best[1])), key=lambda x: len(x[1]))
    out = {"thread_under_residues": {k: v for k, v in results.items()},
           "counts": {"N_to_C": len(results["N_to_C"]), "C_to_N": len(results["C_to_N"]),
                      "middle_out": len(best[1])},
           "recommended_order": choice[0], "recommended_thread_under": choice[1]}
    write_json(OPUS_DATA / "folding_sequence.json", out)
    print(json.dumps(out["counts"]), out["recommended_order"], out["recommended_thread_under"])

    # marking table
    sup = {int(s["residue"]): s for s in st}
    collars = {205: "green USC + Cys peg (F06)", 220: "green USC + Cys peg (F06)"}
    meta = json.loads((OPUS_DATA / "parts_metadata_OD10p0.json").read_text())
    extra = []
    for t in meta["F05_chainM_full"]["tethers"]:
        extra.append((t["collar_stock_mark_mm"], f"gray USC: sugar tether to {t['atom']} (F05)"))
    for k in ("F07_190_HELIX", "F07_220_LOOP"):
        extra.append((meta[k]["collar_stock_mark_mm"], f"black USC: {k[4:].replace('_', ' ')} tag (F07)"))
    path = DOCS / "marking_table.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["stock_mm", "residue", "aa", "property_colour_if_displayed", "ss", "jig_support",
                    "notch_to_CA_mm", "attachment"])
        rows = [(10.0 + 20 * i, r["author_seq_num"], r["res_name"], f'{r["property_class"]} ({r["property_color"]})',
                 r["ss_code"], sup[r["author_seq_num"]]["support"], sup[r["author_seq_num"]]["notch_to_CA_mm"],
                 collars.get(r["author_seq_num"], "")) for i, r in enumerate(res)]
        rows += [(x, "", "", "", "", "", "", lab) for x, lab in extra]
        for row in sorted(rows, key=lambda r: r[0]):
            w.writerow(row)


if __name__ == "__main__":
    main()
