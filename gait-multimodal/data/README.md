# data/

See the [project status](../../PROJECT_STATUS.md) for the milestone sequence and the [reproduction guide](../../REPRODUCIBILITY.md) for the analysis commands.

**Milestone 4 data:** use the Multi-gait-posture participant archives, camera calibration, aligned 2D/3D skeletons and synchronization indices from the original release. The project archive contains the derived summaries.

- `raw/SXX/` — per-subject raw recordings (RGB-D, IMU, sEMG) + `trials.csv`. **Gitignored.**
- `interim/` — synchronized, per-modality preprocessed signals. **Gitignored.**
- `processed/` — feature tables + cycle-normalized curves (the ML input). **Gitignored.**
- `external/<dataset>/` — downloaded public datasets (see `DATASETS.md`). **Gitignored.**

Only folder structure is tracked (via `.gitkeep`). See **[DATASETS.md](DATASETS.md)** for the open datasets to download and how each maps to the pipeline.

Raw trial file naming: `SXX_<condition>_trialZZ_<modality>.<ext>` (e.g. `S01_selfselected_trial03_imu.csv`).
