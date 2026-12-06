# Opus print manifest (component level)

Slicer: PrusaSlicer 2.7.2 (Ubuntu noble package) CLI, profile scripts/opus/slicer/p1s_equiv_pla.ini.  
**Limitation:** Bambu Studio unavailable offline in this environment; estimates use P1S-equivalent limits.  
Times/masses below are real slicer outputs for these exact meshes with that profile (0.20 mm, 2 walls, 15 % gyroid unless noted). They are not Bambu Studio numbers; expect roughly +/-15 %.

Plate 3MFs (arranged, slicer-ready geometry) are in `exports/opus/plates/`; per-part STL/3MF in `exports/opus/{jig,hardware,display,coupons,aids}/`.

| Plate | Priority | Contents (qty) | Material / colour | Supports | Est. time | Filament | Role |
|---|---|---|---|---|---|---|---|
| P01 | 1 | coupon_bend_radius_gauge.stl x1<br>coupon_bore_gauge_D8.stl x1<br>coupon_bore_gauge_D10.stl x1<br>coupon_bore_gauge_D12.stl x1<br>coupon_socket_peg.stl x1 | PLA / any (white/gray) | none | 1h 52m 23s | 57.42 g | construction aid / test |
| P02 | 1 | coupon_saddle_D8.stl x1<br>coupon_saddle_D10.stl x1<br>coupon_saddle_D12.stl x1<br>coupon_clip_D8.stl x1<br>coupon_clip_D10.stl x1<br>coupon_clip_D12.stl x1 | PLA / any (white/gray) | none | 59m 36s | 25.82 g | construction aid / test |
| P03 | 1 | coupon_clip_D8.stl x1<br>coupon_clip_D10.stl x1<br>coupon_clip_D12.stl x1 | PETG / gray PETG | none | 6m 28s | 2.28 g | construction aid / test |
| P04 | 2 | jig_base_OD10p0.stl x1 | PLA / any one colour (gray/white) | none | 13h 11m 43s | 295.1 g | construction aid (removed before impound) |
| P05 | 2 | jig_bridge_OD10p0.stl x1 | PLA / any one colour, contrasting with base | none | 6h 16m 21s | 142.49 g | construction aid (removed before impound) |
| P04F | 2 | jig_base_OD10p0.stl x1 | PLA / same as P04 (choose P04 or P04F) | none | 9h 49m 8s | 299.24 g | construction aid (alternative) |
| P05F | 2 | jig_bridge_OD10p0.stl x1 | PLA / same as P05 (choose P05 or P05F) | none | 4h 46m 14s | 145.09 g | construction aid (alternative) |
| P06 | 2 | marking_comb_OD10p0.stl x1<br>reference_half_scale_trace.stl x1 | PLA / any | organic (auto) | 2h 36m 26s | 50.88 g | construction aid / reference (never impounded) |
| P07 | 3 | F02_endcap_N_blue_OD10p0.stl x2 | PLA / blue | none | 8m 47s | 3.16 g | model addition F02 |
| P08 | 3 | F03_endcap_C_red_OD10p0.stl x2 | PLA / red | none | 8m 46s | 3.15 g | model addition F03 |
| P09 | 3 | F05_sugar_chainM_full_green_OD10p0.stl x1<br>USC_universal_socket_collar_OD10p0.stl x3 | PLA / green (fallback white + green paint marker) | organic (auto) | 1h 12m 59s | 18.97 g | model additions F05, F04/F06 |
| P10 | 3 | F06_CYS205_sidechain_gray_OD10p0.stl x1<br>F06_CYS220_sidechain_gray_OD10p0.stl x1<br>USC_universal_socket_collar_OD10p0.stl x3 | PLA (collars may be PETG) / gray | organic (auto) + brim | 11m 58s | 3.18 g | model additions F05 mounts, F06 |
| P11 | 3 | F06_CYS205_sulfur_yellow_OD10p0.stl x1<br>F06_CYS220_sulfur_yellow_OD10p0.stl x1 | PLA / yellow (fallback paint marker) | none | 3m 4s | 0.53 g | model addition F06 |
| P12 | 3 | F07_tag_190_HELIX_black.stl x1<br>F07_tag_220_LOOP_black.stl x1<br>USC_universal_socket_collar_OD10p0.stl x2 | PLA / black (+white text, AMS or paint) | none | 8m 0s | 3.45 g | model addition F07 |

**Standard set total (P01-P12, excluding the optional fast jig variants P04F/P05F):** 26.9 h, 606 g.

## Per-model quantities (submitted model only)

| ID | Part | Qty on model | Colour (fallback) |
|---|---|---|---|
| F02 | N-terminus endcap | 1 | blue PLA |
| F03 | C-terminus endcap | 1 | red PLA |
| F04/F06 | Universal socket collar at Cys205, Cys220 (property collar = green) | 2 | green PLA (white PLA + green paint marker) |
| F06 | Cys side-chain body + sulfur atom | 2 + 2 | gray PLA + yellow PLA (paint the gray ball yellow) |
| F05 | Sialic-acid receptor analog, full chain M (or SIA4-only variant) | 1 | green PLA (white + green paint marker) |
| F05 | Tether socket collars (mounts, not property markers) | 2 | gray PLA or gray PETG |
| F07 | Landmark tag plates '190 HELIX', '220 LOOP' | 2 | black PLA, white raised text (AMS or white paint pen) |
| F07 | Tag socket collars | 2 | black PLA |
| F08-F10 | Pending student approval - generated on demand with `sidechain_tool.py` | 0 | property colour of each residue |

Construction aids (never impounded): jig base + bridge, marking comb, half-scale reference, all coupons.

## Colour fallbacks

* Yellow/green PLA not delivered: print green parts in white PLA and colour fully with a green paint marker; print sulfur balls in gray/white and colour yellow.
* No white for tag text: print tags in black only and dab the raised letter tops with a white paint pen.
* PETG unavailable for collars: PLA collars work if the clip coupon shows they snap on without cracking; otherwise use the 0.3 mm interference variant.
* Do not paint the gray backbone; paint only printed parts.
