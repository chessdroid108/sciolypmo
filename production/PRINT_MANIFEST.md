# Production Print Manifest — StuySO Wednesday Assembly Package

**Printer Profile:** Bambu Lab P1S, assumed `0.4 mm` nozzle, `Textured PEI Plate`, `0.20mm Standard @BBL X1C`  
**Slicer:** Offline `BambuStudio-02.09.02.62` (all times and gram weights below are **actual measured slicer outputs** from `data/neon/production_slicer_report.json`)  
**Provisional Configuration:** `10.0 mm` OD (`--saddle-clearance 0.40`, `--clip-clearance 0.25`, `--endcap-clearance 0.25`, `--mandrel-springback 0.90`) — **NOT physically confirmed; run [REBUILD.md](REBUILD.md) after Tuesday Tests T1–T6.**

> **Rule Reminder:** Only the hand-folded flexible gray backbone (`F01`, NOT printed) and `model_*` items (`F02–F07` + any student-approved `F08–F10`) are impounded. Never impound `aid_*` construction aids.

---

## Queue A — `PRINT_FIRST/` (Print Sunday & Monday, BEFORE Materials Arrive)

**Total Queue A (7 plates):** **`6.97 hours` (`418.4 min`)**, **`216.35 g`** (`205.68 g` PLA + `9.39 g` PETG; `205.68 g` aids + `10.67 g` model additions). All 7 plates are **100% independent of final backbone diameter**.

| Order | Plate File (`PRINT_FIRST/`) | Material & Color (Fallback) | Supports | Time | Mass | Layers | Qty & Contents |
|---:|---|---|---|---:|---:|---:|---|
| 1 | `A01_fit_coupons_and_bend_gauge_PLA.3mf` | Gray PLA | None | `68.7 min` | `39.86 g` | 75 | `3` PLA fit coupons (`8/10/12 mm × +.15/.35/.55`) + `1` compact bend-radius/springback gauge (`R5–R10` w/ `15°` ticks) |
| 2 | `A02_fit_coupon_clips_PETG.3mf` | Gray PETG | None | `18.3 min` | `9.39 g` | 28 | `1` compact PETG flex snap-clip coupon (`8/10/12 mm × +0/.2/.4`) + `3.25 mm` hex-socket test |
| 3 | `A03_marking_comb_and_landmark_gauges_PLA.3mf` | Gray PLA | None | `64.2 min` | `37.35 g` | 53 | `1` 200 mm 10-aa marking comb + `4` Go/No-Go landmark gauges (`23.4, 65.9, 72.3, 152.6 mm`) |
| 4 | `A04_jig_base_left_PLA.3mf` | Gray PLA | None | `96.0 min` | `55.32 g` | 38 | `1` open-truss jig baseboard Left (`X = -4..116 mm`, dovetail tenons) |
| 5 | `A05_jig_base_right_PLA.3mf` | Gray PLA | None | `110.4 min` | `63.76 g` | 38 | `1` open-truss jig baseboard Right (`X = 116..238 mm`, dovetail mortises) |
| 6 | `A06_model_F05_sialic_acid_chainM_PLA.3mf` | **Green PLA** *(fallback: White PLA + green marker)* | Tree Auto | `56.0 min` | `9.37 g` | 282 | `1` **Model `F05`** Sialic Acid Sugar (full 4-sugar `Chain M`, `57` atoms, `2` integral hex struts) |
| 7 | `A07_model_F06_cysteines_and_peg_PLA.3mf` | **White PLA** *(+ yellow marker on SG domes)* | None | `4.8 min` | `1.30 g` | 28 | `2` **Model `F06`** `CYS 205`/`220` sidechain pegs + `1` universal peg blank (also used for Test T6!) |

---

## Queue B — `PRINT_AFTER_MEASUREMENT/` (Rebuild & Print Tuesday AFTER Tests T1–T6)

**Total Queue B (7 plates, provisional `10.0 mm` OD):** **`3.90 hours` (`233.8 min`)**, **`81.20 g`** (`77.11 g` PLA + `4.09 g` PETG; `66.14 g` aids + `15.06 g` model additions). Zero supports on all 7 plates!

| Order | Plate File (`PRINT_AFTER_MEASUREMENT/`) | Material & Color (Fallback) | Supports | Time | Mass | Layers | Qty & Contents |
|---:|---|---|---|---:|---:|---:|---|
| 8 | `B01_jig_towers_20_OD10mm_PLA.3mf` | Gray PLA | None | `154.6 min` | `55.39 g` | 531 | `20` full-fixture-verified removable open-saddle towers (`T01–T20`) w/ `1.2 mm` CA V-notches |
| 9 | `B02_helix_mandrel_OD10mm_PLA.3mf` | White/Gray PLA | None | `36.5 min` | `10.75 g` | 425 | `1` right-handed `190-Helix` winding mandrel (`THR 187–GLN 196`) |
| 10 | `B03_model_F02_endcap_N_blue_OD10mm_PLA.3mf` | **Blue PLA** | None | `8.2 min` | `2.19 g` | 97 | `1` **Model `F02`** Blue N-terminus endcap (`TRP 153`) |
| 11 | `B04_model_F03_endcap_C_red_OD10mm_PLA.3mf` | **Red PLA** | None | `8.2 min` | `2.19 g` | 97 | `1` **Model `F03`** Red C-terminus endcap (`VAL 252`) |
| 12 | `B05_model_F04_clips_6pack_OD10mm_PETG.3mf` | **Gray PETG** | None | `10.4 min` | `4.09 g` | 28 | `6` **Model `F04`** flexible snap clips (`2` for `F05` sugar tethers + `4` spares) |
| 13 | `B06_model_F04_clips_6pack_OD10mm_PLA.3mf` | **Green PLA** *(fallback: White PLA + green marker)* | None | `9.9 min` | `4.15 g` | 28 | `6` **Model `F04`** C-alpha property collars (`2` green for `CYS 205/220` + `4` spares for `F08–F10`) |
| 14 | `B07_model_F07_landmark_tags_OD10mm_PLA.3mf` | **Black PLA** *(+ white marker/swap on letters)* | None | `6.0 min` | `2.44 g` | 30 | `2` **Model `F07`** embossed clip tags (`190-HELIX`, `220-LOOP`) |

---

## Critical-Path Summary (Wednesday Assembly)

| Scope | Plates | Measured P1S Time | Measured Filament |
|---|---:|---:|---:|
| **Queue A (`PRINT_FIRST/`, Sun–Mon)** | `7` | **`6.97 hr` (`418.4 min`)** | **`216.35 g`** |
| **Queue B (`PRINT_AFTER_MEASUREMENT/`, Tue)** | `7` | **`3.90 hr` (`233.8 min`)** | **`81.20 g`** |
| **Total Critical Path (Queue A + Queue B)** | **`14`** | **`10.87 hr`** | **`297.55 g`** |
| *Of which stays on submitted competition model (`F02–F07`)* | *7 plates* | *`1.73 hr`* | *`25.73 g`* |

---

## `OPTIONAL/` (Skipped by Default for Wednesday Assembly)

| Plate File (`OPTIONAL/`) | Material | Supports | Time | Mass | Notes |
|---|---|---|---:|---:|---|
| `OPT01_ref_skeleton_1to1_NOT_FOR_IMPOUND_PLA.3mf` | White/Gray PLA | Tree Auto | `305.7 min` (`5.10 hr`) | `74.61 g` | **Skipped by default** — replaced by 1:1 calibrated paper templates in `INSPECTION/` |
| `OPT02_model_F05_sialic_acid_SIA4_alt_PLA.3mf` | Green/White PLA | Tree Auto | `19.1 min` | `3.16 g` | Compact alternative showing terminal `SIA 4` monosaccharide only (instead of `A06` 4-sugar Chain M) |

---

## Color Batching & Paint-Marker Fallbacks
- Every plate is **single-color** (zero AMS purge waste; swap spools between plates).
- **Never mix PLA and PETG in one fused print** — flexible gray PETG clips (`A02`, `B05`) print on dedicated plates and mate mechanically with PLA pegs via the standardized `3.25 mm` hex socket.
- **If Green/Yellow PLA delivery is delayed:** Print `A06` (`F05`) and `B06` (`F04` CYS collars) in **White PLA** and coat with a green permanent paint marker; coat `A07` (`F06`) sulfur dome heads with a yellow paint marker; highlight `B07` (`F07`) raised letters with a white paint marker.
- **Pending Student Review (`F08–F10`):** Once students select StuySO National-level interacting sidechains (`4–8` recommended), print additional color-coded `B06`/`B05` collars + pegs (`< 45 min`, `< 15 g`) and snap directly onto the already-folded backbone on Thu/Fri without rebuilding the backbone.
