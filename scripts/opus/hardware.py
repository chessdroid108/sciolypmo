"""Attachment hardware and fit/test coupons (all parametric on measured backbone OD).

Universal attachment system
---------------------------
* Property collar (PC): plain C-clip, 4 mm wide, at the C-alpha mark of a displayed side chain.
* Universal socket collar (USC): 7 mm C-clip + radial boss with a keyed D-socket. Every
  display addition (side-chain pegs, sugar tethers, landmark tags, future approved F08-F10
  pieces) ends in the same keyed D-peg, so additions can be added, swapped or removed at any
  time without touching the folded backbone.
* D-peg: dia 4.0 mm with a 0.7 mm flat; the flat keys roll orientation, the socket has a 45 deg
  roof so it prints support-free with the collar axis vertical.
"""
from __future__ import annotations

import math

import numpy as np

from meshlib import (Manifold, affine, box, circle_pts, cyl_between, hull_pts, sphere, text_solid, union)

PEG_D = 4.0
PEG_FLAT = 0.7          # depth of the keying flat
SOCKET_CLR = 0.25       # diametral clearance, coupon-tuned (0.15/0.25/0.35)
SOCKET_DEPTH = 6.0
BOSS_D = 8.0
BOSS_LEN = 6.5          # radial length of boss beyond collar outer surface
COLLAR_WALL = 1.8


# ------------------------------------------------------------------ profiles
def d_profile(d, flat, roof=False, n=48):
    """2D points of a circle (dia d) with a flat at -y (depth `flat`) and optional 45deg roof at +y."""
    r = d / 2
    ang = np.linspace(0, 2 * math.pi, n, endpoint=False)
    pts = np.column_stack([r * np.cos(ang), r * np.sin(ang)])
    pts[:, 1] = np.maximum(pts[:, 1], -r + flat)
    if roof:
        pts = np.vstack([pts, [[0.0, r * math.sqrt(2)]]])
    return pts


def prism_along(profile2d, a, b, xdir, ydir):
    """Extrude 2D profile (in xdir/ydir plane) from point a to b."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    P = []
    for c in (a, b):
        P += [c + x * np.asarray(xdir) + y * np.asarray(ydir) for x, y in profile2d]
    return hull_pts(np.array(P))


# ------------------------------------------------------------------ clips
def c_ring(od_rod, width, interference, wall=COLLAR_WALL, opening=0.80, seg=96):
    """C-clip in print orientation: axis +Z, opening toward -X. Returns manifold."""
    ri = 0.5 * (od_rod - interference)
    ro = ri + wall
    ring = Manifold.cylinder(width, ro, ro, seg) - Manifold.cylinder(width + 2, ri, ri, seg).translate((0, 0, -1))
    gap = opening * od_rod
    cut = box((-ro - 1, -gap / 2, -1), (0, gap / 2, width + 1))
    ring = ring - cut
    # rounded lead-in lips at the opening
    for sgn in (-1, 1):
        y = sgn * (gap / 2 + wall * 0.5)
        x = -math.sqrt(max((ri + wall * 0.5) ** 2 - y**2, 0))
        ring = ring + Manifold.cylinder(width, wall * 0.55, wall * 0.55, 24).translate((x, y, 0))
    return ring


def property_collar(od_rod, interference=0.6, width=4.0):
    return c_ring(od_rod, width, interference)


def socket_collar(od_rod, interference=0.6, width=7.0, arrow=True):
    """Universal socket collar (USC). Print with axis vertical. Socket axis +X, flat at -Z."""
    ri = 0.5 * (od_rod - interference)
    ro = ri + COLLAR_WALL
    ring = c_ring(od_rod, width, interference)
    zc = width / 2
    boss = cyl_between((ro - 1.0, 0, zc), (ro + BOSS_LEN, 0, zc), BOSS_D / 2)
    # flatten boss bottom/top to ring faces so it prints on the bed
    boss = boss ^ box((ro - 2, -BOSS_D, 0), (ro + BOSS_LEN + 1, BOSS_D, width))
    body = ring + boss
    hole = prism_along(d_profile(PEG_D + SOCKET_CLR, PEG_FLAT, roof=True),
                       (ro + BOSS_LEN - SOCKET_DEPTH, 0, zc), (ro + BOSS_LEN + 1, 0, zc), (0, 1, 0), (0, 0, 1))
    body = body - hole
    if arrow:  # raised arrow on top face pointing toward +Z ... we mark N->C direction with a chevron on top
        chev = hull_pts(np.array([[ro + 1.2, -1.2, width], [ro + 1.2, 1.2, width], [ro + 3.2, 0, width],
                                  [ro + 1.2, -1.2, width + 0.5], [ro + 1.2, 1.2, width + 0.5], [ro + 3.2, 0, width + 0.5]]))
        body = body + chev
    return body, ro + BOSS_LEN  # second value: radial distance from rod axis to socket mouth


def socket_mouth_radius(od_rod, interference=0.6):
    return 0.5 * (od_rod - interference) + COLLAR_WALL + BOSS_LEN


def d_peg(a, b, up_hint):
    """Keyed D-peg from a (tip) to b; flat faces -up_hint (perpendicular to axis)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    ax = (b - a) / np.linalg.norm(b - a)
    y = np.asarray(up_hint, float)
    y = y - np.dot(y, ax) * ax
    y /= np.linalg.norm(y)
    x = np.cross(y, ax)
    tip = a + 0.4 * ax
    peg = prism_along(d_profile(PEG_D, PEG_FLAT), tip, b, x, y)
    cham = prism_along(d_profile(PEG_D - 0.8, PEG_FLAT - 0.4), a, tip, x, y)
    return hull_pts(np.vstack([peg.to_mesh().vert_properties[:, :3], cham.to_mesh().vert_properties[:, :3]]))


# ------------------------------------------------------------------ endcaps
def endcap(od_rod, letter, clearance=0.35, depth=9.0, wall=1.8, ribs=3, rib_h=0.45):
    """Slip-on terminal cap, printed open-end down. Conical bore roof (support-free), crush ribs."""
    rb = 0.5 * (od_rod + clearance)
    ro = rb + wall
    top = depth + rb + 2.2  # cone roof + 2.2 mm solid crown
    outer = Manifold.cylinder(top, ro, ro, 96)
    # 1 mm chamfer at the crown
    outer = outer ^ hull_pts(np.vstack([circle_pts((0, 0, 0), (0, 0, 1), ro, 96),
                                        circle_pts((0, 0, top - 1.0), (0, 0, 1), ro, 96),
                                        circle_pts((0, 0, top), (0, 0, 1), ro - 1.0, 96)]))
    bore = Manifold.cylinder(depth + 0.01, rb, rb, 96).translate((0, 0, -0.01))
    roof = Manifold.cylinder(rb, rb, 0.01, 96).translate((0, 0, depth))
    # entry chamfer
    lead = Manifold.cylinder(0.8, rb + 0.6, rb, 96).translate((0, 0, -0.01))
    cap = outer - (bore + roof + lead)
    for k in range(ribs):
        a = 2 * math.pi * k / ribs
        c = np.array([math.cos(a), math.sin(a)]) * (rb + 0.3)
        rib = Manifold.cylinder(depth - 1.5, 0.3 + rib_h, 0.3 + rib_h, 16).translate((c[0], c[1], 1.5))
        cap = cap + (rib ^ Manifold.cylinder(depth, ro, ro, 64))
    txt = text_solid(letter, 0.9 * ro * 1.2, 0.6)
    cap = cap + txt.translate((0, 0, top))
    return cap


# ------------------------------------------------------------------ tag plate (F07)
def tag_plate(text, length=34.0, height=11.0, thick=2.4, txt_h=5.2):
    """Flat landmark tag, printed text-up. D-peg on the short edge (+X end)."""
    r = height / 2
    pts = []
    for x in (r, length - r):
        pts += list(circle_pts((x, 0, 0), (0, 0, 1), r, 32)) + list(circle_pts((x, 0, thick), (0, 0, 1), r, 32))
    plate = hull_pts(np.array(pts))
    t = text_solid(text, txt_h, 0.7).translate((length / 2 - 1.5, 0, thick))
    # peg lying in the plate mid-plane, flat on the bed side
    peg = d_peg((length + SOCKET_DEPTH - 0.4, 0, PEG_D / 2), (length - 1.0, 0, PEG_D / 2), (0, 0, 1))
    neck = hull_pts(np.vstack([circle_pts((length - r, 0, 0), (0, 0, 1), 2.2, 16),
                               circle_pts((length - r, 0, PEG_D), (0, 0, 1), 2.2, 16),
                               circle_pts((length + 0.5, 0, 0), (0, 0, 1), 2.2, 16),
                               circle_pts((length + 0.5, 0, PEG_D), (0, 0, 1), 2.2, 16)]))
    body = plate + peg + neck
    # trim anything below the bed
    body = body ^ box((-5, -20, 0), (length + 20, 20, 20))
    return body, t


# ------------------------------------------------------------------ coupons
def label_on(m, text, h, pos, depth=0.6, raised=True):
    t = text_solid(text, h, depth + (0 if raised else 0.2))
    if raised:
        return m + t.translate(pos)
    return m - t.translate((pos[0], pos[1], pos[2] - depth))


def bore_gauge(od, offsets=(-0.2, 0.0, 0.2, 0.4, 0.6), thick=6.0):
    pitch = od + 7.0
    W = od + 13.0
    Lx = pitch * len(offsets) + 4
    bar = box((0, 0, 0), (Lx, W, thick))
    for k, off in enumerate(offsets):
        cx = 2 + pitch * (k + 0.5)
        d = od + off
        bar = bar - Manifold.cylinder(thick + 2, d / 2, d / 2, 96).translate((cx, W - (od / 2 + 2.5), -1))
        lab = f"{off:+.1f}".replace("+0.0", "0").replace("0.", ".")
        bar = label_on(bar, lab, 3.0, (cx, 2.6, thick - 0.0), raised=False)
    bar = label_on(bar, f"BORE D{od:g}", 3.0, (Lx / 2, W + 3.5, 0), raised=True) if False else bar
    return bar


def saddle_coupon(od, clearances=(0.2, 0.35, 0.6)):
    from jig_build import saddle_solid, post_solid
    parts = []
    t = np.array([1.0, 0, 0])
    d = np.array([0, 0, -1.0])
    pitch = od + 16
    plate_z = -12 - (od + max(clearances)) / 2 - 4
    for k, c in enumerate(clearances):
        r_c = 0.5 * (od + c)
        p = np.array([k * pitch, 0, 0])
        sad, xd, ztop = saddle_solid(p, t, d, plate_z, r_c, f"{int(round(c*100)):02d}", np.array([0, -1.0]))
        post, _ = post_solid(xd, d, plate_z - 0.5)
        parts.append(sad + post)
    base = box((-od - 4, -od / 2 - 5, plate_z - 2.4), ((len(clearances) - 1) * pitch + od + 4, od / 2 + 5, plate_z + 0.01))
    m = union(parts + [base])
    lo = np.array(m.bounding_box()[:3])
    return m.translate(tuple(-lo))


def clip_coupon(od, interferences=(0.3, 0.6, 0.9)):
    """Three property-collar C-clips, identified by 1/2/3 bumps on the outer rim."""
    parts = []
    for k, it in enumerate(interferences):
        ring = c_ring(od, 4.0, it)
        ro = 0.5 * (od - it) + COLLAR_WALL
        for j in range(k + 1):
            a = math.radians(60 + 25 * j)
            ring = ring + Manifold.cylinder(4.0, 0.9, 0.9, 16).translate((ro * math.cos(a), ro * math.sin(a), 0))
        parts.append(ring.translate((k * (od + 9), 0, 0)))
    return union(parts)


def socket_coupon(clearances=(0.15, 0.25, 0.35)):
    """Socket block with three keyed D-sockets + one loose D-peg test stub."""
    pitch = 11.0
    L = pitch * len(clearances) + 2
    blk = box((0, 0, 0), (L, 10, 10))
    for k, c in enumerate(clearances):
        x = 1 + pitch * (k + 0.5)
        hole = prism_along(d_profile(PEG_D + c, PEG_FLAT, roof=True), (x, -1, 5), (x, SOCKET_DEPTH, 5), (1, 0, 0), (0, 0, 1))
        blk = blk - hole
        for j in range(k + 1):
            blk = blk - Manifold.cylinder(1.0, 0.8, 0.8, 16).translate((x - 2 + 2 * j, 7.5, 9.4))
    stub = d_peg((L + 6, 0, PEG_D / 2), (L + 6, 14, PEG_D / 2), (0, 0, 1))
    stub = stub + box((L + 2, 14, 0), (L + 10, 18, PEG_D))
    stub = stub ^ box((L, -1, 0), (L + 12, 20, 10))
    return blk + stub


def bend_gauge(inner_radii=(5.0, 6.5, 7.5, 8.5, 10.0), thick=2.0, post_h=14.0, od_room=12.5):
    """Single mandrel strip for minimum-bend-radius and springback testing (any OD 7.5-12.5).

    Mandrel radius = inner bend radius Ri; centreline radius = Ri + OD/2.
    The jig assumes centreline R = 12.5 mm: Ri 8.5 (OD 8), Ri 7.5 (OD 10), Ri 6.5 (OD 12).
    Grooves every 15 deg (long every 45 deg) around each mandrel read the springback angle.
    """
    pitch = [2 * (r + od_room) + 4 for r in inner_radii]
    xs = np.cumsum([0] + pitch[:-1]) + pitch[0] / 2
    L = sum(pitch)
    Wd = 2 * (max(inner_radii) + od_room) + 10
    yc = Wd / 2
    parts = [box((0, 0, 0), (L, Wd, thick))]
    for x, r in zip(xs, inner_radii):
        parts.append(Manifold.cylinder(post_h, r, r, 96).translate((x, yc, thick - 0.01)))
        parts.append(Manifold.cylinder(1.6, r, r + 1.6, 96).translate((x, yc, thick + post_h - 1.6)))
    m = union(parts)
    cuts = []
    for x, r in zip(xs, inner_radii):
        rr0 = r + 1.0
        for k in range(0, 360, 15):
            a = math.radians(k)
            L2 = 6.0 if k % 45 == 0 else 3.5
            pa = np.array([x + (rr0 + 7.0) * math.cos(a), yc + (rr0 + 7.0) * math.sin(a)])
            pb = np.array([x + (rr0 + 7.0 + L2) * math.cos(a), yc + (rr0 + 7.0 + L2) * math.sin(a)])
            cuts.append(cyl_between((*pa, thick), (*pb, thick), 0.4, seg=8))
        cuts.append(text_solid(f"{r:g}", 3.2, 0.8).translate((x, 2.6, thick - 0.6)))
    m = m - union(cuts)
    return m


def marking_comb(od, clearance=0.35, n=10, pitch=20.0, first=10.0):
    """Channel that indexes 10 residue marks per 200 mm stock section (resets each section)."""
    rc = 0.5 * (od + clearance)
    L = first + pitch * (n - 1) + first + 6  # 206 mm
    W = 2 * rc + 6
    H = rc + 3.0
    body = box((0, 0, 0), (L, W, H))
    chan = Manifold.cylinder(L + 2, rc, rc, 64).transform(affine(np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]]) @ np.eye(3), (L + 1, W / 2, H)))
    chan = chan.rotate((0, 0, 0))
    chan = cyl_between((-1, W / 2, H), (L + 1, W / 2, H), rc, seg=64)
    body = body - chan
    # datum end stop at x=0 is the section start (0, 200, 400 ... mm): wall plug
    body = body + box((0, 0, 0), (3.0, W, H)) if False else body
    for k in range(n):
        x = 3.0 + first + pitch * k
        slot = box((x - 0.6, -1, 1.2), (x + 0.6, W + 1, H + 1))
        body = body - slot
        body = label_on(body, str(k), 3.0, (x, 0.0, 0), raised=False) if False else body
    # datum reference notches at section start/end (x=3 and x=203)
    for x in (3.0, 3.0 + 2 * first + pitch * (n - 1)):
        body = body - hull_pts(np.array([[x, -0.1, H + 0.1], [x - 1.2, -0.1, H + 0.1], [x, -0.1, H - 3],
                                         [x, W + 0.1, H + 0.1], [x - 1.2, W + 0.1, H + 0.1], [x, W + 0.1, H - 3]]))
    return body
