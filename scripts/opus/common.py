"""Shared helpers for the Opus manufacturing package (3UBE chain A 153-252).

All geometry uses the shared Neon physical frame (millimetres) defined in
data/neon/coordinate_transform.json. Nothing here modifies Neon files.
"""
from __future__ import annotations

import csv
import json
import math
import os
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
NEON_DATA = ROOT / "data" / "neon"
OPUS_DATA = ROOT / "data" / "opus"
EXPORTS = ROOT / "exports" / "opus"
RENDERS = ROOT / "renders" / "opus"
DOCS = ROOT / "docs" / "opus"

STOCK_LEN_MM = 2000.0
RESIDUE_PITCH_MM = 20.0
FIRST_MARK_MM = 10.0
N_RES = 100
FIRST_RES = 153

# Bambu Lab P1S nominal build volume and practical usable plate area
P1S_BED = (256.0, 256.0, 256.0)
P1S_USABLE_XY = 236.0  # leaves ~10 mm brim/skirt + wiper/cutter exclusion margin

DEFAULT_PARAMS = {
    "backbone_od_mm": 10.0,          # replace with caliper-measured value
    "od_tolerance_mm": 0.4,          # +/- measured scatter allowance
    "fit_clearance_mm": 0.35,        # diametral slip clearance for saddles/endcap bores (coupon-tuned)
    "clip_interference_mm": 0.6,     # diametral grip interference for C-clips (coupon-tuned)
    "design_bend_radius_mm": float(os.environ.get("OPUS_BEND_RADIUS_MM", 12.5)),  # centreline min bend radius (coupon-tuned)
}


def load_residues() -> list[dict]:
    with open(NEON_DATA / "residues.csv", newline="") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == N_RES
    for r in rows:
        r["author_seq_num"] = int(r["author_seq_num"])
        r["xyz"] = np.array([float(r["phys_x_mm"]), float(r["phys_y_mm"]), float(r["phys_z_mm"])])
        r["mark_mm"] = float(r["material_mark_mm"])
    return rows


def ca_points() -> np.ndarray:
    return np.array([r["xyz"] for r in load_residues()])


def load_transform() -> dict:
    return json.loads((NEON_DATA / "coordinate_transform.json").read_text())


def pdb_to_phys(p_pdb: np.ndarray) -> np.ndarray:
    t = load_transform()
    R = np.array(t["rotation_matrix_R"])
    b = np.array(t["translation_b_mm"])
    s = t["scale_mm_per_angstrom"]
    return s * (np.atleast_2d(p_pdb) @ R.T) + b


def arc_lengths(curve: np.ndarray) -> np.ndarray:
    return np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(curve, axis=0), axis=1))])


def point_at_s(curve: np.ndarray, s: np.ndarray | float) -> np.ndarray:
    cum = arc_lengths(curve)
    s = np.atleast_1d(s)
    return np.column_stack([np.interp(s, cum, curve[:, k]) for k in range(3)])


def tangent_at_s(curve: np.ndarray, s: float, ds: float = 1.0) -> np.ndarray:
    a, b = point_at_s(curve, [max(s - ds, 0.0), s + ds])
    v = b - a
    return v / np.linalg.norm(v)


def load_centerline(radius_mm: float | None = None) -> np.ndarray:
    """Load an optimised registration centreline (arc length 0 == residue 153 mark at stock 10 mm)."""
    r = DEFAULT_PARAMS["design_bend_radius_mm"] if radius_mm is None else radius_mm
    tag = f"R{r:g}".replace(".", "p")
    return np.loadtxt(OPUS_DATA / f"centerline_{tag}.csv", delimiter=",", skiprows=1)[:, 1:4]


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)) + "\n")


def rot_from_z(v: np.ndarray) -> np.ndarray:
    """Rotation matrix mapping +Z to unit vector v."""
    v = v / np.linalg.norm(v)
    z = np.array([0.0, 0.0, 1.0])
    c = float(np.dot(z, v))
    if c > 1 - 1e-12:
        return np.eye(3)
    if c < -1 + 1e-12:
        return np.diag([1.0, -1.0, -1.0])
    ax = np.cross(z, v)
    s = np.linalg.norm(ax)
    ax /= s
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    ang = math.atan2(s, c)
    return np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K
