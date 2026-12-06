# Opus build environment

| Item | Value |
|---|---|
| Host | Cloud Linux x86_64 sandbox, 2 cores (no GUI, no printer, no Bambu account) |
| Python | CPython 3.13.18, packages pinned in `scripts/opus/requirements.txt` |
| CSG kernel | manifold3d 3.5.5 (exact, watertight booleans); trimesh 4.12.2 for I/O, sampling, embree ray casting |
| Structure I/O | gemmi 0.7.5 (`sidechain_tool.py` only); everything else reads the Neon CSV/JSON baseline data |
| Slicer | PrusaSlicer 2.7.2 (Ubuntu noble apt package), CLI only, profile `scripts/opus/slicer/p1s_equiv_pla.ini` |
| Not available | Bambu Studio (GitHub release downloads blocked by the sandbox network allowlist) |

Install: `pip install -r scripts/opus/requirements.txt` and `apt install prusa-slicer` (or Bambu Studio for final slicing).
On Apple Silicon `embreex` may be unavailable; the scripts then fall back automatically to trimesh's pure-Python ray engine
(slower, same result).

Runtime on 2 cores: centreline sweep ~3 min; jig build/validation ~8 min; parts ~1 min; renders ~1 min; slicing all plates ~7 min.
