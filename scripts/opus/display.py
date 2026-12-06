"""Display additions F02-F07 (approved) + F08-F10 placeholders, built on the universal socket system.

All poses come from the supplied static data (data/neon/*.json, shared frame) and the
optimised design centreline (where the rod actually sits)."""
from __future__ import annotations

import json
import math

import numpy as np
import trimesh

from common import DEFAULT_PARAMS, NEON_DATA, arc_lengths, load_centerline, point_at_s, tangent_at_s
from hardware import (BOSS_LEN, PEG_D, SOCKET_DEPTH, d_peg, endcap, property_collar, socket_collar,
                      socket_mouth_radius, tag_plate)
from meshlib import Manifold, box, circle_pts, cyl_between, hull_pts, sphere, to_trimesh, union

SCALE = 20.0 / 3.8
STICK_R = 1.8
ATOM_R = 2.6
BOND_MAX_A = 1.75


def ligand_atoms(sia_only=False):
    atoms = json.loads((NEON_DATA / "ligand_chain_m.json").read_text())
    if sia_only:
        atoms = [a for a in atoms if a["res_name"] == "SIA"]
    return atoms


def ligand_bonds(atoms):
    P = np.array([a["pdb_A"] for a in atoms])
    D = np.linalg.norm(P[:, None] - P[None], axis=-1)
    i, j = np.nonzero(np.triu((D < BOND_MAX_A) & (D > 0.5)))
    return list(zip(i.tolist(), j.tolist()))


def choose_tethers(atoms, curve, od, n=2, min_sep_s=120.0):
    """Pick n anchor (atom, rod-point) pairs: radial tethers into socket collars between marks."""
    s_all = arc_lengths(curve)
    ds = np.arange(0, s_all[-1], 0.5)
    dense = point_at_s(curve, ds)
    X = np.array([a["phys_mm"] for a in atoms])
    mouth = socket_mouth_radius(od)
    cands = []
    for ia, x in enumerate(X):
        d = np.linalg.norm(dense - x, axis=1)
        k = int(np.argmin(d))
        s = ds[k]
        off = (s % 20.0)
        if abs(off - 10.0) > 4.5:      # keep collars between residue marks (marks at s = 20 i)
            continue
        L = d[k] - mouth
        if not (3.0 <= L <= 28.0):
            continue
        q = dense[k]
        u = (x - q) / d[k]
        t = tangent_at_s(curve, s)
        if abs(np.dot(u, t)) > 0.25:
            continue
        # tether line clearance to other rod parts
        seg = np.linspace(q + mouth * u, x, 12)
        dd = np.linalg.norm(seg[:, None] - dense[None, ::4], axis=-1)
        far = np.abs(ds[::4] - s) > 25
        clr = dd[:, far].min() - 0.5 * od - STICK_R
        if clr < 2.0:
            continue
        cands.append((ia, s, q, u, L, clr))
    best, key = None, None
    for i in range(len(cands)):
        for j in range(i + 1, len(cands)):
            a, b = cands[i], cands[j]
            if abs(a[1] - b[1]) < min_sep_s:
                continue
            sep = np.linalg.norm(X[a[0]] - X[b[0]])
            k = (sep - 0.5 * (a[4] + b[4]))  # spread anchors, prefer short tethers
            if key is None or k > key:
                best, key = (a, b), k
    return best, mouth


def sugar_model(sia_only, curve, od):
    atoms = ligand_atoms(sia_only)
    X = np.array([a["phys_mm"] for a in atoms])
    parts = [sphere(x, ATOM_R, 24) for x in X]
    for i, j in ligand_bonds(atoms):
        parts.append(cyl_between(X[i], X[j], STICK_R, seg=20))
    tethers, mouth = choose_tethers(atoms, curve, od)
    info = []
    for (ia, s, q, u, L, clr) in tethers:
        t = tangent_at_s(curve, s)
        parts.append(cyl_between(q + (mouth + 0.2) * u, X[ia], 2.0, seg=24))
        parts.append(d_peg(q + (mouth - SOCKET_DEPTH + 0.3) * u, q + (mouth + 0.6) * u, t))
        info.append({"atom": f'{atoms[ia]["res_name"]}{atoms[ia]["seq_num"]}:{atoms[ia]["atom_name"]}',
                     "collar_stock_mark_mm": round(10.0 + s, 1),
                     "between_residues": [153 + int(s // 20), 154 + int(s // 20)],
                     "tether_length_mm": round(float(L), 1), "tether_clearance_to_rod_mm": round(float(clr), 1),
                     "socket_direction_shared_frame": np.round(u, 3).tolist()})
    return union(parts), info


def cys_sidechain(name, curve, od):
    cys = json.loads((NEON_DATA / "trimer_cysteines.json").read_text())[name]
    CA, CB, SG = (np.array(cys[k]["phys_mm"]) for k in ("CA", "CB", "SG"))
    res = int(name[3:])
    s = 20.0 * (res - 153)
    m = point_at_s(curve, s)[0]
    t = tangent_at_s(curve, s)
    v = CB - CA
    u = v - np.dot(v, t) * t
    u /= np.linalg.norm(u)
    mouth = socket_mouth_radius(od)
    cb = m + (mouth + 3.2) * u
    sg = cb + (SG - CB)
    body = union([d_peg(m + (mouth - SOCKET_DEPTH + 0.3) * u, m + (mouth + 0.6) * u, t),
                  cyl_between(m + mouth * u, cb, 2.0, seg=24), sphere(cb, 3.0, 32), cyl_between(cb, sg, 2.0, seg=24)])
    sulfur = sphere(sg, 3.7, 32)
    body = body - sulfur
    # print orientation: bisector of (cb->sg reversed) and (cb->peg) vertical, sulfur ball down
    a = (cb - sg) / np.linalg.norm(cb - sg)
    b = (m - cb) / np.linalg.norm(m - cb)
    zdir = a + b
    zdir /= np.linalg.norm(zdir)
    from common import rot_from_z
    R = rot_from_z(zdir).T
    T = np.hstack([R, (-R @ sg).reshape(3, 1)])
    body_p, sulfur_p = body.transform(T), sulfur.transform(T)
    zmin = min(body_p.bounding_box()[2], sulfur_p.bounding_box()[2])
    flat = 0.5
    cutter = box((-100, -100, zmin + flat), (100, 100, 100))
    body_p = (body_p ^ cutter).translate((0, 0, -(zmin + flat)))
    sulfur_p = (sulfur_p ^ cutter).translate((0, 0, -(zmin + flat)))
    ang_peg = math.degrees(math.acos(np.clip(np.dot(R @ b, [0, 0, 1]), -1, 1)))
    ang_sg = math.degrees(math.acos(np.clip(np.dot(R @ a, [0, 0, 1]), -1, 1)))
    info = {"residue": name, "collar_stock_mark_mm": 10.0 + s,
            "socket_direction_shared_frame": np.round(u, 3).tolist(),
            "CA_CB_angle_to_rod_tangent_deg": round(math.degrees(math.acos(abs(np.dot(v / np.linalg.norm(v), t)))), 1),
            "print_overhang_deg_peg": round(ang_peg, 1), "print_overhang_deg_bond": round(ang_sg, 1),
            "note": "CB ball offset outward by the collar+boss (true CA-CB = 8.0 mm < rod radius + collar); CB-SG bond true length and direction."}
    return body_p, sulfur_p, info


def tag_roll_direction(curve, s, od, others_xyz=None, length=40.0):
    """Best radial direction for a tag flag at arc s (max clearance to the rest of the fold)."""
    s_all = arc_lengths(curve)
    ds = np.arange(0, s_all[-1], 1.0)
    dense = point_at_s(curve, ds)
    far = np.abs(ds - s) > 20
    q = point_at_s(curve, s)[0]
    t = tangent_at_s(curve, s)
    e1 = np.cross(t, [0, 0, 1.0])
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(t, e1)
    best = None
    for a in np.radians(np.arange(0, 360, 5)):
        u = math.cos(a) * e1 + math.sin(a) * e2
        seg = np.linspace(q + 0.5 * od * u, q + (0.5 * od + length) * u, 20)
        c = np.linalg.norm(seg[:, None] - dense[None, far], axis=-1).min() - 0.5 * od
        if others_xyz is not None:
            c = min(c, np.linalg.norm(seg[:, None] - others_xyz[None], axis=-1).min() - 3.0)
        if best is None or c > best[0]:
            best = (c, u)
    return best
