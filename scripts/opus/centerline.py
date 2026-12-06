"""Registration-optimal continuous backbone centreline.

Problem: a real rod of fixed length (1980 mm between the residue-153 and residue-252
marks, 20 mm per residue) with a finite minimum bend radius cannot pass through all 100
C-alpha stations with every 20 mm mark exactly on its C-alpha.

Approach (independent of the Neon blend method): discretise the rod into 2 mm
inextensible links (991 nodes, mark i == node 10*i) and minimise

    E = sum_i |P(mark_i) - CA_i|^2                       (registration)
      + w_len  * sum_k (|P_k+1 - P_k| - 2)^2             (inextensible, exact 1980 mm)
      + w_curv * sum_k relu(kappa_k - 1/R_min)^2         (bend-radius limit)
      + w_bend * sum_k kappa_k^2 h                      (elastic-rod smoothness tie-breaker)

with penalty continuation and analytic gradients (L-BFGS). The resulting curve is
the shape the jig enforces: saddles sit at P(mark_i), not at CA_i, so marks and
notches stay consistent for a physically realisable rod.
"""
from __future__ import annotations

import argparse
import math

import numpy as np
from scipy.optimize import minimize

from common import OPUS_DATA, ca_points, load_residues, write_json

H = 2.0
SUB = 10  # nodes per residue pitch (20 mm / 2 mm)


def energy(x, ca, w_len, w_curv, w_bend, R):
    P = x.reshape(-1, 3)
    g = np.zeros_like(P)
    # registration
    idx = np.arange(len(ca)) * SUB
    dm = P[idx] - ca
    E = float(np.sum(dm * dm))
    g[idx] += 2 * dm
    # length
    d = np.diff(P, axis=0)
    l = np.linalg.norm(d, axis=1)
    e = l - H
    E += w_len * float(np.sum(e * e))
    gd = (2 * w_len * e / l)[:, None] * d
    g[1:] += gd
    g[:-1] -= gd
    # curvature (second difference, kappa ~ |a| / h^2)
    a = P[2:] - 2 * P[1:-1] + P[:-2]
    an = np.linalg.norm(a, axis=1) + 1e-12
    c = H * H / R
    viol = np.maximum(an - c, 0.0)
    E += w_curv * float(np.sum(viol * viol))
    ga = (2 * w_curv * viol / an)[:, None] * a
    # bending energy  (kappa^2 * h  = |a|^2 / h^3)
    E += w_bend * float(np.sum(an * an)) / H**3
    ga += (2 * w_bend / H**3) * a
    g[2:] += ga
    g[1:-1] -= 2 * ga
    g[:-2] += ga
    return E, g.ravel()


def initial_polyline(ca):
    pts = [ca[0]]
    for i in range(len(ca) - 1):
        for k in range(1, SUB + 1):
            pts.append(ca[i] + (ca[i + 1] - ca[i]) * k / SUB)
    return np.array(pts)


def circumradii(P):
    a, b, c = P[:-2], P[1:-1], P[2:]
    A = np.linalg.norm(b - c, axis=1)
    B = np.linalg.norm(a - c, axis=1)
    C = np.linalg.norm(a - b, axis=1)
    cross = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    with np.errstate(divide="ignore"):
        return np.where(cross > 1e-12, A * B * C / (2 * cross), np.inf)


def optimise(R, w_bend=0.5, verbose=False):
    ca = ca_points()
    x = initial_polyline(ca).ravel()
    for w_len, w_curv in [(1e1, 1e1), (1e2, 1e2), (1e3, 1e3), (1e4, 1e4), (1e5, 1e5), (1e6, 1e6)]:
        res = minimize(energy, x, args=(ca, w_len, w_curv, w_bend, R), jac=True, method="L-BFGS-B",
                       options={"maxiter": 20000, "maxcor": 30, "ftol": 1e-15, "gtol": 1e-9})
        x = res.x
        if verbose:
            P = x.reshape(-1, 3)
            print(f"  R={R} w={w_len:g} E={res.fun:.3f} L={np.sum(np.linalg.norm(np.diff(P,axis=0),axis=1)):.3f} "
                  f"Rmin={circumradii(P).min():.2f}")
    return x.reshape(-1, 3)


def metrics(P, R):
    ca = ca_points()
    idx = np.arange(len(ca)) * SUB
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(seg)])
    mark_err = np.linalg.norm(P[idx] - ca, axis=1)
    # dense resample for radial deviation and drift
    sd = np.linspace(0, s[-1], 19801)
    D = np.column_stack([np.interp(sd, s, P[:, k]) for k in range(3)])
    dmat = np.linalg.norm(ca[:, None, :] - D[None, :, :], axis=-1)
    near = dmat.argmin(axis=1)
    radial = dmat[np.arange(len(ca)), near]
    drift = sd[near] - s[idx]
    rad = circumradii(P)
    # non-local clearance (arc separation >= 45 mm)
    su = np.arange(0, s[-1], 2.0)
    U = np.column_stack([np.interp(su, s, P[:, k]) for k in range(3)])
    dd = np.linalg.norm(U[:, None] - U[None], axis=-1)
    mask = np.abs(su[:, None] - su[None]) >= 45.0
    dd[~mask] = np.inf
    i, j = np.unravel_index(np.argmin(dd), dd.shape)
    clear = float(dd[i, j])
    res = load_residues()
    worst = np.argsort(-mark_err)[:8]
    # curvature demand per residue station (min radius within +/-10 mm of mark)
    station_rmin = []
    for k in idx:
        lo, hi = max(k - 5, 0), min(k + 4, len(rad) - 1)
        station_rmin.append(float(rad[lo:hi + 1].min()) if hi >= lo else float("inf"))
    station_rmin = np.array(station_rmin)
    return {
        "design_min_bend_radius_centreline_mm": R,
        "inner_bend_radius_at_10mm_od_mm": R - 5.0,
        "arc_length_mm": round(float(s[-1]), 3),
        "link_length_max_dev_mm": round(float(np.max(np.abs(seg - H))), 4),
        "achieved_min_radius_mm": round(float(rad.min()), 2),
        "mark_3d_error_rms_mm": round(float(np.sqrt(np.mean(mark_err**2))), 3),
        "mark_3d_error_mean_mm": round(float(mark_err.mean()), 3),
        "mark_3d_error_p95_mm": round(float(np.percentile(mark_err, 95)), 3),
        "mark_3d_error_max_mm": round(float(mark_err.max()), 3),
        "radial_deviation_rms_mm": round(float(np.sqrt(np.mean(radial**2))), 3),
        "radial_deviation_max_mm": round(float(radial.max()), 3),
        "along_arc_drift_max_abs_mm": round(float(np.max(np.abs(drift))), 3),
        "worst_marks": [{"residue": res[w]["author_seq_num"], "res_name": res[w]["res_name"],
                         "error_mm": round(float(mark_err[w]), 2)} for w in worst],
        "stations_needing_radius_below_15mm": int(np.sum(station_rmin < 15.0 - 1e-6)),
        "stations_needing_radius_below_20mm": int(np.sum(station_rmin < 20.0 - 1e-6)),
        "min_nonlocal_centreline_distance_mm": round(clear, 2),
        "min_nonlocal_location_arc_mm": [round(float(su[i]), 1), round(float(su[j]), 1)],
        "air_gap_at_12p5mm_od_mm": round(clear - 12.5, 2),
        "_mark_err": mark_err, "_station_rmin": station_rmin,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--radii", type=float, nargs="+", default=[8.0, 10.0, 12.5, 15.0, 20.0])
    ap.add_argument("--w-bend", type=float, default=0.5)
    a = ap.parse_args()
    OPUS_DATA.mkdir(parents=True, exist_ok=True)
    res = load_residues()
    summary = {"method": __doc__.strip().splitlines()[0], "node_spacing_mm": H, "w_bend": a.w_bend,
               "neon_length_matched_reference": {"mark_3d_error_rms_mm": 3.57, "mark_3d_error_max_mm": 7.48,
                                                 "radial_deviation_rms_mm": 0.83, "radial_deviation_max_mm": 2.26,
                                                 "source": "data/neon/geometry_metrics.json"},
               "cases": []}
    per_res = {r["author_seq_num"]: {"residue": r["author_seq_num"], "res_name": r["res_name"]} for r in res}
    for R in a.radii:
        P = optimise(R, a.w_bend, verbose=True)
        m = metrics(P, R)
        tag = f"R{R:g}".replace(".", "p")
        s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        np.savetxt(OPUS_DATA / f"centerline_{tag}.csv", np.column_stack([s + 10.0, P]), delimiter=",",
                   header="stock_mark_mm,x_mm,y_mm,z_mm", comments="", fmt="%.4f")
        for i, r in enumerate(res):
            per_res[r["author_seq_num"]][f"mark_err_{tag}_mm"] = round(float(m["_mark_err"][i]), 3)
            per_res[r["author_seq_num"]][f"local_rmin_{tag}_mm"] = round(float(m["_station_rmin"][i]), 2)
        summary["cases"].append({k: v for k, v in m.items() if not k.startswith("_")})
        print(tag, {k: v for k, v in m.items() if not k.startswith("_") and k != "worst_marks"})
    summary["per_residue"] = list(per_res.values())
    write_json(OPUS_DATA / "centerline_metrics.json", summary)


if __name__ == "__main__":
    main()
