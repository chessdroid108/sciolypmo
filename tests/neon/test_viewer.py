"""Regression tests for the offline 3D assembly & inspection viewer (production/VIEWER/)."""

from __future__ import annotations

import json
from pathlib import Path

VIEWER = Path("production/VIEWER")


def test_viewer_is_strictly_offline_and_complete():
    for rel in (
        "index.html",
        "style.css",
        "app.js",
        "scene_data.js",
        "vendor/three.min.js",
        "vendor/OrbitControls.js",
    ):
        p = VIEWER / rel
        assert p.exists() and p.stat().st_size > 1_000, f"Missing or empty viewer asset: {p}"

    # Verify zero remote CDN/external links in viewer HTML/CSS/JS
    for rel in ("index.html", "style.css", "app.js"):
        txt = (VIEWER / rel).read_text(encoding="utf-8")
        assert "http://" not in txt and "https://" not in txt, f"External URL found in {rel}"
        assert "file:///" not in txt and "/Users/" not in txt


def test_viewer_scene_data_integrity_and_scope_boundaries():
    raw = (VIEWER / "scene_data.js").read_text(encoding="utf-8")
    prefix = "window.SCIOLY_VIEWER_DATA = "
    assert raw.startswith(prefix)
    data = json.loads(raw[len(prefix) :].rstrip().rstrip(";"))

    assert data["meta"]["backboneOdMm"] == 11.8
    assert data["meta"]["odTag"] == "OD11p8mm"
    assert len(data["meshes"]) == 31
    assert len(data["parts"]) == 34
    assert len(data["backbone"]["residues"]) == 100
    assert len(data["landmarks"]) == 12
    assert len(data["stations"]) == 20
    assert len(data["assemblySteps"]) == 6

    aids = [p for p in data["parts"] if p["kind"] == "aid"]
    models = [p for p in data["parts"] if p["kind"] == "model"]
    assert len(aids) == 23  # 2 baseboards + 20 towers + 1 mandrel
    assert len(models) == 11  # F02, F03, 2x F04 clips, F05, 2x F04 CYS collars, 2x F06 pegs, 2x F07 tags

    # Verify 5 pull-down towers flagged at 11.8 mm OD
    pulldowns = sorted(p["code"].split(":")[0] for p in aids if p.get("pulldownFirst"))
    assert pulldowns == ["T01", "T03", "T07", "T09", "T15"]

    # Verify zero unapproved F08-F10 biological parts introduced
    part_ids = " ".join(p["id"].lower() for p in data["parts"])
    for forbidden in ("f08", "f09", "f10"):
        assert forbidden not in part_ids
