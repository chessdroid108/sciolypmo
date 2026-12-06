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
| `E01_collars_4pack_hydrophobic_yellow_OD10mm_PLA.3mf` | Yes | **Yellow PLA** *(fallback: White + yellow marker)* | `6.8 min` | `2.80 g` | `4×` hydrophobic C-alpha snap collars (`3.25 mm` hex socket) |
| `E02_collars_4pack_hydrophilic_white_OD10mm_PLA.3mf` | Yes | **White PLA** | `6.8 min` | `2.80 g` | `4×` hydrophilic C-alpha snap collars |
| `E03_collars_4pack_acidic_red_OD10mm_PLA.3mf` | Yes | **Red PLA** | `6.8 min` | `2.80 g` | `4×` acidic C-alpha snap collars |
| `E04_collars_4pack_basic_blue_OD10mm_PLA.3mf` | Yes | **Blue PLA** | `6.8 min` | `2.80 g` | `4×` basic C-alpha snap collars |
| `E05_generic_sidechain_pegs_10pc_PLA.3mf` | **No** | White/Gray PLA *(paint-marker accent optional)* | `12.1 min` | `3.75 g` | `10×` pegs: `2×` short (`10 mm`), `2×` med (`16 mm`), `2×` long (`22 mm`), `2×` hydrophobic hex (`14 mm`), `1×` `+` (`16 mm`), `1×` `−` (`16 mm`) |
| `E06_noncovalent_markers_10pc_PLA.3mf` | **No** | White PLA *(contrast marker accent optional)* | `9.4 min` | `1.93 g` | `10×` one-end markers: `4×` H-bond (`• • •`), `3×` salt-bridge (`◆ ◆ ◆`), `3×` hydrophobic halos |

- **Total Print Burden (All 6 Expansion Plates):** **`48.7 minutes` (`0.81 hr`), `16.88 g` PLA** (`12/12` STLs verified watertight, `0` non-manifold edges).
  - **OD-Independent (`E05–E06`, printable anytime):** `21.5 min`, `5.68 g`.
  - **OD-Dependent Collars (`E01–E04`, print only colors needed after Tuesday OD check):** `27.2 min`, `11.20 g` (`6.8 min / 2.80 g` per color).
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
