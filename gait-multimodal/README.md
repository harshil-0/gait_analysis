# Gait Multimodal

Research software for gait analysis using camera pose, depth, inertial measurements and surface EMG. The physical Orbbec and wearable acquisition study is deferred.

This project extends **Chang et al. (2026)**, *"Development of an RGB-depth camera-based gait analysis system: a single-case study of a patient with stroke"* (J Yeungnam Med Sci) — replacing the closed Azure Body Tracking SDK with open **MediaPipe**, **adding sEMG**, moving from a single case to a **multi-subject + clinical cohort**, and adding **sensor fusion + ML**.

> **Milestone 11 has been audited locally.** Start with the [release README](../README.md), [final report PDF](reports/Final_Gait_Multimodal_Report.pdf), and [live demonstration guide](../LIVE_DEMO.md). The dashboard combines saved research evidence with separate synthetic fusion and fictional classifier demos. Milestone 10 remains deferred.

- 📄 Project plan: [`../Gait_Analysis_Project_Plan.md`](../Gait_Analysis_Project_Plan.md)
- 🧾 Method & results report: [`../milestones.html`](../milestones.html)
- 📚 Datasets research & selection: [`data/DATASETS.md`](data/DATASETS.md)
- 📍 Current milestone status: [PROJECT_STATUS.md](../PROJECT_STATUS.md)
- 🛠️ Milestone 4 implementation record: [Milestone4_Plan.md](../Milestone4_Plan.md)
- Milestones 0, 1 and 2: [Word report](reports/Milestones_0_1_and_2_Report.docx), [Markdown source](reports/Milestones_0_1_and_2_Report.md), and [combined-report assembly index](reports/REPORT_INDEX.md)
- Milestone 9: [local-data-first plan and findings](reports/Milestone9_Local_Dataset_Plan.md)

Edit `../milestones.html` as the canonical HTML report, then run `python scripts/sync_project_reports.py` to refresh the three other root HTML reports. Update `../PROJECT_STATUS.md` and this README when a milestone closes.

---

## Status (2026-11-18)

**Current status — 2026-11-18:** Milestones **0–9 and 11** are complete within their documented scope. Milestone 10 awaits hardware and participants. See [current project status](../PROJECT_STATUS.md).

| Area | State |
|---|---|
| Repo scaffold | ✅ done (`src/gait/` package, configs, tests) |
| Dataset acquisition | ✅ **6 datasets** downloaded + integrity-verified (~48 GB + Kuopio archive 1) |
| Dataset loaders | ✅ **all 6 written** (`hugadb`, `multi_gait_posture`, `stroke_gait`, `toronto`, `kuopio`, `physionet_multimodal`) |
| Gait engine (events + spatiotemporal + kinematics) | ✅ **Step 1 done & validated** (MAPE 4.6% vs labelled speed) |
| MediaPipe vision path | ✅ **Step 2 done & validated** on 11 subjects — see finding below |
| Camera + IMU datasets | ✅ **Kuopio** (sagittal keypoints + 7 IMUs + Vicon + force plates; archive 1 of 3, 15 usable people), PhysioNet, Toronto, multi-camera, HuGaDB |
| IMU pipeline (orientation, shank-gyro events, knee angle) | ✅ **Milestone 6 done**: IMU events vs force plates on PhysioNet + Kuopio, camera (MediaPipe + OpenPose) vs suit on Toronto. Full write-up: `reports/Milestone6_Camera_IMU_Report.docx` |
| Sagittal camera check + pose benchmark | ✅ **Milestone 3 done**: Kuopio sagittal HS MAE 14.3 ms (F1 0.649), knee ROM error 3.0° vs Vicon; 4-estimator benchmark on Toronto (AlphaPose 0.94%, Detectron 1.81%, MediaPipe 3.50%, OpenPose 5.65%) |
| Depth → metric 3D validation | ✅ **Milestone 4 complete**: 14 participants, 115 eligible straight trials; mean measured errors 130.8 mm (posture) / 249.8 mm (gait), coverage 66.7% / 24.3%. Geometry checks pass; surface-versus-joint and calibration limitations remain. [Report](reports/Milestone4_Depth_3D_Report.md) |
| Camera–IMU fusion and ablation | **Milestone 9 closed under the revised local-data scope.** Conditional local-data evaluation: 157 trials from 7 evaluation participants; equal-participant mean trial RMSE 10.815° camera / 10.191° IMU / 9.927° fused. Timing and neutral-axis assumptions are unverified; paired improvement intervals span zero. Strict admission remains 0 trials. |
| sEMG, stroke cohort and ML | Milestones 5, 7 and 8 are complete |
| Own Orbbec+IMU+sEMG collection | Deferred until hardware and participants are available |

---

## Datasets on disk

All under `data/external/` (gitignored). See [`data/DATASETS.md`](data/DATASETS.md) for full provenance.

| Dataset | Size | Subjects | Vision | IMU | EMG | Ground truth | Loader |
|---|---|---|---|---|---|---|---|
| **Kuopio gait dataset** (Zenodo, v1.0.0 doi 10.5281/zenodo.10559504) ✅ *archive 1 of 3 downloaded and used* | 23 GB total | 51 healthy (4 without IMU/keypoints) | **sagittal OpenPose keypoints** (no raw video) | ✅ 7 Xsens MTw @100 Hz, acceleration + orientation, **no gyroscope** | ❌ | Vicon 42 markers + force plates 1 kHz | `gait.io.kuopio` |
| **multi-gait-posture** (PhysioNet) | 20 GB | 14 (367 trials) | **depth only** | ✅ Xsens | ❌ | 23-joint skeleton @60 Hz | `gait.io.multi_gait_posture` |
| **stroke-gait-138-50** (Sci Data 2023) | 8.6 GB | 138 able + **50 stroke** | ❌ | ❌ | ✅ 7 muscles | Vicon mocap + force plates | `gait.io.stroke_gait` |
| **HuGaDB** | 303 MB | 18 | ❌ | ✅ 6 IMUs | ✅ 2 ch | activity labels | `gait.io.hugadb` |
| **toronto-older-adults-gait** (Figshare) | 2.4 GB | 14 (11 w/ IMU) | ✅ **RGB 1080p** | ✅ 7 Xsens | ❌ | Xsens 3D + POMA/BBS/TUG | `gait.io.toronto` |
| **physionet-multimodal-gait** (PhysioNet) | 16 GB | **59** | ❌ | ✅ 17-seg Xsens | ✅ **12 ch bilateral** | force plates + EEG | `gait.io.physionet_multimodal` |

### ✅ RGB gap now closed (2026-09-09)

`multi-gait-posture/raw_data` holds **only depth PNGs** — no colour. Since **MediaPipe Pose requires RGB**, it could not be validated on our original three datasets.

**Resolved** by adding the **Toronto Older Adults Gait Archive**: raw **1080p RGB video** (28 clips) with **Xsens 3D ground truth** — so MediaPipe can now be run *and* validated. Toronto also ships **OpenPose / AlphaPose / Detectron** poses pre-computed, giving a free MediaPipe-vs-SOTA benchmark.

Separately, **physionet-multimodal-gait** upgrades our EMG from HuGaDB's 2 channels to **12 bilateral channels** (TA, VL, RF, gastroc medial + lateral, semitendinosus) across 59 subjects at 3 speeds.

> Still true: **no single public dataset has RGB + depth + IMU + sEMG together.** That gap is exactly what our own collection (Phase 5) fills — it remains the project's novelty.

---

## Pipeline

```
raw (RGB-D + IMU + sEMG)
   → sync (stomp event + timestamps)
   → preprocess (MediaPipe+depth | IMU orientation | sEMG envelope/%MVC)
   → gait events (heel strike / toe off: vision, IMU, fused)
   → features (spatiotemporal, joint kinematics, EMG timing)
   → fusion (state-level + feature-level)
   → ML (LOSO CV) → validation (Bland-Altman/ICC) → reports/dashboard
```

---

## Roadmap — step by step to the goal

**Active goal:** camera + IMU fusion and validation in Milestone 9, then activate the sEMG, stroke-cohort and ML tracks. Clinical judgement is not a current validated output.

**Camera + IMU foundations:** Steps 3, 4 and 6 complete; 9 active. **Queued after 9:** 5 (sEMG), 7 (stroke cohort), 8 (ML), followed by 10 and 11. Step numbering is unchanged.

**Current work order:** `9` fusion → `5` sEMG → `7` stroke cohort → `8` ML → `10` own recording → `11` deliverables. Milestones `0`, `1`, `2`, `3`, `4` and `6` are complete. Audit paired angle calibration and synchronization before independent fusion evaluation. If 9 requires our own synchronized pilot, the required part of 10 may run earlier as its prerequisite.

---

### STEP 0 — Foundation ✅ complete
- [x] Repo scaffold, `src/gait/` package, configs, smoke tests
- [x] Two rounds of open-dataset research → `data/DATASETS.md`
- [x] Download + verify **HuGaDB** (IMU+EMG, 18 subj)
- [x] Download + verify **multi-gait-posture** (20 GB, SHA-256 38/38 OK, 367 trials)
- [x] Download + verify **stroke-gait-138-50** (138 able + 50 stroke, MAT v7.3)
- [x] Download + verify **toronto-older-adults-gait** (RGB 1080p + Xsens, byte-exact)
- [x] Download + verify **physionet-multimodal-gait** (12-ch EMG, SHA-256 713/713 OK)
- [x] Working loaders for HuGaDB / multi-gait-posture / stroke-gait
- [x] Establish the RGB gap and close it (Toronto)

### STEP 1 — Core gait engine, validated on ground truth ✅ **COMPLETE**
- [x] `gait.io.toronto` loader — Xsens renamed to the canonical scheme so the same code runs on both datasets
- [x] `gait.pose.frames.detect_axes` — auto-detects each rig's convention (multi-gait-posture is Y-up/Z-forward, Toronto Z-up/X-forward)
- [x] Gait event detection, Zeni coordinate method, with automatic forward-polarity resolution → `events/vision_events.py`
- [x] Spatiotemporal features → `features/spatiotemporal.py`
- [x] Sagittal hip/knee/ankle angles + 101-point cycle normalisation → `features/kinematics.py`
- [x] 12 unit tests on a synthetic walker (`tests/test_step1_gait_engine.py`)

**✅ Exit criterion — PASSED.** Recovering the *labelled* walking speed across **116 straight trials**:

| Labelled | Estimated | Error |
|---|---|---|
| 0.3 m/s | 0.300 | **0.0%** |
| 0.5 m/s | 0.487 | −2.6% |
| 0.7 m/s | 0.655 | −6.4% |

**r = 0.987 · MAE = 0.025 m/s · MAPE = 4.6%** (target was 5–10%). Reproduce with
`PYTHONPATH=src python scripts/step1_validate.py`.

**Independent corroboration** — every physiological trend emerges without being fitted:
- stance falls **77 → 72 → 70 %** as speed rises (the canonical speed–stance relationship)
- stride length ↑ (0.73→0.99 m), stride time ↓ (2.45→1.52 s), cadence ↑ (49→79 steps/min)
- joint ROM ↑ with speed: knee **46.5→50.6→53.2°**, ankle **17.2→20.5→23.7°**
- On Toronto (independent dataset, unmodified code): speed 0.65–0.87 m/s, stride 0.79–1.03 m,
  cadence 93–108 steps/min, stance 53–56% — all normal for community-dwelling older adults.

> ⚠️ *Caveat:* hip ROM reads ~20° vs a textbook ~40°. multi-gait-posture subjects walk leaning over a
> wheeled walker, which genuinely compresses hip excursion relative to the trunk axis — but this is
> unverified against a reference, so treat hip angles as provisional until Step 2 cross-checks them.

### STEP 2 — MediaPipe vision path + validation ✅ **COMPLETE**
- [x] `pose/mediapipe_pose.py` — Tasks-API wrapper (mediapipe ≥0.10.30 dropped `mp.solutions`) emitting our canonical joint names, so Step 1's code runs on MediaPipe output unchanged
- [x] `validation/align.py` — resample, cross-correlation clock alignment, waveform comparison (+7 tests)
- [x] `scripts/step2_run_mediapipe.py` (caches landmarks to parquet) · `step2_validate.py` · `step2_figure.py`
- [x] Validated across **all 11 Toronto subjects with Xsens ground truth**

**✅ Exit criterion — MET (accuracy quantified).** The answer is view-dependent:

| Measure | Result | Verdict |
|---|---|---|
| Sagittal knee/ankle angles | **r = 0.22 ± 0.10**, RMSE 17–26° | ❌ fails |
| Left–right leg separation | MediaPipe **+0.58** (in phase) vs Xsens **−0.27** (antiphase) — **11/11 subjects** | ❌ legs not resolved |
| Stride frequency | **1.40 %** error (detection ≥70 %); 4.02 % below that | ✅ accurate |
| Detection rate (VIDEO mode) | 75 % mean (64–87 %) | — |

![Step 2 validation](reports/figures/step2_mediapipe_validation.png)

**Why:** Toronto films subjects walking **head-on**. In a frontal view the sagittal plane is
perpendicular to the image plane, so knee/ankle flexion happens along the camera's depth axis where
monocular depth is unreliable, and the legs mutually occlude. The antiphase test is the clean proof:
walking *requires* the legs to be half a cycle apart, and MediaPipe reports them **in phase in every
single subject**. Vertical foot lift stays in the image plane, which is why timing survives.

> ⚠️ **This does not show MediaPipe is inaccurate in general — it shows this camera view is unusable
> for joint angles.** MediaPipe's sagittal-view accuracy is still **unproven** and is the open question
> carried into our own collection (Step 10). Step 3 validated supplied sagittal OpenPose, not sagittal MediaPipe.

**🎯 Decision this settles:** our own capture (Step 10) must use a **sagittal (side-on)** camera, and
should hold pose-detection rate **≥70 %**. Learned from public data instead of after recording a cohort.

### STEP 3 — Sagittal camera check + pose benchmark ✅ **COMPLETE**
- [x] **Download Kuopio** (start with `measurement_data_1_to_17.zip`, 7.3 GB) → write `gait.io.kuopio`; confirm what the keypoints cover
- [x] Camera joint angles + gait events from the sagittal OpenPose keypoints, scored against Vicon / force plates (`scripts/m3_kuopio_sagittal.py`)
- [x] Compare MediaPipe against the **OpenPose / AlphaPose / Detectron** poses Toronto ships pre-computed (`scripts/m3_toronto_pose_benchmark.py`)
- **✅ Exit criterion — PASSED:**
  - Kuopio sagittal: HS MAE **14.3 ms** (bias −2.7 ± 17.4 ms, F1 **0.649** @ ±50 ms), stride-time MAPE **8.05%** (median 4.08%), knee ROM error **3.0°** vs Vicon mocap (59.2° camera vs 58.0° Vicon).
  - 4-estimator benchmark (Toronto): **AlphaPose 0.94%** (99.9% det), **Detectron 1.81%** (98.4% det), **MediaPipe 3.50%** (75.0% det), **OpenPose 5.65%** (100.0% det).

### STEP 4 — Depth → metric 3D validation ✅ **COMPLETE**
- [x] Audit one raw participant archive, camera calibration, registered-depth geometry and exact synchronization indices.
- [x] Extend the loader and finish `pose/depth_lift.py`: valid depth sampling, unit conversion, coordinate transforms and missing-data masks.
- [x] Start with the posture camera; compare a reference-depth round trip separately from actual PNG-depth reconstruction against the aligned reference skeleton.
- [x] Inspect one pilot trial, freeze sampling rules, then expand to the documented eligible trials and participants.
- [x] Save per-joint/trial/participant error in millimetres, coverage and exclusions; produce plots and a reproducible report.
- **Exit criterion:** verified calibration/frame mapping, passing geometry checks, quantified real-depth errors and coverage, visual QA and reproducible outputs. Measured errors and coverage are reported; no empirical clinical accuracy threshold was agreed.
- **Result:** 14 participants, 115 eligible straight trials; mean measured errors 130.8 mm (posture) / 249.8 mm (gait), coverage 66.7% / 24.3%. Geometry checks pass; surface-versus-joint and calibration limitations remain. [Full report](reports/Milestone4_Depth_3D_Report.md).
- **Detailed specification:** [Milestone4_Plan.md](../Milestone4_Plan.md).

### STEP 5 — sEMG pipeline — **COMPLETE**
- [x] Load 12 bilateral MAV channels and their timestamps. Audit local force-plate clock fields and test the nominal alignment against fixed timing shifts.
- [x] Mask unusable MAV samples and scale each channel by its within-trial positive-sample 95th percentile.
- [x] Export per-cycle activation phase, peak/mean, area and co-contraction overlap → `features/emg_features.py`
- **Results:** 167 matched PhysioNet trials, 58 participants and 15,120 strides. A separate healthy overground reference supports the expected TA and gastrocnemius phase patterns.
- **Evidence:** [Milestone 5 report](reports/Milestone5_sEMG_Report.md). Precise treadmill timing depends on alignment of the recording starts.

### STEP 6 — IMU pipeline + camera–IMU agreement ✅ **COMPLETE** (side-view angle validation carried into Step 10)
- [x] Write `gait.io.physionet_multimodal` loader (IMU + force-plate CSVs by subject + speed)
- [x] Orientation (Madgwick, eqs 25–26), shank/thigh tilt and knee angle (27–28) → `preprocess/imu.py`
- [x] IMU gait events from shank angular velocity (eq 29) → `events/imu_events.py`; tune on PhysioNet against **force-plate events** (eq 30)
- [x] **Camera–IMU event agreement** (eqs 24, 34, 35; Bland-Altman, ICC) → `validation/stats.py`
- **Data:** `physionet-multimodal-gait`, Kuopio, `toronto`; `HuGaDB` for quick tests
- **Results:** held-out PhysioNet heel strike MAE 19.7 ms, F1 0.87 (±50 ms); toe off 52 ms early; Kuopio stride time 2.9% error; camera vs suit stride time 5–6% (MediaPipe and OpenPose). No model trained. See the report for limits.
- **✅ Exit criterion:** IMU event error in ms and F1 against force plates; camera–IMU limits of agreement

### STEP 7 — Clinical cohort analysis (healthy vs stroke) — **COMPLETE**
- [x] Audited all 188 participants and exported stride-, side- and participant-level results.
- [x] Compared gait-cycle waveforms, knee excursion, timing and asymmetry with uncertainty and sensitivity checks.
- **Results:** 2,517 timing-valid strides. Mean knee ROM was 14.69° lower and mean absolute stance asymmetry was 5.03 percentage points higher in the full stroke cohort. See the [Word report](reports/Milestone7_Stroke_Cohort_Report.docx) and [Markdown results](reports/Milestone7_Stroke_Cohort_Report.md) for the side-specific findings and speed-overlap check.

### STEP 8 — Machine learning — **COMPLETE**
- [x] Healthy-vs-stroke classification with leave-one-subject-out splits, training-fold scaling and speed-only and majority baselines.
- [x] Reported confusion matrices, metrics and intervals, held-out feature importance, speed overlap and complete-EMG sensitivity.
- **Results:** 187 held-out participants. Random forest balanced accuracy 95.64% (AUC 0.9933), speed-only 94.54% (AUC 0.9634). See [Word report](reports/Milestone8_Gait_Classification_Report.docx) and [Markdown results](reports/Milestone8_Gait_Classification_Report.md).

### STEP 9 — Camera–IMU fusion + ablation — **CLOSED UNDER REVISED LOCAL-DATA SCOPE**

See [Milestone 9 closeout](../Milestone9_Plan.md) and [input audit](reports/Milestone9_Input_Audit.md).
- [x] Causal scalar complementary filter (eq 33), bounded camera-gap propagation, stale-frame rejection and calibration/synchronization gates → `fusion/fusion.py`.
- [x] Identical-sample ablation metrics with separate coverage → `validation/fusion.py`.
- [x] Synthetic drift/noise/dropout verification and local Kuopio file/pilot metadata audit.
- [x] Full 932-trial input checks, proven zero-padding/uint16-rollover handling, conditional cohort ablation, participant uncertainty, clock sensitivity and dropout replay. Conditional local-data evaluation: 157 trials from 7 evaluation participants; equal-participant mean trial RMSE 10.815° camera / 10.191° IMU / 9.927° fused. Timing and neutral-axis assumptions are unverified; paired improvement intervals span zero. Strict admission remains 0 trials.
- [x] [Word report](reports/Milestone9_Camera_IMU_Fusion_Report.docx) and [Markdown report](reports/Milestone9_Camera_IMU_Fusion_Report.md); **96 tests passed**.
- **Deferred validation:** Verify paired anatomical calibration and camera-clip clock mapping, then repeat the three-way ablation against an independent angle reference using identical held-out samples. The strict check admitted zero trials.
- **Closeout:** Milestone 9 closed on 14 November 2026. The own-recording pilot is deferred with Milestone 10.

### STEP 10 — Our own multimodal collection — **DEFERRED**
- [ ] Resolve the open **⟶ DECIDE** items (target application, hardware, storage) — **camera view SETTLED: sagittal, ≥70% detection** (Step 2)
- [ ] Ethics/consent + collection SOP
- [ ] Rig check: camera + IMUs recording with a visible **sync stomp** → `sync/sync.py`
- [ ] Pilot subject end-to-end, then full collection
- **✅ Exit criterion:** the *only* dataset combining side-view RGB-D with raw IMU (sEMG can be added later) — the project's novelty

### STEP 11 — Deliverables — **COMPLETE LOCALLY**
- [x] Dashboard and a generated fictional participant gait report
- [x] Combined mentor report with detailed milestone evidence and a reproducibility guide
- [x] Local GitHub-ready release package


---

### Progress

| Step | Title | Status |
|---|---|---|
| 0 | Foundation + 6 datasets/loaders | ✅ complete |
| 1 | Core gait engine on ground truth | ✅ **done** (MAPE 4.6%) |
| 2 | MediaPipe + validation ⭐ | ✅ **done** (frontal view fails for angles; timing ok) |
| 3 | Sagittal camera check + pose benchmark | ✅ **done** (HS MAE 14.3 ms, knee ROM error 3.0°, 4-estimator benchmark complete) |
| 4 | Depth → 3D validation | ✅ **complete — quantified error and coverage; limitations reported** |
| 5 | sEMG pipeline | Complete on downloaded data. Precise treadmill timing remains conditional. |
| 6 | IMU pipeline + camera–IMU agreement | ✅ **done** (heel strike MAE 19.7 ms, F1 0.87; Kuopio 2.9%; camera vs suit 5–6%) |
| 7 | Clinical cohort analysis | Complete on local data (138 healthy, 50 post-stroke) |
| 8 | Machine learning | Complete on local cohort data (187 participants in the main evaluation) |
| 9 | Camera–IMU fusion + ablation | **Closed under the revised local-data scope. Strict validation deferred.** |
| 10 | Own collection | Deferred until equipment and participants are available |
| 11 | Deliverables | Complete locally. GitHub publication pending. |

---

## Layout

```
configs/           YAML: camera intrinsics, filters, signal params
data/              raw / interim / processed / external (gitignored) + DATASETS.md
src/gait/
  io/              hugadb, multi_gait_posture, stroke_gait, orbbec, imu, semg
  sync/            multi-sensor time alignment
  pose/            mediapipe wrapper, depth lifting, filters
  preprocess/      vision, imu, semg
  events/          heel-strike / toe-off (vision, imu, fused)
  features/        spatiotemporal, kinematics, emg
  fusion/  ml/  validation/  viz/
apps/dashboard/    Streamlit explorer
scripts/           download_datasets.py, run_pipeline.py
tests/             smoke tests
reports/           generated figures & reports
```

## Setup

```bash
python -m venv .venv && . .venv/Scripts/activate   # Windows: .venv\Scripts\activate
pip install -e .            # or: pip install -r requirements.txt
pytest -q                   # smoke tests should pass
```

> `pyorbbecsdk` (camera) and `torch` (deep models) are platform-specific — install separately per their docs. `h5py` / `mat73` / `openpyxl` are needed for the stroke MAT + Excel files.

## Data

No raw or clinical data is committed. See [`data/DATASETS.md`](data/DATASETS.md) for the curated datasets, how each maps to a pipeline stage, and access/licensing steps. Cite every dataset used in the final report.
