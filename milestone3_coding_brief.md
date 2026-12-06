# Milestone 3 — Coding Brief
## Sagittal Camera Check + Pose Benchmark

> **COMPLETED — historical Milestone 3 implementation brief.** The tasks below have been delivered. Do not re-run this brief as pending work.
> **Current status — 2026-10-23:** Milestones **0, 1, 2, 3, 4 and 6 are completed**. **Milestone 9 is next**. Milestones 5, 7 and 8 remain parked; the following work order is **9 → 10 → 11**. See [current project status](PROJECT_STATUS.md) and the [Milestone 4 plan](Milestone4_Plan.md).

---

## Historical context at the start of Milestone 3

The project is `J:\sem7\IP\gait-multimodal\`. The Python package lives at `src/gait/` and is installed editable (`pip install -e .`). Run all scripts from the repo root with `PYTHONPATH=src`.

### Components available when this brief was written (historical)
| Component | File | Notes |
|---|---|---|
| Kuopio loader | `src/gait/io/kuopio.py` | Reads OpenPose keypoints + 7 Xsens IMU (accel + orient, 100 Hz) + Vicon force-plate events |
| Axis detection | `src/gait/pose/frames.py` → `detect_axes()` | Auto-detects which axis is vertical / forward |
| Gait event detector (camera) | `src/gait/events/vision_events.py` → `detect_events()` | Zeni coordinate method, eqs (2)–(4) |
| Spatiotemporal features | `src/gait/features/spatiotemporal.py` | stride time, speed, step length, cadence, etc. |
| Joint kinematics | `src/gait/features/kinematics.py` | hip/knee/ankle angles + 101-pt cycle normalisation |
| Validation stats | `src/gait/validation/stats.py` | RMSE, MAE, Pearson r, Bland-Altman, ICC |
| Event scoring | `src/gait/validation/event_scoring.py` | timing error in ms, F1 within tolerance |
| Alignment | `src/gait/validation/align.py` | resample + cross-correlation clock alignment |
| MediaPipe wrapper | `src/gait/pose/mediapipe_pose.py` | cached parquets in `data/interim/mediapipe/` |
| OpenPose reader | `src/gait/pose/openpose.py` | reads Kuopio's supplied keypoint CSVs |
| Docx report builder | `src/gait/viz/docx_report.py` | python-docx wrapper used for M6 report |

### Data on disk
| Dataset | Path | Relevant content |
|---|---|---|
| Kuopio archive 1 | `data/external/kuopio-gait-dataset/` | OpenPose keypoints (sagittal), Xsens IMU, Vicon force-plate events, 15 usable subjects |
| Toronto | `data/external/toronto-older-adults-gait/` | RGB 1080p videos + AlphaPose/Detectron pre-computed poses + Xsens ground truth |
| Cached MediaPipe | `data/interim/mediapipe/OAW*-bottom.parquet` | Already-run MediaPipe on Toronto bottom-camera clips (11 subjects) |

> Kuopio ships **OpenPose keypoints** (no raw video). Subjects 11, 14, 37 and 49 have no keypoint/IMU data — skip them.

---

## Task 1 — Sagittal joint angles + gait events from Kuopio OpenPose keypoints

**Goal:** score camera-derived gait events and joint angles from a *sagittal* viewpoint against Vicon force-plate references.

### Steps
1. In `scripts/m3_kuopio_sagittal.py`, for each Kuopio subject with keypoints:
   - Load keypoints via `gait.io.kuopio` (OpenPose 25-joint COCO format → map to canonical joint names used by the rest of the pipeline)
   - Run `detect_axes()` → `detect_events()` → spatiotemporal features → joint angles
   - Load Vicon force-plate heel-strike / toe-off events from the loader
   - Score camera events vs force-plate events using `event_scoring.py` (timing error ms, F1 @ ±50 ms)
   - Compute Bland-Altman + ICC for stride time camera vs Vicon using `stats.py`

2. Save results to:
   - `reports/m3_kuopio_sagittal.csv` — per-trial metrics (subject, trial, HS MAE ms, HS F1, TO MAE ms, TO F1, stride-time error %)
   - `reports/m3_kuopio_joint_angles.csv` — mean knee ROM (°) per subject, camera vs Vicon reference if available

3. Add a figure script `scripts/m3_fig_kuopio.py`:
   - Bland-Altman plot for stride time (camera vs force plate)
   - Bar chart of HS F1 per subject
   - Save to `reports/figures/m3_fig_kuopio_ba.png` and `m3_fig_kuopio_f1.png`

**Exit criterion:** report the following numbers in the script's stdout and in the CSV:
- Mean ± SD heel-strike timing error (ms)
- F1 score at ±50 ms tolerance
- Stride-time MAPE (%)
- Mean knee ROM error (°) vs reference if Vicon angles are available in the dataset

---

## Task 2 — 4-estimator pose comparison on Toronto (sagittal view sanity check)

**Goal:** compare MediaPipe, OpenPose, AlphaPose and Detectron on stride timing for the same Toronto subjects, using Xsens as ground truth. This benchmarks pose estimators head-to-head.

### Steps
1. In `scripts/m3_toronto_pose_benchmark.py`:
   - Load the pre-computed MediaPipe landmarks from `data/interim/mediapipe/OAW*-bottom.parquet`
   - Load OpenPose, AlphaPose and Detectron keypoints from `data/external/toronto-older-adults-gait/` (they ship alongside the videos)
   - For each estimator × subject: run `detect_events()` → stride time → compare vs Xsens stride time using `stats.py`
   - Collect: stride-time MAPE (%) and detection rate (% frames with valid landmarks) per estimator per subject

2. Save results to:
   - `reports/m3_toronto_pose_benchmark.csv` — columns: subject, estimator, stride_mape_pct, detection_rate_pct

3. Add a figure `scripts/m3_fig_benchmark.py`:
   - Grouped bar chart (estimator × subject, coloured by estimator) of stride MAPE
   - Save to `reports/figures/m3_fig_pose_benchmark.png`

**Exit criterion:** a four-column table (one column per estimator) showing mean stride-time MAPE and detection rate, comparable with the M2 result (MediaPipe 1.4% when detection ≥70%).

---

## Task 3 — Reproducibility script + milestone report update

1. In `scripts/m3_build_report.py`, call tasks 1 and 2 end-to-end and print a summary table to stdout.

2. Update `milestones.html` (the canonical report):
   - Completed: milestone 3 is `class="done"`. The current next node is milestone 9; milestone 4 is now completed.
   - Add a new section `<section aria-labelledby="h-m3">` analogous to the existing M1 and M2 sections, reporting:
     - The four-estimator comparison table
     - Kuopio sagittal HS/TO timing results
     - Kuopio stride-time Bland-Altman figure (inline SVG or `<img>`)

3. Completed: the README marks Step 3 done with its key numbers; milestone 4 is now completed and milestone 9 is next.

---

## Coding conventions (match existing code)

- All functions follow existing docstring style in `vision_events.py` / `spatiotemporal.py`
- Joint name mapping: `{"LHip","RHip","LKnee","RKnee","LAnkle","RAnkle","LHeel","RHeel","LToe","RToe"}`
- Canonical frame: vertical axis detected by `detect_axes()`, never hard-coded
- Missing-landmark frames → `np.nan`; a trial is usable only if landmark detection ≥ 70% of frames
- All CSVs written with `pandas.DataFrame.to_csv(index=False)`
- Figures saved at 150 dpi PNG via `matplotlib`

---

## Delivered implementation order (historical)

```
1. Extend gait.io.kuopio  →  expose OpenPose keypoints in canonical joint-name dict
2. scripts/m3_kuopio_sagittal.py  →  run, inspect CSV, fix bugs
3. scripts/m3_fig_kuopio.py  →  Bland-Altman + F1 bar
4. scripts/m3_toronto_pose_benchmark.py  →  four-estimator comparison
5. scripts/m3_fig_benchmark.py  →  grouped bar chart
6. scripts/m3_build_report.py  →  single entry point
7. Update milestones.html + README
```

---

## Delivered files (original task actions retained for traceability)

| Action | Path |
|---|---|
| **Create** | `scripts/m3_kuopio_sagittal.py` |
| **Create** | `scripts/m3_toronto_pose_benchmark.py` |
| **Create** | `scripts/m3_fig_kuopio.py` |
| **Create** | `scripts/m3_fig_benchmark.py` |
| **Create** | `scripts/m3_build_report.py` |
| **Create** | `reports/m3_kuopio_sagittal.csv` *(generated)* |
| **Create** | `reports/m3_kuopio_joint_angles.csv` *(generated)* |
| **Create** | `reports/m3_toronto_pose_benchmark.csv` *(generated)* |
| **Create** | `reports/figures/m3_fig_kuopio_ba.png` *(generated)* |
| **Create** | `reports/figures/m3_fig_kuopio_f1.png` *(generated)* |
| **Create** | `reports/figures/m3_fig_pose_benchmark.png` *(generated)* |
| **Modify** | `src/gait/io/kuopio.py` — expose OpenPose keypoints in canonical format |
| **Modify** | `milestones.html` — mark M3 done, add results section |
| **Modify** | `README.md` — update Step 3 progress entry |

---

## Current next work (2026-10-23)

- **Milestone 4 — COMPLETED**: see [Milestone4_Plan.md](Milestone4_Plan.md) and the [validation report](gait-multimodal/reports/Milestone4_Depth_3D_Report.md).
- **Milestone 9**: Camera–IMU complementary-filter fusion (`fusion/fusion.py` already stubbed) — NEXT, with paired-angle calibration and synchronization audited first
- **Milestone 10**: Own recording (hardware blocked)
