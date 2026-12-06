# Model Description Legend Template (8.5" × 5.5" Half-Letter)

Generated directly from [student_additions_inventory.csv](student_additions_inventory.csv) via `uv run python scripts/neon/render_legend.py`.

- **Rule `3.Part I.e` required paper size:** `8.5" × 5.5"` (half-letter landscape; print [legend_half_letter_8p5x5p5.pdf](legend_half_letter_8p5x5p5.pdf) at 100%).
- **For final tournament print:** Update student-approved rows in `student_additions_inventory.csv` from `PENDING_STUDENT_REVIEW` to `APPROVED` (with source citations) and run `uv run python scripts/neon/render_legend.py --approved-only`.

| What is displayed? | How is it displayed? | Why is it displayed? |
|---|---|---|
| Alpha-carbon backbone (3UBE chain A, res 153-252) | 200 cm hand-folded gray flexible backbone (2 cm/aa) | Shows the 3D fold, right-handed 190-helix, and beta-sheet structure of the hemagglutinin binding domain |
| N-terminus (Trp153) | Blue endcap at start of gray backbone | Marks the amino-terminal start (residue 153) and chain direction |
| C-terminus (Val252) | Red endcap at end of gray backbone | Marks the carboxyl-terminal end (residue 252) of the modeled fragment |
| Sidechain chemical properties (C-alpha key) | Colored collars at displayed C-alpha marks (yellow hydrophobic, white hydrophilic, red acidic, blue basic, green cysteine) | Identifies each displayed sidechain's chemical class on the backbone per event rules |
| Sialic acid sugar analog (3UBE chain M) | Green stick model suspended in pocket via two gray clips | Displays the host-cell sialic acid receptor analog bound by influenza hemagglutinin (3DMD Modules 1 & 3) |
| Cysteine 205 & Cysteine 220 sidechains | Green C-alpha collars with yellow-tipped sulfur pegs | Highlights the cysteines cited in 3DMD Module 3 that form inter-chain disulfide bonds stabilizing the HA trimer |
| 190-Helix & 220-Loop landmarks | Clipped black-and-white embossed tags flanking the binding pocket | Labels the two named structural elements in 3DMD Module 3 that border the sialic acid binding pocket |
| [PENDING STUDENT REVIEW: Sialic-acid-binding sidechain] | [Property collar + generic peg + dashed H-bond marker (• • •)] | [Student to enter verified source-supported explanation] |
| [PENDING STUDENT REVIEW: Antigenic-drift surface residue] | [Property collar + generic peg] | [Student to enter verified source-supported explanation] |
| [PENDING STUDENT REVIEW: Hydrophobic core packing] | [Yellow C-alpha collar + hexagonal nonpolar peg / halo] | [Student to enter verified explanation of hydrophobic core stabilization] |
| [PENDING STUDENT REVIEW: Electrostatic / salt-bridge pair] | [Red '-' & Blue '+' collars/pegs + diamond noncovalent marker] | [Student to enter verified explanation of electrostatic stabilization] |
| [PENDING STUDENT REVIEW: Hydrophilic surface / H-bond] | [White C-alpha collar + peg + dashed H-bond marker (• • •)] | [Student to enter verified explanation of solvent exposure or H-bonding] |
