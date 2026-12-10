# National-Level Educational Display Expansion (`NATIONAL_EXPANSION/`)

**Scope:** Optional, generic, zero-rebuild attachment hardware for StuySO (Dec 12, 2026 — National-level rules, `R2 4.b.iii.(3)`).  
**Critical-Path Isolation:** Completely separate from Queue A (`PRINT_FIRST/`) and Queue B (`PRINT_AFTER_MEASUREMENT/`). **Zero backbone or folding-jig changes; zero delay to Wednesday assembly.**  
**Compatibility:** Reuses the exact `F04` snap collar (`3.25 mm` hexagonal anti-rotation socket) + `3.0 mm` hex peg root + `3.8 mm` peg neck interface from the primary Neon production package.

> **Scientific Scope Boundary:** All pieces in this folder are **generic** educational display hardware. Residue-specific biological selections (`F08` sialic-acid-binding sidechains, `F09` antigenic-drift sites, `F10` folding-chemistry pairs) remain **strictly pending student review** in [student_additions_inventory.csv](student_additions_inventory.csv).

---

## 1. Visual Grammar Separation (Unambiguous Judging Clarity)

| Visual Layer | Physical Form & Color Rule | Why It Cannot Be Confused |
|---|---|---|
| **Backbone (`F01`)** | Hand-folded primarily **gray** flexible rod (`7.5–12.5 mm` OD) | Unadorned gray base; NOT 3D-printed |
| **C-Alpha Chemical Property (`E01–E04`, `B06`)** | Narrow `5.5 mm` snap collar directly on the C-alpha mark: **Yellow** hydrophobic, **White** hydrophilic, **Red** acidic, **Blue** basic, **Green** cysteine (`R2 3.Part I.d`) | Only element seated directly on the backbone C-alpha |
| **Sidechain Representation (`E05`, `A07`)** | Solid `3.8 mm` horizontal stem with `3.0 mm` hex root: plain domed pegs (`10/16/22 mm`), hexagonal disk head (hydrophobic packing), raised `+` / `−` heads (electrostatic) | Solid continuous stick + shaped head; neutral/element colored |
| **Noncovalent Interaction Markers (`E06`)** | **Single-end open snap-hook** clipping lightly onto a `3.8 mm` peg neck (cantilevered pointer — NEVER attached at both ends!): **3 discrete round dots (`• • •`)** = hydrogen bond; **3 sharp diamonds (`◆ ◆ ◆`)** = electrostatic / salt bridge; **3-lobe scalloped halo** = hydrophobic packing | Segmented dotted/diamond/halo shape cannot look like a solid covalent bond; **one-end attachment guarantees zero structural bridging or load transfer** |

---

## 2. Compact Expansion Print Batches (Real Bambu Studio P1S Slicer Outputs)

All 6 plates sliced offline in `BambuStudio-02.09.02.62` (`Bambu Lab P1S 0.4 nozzle`, `Textured PEI Plate`, `0.20mm Standard`, **ZERO supports on all 6 plates**; exact data in `data/neon/national_expansion_slicer_report.json`).

| Plate File (`NATIONAL_EXPANSION/`) | OD-Dep? | Material & Color (Fallback) | Measured Time | Measured Mass | Qty & Contents |
|---|---|---|---:|---:|---|
| `E01_collars_4pack_hydrophobic_yellow_OD11p8mm_PETG.3mf` | Yes | **Yellow PETG** *(fallback: Gray/White PETG + yellow marker)* | `7.9 min` | `2.75 g` | `4×` hydrophobic chamfered PETG C-alpha snap collars (`10.80 mm` bore, `3.25 mm` hex socket) |
| `E02_collars_4pack_hydrophilic_white_OD11p8mm_PETG.3mf` | Yes | **White PETG** *(fallback: Gray PETG + white marker)* | `7.9 min` | `2.75 g` | `4×` hydrophilic chamfered PETG C-alpha snap collars (`10.80 mm` bore) |
| `E03_collars_4pack_acidic_red_OD11p8mm_PETG.3mf` | Yes | **Red PETG** *(fallback: Gray PETG + red marker)* | `7.9 min` | `2.75 g` | `4×` acidic chamfered PETG C-alpha snap collars (`10.80 mm` bore) |
| `E04_collars_4pack_basic_blue_OD11p8mm_PETG.3mf` | Yes | **Blue PETG** *(fallback: Gray PETG + blue marker)* | `7.9 min` | `2.75 g` | `4×` basic chamfered PETG C-alpha snap collars (`10.80 mm` bore) |
| `E05_generic_sidechain_pegs_10pc_PLA.3mf` | **No** | White/Gray PLA *(paint-marker accent optional)* | `12.1 min` | `3.75 g` | `10×` pegs: `2×` short (`10 mm`), `2×` med (`16 mm`), `2×` long (`22 mm`), `2×` hydrophobic hex (`14 mm`), `1×` `+` (`16 mm`), `1×` `−` (`16 mm`) |
| `E06_noncovalent_markers_10pc_PLA.3mf` | **No** | White PLA *(contrast marker accent optional)* | `9.4 min` | `1.93 g` | `10×` one-end markers: `4×` H-bond (`• • •`), `3×` salt-bridge (`◆ ◆ ◆`), `3×` hydrophobic halos |

- **Total Print Burden (All 6 Individual Expansion Plates, Calibrated `OD 11.8 mm`):** **`53.1 minutes` (`0.89 hr`), `16.68 g`** (`5.68 g` PLA + `11.00 g` PETG; `12/12` STLs verified watertight, `0` non-manifold edges). *(Consolidated onto 2 plates `O2` + `O3` inside [../DEV_OPTIONAL_ADDONS_P1S_AMS.3mf](../DEV_OPTIONAL_ADDONS_P1S_AMS.3mf): `54.9 min`, `17.29 g` including AMS swap flush.)*
  - **OD-Independent (`E05–E06`, printable anytime):** `21.5 min`, `5.68 g` PLA.
  - **OD-Dependent Collars (`E01–E04`, switched from PLA → PETG after physical PLA rotation test):** `31.6 min`, `11.00 g` PETG (`7.9 min / 2.75 g` per color).
- **Tuesday OD Rebuild (Optional):** Pass `--include-expansion` to `scripts/neon/rebuild_for_material.py` to rebuild `E01–E04` collars alongside Queue B for the measured diameter.

---

## 3. Student-Reviewed Additions Inventory & Legend Workflow

1. **Edit Inventory:** Open [student_additions_inventory.csv](student_additions_inventory.csv) in Excel/Sheets/text editor. For each student-approved National-level feature (`F08`, `F09`, `F10`), change `PENDING_STUDENT_REVIEW` → `APPROVED` and fill in `residue_or_pair`, `source_citation`, `property_color`, `physical_representation`, `legend_what`, `legend_how`, `legend_why`.
2. **Generate Final `8.5" × 5.5"` Legend PDF:**
   ```bash
   # Preview with pending slots visible:
   uv run python scripts/neon/render_legend.py

   # Final tournament-ready 8.5" x 5.5" half-letter cardstock print (APPROVED rows only):
   uv run python scripts/neon/render_legend.py --approved-only
   ```
   Outputs [legend_half_letter_8p5x5p5.pdf](legend_half_letter_8p5x5p5.pdf) (verified `8.50 × 5.50 in` landscape with exact headings `What is displayed?`, `How is it displayed?`, `Why is it displayed?`) and [LEGEND_TEMPLATE.md](LEGEND_TEMPLATE.md).
3. **Visual Hardware Reference:** [national_expansion_gallery.png](national_expansion_gallery.png)
