"""Physical reference + dimensional inspection views.

1. aids/reference_half_scale_trace.stl : 0.5x printed trace of the design centreline in the jig
   orientation (hand-held while folding; ~10 g). Never impounded.
2. docs/opus/inspection/*.pdf : true 1:1 orthographic templates (top / front / side in the jig
   frame) on 11x17 in tabloid with 50 mm and 100 mm check bars, residue numbers, support type.
3. docs/opus/inspection/landmark_checks.csv : caliper targets (C-alpha and design-rod values).
"""
from __future__ import annotations

import csv
import json

import numpy as np

from common import DOCS, EXPORTS, OPUS_DATA, ca_points, load_residues, point_at_s, write_json
from meshlib import cyl_between, export_3mf, export_stl, mesh_report, sphere, to_trimesh, union

COLOR = {"hydrophobic": "#d4b000", "hydrophilic": "#9a9a9a", "acidic": "#c62828", "basic": "#1565c0", "cysteine": "#2e7d32"}


def jig_frame():
    t = json.loads((OPUS_DATA / "jig_frame_transform.json").read_text())
    return np.array(t["R"]), np.array(t["t"]), t


def half_scale(curve, scale=0.5):
    c = curve * scale
    c = c - c.min(0)
    parts = []
    step = 6
    for i in range(0, len(c) - step, step):
        parts.append(cyl_between(c[i], c[i + step], 2.0, seg=16))
        parts.append(sphere(c[i + step], 2.0, 16))
    if (len(c) - 1) % step:
        parts.append(cyl_between(c[-1 - (len(c) - 1) % step], c[-1], 2.0, seg=16))
    for k in range(0, 100, 10):  # count beads every 10 residues (153, 163, ...)
        parts.append(sphere(c[k * 10], 3.0, 20))
    parts.append(sphere(c[0], 4.0, 24))                     # N-terminus: big bead
    parts.append(cyl_between(c[-3], c[-1] + (c[-1] - c[-3]) * 1.5, 3.4, seg=24))  # C-terminus: stub
    m = union(parts)
    return m


def template_pdf(curve_j, stations, path, ca_j, res):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    W_in, H_in = 11.0, 17.0
    views = [("TOP view (looking down -Z, jig frame)", 0, 1), ("FRONT view (looking along +Y)", 0, 2),
             ("SIDE view (looking along -X)", 1, 2)]
    sup = {s["residue"]: s["support"] for s in stations}
    with PdfPages(path) as pdf:
        for title, a, b in views:
            fig = plt.figure(figsize=(W_in, H_in))
            # axes occupying an exact mm box so that 1 data unit == 1 mm on paper
            lo = curve_j[:, [a, b]].min(0) - 15
            hi = curve_j[:, [a, b]].max(0) + 15
            wmm, hmm = hi - lo
            ax = fig.add_axes([20 / 279.4, 60 / 431.8, wmm / 279.4, hmm / 431.8])
            ax.set_xlim(lo[0], hi[0]); ax.set_ylim(lo[1], hi[1]); ax.set_aspect("equal")
            ax.axis("off")
            # draw depth-sorted segments (far first) as a 10 mm wide band
            depth_axis = 3 - a - b
            sgn = 1 if depth_axis == 2 else -1
            seg = np.stack([curve_j[:-1], curve_j[1:]], 1)
            order = np.argsort(sgn * seg[:, :, depth_axis].mean(1))
            lw_pt = 10.0 / 25.4 * 72
            for k in order:
                p = seg[k]
                ax.plot(p[:, a], p[:, b], color="#b0b0b0", lw=lw_pt, solid_capstyle="round", zorder=1)
                ax.plot(p[:, a], p[:, b], color="#404040", lw=0.6, zorder=2)
            for i, r in enumerate(res):
                p = point_at_s(curve_j, 20.0 * i)[0]
                kind = sup.get(r["author_seq_num"], "free")
                mk = {"base": "^", "bridge": "v", "free": "o"}[kind]
                ax.plot(p[a], p[b], mk, ms=4, color=COLOR[r["property_class"]], mec="k", mew=0.3, zorder=3)
                ax.text(p[a] + 2.5, p[b] + 2.5, str(r["author_seq_num"]), fontsize=5.5, zorder=4)
                ax.plot(ca_j[i, a], ca_j[i, b], "+", ms=3, color="m", mew=0.4, zorder=3)
            fig.text(20 / 279.4, 1 - 18 / 431.8, f"3UBE chain A 153-252 | 1:1 inspection template | {title}",
                     fontsize=11, weight="bold")
            fig.text(20 / 279.4, 1 - 26 / 431.8,
                     "PRINT AT 100% / ACTUAL SIZE (no fit-to-page). Verify both check bars with a ruler before use.",
                     fontsize=8, color="crimson")
            fig.text(20 / 279.4, 1 - 33 / 431.8,
                     "Gray band = 10 mm rod on design centreline. ^ base saddle, v bridge saddle, o free. "
                     "Marker colour = side-chain property class. Magenta + = true C-alpha.", fontsize=7)
            # check bars
            bx = fig.add_axes([20 / 279.4, 25 / 431.8, 100 / 279.4, 10 / 431.8])
            bx.set_xlim(0, 100); bx.set_ylim(0, 10); bx.axis("off")
            for x0 in range(0, 100, 10):
                bx.add_patch(matplotlib.patches.Rectangle((x0, 4), 10, 3, color="k" if x0 % 20 == 0 else "w", ec="k", lw=0.4))
            bx.text(0, 0.2, "0", fontsize=6); bx.text(47, 0.2, "50 mm", fontsize=6); bx.text(92, 0.2, "100 mm", fontsize=6)
            vx = fig.add_axes([150 / 279.4, 15 / 431.8, 10 / 279.4, 50 / 431.8])
            vx.set_xlim(0, 10); vx.set_ylim(0, 50); vx.axis("off")
            vx.add_patch(matplotlib.patches.Rectangle((4, 0), 2, 50, color="k"))
            vx.text(7, 22, "50 mm", fontsize=6, rotation=90)
            pdf.savefig(fig)
            plt.close(fig)


def landmark_table(curve_shared, path):
    pairs = [(153, 252), (187, 196), (153, 190), (153, 220), (190, 220), (205, 220), (164, 169), (175, 184),
             (229, 237), (242, 247), (169, 220), (175, 220)]
    ca = ca_points()
    rows = []
    for a, b in pairs:
        i, j = a - 153, b - 153
        d_ca = float(np.linalg.norm(ca[i] - ca[j]))
        pa, pb = point_at_s(curve_shared, [20.0 * i, 20.0 * j])
        d_rod = float(np.linalg.norm(pa - pb))
        rows.append({"from": a, "to": b, "target_CA_mm": round(d_ca, 1), "design_rod_mark_mm": round(d_rod, 1),
                     "accept_pm_mm": 5.0 if d_ca < 100 else 8.0})
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return rows


def main():
    from common import load_centerline
    curve = load_centerline(12.5)
    R, t, meta = jig_frame()
    cj = curve @ R.T + t
    m = half_scale(cj)
    tm = to_trimesh(m)
    tm.apply_translation(-tm.bounds[0])
    export_stl(tm, EXPORTS / "aids" / "reference_half_scale_trace.stl")
    export_3mf([("reference_half_scale_trace", tm)], EXPORTS / "aids" / "reference_half_scale_trace.3mf")
    insp = DOCS / "inspection"
    insp.mkdir(parents=True, exist_ok=True)
    with open(OPUS_DATA / "jig_stations.csv") as fh:
        st = [{"residue": int(r["residue"]), "support": r["support"]} for r in csv.DictReader(fh)]
    res = load_residues()
    ca_j = ca_points() @ R.T + t
    template_pdf(cj, st, insp / "template_1to1_tabloid.pdf", ca_j, res)
    rows = landmark_table(curve, insp / "landmark_checks.csv")
    write_json(OPUS_DATA / "reference_report.json", {"half_scale_trace": mesh_report(tm), "landmarks": rows})
    print(mesh_report(tm))
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
