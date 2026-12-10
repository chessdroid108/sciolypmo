# Wednesday Assembly, Folding & Inspection Procedure (`ASSEMBLY.md`)

**Target Model:** PDB `3UBE` Chain A, author residues `153–252` (`TRP 153` → `VAL 252`), scale `2 cm / aa` (`200.0 cm` total).  
**Competition Target:** StuySO — Saturday, Dec 12, 2026 (National-level rules, `R2 4.b.iii.(3)`).  
**Student Ownership (`R1 General Rule 4`, `R5`):** Competing students must perform all manual folding, assembly, verification, and legend preparation.

---

## Before You Start — Print Paper Templates & Check Tools

- **Print 1:1 Paper Templates:** Open `INSPECTION/template_1to1_letter_3pages.pdf` (standard US Letter 8.5"×11" landscape; or `template_1to1_tabloid_3pages.pdf` for 11"×17"). Print at **100% / Actual Size** (disable Fit-to-Page!).
- **Verify Paper Scale:** Measure the printed **100 mm horizontal bar** and **50 mm vertical bar** on each page with a ruler/calipers. Must be within **±0.5 mm** or reprint at true 100%.
- **Tools:** Calipers, `≥ 2 m` tape measure, fine-tip black permanent marker, paint markers (green/yellow/white if green/yellow PLA is unavailable), flush cutters, `INSPECTION/marking_table.csv`, `INSPECTION/landmark_checks.csv`, `INSPECTION/ruler_folding_map.png`.
- **Inspect Printed Parts:** Remove any brims; verify `BASE-L` (`A04`) dovetails slide cleanly into `BASE-R` (`A05`) and that a sample tower (`B01`) plugs smoothly into its keyed socket. Gently remove `tree(auto)` supports from `F05` Chain M (`A06`) with flush cutters.

---

## Step 1 — Cut & Mark the 2000 mm Gray Backbone (~15 min)

1. Cut the selected flexible gray stock (`7.5–12.5 mm` OD verified in Test T1) to **`2000.0 mm ± 1.0 mm`** with square ends. Put a small piece of masking tape near the `0 mm` end labeled **`N`**.
2. Using a tape measure from the `N` end, put a tiny reference tick every `200 mm` (`0, 200, 400, …, 2000 mm`).
3. Seat the `0 mm` end flush against the internal stop wall of the `200 mm` marking comb (`A03`). Draw a crisp mark around the rod through each of the 10 slots (`10, 30, 50, …, 190 mm` = residues `153–162`).
4. Advance the comb to the `200 mm` tick and repeat 9 times (`210–1990 mm`) until all **100 residue centers** are marked (`TRP 153` at `10 mm` through `VAL 252` at `1990 mm`).
5. Make every 10th mark (`153, 163, 173, …`) a double tick for fast counting, and circle the **20 jig station ticks** from `INSPECTION/marking_table.csv` (and `INSPECTION/ruler_folding_map.png`).

---

## Step 2 — Pre-Wind the Right-Handed 190-Helix (~10 min)

1. Locate the `190-Helix` span (`THR 187` at **`690 mm`** through `GLN 196` at **`870 mm`**).
2. Hold the `690 mm` mark at the base of the `190-Helix` winding mandrel (`B02`).
3. Wind **right-handed** (following the raised helical guide rib upward for `~2.33` turns to `870 mm`; looking from `187 → 196`, the coil spirals clockwise away from you).
4. Release gently so elastic springback settles, then **unscrew/slide the mandrel straight out** along the helix axis.
5. Check `THR 187 ↔ GLN 196` with the **`H190 65.9`** gauge (`A03`) — target `65.9 ± 5.0 mm`.

---

## Step 3 — Two-Stage Folding on the 20-Station Open-Truss Jig (~60–90 min)

Join `BASE-L` (`A04`) and `BASE-R` (`A05`) flat on the worktable. Each tower's bottom peg has a corner polarity cutout so it plugs into its keyed socket in **only one unique orientation**.

### Stage 1 — Install Lower-Layer Towers Only (`9` Blue Towers on `INSPECTION/jig_assembly_overview.png`)
Plug in ONLY the 9 lower-layer towers (`Z < 55 mm`):
- `T05` (`R187` @ `690 mm`), `T07` (`R198` @ `910 mm`), `T08` (`R200` @ `950 mm`), `T09` (`R205` @ `1050 mm`), `T10` (`R209` @ `1130 mm`), `T11` (`R213` @ `1210 mm`), `T12` (`R217` @ `1290 mm`), `T13` (`R220` @ `1350 mm`), `T19` (`R244` @ `1830 mm`), `T20` (`R248` @ `1910 mm`) *(10 lower towers total — see `INSPECTION/marking_table.csv` for exact Stage-1 list)*.
- Seat the pre-wound 190-helix start (`690 mm`) on `T05` and exit (`910 mm`) on `T07`, then bend and drop the lower beta strands (`200–220` and `244–248`) into their `+Z` open U-saddles, **centering each circled residue mark directly in the `1.2 mm` V-notch** on the saddle lip.

### Stage 2 — Install Upper-Layer Towers (`10` Orange Towers)
Plug in the remaining upper-layer towers (`Z ≥ 55 mm`) into their keyed sockets:
- `T01` (`R156` @ `70 mm`), `T02` (`R165` @ `250 mm`), `T03` (`R174` @ `430 mm`), `T04` (`R181` @ `570 mm`), `T06` (`R191` @ `770 mm`), `T14` (`R223` @ `1410 mm`), `T15` (`R228` @ `1510 mm`), `T16` (`R232` @ `1590 mm`), `T17` (`R236` @ `1670 mm`), `T18` (`R240` @ `1750 mm`).
- Bend and drop the upper beta sheet (`165–181`, `232–236`), the `220-Loop` apex (`T14: VAL 223` @ `1410 mm`, keeping the tight `ARG 224` turn smooth without kinking!), and both terminal tails (`TRP 153` and `VAL 252`) into their saddles, aligning each mark to its saddle V-notch.
- **Bending technique:** Bend smoothly with fingers/thumbs (never pliers) without exceeding the minimum bend radius passed in Test T2; allow `~1–2 mm` gentle outward bow on unconstrained spans between towers so the continuous `1980 mm` stock stays registered to every V-notch.

---

## Step 4 — Zero-Trap Extraction & Independent 1:1 Inspection (~20 min)

1. **Extraction (Verified Numerically at Calibrated `11.8 mm` Bent OD):**
   - All 20 `OD11p8mm` towers (`12.15 mm` saddle bores) clear the assembled backbone (`+2.23 mm` min gap @ `11.8 mm` OD; `+1.88 mm` @ `12.5 mm` max OD; `4.21 mm` min tower-to-tower gap).
   - Because the wider `12.15 mm` saddle heads overhang 5 stations slightly during straight vertical lift at `11.8 mm` OD, **lift the baseboard slightly off the table and slide towers `T01`, `T03`, `T07`, `T09`, and `T15` straight downward out of their open through-sockets first** — then hold the folded model at 3–4 spread points and lift straight up (`+Z`) cleanly with zero snagging.
   - Set **ALL** jig baseboards, towers, mandrel, comb, and gauges completely aside (**NEVER impound construction aids!**).
2. **Independent 1:1 Paper & Caliper Inspection (BEFORE Attachments):**
   - Place the extracted fold directly on Page 1 (**TOP XY**) of `INSPECTION/template_1to1_letter_3pages.pdf`, then compare side-by-side against Page 2 (**XZ**) and Page 3 (**YZ**) to catch any springback.
   - Measure all **12 landmark distances** in `INSPECTION/landmark_checks.csv` with calipers (and quick-check the 4 primary landmarks with `A03` gauges: `NC 23.4`, `H190 65.9`, `PKT 72.3`, `CYS 152.6`). Fine-tune any out-of-tolerance turn by hand before adding clips.
   - Confirm right-handed `190-Helix` chirality (`THR 187 → GLN 196`).

---

## Step 5 — Zero-Glue Attachment Installation (~25 min)

All submitted-model hardware shares one unified **`3.25 mm` hexagonal anti-rotation socket** on `F04` snap collars. Never glue anything to the flexible gray backbone.

| Feature | Parts Used | Exact Backbone Position | Orientation / Color Notes |
|---|---|---|---|
| **F02 N-Cap** | `B03` Blue PLA cap (`P3`) | Slide over `0–10 mm` (`TRP 153`) end | `12.20 mm` main bore / `11.50 mm` gentle grip ribs + anti-peel flare. If cut end is near `11.3 mm`, add one half-turn of gray silicone tape on the last `15 mm` for snug zero-glue hold. |
| **F03 C-Cap** | `B04` Red PLA cap (`P3`) | Slide over `1990–2000 mm` (`VAL 252`) end | Same gentle grip-rib fit as `F02` (zero adhesive). |
| **F06 Trimer Cysteines** | `2×` green **PETG** `B06` collars (`P4`) + `A07` `CYS205`/`CYS220` pegs (`P3`) | `CYS 205` (`1050 mm`) & `CYS 220` (`1350 mm`) | Green PETG collar *(or Gray PETG + green paint marker — PETG required for anti-rotation grip on silicone tape)*; yellow marker on domed `SG` sulfur heads; point pegs outward along monomer exterior. |
| **F05 Sialic Acid Sugar** | `2×` gray **PETG** `B05` clips (`P4`) + `A06` Chain M (`P2`) | `SER 193` (`810 mm`, 190-helix) & `GLY 228` (`1510 mm`, 220-loop) | Green PLA (or white + green marker). Engage both hex struts into loose chamfered PETG clips first (`10.80 mm` primary, or `10.50 mm` tight backup on thin tape spots; trim `~1 mm` off strut tips if desired for `11.8 mm` seating), snap `SER 193` clip onto helix, swing sugar into pocket, then snap `GLY 228` clip onto loop. Confirm `~15 mm` clear gap around backbone. |
| **F07 Landmark Tags** | `B07` **PETG** tags (`P4`) | `190-HELIX` near `190–191` (`750–770 mm`); `220-LOOP` near `222–223` (`1390–1410 mm`) | Black PETG *(or Gray PETG + black/white paint marker on raised `0.8 mm` letters — PETG prevents tag spin during judge handling)*; angle outward for clean readability. |
| **F08–F10 (Pending Student Review)** | Additional color-coded **PETG** `E01–E04` collars (`O3`) + student-approved pegs (`O2`) | Approved C-alpha marks | **Zero-rebuild upgrade:** snap directly onto already-folded backbone on Thu/Fri once students select StuySO National-level interacting sidechains (`4–8` recommended). |

---

## Step 6 — Final Pre-Impound Competition Checklist (Thu–Fri)

- [ ] **No construction aids:** Zero `aid_` parts anywhere near the model or impound box.
- [ ] **Backbone compliance (`R2 3.Part I.a`, `R3 Q3`):** Continuous hand-folded primarily gray flexible rod, verified `7.5–12.5 mm` OD everywhere including tightest bends (`ARG 224`).
- [ ] **Endcaps (`R3 Q4`):** Blue at `TRP 153` (N-term), Red at `VAL 252` (C-term).
- [ ] **Property colors (`R2 3.Part I.d`):** Every displayed sidechain has its chemical-property color collar at its C-alpha mark (yellow hydrophobic, white hydrophilic, red acidic, blue basic, green cysteine).
- [ ] **Judge handling (`R2 3.Part I.g`):** Lift model unsupported by any beta strand, rotate 360° in all axes, invert gently — zero shedding clips, zero slump.
- [ ] **Envelope (`R2 3.Part I.f`):** Fits cleanly inside `50.0 × 50.0 × 50.0 cm` (actual ~`25 × 17 × 12 cm`).
- [ ] **Legend (`R2 3.Part I.e`):** Printed landscape on **`8.5" × 5.5"`** cardstock, three columns headed `What is displayed?`, `How is it displayed?`, `Why is it displayed?`, matching every physical piece 1-to-1.
- [ ] **Transport:** Pack in a rigid `~30 × 25 × 18 cm` box padded with soft foam under the beta-sheet tail and 190-helix (keep weight off `F05` Chain M); store legend flat in a protective sleeve.
