# XDS processing of raw APS SBC ("APS1") CCD frames

These are XDS inputs for the APS 19-ID/19-BM SBC data sets in the beamline example data, plus a script that makes the detector's distortion tables from the frames.

The frames are raw: no spatial-distortion correction was applied. The detector has 3×3 fibre-optic-taper modules. Each module image is warped (pincushion) and misplaced by up to about 10 % of the detector width. With a distortion table (X-/Y-GEO_CORR), XDS indexes and integrates them normally; without one, most of these data sets could not be processed.

**Contents**
- `aps_sbc_table.md` / `.tsv`: results, in the same columns as the [XDS table of all beamline example data](../xds_table.md). Notes are at the end.
- `bootstrap_geocorr.py`: makes `GX.cbf` and `GY.cbf` (the X-/Y-GEO_CORR tables) from a data set's `XDS.INP` and its frames, then stops. It needs python3 with numpy, scipy and fabio, plus XDS.
- `datasets/<entry>/XDS.INP`: one per table entry. The geometry is our refined one, and the resolution limit is the final one.
- `datasets/<ds>_merged/XSCALE.INP`: how the sweeps of one crystal were merged.

**To reproduce one data set**
```
cd datasets/<entry>
ln -s /path/to/the/frames frames      # or edit NAME_TEMPLATE_OF_DATA_FRAMES
python3 ../../bootstrap_geocorr.py XDS.INP
xds_par
```

Several sweeps of one crystal use REFERENCE_DATA_SET to keep their indexing consistent. On a first pass a reference may not exist yet; XDS then only warns. Run CORRECT again once all sweeps are done, then XSCALE. We scaled the merges from CORRECT's output at INCLUDE_RESOLUTION_RANGE=50 0, then set their limit.

**How the tables are made** (`bootstrap_geocorr.py -h`)
1. Find spots on all frames, without any table.
2. Index the spots of the central module, which is the least distorted.
3. Predict all reflections. Per module, from coarse to fine tiles, find the shift between observed and predicted spots. Pairs are matched in x, y and rotation angle together, which avoids locking onto neighbouring lattice spots.
4. Run XDS with the table, and estimate the table again with the refined geometry.
5. Make guarded fine updates from CORRECT's DX-/DY-CORRECTIONS.cbf.
6. Express the table in the geometry of the given XDS.INP, and check it with one XDS run.


**Conventions**
- XDS reads X-/Y-GEO_CORR only with `DETECTOR=PILATUS`.
- Units are 1/100 pixel, full detector size, and corrected = raw + value.
- DIALS lookup maps (`lookup.dx/lookup.dy`) use the opposite sign: dx = −GX/100, dy = −GY/100 pixels. dxtbx has no format class for these frames.

**Resolution.** Each data set was integrated to the detector edge, then cut by CC½ significance (*) only, with no CC½ threshold. This follows the rules of the xds-fast procedure:
- C1: cut at the first shell without `*`, rerun CORRECT, repeat.
- C3: one trial halfway into the cut shell, kept only if all shells stay starred.

This is not an optimised cutoff; that should come from paired refinement, possibly anisotropic.
