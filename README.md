# FAFB Hemilineage-Associated Tract (HAT) Pipeline

This repository builds standardized **Hemilineage-Associated Tract (HAT)** bundles from **FAFB (FlyWire `flat_783`)** neuron annotations registered to the `JRC2018U` template brain.

It is organized into a clean, minimal `./src` layout targeting the `FAFB_lineage_dev` output directory:

```text
.
├── README.md
└── src/
    ├── HAT_FAFB.py                         # Core hat_fafb class (download, register, dotprops, bundle extraction)
    ├── data/
    │   ├── stage1_status_summary.csv       # Stage 1 ledger (209 hemilineages: 197 done, 12 failed)
    │   ├── stage2_bundle_status.csv        # Stage 2 bundle ledger (197 hemilineages: bdr, nr, status, notes)
    │   └── hemilineage_summary.csv         # Reference table (197 hemilineages: type, centroid, radius, 3*RMSE)
    ├── stage1_download_register/
    │   ├── process_batch.py                # Batch download & register whole neurons and/or CBFs
    │   ├── process_single.py               # Single-hemilineage wrapper
    │   ├── check_status.py                 # Inspect Stage 1 completion/error counts
    │   └── reset_status.py                 # Reset Stage 1 status flags
    └── stage2_bundle_refinement/
        ├── grid_search_hat.py              # HPC parameter sweep (NBLAST discrimination + integrity)
        ├── refine_hat.ipynb                # Up-to-date manual curation & HAT refinement notebook
        ├── save_bundle_sym.py              # Mirror & combine HAT into symmetrical .pkl
        ├── save_bundle_nrrd.py             # Mirror, combine & voxelize HAT into .nrrd / .png
        └── slurm/
            └── bundle_search_1.sh ... 10.sh # SLURM batch scripts for grid_search_hat.py (all 197 hemilineages)
```

> **Note:** Original legacy folders (such as `local_putative_working_directory/` and `remote/`) were left untouched for reference. Also note that `.gitignore` currently ignores `*.csv`; adjust it (or use `git add -f`) if you plan to commit `src/data/*.csv`.

---

## What This Project Does

### Core Definitions
* **Whole neuron**: All `lod=3` FlyWire meshes belonging to a given `ito_lee_hemilineage`, optionally downsampled (default `downsampling_factor=10`), registered from `FLYWIRE` to `JRC2018U`.
* **CBF (Cell Body Fiber)**: The longest unbranched neurite from the soma for each neuron in the hemilineage, extracted with `navis.longest_neurite(neuron_meshes, reroot_soma=True)` and registered to `JRC2018U`.
* **HAT (Hemilineage-Associated Tract)**: The conserved, co-bundled core of CBFs across neurons of the same hemilineage (represented as a `navis` dotprop with `k=100`, `resample=0.38`). Points are kept only where enough same-hemisphere sibling neurons pass within a scaled bundle diameter.

### Pipeline Stages

#### Stage 1 — Download & Register Whole Neurons and CBFs
Scripts in `src/stage1_download_register/` use `hat_fafb.register_meshes()` to fetch `ito_lee_hemilineage` annotations from FlyWire (`flat_783`), download `lod=3` meshes, attach soma positions, extract CBFs, transform meshes into `JRC2018U`, and save voxelized `.nrrd` volumes + Z-projection `.png` previews. Stage 1 does **not** extract HAT bundles yet.

#### Stage 2 — Parameter Optimization, Refinement & Export
1. **Parameter Grid Search (`grid_search_hat.py` + `slurm/bundle_search_*.sh`)**: Sweeps `bundle_diameter_ratio` (`[0.3, 0.5, 0.8, 1.0, 2.0, 3.0, 5.0]`) × `neighbor_ratio` (`[0.1..0.9]`). Each candidate unmirrored HAT is scored via `navis.nblast_smart` against:
   * its own mirrored whole-neuron dotprop (`*_self_scores.csv`),
   * all other hemilineages' mirrored whole-neuron dotprops (`*_target_scores.csv`), and
   * point retention relative to the mirrored CBF (`integrity = hat.points.size / mirror_query_CBF.points.size`, `*_integrity.csv`).
2. **Manual Curation & Refinement (`refine_hat.ipynb`)**: Loads the grid-search CSVs, selects the parameter pair maximizing:
   $$\text{discrimination\_margin} = 2 \cdot s_{\text{self}} - \max(s_{\text{target}}) - 1$$
   $$\text{weighted\_margin} = \operatorname{clip}(\text{normalized\_margin},\, 0,\, 0.8) \times \operatorname{clip}(\text{integrity},\, 0,\, 0.5)$$
   (taking `argmax(weighted_margin[0:25])`, with `neighbor_ratio = max(optimal_nratio, 0.2)` and fallbacks `bdr=1, nr=0.5`), visualizes the bundle in 3D against `JRC2018U`, lets you manually override `(bundle_diameter_ratio, neighbor_ratio)`, and saves `{hemileage}_hat_bundles.pkl`.
   * **`refine_hat.ipynb` is the up-to-date manual refinement notebook** targeting `FAFB_lineage_dev` (using the `global_diameter` version of `src/HAT_FAFB.py`). The older 217 MB `HAT_FAFB.ipynb` in `local_putative_working_directory/lineage_mapping_EM/` targeted the legacy `FAFB_lineage` directory and contained one-off manual construction for edge-case hemilineages (`ALl1_ventral`, `DM3__prim`, `DM4__prim`, `LB0_posterior`, `MBp1`–`MBp4`, `SIPa1_dorsal`, `VPNd2`).
3. **Symmetrization & Voxel Export (`save_bundle_sym.py`, `save_bundle_nrrd.py`)**: Mirrors each `{hemileage}_hat_bundles.pkl` across `JRC2018U`, combines both hemispheres, and saves `{hemileage}_hat_bundles_sym.pkl` and `{hemileage}_hat_bundles.nrrd` (+ `.png`).

---

### How HAT Is Extracted from CBF (`src/HAT_FAFB.py`)

For each hemilineage, CBF dotprops (`k=100`, `resample=0.38`) are split by hemisphere (`side` column in `{hemileage}_meta.csv`) into clusters $C$:

1. **Pairwise distance**: For every point $p$ on query neuron $n_i \in C$ and every sibling neuron $n_j \in C\ (j \neq i)$, compute nearest-neighbor distance $d_{i,j}(p)$ via `n_i.dist_dots(n_j)[0]`.
2. **Per-neuron bundle diameter**:
   $$D_i = \min_{p \in n_i} \max_{j \neq i} d_{i,j}(p)$$
3. **Cluster median & global diameter** (improves left/right symmetry compared to per-neuron diameter):
   $$D_C = \operatorname{median}_{i \in C}(D_i), \qquad D_{\text{global}} = \operatorname{mean}_{C}(D_C)$$
4. **Point retention rule** (with `bundle_diameter_ratio` $= r_d$ and `neighbor_ratio` $= r_n$):
   $$\text{keep } p \in n_i \iff \sum_{j \neq i} \mathbf{1}\!\left[d_{i,j}(p) < D_{\text{global}} \cdot r_d\right] \ge \max(|C| \cdot r_n,\, 2)$$
5. **Combine**: Kept points and tangent vectors (`vect`) from all neurons and both hemispheres are combined via `navis.combine_neurons` into `{hemileage}_hat_bundles.pkl`.

> When `save=True`, `hat_bundle()` writes `bundle_diameter_ratio` and `neighbor_ratio` into `{hemileage}_attributes.json`.

---

### Output File Structure per Hemilineage

Each hemilineage gets its own folder under `<lineage_root>/<hemileage>/` (created lazily as stages run):

```text
<lineage_root>/<hemileage>/
├── <h>_meta.csv                          # FlyWire annotation table (root_id, side, etc.)
├── <h>_attributes.json                   # Saved metadata (templates, downsampling, CBF flag, bdr/nr)
├── <h>_meshes.pkl                        # Raw/downsampled FlyWire meshes (with soma_pos)
├── <h>_CBF_meshes.pkl                    # Extracted CBF meshes
├── <h>_registered_meshes.pkl / .nrrd / .png
├── <h>_CBF_registered_meshes.pkl / .nrrd / .png
├── <h>_whole_registered_dps.pkl          # Whole-neuron dotprops (optional *_mirror.pkl)
├── <h>_CBF_registered_dps.pkl            # CBF dotprops (optional *_mirror.pkl)
├── <h>_self_scores.csv                   # Stage 2a: NBLAST vs. own mirrored whole neuron
├── <h>_target_scores.csv                 # Stage 2a: NBLAST vs. all other mirrored whole neurons
├── <h>_integrity.csv                     # Stage 2a: fraction of CBF points retained
├── <h>_hat_bundles.pkl                   # Stage 2b: final native HAT bundle dotprop
├── <h>_hat_bundles_sym.pkl               # Stage 2c: mirrored + combined symmetrical HAT dotprop
└── <h>_hat_bundles.nrrd / .png           # Stage 2c: voxelized symmetrical HAT (pitch=0.38) + Z-projection
```

---

### Current Processing Status

Based on the CSV ledgers in `src/data/`:

* **Stage 1 (`src/data/stage1_status_summary.csv` — 209 rows):**
  * **197 completed** (`status_whole_neuron = 1.0` and `status_cbf = 1.0`)
  * **12 failed as no matches with current public annotations** (`-1.0` for both): `EBp1 (Ito)`, `LHa1_posterior`, `LHa4 (Ito)`, `SLPal4_anterior (Yu)`, `SLPav4 (Ito)`, `SLPpl4 (Ito)`, `SLPpm4 (Ito)`, `SMPad4 (Ito)`, `SMPp&v2 (Ito)`, `VLPd2 (Ito)`, `VLPl3 (Ito)`, `VPNp4`
* **Stage 2 (`src/data/stage2_bundle_status.csv` — 197 rows):**
  * `bundle_status = 0`: **172** hemilineages (note: `ALlv1` has note `Manually constructed`)
  * `bundle_status = -1`: **11** hemilineages requiring manual handling: `ALl1_ventral`, `DM3__prim` / `DM4__prim` (*only 3 neurons per side*), `LB0_posterior` / `SIPa1_dorsal` (*manually constructed*), `MBp1`–`MBp4`, and `VPNd2` / `VPNd3` (*missed*)

---

## How to Run

### 1. Environment Setup
* Create a Python environment (e.g., conda env `connectome`) with:
  `navis`, `flybrains`, `fafbseg`, `pandas`, `numpy`, `matplotlib`, `plotly`, `tqdm` (plus `jupyter` for `refine_hat.ipynb`).
* Download the required `flybrains` template transforms for `FLYWIRE` ↔ `JRC2018U` (see `navis` / `flybrains` documentation).
* Save your FlyWire/CAVE authentication token at:
  `~/.cloudvolume/secrets/global.daf-apis.com-cave-secret.json`
* Update `lineage_root` in `refine_hat.ipynb`, `save_bundle_sym.py`, and `save_bundle_nrrd.py` if your storage path differs from:
  `/Volumes/lsa-mcdb-jclowney/lab/Computational_tools/FAFB_lineage_dev`

### 2. Run Stage 1 (from repository root)
`process_batch.py` and `process_single.py` write hemilineage folders into the **current working directory**, so run them from your target `lineage_root` (or pass `--csv` explicitly):

```bash
# Check progress
python src/stage1_download_register/check_status.py --summary

# Process batch 0 (both whole neuron and CBF)
python src/stage1_download_register/process_batch.py 0 --whole_neuron --cbf --downsampling_factor 10

# Process a single hemilineage
python src/stage1_download_register/process_single.py FLAa2 --whole_neuron --cbf

# Reset failed entries to retry
python src/stage1_download_register/reset_status.py --errors_to 0
```

> Note: Running `process_batch.py` or `reset_status.py` creates timestamped `*.backup_*` copies of the CSV and writes `hemilineage_processing.log` in the current working directory.

### 3. Run Stage 2
1. **Grid search (HPC, from repository root containing hemilineage folders):**
   ```bash
   python src/stage2_bundle_refinement/grid_search_hat.py "ALlv1,ALv1,ALv2"
   # Or submit SLURM jobs:
   sbatch src/stage2_bundle_refinement/slurm/bundle_search_1.sh
   ```
2. **Refine & manually curate HAT bundles:**
   Open `src/stage2_bundle_refinement/refine_hat.ipynb`, verify `lineage_root`, iterate through hemilineages, adjust `(bundle_diameter_ratio, neighbor_ratio)` if needed, and run with `save=True`.
3. **Export symmetrical `.pkl` and `.nrrd`:**
   ```bash
   python src/stage2_bundle_refinement/save_bundle_sym.py
   python src/stage2_bundle_refinement/save_bundle_nrrd.py
   ```
