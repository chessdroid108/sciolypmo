# Opus numerical validation

> Everything in this file is **numerical** (computed from the 3UBE coordinates and the exported meshes). **No physical print, fit, bend or folding test has been performed.** Physical tests required before production are listed in `README.md` section 6.

## 1. Continuous backbone path and residue-mark registration

Model: 1980 mm inextensible rod (2 mm links), 20 mm marks, min centreline bend radius R, optimised to minimise 3D distance between each mark and its C-alpha (`scripts/opus/centerline.py`).

| R centreline (mm) | inner R @10 mm OD | arc length (mm) | mark error RMS / p95 / max (mm) | along-arc drift max (mm) | min non-local centreline gap (mm) | air gap @12.5 mm OD |
|---|---|---|---|---|---|---|
| 8.0 | 3.0 | 1980.0 | 0.535 / 0.908 / 0.996 | 0.1 | 20.37 | 7.87 |
| 10.0 | 5.0 | 1980.0 | 0.72 / 1.191 / 1.348 | 0.2 | 20.06 | 7.56 |
| 12.5 | 7.5 | 1980.0 | 1.084 / 1.896 / 2.44 | 0.5 | 19.34 | 6.84 |
| 15.0 | 10.0 | 1979.997 | 2.818 / 7.213 / 11.157 | 5.001 | 18.14 | 5.64 |
| 17.5 | 12.5 | 1979.991 | 5.246 / 13.019 / 20.909 | 9.102 | 11.59 | -0.91 |
| 20.0 | 15.0 | 1979.988 | 7.22 / 16.976 / 24.564 | 30.699 | 9.07 | -3.43 |

Baseline (shared spec, length-matched blend): mark error RMS 3.57 / max 7.48 mm. At the design radius R = 12.5 mm the optimised rod improves this to RMS 1.084 / max 2.44 mm with the exact 1980 mm length (uniform 20 mm marks, no re-marking).

**Bend-radius requirement (key physical constraint):** registration is ~1 mm for R <= 12.5 mm but degrades sharply above ~13 mm (the tightest C-alpha turn, ARG224, has a 13.3 mm circumradius). At R = 17.5 mm the best rod self-contacts. The rod must reach centreline R <= 12.5 mm without its OD dropping below 7.5 mm.

## 2. Folding jig (OD 10.0 mm build)

| Check | Result |
|---|---|
| Stations held (base / bridge / free) | 51 / 30 / 19 |
| Free residues | 153, 159, 161, 171, 192, 195, 198, 202, 206, 208, 213, 217, 225, 226, 227, 237, 249, 251, 252 |
| Max consecutive free residues / longest unsupported rod span | 3 / 80.0 mm |
| Notch -> true C-alpha, held stations (RMS / max) | 1.047 / 2.44 mm |
| Min air gap jig <-> any other rod part @ measured OD + 0.4 mm | 2.47 mm |
| Same @ 12.5 mm rule-maximum OD | 1.42 mm |
| Own-trough clearance (min, nominal OD; polygonisation ~0.03 mm) | -0.033 mm |
| Lift model off base: rod-surface rays (+Z) hitting base | 0 of 31696 |
| Lift bridge off model: rod-surface rays (-Z) hitting bridge | 0 of 31696 |
| Base/bridge static overlap; lowering-path ray hits | 0.0 mm^3; 0 |
| Post tilt max / tilted posts | 10.0 deg / 2 |
| Base print envelope / fits P1S | [230.0, 230.0, 177.2] mm / True |
| Bridge print envelope / fits P1S | [230.0, 230.0, 145.6] mm / True |
| Base mesh: watertight / bodies / volume | True / 1 / 279.287 cm^3 |
| Bridge mesh: watertight / bodies / volume | True / 1 / 119.567 cm^3 |
| Folding order thread-under count (N->C / C->N / best middle-out) | 12 / 34 / 12 -> use N_to_C |
| Thread-under residues (recommended order) | 189, 190, 193, 194, 222, 224, 225, 243, 249, 250, 251, 252 |

Extraction is verified by casting rays from 16 points around the rod surface every 1 mm: a hit means a jig solid lies directly above (base) / below (bridge) the rod and would block a straight lift. Every saddle wall is a vertical plane by construction, so all saddles also print without supports.

## 3. Printable parts

| File | watertight | bodies | extents (mm) | volume (cm^3) |
|---|---|---|---|---|
| hardware/F02_endcap_N_blue_OD10p0 | True | 1 | [13.95, 13.95, 16.98] | 1.591 |
| hardware/F03_endcap_C_red_OD10p0 | True | 1 | [13.95, 13.95, 16.98] | 1.587 |
| hardware/F04_property_collar_OD10p0 | True | 1 | [11.62, 13.0, 4.0] | 0.19 |
| hardware/USC_universal_socket_collar_OD10p0 | True | 1 | [18.12, 13.0, 7.5] | 0.576 |
| display/F05_sugar_chainM_full_green_OD10p0 | True | 1 | [64.81, 78.0, 63.58] | 6.503 |
| display/F05_sugar_SIA4_only_green_OD10p0 | True | 1 | [44.32, 48.31, 62.2] | 2.528 |
| display/F06_CYS205_sidechain_gray_OD10p0 | True | 1 | [5.96, 9.1, 15.0] | 0.225 |
| display/F06_CYS220_sidechain_gray_OD10p0 | True | 1 | [8.95, 5.97, 15.12] | 0.224 |
| display/F07_tag_190_HELIX_black | True | 1 | [39.6, 11.0, 4.0] | 0.959 |
| display/F07_tag_220_LOOP_black | True | 1 | [39.6, 11.0, 4.0] | 0.959 |
| coupons/coupon_bore_gauge_D8 | True | 1 | [79.0, 21.0, 6.0] | 8.359 |
| coupons/coupon_saddle_D8 | True | 1 | [72.0, 18.0, 24.59] | 6.037 |
| coupons/coupon_clip_D8 | True | 3 | [44.0, 12.03, 4.0] | 0.503 |
| coupons/coupon_bore_gauge_D10 | True | 1 | [89.0, 23.0, 6.0] | 9.821 |
| coupons/coupon_saddle_D10 | True | 1 | [80.0, 20.0, 25.89] | 7.172 |
| coupons/coupon_clip_D10 | True | 3 | [49.66, 14.03, 4.0] | 0.599 |
| coupons/coupon_bore_gauge_D12 | True | 1 | [99.0, 25.0, 6.0] | 11.334 |
| coupons/coupon_saddle_D12 | True | 1 | [88.0, 22.0, 27.19] | 8.443 |
| coupons/coupon_clip_D12 | True | 3 | [55.3, 16.02, 4.0] | 0.695 |
| coupons/coupon_socket_peg | True | 2 | [45.0, 18.0, 10.0] | 3.53 |
| coupons/coupon_bend_radius_gauge | True | 1 | [220.0, 55.0, 16.0] | 37.39 |
| aids/marking_comb_OD10p0 | True | 1 | [206.0, 16.35, 8.18] | 17.996 |
| aids/reference_half_scale_trace | True | 1 | [103.75, 104.5, 75.03] | 12.492 |

Clip/coupon files with 2-3 bodies are intentional (separate small test pieces on one plate).

## 4. Display-addition placement

* F05_chainM_full tether to GAL1:C6: gray socket collar at stock 736.5 mm (between residues 189/190), tether 21.7 mm, clearance to other rod 18.1 mm.
* F05_chainM_full tether to SIA4:O1B: gray socket collar at stock 1464.0 mm (between residues 225/226), tether 18.0 mm, clearance to other rod 21.1 mm.
* F05_SIA4_only tether to SIA4:O1A: gray socket collar at stock 1460.0 mm (between residues 225/226), tether 24.2 mm, clearance to other rod 20.7 mm.
* F05_SIA4_only tether to SIA4:O9: gray socket collar at stock 655.5 mm (between residues 185/186), tether 9.5 mm, clearance to other rod 13.1 mm.
* F06_CYS205: green socket collar at stock 1050.0 mm; CA->CB at 88.8 deg to rod; prints with max 31.6 deg lean (no supports needed by geometry).
* F06_CYS220: green socket collar at stock 1350.0 mm; CA->CB at 77.7 deg to rod; prints with max 29.8 deg lean (no supports needed by geometry).
* F07_190_HELIX: black socket collar at stock 780.0 mm; best flag direction clearance 14.2 mm.
* F07_220_LOOP: black socket collar at stock 1380.0 mm; best flag direction clearance 16.5 mm.

Roll-alignment hints (socket/flag points toward this residue's C-alpha):

* F05 GAL1:C6: toward residue 158 (within 63.9 deg)
* F05 SIA4:O1B: toward residue 157 (within 26.0 deg)
* F06_CYS205: toward residue 210 (within 73.4 deg)
* F06_CYS220: toward residue 208 (within 5.0 deg)
* F07_190_HELIX: toward residue 198 (within 40.4 deg)
* F07_220_LOOP: toward residue 225 (within 95.2 deg)

## 5. Landmark caliper targets

| From | To | C-alpha target (mm) | design-rod marks (mm) | accept +/- (mm) |
|---|---|---|---|---|
| 153 | 252 | 23.3 | 23.6 | 5.0 |
| 187 | 196 | 65.9 | 66.4 | 5.0 |
| 153 | 190 | 74.7 | 75.4 | 5.0 |
| 153 | 220 | 106.2 | 106.7 | 8.0 |
| 190 | 220 | 72.3 | 73.0 | 5.0 |
| 205 | 220 | 152.6 | 153.3 | 8.0 |
| 164 | 169 | 89.8 | 88.6 | 5.0 |
| 175 | 184 | 154.6 | 155.0 | 8.0 |
| 229 | 237 | 136.4 | 137.0 | 8.0 |
| 242 | 247 | 88.7 | 88.8 | 5.0 |
| 169 | 220 | 195.9 | 194.8 | 8.0 |
| 175 | 220 | 191.6 | 192.7 | 8.0 |

Right-handed 190-helix check on the design marks (C-alpha pseudo-dihedrals 187-196): all positive.

