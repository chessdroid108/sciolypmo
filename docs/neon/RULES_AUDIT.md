# 2027 Science Olympiad Division C — Protein Modeling C Rules & Source Audit

**Audit Date:** 2026-12-05 (UTC `2026-12-06T00:04Z`)  
**Scope:** Direct verification of official 2027 rules, rules clarifications, rules corrections, national policies, and official event sponsor (3D Molecular Designs) teaching pages.

---

## 1. Primary Sources Audited

| ID | Category | Source | URL / Locator | Status |
|---|---|---|---|---|
| **R1** | Official Rules | 2027 Science Olympiad Division C Rules Manual — General Rules | `https://www.soinc.org/sites/default/files/uploaded_files/Science_Olympiad_Div_C_Rules_2027_for_Web_Secured.pdf` (page C1, PDF p. 6) | Verified directly |
| **R2** | Official Rules | 2027 Science Olympiad Division C Rules Manual — Protein Modeling C | Same PDF (pages C48–C49, PDF pp. 53–54) | Verified directly |
| **R3** | Official Clarifications | Science Olympiad 2027 Official Rules Clarifications (Protein Modeling - Div C) | `https://www.soinc.org/book/export/html/222` | Verified directly (5 Q&As) |
| **R4** | Official Corrections | Science Olympiad 2027 Official Rules Corrections | `https://www.soinc.org/events/rules-corrections` | Verified directly (0 Protein Modeling corrections as of 2026-12-05) |
| **R5** | Official Policy | Building and Tools Policy for Constructed Devices | `https://www.soinc.org/building-and-tools-policy` | Verified directly |
| **S1** | Event Sponsor | 3D Molecular Designs — Protein Modeling Event Home & Student Resources | `https://learn.3dmoleculardesigns.com/science-olympiad-protein-modeling-event` and `...-student-team-training-resources-about` | Verified directly |
| **S2** | Event Sponsor | Module 1 (Protein Structure & Theme), Module 2 (Jmol), Module 3 (Prebuild Model) | `https://learn.3dmoleculardesigns.com/science-olympiad-student-team-training-resources-module-{1,2,3}` | Verified directly |
| **S3** | Event Sponsor | Dedicated Prebuild JUDE Environment & Embedded Official Structure | `https://learn.3dmoleculardesigns.com/2026-27-prebuild` -> iframe `https://custom.3dmoleculardesigns.com/scienceolympiad/soJude/prebuild.html` -> `3UBE-edited.pdb` | Verified directly |
| **S4** | Event Sponsor | Event Supervisor Resources & Example Scoring Rubric | `https://learn.3dmoleculardesigns.com/science-olympiad-supervisor-resources` & `exampleScoringRubric.pdf` | Verified directly |
| **P1** | Public Structure | RCSB PDB entry `3UBE` (public mmCIF `3UBE.cif`) | `https://www.rcsb.org/structure/3UBE`, `https://files.rcsb.org/download/3UBE.cif` | Verified directly |

> **Scope note:** Both R2 (`2.c`) and S2 (Module 3) link to Xu et al., *J. Virol.* 2012 (DOI `10.1128/JVI.06322-11`). Per project mission boundaries (`NEON_HANDOFF.md`), we do **not** retrieve or analyze that research paper; any residue-specific biological interpretations depending on it are explicitly deferred for student/human review.

---

## 2. Verified Binding Rules (R1–R5)

### 2.1 Assigned Structure & Target Fragment
- **Rule R2 (`2.c`, `3.Part I.a`):** Pre-built model represents **residues 153–252 of chain A** from crystal structure **PDB ID `3UBE`** (sialic acid binding site of 2009 H1N1 influenza hemagglutinin).
- **Official Clarification R3 (Q5):** Author-numbered residue **153 of chain A** in `3ube.pdb` is **Tryptophan (`TRP`, `W`)**, NOT Leucine (`LEU`, which appears only if sequentially numbered from 1 in RCSB sequence viewer).
- **Modified vs. Public Structure Audit (S3 vs. P1):**
  - The official JUDE iframe loads `3UBE-edited.pdb`.
  - Direct atom-by-atom comparison proves `3UBE-edited.pdb` removes the second crystallographic trimer (chains G–L and oligosaccharides P–R) from public `3UBE.cif`, retaining one complete HA trimer (chains A–F) and its bound oligosaccharides (chains M–O).
  - Across all **100 residues of chain A (153–252, 812 heavy atoms, 0 altlocs)** and bound oligosaccharide **chain M (57 atoms)**, coordinates, atom names, residue identities, and `HELIX`/`SHEET` secondary-structure records are **100% identical (0.000000 Å max difference)** between `3UBE-edited.pdb` and public `3UBE.cif`.

### 2.2 Backbone Material, Dimensions & Construction Rules
- **Scale (`R2, 3.Part I.a`; `S2 Module 3`):** Alpha-carbon backbone display at **2 cm per amino acid** (100 residues = **200 cm nominal backbone length**).
- **Color & Diameter (`R2, 3.Part I.a` & `R3 Q3`):** Backbone should be **primarily gray** with an outer diameter of **0.75 – 1.25 cm (7.5 – 12.5 mm)**.
  - **Binding Clarification R3 (Q3):** *"Like all build events, the backbone must be a flexible material between 0.75 and 1.25 cm or there will be a construction violation."*
- **Manual Folding (`R2, 3.Part I.a`):** Students must **manually fold** their pre-built model using Modeling Ties or comparable bendable material (Mini-Toobers, Kwik Twists, 12-gauge dimensional house wire, etc.).
- **3D Printing Restriction (`R2, 3.Part I.b` & `R3 Q4`):**
  - *"Three-dimensional (3D) printed materials may NOT be used to build the protein backbone but may be used for functionally relevant features."*
  - **Binding Clarification R3 (Q4):** *"Yes, endcaps may be 3d-printed."*
- **Envelope (`R2, 3.Part I.f`):** Entire model, including all functionally relevant features, must fit within a **50.0 cm × 50.0 cm × 50.0 cm** space.
- **Structural Robustness & Unobstructed Judging (`R2, 3.Part I.g`):** Model must be sufficiently sturdy so judges can **remove it from any scaffolding or support, pick it up, and rotate it** to view it unobstructed from any angle.
- **Impound (`R2, 1`, `2.c`, `3.Part I.h`):** Impound is **YES**. Teams impound both the pre-built model and the Model Description Legend before competition and pick them up afterward for reuse at higher tournament levels.

### 2.3 Annotations, Color Conventions & Legend
- **End Markers (`S2 Module 3`, `S2 primary.html`, `S4 exampleScoringRubric.pdf`, `R3 Q4`):**
  - **Blue** endcap at N-terminus (start of chain, residue 153).
  - **Red** endcap at C-terminus (end of chain, residue 252).
- **Sidechain Chemical Property Markings (`R2, 3.Part I.d`):**
  - *"When an amino acid sidechain is displayed, its chemical property should be annotated on the alpha-carbon of the backbone. For example, hydrophobic sidechains are yellow, hydrophilic white, acidic red, basic blue, and cysteine green."*
- **Model Description Legend (`R2, 3.Part I.e`):**
  - Printed **8.5" × 5.5"** paper (half-letter), in the form of a **three-column table** with exact headings (including capitalization and question marks, verified against R2 and `S2 Module 3` figure `20.jpg`):
    1. `What is displayed?`
    2. `How is it displayed?`
    3. `Why is it displayed?`

### 2.4 Scoring Structure (`R2, 4.a–d`)
- **Pre-Built Model (Part I):** approximately **40%** of total event score.
  - Based on accuracy and scale of secondary structures, tertiary arrangement, and relevant functional features.
  - Irrelevant features or features that do not explain structure/function receive **no credit** (`4.b.ii`).
  - **Competition-level progression (`4.b.iii`):**
    - **Regional:** primarily accuracy of the 3D folded alpha-carbon backbone (secondary & tertiary structures).
    - **State:** ~20% of pre-built score from functionally relevant features (e.g., key sidechains explaining structure).
    - **National:** ~30% of pre-built score from key sidechains explaining interactions stabilizing structure.
- **Written Exam (Part II):** approximately **60%** of total event score (includes JUDE exploration; no calculators, no external websites, one double-sided 8.5"×11" note sheet per participant — `R2, 2.b`, `R3 Q1–Q2`, `R3 Q4`).

### 2.5 Student Construction, Tools & Temporary Jigs (`R1`, `R5`)
- **Student Ownership (`R1 General Rule 4`, `R5`):** All pre-built devices presented for judging must be constructed, impounded, and operated by one or more of the 15 current team members. Adults may mentor/instruct and operate restricted hazardous power tools only without altering or compromising the student design. Students must be able to explain every component and design decision to Event Supervisors.
- **Temporary 3D-Printed Folding Jigs (Rule Interpretation — Distinguished from Prohibition):**
  - `R2, 3.Part I.a` requires students to *"manually fold their pre-built model"* and `R2, 3.Part I.b` prohibits 3D-printed materials *"to build the protein backbone."*
  - `R1 General Rule 1`: *"Actions and items (e.g., tools, notes, resources, supplies, electronics, etc.) are permitted, unless they are explicitly excluded in the rules, are unsafe, or violate the spirit of the problem."*
  - **Classification:** A removable 3D-printed alignment cradle/jig or separate full-scale reference model used strictly as a **construction tool** during manual folding and **completely removed before impound** is *not* prohibited by rule text (`3.Part I.a–b`), provided students actually manually bend the compliant flexible backbone and no printed backbone material remains on the impounded model.
  - **Unresolved Spirit-of-the-Problem / Coach Review Note:** Teams and coaches should verify local/state tournament comfort with custom-printed folding fixtures and ensure students own the design, understand the geometry, and perform all manual bending and assembly. No printed reference model or jig is ever impounded.

---

## 3. Classification of Constraints: Rules vs. Guidance vs. Engineering Assumptions

| Classification | Items |
|---|---|
| **Binding Rules (`R1–R5`)** | Chain A res 153–252 of `3UBE` (Trp153–Val252); 2 cm/aa scale (200 cm); flexible primarily gray backbone; **7.5–12.5 mm** OD (violation outside range); manually folded; NO 3D-printed backbone; 3D-printed functional features & endcaps allowed; ≤ 50.0 cm cube; sturdy unsupported pickup/rotation; C-alpha chemical-property annotation for displayed sidechains; 8.5"×5.5" 3-column printed legend with exact `?` headings; impound required; student-built. |
| **Official Sponsor Guidance (`S1–S4`)** | Blue N-terminus / Red C-terminus endcaps; secondary-structure coloring in JUDE (`6-3.jpg`: yellow beta strands, salmon/pink alpha helix, white/gray loops — note: keep submitted backbone *primarily gray* per `R2 3.Part I.a`); sponsor-highlighted topics: sialic acid sugar (`7-2.jpg`), sialic-acid-binding sidechains (`8-4.jpg`), 190-helix & 220-loop (`9.jpg`), trimer cysteines CYS 205 & CYS 220 (`10-1.jpg`), general folding chemistry (hydrophobic core, hydrophilic shell, salt bridges). **No guaranteed rubric point values exist** — `exampleScoringRubric.pdf` is from a past protein (`1QYS`, Top7) and is illustrative only. |
| **Engineering Assumptions (Require Physical Verification)** | Actual measured OD, stiffness, minimum bend radius, and springback of candidate backbone stocks (Gear Tie spool, 10 mm foam-coated wire, 9.525 mm silicone-sheathed armature wire); Bambu Lab P1S equipped with standard 0.4 mm nozzle; filament inventory (red/blue/white/black/gray PLA, gray PETG; yellow/green PLA delivery unconfirmed). |
| **Unverified / Pending Human Review** | Exact residue-specific sidechains for sialic-acid binding or antigenic drift (referenced by sponsor only via paper Figs. 1, 2, 5 — deferred pending human review); whether subtle secondary-structure surface cues on the backbone (e.g., narrow colored bands) are desirable vs. keeping the backbone strictly unadorned gray; coach sign-off on removable folding jig use. |

---

## 4. Concise Pre-Impound Acceptance Checklist

- [ ] **Fragment & Identity:** Exactly 100 residues, Chain A `TRP 153` (blue N-cap) through `VAL 252` (red C-cap), matching `3UBE-edited.pdb` / `3UBE.cif` handedness (right-handed alpha helix 187–196).
- [ ] **Backbone Material & Diameter:** Continuous hand-folded flexible backbone, primarily gray, verified with calipers at multiple bends to measure **7.5–12.5 mm OD** everywhere (target 9.5–10.5 mm for safe margin).
- [ ] **Scale & Length:** Total material length **200.0 cm** (±1.0 cm) with residue centers marked at `10, 30, 50, …, 1990 mm` (20 mm spacing).
- [ ] **No Printed Backbone:** Zero 3D-printed structural backbone segments remain; all jigs/cradles completely removed before impound.
- [ ] **Envelope & Handling:** Fits cleanly inside a **50.0 × 50.0 × 50.0 cm** cube (full-scale backbone spans ~18–26 cm before attachments — ample margin) and can be lifted off any optional stand and rotated 360° by a judge without shedding parts or losing shape.
- [ ] **Sidechain Property Annotations:** Every displayed amino acid sidechain has its chemical property marked on the backbone C-alpha position using the verified key (yellow hydrophobic, white hydrophilic, red acidic, blue basic, green cysteine), visually distinct from CPK/element atom colors on printed attachments.
- [ ] **Model Description Legend:** Printed on **8.5" × 5.5"** cardstock/paper, three columns headed `What is displayed?`, `How is it displayed?`, `Why is it displayed?`; every physical feature on the model matches a legend row and vice versa.
- [ ] **Student Verification:** Competing students understand the 3D fold, all features on the legend, and performed the manual folding and assembly themselves.
