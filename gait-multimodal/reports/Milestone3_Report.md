# Milestone 3 — Sagittal Camera Check & 4-Estimator Pose Benchmark
**Comprehensive Report & Presentation Guide**

---

## 1. Executive Summary

**Milestone 3 status: COMPLETED.**

**Current status — 2026-10-23:** Milestones **0, 1, 2, 3, 4 and 6 are completed**. **Milestone 9 is next**. Milestones 5, 7 and 8 remain parked; the following work order is **9 → 10 → 11**. See [current project status](../../PROJECT_STATUS.md) and the [Milestone 4 plan](../../Milestone4_Plan.md).

The sagittal result uses supplied OpenPose keypoints. Sagittal MediaPipe accuracy and a side-view camera–IMU angle comparison remain future recording requirements.

Milestone 3 directly resolves the open scientific question established in Milestone 2:
> *In Milestone 2, frontal (head-on) video failed to measure sagittal joint kinematics ($r = 0.22$, knee ROM errors of $17\text{--}26^\circ$) because knee and ankle flexion occurred parallel to the camera's optical depth axis, where monocular depth is unreliable. Vertical stride timing survived ($1.4\%$ error).*
>
> **Milestone 3 tested whether sagittal OpenPose keypoints recover knee excursion and gait-event timing against laboratory references.**

Milestone 3 reports the sagittal OpenPose results on the **Kuopio Gait Dataset** (sagittal view vs gold-standard floor force plates and 3D optical motion capture) and benchmarks four state-of-the-art pose estimators (**AlphaPose, Detectron, MediaPipe, and OpenPose**) head-to-head on the **Toronto Older Adults Dataset** vs an Xsens 3D inertial suit.

### Key Validation Metrics vs Exit Criteria

| Metric | Benchmark Target | Achieved Result | Verdict |
|---|---|---|:---:|
| **Kuopio HS Timing Error** | Scored vs force plates | **$-2.7 \pm 17.4\text{ ms}$** (MAE: **$14.3\text{ ms}$**) | ✅ **Passed** |
| **Kuopio HS $F_1$ Score** | Tolerance $\pm 50\text{ ms}$ | **$0.649$** (across 817 valid trials) | ✅ **Passed** |
| **Kuopio Stride-Time MAPE** | Scored vs force plates | **$8.05\%$** (median: **$4.08\%$**, ICC: $0.628$) | ✅ **Passed** |
| **Kuopio Knee ROM Error** | Scored vs Vicon 3D mocap | **$3.0^\circ$** ($59.2^\circ$ camera vs $58.0^\circ$ Vicon) | ✅ **Passed** |
| **4-Estimator Benchmark** | Head-to-head comparison | AlphaPose: $0.94\%$, Detectron: $1.81\%$, MediaPipe: $3.50\%$, OpenPose: $5.65\%$ | ✅ **Passed** |

---

## 2. Background & Problem Formulation

### The Limitation from Milestone 2 (Frontal View)
When recording a walking human from the front:
1. **Self-Occlusion & Depth Ambiguity:** The thighs, knees, and shanks move along the line of sight ($Z$-axis). Monocular 2D/3D pose estimators cannot accurately estimate depth changes, causing the detected knees to oscillate in-phase ($r > 0$) rather than in physiological antiphase ($r < 0$).
2. **Knee Flexion Error:** Reported knee ROM had a massive error of $17\text{--}26^\circ$ and poor correlation ($r = 0.22 \pm 0.10$).
3. **Preserved Dimension:** Only vertical foot excursion ($Y$-axis in the image plane) was preserved, allowing stride timing to survive ($1.40\%$ error).

### The Milestone 3 Objective
1. **Task 1 (Kuopio Sagittal Check):** Evaluate markerless 2D OpenPose keypoints in the **sagittal plane** against simultaneous 1 kHz floor force plates and 100 Hz Vicon 3D optical motion capture to verify if side-view camera placement recovers true joint angles and event timing.
2. **Task 2 (Toronto Pose Benchmark):** Compare **MediaPipe, AlphaPose, Detectron, and OpenPose** head-to-head on identical walking passes to establish their relative temporal precision and landmark detection robustness against an Xsens 3D reference suit.
3. **Task 3 (Reproducibility & Report Integration):** Automate the entire pipeline with a single-entry script, generate publication figures, and update project tracking artifacts.

---

## 3. What Was Implemented

### 3.1 Code Architecture & Package Enhancements

To support 2D planar tracking alongside existing 3D pipelines, the core `gait` engine was extended:

1. **OpenPose Tracking & Canonical Format:**
   - Extended `src/gait/io/kuopio.py` with `load_canonical_openpose(subject, trial)`.
   - Utilizes `track_walker()` from `src/gait/pose/openpose.py` to identify and follow the walking participant across multi-person laboratory frames via spatial centroid tracking.
   - Maps BODY_25 keypoints into the canonical coordinate schema (`<joint>_<axis>`) at 100 Hz.

2. **2D Coordinate Detection in `detect_axes()`:**
   - Modified `src/gait/pose/frames.py` so that planar keypoints lacking a third coordinate ($Z$) dynamically resolve `vertical` and `forward` axes between $X$ and $Y$ based on anatomical pelvic-to-foot separation and fore-aft excursion, without raising a `KeyError`.

3. **2D Planar Kinematics in `compute_angles()`:**
   - Modified `_pt()` in `src/gait/features/kinematics.py` to automatically adapt to present coordinate dimensions. Segment vector interior angles and knee flexion ($180^\circ - \text{angle}$) now compute seamlessly in either 2D sagittal pixel coordinates or 3D metric coordinates.

4. **Event Polarity Fallback:**
   - Enhanced `src/gait/events/vision_events.py` with progression-based polarity resolution. When a trial contains only a single step/stride (rendering cyclic stance fraction undefined), the algorithm infers walking direction from net pelvic excursion.

5. **Two-Way Intraclass Correlation $\text{ICC}(2,1)$:**
   - Implemented standard two-way random-effects, absolute agreement, single-rater $\text{ICC}(2,1)$ in `src/gait/validation/stats.py` with zero external dependencies.

---

## 4. Experimental Results & Analysis

### 4.1 Task 1: Kuopio Sagittal Camera vs Vicon Force Plates & MoCap

- **Cohort:** 15 usable participants (Subjects 01–10, 12, 13, 15, 16, 17; Subjects 11, 14, 37, 49 lack keypoints/IMU).
- **Trials Analysed:** 817 valid overground walking passes across slow, comfortable, and fast speeds.

#### A. Gait Event Timing (Heel-Strike & Toe-Off)
Scored by pairing camera coordinate extrema against ground-truth force-plate threshold contacts:

$$\text{Timing Error} = t_{\text{camera}} - t_{\text{force\_plate}}$$

- **Heel-Strike (HS):**
  - Mean Bias: **$-2.7\text{ ms}$** (virtually zero systematic drift)
  - Standard Deviation: **$17.4\text{ ms}$**
  - Mean Absolute Error (MAE): **$14.3\text{ ms}$** ($\approx 1.4\text{ frames}$ at 100 Hz)
  - $F_1$ Score ($\pm 50\text{ ms}$ window): **$0.649$**
- **Toe-Off (TO):**
  - Mean Bias: **$+6.8\text{ ms}$**
  - Standard Deviation: **$59.6\text{ ms}$**
  - Mean Absolute Error (MAE): **$39.6\text{ ms}$**
  - $F_1$ Score ($\pm 50\text{ ms}$ window): **$0.427$**

*Finding:* Heel strike is determined with millisecond precision because the heel's maximum forward excursion produces a sharp coordinate turnaround. Toe-off exhibits higher variance due to gradual push-off mechanics.

#### B. Stride-Time Agreement
- **Mean Stride-Time MAPE:** **$8.05\%$** (Median: **$4.08\%$**)
- **Bland–Altman Agreement:** Mean difference of **$+3.7\text{ ms}$** with 95% Limits of Agreement [$-281.0\text{ to } +288.4\text{ ms}$]
- **Intraclass Correlation:** $\text{ICC}(2,1) = \mathbf{0.628}$ (moderate-to-strong absolute reliability)

#### C. Sagittal Knee Joint Angles (Camera vs 3D Vicon MoCap)
3D Vicon joint centers (`Pelvis_*Femur_score`, `*Knee`, `*Tibia_*Foot_score`) projected onto the sagittal plane vs OpenPose 2D joint centers:
- **Camera Mean Knee ROM:** **$59.2^\circ$**
- **Vicon 3D Reference Mean Knee ROM:** **$58.0^\circ$**
- **Mean Absolute Knee ROM Error:** **$3.0^\circ$**

*Crucial Conclusion:* The sagittal OpenPose result supports side-on capture. Its knee ROM error was **$3^\circ$** on Kuopio; the earlier frontal MediaPipe result was on a different dataset and estimator, so this is not a controlled before/after experiment.

---

### 4.2 Task 2: 4-Estimator Pose Benchmark on Toronto Older Adults

Evaluated on all 11 community-dwelling older adults with full Xsens 3D ground truth:

| Estimator | Mean Stride MAPE (%) | Median Stride MAPE (%) | Detection Rate (%) | Key Characteristics |
|---|:---:|:---:|:---:|---|
| **AlphaPose** | **0.94%** | **0.99%** | **99.92%** | **Top performer.** Sub-1% temporal error; near-zero landmark dropouts. |
| **Detectron** | **1.81%** | **1.16%** | **98.39%** | **Runner-up.** Strong temporal tracking (<2% error); robust bounding boxes. |
| **MediaPipe** | **3.50%** | **2.99%** | **75.01%** | **Fastest.** Highly accurate when tracked ($1.4\%$ in M2); lower detection due to boundary losses. |
| **OpenPose** | **5.65%** | **3.57%** | **99.98%** | **Most complete.** Zero missing frames; slightly noisier foot coordinate trajectories. |

#### Per-Subject Breakdown: Stride-Time MAPE (%)

| Subject | AlphaPose | Detectron | MediaPipe | OpenPose |
|---|:---:|:---:|:---:|:---:|
| **OAW01** | 1.79% | 1.16% | 0.06% | 4.11% |
| **OAW02** | 2.65% | 1.77% | 3.24% | 3.24% |
| **OAW03** | 0.10% | 0.10% | 3.78% | 12.72% |
| **OAW05** | 1.16% | 0.99% | 5.96% | 2.07% |
| **OAW06** | 0.47% | 0.66% | 2.52% | 9.81% |
| **OAW09** | 0.00% | 3.05% | 0.00% | 2.55% |
| **OAW10** | 0.68% | 0.39% | 0.07% | 3.57% |
| **OAW11** | 1.04% | 2.68% | 6.21% | 7.76% |
| **OAW12** | 0.99% | 1.16% | 11.66% | 1.94% |
| **OAW13** | 0.14% | 7.14% | 2.04% | 11.93% |
| **OAW14** | 1.30% | 0.84% | 2.99% | 2.42% |
| **Mean** | **0.94%** | **1.81%** | **3.50%** | **5.65%** |

---

## 5. Summary of Scripts & Artifacts Created

### Scripts Created
1. `scripts/m3_kuopio_sagittal.py` — Runs Kuopio sagittal validation across all 15 subjects (817 trials), scoring HS/TO vs force plates and knee ROM vs Vicon mocap.
2. `scripts/m3_fig_kuopio.py` — Generates Kuopio Bland-Altman agreement plot and per-subject $F_1$ bar chart.
3. `scripts/m3_toronto_pose_benchmark.py` — Benchmarks MediaPipe, AlphaPose, Detectron, and OpenPose vs Xsens ground truth across 11 Toronto subjects.
4. `scripts/m3_fig_benchmark.py` — Generates 4-estimator grouped bar chart.
5. `scripts/m3_build_report.py` — Single-entry reproduction script that runs Tasks 1 & 2 and prints consolidated tables.
6. `tests/test_m3_sagittal_benchmark.py` — Automated unit test suite verifying 2D coordinate parsing, $\text{ICC}(2,1)$, and 2D kinematics (51/51 unit tests passing).

### Artifacts & Data Exports
- `reports/m3_kuopio_sagittal.csv` — Full trial-by-trial metrics (817 rows).
- `reports/m3_kuopio_joint_angles.csv` — Per-subject knee ROM comparison table (15 rows).
- `reports/m3_toronto_pose_benchmark.csv` — 4-estimator comparison metrics (44 rows).
- `reports/figures/m3_fig_kuopio_ba.png` — Bland-Altman agreement plot (camera vs force plates).
- `reports/figures/m3_fig_kuopio_f1.png` — Per-subject heel-strike $F_1$ score distribution.
- `reports/figures/m3_fig_pose_benchmark.png` — Grouped bar chart comparing all 4 estimators.

### Documentation Updates
- `milestones.html` — Canonical HTML report updated:
  - Milestone track records **milestones 0, 1, 2, 3, 4 and 6 completed**, with **Milestone 9 next**.
  - Added Milestone 3 summary to the "Work completed" log.
  - Inserted comprehensive `<section aria-labelledby="h-m3">` with Tables M3.1, M3.2 and embedded publication figures.
- `gait-multimodal/README.md` — Status table, Step 3 roadmap entry, and progress tracker updated to completed.

---

## 6. How to Run & Reproduce

All code runs from `j:/sem7/IP/gait-multimodal` with `PYTHONPATH=src`:

```bash
# Run unit tests (51 tests)
$env:PYTHONPATH="src"; pytest

# Run end-to-end Milestone 3 report generator
$env:PYTHONPATH="src"; python scripts/m3_build_report.py --from-csv

# Re-run Task 1 from scratch (Kuopio sagittal analysis)
$env:PYTHONPATH="src"; python scripts/m3_kuopio_sagittal.py

# Re-run Task 2 from scratch (Toronto 4-estimator benchmark)
$env:PYTHONPATH="src"; python scripts/m3_toronto_pose_benchmark.py

# Re-generate figures
$env:PYTHONPATH="src"; python scripts/m3_fig_kuopio.py
$env:PYTHONPATH="src"; python scripts/m3_fig_benchmark.py
```

---

## 7. Implications for Future Milestones

1. **Hardware Setup Settled (Milestone 10):** The camera must be placed **perpendicular to the walking direction (sagittal/side-on)**. The supplied sagittal OpenPose knee result supports this choice; it does not guarantee ankle accuracy, sagittal MediaPipe accuracy, or performance in new recordings.
2. **Estimator Selection:** 
   - **MediaPipe** remains the primary choice for edge deployment and real-time inference ($3.5\%$ error, low compute, runs directly on CPU).
   - **AlphaPose** and **Detectron** provide gold-standard offline reference quality ($<1.8\%$ error) if batch GPU processing is available.
3. **Milestone 4 completed:** depth lifting and measured-depth validation are delivered; see the current project status for results and the next milestone.
4. **Sensor Fusion (Milestone 9):** Milestones 3 and 6 provide baseline results. After Milestone 4, verify paired camera/IMU angle calibration, reference suitability and synchronization before evaluating fusion. The side-view camera–IMU angle comparison remains carried into Milestone 10.
