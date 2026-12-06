# Assembly instructions — folding the 3UBE backbone with the Opus station-post jig

Students do all folding and assembly. Adults may help with printing only.
Read `README.md` §6 first: tests T1–T6 must be done, and the files rebuilt for your measured OD, before printing the jig.

**Tools:** calipers, steel tape (≥2 m), fine-tip permanent marker (black), paint markers (green/yellow/white) for fallbacks,
flush cutters, a printed 1:1 template set (`inspection/template_1to1_tabloid.pdf`, printed at **100 % / actual size**), `marking_table.csv`.

---

## 1. Check the printed parts
1. Remove brims. Open any saddle mouth that has a stringy edge with a hobby knife; do not widen the trough.
2. Check the two tabloid check bars (50 mm and 100 mm) with a ruler. If either is off by more than 0.5 mm, reprint at 100 %.
3. Fit the bridge onto the base's three tower pins. It must sit flat without forcing. Lift it off again.

## 2. Cut and mark the backbone (2 cm per amino acid)
1. Cut the gray stock to **2000.0 mm ± 1 mm** with square ends. Put a small piece of tape near one end labelled **N**.
2. With the steel tape measured from the N end, make a short **reference tick** at 0, 200, 400 … 2000 mm.
3. Lay the rod in the **marking comb**. Line up the comb's left datum notch with reference tick *k*×200 and draw a thin line
   around the rod through each of the 10 slots. Those are residues 153+10k … 162+10k at 10, 30, … 190 mm into the section.
   Move to the next 200 mm section and repeat (10 sections, 100 marks, last mark at 1990 mm = Val252).
4. Make every 10th mark (153, 163, 173 …) a double line so you can count quickly.
5. Check a few marks against `marking_table.csv` with the tape. Every mark must be within ±0.5 mm.

## 3. Fold on the base (N → C)
The recommended order is **N → C**. It needs only 12 "thread-under" moves, where the free end passes beneath rod already
placed: residues 189, 190, 193, 194, 222, 224, 225, 243, 249, 250, 251, 252. C → N would need 34.

For each residue in order 153 → 252, look it up in `jig_stations.csv` (or on the saddle's engraved number):

* **base saddle:** press the rod down into the open saddle until the mark sits centred under the **V notch** (±1 mm).
  The trough is already bent to the design curve, so let the rod follow it.
* **bridge saddle:** shape this stretch by hand following the template and the half-scale reference. It will be pinned
  when the bridge goes on (step 4).
* **free (153, 159, 161, 171, 192, 195, 198, 202, 206, 208, 213, 217, 225, 226, 227, 237, 249, 251, 252):** shape by eye between
  the neighbouring held stations. Never more than 3 in a row.

Bending technique: make each bend **at the mark** and keep the rod nearly straight between marks. That is the shape the jig
was optimised for (Cα–Cα segments with rounded corners of about 12.5 mm centreline radius). Bend with fingers and thumbs, not pliers.
Do not bend tighter than the radius that passed test T2. Before each thread-under residue, feed the free end under the rod
that is already seated, without lifting seated rod out of its saddles.

## 4. Lower the bridge
1. Hold the bridge level above the base with all three socket holes over the tower pins, then lower it straight down.
2. Each hanging saddle should come down over its rod stretch, with the mark under its notch. If a saddle lands on the rod
   instead of around it, lift the bridge, reshape that stretch, and lower again.
3. With both parts in place, check every notch. Mark within ±1 mm of the notch = pass. Write down any station outside that.

## 5. Check before removal
1. Measure the landmark distances in `inspection/landmark_checks.csv` with calipers, from mark centre to mark centre.
   Each must be within the listed tolerance. Check 153↔252 (23.3 mm) especially: both ends are free stations.
2. Look along the helix (187–196) from the N-terminal side. It must turn clockwise going away from you (right-handed).

## 6. Remove the jig
1. Lift the **bridge** straight up off the tower pins. Do not tilt it.
2. Lift the **folded model straight up** off the base. Hold it at three or four spread points and lift evenly; never twist.
   (Every saddle is open upward, and no jig part lies above the rod. This is verified numerically but not yet physically.)
3. Set the model on the 1:1 TOP template in the same orientation as on the jig, then repeat the landmark checks (catches springback).
   Hold it against the FRONT/SIDE templates for a quick visual check.

## 7. Attach the display additions
Collar positions are stock distances from the N end (see `marking_table.csv`). Every socket collar has a raised chevron. Fit it
with the **chevron pointing toward the C-terminus**, so the keyed pegs come out the right way round.

| Addition | Collar | Stock position | Rotate the socket/flag toward |
|---|---|---|---|
| F02 N-cap (blue) | – | slide over 0–9 mm, until it nearly touches the 153 mark | – |
| F03 C-cap (red) | – | slide over 1991–2000 mm | – |
| F06 Cys205 | green USC | 1050 mm (residue 205 mark, centred) | see `VALIDATION.md` §4 hints |
| F06 Cys220 | green USC | 1350 mm (residue 220 mark, centred) | see hints |
| F05 sugar tether 1 | gray USC | 736.5 mm (between 189 and 190) | toward the sugar pocket |
| F05 sugar tether 2 | gray USC | 1464 mm (between 225 and 226) | toward the sugar pocket |
| F07 "190 HELIX" | black USC | 780 mm (between 191 and 192) | open side of the fold |
| F07 "220 LOOP" | black USC | 1380 mm (between 221 and 222) | open side of the fold |

* **Cys pegs:** press the yellow sulfur ball onto the gray body (or use the one-piece version with a painted ball). Push the
  D-peg into the green collar's socket; it only fits one way.
* **Sugar (F05):** push both tether pegs into two loose gray collars first. Snap the 190-side collar onto the rod at its mark,
  swing the sugar into the pocket between the 190-helix and 220-loop, then snap the second collar on. If it binds, take
  the second peg out, snap that collar on alone, and reinsert the peg. A drop of CA glue PLA-to-PLA in a socket is fine
  **after** final checks. Never glue anything to the backbone.
* **Tags (F07):** push the tag peg into a black collar, then turn the flag so the text is readable and nothing touches.
* **Future approved side chains (F08/F10):** generate them with `scripts/opus/sidechain_tool.py`. Clip a USC in that residue's
  **property colour** centred on its mark and push the piece in. The backbone does not need to be refolded.

## 8. Final inspection (before impound)
- [ ] Only gray rod, collars, caps and approved additions on the model. **No jig, comb or reference parts.**
- [ ] OD 7.5–12.5 mm at the tightest bends (calipers).
- [ ] Blue cap at 153, red cap at 252.
- [ ] Every displayed side chain has the correct property colour at its Cα (yellow/white/red/blue/green).
- [ ] Landmark distances within tolerance. Right-handed helix.
- [ ] Judge test: pick the model up and rotate it fully. Nothing moves or falls off (rule 3.Part I.g).
- [ ] Model fits inside a 50 cm cube (it is about 25 × 17 × 12 cm).
- [ ] Legend printed on 8.5 × 5.5 in with headings *What is displayed?*, *How is it displayed?*, *Why is it displayed?*,
      with one row per feature (including clip/collar meaning and every approved F08/F10 addition).
