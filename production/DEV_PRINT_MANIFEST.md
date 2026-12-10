# Dev's Consolidated P1S + AMS 2 Pro Print Manifest (`OD 11.8 mm` Calibrated)

**Printer & Build Plate:** Bambu Lab P1S (`0.4 mm` nozzle, `Textured PEI Plate`, `0.20mm Standard @BBL X1C`) + **AMS 2 Pro**  
**Slicer Validation:** Every plate below was round-trip sliced and validated offline in `BambuStudio-02.09.02.62` (`data/neon/dev_consolidated_slicer_report.json`) with zero gantry collisions (`by object`), verified bed temperatures (`55 °C` PLA / `70 °C` PETG), preserved descriptive plate names, and per-object `Tree(auto)` supports only where required.  
**Excluded (Already Printed — Preserved Intact in `PRINT_FIRST/`):** `A01` (PLA coupons + bend gauge), `A02` (PETG clip coupon), `A03` (marking comb + landmark gauges), `A04` (`BASE-L`), `A05` (`BASE-R`).

> **Quick Start for Dev:**
> 1. Open **`DEV_CONSOLIDATED_REQUIRED_P1S_AMS.3mf`** in Bambu Studio (all 4 remaining **REQUIRED** plates are pre-arranged, named, and configured — no manual STL import or arranging needed).
> 2. *(Strongly recommended 10-min pre-check before printing Required Plate 4)*: Open **`DEV_OPTIONAL_ADDONS_P1S_AMS.3mf`** and print **`O1`** (`9.8 min`, `4.88 g` Gray PETG) to verify the chamfered `10.4–11.3 mm` clip bores on your taped backbone with zero scratching.
> 3. Map each plate's filament slots to your loaded AMS 2 Pro spools in the Print Plate dialog, slice, and print!

---

## 1. Physical Material Calibration Summary (Actual Bore Math vs. Nominal Labels)

| Physical Test Item | Measured Result | Actual CAD Bore Math | Rebuilt Production Parameter |
|---|---|---|---|
| **Backbone Stock** | Aluminum armature wire inside `10 mm` silicone tubing + gray self-fusing silicone tape | Straight **`11.3–11.9 mm`**, bent **`~11.8 mm`** (passes `R2 3.Part I.a` `7.5–12.5 mm` with `0.7 mm` headroom) | `--backbone-od 11.8` (`OD11p8mm`) |
| **Springback** | **Negligible** | Target `190-Helix` centerline radius `12.94 mm`; `r_core = 12.94 × 0.98 - 5.90 = 6.78 mm` | `--mandrel-springback 0.98` |
| **Jig U-Saddles (`B01`)** | Preferred: smallest `D12` coupon (`D12 +0.15 mm`) | `12.0 + 0.15 = 12.15 mm` actual bore (`+0.25..+0.85 mm` clearance over `11.3–11.9 mm` tube) | `--saddle-clearance 0.35` → **`12.15 mm` exact bore** |
| **Snap Clips (`B05–B07`, `E01–E04`)** | `D10 +0.40 mm` PETG held when shaken (forceful, slight tape scratch); `D12 +0.00 mm` PETG rotated; **all PLA clips rotated** | `D10 +0.40 = 10.40 mm` bore (`-0.9..-1.5 mm` interference, sharp 90° jaws); `D12 +0.00 = 12.00 mm` bore (loose). **All snap clips switched PLA → PETG** with flared anti-scratch lead-in jaws | `--clip-clearance -1.00` → **`10.80 mm` primary PETG bore** (`-0.5..-1.1 mm` compression) + **`2×` `10.50 mm` tight backups** on `B05` |
| **Terminal Endcaps (`B03`, `B04`)** | Closed PLA sleeve **not directly coupon-tested** | Main bore `12.20 mm` (clears `11.9 mm` max tape) + gentle `0.35 mm` internal grip ribs (`11.50 mm` inscribed tip dia) + `1.8 mm` anti-peel entry cone | `--endcap-clearance 0.40` |

### Flagged Mechanical Fit Issues & Mitigations
1. **Untested `10.40–12.00 mm` PETG Clip Bore Window:** Queue A `A02` stepped directly from `10.40 mm` (`D10 +0.40`) to `12.00 mm` (`D12 +0.00`), leaving no physical test point between them. **`10.80 mm`** maintains `0.50–1.10 mm` compression across the entire `11.3–11.9 mm` tape range while reducing peak interference by 27% and adding flared anti-scratch jaws. **Action:** Print optional pre-check plate **`O1`** (`9.8 min`, `4.88 g` Gray PETG, bores `10.4 / 10.7 / 11.0 / 11.3 mm`) first if you want physical confirmation before `P4`; `P4` also includes `2×` tighter `10.50 mm` backup clips right alongside the `6×` `10.80 mm` clips.
2. **PLA Snap-Clip Rotation Failure:** Physical testing confirmed PLA snap clips do not retain grip on smooth silicone tape. **All required snap-on parts (`B05` `F04` clips, `B06` `F06` CYS collars, `B07` `F07` landmark tags) and optional `E01–E04` collars have been migrated to PETG.** If you only have **Gray PETG** on hand, map all PETG slots on `P4` (and `O3`) to your single Gray PETG spool in Bambu Studio (zero swaps!) and color-code the outer rims with permanent paint markers.
3. **Untested Closed-Sleeve Endcaps (`F02` Blue, `F03` Red):** Endcaps were redesigned with a `12.20 mm` main bore, gentler `0.35 mm` ribs (`11.50 mm` tip-to-tip), and a `1.8 mm` flared mouth so they won't peel silicone tape. If either cut end (`0–10 mm` / `1990–2000 mm`) is near `11.3 mm` and feels slightly loose, wrap one neat half-turn of gray self-fusing silicone tape on the terminal `15 mm` to dial in a snug friction fit (no glue).
4. **Untested Test T6 (`3.25 mm` Hex Socket ↔ `3.0 mm` Peg Fit):** Because `A07` was not among the 5 already-printed construction plates, verify `A07b` universal peg blank inside `A02`'s left-spine hex socket as soon as `P3` finishes. *(If slightly loose, a tiny drop of CA glue strictly inside the hex socket — never on the backbone — is acceptable.)*
5. **11.8 mm Extraction Sequence on Already-Printed Baseboards (`A04` + `A05`):** All 20 `OD11p8mm` towers pass full-fixture 3D clearance (`+2.23 mm` min gap @ `11.8 mm` OD; `+1.88 mm` @ `12.5 mm` max OD; `4.21 mm` min tower-to-tower gap). Because the wider `12.15 mm` saddle heads slightly overhang `5` stations during straight vertical lift, **slide towers `T01, T03, T07, T09, T15` straight downward out of their open baseboard through-sockets first**, then lift the folded model straight up (`+Z`) cleanly.
6. **Upper Diameter Margin (`11.8–11.9 mm` vs `12.5 mm` Rule Limit) & `F05` Strut Seating:** Avoid thick double-tape overlaps at tight bends (`ARG 224`, `190-Helix`) and caliper-check apex OD `≤ 12.5 mm` after folding. Because `11.8 mm` puts the PETG clip socket floor `~0.9 mm` further outward than `10.0 mm`, `F05` Chain M struts seat cleanly with ~`1 mm` extra reach (optionally trim `1 mm` off the strut tips with flush cutters if desired).

---

## 2. REQUIRED Consolidated Project — `DEV_CONSOLIDATED_REQUIRED_P1S_AMS.3mf`

**Total Remaining Required Prints (4 Plates — Reduced from 9 Separate Plates):**  
**`4.90 hours` (`294.0 min`) | `95.27 g` total (`84.69 g` PLA + `10.58 g` PETG)**

| Print Order | Plate Label in `.3mf` | Mode & Bed | Supports | Time | Mass | Layers | Components & AMS Slot / Color (Fallback) |
|---:|---|---|---|---:|---:|---:|---|
| **1** | `P1 REQUIRED - B01+B02 Towers (20x) + Helix Mandrel (OD11p8mm) - Gray PLA` | By Layer (`55 °C`) | None | `183.1 min` (`3h 03m`) | `68.05 g` PLA | 520 | **Slot 1 Gray PLA:** `B01` `20×` removable towers (`T01–T20`, `12.15 mm` bore) + `B02` `190-Helix` mandrel (`0.98` springback). *(Construction aids — any PLA color OK, NEVER impound!)* |
| **2** | `P2 REQUIRED - A06 F05 Sialic Acid Chain M - Green PLA (Tree Supports)` | By Layer (`55 °C`) | **Tree (Auto)** | `56.9 min` | `9.81 g` PLA | 282 | **Slot 2 Green PLA:** `A06` **Model `F05`** full 4-sugar Sialic Acid (`Chain M`, `57` atoms). *(Fallback: White PLA + green permanent paint marker)* |
| **3** | `P3 REQUIRED - A07 F06 Pegs (White) + B03 N-Cap (Blue) + B04 C-Cap (Red) - PLA` | **By Object** (`55 °C`) | None | `24.0 min` | `6.83 g` PLA | 97 | **Slot 3 White PLA:** `A07` **Model `F06`** `CYS 205/220` pegs + universal peg blank *(+ yellow marker on SG domes)*; **Slot 4 Blue PLA:** `B03` **Model `F02`** N-Cap (`TRP 153`); **Slot 5 Red PLA:** `B04` **Model `F03`** C-Cap (`VAL 252`). *(Only 2 AMS swaps!)* |
| **4** *(run `O1` first if verifying bore!)* | `P4 REQUIRED - B05 Clips (Gray) + B06 CYS Collars (Green) + B07 Tags (Black) - PETG` | **By Object** (`70 °C`) | None | `30.0 min` | `10.58 g` PETG | 30 | **Slot 6 Gray PETG:** `B05` `8×` chamfered `F04` clips (`6×` `10.80 mm` + `2×` `10.50 mm` tight backups); **Slot 7 Green PETG:** `B06` `4×` `10.80 mm` `F06` CYS collars; **Slot 8 Black PETG:** `B07` `2×` `10.80 mm` `F07` landmark tags (`190-HELIX`, `220-LOOP`). *(Single-PETG fallback: map Slots 6–8 all to Gray PETG → 0 swaps, then paint-marker accent CYS collars green & tags black/white!)* |

### Recommended AMS 2 Pro Loading Plan (4 Physical Slots)
- **Pass 1 (PLA — Plates P1, P2, P3):** Load **A1 Gray PLA**, **A2 Green PLA** *(or White)*, **A3 Blue PLA**, **A4 Red PLA**. Print **P1** (unattended ~3h) → **P2** (~57m) → swap A1 Gray → **White PLA** (if A2 was Green) and print **P3** (~24m).
- **Pass 2 (PETG — Optional O1 + Required P4):** Load **Gray PETG** (plus Green/Black PETG if available; otherwise map all PETG slots to Gray PETG). Print **`O1`** (`9.8 min` bore check) → confirm smooth anti-scratch grip → print **`P4`** (`30.0 min`).

---

## 3. OPTIONAL Project — `DEV_OPTIONAL_ADDONS_P1S_AMS.3mf` (Clearly Separated — Not Required for Wednesday Base Assembly)

**Total Optional Add-Ons (4 Plates, Print Only What You Need):**  
**`1.41 hours` (`84.4 min`) | `25.48 g` total (`8.99 g` PLA + `16.49 g` PETG)**

| Plate | Plate Label in `.3mf` | Mode & Bed | Supports | Time | Mass | When to Print |
|---:|---|---|---|---:|---:|---|
| **O1** | `O1 OPTIONAL PRE-CHECK - C01 PETG Clip Fit Strip (10.4-11.3mm) - Gray PETG` | By Layer (`70 °C`) | None | `9.8 min` | `4.88 g` PETG | **Strongly recommended before Required P4** to physically verify the untested `10.4 / 10.7 / 11.0 / 11.3 mm` chamfered PETG bores on your wrapped rod. |
| **O2** | `O2 OPTIONAL NATIONAL - E05 Sidechain Pegs (10x) + E06 Markers (10x) - White PLA` | By Layer (`55 °C`) | None | `20.9 min` | `5.68 g` PLA | Print Thu/Fri if students approve National-level sidechain additions (`F08–F10`) in `NATIONAL_EXPANSION/student_additions_inventory.csv`. |
| **O3** | `O3 OPTIONAL NATIONAL - E01-E04 Property Collars (Y-W-R-B, OD11p8mm) - PETG` | **By Object** (`70 °C`) | None | `34.0 min` | `11.61 g` PETG | `4×` Yellow + `4×` White + `4×` Red + `4×` Blue chamfered `10.80 mm` PETG collars (or map all 4 to Gray/White PETG + paint markers). Print only if adding `F08–F10`. |
| **O4** | `O4 OPTIONAL ALT - OPT02 F05 Compact SIA4 Only - Green PLA (Tree Supports)` | By Layer (`55 °C`) | **Tree (Auto)** | `19.7 min` | `3.31 g` PLA | Skip if printing full 4-sugar Chain M (`P2`); compact backup alternative only. |

*(Note: `OPTIONAL/OPT01_ref_skeleton_1to1_NOT_FOR_IMPOUND_PLA.3mf` (`5.10 hr`, `74.61 g`) remains standalone and skipped by default — use the 1:1 calibrated paper inspection templates in `INSPECTION/`.)*

---

## 4. Total Filament Requirement Summary (Remaining Required Prints)

| Filament | Required (`DEV_CONSOLIDATED_REQUIRED_P1S_AMS.3mf`) | Optional Pre-Check (`O1`) | Optional National (`O2+O3`) |
|---|---:|---:|---:|
| **PLA Basic** (Gray `68.05 g`, Green/White `9.81 g`, White/Blue/Red `6.83 g`) | **`84.69 g`** | `0.00 g` | `5.68 g` |
| **PETG HF** (Gray / Green / Black — or all Gray + paint markers) | **`10.58 g`** | `4.88 g` | `11.61 g` |
| **Total** | **`95.27 g`** (`4.90 hr`) | **`4.88 g`** (`9.8 min`) | **`17.29 g`** (`54.9 min`) |
