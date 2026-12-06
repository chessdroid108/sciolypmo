# Neon Engineering Validation & National-Level Rubric Coverage Report

**Baseline Commit:** `e67abdab93366a37779d0551213b9a30d59b5915`  
**Competition Target:** StuySO — December 12, 2026 (National-level rules, `R2 4.b.iii.(3)`)  
**Machine-Readable Evidence:** [geometry_metrics.json](../../data/neon/geometry_metrics.json) | [jig_design_metrics.json](../../data/neon/jig_design_metrics.json) | [model_additions_metrics.json](../../data/neon/model_additions_metrics.json) | [cad_qa_report.json](../../data/neon/cad_qa_report.json) | [slicer_report.json](../../data/neon/slicer_report.json)

---

## 1. StuySO National-Level Rubric Coverage & Student Review Gap Audit

Per `2027 Div C Rules Manual` (`R2 4.b.iii.(3)`, p. C49), **National-level** pre-built model scoring allocates ~70% to 3D alpha-carbon backbone fidelity (secondary + tertiary accuracy, scale, endcaps, handling) and **~30% to key sidechains and functionally relevant features that explain interactions stabilizing structure and function**.

| Scoring Area (National Rubric) | Current Package Coverage | Status | Student Action Needed Before Dec 12 |
|---|---|---|---|
| **3D Backbone Fold & Scale (~70%)** | `F01` verified `3UBE-edited.pdb` trace (`0.000000 Å` diff), right-handed `190-Helix`, 20-station open-saddle jig (`1.55 mm` RMS piecewise arc-length span mismatch; `0.83 mm` RMS 3D CA radial deviation), `1:1` calibrated paper inspection templates, 12 caliper landmarks | **Covered** | Physically measure backbone stock (`7.5–12.5 mm` OD), fold manually, verify all 12 landmarks |
| **Endcaps & Rule Compliance** | `F02` Blue N-cap (`TRP 153`), `F03` Red C-cap (`VAL 252`), primarily gray backbone, `≤ 50 cm` cube (`~25 × 17 × 12 cm`), unsupported 360° handling, 8.5"×5.5" three-column legend format | **Covered** | Confirm final legend text matches every physical piece on model |
| **Associated Ligand & Quaternary Features** | `F05` Sialic Acid Sugar (`Chain M`, 57 atoms, sponsor Fig. `7-2.jpg`), `F06` Trimer Cysteines (`CYS 205`, `CYS 220`, sponsor Fig. `10-1.jpg` & PDB `SSBOND 5–6`), `F07` `190-HELIX` & `220-LOOP` legible tags | **Covered (Approved)** | Confirm full 4-sugar `Chain M` (`P10a`) vs compact `SIA 4` (`P10b`) |
| **National-Level Interacting Sidechains (`F08–F10`, ~30% rubric weight)** | **Zero-rebuild modular attachment hardware READY** (`F04` snap-on C-alpha collars with `3.25 mm` hex sockets + universal peg blank); specific `F08–F10` residues **strictly withheld pending student selection** | **GAP FLAGGED FOR STUDENT REVIEW** | **High priority for StuySO:** Students should select a concise, high-value set (`4–8` total) of sialic-acid-binding (`F08`), antigenic-drift (`F09`), and/or intra-chain stabilizing sidechain pairs (`F10`, e.g., hydrophobic core / salt bridge) from official study resources by **Dec 9–10**. Our snap-collar architecture installs them onto the finished backbone in `< 30 min` with **zero backbone rebuild**. |

---

## 2. Seven-Axis Numerical Validation Scorecard

| # | Validation Axis | Numerically Verified Result | Pass / Notes |
|---|---|---|---|
| **1** | **Geometric Accuracy & Chirality** | `0.000000 Å` max diff vs `3UBE-edited.pdb` across Chain A (`812` atoms), Chain M (`57` atoms), `HELIX`/`SHEET`, and `SSBOND`. Rigid transform `det(R) = +1.000000`, round-trip `< 1e-12 Å`. All 7 `190-Helix` dihedrals positive (right-handed). | **PASS (Numerical)** |
| **2** | **Continuous Path Length & Arc-Span Registration** | `1980.00 mm` nominal center-to-center length lies between inscribed C¹ fillets (`1853.16 mm` @ `R=8 mm`) and cubic spline (`2053.54 mm`). On the `1980.00 mm` length-matched smooth curve, 3D radial deviation from PDB C-alpha points is **`0.83 mm` RMS / `2.26 mm` max**; anchoring at our **20 V-notched stations** reduces piecewise **arc-length span mismatch** between stations to **`1.55 mm` RMS** (cutting max interior along-arc drift from `7.36 mm` unanchored down to `3.90 mm`, a **47.0%** reduction). *(Note: `1.55 mm` RMS is piecewise arc-length span mismatch, distinct from 3D residue-mark positioning error.)* | **PASS (Numerical)** |
| **3** | **Bend-Radius Requirements** | Tightest 3-point circumradius in entire 100-residue trace is **`13.31 mm`** at `ARG 224` (`97.26°` turn; inner bend radius `8.31 mm` at `10 mm` OD, `7.06 mm` at `12.5 mm` OD). `190-Helix` fitted radius `12.94 mm`, pitch `27.33 mm`. Compact bend-radius/springback gauge (`R5–R10` w/ `15°` ticks) included in Queue A (`A01`). | **UNRESOLVED PHYSICAL CONSTRAINT** (must test candidate stock in T2 for kink/ovalization & springback) |
| **4** | **Continuous Swept & Full-Fixture 3D Clearances** | Swept backbone non-adjacent min gap: **`+11.08 mm` @ 10 mm OD** (`+8.58 mm` @ 12.5 mm OD; near-turn `sep==2`: `+7.29 mm` @ 12.5 mm OD; `1980 mm` curve: `+8.54 mm` @ 12.5 mm OD). **Full-fixture 3D verification using actual exported tower STLs** (peg + collar + `8 mm` shaft + rotated open-U saddle head, [jig_full_fixture_verification.json](../../data/neon/jig_full_fixture_verification.json)): min non-local air gap across all 20 towers is **`+4.50 mm` @ 10.0 mm OD** and **`+3.25 mm` @ 12.5 mm max OD**; min tower-to-tower clearance is **`4.91 mm`** (`T09–T19`). `F05` Chain M atoms clear backbone by **`+15.93 mm` @ 10 mm OD** (`+14.68 mm` @ 12.5 mm OD). | **PASS (Full-Fixture Numerical)** |
| **5** | **Mesh & Topological Validity** | **`47 / 47` (100%) exported STL files PASS** `scripts/neon/qa_and_render_cad.py`: `is_watertight = True`, `is_winding_consistent = True`, `non_manifold_edges = 0`, exact connected shell counts, positive volumes, and `5.4 mm` deep open `3.25 mm` hex socket verified on `F04` clips and PETG coupon. | **PASS (Automated QA)** |
| **6** | **Printability & Offline Slicing (Bambu Studio P1S)** | **`16 / 16` production plates sliced offline** in `BambuStudio-02.09.02.62` (`P1S 0.4 mm`, `Textured PEI Plate`, `PLA` & `PETG`). **Queue A (`PRINT_FIRST/`, Sun–Mon):** `7` plates, **`6.97 hr` (`418.4 min`), `216.35 g`**. **Queue B (`PRINT_AFTER_MEASUREMENT/`, Tue):** `7` plates, **`3.90 hr` (`233.8 min`), `81.20 g`**. **Critical-Path Total:** **`10.87 hr`, `297.55 g`** (`25.73 g` on submitted model; optional 1:1 skeleton `5.10 hr` skipped by default and replaced by 1:1 paper templates). | **PASS (Real Offline Slicer)** |
| **7** | **Extraction Feasibility & Zero-Trap Simulation** | Real `+Z` vertical extraction sweep against all 20 assembled tower STL meshes (`dz = 4..130 mm`) confirms **100% collision-free straight-up `+Z` vertical lift at `10.0 mm` OD (`clear = True`)** and at `9.5 mm` OD (`+5.13 mm` clearance, `clear = True`). At `12.5 mm` max OD, sliding 4 towers (`T01, T07, T09, T15`) straight down through their open baseboard sockets first clears vertical lift cleanly. | **PASS (Full-Fixture Numerical) — Physical Test Pending** |

---

## 3. Explicit Separation: Numerically Validated vs. Pending Physical Tests

**No physical printing, material purchase, or hardware testing has been performed.** Every item below MUST be physically verified once materials arrive (target Dec 8):

1. **Backbone Stock Selection & Rule Compliance (`R2 3.Part I.a`, `R3 Q3`):** Measure candidate stocks (Gear Tie spool, 10 mm foam-coated wire, 9.525 mm silicone-sheathed aluminum armature wire) with calipers to confirm **`7.5–12.5 mm` OD** both straight and bent around `R = 13.3 mm` (`ARG 224`).
2. **Fit-Coupon Calibration (`P01a` PLA & `P01b` PETG):** Physically test all four clearances (`+0.0, +0.2, +0.4, +0.6 mm`) on the chosen backbone stock to lock in (a) smooth drop-in U-saddle fit for `P05` towers, (b) firm non-slip snap retention for `F04`/`F07` clips without damaging foam/silicone, and (c) reliable friction fit for `F02`/`F03` endcaps without adhesive.
3. **Elastic Springback Measurement (`P06` Mandrel):** Wind a scrap length on the `0.90×` springback-compensated `190-Helix` mandrel and measure actual relaxed helix diameter and `187–196` span (`target 65.9 mm`); adjust `--springback-scale` if needed.
4. **Tower Socket & Dovetail Tolerance Check (`P03/P04/P05`):** Verify `0.25 mm` dovetail clearance and `0.20 mm/side` keyed square tower socket slip-fit on the friend's actual P1S (`0.4 mm` nozzle confirmed).
5. **Tree-Support Removal & Fragility Test (`P10a` `F05` Chain M, `P07` Skeleton):** Verify clean tree-support breakaway on `2.9 mm` sticks without snapping sugar rings.
6. **Judge Handling & Rigidity Test (`R2 3.Part I.g`):** After manual folding and mounting `F02–F07` (plus any student-approved `F08–F10`), perform unsupported pickup and 360° rotation test to verify backbone stiffness holds shape and all mechanical clips stay seated.
