"""Build the two-part station-post folding jig (base + removable top bridge).

Concept ("station-post jig"): every reachable residue station gets one short open saddle on
a slender post. Base saddles open upward (lower beta-sheet layer); bridge saddles hang from a
removable top frame and open downward (upper layer). Each saddle carries a V registration
notch exactly above the optimised centreline point of that residue mark, and the residue
number engraved on its side wall. All saddle walls are vertical planes containing the
extraction direction, so: (1) every part prints support-free, (2) the folded model lifts
straight off; this is verified numerically on the final meshes.
"""
from __future__ import annotations

import argparse
import math

import numpy as np
import trimesh
from scipy.spatial import Delaunay, cKDTree
from scipy.sparse.csgraph import minimum_spanning_tree

from common import (DEFAULT_PARAMS, EXPORTS, OPUS_DATA, P1S_USABLE_XY, arc_lengths, load_centerline,
                    load_residues, point_at_s, rot_from_z, write_json)
from jig_orient import candidate_dirs
from meshlib import (Manifold, affine, box, circle_pts, cyl_between, export_3mf, export_stl, hull_pts, mesh_report,
                     text_solid, to_trimesh, union)

WALL = 2.0
FLOOR = 1.3
R_POST_TOP = 3.0
R_POST_FOOT = 4.2
RIB_W = 5.0
RIB_H = 3.0
FOOT_R = 6.5
GAP_PLANE = 6.0          # rod surface (max OD) to base/bridge rib plane
GAP_FOREIGN = 1.0        # min air gap jig <-> any foreign rod surface at measured OD + tolerance
OWN_ZONE = 14.0          # mm of arc each side treated as the station's own rod
R_ROD_MAX = 6.25
TOWER_R = 6.0
PIN_R = 3.0
PIN_H = 7.0


class Station:
    def __init__(self, idx, residue, p, t, s):
        self.idx, self.residue, self.p, self.t, self.s = idx, residue, p, t, s
        self.side = None   # "base" | "bridge" | None
        self.dir = None
        self.solid = None
        self.gap_foreign = None
        self.gap_own = None
        self.why = []


def frame_transform(curve, up, yaw_deg):
    R1 = rot_from_z(up).T
    a = math.radians(yaw_deg)
    Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    R = Rz @ R1
    c = curve @ R.T
    lo, hi = c.min(0), c.max(0)
    t = -np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]])
    return R, t


def saddle_solid(p, t, d, z_plane, r_c, label, outward_xy, mirror_text=False, local=None):
    """Up-opening saddle at p on a post running along d (d_z<0) to the plane z_plane.

    `local` = (k,3) polyline of the design centreline around the station (same frame), used so
    the trough follows the real bent rod; None -> straight trough (coupons).
    """
    z = np.array([0.0, 0.0, 1.0])
    th = t - np.dot(t, z) * z
    steep = np.linalg.norm(th) < 0.35
    L = 5.0 if steep else (5.5 if abs(t[2]) > 0.6 else 7.0)
    n = np.cross(z, t)
    if np.linalg.norm(n) < 1e-6:
        n = np.array([1.0, 0, 0])
    n /= np.linalg.norm(n)
    if np.dot(n[:2], outward_xy) < 0:
        n = -n
    if local is None:
        local = np.array([p + u * t for u in np.arange(-(0.5 * L + 3), 0.5 * L + 3.01, 1.0)])
    # arc parameter of local polyline relative to station
    seg = np.linalg.norm(np.diff(local, axis=0), axis=1)
    sl = np.concatenate([[0], np.cumsum(seg)])
    sl -= sl[np.argmin(np.linalg.norm(local - p, axis=1))]
    inside = np.abs(sl) <= 0.5 * L + 0.01
    core = local[inside]
    dev = float(np.max(np.abs((core - p) @ n)))
    w = r_c + WALL + dev
    ends = [p - 0.5 * L * t, p + 0.5 * L * t]
    z_top = float(core[:, 2].max()) + 0.30 * r_c + 0.6
    z_bot = float(core[:, 2].min()) - r_c - FLOOR
    corners = []
    for e in ends:
        for sgn in (-1, 1):
            base = e + sgn * w * n
            corners.append([base[0], base[1], z_top])
            corners.append([base[0], base[1], z_bot])
    corners = np.array(corners)
    lam = r_c + FLOOR
    for _ in range(60):
        xd = p + lam * d
        hd = np.linalg.norm(corners[:, :2] - xd[:2], axis=1).max() - R_POST_TOP
        drop = corners[:, 2].min() - xd[2]
        if drop >= hd + 0.5:
            break
        lam += 1.0
    xd = p + lam * d
    body = hull_pts(np.vstack([corners, circle_pts(xd, [0, 0, 1], R_POST_TOP, 24)]))
    up = np.array([0, 0, 80.0])

    def tan_at(i):
        a, b = local[max(i - 1, 0)], local[min(i + 1, len(local) - 1)]
        v = b - a
        return v / np.linalg.norm(v)

    cut = []
    for i in range(len(local) - 1):
        # overlap neighbouring segment hulls by 0.07 mm so no faces are exactly coincident
        ta, tb = tan_at(i), tan_at(i + 1)
        a = circle_pts(local[i] - 0.07 * ta, ta, r_c, 28)
        b = circle_pts(local[i + 1] + 0.07 * tb, tb, r_c, 28)
        cut.append(hull_pts(np.vstack([a, b, a + up, b + up])))
    for sgn in (-1, 1):  # end flares
        i0 = int(np.argmin(np.abs(sl - sgn * (0.5 * L - 1.6))))
        i1 = int(np.argmin(np.abs(sl - sgn * (0.5 * L + 0.8))))
        a = circle_pts(local[i0], tan_at(i0), r_c, 28)
        b = circle_pts(local[i1], tan_at(i1), r_c + 1.4, 28)
        cut.append(hull_pts(np.vstack([a, b, a + up, b + up])))
    mpts = []
    for e in (p - (0.5 * L + 2) * t, p + (0.5 * L + 2) * t):
        for sgn in (-1, 1):
            mpts.append([*(e + sgn * (r_c + dev) * n)[:2], z_top - 1.4])
            mpts.append([*(e + sgn * (r_c + dev + 1.5) * n)[:2], z_top + 0.37])
            mpts.append([*(e + sgn * (r_c + dev + 1.5) * n)[:2], z_top + 5])
    cut.append(hull_pts(np.array(mpts)))
    solid = body - union(cut)
    thu = th / np.linalg.norm(th) if not steep else np.cross(n, z)
    npts = []
    for sgn in (-1, 1):
        for a_off, z_off in ((-0.9, 0.43), (0.9, 0.43), (0.0, -1.5)):
            q = p + sgn * (w + 1.0) * n + a_off * thu
            npts.append([q[0], q[1], z_top + z_off])
    solid = solid - hull_pts(np.array(npts))
    # engraved residue number on the outward wall; horizontal if it fits, else reading bottom-to-top
    txt = text_solid(str(label), 2.8, 0.7)
    bb = txt.bounding_box()
    tw, tht = bb[3] - bb[0], bb[4] - bb[1]
    wall_h = z_top - z_bot
    vertical = tw > L - 1.4
    if vertical:
        txt = text_solid(str(label), min(2.8, (L - 1.6) / max(tht / 2.8, 1e-6)), 0.7)
        txt = txt.rotate((0, 0, 90))
        bb = txt.bounding_box()
        if bb[4] - bb[1] > wall_h - 3.0:
            txt = None
    if txt is not None:
        if mirror_text:
            txt = txt.mirror((1, 0, 0))
        xl = np.cross(z, n)
        Rt = np.column_stack([xl, z, n])
        zc = 0.5 * (z_top - 2.0 + z_bot)
        org = np.array([p[0], p[1], zc]) + (w - 0.45) * n
        solid = solid - txt.transform(affine(Rt, org))
    return solid, xd, z_top


def post_solid(xd, d, z_plane, sink=1.0):
    """Post from the saddle disc down to z_plane, sunk `sink` mm into the rib layer (no coincident faces)."""
    lam = (xd[2] - z_plane + sink) / -d[2]
    xf = xd + lam * d
    return hull_pts(np.vstack([circle_pts(xd, [0, 0, 1], R_POST_TOP, 24),
                               circle_pts(xf, [0, 0, 1], R_POST_FOOT, 24)])), xf


def choose_towers(dense, r_chk, half):
    """Three alignment towers near the corners of the bed square, clear of the rod in plan."""
    inset = half - 2.0
    cands = []
    for k in np.linspace(-inset, inset, 41):
        cands += [[k, inset], [k, -inset], [inset, k], [-inset, k]]
    cands = np.array(cands)
    dmin = np.min(np.linalg.norm(cands[:, None, :] - dense[None, ::8, :2], axis=-1), axis=1)
    cands = cands[dmin >= TOWER_R + r_chk + 3.0]
    best, bestA = None, -1.0
    n = len(cands)
    for i in range(n):
        for j in range(i + 1, n):
            u = cands[j] - cands[i]
            for k in range(j + 1, n):
                v = cands[k] - cands[i]
                A = 0.5 * abs(u[0] * v[1] - u[1] * v[0])
                if A > bestA:
                    best, bestA = cands[[i, j, k]], A
    return best


def ray_engine(mesh):
    """Embree ray engine when available (x86_64), else trimesh's pure-Python engine (same answers, slower)."""
    if trimesh.ray.has_embree:
        return trimesh.ray.ray_pyembree.RayMeshIntersector(mesh)
    return trimesh.ray.ray_triangle.RayMeshIntersector(mesh)


def rod_query(curve_dense):
    return cKDTree(curve_dense)


def station_gaps(solid, st, tree, dense_s, r_nom, r_chk):
    """Sampled-surface clearances of one station solid.

    own:     surface near this station's own arc vs nominal rod radius (fit check, >= ~0)
    foreign: everything else vs measured OD + tolerance (must keep GAP_FOREIGN)
    max_od:  everything else vs the 12.5 mm rule maximum (informational)
    """
    tm = to_trimesh(solid)
    pts = np.vstack([tm.vertices, trimesh.sample.sample_surface(tm, 5000, seed=0)[0]])
    dist, idx = tree.query(pts)
    s_near = dense_s[idx]
    own = np.abs(s_near - st.s) <= OWN_ZONE
    own_gap = float((dist[own] - r_nom).min()) if own.any() else 99.0
    fg = dist[~own]
    foreign_gap = float((fg - r_chk).min()) if len(fg) else 99.0
    max_od_gap = float((fg - R_ROD_MAX).min()) if len(fg) else 99.0
    return own_gap, foreign_gap, max_od_gap


def ribs_graph(points, max_len=60.0):
    pts = np.asarray(points)
    tri = Delaunay(pts)
    edges = set()
    for s in tri.simplices:
        for a, b in ((0, 1), (1, 2), (0, 2)):
            i, j = sorted((s[a], s[b]))
            edges.add((i, j))
    n = len(pts)
    W = np.zeros((n, n))
    for i, j in edges:
        W[i, j] = np.linalg.norm(pts[i] - pts[j])
    mst = minimum_spanning_tree(W).toarray()
    keep = {(i, j) for i, j in zip(*np.nonzero(mst))}
    keep = {tuple(sorted(e)) for e in keep}
    for i, j in edges:
        if W[i, j] <= max_len:
            keep.add((i, j))
    return sorted(keep)


def rib_solid(a, b, z0, h, w):
    a, b = np.asarray(a, float), np.asarray(b, float)
    v = b - a
    L = np.linalg.norm(v)
    u = v / L
    nrm = np.array([-u[1], u[0]])
    pts = []
    for q in (a, b):
        for sgn in (-1, 1):
            xy = q + sgn * 0.5 * w * nrm
            pts += [[xy[0], xy[1], z0], [xy[0], xy[1], z0 + h]]
    return hull_pts(np.array(pts))


def foot_pad(xy, z0, h, r):
    return Manifold.cylinder(h, r, r, 32).translate((xy[0], xy[1], z0))


def build(od=None, radius=None, verbose=True):
    P = dict(DEFAULT_PARAMS)
    if od is not None:
        P["backbone_od_mm"] = od
    if radius is not None:
        P["design_bend_radius_mm"] = radius
    r_c = 0.5 * (P["backbone_od_mm"] + P["fit_clearance_mm"])
    curve0 = load_centerline(P["design_bend_radius_mm"])
    up = np.array(__import__("json").loads((OPUS_DATA / "jig_up_vector.json").read_text()))
    up /= np.linalg.norm(up)
    # choose yaw that minimises the larger footprint side
    R1 = rot_from_z(up).T
    c1 = curve0 @ R1.T
    best = None
    for yaw in np.arange(0, 180, 1.0):
        a = math.radians(yaw)
        xy = c1[:, :2] @ np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]).T
        ext = np.ptp(xy, axis=0)
        key = (max(ext), ext[0] * ext[1])
        if best is None or key < best[0]:
            best = (key, yaw)
    Rj, tj = frame_transform(curve0, up, best[1])
    curve = curve0 @ Rj.T + tj
    s_all = arc_lengths(curve)
    dense_s = np.arange(0, s_all[-1] + 0.25, 0.25)
    dense = point_at_s(curve, dense_s)
    tree = rod_query(dense)
    res = load_residues()
    centroid = curve.mean(0)
    z_lo = curve[:, 2].min() - R_ROD_MAX - GAP_PLANE  # base rib top
    z_hi = curve[:, 2].max() + R_ROD_MAX + GAP_PLANE  # bridge rib bottom

    stations = []
    for i in range(100):
        s = 20.0 * i
        p = point_at_s(curve, s)[0]
        a, b = point_at_s(curve, [max(s - 1.5, 0), min(s + 1.5, s_all[-1])])
        t = (b - a) / np.linalg.norm(b - a)
        stations.append(Station(i, res[i]["author_seq_num"], p, t, s))

    mirror = np.diag([1.0, 1.0, -1.0])
    r_nom = 0.5 * P["backbone_od_mm"]
    r_chk = 0.5 * (P["backbone_od_mm"] + P["od_tolerance_mm"])
    half = 0.5 * P1S_USABLE_XY - FOOT_R - 1.0   # post-foot centres must stay inside this square
    # rod surface points for extraction ray tests (1 mm x 16 around, design OD - 0.05)
    dd = dense[::4]
    tg = np.gradient(dd, axis=0)
    tg /= np.linalg.norm(tg, axis=1)[:, None]
    rod_pts = np.vstack([circle_pts(p, t, r_nom - 0.05, 16) for p, t in zip(dd, tg)])
    towers = choose_towers(dense, r_chk, half)
    tower_solids = [Manifold.cylinder(z_hi - (z_lo - RIB_H) + PIN_H, TOWER_R, TOWER_R, 48).translate((tx, ty, z_lo - RIB_H))
                    for tx, ty in towers]

    def rays_clear(tm, direction):
        lo, hi = tm.bounds
        m = ((rod_pts[:, 0] > lo[0] - 0.1) & (rod_pts[:, 0] < hi[0] + 0.1) &
             (rod_pts[:, 1] > lo[1] - 0.1) & (rod_pts[:, 1] < hi[1] + 0.1))
        if not m.any():
            return True
        o = rod_pts[m]
        inter = ray_engine(tm)
        return not inter.intersects_any(o, np.tile(direction, (len(o), 1))).any()

    dirs = candidate_dirs()
    base_union = None
    stats = {"rejected_gap": 0, "rejected_extraction": 0, "rejected_bed": 0, "rejected_base_conflict": 0}
    for side in ("base", "bridge"):
        if side == "bridge":
            base_union = union([s.solid for s in stations if s.side == "base"] + tower_solids)
            base_tm = to_trimesh(base_union)
            base_ray = ray_engine(base_tm)
        for st in stations:
            if st.side is not None:
                continue
            if side == "base":
                p, t, zpl = st.p, st.t, z_lo
            else:  # build in z-mirrored frame, mirror back afterwards
                p, t, zpl = mirror @ st.p, mirror @ st.t, -z_hi
            m_s = (dense_s >= st.s - 9) & (dense_s <= st.s + 9)
            local = dense[m_s][::4]
            if side == "bridge":
                local = local @ mirror.T
            outward = (st.p - centroid)[:2]
            outward = outward / (np.linalg.norm(outward) + 1e-9)
            for d in dirs:
                sad, xd, ztop = saddle_solid(p, t, d, zpl, r_c, st.residue, outward, mirror_text=(side == "bridge"), local=local)
                if xd[2] <= zpl + 2.0:
                    continue
                post, xf = post_solid(xd, d, zpl)
                if np.max(np.abs(xf[:2])) > half:
                    stats["rejected_bed"] += 1
                    st.why.append(("bed", side))
                    continue
                solid = sad + post
                if side == "bridge":
                    solid = solid.mirror((0, 0, 1))
                    xf = mirror @ xf
                own_gap, fgap, mgap = station_gaps(solid, st, tree, dense_s, r_nom, r_chk)
                if not (own_gap >= -0.05 and fgap >= GAP_FOREIGN):
                    stats["rejected_gap"] += 1
                    st.why.append(("own" if own_gap < -0.05 else "foreign", side, round(own_gap, 2), round(fgap, 2)))
                    continue
                tm = to_trimesh(solid)
                if not rays_clear(tm, np.array([0, 0, 1.0 if side == "base" else -1.0])):
                    stats["rejected_extraction"] += 1
                    st.why.append(("extract", side))
                    continue
                if side == "bridge":
                    if (solid ^ base_union).volume() > 1e-3 or solid.min_gap(base_union, 2.0) < 1.0:
                        stats["rejected_base_conflict"] += 1
                        continue
                    # lowering the bridge: no bridge surface may sit below a base surface
                    sp = np.vstack([tm.vertices, trimesh.sample.sample_surface(tm, 3000, seed=0)[0]])
                    if base_ray.intersects_any(sp + [0, 0, 0.01], np.tile([0, 0, 1.0], (len(sp), 1))).any():
                        stats["rejected_base_conflict"] += 1
                        continue
                st.side, st.dir, st.solid, st.foot = side, (d if side == "base" else mirror @ d), solid, xf
                st.gap_own, st.gap_foreign, st.gap_max_od = own_gap, fgap, mgap
                break
        if verbose:
            print(side, sum(s.side == side for s in stations), stats)
    return dict(towers=towers, tower_solids=tower_solids, build_stats=stats, P=P, r_c=r_c, curve=curve, curve0=curve0, Rj=Rj, tj=tj, stations=stations, z_lo=z_lo, z_hi=z_hi,
                dense=dense, dense_s=dense_s, tree=tree, up=up, yaw=best[1])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--od", type=float, default=None)
    a = ap.parse_args()
    import time
    t0 = time.time()
    B = build(a.od)
    print("t", time.time() - t0)
    sts = B["stations"]
    print([ (s.residue, s.side) for s in sts if s.side is None])
    print("foreign gap min", min(s.gap_foreign for s in sts if s.side), "own min", min(s.gap_own for s in sts if s.side))
