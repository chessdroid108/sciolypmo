# Tuesday Material Testing Protocol (T1–T6)

**When:** Tuesday, Dec 8 (immediately when backbone candidate materials arrive, BEFORE printing Queue B).  
**Time needed:** ~20 minutes.  
**Tools:** Digital calipers, `PRINT_FIRST/A01_fit_coupons_and_bend_gauge_PLA.3mf` (printed), `PRINT_FIRST/A02_fit_coupon_clips_PETG.3mf` (printed), `PRINT_FIRST/A07_model_F06_cysteines_and_peg_PLA.3mf` (printed — use the universal peg blank to test the hex socket!).

> **Status:** Physical Tests **T1–T4 completed** on aluminum armature wire inside `10 mm` silicone tubing wrapped with gray self-fusing silicone tape (`11.3–11.9 mm` straight OD, `~11.8 mm` bent OD, negligible springback). Queue B and Dev's consolidated `.3mf` have been rebuilt for `OD11p8mm` (`--backbone-od 11.8 --saddle-clearance 0.35 --clip-clearance -1.00 --endcap-clearance 0.40 --mandrel-springback 0.98`). **Open physical checks still pending:** optional `O1` PETG micro-fit strip (`10.4–11.3 mm` chamfered), T5 closed-sleeve endcap push-on force, and T6 `3.25 mm` hex-socket peg fit once `P3` prints. See [DEV_PRINT_MANIFEST.md](DEV_PRINT_MANIFEST.md).

---

## Rapid Test Matrix (Pass/Fail & Parameter Mapping)

| Test | What to Measure | Pass Criterion | Parameter Decided for `REBUILD.md` |
|---|---|---|---|
| **T1 — Diameter Compliance (`R2 3.Part I.a`, `R3 Q3`)** | Measure candidate stock OD with calipers at **≥ 10 spots** along a 30+ cm test piece (including over any gray sleeving/covering). | **Every measurement strictly `7.5–12.5 mm`** (ideal target `9.5–10.5 mm`). Outside this range = competition construction violation. | Record mean OD → `--backbone-od` |
| **T2 — Bend Radius, Ovalization & Springback** | Wrap a scrap end `180°` around the compact bend gauge (`A01`) mandrels `R10 → R8.5 → R7.5` (`10 mm` OD rod requires inner radius `Ri ≈ 8.3 mm` at tightest turn `ARG 224` and `7.9 mm` at `190-Helix`). Measure OD at the bend apex with calipers and read the relaxed angle off the `15°` base ticks after letting go. | Bends cleanly around **`Ri = 8.5 mm`** (ideally `7.5 mm`) with **no kink**, no tube splitting, and apex OD stays **`≥ 7.5 mm`** (and `≤ 12.5 mm`). Compute springback factor `= 180° / (360° - relaxed_angle)` or roughly `0.90` for moderate springback (`~15–20°` rebound), `0.85` for high springback (`~25–35°`), `0.95` for dead-soft wire (`< 10°`). | `--mandrel-springback` (default `0.90`) |
| **T3 — Open U-Saddle Clearance (Jig Fit)** | Press the chosen stock into the 3 PLA U-saddles (`+0.15, +0.35, +0.55 mm`) on the closest diameter bar (`D8`, `D10`, or `D12`) of `A01`. | Rod drops in with light finger pressure, holds position with `< 0.3 mm` lateral wobble, and lifts straight up with zero snagging. | `--saddle-clearance` (default `0.40`) |
| **T4 — Snap C-Clip Fit (PETG vs. PLA)** | Snap the stock into the PETG clips (`A02`: `+0.0, +0.2, +0.4 mm`) and PLA clips (`A01`: `+0.15, +0.35, +0.55 mm`). Repeat 10 snap/unsnap cycles and twist gently. | Snaps on cleanly by thumb, does not crack or deform permanently after 10 cycles, does not damage foam/silicone covering, and resists sliding/rotating under light judge handling. | `--clip-clearance` (default `0.25`) |
| **T5 — Endcap Retention Check** | Test the PLA clip/saddle diameter choice to verify snug friction fit (endcaps include 3 internal `0.6 mm` longitudinal grip ribs for zero-glue hold on silicone/foam/Gear Tie). | Snug hand push-on with no adhesive required. | `--endcap-clearance` (default `0.25`) |
| **T6 — Hex Socket / Peg Fit** | Push the printed `F04` universal peg blank (`A07`) into the `3.25 mm` hex socket on the left spine of the PETG coupon (`A02`). | Firm hand push-in, stays put when inverted/shaken, removable without pliers. *(If slightly loose on final assembly, a tiny drop of PLA-to-PLA CA glue in the socket—never on the backbone—is acceptable.)* | Confirms `F04/F05/F06` modular interface |

---

## Candidate Backbone Selection Checklist (Pick Winner on Tuesday)

Score each arriving candidate (heavy-duty Gear Tie spool, 10 mm foam-coated wire, 9.525 mm silicone-sheathed aluminum armature wire) on:
1. **Passes T1 (`7.5–12.5 mm` OD everywhere, straight and bent)** — mandatory gate.
2. **Passes T2 (`Ri ≤ 8.5 mm` without kinking or flattening below `7.5 mm`)** — mandatory for `ARG 224` and `190-Helix`.
3. **Holds shape under its own weight when picked up and rotated 360° (`R2 3.Part I.g`)** — test by forming a quick 20 cm U-bend and shaking gently.
4. **Primarily gray surface** (or clean gray covering already verified in T1).

Once you pick the winning material and record your 5 parameters (`--backbone-od`, `--saddle-clearance`, `--clip-clearance`, `--endcap-clearance`, `--mandrel-springback`), immediately run the single command in [REBUILD.md](REBUILD.md) and start printing Queue B!
