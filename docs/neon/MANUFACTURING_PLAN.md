# Neon Manufacturing Plan & Assembly Instructions — 2027 Protein Modeling C

**Target Competition:** StuySO — December 12, 2026 (National-level rules, `R2 4.b.iii.(3)`)  
**Target Structure:** PDB `3UBE`, Chain `A`, author residues `153–252` (`TRP 153` → `VAL 252`)  
**Printer / Nozzle:** Bambu Lab P1S, assumed `0.4 mm` nozzle, Textured PEI Plate, offline Bambu Studio `02.09.02.62`  
**Default Configured Backbone OD:** `10.0 mm` (fully parametric across `7.5–12.5 mm` after fit-coupon measurement)

> **Compliance Notice:** Files prefixed `aid_` are **construction aids ONLY** and are **NEVER impounded**. Only hand-folded flexible gray backbone (`F01`, NOT 3D-printed) plus approved attachments prefixed `model_` (`F02–F07` and any student-approved `F08–F10`) are impounded with the 8.5"×5.5" three-column legend.

---

## 1. Component-Level Print Manifest (Real Measured Bambu Studio P1S Outputs)

All metrics below are **actual offline Bambu Studio `02.09.02.62` CLI slicer outputs** (`data/neon/slicer_report.json`) using resolved official P1S `0.4 mm` profiles (`cad/neon/slicer_profiles/`): `0.20mm Standard @BBL X1C` on `Textured PEI Plate`, `Bambu PLA Basic @BBL P1S 0.4 nozzle` (`1.24 g/cm³`), and `Bambu PETG HF @BBL P1S 0.4 nozzle` (`1.27 g/cm³`).

| Plate | Category | 3MF Project (`exports/neon/plates_3mf/`) | Material & Color (Fallback) | Supports | OD-Dep? | Measured Time | Measured Mass | Layers | Qty / Contents |
|---|---|---|---|---|---|---:|---:|---:|---|
| **P01a** | Aid | `P01a_aid_fit_coupons_PLA.3mf` | Gray PLA | None | **No** | `59.9 min` | `30.82 g` | 69 | `3` fit coupons (`8/10/12 mm × +0/.2/.4/.6`) |
| **P01b** | Aid | `P01b_aid_fit_coupons_PETG.3mf` | Gray PETG | None | **No** | `61.6 min` | `30.35 g` | 69 | `3` fit coupons (PETG snap-clip validation) |
| **P02** | Aid (Backup) | `P02_aid_backup_comb_and_gauges_PLA.3mf` | Gray PLA | None | **No** | `64.2 min` | `37.35 g` | 53 | `1` 200 mm marking comb + `4` landmark gauges |
| **P03** | Aid | `P03_aid_jig_base_left_PLA.3mf` | Gray PLA | None | **No** | `96.0 min` | `55.32 g` | 38 | `1` open-truss baseboard Left (`X=-4..116`) |
| **P04** | Aid | `P04_aid_jig_base_right_PLA.3mf` | Gray PLA | None | **No** | `114.3 min` | `64.50 g` | 38 | `1` open-truss baseboard Right (`X=116..238`) |
| **P05** | Aid | `P05_aid_jig_towers_20_OD10mm_PLA.3mf` | Gray PLA | None | **Yes** | `161.0 min` | `56.75 g` | 561 | `20` removable open-saddle towers (`T01–T20`) |
| **P06** | Aid | `P06_aid_helix_mandrel_OD10mm_PLA.3mf` | White/Gray PLA | None | **Yes** | `36.5 min` | `10.75 g` | 425 | `1` right-handed 190-Helix winding mandrel |
| **P07** | Aid | `P07_aid_ref_skeleton_1to1_PLA.3mf` | White/Gray PLA | Tree Auto | **No** | `305.7 min` | `74.61 g` | 523 | `1` single-plate 1:1 visual reference skeleton |
| **P08a** | **Model** | `P08a_model_F02_endcap_N_blue_PLA.3mf` | **Blue PLA** | None | **Yes** | `8.2 min` | `2.19 g` | 97 | `1` `F02` Blue N-terminus endcap (`TRP 153`) |
| **P08b** | **Model** | `P08b_model_F03_endcap_C_red_PLA.3mf` | **Red PLA** | None | **Yes** | `8.2 min` | `2.19 g` | 97 | `1` `F03` Red C-terminus endcap (`VAL 252`) |
| **P09a** | **Model** | `P09a_model_F04_clips_6pack_PETG.3mf` | **Gray PETG** | None | **Yes** | `10.4 min` | `4.09 g` | 28 | `6` flexible `F04` snap clips (`2` for `F05` + `4` spare) |
| **P09b** | **Model** | `P09b_model_F04_clips_6pack_PLA.3mf` | **Green PLA** *(fallback: White + green marker)* | None | **Yes** | `9.9 min` | `4.15 g` | 28 | `6` `F04` C-alpha collars (`2` green for `CYS 205/220` + `4` spare) |
| **P10a** | **Model** | `P10a_model_F05_sialic_acid_chainM_PLA.3mf` | **Green PLA** *(fallback: White + green marker)* | Tree Auto | **No** | `56.0 min` | `9.37 g` | 282 | `1` `F05` Sialic Acid Sugar (full 4-sugar `Chain M`) |
| **P10b** | **Model (Alt)** | `P10b_model_F05_sialic_acid_SIA4_alt_PLA.3mf` | **Green PLA** *(fallback: White + green marker)* | Tree Auto | **No** | `19.1 min` | `3.16 g` | 247 | *Optional compact `F05` alt (`SIA 4` only)* |
| **P11** | **Model** | `P11_model_F06_cysteines_and_peg_PLA.3mf` | **White PLA** *(+ yellow marker on SG tips)* | None | **No** | `4.8 min` | `1.30 g` | 28 | `2` `F06` `CYS 205`/`220` pegs + `1` universal peg blank |
| **P12** | **Model** | `P12_model_F07_landmark_tags_PLA.3mf` | **Black PLA** *(+ white marker/swap on letters)* | None | **Yes** | `6.0 min` | `2.44 g` | 30 | `2` `F07` embossed tags (`190-HELIX`, `220-LOOP`) |

### Package Totals (Primary 15 Plates, Excluding Optional `P10b`)
- **Total Primary Package:** **`16.71 hours`**, **`386.18 g`** (`360.45 g` construction aids + **`25.73 g`** on the submitted competition model).
- **Pre-Dec 8 (OD-Independent — Print Immediately!):** `8` plates (`P01a, P01b, P02, P03, P04, P07, P10a, P11`) = **`12.71 hours`**, **`303.62 g`**.
- **Post-Dec 8 (OD-Dependent — Print After Fit-Coupon Test):** `7` plates (`P05, P06, P08a, P08b, P09a, P09b, P12`) = **`4.00 hours`**, **`82.56 g`**.
- **Ultra-Low-Filament Backup Option (if printer time is tight):** Print only `P02` (comb + gauges) + `P06` (190-helix mandrel) + `P08a–P12` (model additions) = **`3.41 hours`**, **`73.83 g`** total!

### Color & Filament Fallback Rules
- Every plate is **single-color** (zero multi-color AMS purge waste; P1S + AMS 2 Pro switches spools cleanly between plates).
- **Do NOT combine PLA and PETG in the same multi-material part** (poor interlayer adhesion); flexible gray PETG clips (`P09a`) are printed on their own plate and mechanically snap onto the backbone / accept PLA pegs via the `3.25 mm` hex socket.
- **If Yellow/Green PLA does not arrive in time:** Print `P09b` (`CYS` C-alpha collars) and `P10a` (`F05` Sialic Acid) in **White PLA** and coat cleanly with **green permanent paint marker**; coat the domed `SG` sulfur heads of `F06` (`P11`) with **yellow paint marker**; dab **white paint marker** onto the raised `0.8 mm` lettering of `F07` (`P12`) black PLA tags.

---

## 2. Prioritized Production Schedule (Targeting StuySO — Dec 12, 2026)

| Window | Actions (Parallelized) | Print Time |
|---|---|---:|
| **Dec 6–7 (Pre-Arrival)** | Confirm P1S `0.4 mm` nozzle & Textured PEI Plate. Print OD-independent plates first: `P01a` (PLA coupons), `P01b` (PETG coupons), `P02` (comb & gauges), `P03–P04` (truss baseboards), `P10a` (`F05` Chain M), `P11` (`F06` Cysteines), and overnight `P07` (1:1 reference skeleton). Students finalize `F08–F10` National-level residue list (4–8 sidechains). | `12.71 hr` |
| **Dec 8 (Material Arrival)** | Measure actual backbone stock OD with calipers (`7.5–12.5 mm` compliance check) and snap-test on `P01a/P01b` fit coupons to select exact OD & clearance (`+0.0/+0.2/+0.4/+0.6 mm`). Test bend radius at `R ≈ 13 mm` (`ARG 224` check) and springback. If OD differs from `10.0 mm`, re-run the 2-command parametric rebuild below (`< 25 s`). Print OD-matched plates: `P05` (20 towers), `P06` (mandrel), `P08a/b`, `P09a/b`, `P12`. | `4.00 hr` |
| **Dec 9 (Manual Folding)** | Mark `2000 mm` stock using `P02` comb (15 min). Wind right-handed 190-helix on `P06` mandrel (15 min). Fold Stage 1 (lower towers) → Stage 2 (upper towers) on `P03+P04+P05` (60–90 min). Extract model, verify all 12 caliper landmarks + `P02` gauges + `P07` 1:1 visual skeleton (30 min). | — |
| **Dec 10 (Additions & StuySO Upgrade)** | Install `F02–F07` mechanically (30 min). If students approved `F08–F10` National-level interacting sidechains, print color-coded `F04` collars + pegs (`< 45 min`, `< 15 g`) and snap onto the **already-folded backbone without rebuilding it**. | `~0.75 hr` |
| **Dec 11 (QA, Legend & Packing)** | Run judge-handling 360° pickup/rotation stress test; paint-marker touch-ups; print final 8.5"×5.5" three-column legend on cardstock; pack model + legend in foam-lined rigid box (`≤ 30 × 25 × 18 cm`). Reserve evening for any clip/fold correction. | — |
| **Dec 12 (StuySO)** | Impound pre-built model + legend (verify ZERO `aid_` parts packed into impound!). | — |

### Re-Generating All OD-Dependent CAD & Sliced 3MFs for Any Measured Backbone Diameter
```bash
# Example if measured backbone OD is 9.6 mm (range 7.5 - 12.5 mm):
uv run python cad/neon/build_jig_and_coupons.py --backbone-od 9.6
uv run python cad/neon/build_model_additions.py --backbone-od 9.6
uv run python scripts/neon/qa_and_render_cad.py
uv run python scripts/neon/slice_plates.py
uv run pytest
```

---

## 3. Step-by-Step Assembly, Folding, Extraction & Inspection Guide

Visual references: [jig_assembly_overview.png](../../renders/neon/jig_assembly_overview.png) | [ruler_folding_map.png](../../renders/neon/ruler_folding_map.png) | [orthogonal_views.png](../../renders/neon/orthogonal_views.png) | [cad_parts_gallery.png](../../renders/neon/cad_parts_gallery.png)

### Step A — Stock Verification & Linear Marking (15 min)
1. Verify flexible gray backbone stock length is **`2000 mm ± 2 mm`** and caliper OD is strictly **`7.5–12.5 mm`** at 5 locations (including a bent test scrap to check ovalization).
2. Butt the N-terminal (`0 mm`) stock end flush against the internal stop wall of the `200 mm` marking comb (`P02`). Draw fine circumferential ticks through all 10 slots (`10, 30, 50, …, 190 mm` = residues `153–162`).
3. Advance the `200 mm` end edge to the `200 mm` tick (10 mm past residue `162`) and repeat 9 more times (`210–1990 mm`) to mark all 100 C-alpha centers (`TRP 153` at `10 mm` through `VAL 252` at `1990 mm`).
4. Using [ruler_folding_map.png](../../renders/neon/ruler_folding_map.png), lightly bracket the `190-Helix` (`690–870 mm`, res `187–196`), `220-Loop` (`1230–1510 mm`, res `214–228`), and circle the 20 jig station ticks (`70, 250, 430, 570, 690, 770, 870, 950, 1050, 1130, 1210, 1290, 1350, 1430, 1510, 1590, 1670, 1750, 1830, 1910 mm`).

### Step B — Pre-Wind the Right-Handed 190-Helix (10 min)
1. Hold the `690 mm` mark (`THR 187`) at the base notch of `aid_helix_mandrel_187_196` (`P06`).
2. Wind **right-handed** (counter-clockwise looking down from top; thumb pointing from `187` → `196` curls with fingers along the helical guide rib) for `~2.33` turns to the `870 mm` mark (`GLN 196`).
3. Release tension gently to observe elastic springback, then **unscrew/slide the mandrel straight out** along the helix axis. Verify `THR 187 ↔ GLN 196` equals **`65.9 mm`** using the `H190 65.9` gauge (`P02`) and confirm right-handed chirality against [enlarged_turns_and_landmarks.png](../../renders/neon/enlarged_turns_and_landmarks.png).

### Step C — Two-Stage Open-Saddle Folding Sequence (60–90 min)
1. **Join Baseboards:** Slide `BASE-L` (`P03`) dovetail tenons cleanly into `BASE-R` (`P04`) mortises on a flat table.
2. **Stage 1 — Install Lower-Layer Towers Only (`Z < 55 mm`, Blue on [jig_assembly_overview.png](../../renders/neon/jig_assembly_overview.png)):** Insert `T05 (R187 @ 690mm)`, `T08 (R200 @ 950mm)`, `T09 (R205 @ 1050mm)`, `T10 (R209 @ 1130mm)`, `T11 (R213 @ 1210mm)`, `T12 (R217 @ 1290mm)`, `T13 (R220 @ 1350mm)`, `T19 (R244 @ 1830mm)`, `T20 (R248 @ 1910mm)` into their keyed sockets (corner key rib enforces unique orientation).
3. Seat the pre-wound 190-helix start (`690 mm`) on `T05`, then manually fold and drop the lower beta strands (`200–220` and `244–248`) into each `+Z` open U-saddle, aligning each station's residue mark directly to the **`1.2 mm` V-notch** on the saddle lip!
4. **Stage 2 — Install Upper-Layer Towers (`Z >= 55 mm`, Orange):** Plug `T01 (R156)`, `T02 (R165)`, `T03 (R174)`, `T04 (R181)`, `T06 (R191)`, `T07 (R196)`, `T14 (R224)`, `T15 (R228)`, `T16 (R232)`, `T17 (R236)`, `T18 (R240)` upward/downward into their keyed sockets (`>= 3.92 mm` clear of every lower strand!).
5. Fold the upper beta strands (`164–169`, `175–184`, `229–237`), the tight `220-Loop` apex (`T14: ARG 224 @ 1430mm`), and both terminal tails (`TRP 153` and `VAL 252`), aligning every residue mark to its saddle V-notch. Because spans between towers are unconstrained, let tight turns bow gently (`~1–2 mm`) to maintain natural `1980 mm` continuous arc length without kinking.

### Step D — Zero-Trap Extraction & Independent Geometry QC (20 min)
1. **Extraction (Zero Force):** Every saddle opens strictly upward (`<= 115°` wrap, zero undercut). Either lift the completed fold straight up (`+Z`) off all 20 cradles, **or** slide individual towers downward out of their baseboard sockets one by one (`T20 → T01`) so even springy stock releases effortlessly. Set all `aid_` jig parts completely aside.
2. **Independent Caliper / Gauge Check (BEFORE Attachments):**
   - Check the 4 `P02` Go/No-Go gauges: `TRP153–VAL252 = 23.4 mm`, `THR187–GLN196 = 65.9 mm`, `ASP190–CYS220 = 72.3 mm`, `CYS205–CYS220 = 152.6 mm`.
   - Spot-check remaining landmarks from [SCIENTIFIC_SPEC.md](SCIENTIFIC_SPEC.md) (`GLU175–HIS184 = 154.6 mm`, `ARG229–VAL237 = 136.4 mm`, `ILE169–CYS220 = 195.9 mm`).
   - Hold side-by-side against the 1:1 visual reference skeleton (`P07`) from XY, XZ, and YZ angles (`orthogonal_views.png`) to confirm handedness and overall fold proportions.

### Step E — Support Removal & Zero-Glue Attachment Installation (30 min)
1. **Support removal:** Gently snap away `tree(auto)` build-plate supports from `F05` (`P10a`, Chain M sialic acid) using flush cutters; inspect all 60 bonds (`2.9 mm` sticks) for integrity.
2. **Terminal Endcaps (`F02`, `F03`):** Push **Blue `N` cap** (`P08a`) onto the `0–10 mm` (`TRP 153`) end and **Red `C` cap** (`P08b`) onto the `1990–2000 mm` (`VAL 252`) end until seated firmly on the 3 internal friction ribs (no glue!).
3. **Trimer Cysteines (`F06`):** Snap two **green** `F04` C-alpha property collars (`P09b`) onto `CYS 205` (`1050 mm`) and `CYS 220` (`1350 mm`) with sockets pointing outward along the monomer-exterior vectors ([orthogonal_views.png](../../renders/neon/orthogonal_views.png)). Press `CYS205` and `CYS220` pegs (`P11`, yellow-marked `SG` tips) firmly into the `3.25 mm` hex sockets.
4. **Sialic Acid Sugar (`F05`):** Snap two flexible **gray PETG** `F04` clips (`P09a`) onto `SER 193` (`810 mm`, 190-helix) and `GLY 228` (`1510 mm`, 220-loop) facing into the binding pocket. Insert the two integral hex mounting struts of `F05` (`P10a`) into the two PETG clip sockets. Verify `F05` clears the gray backbone cleanly on all sides (`~16 mm` clearance) and does not block view of the 190-helix or 220-loop.
5. **Landmark Tags (`F07`):** Snap `190-HELIX` (`P12`) cleanly near `ASP 190`/`GLN 191` and `220-LOOP` (`P12`) near `LYS 222`/`VAL 223` oriented outward for unobstructed reading.
6. **Zero-Rebuild StuySO National Sidechain Slot (`F08–F10`, Pending Student Selection):** Snap additional color-coded `F04` collars + approved sidechain pegs onto the finished backbone without altering the fold.

### Step F — Judge-Handling Stress Test, Legend & Transport
1. **Unsupported Handling Check (`R2 3.Part I.g`):** Pick the model up by any beta strand, rotate 360° in all directions, gently invert it, and set it back down. Confirm zero detached clips/endcaps and zero shape slump.
2. **Envelope Check (`R2 3.Part I.f`):** Verify entire model + additions fits easily inside a `50.0 × 50.0 × 50.0 cm` box (expected ~`25 × 17 × 12 cm`).
3. **Legend (`R2 3.Part I.e`):** Print the final three-column table (`What is displayed?` | `How is it displayed?` | `Why is it displayed?`) landscape on **8.5" × 5.5"** cardstock; verify every physical addition on the model has an exact matching row.
4. **Transport:** Cradle the completed model inside a rigid corrugated/plastic box (`~30 × 25 × 18 cm`) padded with soft foam blocks under the beta-sheet tail and 190-helix (never resting weight on `F05` Chain M!). Keep the printed legend in a flat rigid sleeve inside the box.
