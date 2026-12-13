# XDS processing of the APS 19-ID/19-BM SBC ("APS1") data sets of the beamline example data

Raw frames without spatial-distortion correction, processed with an X-/Y-GEO_CORR table made from the frames of each sweep by bootstrap_geocorr.py. Columns as in the [XDS table of all beamline example data](../xds_table.md); XDS resolution: highest shell up to which CC1/2 is significant (*) in every shell, without a CC1/2 threshold; integrated to the detector edge, then cut by the xds-fast rules C1/C3 (see the notes); † = significant in all shells up to the detector edge.

| entry | PDB | PDB space group | PDB cell (a b c / α β γ) | PDB resolution (Å) | XDS space group | XDS cell (a b c / α β γ) | XDS resolution (Å) | ISa | CC1/2 highest shell (%) (shell, Å) | direct beam X Y (pixels, refined) | remark |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1u9c_1 | 1U9C | P 43 | 66.18 66.18 53.91 / 90 90 90 | 1.35 | P43 (78) | 66.17 66.17 53.92 / 90 90 90 | 50-1.29 | 13.87 | 13.2* (1.37-1.29) | 1538.7 1579.7 | db-h; merged with db-l, db-v (1u9c (merged)) |
| 1u9c_2 | 1U9C | P 43 | 66.18 66.18 53.91 / 90 90 90 | 1.35 | P43 (78) | 66.18 66.18 53.93 / 90 90 90 | 50-1.29 | 11.74 | 22.7* (1.37-1.29) | 1538.7 1579.8 | db-v; see 1u9c_1 |
| 1u9c_3 | 1U9C | P 43 | 66.18 66.18 53.91 / 90 90 90 | 1.35 | P43 (78) | 66.18 66.18 53.91 / 90 90 90 | 50-1.63 | 16.36 | 21.9* (1.73-1.63) | 1538.4 1579.8 | db-l; see 1u9c_1 |
| 1u9c (merged) | 1U9C | P 43 | 66.18 66.18 53.91 / 90 90 90 | 1.35 | P43 (78) | 66.18 66.18 53.91 / 90 90 90 | 50-1.26 |  | 12.3* (1.29-1.26) |  | XSCALE of db-l, db-h, db-v |
| 1vpa_1 | 1VPA | P 61 | 144.23 144.23 53.72 / 90 90 120 | 2.67 | P61 (169) | 144.21 144.21 53.71 / 90 90 120 | 50-2.10 † | 17.13 | 25.2* (2.23-2.10) | 776.8 769.5 |  |
| 1vpa_2 | 1VPA | P 61 | 144.23 144.23 53.72 / 90 90 120 | 2.67 |  |  |  |  |  |  | duplicate of 1vpa_1 (same frames inside allimgs.tbz) |
| 1vrg_1 | 1VRG | P 21 21 21 | 113.92 162.21 187.12 / 90 90 90 | 2.30 | P212121 (19) | 113.72 162.11 186.95 / 90 90 90 | 50-2.72 † | 13.84 | 90.1* (2.89-2.72) | 773.4 781.4 | sweep 6684_1_E1; merged with E2, E3, 6684_2 (1vrg (merged)) |
| 1vrg_2 | 1VRG | P 21 21 21 | 113.92 162.21 187.12 / 90 90 90 | 2.30 | P212121 (19) | 113.84 162.25 187.07 / 90 90 90 | 50-2.72 † | 13.50 | 85.9* (2.89-2.72) | 775.2 782.5 | sweep 6684_1_E3; see 1vrg_1 |
| 1vrg_3 | 1VRG | P 21 21 21 | 113.92 162.21 187.12 / 90 90 90 | 2.30 | P212121 (19) | 113.95 162.38 187.17 / 90 90 90 | 50-2.37 † | 15.67 | 30.1* (2.52-2.37) | 775.5 782.6 | sweep 6684_2; see 1vrg_1 |
| 1vrg_4 | 1VRG | P 21 21 21 | 113.92 162.21 187.12 / 90 90 90 | 2.30 | P212121 (19) | 113.76 162.16 187.02 / 90 90 90 | 50-2.68 † | 15.68 | 83.9* (2.84-2.68) | 775.4 782.5 | sweep 6684_1_E2; see 1vrg_1 |
| 1vrg_5 | 1VRG | P 21 21 21 | 113.92 162.21 187.12 / 90 90 90 | 2.30 |  |  |  |  |  |  | duplicate of 1vrg_1 (same frames inside allimgs.tbz) |
| 1vrg_6 | 1VRG | P 21 21 21 | 113.92 162.21 187.12 / 90 90 90 | 2.30 |  |  |  |  |  |  | duplicate of 1vrg_2 (same frames inside allimgs.tbz) |
| 1vrg_7 | 1VRG | P 21 21 21 | 113.92 162.21 187.12 / 90 90 90 | 2.30 |  |  |  |  |  |  | duplicate of 1vrg_3 (same frames inside allimgs.tbz) |
| 1vrg_8 | 1VRG | P 21 21 21 | 113.92 162.21 187.12 / 90 90 90 | 2.30 |  |  |  |  |  |  | duplicate of 1vrg_4 (same frames inside allimgs.tbz) |
| 1vrg (merged) | 1VRG | P 21 21 21 | 113.92 162.21 187.12 / 90 90 90 | 2.30 | P212121 (19) | 113.76 162.16 187.02 / 90 90 90 | 50-2.37 † |  | 31.9* (2.43-2.37) |  | XSCALE of E1, E2, E3 (MAD series, Friedel pairs merged) and 6684_2 |
| 2fm1_1 | 2FM1 | P 21 21 21 | 95.61 100.41 149.65 / 90 90 90 | 2.25 | P212121 (19) | 95.57 100.45 149.60 / 90 90 90 | 50-2.15 | 18.73 | 10.0* (2.28-2.15) | 777.4 769.8 | sweep 9850_2; merged with 9850_1, _3, _4 (2fm1 (merged)) |
| 2fm1_2 | 2FM1 | P 21 21 21 | 95.61 100.41 149.65 / 90 90 90 | 2.25 | P212121 (19) | 95.56 100.41 149.46 / 90 90 90 | 50-2.16 | 22.91 | 25.7* (2.29-2.16) | 777.1 769.8 | sweep 9850_1; see 2fm1_1 |
| 2fm1_3 | 2FM1 | P 21 21 21 | 95.61 100.41 149.65 / 90 90 90 | 2.25 | P212121 (19) | 95.43 100.33 149.25 / 90 90 90 | 50-2.18 | 23.59 | 24.1* (2.32-2.18) | 776.9 769.9 | sweep 9850_4; see 2fm1_1 |
| 2fm1_4 | 2FM1 | P 21 21 21 | 95.61 100.41 149.65 / 90 90 90 | 2.25 | P212121 (19) | 95.55 100.35 149.55 / 90 90 90 | 50-4.61 | 14.13 | 72.3* (4.88-4.61) | 776.3 771.1 | sweep 9850_5 (535 mm header, 1.5 deg frames): low resolution; not merged |
| 2fm1_5 | 2FM1 | P 21 21 21 | 95.61 100.41 149.65 / 90 90 90 | 2.25 | P212121 (19) | 95.74 100.78 150.12 / 90 90 90 | 50-1.98 † | 20.74 | 62.5* (2.11-1.98) | 777.8 769.6 | sweep 9850_3; see 2fm1_1 |
| 2fm1_6 | 2FM1 | P 21 21 21 | 95.61 100.41 149.65 / 90 90 90 | 2.25 | P212121 (19) | 95.36 100.25 149.24 / 90 90 90 | 50-4.57 | 14.54 | 18.7* (4.84-4.57) | 781.1 771.1 | sweep 9850_6 (535 mm header, 1.5 deg frames): low resolution; not merged |
| 2fm1 (merged) | 2FM1 | P 21 21 21 | 95.61 100.41 149.65 / 90 90 90 | 2.25 | P212121 (19) | 95.43 100.33 149.25 / 90 90 90 | 50-1.99 † |  | 78.6* (2.04-1.99) |  | XSCALE of 9850_1 to _4 |
| 2fno_1 | 2FNO | C 1 2 1 | 110.20 50.26 117.66 / 90 115.72 90 | 2.00 | C2 (5) | 111.47 50.73 118.38 / 90 115.452 90 |  | 1.86 |  | 777.0 769.4 | NOT USABLE: split/multiple crystal (no clean lattice even in 10-deg wedges); statistics of the best 2FNO sweep |
| 2fno_2 | 2FNO | C 1 2 1 | 110.20 50.26 117.66 / 90 115.72 90 | 2.00 |  |  |  |  |  |  | NOT USABLE: split/multiple crystal; integrated with ISa 1.4, cell unstable |
| 2fno_3 | 2FNO | C 1 2 1 | 110.20 50.26 117.66 / 90 115.72 90 | 2.00 |  |  |  |  |  |  | NOT USABLE: split/multiple crystal; integrated with ISa 1.5, cell drifts (a 110 -> 118 A) |
| 2fno_4 | 2FNO | C 1 2 1 | 110.20 50.26 117.66 / 90 115.72 90 | 2.00 |  |  |  |  |  |  | NOT USABLE: split/multiple crystal; IDXREF indexes 10 %, not integrated |
| 2fno_5 | 2FNO | C 1 2 1 | 110.20 50.26 117.66 / 90 115.72 90 | 2.00 |  |  |  |  |  |  | not processed: 10 test frames (T2664_1) |
| 3gse | 3GSE | C 1 2 1 | 84.19 77.00 70.41 / 90 90.39 90 | 2.28 | C2 (5) | 84.33 76.97 70.41 / 90 89.689 90 | 50-1.78 | 17.46 | 12.0* (1.89-1.78) | 1553.1 1528.6 | ice rings excluded |

## Notes

- **Detector.** All frames are raw SMV/d*TREK frames from the APS SBC "APS1" 3×3-module fibre-optic-taper CCD, without spatial-distortion correction.
  - Each module image is warped (taper pincushion) and misplaced by up to about 10 % of the detector width.
  - The header always says "APS1 in 435", although the distortions differ: 19-ID (1U9C, 1VRG) and 19-BM (2FM1, 1VPA, 2FNO) are different detectors, and 3GSE shows yet another distortion.
- **Distortion tables.** For every sweep, the X-/Y-GEO_CORR table was made from its own frames by `bootstrap_geocorr.py`, starting from the XDS.INP given here. No stored table was used.
  1. Spots are found on all frames; those on the central module are indexed.
  2. Per module, observed and predicted spots are matched in x, y and rotation angle, from coarse to fine tiles.
  3. XDS runs with the table, then guarded fine updates from CORRECT's DX-/DY-CORRECTIONS.cbf follow.
  4. The table is expressed in the geometry of the given XDS.INP.

  XDS reads X-/Y-GEO_CORR only with `DETECTOR=PILATUS`; units are 1/100 pixel, and corrected = raw + value.
- **Headers.** Header distances are wrong for 19-BM: the true distance is the header value × 0.746. The headers have no beam position, and their cell and space group are a template. The XDS.INP files given here contain refined values.
- **Several sweeps of one crystal.** The sweeps were scaled with REFERENCE_DATA_SET: all sweeps against the sweep with the highest ISa, then that sweep against the best of the others. They were then merged with XSCALE, using CORRECT's output at the full resolution range.
- **Duplicates.** 1VPA_2 and 1VRG_5–8 are the same frames as 1VPA_1 and 1VRG_1–4 (nested in `allimgs.tbz`).
- **2FNO.** Not usable: even 10° wedges do not index into one clean lattice, the spots are streaked, and ISa is ≤ 1.9 in every sweep. The bootstrap stops at the central-module indexing.
- **Resolution columns.** All data were integrated to the detector edge (`INCLUDE_RESOLUTION_RANGE=50 0`). The limit was then set by CC½ significance (*) only, with no CC½ threshold, following the xds-fast rules:
  - C1: cut at the first shell without `*`, rerun CORRECT, repeat.
  - C3: one trial halfway into the cut shell, kept only if all shells stay starred.

  Merges were cut the same way. † means CC½ is significant in every shell up to the detector edge, so the data extend at least that far. This is not an optimised cutoff: that should come from paired refinement, and several data sets may need an anisotropic cutoff; both are beyond the scope of this table.
- **Reproducing.** Per data set, `XDS.INP` is given. Link the frames to `frames/`, run `python3 bootstrap_geocorr.py XDS.INP` to make GX.cbf/GY.cbf, then `xds_par`.
  - DIALS users can use GX/GY as lookup maps with the opposite sign: dx = −GX/100, dy = −GY/100 pixels. This route has not been tested.
