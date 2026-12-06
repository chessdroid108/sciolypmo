# Opus manufacturing package — Protein Modeling C pre-build (3UBE chain A 153–252)

Branch `opus/manufacturing`, created from approved baseline `e67abdab93366a37779d0551213b9a30d59b5915`.
Independent implementation: the Neon branch's later work was not inspected. Neon baseline files are read-only inputs.
Target: **StuySO, Saturday 2026-12-12 (national-level rules and scoring expectations).**

Status labels used throughout: **[NUMERIC]** = computed and checked in code; **[PHYSICAL – NOT DONE]** = needs a real print/fit/bend test.
No printing, purchasing or physical testing has been done.

---

## 1. What is in the package

| Deliverable | Files | Notes |
|---|---|---|
| Registration-optimal backbone centreline | `data/opus/centerline_R*.csv`, `centerline_metrics.json`, `scripts/opus/centerline.py` | Exact 1980 mm rod, 20 mm marks, bend radius R = 8–20 mm |
| 1. Folding jig (2 parts) | `exports/opus/jig/jig_base_OD10p0.{stl,3mf}`, `jig_bridge_OD10p0.{stl,3mf}` | Station-post jig: 81 saddles, lifts straight off |
| Jig station table | `data/opus/jig_stations.csv`, `data/opus/jig_frame_transform.json` | Per-residue support, position, notch error |
| 2. Physical reference | `exports/opus/aids/reference_half_scale_trace.*` (~10 g) | Hand-held 0.5× trace, same orientation as the jig |
| Dimensional inspection views | `docs/opus/inspection/template_1to1_tabloid.pdf`, `landmark_checks.csv` | True 1:1 top/front/side, 11×17 in |
| 3. Display additions F02–F07 | `exports/opus/hardware/`, `exports/opus/display/` | Endcaps, collars, sugar (2 variants), Cys pegs, tags |
| F08–F10 placeholders | `scripts/opus/sidechain_tool.py` (generator only; no residue chosen) | Prints any **student-approved** side chain onto the socket system |
| 4. Attachment hardware + coupons | `exports/opus/coupons/` (8/10/12 mm), `hardware/USC_*` | Bore, saddle, clip, socket/peg and bend-radius coupons |
| Construction aids | `exports/opus/aids/marking_comb_OD10p0.*` | Puts 10 residue marks per 200 mm section |
| 5. Manufacturing files | STL + 3MF per part, arranged plates `exports/opus/plates/P*.3mf`, source `scripts/opus/*.py` | All parametric on measured OD |
| Print manifest | `docs/opus/PRINT_MANIFEST.md`, `data/opus/slice_results.json` | Actual slicer outputs (PrusaSlicer, see §5) |
| 6. Assembly instructions | `docs/opus/ASSEMBLY_INSTRUCTIONS.md`, `docs/opus/marking_table.csv` | Folding order, removal, attachment, inspection |
| 7. Validation | `docs/opus/VALIDATION.md`, `data/opus/jig_validation_OD10p0.json`, `tests/opus/` | Numerical only |
| Renders | `renders/opus/*.png` | Assembly, saddle close-up, plan view, hardware, charts |

Rebuild everything for the measured backbone OD (about 15 minutes):

```bash
cd scripts/opus
python build_all.py --od 9.6 --skip-centerline        # use the caliper-measured OD
python build_all.py --od 9.6 --radius 15 --skip-slice # only if the bend gauge fails at R 12.5
python make_docs.py && cd ../.. && python -m pytest tests/opus
```

Coupon-tuned fit values live in `DEFAULT_PARAMS` (`scripts/opus/common.py`): `fit_clearance_mm` (saddles, endcaps),
`clip_interference_mm` (collars), and `SOCKET_CLR` in `hardware.py` (pegs).

## 2. Design summary

**The length/registration problem, solved directly [NUMERIC].** A rod that is exactly 1980 mm between the 153 and 252 marks, with a
finite bend radius, can't put every 20 mm mark on its Cα. Instead of blending curves, `centerline.py` models the rod as 991
inextensible 2 mm links and minimises mark→Cα distance with a hard bend-radius limit. At R = 12.5 mm (inner radius 7.5 mm for a
10 mm rod), the mark error is **1.08 mm RMS / 2.44 mm max**, versus 3.57 / 7.48 mm for the shared-spec length-matched curve.
Uniform 20 mm marks are kept (rule scale), and there is no excess stock.

**The bend radius is the decisive physical unknown.** Registration stays at about 1 mm up to R ≈ 12.5 mm, then collapses: R = 15
gives an 11 mm max error and R = 17.5 makes the rod touch itself. That is why the bend-radius gauge is coupon #1.

**Station-post folding jig.** Each reachable residue gets one short open saddle on a slender post:
* **Base** (51 saddles) holds the lower β-sheet layer from below. A removable **bridge** (30 hanging saddles) drops onto three
  alignment-tower pins and holds the upper layer from above. 19 residues are shaped freely, never more than 3 in a row (80 mm of rod).
* Each saddle trough follows the designed bend locally. It has capture flares, a V notch over the exact mark position, and the
  residue number engraved on its wall.
* Every saddle wall is a vertical plane, so all parts print **without supports**, and the folded model lifts **straight up** out
  of every saddle at once. Verified: 0 of 31,696 rod-surface rays hit the jig. Base and bridge never interfere, and the bridge
  lowers cleanly over the base.
* Orientation was chosen by searching 600 view directions for the most reachable stations. Post feet are kept inside a 236 mm
  square, so both parts fit the P1S (230 × 230 mm footprint).
* Only open channels exist; nothing traps the rod, and no printed material stays on the model.

**Universal attachment system (future additions without touching the backbone).** Every display addition ends in the same keyed
Ø4 mm D-peg, which plugs into a 7 mm universal socket collar (USC) clipped on the rod. The collar colour at a Cα is the rule
3.Part I.d property colour. Side chains approved later (F08/F10) are generated from 3UBE coordinates by
`sidechain_tool.py --residue N --approved-by "..."`. Each prints in about 10 minutes and clips onto the finished model.

## 3. National-level rubric coverage (StuySO 12 Dec)

Sources: rules R2 4.b.iii (national: ~30 % of pre-build score from key side chains explaining stabilising interactions) and the
sponsor example rubric (`exampleScoringRubric.pdf`, illustrative only, written for Top7/1QYS). That rubric gives ~31 points to
structure features (endcaps present and **positioned**, helices present / turn count / **handedness**, strands present, aligned and
correct length) and up to 9 points to creative additions (hydrophobic-core side chains 1 pt each up to 5; salt bridges 2 pts each up to 4).

| Rubric element (3UBE analogue) | Coverage in this package | Status |
|---|---|---|
| Blue N-cap present, correct position | F02 cap. Jig fixes 154 onward; 153↔252 caliper target 23.3 mm | Ready |
| Red C-cap present, correct position | F03 cap. 252 is a free station → template + caliper check | Ready (check by hand) |
| α-helix present (190-helix 187–196), turns, right-handed | 8 of 10 helix residues held; design marks keep all-positive Cα dihedrals | Ready |
| β-strands present, aligned into sheets, correct lengths | Base holds the lower sheet, bridge the upper; strand-span caliper targets | Ready |
| Tertiary fold / scale | 1.05 mm RMS notch→Cα; exact 2 cm/aa | Ready (physical check) |
| Functional feature: sialic-acid sugar | F05 full chain M (or SIA4 only), two tethers into the pocket | Ready; **variant choice pending** |
| Functional feature: 190-helix / 220-loop labels | F07 tags | Ready |
| Quaternary/disulfide Cys205, Cys220 | F06 sulfur-tipped pegs, green collars | Ready |
| **Key side chains explaining stabilising interactions (national ~30 %)** | Only Cys205/220 approved. **No hydrophobic-core, salt-bridge or sialic-acid-binding side chains are selected** | **GAP – student review required** |
| Property colour on Cα of every displayed side chain | Collars in the property colour; yellow/green PLA delivery unconfirmed | Fallback: paint marker |
| Legend 8.5×5.5 in, three exact headings | Neon draft; must add rows for socket collars and any F08/F10 additions | **Student update required** |

### Items flagged for student review before Dec 12

1. **F08/F10 side-chain selection (largest national-level scoring gap).** Students choose hydrophobic-core residues, salt-bridge pairs
   and/or sialic-acid-binding residues from the official study materials and JUDE. Then run `sidechain_tool.py` for each (it records
   who approved it). It also reports clearance to the rest of the fold. Add a legend row and a property-coloured collar for each.
2. F05 variant: full four-sugar chain M (matches Module 3 Fig. 7-2; 19 g plate) or SIA4 only.
3. Legend wording for attachment hardware. Suggested: "Gray/black clips — mounting clips only; they are not property markers."
4. Coach sign-off that a removable printed folding jig is acceptable (rules audit: not prohibited; spirit-of-the-rules note).
5. Students perform the folding themselves and can explain every feature (R1 rule 4).

## 4. Assumptions and unresolved physical constraints

* Backbone OD, stiffness, springback and minimum bend radius are unmeasured. Files are built for a 10.0 mm OD; rebuild with the
  measured value.
* The jig assumes centreline R = 12.5 mm. If the rod can't reach it, rebuild with `--radius` and accept a larger error (§2).
* Bambu Lab P1S, 0.4 mm nozzle, PLA default, existing gray PETG optional for collars. No purchases.
* Bed: 256 mm nominal. Parts are kept inside a 236 mm square for brim/skirt and the front-left exclusion zone; confirm in Bambu Studio.

## 5. Slicing (actual outputs) and print requirements

Bambu Studio could not be downloaded in this build environment (GitHub release downloads are blocked). **All 14 plates were actually
sliced** with PrusaSlicer 2.7.2 CLI using `scripts/opus/slicer/p1s_equiv_pla.ini` (P1S bed, accelerations, speeds, 21 mm³/s PLA
volumetric limit). Re-slice in Bambu Studio with the stock P1S profiles before printing. Full table: `PRINT_MANIFEST.md`.

| Group | Time | Filament |
|---|---|---|
| Coupons P01–P03 | ~3.0 h | 85 g |
| Jig base P04 / fast P04F (0.28 mm) | 13.1 h / 9.8 h | 295 g |
| Jig bridge P05 / fast P05F | 6.3 h / 4.8 h | 143 g |
| Comb + half-scale reference P06 | 2.6 h | 51 g |
| All model additions P07–P12 | ~1.8 h | 29 g |
| **Standard set total** | **~26.9 h** | **~606 g** |

Low-filament fallback: print the base only (295 g) and shape the upper layer against the 1:1 templates and half-scale reference.
This gives up the bridge's 30 held stations.

## 6. Physical tests still required (none performed)

| # | Test | Pass criterion | Decides |
|---|---|---|---|
| T1 | Caliper OD at ≥10 points on the real stock | 7.5–12.5 mm everywhere (rule); record mean | `--od` for rebuild |
| T2 | Bend-radius gauge: wrap 180° around mandrels Ri 5/6.5/7.5/8.5/10 | Reaches Ri = 12.5 − OD/2 with no kink and OD ≥ 7.5 mm at the bend (calipers); record springback from the 15° ticks | Keep R 12.5 or rebuild with `--radius` |
| T3 | Bore gauge | Endcap clearance that slides on firmly | `fit_clearance_mm` |
| T4 | Saddle coupon (0.20 / 0.35 / 0.60) | Rod drops in by hand, lifts out freely, < 0.3 mm side play | `fit_clearance_mm` |
| T5 | Clip coupons, PLA vs PETG (0.3 / 0.6 / 0.9) | Snaps on by thumb, no cracking after 10 cycles, doesn't spin under a light twist | `clip_interference_mm`, material |
| T6 | Socket/peg coupon (0.15 / 0.25 / 0.35) | Push fit by hand, holds when inverted, removable | `SOCKET_CLR` |
| T7 | First jig print: drop rod into 5 saddles | Seats with mark under notch ±1 mm | Go/no-go for full folding |
| T8 | Full fold, then lift out | Lifts straight up with no snagging; landmark distances within table tolerance after removal (springback) | Model acceptance |
| T9 | Sugar mount trial | Both tethers seat with collars between the listed marks | F05 fit |
| T10 | Judge handling | Pick up and rotate 360° with nothing shedding or shifting | Rule 3.Part I.g |

## 7. Suggested schedule to StuySO (Sat Dec 12)

| Day | Printer | People |
|---|---|---|
| Sun 6 | P01–P03 coupons (~3 h) | T1–T6 → rebuild with measured OD (15 min) |
| Sun 6 night → Mon 7 | P04 base (13 h; or P04F 9.8 h) | Cut rod to 2000 mm, mark with comb (§ASSEMBLY 2) |
| Mon 7 night | P05 bridge (6.3 h) | Students finalise F08/F10 selections + legend |
| Tue 8 | P06 comb/reference, P07–P12 additions (~4.5 h), approved F08 pieces | T7 on base |
| Wed 9 – Thu 10 | spares / reprints | Fold (T8), remove, verify, attach |
| Fri 11 | — | Final inspection, legend print, T10, pack |

## 8. Self-audit

* **Ran:** centreline optimisation (6 radii); jig orientation search, per-station construction with exact clearance and ray
  extraction checks; mesh validity; PrusaSlicer slicing of all plates; `pytest tests/opus` and `tests/neon`.
* **Not run:** Bambu Studio slicing; any physical print, fit or fold; any review of residue-specific biology (out of scope).
* **Reviewer should check first:** T2 bend radius (everything depends on it); free C-terminal station 252 and N-terminal 153
  positioning; whether the 30-station bridge is worth 6 h and 143 g versus base only; F05 tether collars sit between marks, not on them.
