"""Small CSG toolkit on top of manifold3d (exact, watertight booleans) + export helpers."""
from __future__ import annotations

import math
import zipfile
from pathlib import Path

import numpy as np
import trimesh
from manifold3d import CrossSection, Manifold, Mesh

from common import rot_from_z

SEG = 48  # circular segments for small features


def M_from_trimesh(tm: trimesh.Trimesh) -> Manifold:
    return Manifold(Mesh(vert_properties=np.asarray(tm.vertices, dtype=np.float32),
                         tri_verts=np.asarray(tm.faces, dtype=np.uint32)))


def clean(m: Manifold, min_vol=0.01) -> Manifold:
    """Drop zero-volume sliver components left by coincident-face booleans."""
    parts = m.decompose()
    keep = [p for p in parts if abs(p.volume()) > min_vol]
    if len(keep) == len(parts):
        return m
    return Manifold.compose(keep) if keep else Manifold()


def to_trimesh(m: Manifold) -> trimesh.Trimesh:
    m = clean(m)
    mesh = m.to_mesh()
    return trimesh.Trimesh(vertices=np.asarray(mesh.vert_properties)[:, :3], faces=np.asarray(mesh.tri_verts), process=False)


def affine(R: np.ndarray, t) -> np.ndarray:
    return np.hstack([np.asarray(R, float), np.asarray(t, float).reshape(3, 1)])


def cyl_between(a, b, r1, r2=None, seg=SEG) -> Manifold:
    a, b = np.asarray(a, float), np.asarray(b, float)
    v = b - a
    L = float(np.linalg.norm(v))
    c = Manifold.cylinder(L, r1, r1 if r2 is None else r2, seg)
    return c.transform(affine(rot_from_z(v), a))


def sphere(c, r, seg=SEG) -> Manifold:
    return Manifold.sphere(r, seg).translate(tuple(np.asarray(c, float)))


def box(lo, hi) -> Manifold:
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    return Manifold.cube(tuple(hi - lo)).translate(tuple(lo))


def union(parts) -> Manifold:
    parts = [p for p in parts if p is not None and not p.is_empty()]
    return Manifold.batch_boolean(parts, manifold3d_op("Add")) if parts else Manifold()


def manifold3d_op(name):
    from manifold3d import OpType
    return getattr(OpType, name)


def hull_pts(pts) -> Manifold:
    return Manifold.hull_points(np.asarray(pts, dtype=np.float64))


def circle_pts(center, axis, r, n=32) -> np.ndarray:
    axis = np.asarray(axis, float) / np.linalg.norm(axis)
    R = rot_from_z(axis)
    ang = np.linspace(0, 2 * math.pi, n, endpoint=False)
    loc = np.column_stack([r * np.cos(ang), r * np.sin(ang), np.zeros(n)])
    return loc @ R.T + np.asarray(center, float)


# ---------------------------------------------------------------- text
_FONT_CACHE = {}


def text_section(txt: str, height: float, font="DejaVu Sans", weight="bold") -> CrossSection:
    """Planar text (XY plane, baseline at y=0, left at x=0) as a CrossSection."""
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    fp = FontProperties(family=font, weight=weight)
    tp = TextPath((0, 0), txt, size=height, prop=fp)
    polys = [p for p in tp.to_polygons(closed_only=True) if len(p) >= 3]
    # CrossSection with EvenOdd fill handles counters (holes) in glyphs
    from manifold3d import FillRule
    return CrossSection([np.asarray(p[:-1] if np.allclose(p[0], p[-1]) else p, float) for p in polys], FillRule.EvenOdd)


def text_solid(txt: str, height: float, depth: float, center=True) -> Manifold:
    cs = text_section(txt, height)
    m = cs.extrude(depth)
    if center:
        lo, hi = np.array(m.bounding_box()[:3]), np.array(m.bounding_box()[3:])
        m = m.translate((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, 0))
    return m


# ---------------------------------------------------------------- export
def export_stl(m: Manifold | trimesh.Trimesh, path: Path) -> trimesh.Trimesh:
    tm = m if isinstance(m, trimesh.Trimesh) else to_trimesh(m)
    path.parent.mkdir(parents=True, exist_ok=True)
    tm.export(path)
    return tm


def export_3mf(objects: list[tuple[str, trimesh.Trimesh]], path: Path, title: str = "") -> None:
    """Minimal core-spec 3MF writer: one build item per object, names preserved (mm units).

    Multi-body objects (e.g. tag + text) are emitted as separate named objects placed at
    their true positions so Bambu Studio / PrusaSlicer can assign filaments per object.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    res = []
    items = []
    for oid, (name, tm) in enumerate(objects, start=1):
        v = np.asarray(tm.vertices)
        f = np.asarray(tm.faces)
        vs = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in v)
        ts = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in f)
        res.append(f'<object id="{oid}" name="{name}" type="model"><mesh><vertices>{vs}</vertices>'
                   f'<triangles>{ts}</triangles></mesh></object>')
        items.append(f'<item objectid="{oid}"/>')
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n'
             '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<metadata name="Title">{title}</metadata><metadata name="Application">sciolypmo opus scripts</metadata>'
             f'<resources>{"".join(res)}</resources><build>{"".join(items)}</build></model>')
    ct = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", model)


def mesh_report(tm: trimesh.Trimesh) -> dict:
    ext = tm.extents
    return {
        "watertight": bool(tm.is_watertight),
        "winding_consistent": bool(tm.is_winding_consistent),
        "volume_positive": bool(tm.volume > 0),
        "euler_number": int(tm.euler_number),
        "bodies": int(len(tm.split(only_watertight=False))),
        "triangles": int(len(tm.faces)),
        "volume_cm3": round(float(tm.volume) / 1000.0, 3),
        "extents_mm": [round(float(e), 2) for e in ext],
        "pla_mass_g_solid": round(float(tm.volume) / 1000.0 * 1.24, 2),
    }
