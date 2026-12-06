"""Generic socket-mounted side-chain generator for FUTURE student-approved additions (F08/F10).

This tool does not choose residues. It only converts residues that the student team has
explicitly approved into printable pieces that plug into a universal socket collar at that
residue's C-alpha mark, so approved additions never require rebuilding the backbone.

    python sidechain_tool.py --residue 190 --approved-by "team, 2026-12-08" [--od 9.6]

Output: exports/opus/display/approved_sidechains/RES<N>_<NAME>_{mono,C,O,N,S}.stl + .3mf
Geometry: true side-chain heavy-atom coordinates from data/neon/raw/3UBE.cif (chain A), rigidly
offset outward along CA->CB so the CB atom sits just beyond the collar boss (true CA-CB 8 mm is
inside the rod radius + collar). Collar colour = rule 3.Part I.d property colour of that residue.
"""
from __future__ import annotations

import argparse
import json

import gemmi
import numpy as np

from common import DEFAULT_PARAMS, EXPORTS, NEON_DATA, load_centerline, load_residues, pdb_to_phys, point_at_s, tangent_at_s, write_json
from display import STICK_R
from hardware import SOCKET_DEPTH, d_peg, socket_mouth_radius
from meshlib import cyl_between, export_3mf, export_stl, mesh_report, sphere, to_trimesh, union

BACKBONE = {"N", "C", "O", "CA", "OXT"}
ATOM_R = {"C": 2.6, "N": 2.6, "O": 2.6, "S": 3.4}


def sidechain_atoms(resnum):
    st = gemmi.read_structure(str(NEON_DATA / "raw" / "3UBE.cif"))
    st.setup_entities()
    for res in st[0]["A"]:
        if res.seqid.num == resnum and res.seqid.icode == " ":
            atoms = [(a.name, a.element.name, np.array(a.pos.tolist())) for a in res if a.altloc in ("\0", "A")]
            return res.name, atoms
    raise SystemExit(f"residue {resnum} not found in chain A")


def build(resnum, od):
    name, atoms = sidechain_atoms(resnum)
    if name == "GLY":
        raise SystemExit("GLY has no side chain; annotate with a property collar only.")
    byname = {n: (e, pdb_to_phys(p)[0]) for n, e, p in atoms}
    CA, CB = byname["CA"][1], byname["CB"][1]
    sc = {n: v for n, v in byname.items() if n not in BACKBONE}
    curve = load_centerline(DEFAULT_PARAMS["design_bend_radius_mm"])
    s = 20.0 * (resnum - 153)
    m = point_at_s(curve, s)[0]
    t = tangent_at_s(curve, s)
    v = CB - CA
    u = v - np.dot(v, t) * t
    u /= np.linalg.norm(u)
    mouth = socket_mouth_radius(od)
    shift = (m + (mouth + 3.2) * u) - CB
    pos = {n: p + shift for n, (e, p) in sc.items()}
    elem = {n: e for n, (e, p) in sc.items()}
    names = list(pos)
    by_el = {}
    for n in names:
        by_el.setdefault(elem[n], []).append(sphere(pos[n], ATOM_R.get(elem[n], 2.6), 28))
    sticks = [d_peg(m + (mouth - SOCKET_DEPTH + 0.3) * u, m + (mouth + 0.6) * u, t),
              cyl_between(m + mouth * u, pos["CB"], 2.0, seg=24)]
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            pa, pb = pos[a], pos[b]
            if np.linalg.norm(pa - pb) < 1.9 * 20 / 3.8:
                sticks.append(cyl_between(pa, pb, STICK_R, seg=20))
    mono = union(sticks + [x for v in by_el.values() for x in v])
    # clearance of the piece to the rest of the rod (excluding +/-15 mm around its own mark)
    ds = np.arange(0, 1980, 1.0)
    dense = point_at_s(curve, ds)
    far = np.abs(ds - s) > 15
    pts = np.array(list(pos.values()))
    clr = float(np.linalg.norm(pts[:, None] - dense[None, far], axis=-1).min() - 0.5 * od - 3.4)
    return name, mono, by_el, sticks, {"residue": resnum, "res_name": name, "atoms": len(pos),
                                       "min_clearance_to_rest_of_fold_mm": round(clr, 1),
                                       "socket_direction_shared_frame": np.round(u, 3).tolist()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--residue", type=int, required=True)
    ap.add_argument("--approved-by", required=True, help="who approved this residue and when (recorded)")
    ap.add_argument("--od", type=float, default=DEFAULT_PARAMS["backbone_od_mm"])
    ap.add_argument("--out", default=str(EXPORTS / "display" / "approved_sidechains"))
    a = ap.parse_args()
    from pathlib import Path
    out = Path(a.out)
    name, mono, by_el, sticks, info = build(a.residue, a.od)
    prop = {r["author_seq_num"]: r for r in load_residues()}[a.residue]
    info.update({"approved_by": a.approved_by, "collar_colour": prop["property_color"],
                 "property_class": prop["property_class"]})
    tag = f"RES{a.residue}_{name}"
    tm = to_trimesh(mono)
    lo = tm.bounds[0]
    tm.apply_translation(-lo)
    export_stl(tm, out / f"{tag}_mono.stl")
    objs = [(f"{tag}_sticks", to_trimesh(union(sticks)))]
    for el, parts in by_el.items():
        objs.append((f"{tag}_{el}", to_trimesh(union(parts))))
    for _, o in objs:
        o.apply_translation(-lo)
    export_3mf(objs, out / f"{tag}_cpk.3mf", title=tag)
    info["mesh"] = mesh_report(tm)
    write_json(out / f"{tag}.json", info)
    print(json.dumps(info, indent=1))


if __name__ == "__main__":
    main()
