# Milestones 0, 1 and 2 Report

**What was built, how it works, and what the results show**

Gait Multimodal project | Foundations, gait engine and MediaPipe baseline | 24 October 2026

## 1. Executive summary

Milestones 0, 1 and 2 established the project foundation, implemented a reusable gait analysis engine, and tested a camera pose baseline on real recordings. They answer three different questions: can we read suitable data, can our calculations recover meaningful gait quantities from a skeleton, and how well does a camera pose estimator preserve those quantities?

**Milestone 0 built the working environment and dataset portfolio.** The repository contains a Python package, configuration files, tests and loaders for six downloaded dataset families. The portfolio supplies depth, video, inertial signals, muscle signals and clinical data across different studies. These recordings must retain their original participant and trial identities; combining unrelated people from different datasets would not create a synchronized multimodal experiment.

**Milestone 1 implemented the gait engine.** A canonical skeleton is converted into walking direction, heel-strike/toe-off candidates, stride time, estimated stride length, cadence, speed, symmetry and geometric joint-angle curves. A fresh local reproduction recovered the historical speed results on 116 straight-walking trials from 14 participants: Pearson correlation 0.987, mean absolute error 0.025 m/s and mean absolute percentage error 4.62%, relative to the prescribed speed labels. These are useful end-to-end consistency results, rather than independent event-timing or anatomical-angle validation.

**Milestone 2 connected MediaPipe to that engine.** The pipeline reads actual Toronto walking videos, runs a pretrained pose model, caches canonical landmarks and compares camera-derived knee/ankle signals with Xsens output for 11 subjects. Detection averaged 75.01%. Mean joint-angle correlations were only 0.217-0.230, and mean RMSE ranged from 16.74 to 26.20 degrees. Timing estimates were more promising, although their historical aggregation can hide opposite errors between legs. This negative angle result motivated the sagittal-view benchmark in Milestone 3 and the depth investigation in Milestone 4.

| Milestone | Main deliverable | Evidence and outcome |
|---|---|---|
| 0 | Package, data organization and loaders | Six local dataset families; multiple real input formats supported |
| 1 | Skeleton-to-gait calculation engine | 116/117 eligible straight trials yielded finite speed; MAE 0.025 m/s against prescribed speed |
| 2 | Video-to-pose baseline and comparison | 11 subjects; 75.01% detection; weak knee/ankle waveform agreement |

Completion means the scoped software and evaluation were delivered. It does not imply that every numerical target was met or that the system is ready for clinical decisions. The project currently records Milestones 0, 1, 2, 3, 4 and 6 as completed, with Milestone 9 in progress.

## 2. Aim, boundaries and report assembly

### 2.1 Project aim

The broader project investigates gait using camera observations, depth measurements, wearable inertial sensors and surface electromyography. A practical system needs reliable input readers, consistent units and landmark names, meaningful gait features, and evidence about each modality's limitations before fusion or machine learning can be evaluated.

Milestone 0 addressed availability and infrastructure. Milestone 1 implemented calculations on existing skeletons so the mathematics could be tested separately from pose estimation. Milestone 2 introduced a real camera model, making estimation failures visible instead of assuming that a plausible skeleton was accurate.

### 2.2 What these milestones do and do not establish

- They implement loading, processing, feature calculation, cached video inference and baseline evaluation.
- They do not train a new pose network, deliver an sEMG analysis milestone, establish stroke classification, or validate fused camera/IMU angles.
- Milestone 1 uses an Xsens-derived skeleton as input and prescribed walking speed as the comparison label. It does not validate camera pose accuracy.
- Milestone 2 compares a camera estimate with an inertial reference. That reference is useful for the baseline comparison, but cannot also be the fused IMU input and the independent reference in Milestone 9.

### 2.3 How to combine this report later

This report follows the same progression as the Milestone 3/4 and Milestone 6 reports: summary, scope, data, method, settings, results, file guide, problems, limitations and next steps. Each milestone is identified explicitly so its material can become a separate chapter in the final report.

Keep this Markdown file as the editable content source and regenerate its Word counterpart with the maintained builder. Equation and figure numbers are local to this report. When assembling the final report, renumber captions and equations, consolidate the glossary and references, and use the current project status for the overall roadmap. Preserve each result's dataset, denominator, units, selection criteria and date. A chapter showing implementation completion must not be rewritten as an accuracy claim.

## 3. Milestone 0: foundation and local data portfolio

### 3.1 What was implemented

The project is organized as a Python package under `src/gait`, with separate areas for input/output, pose, events, features, preprocessing, synchronization, validation, fusion and machine learning. Scripts provide reproducible experiment entry points, while tests exercise important mathematical behavior without requiring multi-gigabyte datasets.

`pyproject.toml` declares the package, Python 3.10 or newer and pytest discovery. `configs/default.yaml` records paths, a reproducibility seed, intended pose/synchronization settings and event methods. A configuration entry is an intended or selectable behavior; it is not proof that every historical milestone runner consumes that setting. The original M1 and M2 scripts also contain explicit constants, listed in Section 5.

Data are separated into external releases, raw own recordings, intermediate outputs and processed analysis inputs. Reports hold result tables and figures. Downloaded source files remain separate from derived outputs so preprocessing can be reproduced without editing the supplied data.

### 3.2 Why multiple datasets were selected

The locally held datasets serve different purposes. Their complementary coverage lets the project develop camera, depth, inertial, muscle and clinical components before collecting a small synchronized experiment. No locally downloaded release has yet been qualified as a complete independent validation source for every intended modality together.

| Dataset family | Locally available evidence | Main project role | Boundary |
|---|---|---|---|
| Multi-gait-posture | 367 processed trials, 14 participants; raw depth archives and calibration | M1 gait calculations; M4 depth geometry | Supplied 2D pixels are projected from Xsens, not an independent camera pose estimate |
| Toronto older-adult gait | 28 video files for 14 participants; 11 Xsens subjects and 11 cached bottom-view pose runs | M2 real RGB pose baseline | Current comparison uses frontal walking footage and the 11 available Xsens subjects |
| Kuopio gait | First archive; 15 subjects with IMU/OpenPose files; optical C3D recordings | M3 sagittal benchmark and local M9 candidate | No raw video in the inspected archive; angle-fusion timing/calibration remains unverified |
| PhysioNet multimodal gait | 168 matched local IMU/force-plate trials | M6 inertial/event validation; later muscle work | This local input path has no matching camera-angle stream |
| Stroke gait 138/50 | 138 able-bodied and 50 post-stroke participant records in MATLAB/HDF5 files | Later clinical cohort work | Loading the cohort is not completion of Milestone 7 |
| HuGaDB | Inertial, muscle and activity-labelled text recordings | Small-format prototyping and later sEMG/ML work | Activity labels are not independent camera joint-angle truth |

Counts above are the current local inventory or named completed audits, rather than a claim that every file was freshly downloaded or fully revalidated on the report date. Historical project notes record successful multi-gait-posture checksum verification (38/38) and PhysioNet checksums (713/713); those full archive checksums were not rerun for this report.

The local inventory finds 364 `.txt` files under HuGaDB, which includes whatever text files the release contains. The actual trial reader selects the `HGD_v*` and `HuGaDB_v*` filename patterns. The file count must not be presented as 364 verified experimental trials.

### 3.3 Loader responsibilities

| File | Responsibility |
|---|---|
| `src/gait/io/hugadb.py` | Parse text recordings and headers; expose activity/subject metadata, sensor counts, physical conversions and a time column |
| `src/gait/io/multi_gait_posture.py` | List processed trials; read 2D/3D skeletons and frame associations; later additions read calibrated raw depth from ZIP archives |
| `src/gait/io/toronto.py` | Identify available Xsens subjects, read reference skeletons, expose videos and supplied pose folders |
| `src/gait/io/stroke_gait.py` | Read MATLAB v7.3/HDF5 cohort records, demographics, events and normalized signals |
| `src/gait/io/physionet_multimodal.py` | Associate inertial and force files and read exported segment signals |
| `src/gait/io/kuopio.py` | Read sensor orientations, OpenPose trajectories and optical/force measurements for the later sagittal and inertial work |

The current package contains additions from subsequent milestones. The presence of a depth helper or fusion helper in today's source does not mean that feature was already implemented during Milestone 0. This report describes the foundation's role while pointing to the files currently used to reproduce the work.

### 3.4 Common skeleton representation

Skeleton tables use columns such as `pelvis_x`, `left_upper_leg_y` and `right_foot_z`, with one row per sample. The canonical names describe landmarks in a shared software schema. Each loader remains responsible for documenting their physical meaning, coordinate frame, units and timing.

For example, the MediaPipe ankle landmark is stored as `left_foot`, and its hip landmark as `left_upper_leg`. This lets downstream code consume the same columns as an Xsens skeleton, but does not make the anatomical definitions identical. MediaPipe world landmarks are model-estimated coordinates, rather than independent depth measurements.

Metric 3D positions, normalized image coordinates, pixel positions, sensor quaternions and stride-normalized curves are different data types. Their units and time bases must be preserved. A 1001-point normalized gait cycle, for example, is a phase grid and must not be interpreted as 1001 chronological sensor samples.

### 3.5 Foundation results and acceptance

The foundation made it possible to read several real release formats, keep large external data outside the source package, and reuse one analysis engine across loaders. Smoke tests cover package imports, a right-angle calculation, the depth backprojection center and basic validation helpers. These checks establish software behavior; they do not validate all downloaded recordings or any clinical conclusion.

The main lesson was that modality names alone are insufficient. A release described as containing depth and inertial data may lack RGB video, or provide pose pixels derived from the reference skeleton. Identifying those distinctions early prevented unsupported claims later in the project.

## 4. Methods for Milestones 1 and 2

### 4.1 Milestone 1 processing flow

The M1 runner selects straight-walking trials, loads the metric 3D skeleton, infers its axes, detects foot-event candidates and calculates spatiotemporal quantities. Joint-angle and cycle utilities are part of the reusable engine; the speed validation runner itself reports speed, length, time, cadence, left stance and stride counts.

The processing chain is:

`processed 3D skeleton -> axis inference -> relative foot signals -> event candidates -> stride features -> comparison with prescribed speed`.

This design isolates the gait mathematics from camera model errors. It also avoids estimating forward speed solely from pelvis displacement, which is unsuitable when a camera moves with the walker.

### 4.2 Automatic axis detection

`pose/frames.py` infers the vertical axis from pelvis-to-foot separation. Among the remaining axes, the one with the largest foot excursion relative to the pelvis is treated as forward. The remaining axis is lateral. The calculation is NaN-aware so isolated missing landmarks do not silently decide the coordinate system.

**Equation 1. Vertical-axis selection.**

<!-- eq:E01 -->
$$
a_v = \operatorname*{argmax}_{a\in\{x,y,z\}} \left|\overline{P_a} - \frac{\overline{F_{L,a}}+\overline{F_{R,a}}}{2}\right|.
$$

Here P is pelvis position, F is foot position, the bar is a temporal mean, and a is a candidate coordinate axis. Forward selection uses the largest mean peak-to-peak relative foot excursion over the nonvertical axes. These are geometry heuristics for the tested walking recordings; they are not a complete calibration solution for arbitrary motion or pathological gait.

### 4.3 Relative-foot event detection

`events/vision_events.py` implements a coordinate method inspired by Zeni-style gait event detection. Foot and toe forward coordinates are measured relative to the pelvis. This removes global translation from the event signal.

**Equation 2. Pelvis-relative trajectories.**

<!-- eq:E02 -->
$$
d_F(t)=x_F(t)-x_P(t),\qquad d_T(t)=x_T(t)-x_P(t).
$$

The code smooths trajectories with a Savitzky-Golay polynomial, then identifies extrema using SciPy peak detection. For the selected forward polarity, a forward foot maximum is a heel-strike candidate and a backward toe minimum is a toe-off candidate. Minimum peak separation is 0.6 seconds, and prominence is 15% of the signal's full span.

The event foot in the default mapping is the `*_foot` landmark, which is an ankle/foot proxy in several loaders. Consequently, the output is a coordinate-derived contact candidate, not a measured force contact. Even though MediaPipe also exports heels, this default event configuration does not automatically use them.

The implementation tries both forward signs and chooses the candidate whose estimated stance fraction is closest to 0.60. With too few events, it can fall back to pelvis displacement. The 0.60 value is a polarity prior; the algorithm does not force every trial to have 60% stance. Because this choice uses a walking-shape assumption, it should be revisited for unusual gait and independently validated with force measurements.

### 4.4 Stride time, stance and swing

Successive heel strikes of the same side define a stride. The first toe-off candidate inside that interval divides stance from swing.

**Equation 3. Time quantities for one stride.**

<!-- eq:E03 -->
$$
T_{stride}=\frac{h_{i+1}-h_i}{f_s},\quad T_{stance}=\frac{o_i-h_i}{f_s},\quad T_{swing}=\frac{h_{i+1}-o_i}{f_s}.
$$

Here h is a heel-strike row index, o is the intervening toe-off row index, and f_s is the supplied sampling rate. The M1 runner passes 30 Hz. It uses row index divided by rate rather than the detailed synchronization map; timing irregularity must therefore be examined before reusing these outputs for precision timing claims.

Per-side mean stride time comes from successive heel strikes. The trial stride time is the NaN-aware mean of the left and right side means. The code reports left stance percentage in the historical speed table; that column is not a pooled bilateral stance percentage.

### 4.5 Length, speed and cadence

At a heel-strike candidate the engine measures the fore-aft separation between the two feet, takes its absolute value and averages it per side. Adding the left and right side mean step lengths produces an estimated stride length. This is a landmark-based approximation appropriate to the tested representation, rather than an independent measurement of traveled ground distance.

**Equation 4. Trial length, speed and cadence.**

<!-- eq:E04 -->
$$
L_{stride}=\overline{L_{step,L}}+\overline{L_{step,R}},\qquad v=\frac{L_{stride}}{T_{stride}},\qquad C=\frac{120}{T_{stride}}.
$$

Lengths are in metres, time in seconds, speed in metres per second and cadence in steps per minute. The factor 120 represents two steps per stride and 60 seconds per minute. Separate NaN-aware side aggregation is useful when one side has incomplete events, but such fallback needs a quality flag in later clinical work.

### 4.6 Symmetry index

The engine calculates side differences for step length and stride time using a dimensionless symmetry index.

**Equation 5. Bilateral symmetry index.**

<!-- eq:E05 -->
$$
SI=\frac{200\lvert L-R\rvert}{L+R}.
$$

L and R are positive side-specific measurements. Zero indicates equal values; larger values indicate greater difference. The formula is returned only when both values are finite and their sum is nonzero. A symmetry value is a descriptive feature, not a diagnosis, and this milestone did not validate it on the stroke cohort.

### 4.7 Geometric angles

`features/kinematics.py` calculates an interior angle from two vectors meeting at a landmark. It rejects missing or zero-length vectors and clips the normalized dot product to the arccosine domain.

**Equation 6. Interior angle at joint B.**

<!-- eq:E06 -->
$$
\phi(A,B,C)=\cos^{-1}\!\left(\frac{(A-B)\cdot(C-B)}{\lVert A-B\rVert\,\lVert C-B\rVert}\right).
$$

The result is converted to degrees. Knee flexion is 180 degrees minus the hip-knee-ankle interior angle. Ankle dorsiflexion is 90 degrees minus the knee-ankle-toe interior angle. Hip flexion is 180 degrees minus the angle between the upward trunk vector and the hip-to-knee thigh vector.

**Equation 7. Implemented knee and ankle conventions.**

<!-- eq:E07 -->
$$
\theta_K=180^\circ-\phi(H,K,A),\qquad \theta_A=90^\circ-\phi(K,A,T).
$$

These are unsigned 3D included-angle constructions with fixed offsets. Their magnitudes are invariant to a common rigid coordinate change, but they are not a full signed anatomical joint-coordinate system and are not explicitly projected into a calibrated sagittal plane. Calling the outputs flexion or dorsiflexion does not remove differences between camera landmarks and biomechanical segment definitions.

In the Toronto comparison, `trunk_top='pelvis'` is used for Xsens because the loader exposes a lower-limb skeleton. This makes its trunk vector zero and hip output undefined. The validation intentionally selects knee and ankle columns only; it does not establish Toronto hip-angle accuracy.

### 4.8 Cycle normalization and range of motion

Each heel-strike-to-next-heel-strike interval is interpolated to 101 phase points. Mean and standard-deviation curves summarize multiple cycles. The implementation uses the slice from the first heel strike up to, but excluding, the next heel-strike sample, then maps that slice to 0-100%. This endpoint convention should remain explicit when comparing with other cycle exporters.

**Equation 8. Range of the mean cycle curve.**

<!-- eq:E08 -->
$$
ROM=\max_{p}\overline{\theta(p)}-\min_{p}\overline{\theta(p)}.
$$

p denotes cycle phase. This M1 helper's range of a mean curve is different from a percentile-based trial ROM or the mean of individual cycle ROMs. These definitions must not be interchanged when assembling results from later milestones.

### 4.9 Milestone 2 camera pipeline

`pose/mediapipe_pose.py` opens video with OpenCV, converts frames from BGR to RGB, runs MediaPipe PoseLandmarker in VIDEO mode and writes one canonical skeleton row for every processed frame. It uses the full pretrained pose model, one person, and 0.5 detection, presence and tracking thresholds.

The model has 33 landmark locations. Hips, knees, ankles, heels and foot-index points are mapped into the shared schema. Pelvis is the midpoint of the hips; the shoulder midpoint is a trunk-top proxy. `world=True` chooses the model's world-landmark coordinates for angle calculations. This remains learned monocular 3D, rather than the calibrated depth lifting implemented in M4.

Video timestamps are based on source frame number and the reported frame rate. A frame with no detected pose is retained as a missing row, preserving the original inference timeline. Visibility is retained as a summary, but the M2 comparison does not apply a new per-joint visibility filter. The `model_complexity` wrapper argument does not choose between models in this Tasks API implementation; the selected task asset does.

`step2_run_mediapipe.py` stores each subject/view result in Parquet and skips an existing cache unless explicitly forced through the Python function. Caching makes repeat analysis fast and avoids silently rerunning an expensive model whenever a chart is changed.

### 4.10 Camera/reference alignment

MediaPipe and Xsens have different rates and recording starts. `validation/align.py` resamples finite values to a common 50 Hz grid, centers each signal, searches cross-correlation for a constant lag, trims to the overlapping samples and computes agreement. The M2 runner allows a search of plus or minus 30 seconds for each compared angle independently.

**Equation 9. Index-lag selection.**

<!-- eq:E09 -->
$$
k^*=\operatorname*{argmax}_{\lvert k\rvert\leq K}\sum_n\bigl(a_n-\overline a\bigr)\bigl(b_{n-k}-\overline b\bigr).
$$

The code divides the correlation by one whole-signal energy normalization, rather than recomputing the normalization for each overlap length. It chooses the largest positive correlation, not the largest absolute correlation. Each stream starts its resampling grid at its own first finite timestamp; the origin difference is included when reporting the lag. The cropped arrays use the index lag directly.

This is an offline signal comparison. Estimating each lag from the evaluated reference can favor the comparison and does not demonstrate deployment synchronization. Repeated walking cycles can also make several lags plausible. The resampler drops missing samples before interpolation, so comparison curves can bridge camera outages; their sample count is not detection coverage. M9 deliberately uses stricter causal observation-age and gap handling.

### 4.11 Accuracy and coverage metrics

The M1 report compares trial-level estimated speed with the prescribed speed labels. The M2 report computes per-subject angle errors after the offline alignment and then summarizes subjects equally.

**Equation 10. Mean absolute error and root mean square error.**

<!-- eq:E10 -->
$$
MAE=\frac{1}{N}\sum_{i=1}^N\lvert\hat y_i-y_i\rvert,\qquad RMSE=\sqrt{\frac{1}{N}\sum_{i=1}^N(\hat y_i-y_i)^2}.
$$

**Equation 11. Speed percentage error and pose detection.**

<!-- eq:E11 -->
$$
MAPE=\frac{100}{N}\sum_{i=1}^N\frac{\lvert\hat v_i-v_i\rvert}{v_i},\qquad D=\frac{N_{detected}}{N_{processed}}.
$$

Pearson r measures waveform or trial association, not equality of values. High correlation can coexist with bias. MAPE is defined here because every prescribed speed is positive. Detection uses nonmissing pelvis positions as the analysis proxy for a detected pose, rather than a guarantee that every limb landmark is accurate.

### 4.12 Stride-frequency and bilateral checks

The M2 runner takes the dominant FFT component of each foot's vertical trajectory in the strict band 0.3-2.5 Hz. It uses the camera rate inferred from median timestamp spacing and 100 Hz for Xsens. Finite values are concatenated before the FFT; missing stretches are therefore removed from the spectrum's effective time axis. This can affect the interpretation when detection is poor.

**Equation 12. Historical subject frequency error.**

<!-- eq:E12 -->
$$
e_s=\frac{1}{2}\sum_{j\in\{L,R\}}100\frac{f_{camera,s,j}-f_{reference,s,j}}{f_{reference,s,j}}.
$$

When one side is unavailable, the code averages the available side errors. The published summary then averages the absolute value of this signed subject mean. Opposite left/right errors can cancel before the absolute value is taken. Section 6 reports that historical value alongside a side-level absolute-error calculation so the distinction remains visible.

The runner also calculates simultaneous left/right knee correlations within each modality. In these recordings the reference has a negative mean correlation while the camera has a positive mean correlation. This is a useful discrepancy flag, rather than a universal rule that every pathological gait must have a negative knee correlation.

## 5. Models, rates and actual settings

| Setting | Value used | Origin or interpretation |
|---|---|---|
| M1 direction filter | `straight` | Historical validation runner |
| M1 rate | 30 Hz | Explicit runner constant; uniform-row assumption |
| Event smoothing | Window 9, polynomial order 3 | Savitzky-Golay; shortened for short sequences |
| Event spacing | 0.6 s minimum | Applied separately to extrema of each trajectory |
| Peak prominence | 15% of signal span | Coordinate detector heuristic |
| Forward-sign selection | Stance fraction closest to 0.60 | Polarity prior, not an enforced result |
| Cycle output | 101 points | Phase-normalized engine helper |
| MediaPipe asset | `models/pose_landmarker_full.task` | Pretrained full model; no project training |
| MediaPipe mode | VIDEO, 1 pose | Tasks API wrapper |
| Pose thresholds | 0.5 detection/presence/tracking | Wrapper defaults |
| M2 camera view | `bottom` | Frontal Toronto walking video |
| M2 reference rate | 100 Hz | Toronto Xsens convention in the runner |
| M2 comparison grid | 50 Hz | Linear interpolation over finite samples |
| M2 lag search | Plus/minus 30 s | Separate reference-assisted alignment for each angle |
| Frequency band | Strictly 0.3-2.5 Hz | Maximum FFT magnitude inside the band |

`configs/default.yaml` also describes intended depth lifting, visibility filtering and smoothing choices for the overall project. Those entries must not be reported as applied M2 processing steps unless the selected runner actually calls them. In particular, M2 did not use the measured depth pipeline later investigated in M4.

The retained pose cache is the evidence used by M2. Rebuilding it with the download URL's `latest` asset can change outputs. For a final reproducible release, retain the exact model bytes/hash, package versions and cache metadata. The new report evidence manifest hashes the analysis sources and saved CSVs; it is not a retroactive environment lock for the original inference run.

## 6. Results and interpretation

### 6.1 Milestone 1 sample accounting

A fresh reproduction on 24 October 2026 found 117 straight trials. Of these, 116 produced finite speed estimates across all 14 participants. `participant01_straight_0.3_corridor1` produced nonfinite speed and was excluded. The new `m1_trial_ledger.csv` records that outcome explicitly. The historical script silently continued on exceptions and dropped nonfinite speed rows; the report helper exposes that selection without changing the underlying algorithm.

The aggregate results reproduced the historical values:

| Metric | Reproduced value | Meaning |
|---|---|---|
| Accepted trials | 116 | Finite estimated speed after the straight-trial filter |
| Pearson r | 0.9869 | Association across the three prescribed speeds |
| MAE | 0.02502 m/s | Mean absolute trial error |
| MAPE | 4.621% | Mean absolute trial percentage error |

### 6.2 Milestone 1 results by prescribed speed

| Prescribed speed | Trials | Mean estimate | SD | Mean signed group error |
|---|---|---|---|---|
| 0.3 m/s | 40 | 0.29983 m/s | 0.01313 m/s | -0.058% |
| 0.5 m/s | 38 | 0.48740 m/s | 0.02341 m/s | -2.519% |
| 0.7 m/s | 38 | 0.65547 m/s | 0.03146 m/s | -6.362% |

The group error is the signed error of the group mean. It is not the same statistic as the absolute trial MAPE. Underestimation becomes more apparent at the highest prescribed speed; correlation alone would not show that bias.

![Estimated versus prescribed speed across 116 trials](figures/m012_speed_validation.png)

**Figure 1.** Locally reproduced M1 speed estimates. Each point is a trial; the diagonal denotes equality. The x values are prescribed speed categories, not an independent continuous speed measurement.

| Prescribed speed | Stride length | Stride time | Cadence | Left stance |
|---|---|---|---|---|
| 0.3 m/s | 0.733 m | 2.450 s | 49.48 steps/min | 77.17% |
| 0.5 m/s | 0.876 m | 1.798 s | 66.97 steps/min | 72.46% |
| 0.7 m/s | 0.994 m | 1.517 s | 79.42 steps/min | 69.67% |

These descriptive changes are consistent with faster prescribed walking: longer estimated strides, shorter cycles and higher cadence. They should not be promoted to independently validated normal ranges or event-timing accuracy. The supplied skeleton and the geometric event/length assumptions contribute directly to these estimates.

The labels describe prescribed walking conditions. Agreement with them is an end-to-end consistency check, not proof that every participant's actual instantaneous speed exactly matched the label. Trials are repeated within participants, and the reported correlation/MAE are pooled trial summaries rather than participant-independent confidence estimates.

### 6.3 Milestone 2 sample accounting and detection

The retained comparison covers OAW01, OAW02, OAW03, OAW05, OAW06, OAW09, OAW10, OAW11, OAW12, OAW13 and OAW14. There are 14 video participants locally, but only these 11 subjects are listed by the available Xsens loader and have the evaluated bottom-view cache. The analysis is therefore an 11-subject comparison, not a 14-subject result.

Mean subject detection was 75.01%, with a range of 63.89-86.92%. This mean weights subjects equally. It is not a frame-pooled rate across all recordings and is not a landmark accuracy measure. Three subjects had detection below 70%; eight were at or above 70%.

### 6.4 Milestone 2 joint-angle agreement

| Angle signal | Mean r | SD of r | Mean RMSE | SD of RMSE |
|---|---|---|---|---|
| Left knee | 0.2171 | 0.1029 | 18.421 deg | 4.791 deg |
| Right knee | 0.2301 | 0.0916 | 16.740 deg | 2.449 deg |
| Left ankle | 0.2296 | 0.0505 | 22.034 deg | 5.771 deg |
| Right ankle | 0.2169 | 0.0482 | 26.197 deg | 4.516 deg |

Each table entry summarizes the 11 saved per-subject results, with sample SD. Values were recalculated from the retained CSV, which is rounded to four decimal places. The model was not rerun to create this report. The angle table does not average all time samples into a single pooled RMSE.

![Mean joint-angle RMSE for the Toronto MediaPipe comparison](figures/m012_angle_rmse.png)

**Figure 2.** Mean per-subject RMSE after the historical offline alignment. The large errors and low correlations do not support accurate knee/ankle waveform measurement from this tested camera setup.

A likely contributor is weak visibility of fore-aft leg motion in frontal footage, together with occlusion, learned depth errors and landmark/reference-definition differences. These data do not isolate those causes experimentally. The later sagittal benchmark uses another dataset and must not be described as a controlled same-subject camera-angle improvement experiment.

### 6.5 Bilateral discrepancy

Mean left/right knee correlation was +0.5797 for MediaPipe and -0.2669 for Xsens. All 11 camera results were positive. In these recordings the camera outputs therefore move together more than the reference knee outputs do. This flags poor resolution of side-specific leg motion even when a skeleton looks visually plausible.

It is a check of the output signals, not a new clinical classifier and not evidence that every positive bilateral correlation represents a pathological or impossible gait.

### 6.6 Timing result and aggregation caveat

| Detection group | Subjects | Historical mean absolute subject-averaged error | Mean absolute side error |
|---|---|---|---|
| All evaluated subjects | 11 | 2.117% | 3.296% |
| At least 70% detection | 8 | 1.402% | 1.918% |
| Below 70% detection | 3 | 4.024% | 6.972% |

The historical column first averages signed left/right relative errors within a subject, then takes the absolute value and averages subjects. The side-error column takes the absolute value before pooling the 22 side observations, or the appropriate subgroup's sides. It was recalculated from the saved four-decimal frequency values, so very small rounding differences are expected.

For example, a positive frequency error on one side and a negative error on the other can yield a small subject mean even when both sides are inaccurate. The 1.40% historical result for the higher-detection subgroup must therefore not be labelled simply as a side-level frequency MAPE. Frequency agreement also does not establish heel-strike timing, stance accuracy or joint-angle accuracy.

### 6.7 What the combined evidence supports

The gait engine recovers useful speed trends from a reference skeleton and can be reused with multiple input sources. The camera implementation successfully processes real footage and quantifies its own weaknesses. The tested frontal camera baseline does not support accurate joint-angle measurement; timing-related features appear more promising within the limits of the historical spectral and missing-data methods.

These findings explain the progression to M3 and M4: investigate sagittal camera evidence and calibrated depth geometry before expecting sensor fusion to repair unreliable inputs. M9 must test the actual fused result against an independent reference instead of assuming that adding an IMU guarantees improvement.

## 7. Which file does what

### 7.1 Foundation and gait engine

| File | Responsibility |
|---|---|
| `pyproject.toml` | Package metadata, Python requirement and pytest discovery |
| `configs/default.yaml` | Project paths and intended processing choices; not automatically applied by every historical runner |
| `data/DATASETS.md` | Dataset research, selection rationale and historical acquisition notes |
| `src/gait/pose/frames.py` | Infer vertical, forward and lateral coordinate axes from skeleton geometry |
| `src/gait/events/vision_events.py` | Smooth relative foot/toe signals, detect candidate extrema and select polarity |
| `src/gait/features/spatiotemporal.py` | Calculate side/trial lengths, times, speed, cadence and symmetry |
| `src/gait/features/kinematics.py` | Calculate geometric angles, normalize strides and summarize cycle curves |
| `scripts/step1_validate.py` | Run the historical straight-trial speed comparison |
| `tests/test_step1_gait_engine.py` | Check known synthetic stride timing, axes, ordering, lengths, symmetry and angle identities |

### 7.2 Camera baseline and validation

| File | Responsibility |
|---|---|
| `src/gait/pose/mediapipe_pose.py` | Decode videos, run the Tasks API model, map landmarks and preserve timestamps/missing frames |
| `scripts/step2_run_mediapipe.py` | Process subject/view videos and cache the resulting skeleton tables |
| `src/gait/validation/align.py` | Resample, estimate an offline lag, crop overlap and calculate agreement |
| `scripts/step2_validate.py` | Compare four knee/ankle signals, bilateral knee correlation and dominant foot frequency |
| `scripts/step2_figure.py` | Generate the original camera baseline charts from the retained data |
| `tests/test_step2_align.py` | Check resampling, known lag recovery, unequal-rate comparison and tiny/poor inputs |
| `tests/test_smoke.py` | Check imports and small geometry/statistics examples |

### 7.3 Report evidence and reproducibility additions

| Output | Contents |
|---|---|
| `reports/m1_speed_validation.csv` | Full-precision reproduced trial-level speed and feature outputs |
| `reports/m1_trial_ledger.csv` | All 117 straight candidates and their accepted/nonfinite/error status |
| `reports/m1_speed_groups.csv` | Counts and summary statistics by prescribed speed |
| `reports/step2_mediapipe_validation.csv` | Retained 11-subject camera comparison, rounded to four decimals |
| `reports/m012_report_evidence.json` | Current inventory, exact summary values, calculation scope and source/output hashes |
| `scripts/m012_report_evidence.py` | Reproduce M1 and summarize retained M2 evidence without rerunning pose inference |
| `scripts/m012_report_figures.py` | Build the report's speed scatter and camera-angle error figures |
| `scripts/build_milestones_0_1_2_report.py` | Convert this Markdown to the matching reference-styled Word report with editable equations |
| `reports/REPORT_INDEX.md` | Assembly guide linking the milestone report sets and supporting evidence |

The report helper adds transparent evidence capture. It does not replace the historical algorithm or silently modify the original camera results. All paths in these tables are relative to the `gait-multimodal` package root.

## 8. Problems found and how they were handled

| Observation | Handling | Remaining implication |
|---|---|---|
| Depth datasets did not supply the RGB needed for the intended pose experiment | Added Toronto as a separate video baseline | Dataset roles remain separate; no artificial cross-study synchronization |
| Coordinate conventions differed between skeleton sources | Added geometry-based axis inference and common column names | Anatomical calibration and unusual motions still need explicit checking |
| A moving camera makes world displacement misleading | Used relative-foot events and inter-foot length estimates | Spatial estimates remain model/landmark approximations |
| One straight trial produced no finite speed | Excluded it and recorded it in the new ledger | Accepted-trial counts must always accompany accuracy summaries |
| Frontal camera joint angles agreed poorly with Xsens | Reported the negative result and extended investigation in M3/M4 | Do not describe M2 as successful angle validation |
| Camera detections were intermittent | Kept missing inference rows and reported detection separately | Historical interpolation/FFT methods still alter gaps during comparison |
| Signed bilateral frequency errors can cancel | Reported historical and side-absolute statistics separately | Final combined report must retain metric definitions |
| Some modules and settings were scaffolds or later additions | Distinguished actual runner behavior from architecture/configuration intent | Existence of a file is not completion of its milestone |

## 9. Limitations and claims boundary

### 9.1 Validation boundaries

M1's skeleton input is already a processed reference representation. Good recovery of prescribed speed cannot validate camera landmarks, measured depth, sensor orientation calibration or force-contact timing. Its 30 Hz uniform-row assumption and relative-foot length definition are part of the reported method.

M2 uses a learned monocular world skeleton and a useful inertial comparator. Different landmark definitions and anatomical angle conventions can produce systematic differences. Coordinate invariance of an included angle does not imply equivalence between two biomechanical measurements.

The reference-assisted per-angle lag search is an optimistic offline comparison, and interpolation can cross missing detections. The 11 subjects come from the available subset. No subject bootstrap confidence interval, prospective clinical threshold or camera-view causal experiment was established by this milestone.

### 9.2 What is not established

There is no claim of diagnostic validity, accurate stroke discrimination, validated muscle activation/co-contraction, or improved real-data fused angles from M0-M2. The underlying pose model is pretrained, not newly trained by the project. Synthetic test success confirms mathematical behavior under the tested assumptions, rather than real-world measurement accuracy.

Neither the video baseline nor a nominal-speed correlation establishes the causal benefit of any particular smoothing, threshold or camera placement. Those choices require controlled sensitivity or ablation experiments if the final report makes comparative claims about them.

## 10. Implications for own recordings and Milestone 9

### 10.1 Measurement requirements

A later synchronized recording should retain raw camera frames, actual timestamps, measured depth and calibration when used, wearable sensor IDs/locations, a separate sensor-to-segment calibration, and an independent synchronization event visible in the relevant streams. An angle-validation experiment also needs an independent angle reference; force plates alone validate contacts, not knee-angle waveforms.

Prefer a view that exposes the intended joint motion, retain occlusions and failed detections, and predefine how invalid data affect coverage. Record the shared joint, plane, sign, angular units and zero so a camera angle and an inertial rate represent the same quantity before fusion.

### 10.2 Local-data-first route for Milestone 9

The immediate plan uses the already-downloaded Kuopio archive before seeking another dataset. The existing inventory lists 932 IMU trial files across 15 subjects, with 926 also having OpenPose and optical C3D files. Availability is not eligibility: invalid-trial metadata, usable landmarks, time mapping and calibration still require qualification.

A deeper local inspection found 72 optical calibration C3D files, including static and functional captures, and candidate analog synchronization channels. Those files offer useful leads for an optical knee reference. They do not automatically provide the strapped IMU's sensor-to-segment rotation or the beginning of the cropped OpenPose stance clip on the trial clock.

All 105 sampled sensor streams from one trial per subject had different timestamp and quaternion row counts. In subject 01's `l_comf_01`, the first sensor has 971 timestamps and 972 quaternion rows, while the optical recording has 973 frames. A documented row association is required; arbitrary truncation or padding would hide an alignment assumption.

The local investigation therefore proceeds in this order: resolve clock/sample association, recover independent camera-clip timing, establish a calibration recording or defensible calibration procedure, freeze development/evaluation subjects and parameters, run the three baselines on the same finite reference samples, and analyze errors, coverage and dropouts. If acquisition evidence is absent locally, consult provider documentation online before downloading additional data. If it is not released, bring forward the minimum required own-recording pilot as a Milestone 10 dependency.

Milestone 9 remains in progress. Its synthetic filter results are software verification and must not be substituted for real-data angle accuracy. The detailed local investigation is maintained separately in `reports/Milestone9_Local_Dataset_Plan.md` and the root `Milestone9_Plan.md`.

## 11. Current status and next steps

Milestones 0, 1 and 2 are complete in their scoped foundation, engine and baseline-evaluation roles. M3, M4 and M6 are also complete. M9 is the active milestone and requires defensible paired-data evidence and independent real-data ablation before closure.

The agreed work order is **9 -> 5 -> 7 -> 8 -> 10 -> 11**. Immediately after M9 closes, unpark 5, 7 and 8 and start M5 sEMG work, followed by the stroke cohort and machine-learning milestones. A required synchronized pilot may occur earlier solely to satisfy M9's empirical dependency.

For the final combined report, preserve the progression: infrastructure and data (M0), skeleton calculations (M1), camera baseline and its limitations (M2), sagittal/depth evidence (M3/M4), inertial evidence (M6), then fusion (M9). Add the later muscle, clinical and ML chapters when their corresponding results exist.

## 12. Reproduction guide

Run analysis commands from `J:\sem7\IP\gait-multimodal` in the project Python environment.

```powershell
$env:PYTHONPATH="src"
python scripts/step1_validate.py
python scripts/m012_report_evidence.py
python -m pytest -q
```

The first command reproduces the historical M1 console summary. The report helper writes full trial outputs, the candidate ledger, group results and the report evidence manifest, while reading the existing M2 CSV.

Cached M2 results can be reanalysed with:

```powershell
$env:PYTHONPATH="src"
python scripts/step2_validate.py
python scripts/step2_figure.py
```

This reanalysis overwrites the saved M2 CSV, so preserve a dated copy and its hash before changing methods. Running `step2_run_mediapipe.py --all` performs video inference for missing caches; existing caches are reused. Inference is unnecessary for rebuilding this report from its recorded evidence.

The Word builder uses `reports/Milestone6_Camera_IMU_Report.docx` as the retained style reference, then replaces only report content and milestone-specific metadata. The corresponding Markdown remains the primary text source. Rebuild the figure assets and Word report with the bundled document environment, then render and inspect every page before distribution.

## 13. Glossary

| Term | Meaning in this project |
|---|---|
| Canonical skeleton | Shared column names that let different loaders use the same feature code |
| Heel strike / toe-off | Contact-related events; M1 uses coordinate-derived candidates |
| Step / stride | A step changes supporting side; a stride returns to the same side |
| Cadence | Steps per minute, calculated as 120 divided by stride time |
| Pose detection | A frame yielding a pose; detection alone does not guarantee accurate landmarks |
| World landmarks | MediaPipe's learned 3D coordinates, distinct from measured camera depth |
| Xsens | Inertial motion-capture source used for skeleton/reference data in these experiments |
| RMSE / MAE | Error magnitude summaries that keep the units of the measured quantity |
| Pearson r | Association; not a direct measure of absolute agreement |
| MAPE | Mean absolute percentage error; its averaging unit and denominator must be specified |
| Cycle normalization | Expressing strides on a shared phase grid rather than a physical time grid |
| Independent reference | A validation measurement not reused as the tested estimator's input or fitted evaluation target |

## Appendix A. Short presentation explanation

**Milestone 0:** We organized the project and made readers for the downloaded datasets. Each dataset solves a different part of the problem, such as video, depth, inertial sensing, muscle signals or stroke data. We kept their identities and timing separate.

**Milestone 1:** We wrote the calculations that turn a skeleton into walking information. The code finds repeated foot movements, estimates stride time and length, and calculates speed and cadence. On 116 downloaded straight-walking trials, the estimated speed differed from the prescribed speed by about 0.025 m/s on average. This tests our calculation chain, not camera accuracy.

**Milestone 2:** We connected MediaPipe to real walking videos and checked its output against Xsens. It detected a pose in about three quarters of frames. The camera was more useful for repeated timing than for knee and ankle angles in the tested frontal footage. We reported that limitation and used it to guide the next experiments.

**Why these steps matter:** A multimodal system needs reliable components before combining them. These milestones made the data readable, the calculations reusable, and the camera limitations measurable. The next active work is to test whether calibrated, synchronized camera and IMU signals actually improve joint-angle estimates against an independent reference.

## Appendix B. Questions and defensible answers

**Did we train MediaPipe?** No. We integrated and evaluated a pretrained full pose model. Project contributions are the data adapters, shared representation, gait calculations, validation experiments and evidence-based findings.

**Does 0.987 correlation mean every gait quantity is accurate?** No. It summarizes estimated speed association with prescribed speed categories. Event timing, joint angles, symmetry and pathological gait each need their own validation.

**Why not report only the good frequency result?** Because camera joint angles and bilateral signals were weak, detection was incomplete, and signed side errors can cancel. Reporting those facts prevents an exaggerated conclusion.

**Can adding an IMU solve all camera errors?** That is the hypothesis to test in M9. Fusion requires matching joint definitions, sensor calibration, synchronization and independent evaluation. Software integration alone cannot answer it.

**Will M9 run online?** The planned analysis runs on local downloaded files first. Online access is a fallback for missing acquisition documentation or narrowly targeted missing data. The actual fusion and metrics remain reproducible local experiments.

## Appendix C. Evidence and references

The primary numerical evidence for this report is the local result set: `m1_speed_validation.csv`, `m1_trial_ledger.csv`, `m1_speed_groups.csv`, `step2_mediapipe_validation.csv` and `m012_report_evidence.json`. Source hashes in the manifest identify the code and saved tables used for the report. The local M9 metadata probe is a separate candidate-data investigation, not an admitted evaluation result.

The implemented method is defined by `vision_events.py`, `spatiotemporal.py`, `kinematics.py`, `frames.py`, `mediapipe_pose.py`, `align.py` and the two historical validation runners. The original dataset descriptions and acquisition notes are retained under `data/external` and catalogued in `data/DATASETS.md`. The latter contains historical research statements and should not replace current provenance checks.

Dataset attribution, license requirements and exact release versions should be consolidated from the retained release metadata when preparing the final combined bibliography. Do not infer a license, participant count or synchronization guarantee solely from a dataset's name or a code comment.
