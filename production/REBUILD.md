# Tuesday Rapid Material-Dependent Rebuild (`REBUILD.md`)

**When:** Tuesday, Dec 8 — right after completing Tests T1–T6 in [MATERIAL_TESTING.md](MATERIAL_TESTING.md).  
**Runtime:** ~25 seconds (regenerates CAD + validates full-fixture 3D clearance & STL watertightness + slices all 7 Queue B plates offline in Bambu Studio P1S).  
**No manual CAD edits required.**

---

## Single-Command Rebuild (Queue B Only)

Run from the repository root (`sciolypmo/`), substituting your measured Tuesday values:

```bash
uv run python scripts/neon/rebuild_for_material.py \
  --backbone-od 9.6 \
  --saddle-clearance 0.35 \
  --clip-clearance 0.20 \
  --endcap-clearance 0.25 \
  --mandrel-springback 0.88
```

### Parameter Reference
| Flag | Default (Provisional) | Meaning |
|---|---:|---|
| `--backbone-od` | `10.0` | Caliper-measured mean backbone OD in mm (**enforces Rule `7.5–12.5 mm`**) |
| `--saddle-clearance` | `0.40` | Open U-saddle diametral clearance from Test T3 (mm) |
| `--clip-clearance` | `0.25` | Snap C-clip & landmark tag diametral clearance from Test T4 (mm) |
| `--endcap-clearance` | `0.25` | N/C terminal endcap bore clearance from Test T5 (mm) |
| `--mandrel-springback` | `0.90` | `190-Helix` mandrel core scale from Test T2 (`0.85` high springback, `0.90` moderate, `0.95` dead-soft) |

> **Note:** If you are running on a machine without Bambu Studio installed, add `--skip-slice` to regenerate all verified STL/STEP files and open the updated STLs in `production/PRINT_AFTER_MEASUREMENT/stls/` directly inside Bambu Studio GUI using `Bambu Lab P1S 0.4 nozzle`, `0.20mm Standard @BBL X1C`, `Textured PEI Plate`, no supports.

---

## What the Command Automatically Verifies & Updates

1. Regenerates **only** the diameter-dependent Queue B parts (`20` towers `T01–T20`, `190-Helix` mandrel, `F02` Blue N-cap, `F03` Red C-cap, `F04` 6-pack clips & plain band, `F07` `190-HELIX` & `220-LOOP` tags). Queue A parts already printed on Sunday–Monday (`BASE-L`, `BASE-R`, `F05` Sialic Acid, `F06` Cysteines, comb, gauges) are **100% diameter-independent** and do NOT need to be reprinted.
2. Runs **full-fixture 3D clearance & `+Z` extraction verification** (`scripts/neon/verify_assembled_jig.py`) using the newly generated tower STL meshes and aborts if any tower collides.
3. Runs **topological & dimensional STL QA** (`scripts/neon/qa_and_render_cad.py`) checking watertightness, outward normals, zero non-manifold edges, shell counts, and P1S build-plate fit.
4. Re-slices all 7 Queue B plates offline in Bambu Studio P1S and writes ready-to-print `.3mf` files (plus raw `.stl` files) directly into `production/PRINT_AFTER_MEASUREMENT/`.
5. Updates `data/neon/production_slicer_report.json` with exact new print times and gram totals.

### Optional: Full Rebuild of All Queues (Queue A + Queue B + Optional)
```bash
uv run python scripts/neon/rebuild_for_material.py --all-queues --backbone-od 10.0
```
