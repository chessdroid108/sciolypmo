"""Orientation + post-path search for the station-post folding jig.

For every residue station the jig needs a post that (a) never comes within a safe gap of
any other part of the rod and (b) never lies above any rod point, so the finished fold
lifts straight up (+Z) off all saddles at once. Condition (b) is checked against the
max-OD rod (12.5 mm) using sampled geometry here and verified on the final mesh later.
"""
from __future__ import annotations

import math

import numpy as np

from common import arc_lengths, point_at_s, rot_from_z

GAP = 1.2            # mm, min air gap jig <-> foreign rod surface (at max OD)
R_ROD_MAX = 6.25     # mm, 12.5 mm OD rule maximum
R_POST = 4.0
R_SADDLE = 8.5       # horizontal half-extent of saddle body (approx)
SADDLE_H = 14.0      # vertical extent of saddle body below station centre (approx)
OWN_ARC_SADDLE = 21.0  # adjacent stations' rod passes beside (not over) the elongated saddle; exact check later
OWN_ARC = 7.0        # mm of rod on each side of a station that legitimately sits in its saddle


def fib_sphere(n):
    i = np.arange(n) + 0.5
    phi = np.arccos(1 - 2 * i / n)
    th = math.pi * (1 + 5**0.5) * i
    return np.column_stack([np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)])


def post_axis_samples(p, d, z_base, step=2.0):
    """Points along a post from station p going in unit direction d (d_z<0) down to z_base."""
    L = (p[2] - z_base) / -d[2]
    t = np.arange(0.0, L + step, step)
    return p[None, :] + t[:, None] * d[None, :]


def station_blocked(p, s_i, d, rod, rod_s, z_base):
    """True if a post along d from station p collides with / overhangs foreign rod."""
    ax = post_axis_samples(p, d, z_base)
    depth = p[2] - ax[:, 2]
    hit = False
    for sel_ax, rj, own in ((depth < SADDLE_H, R_SADDLE, OWN_ARC_SADDLE), (depth >= SADDLE_H, R_POST, OWN_ARC)):
        a = ax[sel_ax]
        if not len(a):
            continue
        q = rod[np.abs(rod_s - s_i) > own]
        dxy = np.linalg.norm(q[:, None, :2] - a[None, :, :2], axis=-1)
        reach = dxy < (rj + R_ROD_MAX + GAP)
        below = q[:, None, 2] < a[None, :, 2] + R_ROD_MAX + GAP + 3.0  # +3: saddle wall top above centre
        if (reach & below).any():
            return True
    return hit


def candidate_dirs():
    dirs = [np.array([0.0, 0.0, -1.0])]
    for tilt in (10.0, 20.0, 30.0, 40.0):
        for az in np.arange(0, 360, 22.5):
            t, a = math.radians(tilt), math.radians(az)
            dirs.append(np.array([math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), -math.cos(t)]))
    return dirs


def rotate_curve(curve, up):
    Rm = rot_from_z(up).T  # maps up -> +z
    return curve @ Rm.T, Rm


def best_yaw(xy):
    """Yaw angle (deg) minimising the larger bounding-box side; returns (angle, extents)."""
    best = None
    for ang in np.arange(0, 180, 1.0):
        a = math.radians(ang)
        R2 = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
        p = xy @ R2.T
        ext = p.max(0) - p.min(0)
        key = (max(ext), ext[0] * ext[1])
        if best is None or key < best[0]:
            best = (key, ang, ext)
    return best[1], best[2]


def evaluate(curve, marks_s, up, vertical_only=True):
    c, Rm = rotate_curve(curve, up)
    s = arc_lengths(curve)
    sel = np.arange(0, len(c), 1)
    rod, rod_s = c[sel], s[sel]
    st = point_at_s(c, marks_s)
    z_base = c[:, 2].min() - R_ROD_MAX - 6.0
    dirs = [np.array([0, 0, -1.0])] if vertical_only else candidate_dirs()
    chosen = []
    for i, p in enumerate(st):
        ok = None
        for d in dirs:
            if not station_blocked(p, marks_s[i], d, rod, rod_s, z_base):
                ok = d
                break
        chosen.append(ok)
    return chosen, c, Rm, z_base


if __name__ == "__main__":
    from common import load_centerline
    curve = load_centerline(12.5)
    s = arc_lengths(curve)
    marks = np.arange(100) * 20.0
    # coarse: subsample rod for speed
    ups = fib_sphere(600)
    results = []
    for u in ups:
        c, _ = rotate_curve(curve[::2], u)
        h = c[:, 2].max() - c[:, 2].min()
        if h > 200:
            continue
        chosen, _, _, _ = evaluate(curve[::2], marks, u, vertical_only=True)
        n = sum(x is not None for x in chosen)
        results.append((n, -h, u))
    results.sort(key=lambda r: (r[0], r[1]), reverse=True)
    for n, h, u in results[:12]:
        c, _ = rotate_curve(curve, u)
        yaw, ext = best_yaw(c[:, :2])
        print(n, round(-h, 1), np.round(u, 3), round(yaw), np.round(ext, 1))
