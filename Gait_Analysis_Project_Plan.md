# Gait Analysis Using Multimodal Sensors — Project Plan

**Project:** Develop algorithms for gait analysis using data from an Orbbec depth camera, IMU(s), and sEMG sensors.
**Vision backbone:** MediaPipe (BlazePose / Pose Landmarker).
**Status:** Current milestone plan (v2.2); broad technical phases retained as design background
**Last updated:** 2026-11-18

> [PROJECT_STATUS.md](PROJECT_STATUS.md) defines current completion and delivery order; [Milestone4_Plan.md](Milestone4_Plan.md) records the completed depth-validation implementation. This document retains the broad design spanning **data collection → preprocessing → analysis → fusion → ML → validation → deliverables**. Decision points that need a human choice are flagged with **⟶ DECIDE**. Assumptions are flagged with **≈ ASSUMPTION** so they are easy to revisit.

---


**Current status — 2026-11-18:** Milestones **0–9 and 11** are complete in their documented scope. The local release includes the [final project report](gait-multimodal/reports/Final_Gait_Multimodal_Report.pdf) and a reproducible demo. Milestone 10 remains deferred. See [project status](PROJECT_STATUS.md).

**Scope decision:** Continue from the camera and IMU work to sEMG (5), stroke-cohort analysis (7) and machine learning (8). Milestone 10 retains the sagittal MediaPipe and side-view camera–IMU angle validation protocol for future capture. The phase numbers below describe technical stages.

## 1. Objectives & Scope

### 1.1 Primary goal
Given synchronized recordings from three sensor modalities, automatically extract a complete, validated description of a person's gait:

1. **Gait events** — heel strike (initial contact) and toe off per foot.
2. **Spatiotemporal parameters** — cadence, gait speed, stride/step length, stance/swing/double-support time, step width, symmetry.
3. **Kinematics** — hip / knee / ankle joint angles over the normalized gait cycle.
4. **Muscle activity** — sEMG activation timing, amplitude, and co-contraction for target muscles.
5. **(Preferred) Classification** — distinguish gait types / conditions / subjects, or detect abnormality, using ML.

### 1.2 What each modality contributes

| Modality | Gives us | Strengths | Weaknesses |
|---|---|---|---|
| **Orbbec depth camera + MediaPipe** | 2D/3D body landmarks → joint angles, spatiotemporal params | Whole-body, markerless, global spatial context | Occlusion, out-of-plane error, ~30 Hz, needs line of sight |
| **IMU** (accel + gyro + mag) | Segment orientation, foot/shank kinematics, high-rate gait events | High sample rate (100–200 Hz), no occlusion, portable | Drift, needs calibration, no absolute position |
| **sEMG** | Muscle activation timing & amplitude | Direct neuromuscular signal, only source of "why" | Noise, cross-talk, skin/electrode dependence, needs normalization |

The core thesis of the project: **fuse the three so each covers the others' blind spots** — vision for global spatial parameters, IMU for robust high-rate event timing, sEMG for the neuromuscular story.

### 1.3 In / out of scope
- **In scope:** algorithms, pipeline, a labeled dataset, validation, and a reproducible report/dashboard.
- **Out of scope (v1):** real-time on-device inference, clinical diagnosis claims, kinetics/ground-reaction forces (no force plate). Note these as future work.

**Current target application:** camera + IMU measurement and event benchmarking (A/C) in Milestone 9. Classification (B) was evaluated in Milestone 8 on the local stroke and able-bodied cohorts. The original options are retained below:
- (A) **Measurement tool** — accurate spatiotemporal + kinematic reporting vs. a reference. *(Lowest risk, recommended default.)*
- (B) **Classifier** — normal vs. abnormal gait, or activity/subject ID (needs labeled classes & more subjects).
- (C) **Event-detection benchmark** — vision-only vs. IMU vs. fused, quantify accuracy gains from fusion. *(Great intern-scope research story.)*

---

## 2. Background Primer (so the plan's terms are unambiguous)

### 2.1 The gait cycle
One **gait cycle (stride)** = from one foot's initial contact to that same foot's next initial contact.

```
  0%            ~60%                        100%
  |--- STANCE (foot on ground) ---|--- SWING ---|
  IC        MST          TO       MSW          IC
  (heel     (mid-        (toe                  (next
   strike)   stance)      off)                  heel strike)
```

- **Stance ≈ 60%**, **Swing ≈ 40%** of the cycle (self-selected speed).
- **Double support:** both feet on ground; two periods per cycle; shrinks as speed rises (disappears in running).
- **Step** = contralateral heel strike to heel strike; **stride** = two steps (same foot).

### 2.2 Parameters we will compute

**Temporal:** cadence (steps/min), stride time, step time, stance time, swing time, single/double support time, stance:swing ratio.
**Spatial:** stride length, step length, step width, foot progression angle.
**Derived:** gait speed (m/s), symmetry index (L vs R), variability (CoV across strides).
**Kinematic:** sagittal-plane hip/knee/ankle angle trajectories, range of motion, peak angles.
**Neuromuscular (sEMG):** onset/offset timing (% cycle), peak & mean amplitude (%MVC), integrated EMG, co-contraction index for agonist/antagonist pairs.

### 2.3 Target muscles for sEMG (SENIAM electrode placement)
Choose 4–8 channels from:

| Muscle | Role in gait |
|---|---|
| **Tibialis anterior (TA)** | Dorsiflexion; foot clearance in swing; controls foot at heel strike |
| **Gastrocnemius (medial, GM)** | Plantarflexion; push-off at late stance |
| **Soleus** | Plantarflexion; postural/stance |
| **Rectus femoris (RF)** | Knee extension / hip flexion |
| **Vastus lateralis (VL)** | Knee extension; weight acceptance |
| **Biceps femoris (BF, hamstring)** | Knee flexion / hip extension; late swing deceleration |
| **Gluteus medius** | Frontal-plane pelvic stability in stance |

**≈ ASSUMPTION:** bilateral TA + GM + VL + BF (8 channels) as a strong default covering the classic swing/stance antagonist pairs. **⟶ DECIDE** based on channel count of your sEMG hardware.

---

## 3. System Architecture & Data Flow

```mermaid
flowchart LR
    subgraph Capture
      A[Orbbec RGB-D<br/>~30 Hz] 
      B[IMU x N<br/>100-200 Hz]
      C[sEMG x K<br/>1000-2000 Hz]
    end
    A --> S[Synchronization<br/>+ common timeline]
    B --> S
    C --> S
    S --> P1[Vision preproc<br/>MediaPipe + depth lift]
    S --> P2[IMU preproc<br/>calib, filter, orientation]
    S --> P3[sEMG preproc<br/>filter, rectify, envelope, MVC norm]
    P1 --> E[Gait event detection]
    P2 --> E
    E --> F[Feature extraction<br/>spatiotemporal, kinematics, EMG timing]
    P3 --> F
    F --> FUSE[Sensor fusion]
    FUSE --> ML[ML / analysis]
    ML --> OUT[Reports, dashboard, dataset]
```

### 3.1 The synchronization problem (do NOT underestimate this)
Three sensors at three different rates on (probably) three different clocks. Fusion is meaningless without a shared timeline.

**Strategy — hybrid timestamp + physical sync event:**
1. **Software timestamps:** every sample gets a host monotonic timestamp at acquisition (`time.perf_counter()` on a single capture host, or per-device clock + offset estimation).
2. **Physical sync marker at start & end of each trial:** subject performs a sharp, multimodally-visible action — a **heel tap / stomp** or **jump**. It creates a simultaneous spike in IMU accel, a visible pose event in the camera, and (if a muscle fires) sEMG. Use it to align streams by cross-correlation and to measure/correct clock drift.
3. **Resample to a master clock:** upsample vision (30 Hz) or downsample IMU as needed; keep sEMG at native rate but tag each sample's cycle phase. Common analysis grid = **normalized 0–100% gait cycle**, which sidesteps rate mismatch for cycle-averaged features.

**⟶ DECIDE (capture topology):** single host PC recording all three (simplest, recommended) vs. separate loggers (needs offline drift correction). If separate, budget explicit time for the sync-calibration script.

---

## 4. Hardware & Software Setup

### 4.1 Hardware checklist
- **Orbbec depth camera** (e.g., Astra / Femto / Gemini series). Confirm RGB + depth alignment support and SDK.
- **IMU(s):** 1 minimum (lumbar/pelvis), ideal 2–4 (both shanks ± both feet). ≈ ASSUMPTION: 2× shank-mounted for events + 1× pelvis for trunk.
- **sEMG system:** wireless preferred (Shimmer, Delsys Trigno, or Myoware/OpenBCI for budget). Note channel count & sample rate.
- **Capture host:** PC with USB3 for the camera; adequate storage (RGB-D is large — see §5.5).
- **Rig:** tripod, tape-marked walkway (known length for spatial calibration), consistent lighting.

### 4.2 Software stack

| Purpose | Tool |
|---|---|
| Language | **Python 3.10+** |
| Vision pose | **MediaPipe** (`mediapipe` — Pose Landmarker / Tasks API) |
| Camera SDK | **pyorbbecsdk** (Orbbec) or OpenNI2; `pyrealsense`-style API |
| Array / signal | numpy, scipy, pandas |
| IMU orientation | `ahrs` (Madgwick/Mahony/EKF) or custom |
| sEMG | scipy.signal; optionally `neurokit2` |
| ML (classical) | scikit-learn |
| ML (deep) | PyTorch |
| Viz | matplotlib, plotly; dashboard: Streamlit |
| Data format | Parquet (tabular signals), HDF5 (mixed), MP4/PNG + depth `.npy` |
| Config / repro | `pyproject.toml` / `requirements.txt`, `hydra` or YAML configs, `git` + DVC (optional for data) |

### 4.3 Future hardware setup checklist (Milestone 10)

Software foundation Milestone 0 is completed. These remaining hardware checks are future collection requirements; they do not reopen Milestone 0.
- [ ] Create venv/conda env; pin versions in `requirements.txt`.
- [ ] Verify Orbbec SDK captures aligned RGB + depth; save a 10 s test clip.
- [ ] Run MediaPipe on the test clip; confirm 33 landmarks + world landmarks.
- [ ] Read one IMU stream and one sEMG stream to disk with timestamps.
- [ ] Prototype the sync-event capture end-to-end (all three recording, do a stomp, verify you can see it in each stream).

---

## 5. Phase 1 — Data Collection Protocol

### 5.1 Subjects
- **≈ ASSUMPTION:** 5–15 healthy volunteers for v1 (intern scope). More if pursuing a classifier.
- Record: age, height, leg length (ASIS→medial malleolus), mass, sex, footwear. Leg length is needed for stride-length normalization.
- **Ethics/consent:** even for a student project, use a written consent form and anonymize IDs (`S01`, `S02`, …). **⟶ DECIDE:** does your institution require IRB/ethics approval? Resolve before collecting.

### 5.2 Conditions (per subject)
- **Speeds:** self-selected, slow, fast (≥3 trials each).
- **Optional variety** (if pursuing classification): straight walk, turn, stairs (if available), or simulated asymmetry (e.g., ankle brace) to create a "abnormal" class *ethically and with consent*.
- **Trial length:** capture ≥6–10 clean strides per foot per trial (walkway long enough, or treadmill).

### 5.3 Sensor placement (document with photos)
- **Camera (selected view: sagittal):** fixed height (~1.0–1.2 m), perpendicular to walking direction for the **sagittal view** (best for hip/knee/ankle flexion) OR a slight ¾ angle. **Decision:** use a **sagittal primary**; frontal/diagonal views may be supplementary for step width and visibility; note that sagittal walking crosses the frame, limiting the number of strides per pass — consider treadmill or multiple passes.
- **IMU:** rigid mount, aligned axes, on flat bony/segment surface (mid-shank, dorsum of foot, L5/sacrum). Mark orientation.
- **sEMG:** SENIAM sites; shave/abrade/clean skin; electrodes parallel to muscle fibers; reference on bony landmark.

### 5.4 Per-trial procedure
1. Start all recordings.
2. **Sync stomp** (start marker) — stand still 2 s, then a sharp heel stomp.
3. Subject walks the protocol.
4. **Sync stomp** (end marker).
5. Stop recordings. Log trial metadata (subject, condition, speed, notes) in a `trials.csv`.
6. **MVC trials for sEMG normalization:** separate maximal voluntary contraction against resistance for each muscle (needed to express activation as %MVC). Do these once per session.

### 5.5 Data budget & storage
- RGB-D at 30 Hz is heavy: **⟶ DECIDE** whether to store full RGB video (re-runnable pose) or only extracted landmarks + depth-at-landmarks (much smaller, not re-runnable). Recommend **store RGB video for ≥ pilot subjects**, landmarks-only once the pipeline is stable.
- Naming: `SXX_conditionYY_trialZZ_<modality>.<ext>`. One folder per subject.

### 5.6 Deliverable of Phase 1
A documented, synchronized **raw dataset** + `trials.csv` metadata + placement photos + a data-collection SOP so anyone can reproduce a session.

---

## 6. Phase 2 — Preprocessing (per modality)

### 6.1 Vision (Orbbec + MediaPipe)
1. **Pose estimation:** run MediaPipe Pose on each RGB frame → 33 landmarks. Use **world landmarks** (metric, hip-centered) and image landmarks (for depth lookup). Key indices: `23/24` hips, `25/26` knees, `27/28` ankles, `29/30` heels, `31/32` foot index (toe), `11/12` shoulders.
2. **Depth lifting → metric 3D:** for each landmark, sample the aligned depth map at its pixel to get `Z`; back-project with camera intrinsics `(fx, fy, cx, cy)` to get metric `(X, Y, Z)`. Prefer this over MediaPipe's estimated depth where the landmark is visible.
   - Handle invalid depth (holes/zeros): median over a small patch, or fall back to MediaPipe world-landmark z.
3. **Confidence gating:** drop/interpolate landmarks below a visibility threshold.
4. **Temporal filtering:** low-pass to kill jitter. **One-Euro filter** (good speed/lag tradeoff for pose) or **Savitzky-Golay** (order 2–3, window ~5–11 frames). Filter position, then derive velocity/acceleration.
5. **Coordinate frame:** define a consistent world frame (e.g., walking direction = X, vertical = Y). Establish scale/ground plane from the depth floor or the tape-marked walkway.

**Output:** clean metric 3D landmark time series per frame, on the master clock.

### 6.2 IMU
1. **Calibration:** gyro bias (still period), accel scale/bias, magnetometer hard/soft-iron (figure-8). Use the initial 2 s stand-still.
2. **Filtering:** low-pass accel/gyro (e.g., 4th-order Butterworth, cutoff ~15–20 Hz for gait).
3. **Orientation estimation:** sensor fusion filter — **Madgwick** or **Mahony** (fast, robust) or **EKF** — to get segment orientation (quaternions). Library: `ahrs`.
4. **Gravity removal / linear acceleration:** rotate accel to world frame, subtract gravity.
5. **Segment kinematics:** shank/foot angular velocity and orientation → useful for events and (with a biomechanical model) joint angles.

**Output:** per-IMU orientation + linear accel + angular velocity on the master clock.

### 6.3 sEMG (standard pipeline)
1. **Band-pass filter:** 20–450 Hz (4th-order Butterworth) — removes motion artifact (<20 Hz) and high-freq noise.
2. **Notch filter:** 50 or 60 Hz (+ harmonics) for mains interference. **⟶ DECIDE:** 50 Hz (most of world) vs 60 Hz (US) — match your grid.
3. **Full-wave rectification:** absolute value.
4. **Linear envelope:** low-pass the rectified signal (~6 Hz Butterworth) **or** moving RMS (window ~100–250 ms).
5. **Normalization:** divide by **MVC** peak per muscle → **%MVC** (enables cross-subject/session comparison). Alternatively peak-dynamic normalization if MVC unavailable.
6. **Quality checks:** SNR, baseline noise, check for saturation/clipping and ECG contamination (esp. trunk muscles).

**Output:** normalized muscle activation envelopes (%MVC) on the master clock.

### 6.4 Deliverable of Phase 2
Reproducible preprocessing modules (`preprocess/vision.py`, `imu.py`, `semg.py`) + a QA report (per trial: dropped frames, SNR, sync error).

---

## 7. Phase 3 — Gait Event Detection

The linchpin: everything spatiotemporal keys off **heel strike (HS)** and **toe off (TO)**.

### 7.1 Vision-based (MediaPipe kinematics)
- **Heel strike:** local minimum of heel vertical position / forward heel velocity → ~0 (foot lands). Or the **coordinate-based algorithm (Zeni et al.)** adapted to landmarks: HS ≈ max forward distance of heel relative to pelvis; TO ≈ max backward distance of toe relative to pelvis. This is robust and camera-friendly.
- **Toe off:** toe (foot index) leaves ground — vertical velocity turns positive / toe position rises.

### 7.2 IMU-based
- **Shank angular velocity method** (well-established): the mid-swing peak, then characteristic negative/positive peaks bracket HS and TO. Foot-mounted accel peaks also mark HS (impact spike) and TO.
- Higher temporal resolution than 30 Hz vision → more precise timing.

### 7.3 Fusion for events
- Use **IMU for precise timing** (high rate) and **vision to disambiguate/validate** (which foot, gross correctness), reconciling within a tolerance window (e.g., ±30 ms).
- Report per-method events and the fused result; this directly supports **application (C)** if chosen.

### 7.4 Deliverable
`events.py` producing per-foot HS/TO indices + a QA overlay (events drawn on video and on IMU traces).

---

## 8. Phase 4 — Feature Extraction

### 8.1 Spatiotemporal (from events + 3D positions)
| Parameter | Computation |
|---|---|
| Stride time | HS(i+1) − HS(i), same foot |
| Step time | HS(contra) − HS(ipsi) |
| Cadence | 60 / mean step time (steps/min) |
| Stance time | TO − HS (same foot) |
| Swing time | HS(next) − TO |
| Double support | overlap where both feet in stance |
| Stride length | forward displacement of ankle/heel between successive HS (metric, from 3D) |
| Step length | forward distance between feet at contralateral HS |
| Step width | mediolateral distance between ankles at HS |
| Gait speed | stride length / stride time (or distance/time over walkway) |
| Symmetry index | 2·|L−R|/(L+R)·100% for each param |
| Variability | coefficient of variation across strides |

### 8.2 Kinematics (joint angles from 3D landmarks)
- **Sagittal joint angles** from 3D vectors:
  - **Hip:** angle between trunk (shoulder→hip) and thigh (hip→knee).
  - **Knee:** thigh (hip→knee) vs shank (knee→ankle).
  - **Ankle:** shank (knee→ankle) vs foot (heel→toe).
- Compute per frame; **time-normalize each stride to 0–100%**; average across strides → mean ± SD angle curves (the classic clinical plots).
- Extract scalar features: peak flexion/extension, range of motion, angle at HS/TO.
- Cross-check against IMU-derived segment angles where available.

### 8.3 sEMG features (per muscle, per stride, cycle-normalized)
- Onset/offset timing (% cycle) via threshold on envelope (e.g., mean + 2–3·SD of baseline, with a minimum-duration rule).
- Peak & mean %MVC; integrated EMG.
- **Co-contraction index** for antagonist pairs (e.g., TA vs GM) over stance/swing.
- Ensemble-average activation curves across strides.

### 8.4 Deliverable
A tidy **feature table** — one row per stride (or per trial) with all params — plus per-cycle normalized curves. This is the ML input and the report backbone.

---

## 9. Phase 5 — Sensor Fusion

Two complementary fusion levels:

### 9.1 Signal/state-level fusion
- **Complementary or Kalman filter** to combine vision (absolute, low-rate, drift-free position) with IMU (high-rate, drift-prone orientation) for smoother, higher-rate segment kinematics than either alone.
- Vision corrects IMU drift; IMU fills vision's temporal gaps and occlusions.

### 9.2 Feature/decision-level fusion
- Concatenate features from all modalities into one vector for ML; or train per-modality models and fuse decisions (voting/stacking).
- Cross-validate the *claim* that fusion beats single modalities — a clean, publishable result and the natural evaluation for **application (C)**.

### 9.3 Deliverable
`fusion.py` + an ablation table: vision-only vs IMU-only vs sEMG-only vs fused, on the chosen task/metric.

---

## 10. Phase 6 — Machine Learning (Milestone 8 complete)

Applies once features/curves exist. Pick per §1.2 **⟶ DECIDE**.

### 10.1 Task options
- **Classification:** normal vs abnormal; activity/terrain; subject ID; speed class.
- **Event detection as sequence labeling:** deep model over windowed signals (alternative to rule-based §7).
- **Regression:** predict a continuous score/parameter (e.g., speed) or fill a missing modality.

### 10.2 Models
- **Classical (start here):** Random Forest / SVM / gradient boosting on the §8 feature table. Interpretable, works with small data, strong baseline.
- **Deep (if data supports):** 1D-CNN, **LSTM/GRU**, **Temporal Convolutional Network**, or a small Transformer over windowed multimodal time series. Consider CNN branches per modality merged before the classifier.

### 10.3 Protocol (non-negotiables)
- **Leave-One-Subject-Out (LOSO) cross-validation** — the honest test; never let the same subject appear in train and test.
- Normalize features within training folds only (avoid leakage).
- Handle class imbalance (stratify, class weights, or resampling).
- Report: accuracy, precision/recall/F1, confusion matrix; for regression MAE/RMSE/R².
- Baselines: majority class + single-modality models, to prove multimodal value.

### 10.4 Deliverable
Trained models + a reproducible `train.py`/`evaluate.py`, a results table with CIs, and an interpretability pass (feature importance / SHAP) tying predictions back to biomechanics.

---

## 11. Phase 7 — Validation & Evaluation

Even without motion capture, validate rigorously:

- **Cross-modal agreement:** vision-derived vs IMU-derived events/angles — **Bland-Altman** plots + **ICC** + MAE/RMSE. Report event-timing error in ms and % cycle.
- **Against literature norms:** do your spatiotemporal values and joint-angle curves fall in published healthy ranges? (Sanity + credibility.)
- **Repeatability:** within-subject across trials (CoV), and inter-session if possible.
- **⟶ DECIDE (gold standard):** if a Vicon/OptiTrack or force plate is *ever* available, run a small concurrent-validity study — hugely strengthens the work. Otherwise state the limitation explicitly.

**Deliverable:** a validation report with the above statistics and figures.

---

## 12. Phase 8 — Deliverables & Visualization

1. **Codebase** — modular, documented, reproducible (config-driven, seeded, `README` with run instructions).
2. **Dataset** — synchronized raw + processed + feature tables + metadata; anonymized; documented schema.
3. **Gait report per subject/trial** — auto-generated PDF/HTML: spatiotemporal table, symmetry, joint-angle curves (mean±SD), sEMG activation plots, events on video.
4. **Interactive dashboard** — Streamlit: load a trial, scrub video with pose overlay + synchronized IMU/sEMG traces + event markers + parameter panel.
5. **ML results** — model card, metrics, ablation (fusion value), interpretability.
6. **Final report / paper / slides** — methods, results, validation, limitations, future work.
7. **Reproducibility package** — environment file, seeds, scripts, `MODEL_CARD.md`, `DATA_CARD.md`.

---

## 13. Proposed Repository Structure

```
gait-multimodal/
├── README.md
├── requirements.txt / pyproject.toml
├── configs/                 # YAML: camera intrinsics, filter cutoffs, paths
├── data/
│   ├── raw/SXX/...          # rgb-d, imu, semg, trials.csv (gitignored / DVC)
│   ├── interim/             # synced, per-modality preprocessed
│   └── processed/           # feature tables, normalized cycles
├── src/gait/
│   ├── io/                  # readers: orbbec, imu, semg
│   ├── sync/                # timestamp align + sync-event detection
│   ├── preprocess/          # vision.py, imu.py, semg.py
│   ├── pose/                # mediapipe wrapper, depth lifting, filtering
│   ├── events/              # HS/TO detection (vision, imu, fused)
│   ├── features/            # spatiotemporal, kinematics, emg
│   ├── fusion/
│   ├── ml/                  # datasets, models, train, evaluate
│   ├── validation/          # bland-altman, icc, stats
│   └── viz/                 # plots, report generator
├── apps/dashboard/          # streamlit app
├── notebooks/               # exploration (kept clean)
├── scripts/                 # end-to-end CLI: collect, process, analyze
├── tests/
└── reports/                 # generated outputs, figures
```

---

## 14. Current milestones and work order

**Updated 2026-11-18.** The v1.0.1 local research release is audited. Milestones 0–9 and 11 are closed on the stated scope. Milestone 10 remains deferred.

| Milestone | Work | Current status and evidence |
|---|---|---|
| 0 | Foundation | Completed: package scaffold, environment, dataset acquisition and six dataset loaders. Hardware capture remains in milestone 10. |
| 1 | Core gait engine | Completed: events, spatiotemporal parameters and kinematics; labelled walking-speed MAPE 4.6% across 116 trials. |
| 2 | MediaPipe validation | Completed on 11 Toronto participants: frontal joint angles fail; stride-frequency error 1.4% with detection at least 70%. |
| 3 | Sagittal validation and four-estimator benchmark | Completed: post-fit Kuopio heel-strike MAE 14.3 ms. F1 at ±50 ms was 0.649 across 754 finite trial scores and 0.599 including 63 zero-true-positive trials. Toronto estimator comparison saved. |
| 4 | Depth to metric 3D validation | Completed: 14 participants, 115 eligible straight trials; mean measured errors 130.8 mm (posture) / 249.8 mm (gait), coverage 66.7% / 24.3%. Geometry checks pass; surface-versus-joint and calibration limitations remain. See [Milestone 4 report](gait-multimodal/reports/Milestone4_Depth_3D_Report.md). |
| 5 | sEMG pipeline | Completed on existing EMG. 167 matched trials from 58 participants produced 15,120 strides. A separate healthy overground reference supported broad activation timing. [Milestone 5 report](gait-multimodal/reports/Milestone5_sEMG_Report.md) |
| 6 | IMU pipeline and camera–IMU agreement | Completed: force-plate validation, orientation and knee implementation checks, and camera–suit timing agreement. Side-view camera–IMU joint-angle comparison is deferred to milestone 10. |
| 7 | Stroke cohort | Completed on the 138 healthy and 50 post-stroke participants. The [Milestone 7 report](gait-multimodal/reports/Milestone7_Stroke_Cohort_Report.md) documents side-labelled features, cohort contrasts and sensitivity to walking speed. |
| 8 | Machine learning | Completed on 187 participants. Forest balanced accuracy 95.64% and AUC 0.9933, speed alone 94.54% and 0.9634. [Milestone 8 report](gait-multimodal/reports/Milestone8_Gait_Classification_Report.md) |
| 9 | Camera–IMU fusion and ablation | Closed under the revised local-data scope. Conditional local-data evaluation: 157 trials from 7 evaluation participants; equal-participant mean trial RMSE 10.815° camera / 10.191° IMU / 9.927° fused. Timing and neutral-axis assumptions are unverified; paired improvement intervals span zero. Strict admission remains 0 trials. |
| 10 | Own synchronized recording | Deferred. Hardware and participants are unavailable. The synchronized capture protocol is retained for future work. |
| 11 | Final deliverables | Completed on local data and synthetic demonstration inputs. Combined report, reproducibility package, dashboard and fictional participant report. |

The detailed Milestone 4 tasks, outputs and exit criteria are in [Milestone4_Plan.md](Milestone4_Plan.md). The current stages and validation gates are in [Milestone9_Plan.md](Milestone9_Plan.md). Hardware and consent arrangements remain prerequisites for Milestone 10, not for the public-data depth validation.

### Milestone 11 closeout

Milestone 8 delivered held-out classification, uncertainty and research model refits. Milestone 11 combined the experiments, audited their strongest claims and verified a local demonstration with explicit failure behavior. See [the release audit](gait-multimodal/reports/Milestone11_Adversarial_Audit.md) and [demonstration guide](LIVE_DEMO.md).

The owner revised Milestone 9’s closure scope on 14 November 2026. The original strict validation requires verified camera timing, anatomical calibration and an independent reference. It is deferred with Milestone 10.

---

## 15. Risks & Mitigations

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| **Synchronization errors** | High | High | Sync stomps every trial; single capture host; cross-correlation check; report residual error |
| Occlusion / self-occlusion in sagittal view (far leg hidden) | High | Med | ¾ view or two cameras; lean on IMU for the occluded side; confidence gating |
| Depth holes / noisy Z at landmarks | Med | Med | Validity-aware patch median; label any fallback separately; validate ground plane |
| sEMG noise / motion artifact / cross-talk | High | Med | SENIAM prep, band-pass+notch, MVC normalization, QA gating |
| IMU drift | Med | Med | Madgwick/EKF, per-trial recalibration, vision correction |
| Too few subjects for ML | Med | High | Start with measurement (app A/C); if classifying, augment via windows, use LOSO, report honestly |
| Data volume (RGB-D) | Med | Low | Landmarks-only after pilot; compress; external storage |
| Ethics/consent gap | Low | High | Consent forms + anonymization before any collection; check IRB need |
| Scope creep | Med | Med | Lock the **⟶ DECIDE** target application in week 1 |

---

## 16. Release handoff

Use the [final report](gait-multimodal/reports/Final_Gait_Multimodal_Report.pdf) for mentor review and the [release guide](README.md) to run the demonstration or publish the prepared tree. Milestone 10 would require synchronized devices, consent and an independent reference before live capture and strict validation.

---

## 17. References / Further Reading (topics to look up)

- **Gait analysis fundamentals:** Perry & Burnfield, *Gait Analysis: Normal and Pathological Function*.
- **Coordinate-based gait event detection:** Zeni et al., 2008 (heel/toe relative to pelvis).
- **IMU shank-angular-velocity events:** Aminian et al.; foot-mounted ZUPT/event methods.
- **sEMG standards:** SENIAM guidelines; Merletti & Parker, *Electromyography*.
- **Pose:** MediaPipe / BlazePose documentation (Pose Landmarker Tasks API).
- **Orientation filters:** Madgwick (2010); Mahony; `ahrs` library docs.
- **Filtering:** One-Euro filter (Casiez et al., 2012).
- **Validation stats:** Bland & Altman (1986); ICC guidelines (Koo & Li, 2016).

---

*End of plan. Update the **⟶ DECIDE** items as they are resolved and bump the version.*
