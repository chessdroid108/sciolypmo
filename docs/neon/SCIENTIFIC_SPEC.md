# 2027 Science Olympiad Protein Modeling C — Educational Display & Geometric Reference Specification
**Target Structure:** PDB `3UBE`, Chain `A`, Author-Numbered Residues `153–252` (2009 H1N1 Influenza Hemagglutinin, 100 residues)  **Status:** Geometric reference & source-grounded specification **COMPLETE**; residue-specific printed display additions **HELD PENDING USER APPROVAL GATE**.  **Author / Owner:** Neon (`neon/scientific-plan-and-cad`)  
> **Scope Boundary:** This document is strictly a geometric reproduction and educational display specification grounded in the 2027 Division C rules, official clarifications, public PDB `3UBE.cif`, official JUDE `3UBE-edited.pdb`, and 3D Molecular Designs sponsor teaching pages (Modules 1–3). No independent biological-function research, mutation analysis, or literature mining was performed.
---
## 1. Structure Verification & Official Modified File Audit
- **Assigned Chain & Range:** Chain `A`, author-numbered residues **`153` (`TRP`, W)** through **`252` (`VAL`, V)** (`100` contiguous residues, `0` insertion codes, `0` missing C-alpha atoms, `0` alternate conformations).
- **Sequential (`label_seq_id`) vs. Author Numbering Warning (Official Clarification R3 Q5):** In `3UBE.cif`, `TRP 153` corresponds to `label_seq_id = 156` (so sequential index 153 is `LEU 150`). Always select by **author residue number `153–252`** (matching JUDE/Jmol).
- **Official JUDE `3UBE-edited.pdb` vs. Public `3UBE.cif` Comparison:**
  - `3UBE-edited.pdb` (loaded by `https://custom.3dmoleculardesigns.com/scienceolympiad/soJude/prebuild.html`) deletes the second crystallographic trimer (chains G–L and ligands P–R), keeping one complete trimer (chains A–F) and ligands M–O.
  - Across all **100 residues (812 heavy atoms)** of Chain A `153–252` and all **57 atoms** of bound oligosaccharide Chain M (`GAL1–NAG2–GAL3–SIA4`), the maximum coordinate difference between `3UBE-edited.pdb` and public `3UBE.cif` is **`0.000000 Å`**, with identical residue names and identical deposited `HELIX`/`SHEET` records.
  - Therefore, public `data/neon/raw/3UBE.cif` is mathematically identical to the official judging file on the assigned model domain.
---
## 2. Shared Physical Coordinate System (Millimeters)
Machine-readable specification: [coordinate_transform.json](file:///Users/thefermentedone/sciolypmo/data/neon/coordinate_transform.json)
- **Nominal Scale:** `s = 20.0 mm / 3.8 Å = 5.263157894737 mm/Å`.
- **Handedness & Rigidity:** Strictly **right-handed** proper rotation (`det(R) = +1.000000000000`, `||R^T R - I||_F < 1e-15`, inverse round-trip max error `< 1e-12 Å`).
- **Axis Convention (PCA-aligned to match official sponsor views `6-3.jpg`, `7-2.jpg`, `9.jpg`):**
  - `+X`: 1st principal axis of `CA(153–252)`, directed toward `ASP 190` (190-helix / sialic acid binding pocket).
  - `+Y`: 2nd principal axis of `CA(153–252)`, directed toward `CYS 220` (220-loop apex).
  - `+Z`: `X × Y` (right-handed normal).
  - **Origin `(0, 0, 0) mm`:** Minimum corner of the 100-point physical C-alpha bounding box.
- **Reversible Transform Equations:**
  ```text
  p_mm    = (20.0 / 3.8) * (R @ p_pdb_A) + b_mm
  p_pdb_A = (3.8 / 20.0) * (R.T @ (p_mm - b_mm))
  R = [
    [-0.4349383132, +0.0340678897, -0.8998155603],
    [-0.7411305268, -0.5810952163, +0.3362348761],
    [-0.5114237050, +0.8131222101, +0.2779893262],
  ]
  b_mm = [+177.123495, +191.201688, +194.913982] mm
  ```
- **Chirality Verification (190-Helix `THR 187–GLN 196`):** All seven consecutive `CA–CA–CA–CA` signed dihedral angles are strictly positive in both PDB Å and physical mm (`[57.28, 46.86, 55.69, 39.5, 54.49, 32.71, 10.4]` deg), proving **right-handed alpha-helix** preservation.
---
## 3. Physical Envelope, Continuous Material Drift & Folding Geometry
| Geometric Quantity | Value | Engineering / Rule Implication |
|---|---|---|
| C-alpha centerline bounding box (`X × Y × Z`) | `229.61 × 151.41 × 99.36 mm` | Compact fold; fits easily inside 500 mm competition cube |
| Envelope with max 12.5 mm backbone OD | `242.11 × 163.91 × 111.86 mm` | > 257 mm clearance on all axes vs 500 mm limit (`R2 3.Part I.f`) |
| Envelope incl. Chain M oligosaccharide (57 atoms) | `248.23 × 151.41 × 113.48 mm` | Still < 50% of 500 mm limit on every axis |
| Consecutive `CA–CA` step length (99 segments) | `19.848 – 20.165 mm` (mean `19.987 ± 0.064 mm`) | `3.7712 – 3.8313 Å` (mean `3.7976 Å` vs nominal `3.8000 Å`) |
| Total polygonal `CA` chord length (153→252) | `1978.747 mm` vs `1980.000 mm` nominal | Cumulative chord difference is only **`-1.253 mm`** (`0.063%`) |
| Linear stock length & center marks | `2000.0 mm` total; `CA` centers at `10, 30, …, 1990 mm` | `10.0 mm` end allowances at both N- and C-termini for blue/red endcaps |
| Closest non-adjacent `CA` approach (`|i-j| >= 3`) | `21.17 mm` (`GLN192–GLN196`) | **`>= 11.17 mm`** air gap at 10 mm OD (`>= 8.67 mm` at 12.5 mm OD): zero backbone collision |
| Tightest local turn (3-point circumradius) | `13.31 mm` at `ARG224` (`97.3°`) | At 10 mm OD (`r = 5 mm`), inner bend radius is `8.31 mm` (`0.83×OD`): tight but foldable; check silicone ovalization |

### Continuous Rod Arc-Length vs. Discrete Polygonal Chord Note
While the discrete polygonal `CA–CA` chord sum (`1978.75 mm`) matches the 20 mm linear grid (`1980.00 mm`) to within `1.25 mm`, a real `8–12 mm` OD flexible rod cannot form mathematically sharp vertices — every bend has a finite fillet radius `R_bend`, which slightly **shortens** the continuous centerline path relative to the circumscribed polygon by `ΔL ≈ 2·R_bend·(tan(θ/2) - θ/2)` per corner (or keeps the 20 mm marks aligned to the curved path when folded *along* the jig centerline). Consequently:
1. Mark all 100 residue centers (`10, 30, …, 1990 mm`) on the straight stock **before** folding.
2. Fold to match the 3D landmark distances and open-cradle stations rather than forcing sharp kinks.
3. Allow `±2 mm` local slack absorption in the loops (especially the 220-loop and terminal loops) during manual tuning.

### Deposited Secondary-Structure Inventory (3UBE Chain A, 153–252)
Counts from official `HELIX`/`SHEET` records (`3UBE-edited.pdb` & `3UBE.cif`, identical): **10** Alpha-Helix (`H`), **42** Beta-Strand (`E`), **48** Loop/Coil (`C`).

| Element | Type | Author Range | Length (aa) | Stock Mark Span (mm) | Notes |
|---|---|---|---|---|---|
| `E` | Beta Strand | `153–153` | 1 | `10–10` | N-terminal residue `TRP 153` (C-end of Sheet G strand 151–153) |
| `C` | Loop / Coil | `154–163` | 10 | `30–210` |  |
| `E` | Beta Strand | `164–169` | 6 | `230–330` |  |
| `C` | Loop / Coil | `170–174` | 5 | `350–430` |  |
| `E` | Beta Strand | `175–184` | 10 | `450–630` |  |
| `C` | Loop / Coil | `185–186` | 2 | `650–670` |  |
| `H` | Alpha Helix (right-handed) | `187–196` | 10 | `690–870` | **190-Helix** (labeled in sponsor Fig. 9.jpg) |
| `C` | Loop / Coil | `197–201` | 5 | `890–970` |  |
| `E` | Beta Strand | `202–205` | 4 | `990–1050` | Ends at **CYS 205** (trimer disulfide, Fig. 10-1.jpg) |
| `C` | Loop / Coil | `206–209` | 4 | `1070–1130` |  |
| `E` | Beta Strand | `210–213` | 4 | `1150–1210` |  |
| `C` | Loop / Coil | `214–228` | 15 | `1230–1510` | Contains **220-Loop** (Fig. 9.jpg), **CYS 220** (Fig. 10-1.jpg), tightest turn ARG 224 |
| `E` | Beta Strand | `229–237` | 9 | `1530–1690` |  |
| `C` | Loop / Coil | `238–241` | 4 | `1710–1770` |  |
| `E` | Beta Strand | `242–247` | 6 | `1790–1890` |  |
| `C` | Loop / Coil | `248–250` | 3 | `1910–1950` |  |
| `E` | Beta Strand | `251–252` | 2 | `1970–1990` | C-terminal segment `LEU 251–VAL 252` (N-start of Sheet G strand 251–254) |

### Verifiable Geometric Landmark Check Distances (Caliper / Ruler QC)
| Landmark Pair | PDB Distance (Å) | Physical Target (mm) | Verification Purpose |
|---|---|---|---|
| `TRP153` ↔ `VAL252` | `4.436` | **`23.35`** | N-to-C terminus closure check |
| `THR187` ↔ `GLN196` | `12.528` | **`65.94`** | 190-Helix axial span (THR187–GLN196) |
| `TRP153` ↔ `ASP190` | `14.198` | **`74.73`** | N-terminus to 190-Helix midpoint |
| `TRP153` ↔ `CYS220` | `20.178` | **`106.20`** | N-terminus to 220-Loop CYS220 |
| `ASP190` ↔ `CYS220` | `13.743` | **`72.33`** | Sialic-acid binding pocket opening (190-helix to 220-loop) |
| `CYS205` ↔ `CYS220` | `28.995` | **`152.60`** | Monomer-A span between trimer disulfide sites CYS205 & CYS220 |
| `LEU164` ↔ `ILE169` | `17.056` | **`89.77`** | Beta strand J1 span |
| `GLU175` ↔ `HIS184` | `29.374` | **`154.60`** | Longest beta strand (G3/H3) span |
| `ARG229` ↔ `VAL237` | `25.922` | **`136.43`** | Beta strand H4 span |
| `LYS242` ↔ `ALA247` | `16.846` | **`88.66`** | Beta strand J2 span |
| `ILE169` ↔ `CYS220` | `37.223` | **`195.91`** | Overall diagonal from beta-hairpin end to 220-loop |
| `GLU175` ↔ `CYS220` | `36.408` | **`191.62`** | Long-axis end-to-end check across sheet & pocket |

---
## 4. Reference Visualizations
- **Orthogonal & 3D Isometric Views with 50 mm Calibration Scale:** [orthogonal_views.png](file:///Users/thefermentedone/sciolypmo/renders/neon/orthogonal_views.png)
- **Enlarged Difficult Turns (190-Helix, 220-Loop, Tail Hairpins) & Stock Drift Plot:** [enlarged_turns_and_landmarks.png](file:///Users/thefermentedone/sciolypmo/renders/neon/enlarged_turns_and_landmarks.png)
- **2000 mm Linear Backbone Marking & Secondary-Structure Strip Map:** [ruler_folding_map.png](file:///Users/thefermentedone/sciolypmo/renders/neon/ruler_folding_map.png)

---
## 5. Source-Grounded Educational Display Specification & Color Separation Policy
Machine-readable manifest: [feature_manifest.json](file:///Users/thefermentedone/sciolypmo/data/neon/feature_manifest.json)

### 5.1 Official Color Key & Visual Separation Policy
- **Backbone (`R2 3.Part I.a`):** Primarily **gray** flexible material (`7.5–12.5 mm` OD). Do *not* wrap the entire backbone in yellow/pink sleeves (which conflicts with 'primarily gray' and blurs C-alpha property markers).
- **Terminal Endcaps (`S2 Module 3`, `R3 Q4`):** **Blue** at `TRP 153` (N-terminus), **Red** at `VAL 252` (C-terminus).
- **C-Alpha Sidechain Chemical Property Markers (`R2 3.Part I.d`):** Placed **only** on C-alpha positions whose sidechains are explicitly displayed: **Yellow** = hydrophobic (`A, V, I, L, M, F, W, P, G*`), **White** = hydrophilic (`S, T, N, Q, Y`), **Red** = acidic (`D, E`), **Blue** = basic (`K, R, H`), **Green** = cysteine (`C`). *(Note: Glycine classification varies in some curricula between neutral/hydrophobic; flag if any Gly sidechain is ever selected.)*
- **Atom-Element Separation Rule:** Printed molecular additions (e.g., sialic acid analog or approved sidechains) keep their distal atoms visually distinct from backbone C-alpha property bands: the sialic acid analog is monochrome **green** (matching sponsor Fig. `7-2.jpg`, with white PLA + green paint marker fallback), and any approved sidechain displays its chemical-property collar directly on the gray backbone C-alpha while distal heavy atoms use neutral gray/CPK tip coding.

### 5.2 Ranked Display Feature Manifest Summary
| Rank | ID | Feature | Source Locator | Status | Color / Material | Qty |
|---|---|---|---|---|---|---|
| 1 | `F01` | Alpha-carbon backbone (Chain A, TRP 153 to VAL 252) | 2027 Div C Rules Manual p. C48 (3.Part I.a); Official Clarification R3 Q3 & Q5 | `rule_required_approved_scope` | Gray (flexible backbone stock; NOT 3D-printed) | 1 |
| 2 | `F02` | N-terminus endcap (TRP 153) | 3DMD Module 3 (Annotating Sequence); primary.html; Official Clarification R3 Q4 (3D-printed endcaps permitted) | `rule_and_sponsor_required_generic` | Blue PLA (available in inventory) | 1 |
| 3 | `F03` | C-terminus endcap (VAL 252) | 3DMD Module 3 (Annotating Sequence); primary.html; Official Clarification R3 Q4 (3D-printed endcaps permitted) | `rule_and_sponsor_required_generic` | Red PLA (available in inventory) | 1 |
| 4 | `F04` | C-alpha sidechain chemical property annotation markers | 2027 Div C Rules Manual p. C48 (3.Part I.d) | `rule_required_generic_hardware` | Yellow=hydrophobic, White=hydrophilic, Red=acidic, Blue=basic, Green=cysteine (paint-marker fallback on white/gray clips if yellow/green PLA not delivered) | Matched 1:1 to approved displayed sidechains (default generic test batch: 10 clips) |
| 5 | `F05` | Bound sialic acid sugar / receptor analog (Chain M: SIA4 or full GAL1-NAG2-GAL3-SIA4) | 3DMD Module 3 ('The Sialic Acid Sugar' & 'Prebuild Creative Additions'); Module 3 Figure 7-2.jpg; coordinates directly in 3UBE-edited.pdb & 3UBE.cif Chain M | `source_grounded_pending_user_approval` | Green PLA (matches Module 3 Fig 7-2; fallback: white PLA colored with green paint marker if green PLA unavailable) | 1 |
| 6 | `F06` | Trimer-stabilizing cysteine sidechains (CYS 205 and CYS 220) | 3DMD Module 3 ('Trimer Cysteine Sidechains' & Figure 10-1.jpg labeled 'Cysteine 205 and Cysteine 220'); 3UBE-edited.pdb SSBOND 5 (CYS A 205 - CYS C 220) & SSBOND 6 (CYS A 220 - CYS E 205) | `source_grounded_pending_user_approval` | Green C-alpha property collar (cysteine) + gray/yellow-tipped sidechain stick (sulfur yellow or paint-marker dot) | 2 |
| 7 | `F07` | Named structural landmarks: 190-Helix (THR 187-GLN 196) and 220-Loop (214-228) | 3DMD Module 3 Figure 9.jpg (explicitly labeled '190 Helix' and '220 Loop'); deposited HELIX 3 (187-196) in 3UBE-edited.pdb | `source_grounded_pending_user_approval` | Black/white embossed clip tags (available PLA; avoids conflicting with C-alpha chemical-property colors) | 2 |
| 8 | `F08` | Sialic-acid-binding sidechains (specific residues NOT named on sponsor web pages) | 3DMD Module 3 ('The Sialic Acid Binding Sidechains' & Fig 8-4.jpg; refers students to Figs 1-2 of Xu et al. 2012, not independently mined here) | `placeholder_pending_human_review` | Rule 3.Part I.d C-alpha property collar + CPK/distinct sidechain stick (TBD) | 0 |
| 9 | `F09` | Antigenic drift / pandemic variation sites (specific residues NOT named on sponsor web pages) | 3DMD Module 3 ('Antigenic Drift Regions'; refers students to Fig 5 of Xu et al. 2012, not independently mined here) | `placeholder_pending_human_review` | TBD | 0 |
| 10 | `F10` | General protein-folding chemistry examples (hydrophobic core / hydrophilic shell / salt bridges) | 3DMD Module 3 ('Prebuild Creative Additions'); exampleScoringRubric.pdf (illustrative on 1QYS only) | `placeholder_pending_human_review` | Rule 3.Part I.d C-alpha property key | 0 |

### 5.3 Rejected / Excluded Features
- **3D-printed segments inside or replacing the submitted alpha-carbon backbone** — *Rejected:* Explicitly prohibited by 2027 Div C Rules Manual p. C48 (3.Part I.b).
- **Full-length non-gray color sleeves covering the entire backbone (e.g., painting all beta strands yellow and helix pink)** — *Rejected:* Conflicts with Rule 3.Part I.a ('The backbone should primarily be gray') and creates ambiguity with Rule 3.Part I.d C-alpha sidechain property colors (yellow = hydrophobic, red = acidic).
- **Independently literature-mined functional residues, mutation-effect annotations, or receptor-specificity predictions** — *Rejected:* Explicitly excluded by project mission boundaries (NEON_HANDOFF.md); must be reviewed and selected by students/humans.
- **Permanent rigid display base or internal wire cage bolted to the model** — *Rejected:* Conflicts with Rule 3.Part I.g requiring judges to remove the model from any support, pick it up, and rotate it unobstructed from any angle.
- **Adhesive-glued attachments on silicone/rubber backbone tubing** — *Rejected:* Unreliable bond on silicone/TPE and risks detachment during judge handling; mechanical slip-on / snap-fit clips are used instead.

---
## 6. Draft Model Description Legend (8.5" × 5.5" Half-Letter, Three-Column Format)
Per `R2 3.Part I.e` (p. C48) and sponsor Figure `20.jpg`, print landscape on **8.5" × 5.5"** paper using these exact column headings:

| What is displayed? | How is it displayed? | Why is it displayed? |
|---|---|---|
| Alpha-carbon backbone (3UBE chain A, residues 153-252) | 200 cm gray flexible tubing/wire at 2 cm per amino acid (10 mm OD) | Shows the 3D secondary structures (one right-handed alpha helix and beta sheet strands) and tertiary fold of the hemagglutinin sialic-acid-binding domain |
| N-terminus (Trp153) | Blue 3D-printed endcap on the start of the gray backbone | Identifies the amino-terminal start (residue 153) and directional orientation of the polypeptide chain |
| C-terminus (Val252) | Red 3D-printed endcap on the end of the gray backbone | Identifies the carboxyl-terminal end (residue 252) of the modeled chain segment |
| Amino acid sidechain chemical properties | Color-coded C-alpha bands at displayed sidechain positions (yellow hydrophobic, white hydrophilic, red acidic, blue basic, green cysteine) | Annotates each displayed sidechain's chemical class on the alpha-carbon backbone per event rules |
| Sialic acid sugar analog (3UBE chain M) [PENDING APPROVAL] | Green 3D-printed stick model positioned in the binding pocket via two gray clips | Shows the host-cell sialic acid sugar bound by influenza hemagglutinin during viral attachment (3DMD Module 1 & Module 3) |
| Cysteine 205 and Cysteine 220 sidechains [PENDING APPROVAL] | Green C-alpha property collars with 3D-printed sulfur-tipped sidechain pegs at residues 205 and 220 | Highlights the cysteine residues identified in 3DMD Module 3 that form inter-chain disulfide bonds helping stabilize the hemagglutinin trimer quaternary structure |
| 190-Helix (187-196) and 220-Loop (214-228) [PENDING APPROVAL] | Compact black-and-white clipped landmark tags marking the helix and loop flanking the binding site | Identifies the two named structural elements highlighted in 3DMD Module 3 that border the sialic acid binding pocket |
| [PENDING HUMAN REVIEW — Sialic-acid-binding sidechains] | [PENDING — to be populated after student team selects residues from official study materials] | [PENDING — source-supported explanation to be verified by students] |
| [PENDING HUMAN REVIEW — Antigenic drift loop annotations] | [PENDING] | [PENDING] |
| [PENDING HUMAN REVIEW — Optional folding-chemistry sidechains] | [PENDING] | [PENDING] |

---
## 7. HARD REVIEW GATE — Outstanding Human Decisions Required Before Finalizing Residue-Specific Pieces
Per `NEON_HANDOFF.md`, **no residue-specific printed additions are finalized** until explicit user approval on the following items:
1. **Sialic Acid Sugar (`F05`, Chain M):** Should we print the full 4-sugar `Chain M` oligosaccharide (`GAL1–NAG2–GAL3–SIA4`, 57 atoms, matching Module 3 Fig. `7-2.jpg`) or only the terminal sialic acid monosaccharide (`SIA 4`, 20 atoms)?
2. **Trimer Cysteines (`F06`, `CYS 205` & `CYS 220`):** Approve printing the two sulfur-tipped cysteine sidechain pegs (explicitly named in Module 3 Fig. `10-1.jpg` and verified in PDB `SSBOND 5 & 6`)?
3. **190-Helix & 220-Loop Tags (`F07`):** Include small black/white clipped landmark tags (`190-HELIX`, `220-LOOP`) or keep the backbone untagged and describe those elements solely on the legend?
4. **Paper-Referenced Sidechains (`F08` Sialic-Acid Binding, `F09` Antigenic Drift, `F10` Folding Chemistry):** Which specific residues (if any) has the student team chosen from their own study of the official references? Provide the approved residue list before any residue-specific CAD models are generated.
5. **Filament / Material Confirmation:** Confirm measured OD of the chosen backbone stock (`7.5–12.5 mm`), P1S `0.4 mm` nozzle assumption, and whether yellow/green PLA will arrive in time (otherwise we use the documented white/gray PLA + paint-marker fallback).

---
## 8. Complete 100-Residue Reference Table (Chain A, 153–252)
Machine-readable CSV: [residues.csv](file:///Users/thefermentedone/sciolypmo/data/neon/residues.csv)

| # | Author | LabelSeq | Res | 1L | Property (Rule Color) | SS | PDB Record | Phys X (mm) | Phys Y (mm) | Phys Z (mm) | Stock Mark (mm) | Turn (°) |
|---:|---:|---:|---|---|---|---|---|---:|---:|---:|---:|---:|
| 1 | 153 | 152 | TRP | W | hydrophobic (yellow) | `E` | `SHEET_G_5` | 148.33 | 71.59 | 90.92 | 10 |  |
| 2 | 154 | 153 | LEU | L | hydrophobic (yellow) | `C` | `COIL` | 149.24 | 51.91 | 87.29 | 30 | 61.49 |
| 3 | 155 | 154 | VAL | V | hydrophobic (yellow) | `C` | `COIL` | 167.12 | 43.35 | 85.79 | 50 | 47.02 |
| 4 | 156 | 155 | LYS | K | basic (blue) | `C` | `COIL` | 172.98 | 24.56 | 82.45 | 70 | 62.88 |
| 5 | 157 | 156 | LYS | K | basic (blue) | `C` | `COIL` | 170.68 | 11.53 | 97.35 | 90 | 71.18 |
| 6 | 158 | 157 | GLY | G | hydrophobic (yellow) | `C` | `COIL` | 187.51 | 1.02 | 99.36 | 110 | 71.64 |
| 7 | 159 | 158 | ASN | N | hydrophilic (white) | `C` | `COIL` | 196.46 | -0.00 | 81.54 | 130 | 80.84 |
| 8 | 160 | 159 | SER | S | hydrophilic (white) | `C` | `COIL` | 180.24 | 1.12 | 69.76 | 150 | 33.3 |
| 9 | 161 | 160 | TYR | Y | hydrophilic (white) | `C` | `COIL` | 164.98 | 12.43 | 63.25 | 170 | 68.51 |
| 10 | 162 | 161 | PRO | P | hydrophobic (yellow) | `C` | `COIL` | 150.32 | 1.14 | 55.24 | 190 | 56.96 |
| 11 | 163 | 162 | LYS | K | basic (blue) | `C` | `COIL` | 136.48 | 8.45 | 42.90 | 210 | 71.28 |
| 12 | 164 | 163 | LEU | L | hydrophobic (yellow) | `E` | `SHEET_J_1` | 124.16 | 20.09 | 53.30 | 230 | 60.99 |
| 13 | 165 | 164 | SER | S | hydrophilic (white) | `E` | `SHEET_J_1` | 104.80 | 20.67 | 48.27 | 250 | 55.55 |
| 14 | 166 | 165 | LYS | K | basic (blue) | `E` | `SHEET_J_1` | 90.40 | 28.65 | 59.62 | 270 | 41.11 |
| 15 | 167 | 166 | SER | S | hydrophilic (white) | `E` | `SHEET_J_1` | 72.71 | 37.74 | 57.36 | 290 | 40.61 |
| 16 | 168 | 167 | TYR | Y | hydrophilic (white) | `E` | `SHEET_J_1` | 59.84 | 48.57 | 67.97 | 310 | 54.58 |
| 17 | 169 | 168 | ILE | I | hydrophobic (yellow) | `E` | `SHEET_J_1` | 40.10 | 49.38 | 64.91 | 330 | 66.12 |
| 18 | 170 | 169 | ASN | N | hydrophilic (white) | `C` | `COIL` | 31.74 | 66.67 | 70.52 | 350 | 76.92 |
| 19 | 171 | 170 | ASP | D | acidic (red) | `C` | `COIL` | 16.22 | 60.76 | 81.73 | 370 | 91.19 |
| 20 | 172 | 171 | LYS | K | basic (blue) | `C` | `COIL` | 16.20 | 78.71 | 90.42 | 390 | 65.76 |
| 21 | 173 | 172 | GLY | G | hydrophobic (yellow) | `C` | `COIL` | 0.00 | 89.59 | 86.64 | 410 | 90.7 |
| 22 | 174 | 173 | LYS | K | basic (blue) | `C` | `COIL` | 11.21 | 102.23 | 76.23 | 430 | 26.44 |
| 23 | 175 | 174 | GLU | E | acidic (red) | `E` | `SHEET_G_3;SHEET_H_3` | 27.59 | 107.37 | 66.03 | 450 | 65.85 |
| 24 | 176 | 175 | VAL | V | hydrophobic (yellow) | `E` | `SHEET_G_3;SHEET_H_3` | 44.55 | 100.54 | 73.88 | 470 | 59.76 |
| 25 | 177 | 176 | LEU | L | hydrophobic (yellow) | `E` | `SHEET_G_3;SHEET_H_3` | 61.62 | 110.63 | 71.31 | 490 | 69.23 |
| 26 | 178 | 177 | VAL | V | hydrophobic (yellow) | `E` | `SHEET_G_3;SHEET_H_3` | 77.00 | 98.04 | 68.70 | 510 | 56.37 |
| 27 | 179 | 178 | LEU | L | hydrophobic (yellow) | `E` | `SHEET_G_3;SHEET_H_3` | 96.16 | 103.85 | 68.41 | 530 | 49.72 |
| 28 | 180 | 179 | TRP | W | hydrophobic (yellow) | `E` | `SHEET_G_3;SHEET_H_3` | 112.74 | 93.46 | 64.40 | 550 | 40.44 |
| 29 | 181 | 180 | GLY | G | hydrophobic (yellow) | `E` | `SHEET_G_3;SHEET_H_3` | 131.86 | 96.61 | 59.86 | 570 | 43.28 |
| 30 | 182 | 181 | ILE | I | hydrophobic (yellow) | `E` | `SHEET_G_3;SHEET_H_3` | 144.83 | 89.96 | 46.30 | 590 | 65.72 |
| 31 | 183 | 182 | HIS | H | basic (blue) | `E` | `SHEET_G_3;SHEET_H_3` | 163.76 | 88.95 | 52.79 | 610 | 57.31 |
| 32 | 184 | 183 | HIS | H | basic (blue) | `E` | `SHEET_G_3;SHEET_H_3` | 179.42 | 92.55 | 40.97 | 630 | 65.44 |
| 33 | 185 | 184 | PRO | P | hydrophobic (yellow) | `C` | `COIL` | 197.09 | 86.61 | 48.46 | 650 | 61.02 |
| 34 | 186 | 185 | SER | S | hydrophilic (white) | `C` | `COIL` | 213.69 | 96.32 | 42.97 | 670 | 85.44 |
| 35 | 187 | 186 | THR | T | hydrophilic (white) | `H` | `HELIX_3` | 224.03 | 79.57 | 38.82 | 690 | 39.5 |
| 36 | 188 | 187 | SER | S | hydrophilic (white) | `H` | `HELIX_3` | 221.30 | 61.15 | 31.51 | 710 | 94.45 |
| 37 | 189 | 188 | ALA | A | hydrophobic (yellow) | `H` | `HELIX_3` | 229.61 | 54.83 | 48.58 | 730 | 88.59 |
| 38 | 190 | 189 | ASP | D | acidic (red) | `H` | `HELIX_3` | 215.72 | 64.34 | 59.44 | 750 | 92.01 |
| 39 | 191 | 190 | GLN | Q | hydrophilic (white) | `H` | `HELIX_3` | 201.89 | 56.58 | 47.27 | 770 | 89.29 |
| 40 | 192 | 191 | GLN | Q | hydrophilic (white) | `H` | `HELIX_3` | 208.53 | 38.03 | 51.14 | 790 | 86.03 |
| 41 | 193 | 192 | SER | S | hydrophilic (white) | `H` | `HELIX_3` | 211.62 | 41.69 | 70.58 | 810 | 91.25 |
| 42 | 194 | 193 | LEU | L | hydrophobic (yellow) | `H` | `HELIX_3` | 192.60 | 47.76 | 72.01 | 830 | 72.76 |
| 43 | 195 | 194 | TYR | Y | hydrophilic (white) | `H` | `HELIX_3` | 181.94 | 36.89 | 59.10 | 850 | 74.92 |
| 44 | 196 | 195 | GLN | Q | hydrophilic (white) | `H` | `HELIX_3` | 194.38 | 22.40 | 52.96 | 870 | 88.23 |
| 45 | 197 | 196 | ASN | N | hydrophilic (white) | `C` | `COIL` | 187.54 | 23.65 | 34.13 | 890 | 63.11 |
| 46 | 198 | 197 | ALA | A | hydrophobic (yellow) | `C` | `COIL` | 197.49 | 35.79 | 21.66 | 910 | 82.97 |
| 47 | 199 | 198 | ASP | D | acidic (red) | `C` | `COIL` | 182.80 | 38.17 | 8.32 | 930 | 69.65 |
| 48 | 200 | 199 | THR | T | hydrophilic (white) | `C` | `COIL` | 165.50 | 42.05 | 17.64 | 950 | 39.39 |
| 49 | 201 | 200 | TYR | Y | hydrophilic (white) | `C` | `COIL` | 147.67 | 50.25 | 14.21 | 970 | 40.12 |
| 50 | 202 | 201 | VAL | V | hydrophobic (yellow) | `E` | `SHEET_J_3` | 132.03 | 57.38 | 24.22 | 990 | 56.49 |
| 51 | 203 | 202 | PHE | F | hydrophobic (yellow) | `E` | `SHEET_J_3` | 113.31 | 56.76 | 17.32 | 1010 | 52.94 |
| 52 | 204 | 203 | VAL | V | hydrophobic (yellow) | `E` | `SHEET_J_3` | 97.42 | 66.42 | 24.68 | 1030 | 54.44 |
| 53 | 205 | 204 | CYS | C | cysteine (green) | `E` | `SHEET_J_3` | 78.89 | 65.68 | 17.23 | 1050 | 38.03 |
| 54 | 206 | 205 | SER | S | hydrophilic (white) | `C` | `COIL` | 59.78 | 68.70 | 22.24 | 1070 | 52.31 |
| 55 | 207 | 206 | SER | S | hydrophilic (white) | `C` | `COIL` | 43.95 | 69.64 | 10.05 | 1090 | 90.87 |
| 56 | 208 | 207 | ARG | R | basic (blue) | `C` | `COIL` | 48.93 | 88.42 | 5.52 | 1110 | 76.14 |
| 57 | 209 | 208 | TYR | Y | hydrophilic (white) | `C` | `COIL` | 68.58 | 89.21 | 9.26 | 1130 | 49.45 |
| 58 | 210 | 209 | SER | S | hydrophilic (white) | `E` | `SHEET_J_4` | 83.83 | 79.20 | 0.96 | 1150 | 47.37 |
| 59 | 211 | 210 | LYS | K | basic (blue) | `E` | `SHEET_J_4` | 103.59 | 82.27 | 0.87 | 1170 | 42.32 |
| 60 | 212 | 211 | LYS | K | basic (blue) | `E` | `SHEET_J_4` | 120.27 | 71.26 | 0.00 | 1190 | 60.49 |
| 61 | 213 | 212 | PHE | F | hydrophobic (yellow) | `E` | `SHEET_J_4` | 136.60 | 77.40 | 9.61 | 1210 | 49.64 |
| 62 | 214 | 213 | LYS | K | basic (blue) | `C` | `COIL` | 155.89 | 73.56 | 6.11 | 1230 | 54.76 |
| 63 | 215 | 214 | PRO | P | hydrophobic (yellow) | `C` | `COIL` | 171.04 | 77.72 | 18.71 | 1250 | 66.94 |
| 64 | 216 | 215 | GLU | E | acidic (red) | `C` | `COIL` | 183.06 | 92.23 | 11.99 | 1270 | 73.89 |
| 65 | 217 | 216 | ILE | I | hydrophobic (yellow) | `C` | `COIL` | 200.79 | 89.08 | 20.47 | 1290 | 61.61 |
| 66 | 218 | 217 | ALA | A | hydrophobic (yellow) | `C` | `COIL` | 213.95 | 104.11 | 20.83 | 1310 | 37.45 |
| 67 | 219 | 218 | ILE | I | hydrophobic (yellow) | `C` | `COIL` | 224.97 | 115.18 | 33.19 | 1330 | 75.17 |
| 68 | 220 | 219 | CYS | C | cysteine (green) | `C` | `COIL` | 215.01 | 132.38 | 34.90 | 1350 | 53.18 |
| 69 | 221 | 220 | PRO | P | hydrophobic (yellow) | `C` | `COIL` | 220.52 | 148.50 | 45.64 | 1370 | 68.89 |
| 70 | 222 | 221 | LYS | K | basic (blue) | `C` | `COIL` | 218.88 | 145.00 | 65.24 | 1390 | 62.02 |
| 71 | 223 | 222 | VAL | V | hydrophobic (yellow) | `C` | `COIL` | 202.37 | 151.41 | 74.58 | 1410 | 58.97 |
| 72 | 224 | 223 | ARG | R | basic (blue) | `C` | `COIL` | 199.74 | 148.29 | 94.11 | 1430 | 97.26 |
| 73 | 225 | 224 | ASP | D | acidic (red) | `C` | `COIL` | 215.36 | 136.03 | 91.67 | 1450 | 86.07 |
| 74 | 226 | 225 | GLN | Q | hydrophilic (white) | `C` | `COIL` | 206.50 | 125.38 | 77.15 | 1470 | 54.09 |
| 75 | 227 | 226 | GLU | E | acidic (red) | `C` | `COIL` | 213.86 | 122.12 | 58.81 | 1490 | 89.01 |
| 76 | 228 | 227 | GLY | G | hydrophobic (yellow) | `C` | `COIL` | 198.63 | 110.06 | 54.46 | 1510 | 56.35 |
| 77 | 229 | 228 | ARG | R | basic (blue) | `E` | `SHEET_H_4` | 179.97 | 116.47 | 51.43 | 1530 | 40.63 |
| 78 | 230 | 229 | MET | M | hydrophobic (yellow) | `E` | `SHEET_H_4` | 161.34 | 111.74 | 56.64 | 1550 | 59.38 |
| 79 | 231 | 230 | ASN | N | hydrophilic (white) | `E` | `SHEET_H_4` | 145.87 | 117.37 | 45.31 | 1570 | 59.41 |
| 80 | 232 | 231 | TYR | Y | hydrophilic (white) | `E` | `SHEET_H_4` | 127.59 | 119.13 | 53.21 | 1590 | 53.58 |
| 81 | 233 | 232 | TYR | Y | hydrophilic (white) | `E` | `SHEET_H_4` | 110.39 | 114.27 | 44.41 | 1610 | 41.73 |
| 82 | 234 | 233 | TRP | W | hydrophobic (yellow) | `E` | `SHEET_H_4` | 90.97 | 114.00 | 48.87 | 1630 | 34.91 |
| 83 | 235 | 234 | THR | T | hydrophilic (white) | `E` | `SHEET_H_4` | 72.69 | 110.32 | 41.93 | 1650 | 41.57 |
| 84 | 236 | 235 | LEU | L | hydrophobic (yellow) | `E` | `SHEET_H_4` | 53.87 | 110.94 | 48.43 | 1670 | 68.43 |
| 85 | 237 | 236 | VAL | V | hydrophobic (yellow) | `E` | `SHEET_H_4` | 45.64 | 92.76 | 48.81 | 1690 | 71.22 |
| 86 | 238 | 237 | GLU | E | acidic (red) | `C` | `COIL` | 25.89 | 94.57 | 46.01 | 1710 | 61.61 |
| 87 | 239 | 238 | PRO | P | hydrophobic (yellow) | `C` | `COIL` | 13.53 | 83.63 | 57.57 | 1730 | 66.48 |
| 88 | 240 | 239 | GLY | G | hydrophobic (yellow) | `C` | `COIL` | 12.27 | 64.49 | 52.01 | 1750 | 86.38 |
| 89 | 241 | 240 | ASP | D | acidic (red) | `C` | `COIL` | 28.44 | 65.49 | 40.40 | 1770 | 54.27 |
| 90 | 242 | 241 | LYS | K | basic (blue) | `E` | `SHEET_J_2` | 45.35 | 55.06 | 42.97 | 1790 | 50.6 |
| 91 | 243 | 242 | ILE | I | hydrophobic (yellow) | `E` | `SHEET_J_2` | 64.29 | 61.41 | 42.97 | 1810 | 60.79 |
| 92 | 244 | 243 | THR | T | hydrophilic (white) | `E` | `SHEET_J_2` | 78.95 | 48.38 | 39.03 | 1830 | 49.54 |
| 93 | 245 | 244 | PHE | F | hydrophobic (yellow) | `E` | `SHEET_J_2` | 98.43 | 49.01 | 43.54 | 1850 | 55.57 |
| 94 | 246 | 245 | GLU | E | acidic (red) | `E` | `SHEET_J_2` | 112.36 | 37.45 | 35.09 | 1870 | 51.13 |
| 95 | 247 | 246 | ALA | A | hydrophobic (yellow) | `E` | `SHEET_J_2` | 132.24 | 38.57 | 36.69 | 1890 | 31.81 |
| 96 | 248 | 247 | THR | T | hydrophilic (white) | `C` | `COIL` | 149.80 | 29.23 | 36.14 | 1910 | 88.27 |
| 97 | 249 | 248 | GLY | G | hydrophobic (yellow) | `C` | `COIL` | 158.72 | 44.12 | 46.11 | 1930 | 33.93 |
| 98 | 250 | 249 | ASN | N | hydrophilic (white) | `C` | `COIL` | 159.30 | 63.87 | 49.49 | 1950 | 83.89 |
| 99 | 251 | 250 | LEU | L | hydrophobic (yellow) | `E` | `SHEET_G_4` | 140.43 | 65.48 | 55.96 | 1970 | 60.3 |
| 100 | 252 | 251 | VAL | V | hydrophobic (yellow) | `E` | `SHEET_G_4` | 136.33 | 77.04 | 71.64 | 1990 |  |
