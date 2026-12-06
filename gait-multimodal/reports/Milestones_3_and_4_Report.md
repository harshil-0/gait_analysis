# Milestones 3 and 4 Camera and Depth Gait Analysis

**What was built, how it works, and what the results show**

Gait Multimodal project | Technical report and presentation guide | Updated 24 October 2026

**Current project status:** Milestones 0, 1, 2, 3, 4 and 6 are completed. Milestone 9 camera–IMU fusion and ablation is next, beginning with paired-angle calibration and synchronization checks. The work order is 9, 10, 11. Milestones 5, 7 and 8 remain parked. Sagittal MediaPipe and side-view camera–IMU angle validation remain requirements for our own recording.

## 1 Summary

Milestone 3 asks whether camera-derived gait measurements agree with laboratory references and how four pose estimators compare on timing. Milestone 4 asks whether depth pixels are converted into metric 3D correctly and how measured depth compares with reference joint positions. This report explains the implementation, formulas, settings, code responsibilities, results and limits of both milestones, so another person can explain and reproduce the work.

**What kind of method this is:** No machine-learning model was trained in these milestones. We used existing pose estimates and a pre-trained MediaPipe model, then implemented tracking, coordinate conversion, filtering, peak detection, calibrated depth sampling, geometric reconstruction and validation.

### Headline results

| Milestone | Delivered work | Main recorded result | Meaning |
|---|---|---|---|
| 3 | Sagittal OpenPose event and knee-ROM analysis | Mean trial heel-strike MAE 14.3 ms after reference-based alignment; mean subject-ROM difference 3.0° on 12 comparable subjects | Supports further investigation of side-view measurements; does not establish unaligned timing or frame-by-frame angle accuracy |
| 3 | Four-estimator Toronto timing comparison | Mean subject-level stride-summary error: AlphaPose 0.94%, Detectron 1.81%, MediaPipe 3.50%, OpenPose 5.65% | A comparison of summary timing and availability under the implemented processing choices |
| 4 | Depth geometry and measured-depth validation | Mean distance error 130.8 mm posture / 249.8 mm gait; valid coverage 66.7% / 24.3% | Geometry is consistent, but naive surface-depth lifting is not demonstrated to be an accurate anatomical joint-centre measurement |

### What we implemented in a few sentences

- **Milestone 3:** We tracked the walker in side-view OpenPose data, mapped keypoints into a shared skeleton, detected candidate heel strike and toe off, calculated knee range of motion and compared them with force plates and Vicon. We also benchmarked AlphaPose, Detectron, MediaPipe and OpenPose against Xsens stride summaries on 11 Toronto participants.
- **Milestone 4:** We completed the calibrated depth-to-3D pipeline: read depth and calibration directly from ZIP archives, verify exact frame associations and units, sample valid depth, back-project pixels into XYZ, transform coordinate frames and quantify error and coverage. We tested geometry and missing-data behavior and evaluated 115 eligible trials from 14 participants.

### What can and cannot be claimed

**Supported by the results**

- The implemented Kuopio analysis produces aligned event scores and exploratory knee-ROM summaries with explicit denominators and reference dependence.
- The Toronto benchmark compares four estimators on the same 11 participants. AlphaPose has the lowest mean subject-summary timing error in this calculation.
- Depth projection and coordinate transforms pass numerical consistency checks. The measured-depth experiment quantifies both error and missing measurements.
- The combined software test suite passed 64 tests in the last recorded Milestone 4 run.

**Not established by these results**

- The 14.3 ms heel-strike MAE does not show unaligned absolute timing accuracy; it is measured after alignment to the reference.
- The approximately 3° knee result is an error between subject-level ROM summaries on 12 comparable subjects, not per-frame knee-angle accuracy.
- Near-zero geometry round-trip error does not prove accurate physical joint locations. Measured depth-to-reference mean errors remain about 131 and 250 mm.
- These milestones do not establish sagittal MediaPipe accuracy, independent side-view camera–IMU angle agreement, fusion performance or clinical accuracy.

## 2 Aim and scope

The project aims to combine an Orbbec RGB-D camera with leg IMUs to measure gait. Earlier work implemented the gait engine and tested MediaPipe on frontal Toronto video. That frontal analysis showed unreliable sagittal joint angles, while timing information from vertical foot movement remained useful. Milestone 3 therefore investigated side-view keypoints and estimator choice. Milestone 4 addressed the metric depth geometry that the future RGB-D capture path requires.

A camera's pose estimator supplies image landmarks or estimated body coordinates; it does not automatically provide independently validated metric joint positions. A depth image supplies distance along each camera ray, but that distance normally reaches a visible surface. A reference skeleton may instead represent an internal anatomical joint centre. These distinctions explain why pose timing, joint-ROM agreement, numerical geometry and measured 3D error must be evaluated separately.

### Delivered scope and completion evidence

| Milestone | Delivered scope | Completion evidence |
|---|---|---|
| 3 | Side-view OpenPose event and knee-ROM benchmark; four-estimator timing comparison | 817 Kuopio trial records; 15 camera-ROM rows, 12 finite reference pairs; 44 Toronto estimator/subject rows |
| 4 | Reusable depth lifting plus actual measured-depth validation | Geometry audit, 7,090,808 attempt records, 230 evaluated camera/trial records, coverage/error summaries, tests and visual QA |

**Completion means the analyses, software and quantified results were delivered.** No empirical millimetre acceptance threshold had been agreed for Milestone 4. Completion does not mean that every measurement passed a clinical accuracy threshold.

### Work created and work reused

We reused the existing gait engine, dataset infrastructure, cached pose estimates and statistical helpers where appropriate. Milestone 3 added the sagittal analysis and four-estimator scripts, extended 2D support in the shared modules, and generated CSVs and figures. Milestone 4 finished the previously stubbed depth-lifting path, extended raw/calibration reading, added validation and reporting scripts, and added tests for geometry, missing data and frame association.

The force-plate, OpenPose, Vicon and Xsens references are supplied measurements or estimates, not models that we trained. MediaPipe was used as a pre-trained pose estimator. The remaining pipeline consists of tracking rules, coordinate transforms, filtering, peak detection and statistical calculations.

## 3 Data used

| Dataset | Data used here | Evaluated subset | Role |
|---|---|---|---|
| Kuopio gait dataset | Supplied sagittal OpenPose BODY_25 JSONs, Vicon C3D markers and force-plate reference events | First archive; 15 usable participants; 817 retained trial records for event analysis | Milestone 3 side-view analysis |
| Toronto Older Adults Gait Archive | Cached MediaPipe outputs generated by the project; supplied AlphaPose, Detectron and OpenPose CSVs; Xsens joint positions | 11 participants with usable Xsens timing reference; 44 subject-estimator records | Milestone 3 estimator comparison |
| Multi-camera and multimodal posture/gait dataset | Registered depth PNGs, participant calibration JSONs, supplied 2D/3D skeletons and synchronization CSVs | 117 available processed straight trials; 115 eligible trials, 14 participants, 230 camera/trial combinations | Milestone 4 depth validation |

The dataset identities and acquisition context are described by the [Kuopio release](https://zenodo.org/records/10559504), the [Toronto data descriptor](https://www.nature.com/articles/s41597-022-01495-z), and the [multi-camera data descriptor](https://www.nature.com/articles/s41597-022-01722-7). The subset sizes above are our local analysis counts, not claims that every record in each public release was evaluated.

Kuopio provides computed keypoints rather than raw video for our analysis. Its public release covers 51 participants, but our downloaded first archive supplies 15 usable participants after the missing keypoint/IMU cases are excluded. Multi-gait-posture provides two cameras on a robotic walker: the posture view mainly sees the upper body, while the gait view sees the lower body. Its depth and Xsens streams were acquired at different rates; our analysis preserves the supplied row associations.

### How the comparisons were kept interpretable

We kept the Kuopio sagittal detector, Toronto ankle-height benchmark and Milestone 6 camera–IMU results as separate protocols. We recorded the population contributing to every summary rather than treating missing values as successful measurements. In Milestone 4, the primary 3×3 sampling rule and 1×1 comparison were carried from the pilot into the cohort; no correction was fitted to the reference and no point was discarded because its measured error was large.

These are exploratory public-dataset validations. They are not a development/held-out evaluation of a newly trained model. The independent test split used in the Milestone 6 IMU work must not be attributed to Milestones 3 and 4.

## 4 Method

The camera benchmark and depth validation have different inputs and reference questions. The following table locates each stage; the numbered formulas are local to this report and are not equation numbers from the main project plan.

| Stage | What happens | Equations | Main implementation |
|---|---|---|---|
| Kuopio input | Identify walker; convert BODY_25 to shared joint names | 1 | `pose/openpose.py`; `io/kuopio.py` |
| Kuopio events | Choose axes; relative foot/toe extrema; align and score | 2–8 | `pose/frames.py`; `events/vision_events.py`; `validation/event_scoring.py` |
| Kuopio kinematics | Knee flexion, percentile ROM and short-window stride summary | 9–12 | `features/kinematics.py`; `scripts/m3_kuopio_sagittal.py` |
| Toronto comparison | Ankle height; filtered lowest points; subject-summary error | 13–14 | `events/camera_events.py`; `scripts/m3_toronto_pose_benchmark.py` |
| Depth reconstruction | Units, sampling, back-projection and camera transforms | 15–20 | `pose/depth_lift.py`; `io/multi_gait_posture.py` |
| Validation | Residuals, error, coverage, agreement statistics | 21–25 | `validation/depth.py`; `validation/stats.py` |

### 4.1 Processing flow

Kuopio: **JSON people → walker tracking → canonical joint names → coordinate axes → foot/toe extrema → reference alignment → event scores; joint vectors → knee ROM → subject summaries.**

Toronto: **Xsens reference and four pose streams → ankle-height signal → lowest-point events → valid within-foot intervals → median stride summaries → subject-level percentage error and detection availability.**

These are two different analyses. The sagittal Kuopio event method and the frontal Toronto timing method must not be described as one identical detector applied everywhere.

### 4.2 Identify the walker in a multi-person frame

**What:** `track_walker()` links detections into tracks so bystanders are not mistakenly analysed as the walking participant.

**How:** For each person, it averages the image coordinates of keypoints with confidence at least 0.1, requiring at least four confident points. Existing tracks are extended using the nearest unused detection within 150 pixels. A track may resume after one missing frame. Longer tracks receive association priority. The selected walker is the track with the largest horizontal travel, provided it contains enough observations.

**Equation 1 Confident-keypoint centroid**
<!-- eq:E01 -->
$$
\mathbf c_t=\frac{1}{|J_t|}\sum_{j\in J_t}\mathbf p_{j,t}
$$

Here, J is the set of sufficiently confident keypoints and p is an image position. The assignment distance is the Euclidean distance between the candidate centroid and the track's previous centroid.

**Why:** The laboratory clips contain multiple people. A simple motion-based association rule is inspectable and works with the available keypoints without another trained tracker. It remains a heuristic: the person with the greatest horizontal motion is not guaranteed to be the intended participant in every possible scene.

**Files:** `src/gait/pose/openpose.py` and `src/gait/io/kuopio.py`.

### 4.3 Convert keypoints to the shared skeleton format

The tracked BODY_25 output is mapped to columns such as `pelvis_x`, `left_lower_leg_y` and `right_foot_x`. Pelvis uses BODY_25 mid-hip; knees and ankles use their corresponding BODY_25 landmarks. Confidence below 0.1 becomes NaN. The Kuopio loader adds a time vector using 100 Hz.

**Why:** All downstream event and kinematic functions can use the same names, even when the input comes from another dataset or pose estimator. This is a data-format adaptation, not a new pose network.

### 4.4 Determine the coordinate axes

`detect_axes()` selects the vertical axis using the largest average pelvis-to-foot separation. Among the remaining axes it chooses the one with the largest foot excursion relative to the pelvis as forward. In a 2D skeleton only X and Y exist, so the lateral axis is absent. NaN-aware statistics prevent missing detections from silently choosing an arbitrary axis.

**Equation 2 Vertical-axis criterion**
<!-- eq:E02 -->
$$
a_v=\operatorname*{arg\,max}_a\left|\overline{P_a}-\frac{\overline{F_{L,a}}+\overline{F_{R,a}}}{2}\right|
$$

P is pelvis position; F is foot position; the bar means an average over finite samples. This rule avoids assuming that every dataset calls the upward axis Z. The returned field names ending in `_m` are inherited from the shared engine; 2D Kuopio inputs are pixels, not metres.

**File:** `src/gait/pose/frames.py`.

### 4.5 Detect candidate heel strike and toe off

The implemented method follows the idea of measuring foot motion relative to the pelvis rather than absolute image position. It is a Zeni-style coordinate-extrema adaptation. In the current default call, the initial-contact proxy uses `left_foot`/`right_foot`, which are ankle landmarks. Although heel landmarks are available in the canonical mapping, this script does not pass them as the default foot input.

**Equation 3 Pelvis-relative foot and toe signals**
<!-- eq:E03 -->
$$
d_F(t)=x_F(t)-x_P(t),\qquad d_T(t)=x_T(t)-x_P(t)
$$

After smoothing, candidate HS events occur at forward maxima of the foot signal; candidate TO events occur at backward extrema of the toe signal. Both forward polarities are tried. The implementation normally keeps the polarity whose stance fraction is closest to 0.60. If the short clip cannot supply a stance fraction, net pelvis movement supplies the polarity when its magnitude exceeds the small fallback threshold.

**Equation 4 Candidate extrema for a selected polarity**
<!-- eq:E04 -->
$$
t_{HS}\in\operatorname{localmax}\{s\,d_F(t)\},\qquad t_{TO}\in\operatorname{localmin}\{s\,d_T(t)\},\quad s\in\{-1,+1\}
$$

The default smoothing is Savitzky–Golay, window 9 samples and polynomial order 3, shortened if necessary. At 100 Hz the nominal window spans 90 ms. Peak separation is at least 0.6 s; peak prominence is 15% of the signal's observed range. The sagittal script keeps clips with at least 30 frames, pelvis availability at least 70%, at least one detected HS, and at least two reference HS events.

**Why:** Relative coordinates reduce the effect of whole-person translation. Peak rules provide a transparent baseline. The 60% stance preference is a healthy-gait heuristic and is not an independently validated rule for pathological walking.

**File:** `src/gait/events/vision_events.py`; called by `scripts/m3_kuopio_sagittal.py`. The original method background is [Zeni and colleagues](https://doi.org/10.1016/j.gaitpost.2007.07.007); the ankle proxy, polarity logic and settings above describe our implementation.

### 4.6 Reference events and clock alignment

Reference contact times are loaded from the saved Milestone 6 force-plate event table when available. Otherwise, the loader reads the plate forces and applies `contact_events()`. Its defaults subtract the median of the lowest 5% of force values, use a corrected vertical-force threshold of 20 N, and require at least 0.20 s of contact.

**Equation 5 Force-contact reference**
<!-- eq:E05 -->
$$
F_c(t)=F_z(t)-b,\qquad C(t)=\mathbb 1\{F_c(t)>20\ \mathrm N\}
$$

Rising and falling transitions of C define reference contact onset and offset. These remain operational threshold definitions rather than perfectly exact biological instants.

For each retained Kuopio trial, detected left/right events are merged. `estimate_lag_events()` searches a lag from −10 to +10 s in 0.01 s steps, maximizing HS hits within 0.10 s of a reference event. Ties prefer the smallest absolute lag. The selected lag is refined by the median remaining timing difference and applied to both HS and TO.

**Equation 6 Reference-aligned camera time**
<!-- eq:E06 -->
$$
t_{\mathrm{aligned}}=t_{\mathrm{camera}}+\widehat\ell
$$

**Interpretation:** The reported errors are conditional on alignment to the same reference event train. They are not an independent test of hardware synchronization or unaligned absolute event timing. Short, periodic clips can make the lag ambiguous.

**Files:** `src/gait/events/force_plate_events.py`, `src/gait/validation/event_scoring.py`, `src/gait/io/kuopio.py`.

### 4.7 Score events without confusing small errors with complete detection

The scorer pairs detections and references one-to-one, nearest distance first, within a maximum matching distance of 0.25 s. A paired event counts as a true positive only when the absolute aligned error is at most 0.05 s. Events outside that scoring tolerance contribute to false-positive/false-negative counts. Timing MAE uses all pairs within the larger matching window, including pairs that fail the 50 ms criterion.

**Equation 7 Event timing error and mean absolute error**
<!-- eq:E07 -->
$$
e_i=1000(t_{\mathrm{aligned},i}-t_{\mathrm{ref},i}),\qquad \mathrm{MAE}=\frac{1}{N}\sum_{i=1}^{N}|e_i|
$$

**Equation 8 Event precision recall and F1**
<!-- eq:E08 -->
$$
P=\frac{TP}{TP+FP},\qquad R=\frac{TP}{TP+FN},\qquad F_1=\frac{2PR}{P+R}
$$

**Why both:** A detector may be accurate on a few matched events while missing many reference events. MAE alone does not describe that loss of coverage. In this implementation, F1 becomes NaN when the precision/recall combination is undefined or their sum is zero; the saved aggregate means omit those NaNs. Section 6 reports the corresponding non-null counts.

### 4.8 Compute knee flexion and robust range of motion

For hip H, knee K and ankle A, knee flexion is 180° minus the interior angle between the two vectors meeting at the knee.

**Equation 9 Knee flexion**
<!-- eq:E09 -->
$$
\theta_K=180^\circ-\cos^{-1}\!\left(\frac{(H-K)\cdot(A-K)}{\|H-K\|\,\|A-K\|}\right)
$$

The inverse cosine is converted to degrees. A straight leg gives approximately 0° flexion. A 90° interior angle gives approximately 90° flexion. Shared helpers clip the cosine to its valid numeric range.

**Equation 10 Robust ROM used by the sagittal script**
<!-- eq:E10 -->
$$
\mathrm{ROM}=Q_{95}(\theta_K)-Q_{5}(\theta_K)
$$

Percentiles reduce sensitivity to a single extreme angle. The camera ROM is averaged across available left and right knees and then across retained trials for each participant. The script samples the first five trial names for Vicon reference ROM. Vicon hip/knee/ankle markers are projected onto axes 1 and 2, and the two available leg ROMs are averaged. The camera and reference subject summaries therefore do not necessarily average identical trials or identical time windows.

**Equation 11 Reported subject-summary ROM difference**
<!-- eq:E11 -->
$$
E_{ROM}=\frac{1}{S}\sum_{s=1}^{S}\left|\overline{\mathrm{ROM}}_{\mathrm{camera},s}-\overline{\mathrm{ROM}}_{\mathrm{reference},s}\right|
$$

Only 12 of the 15 saved subject rows have a finite Vicon reference ROM. The 3.0° figure is this mean absolute subject-summary difference. It is not a per-frame knee-angle MAE, a waveform RMSE or an ankle-angle result.

**Files:** `src/gait/features/kinematics.py`; Vicon ROM sampling in `scripts/m3_kuopio_sagittal.py`.

### 4.9 Understand the Kuopio stride-time approximation

The script estimates a stride summary from the first two merged camera HS events as twice their separation. For the reference, three HS events use the last-minus-first interval; otherwise it doubles the first reference interval. A camera summary must lie between 0.5 and 2.0 s to contribute a percentage-error result.

**Equation 12 Short-window stride-summary approximation**
<!-- eq:E12 -->
$$
\widehat T_{\mathrm{camera}}=2(t_{HS,2}-t_{HS,1})
$$

The approximation assumes that the first two merged events behave like opposite-foot contacts. It should not be presented as an independently matched same-foot stride interval for every trial. Only 495 of the 817 saved trial rows contribute a finite stride percentage error.

### 4.10 Toronto ankle-height timing and four-estimator comparison

Frontal video does not reliably expose fore-aft knee motion, so this analysis uses vertical ankle movement. `ankle_height()` forms the foot coordinate relative to the pelvis and sets its sign so a larger value means a higher ankle. Supplied pixel-based estimator streams are divided by a 3 s moving scale based on absolute relative height. Metric MediaPipe and Xsens inputs do not receive that pixel-size normalization in the benchmark script.

**Equation 13 Vertical movement and its filtered timing signal**
<!-- eq:E13 -->
$$
h(t)=s_y[y_{\mathrm{ankle}}(t)-y_{\mathrm{pelvis}}(t)],\qquad g(t)=\mathrm{LP}_{6}(h)-\mathrm{LP}_{0.4}(\mathrm{LP}_{6}(h))
$$

The low-pass operations are zero-phase Butterworth filters. The second term removes slow drift. In this formula, h denotes the size-normalized signal for the supplied pixel streams when that normalization is applied. `lowest_point_events()` removes non-finite time/signal samples, estimates sampling rate from median time differences, and finds minima separated by at least 0.6 s with 15% prominence. Despite wording in an older docstring, this function does not explicitly interpolate missing height samples onto a uniform time grid.

The intervals are taken separately within each foot, retaining intervals from 0.5 to 2.5 s. Each subject/estimator receives a median stride summary; the Xsens reference receives its own median summary. The saved field named `stride_mape_pct` is the percentage error between those two medians.

**Equation 14 Toronto subject-level summary error**
<!-- eq:E14 -->
$$
E_s=100\frac{|\operatorname{median}(T_{\mathrm{est},s})-\operatorname{median}(T_{\mathrm{ref},s})|}{\operatorname{median}(T_{\mathrm{ref},s})}
$$

The headline estimator number is the arithmetic mean of E over the 11 subjects. It is not MAPE over individually paired strides. The comparison uses the same participants and bottom-camera recording context, but differs in available frames, pass segmentation and processing between streams.

Detection availability also differs by implementation: MediaPipe uses the proportion of cached frames with a non-missing pelvis X coordinate; the supplied estimators require both ankle Y values to be non-missing and positive, calculate availability per pass, and average those pass proportions. These availability figures are useful operational summaries but not a single identical confidence metric for all models. We did not benchmark inference speed, GPU requirements or runtime.

**Files:** `src/gait/events/camera_events.py`, `src/gait/io/toronto.py`, `src/gait/pose/mediapipe_pose.py`, `scripts/m3_toronto_pose_benchmark.py`.

### 4.11 Processing flow and reason for the work

**Participant ZIP and calibration → exact frame-ID lookup → registered depth in metres → supplied joint pixels → validity-aware depth sampling → back-projection → reference-frame transform → measured residuals and coverage → summaries and visual QA.**

The basic back-projection helper existed before Milestone 4; raw-depth/calibration access, robust sampling, validity flags, measured-depth evaluation and reporting were missing. We implemented those parts. We began with participant00, straight walking at 0.3 m/s, corridor1, then retained the same 3×3 primary sampling rule and 1×1 comparison rule for the cohort.

The raw participant archives expand to far more data than their compressed sizes suggest. Reading individual PNGs directly from the ZIP avoids unpacking hundreds of gigabytes. The archive reader indexes frame filenames once per trial/camera and keeps only a small recent-frame cache during measurement. The report builder processes participant archives in ordinary worker subprocesses and then consolidates their saved outputs.

### 4.12 Audit calibration and row correspondence before measurement

`RawParticipant` loads each participant's intrinsic and extrinsic JSONs from the archive. The code validates camera names, focal lengths, the pinhole-matrix layout and an invertible affine transform. It does not use placeholder values from the Orbbec hardware YAML.

`aligned_trial_arrays()` loads the reference skeleton, both 2D skeletons and synchronization table. It requires identical unique row identifiers, the expected joint-column ordering, and finite non-negative integer synchronization IDs. A mismatch becomes an explicit exclusion, rather than an invented alignment.

`frames()` parses the frame identifier and timestamp from each depth filename. The integer in the synchronization table is treated as the filename ID, not an ordinal position in the sorted ZIP and not automatically a one-based index. Repeated frame IDs are retained and counted. This matters because a repeated depth frame may correspond to more than one supplied synchronized row.

**Why:** A mathematically correct formula applied to the wrong frame or the wrong coordinate system can produce plausible-looking but incorrect 3D measurements.

### 4.13 Establish depth units and valid pixels

The registered images are 480 pixels high by 640 pixels wide, with integer depth values representing millimetres. The reader converts them to metres once.

**Equation 15 Depth-unit conversion**
<!-- eq:E15 -->
$$
Z_{\mathrm m}=\frac{D_{\mathrm{mm}}}{1000}
$$

For pixel coordinates u and v, the sampler first rejects non-finite or out-of-image coordinates. Accepted centres satisfy 0 ≤ u ≤639 and 0 ≤ v ≤479. It uses nearest integer rounding, including ties-to-even behavior inherited from NumPy. An outside point is never clamped onto the image boundary. At a valid edge pixel, the patch is clipped to the actual image and outside neighbors are not counted repeatedly.

Zero, negative and non-finite depths are invalid. Missing frame associations and invalid references remain separate reasons. The returned `LiftResult` records reconstructed XYZ, sampled depth, validity, the count of valid patch samples and a reason string.

### 4.14 Compare single-pixel and median-patch sampling

The baseline uses the nearest single pixel. The primary method uses a 3×3 neighborhood around the rounded pixel centre and takes the median of its finite positive samples. A single available positive sample can supply the median; if none exists, the point remains invalid.

**Equation 16 Median of valid measured depths**
<!-- eq:E16 -->
$$
\widehat Z(u,v)=\operatorname{median}\{Z(i,j):(i,j)\in\mathcal N_{3\times3}(u,v),\ Z(i,j)>0,\ Z(i,j)\ \mathrm{finite}\}
$$

**Why:** A patch can bridge a zero-depth hole and reduce dependence on one noisy pixel. However, a patch can also include background. The rule therefore improves availability without guaranteeing a lower error. The cohort comparison tests that tradeoff. No reference distance is used to choose or reject a patch.

### 4.15 Convert a pixel and depth into camera XYZ

The intrinsic calibration describes focal lengths fx and fy in pixels and the principal point cx and cy. The depth is the camera-axis Z value, not the straight-line Euclidean distance from the camera to the point.

**Equation 17 Pinhole back-projection**
<!-- eq:E17 -->
$$
X=\frac{(u-c_x)Z}{f_x},\qquad Y=\frac{(v-c_y)Z}{f_y},\qquad \mathbf q=(X,Y,Z)
$$

**Worked example:** With fx=fy=500, cx=320, cy=240, pixel (420,240) and depth 2 m, the reconstructed point is (0.4,0,2) m. A 100-pixel horizontal offset represents 0.4 m at that distance. This also explains why a millimetre/metre mistake would inflate coordinates by a factor of 1,000.

**Equation 18 Forward projection used for the geometry check**
<!-- eq:E18 -->
$$
u=\frac{f_xX}{Z}+c_x,\qquad v=\frac{f_yY}{Z}+c_y
$$

**File:** `src/gait/pose/depth_lift.py`: `backproject()`, `project()`, `lift_points()` and `lift_landmarks()`. The MediaPipe adapter converts normalized coordinates to pixels with u=xW and v=yH; the generic point sampler is independent of the number of landmarks.

### 4.16 Reconcile the reference and camera coordinate systems

The supplied aligned Xsens skeleton does not use the same X/Y signs as optical image projection. The dataset's preprocessing code flips both signs before projecting. We reproduced that convention rather than fitting a new spatial alignment.

**Equation 19 Reference-to-posture optical coordinates**
<!-- eq:E19 -->
$$
\mathbf q_P=D\mathbf q_R,\qquad D=\operatorname{diag}(-1,-1,1,1)
$$

The coordinates in this transform are homogeneous: their fourth component is 1. The released JSON field is named `CamGaitToPostureTransform`, but inspection of the dataset exporter shows that it is applied to posture optical points to obtain gait optical points. Naming alone would suggest the wrong direction.

**Equation 20 Applied camera transforms and reconstruction**
<!-- eq:E20 -->
$$
\mathbf q_G=T D\mathbf q_R,\qquad \widehat{\mathbf q}_R=(T D)^{-1}\widehat{\mathbf q}_G
$$

For posture measurements the inverse is simply D, since D is its own inverse. For gait measurements the code uses the full matrix inverse. It does not substitute the transpose of the rotation block: the released transforms are not exactly rigid/orthonormal. In the evaluated calibration records, the 3×3 block determinant ranges from 0.991703 to 1.040502, and the norm of its orthogonality residual ranges from 0.129665 to 0.529232.

**Why:** A transpose is an inverse only for an orthonormal rotation. Using it here would introduce an implementation error on top of the released calibration limitations. Reproducing the released affine convention does not independently establish physical calibration accuracy.

**Files:** `src/gait/io/multi_gait_posture.py` and `src/gait/pose/depth_lift.py`; the audit follows the released `code/scripts/preprocess_data.py` and `utils.py`.

### 4.17 Keep numerical geometry and measured-depth validation separate

**Experiment A — numerical consistency:** Transform the reference skeleton to camera coordinates, project it, and back-project using its own reference Z. This checks formulas and transforms. The supplied rounded 2D pixels must agree within 0.51 pixels; the exact unrounded round-trip tolerance is 10⁻¹⁰ m. It is a consistency check because both sides originate from the same reference skeleton.

**Experiment B — measured depth:** Read the actual PNG at the associated frame ID, sample depth at the supplied 2D joint pixel, back-project, transform to the reference frame and compute the residual. Reference Z is never substituted into this measured-depth result. There is no fitted translation, reference-fitted temporal correction, or rejection based on distance to the reference.

This distinction is central to explaining Milestone 4: a nearly zero numerical round-trip error can coexist with a large measured anatomical-position error.

### 4.18 Quantify error and availability together

**Equation 21 Per-point residual in millimetres**
<!-- eq:E21 -->
$$
\boldsymbol\delta_i=1000(\widehat{\mathbf q}_{R,i}-\mathbf q_{R,i}),\qquad e_i=\|\boldsymbol\delta_i\|_2
$$

**Equation 22 Mean Euclidean error and RMSE**
<!-- eq:E22 -->
$$
\mathrm{MeanError}=\frac{1}{N_v}\sum_{i=1}^{N_v}e_i,\qquad \mathrm{RMSE}=\sqrt{\frac{1}{N_v}\sum_{i=1}^{N_v}e_i^2}
$$

**Equation 23 Valid coverage**
<!-- eq:E23 -->
$$
\mathrm{Coverage}=100\frac{N_v}{N_a}
$$

Nv is the count of valid measurements; Na is every attempted point, including invalid points. The report also saves median and 95th-percentile Euclidean errors, signed X/Y/Z biases, and per-axis RMSE. For example, X bias is the mean of δx, so positive and negative errors may cancel; Euclidean error cannot cancel that way.

We calculate per-trial, per-joint, per-participant and pooled summaries. Participant averages weight each participant equally; pooled metrics weight each valid point equally. The mean of participant RMSEs is not the pooled RMSE. A separate matched-method table restricts 1×1 and 3×3 comparisons to points valid under both methods.

**Files:** `src/gait/validation/depth.py`, `scripts/m4_depth_validate.py`, `scripts/m4_build_report.py`.

### 4.19 Bland–Altman agreement

For paired measurements a and b, calculate their difference and summarize its centre and spread. The plots use their mean on the horizontal axis and their difference on the vertical axis.

**Equation 24 Bland–Altman bias and limits**
<!-- eq:E24 -->
$$
d_i=a_i-b_i,\qquad \mathrm{bias}=\overline d,\qquad \mathrm{LoA}=\overline d\pm1.96\sigma_d
$$

The project's `bland_altman()` helper uses NumPy's population standard deviation (denominator N). Other software may use the sample SD (N−1), producing slightly different limits. A low average bias does not imply narrow limits or accurate individual measurements. These limits are descriptive; no confidence intervals for the limits were generated here.

### 4.20 Intraclass correlation

The implementation computes a two-way random-effects, absolute-agreement, single-measure ICC for two measurement columns.

**Equation 25 ICC formula implemented in the shared helper**
<!-- eq:E25 -->
$$
\mathrm{ICC}(2,1)=\frac{MS_R-MS_E}{MS_R+(k-1)MS_E+\frac{k}{n}(MS_C-MS_E)},\qquad k=2
$$

MSR is the row mean square, MSC the measurement-column mean square, MSE the residual mean square, and n the number of paired observations. The helper removes non-finite pairs and returns NaN when insufficient pairs or a nonpositive denominator prevent a result. It does not report an ICC confidence interval. The [Koo and Li guideline](https://pmc.ncbi.nlm.nih.gov/articles/PMC4913118/) explains why the model, agreement definition and single/average-measure choice should be stated rather than reporting an unnamed “ICC.”

**File:** `src/gait/validation/stats.py`. These statistics describe the quantities and pairings actually supplied to them; they cannot repair unmatched trial windows or reference-based timing alignment.

## 5 Models and settings

### 5.1 Models and algorithms used

The four estimator names identify the streams compared in Toronto. We did not rerun every network on every raw frame with identical hardware settings. In particular, AlphaPose, Detectron and OpenPose were supplied outputs; MediaPipe estimates were cached from the project’s earlier video processing.

| Component | Model or algorithm | Trained here | Why used |
|---|---|---|---|
| Sagittal camera | Supplied OpenPose BODY_25 | No | Has side-view hip, knee, ankle and foot landmarks for the Kuopio laboratory comparison |
| Toronto pose streams | AlphaPose, Detectron, MediaPipe and OpenPose | No | Compare available estimator timing summaries and landmark availability on 11 participants |
| Person association | Confidence-filtered centroids and nearest-track association | No | Separate the moving walker from bystanders without training another tracker |
| Event detection | Relative-coordinate extrema; filtered ankle lowest points | No | Extract timing signals using visible motion in the respective camera view |
| Knee ROM | Vector angle and 95th minus 5th percentile | No | Summarize sagittal knee excursion while limiting sensitivity to isolated extremes |
| Depth sampling | Positive finite 3×3 median and 1×1 nearest pixel | No | Test a simple hole-tolerant sampling rule against a single-pixel baseline |
| Metric geometry | Calibrated pinhole model and full affine inverse | No | Convert pixels/depth to metres and reconcile the released coordinate systems |
| Validation | One-to-one event scores, Euclidean errors, Bland–Altman and ICC | No | Report agreement together with detection completeness, coverage and missing data |

### 5.2 Settings and their reasons

These are the settings actually used by the inspected implementation. “Default” identifies an implementation choice; it does not mean a clinically established optimum. No hyperparameter search or inference-speed benchmark for the four pose estimators was performed in Milestone 3.

| Setting | Value | Reason and source |
|---|---|---|
| Walker tracking | Confidence ≥0.1; ≥4 confident points; association ≤150 pixels; one-frame gap | Explicit rules in `src/gait/pose/openpose.py`; reduce association to low-confidence points and unrelated people |
| Kuopio time vector | 100 Hz | `src/gait/io/kuopio.py` constructs sample time for the supplied keypoints |
| Sagittal smoothing | Savitzky–Golay window 9; polynomial order 3 | Default in `src/gait/events/vision_events.py`; suppress short fluctuations while retaining extrema |
| Sagittal peak rules | Separation ≥0.6 s; prominence 15% of signal span | Default event rules in `vision_events.py`; reduce multiple peaks per gait cycle |
| Forward polarity | Try both signs; stance share nearest 0.60; pelvis-motion fallback | `vision_events.py`; heuristic for camera axis/sign changes, not a validated pathological-gait prior |
| Kuopio retained clips | ≥30 frames; pelvis availability ≥70%; ≥1 camera HS and ≥2 reference HS | `scripts/m3_kuopio_sagittal.py`; ensure enough finite data/events for the attempted comparison |
| Force reference fallback | Baseline lowest 5%; threshold 20 N; stance ≥0.20 s | `src/gait/events/force_plate_events.py`; saved Milestone 6 events are reused when present |
| Kuopio reference lag | −10 to +10 s; 0.01 s step; hit window 0.10 s; median refinement | `estimate_lag_events()` in `validation/event_scoring.py`; aligns event trains before scoring |
| Event match and score | Pair within 0.25 s; F1 true positive within ±0.05 s | `validation/event_scoring.py`; timing MAE also includes paired events outside the 50 ms score tolerance |
| Knee ROM | 95th percentile minus 5th percentile | `scripts/m3_kuopio_sagittal.py`; robust excursion rather than max minus min |
| Vicon sampling | First five available trial names per subject; axes 1 and 2 | `m3_kuopio_sagittal.py`; limits this result to sampled subject summaries |
| Kuopio stride acceptance | Camera summary 0.5–2.0 s | `m3_kuopio_sagittal.py`; only 495 retained records have finite percentage error |
| Toronto filters | Zero-phase low-pass 6 Hz; remove 0.4 Hz low-frequency trend | `src/gait/events/camera_events.py`; separate stride ripple from approach/drift |
| Toronto pixel scale | 3 s moving scale from absolute relative ankle height | `camera_events.py`; used for supplied pixel-coordinate streams, not metric MediaPipe/Xsens streams |
| Toronto peak and interval rules | ≥0.6 s spacing; 15% prominence; within-foot intervals 0.5–2.5 s | `camera_events.py` and benchmark script; applied before each subject’s median summary |
| Depth units and image size | Millimetres /1,000 → metres; 640×480 pixels | `src/gait/io/multi_gait_posture.py`; use the release’s registered depth image convention |
| Depth sampling methods | Primary 3×3 median; comparison 1×1; finite values >0 | `configs/m4_depth_validation.yaml`; compare coverage and residuals without reference-based sample selection |
| Pixel bounds | 0≤u≤639; 0≤v≤479; reject outside before rounding | `src/gait/pose/depth_lift.py`; prevent outside points clamping to the image edge |
| Coordinate inversion | Full inverse of released affine camera transform | `multi_gait_posture.py`; a transpose is not its inverse when the block is not orthonormal |
| Geometry audit tolerances | 0.51 pixels; exact round trip ≤10⁻¹⁰ m | `configs/m4_depth_validation.yaml`; allow supplied integer pixel rounding while checking exact geometry |
| Measurement scope | Both cameras; frame step 1; all eligible straight trials | `configs/m4_depth_validation.yaml`; measure every associated processed row |
| Execution | Four participant workers; resumable saved shards | `scripts/m4_build_report.py`; keep large ZIP decoding reproducible and inspectable |

### 5.3 Software used

NumPy provides vector and matrix calculations; pandas stores the canonical tables and summaries; SciPy supplies filters and peak finding; PyYAML reads configuration; Pillow decodes archived PNGs; PyArrow stores the large point table as Parquet. Existing MediaPipe processing produced the cached neural-network landmarks. These software roles are separate from the trained pose estimators. The report builder uses python-docx and native Office equations; it does not perform the gait analysis.

## 6 Results

The counts below are the evaluated subsets in saved outputs. Means across trials or participants are identified separately from pooled point-level results; these weighting schemes must not be interchanged.

### 6.1 Kuopio event and stride summaries

| Saved statistic | Value | Records contributing to this aggregate |
|---|---:|---|
| Retained event-analysis trial rows | 817 | 15 subjects |
| HS mean trial bias | −2.670 ms | 817 trial biases |
| SD of HS trial biases | 17.395 ms | Across trial biases, not pooled event errors |
| Mean trial HS MAE | 14.319 ms | 817 trial MAEs |
| Mean available trial HS F1 at ±50 ms | 0.649 | 754 finite F1 values; 63 undefined values omitted |
| TO mean trial bias | +6.790 ms | 461 finite trial biases |
| SD of TO trial biases | 59.559 ms | Across those trial biases |
| Mean available trial TO MAE | 39.588 ms | 461 finite trial MAEs |
| Mean available trial TO F1 at ±50 ms | 0.427 | 355 finite F1 values; 462 undefined values omitted |
| Mean stride-summary percentage error | 8.048% | 495 finite trial errors |
| Median stride-summary percentage error | 4.082% | Same 495 trials |
| Stride-summary Bland–Altman bias | +3.677 ms | Same 495 trial summary pairs |
| Stride-summary 95% limits of agreement | −281.033 to +288.386 ms | Population-SD convention used by the helper |
| Stride-summary ICC(2,1) | Approximately 0.628 | Two-way absolute-agreement single-measure implementation |

The usual shorthand “−2.7 ±17.4 ms” refers to the mean and SD of saved trial biases. It does not describe the distribution of every individual heel-strike error. Likewise, the F1 means omit undefined rows; they must not be represented as pooled F1 over all 817 trials. Missing TO and stride results further narrow the evidence. The data support a completed exploratory benchmark with these qualifications, rather than a universal claim of millisecond event detection.

![Kuopio stride-summary agreement](figures/m34_kuopio_stride_agreement.png)

**Figure 1.** Camera and force-plate stride summaries for the same 495 trials with finite saved stride percentage error used in the table. This report-specific figure uses `scripts/m34_report_figures.py`; the earlier `m3_fig_kuopio_ba.png` uses all 549 finite camera/reference pairs and therefore shows different agreement statistics. Agreement limits are much wider than the mean bias. The short-window approximation and reference alignment described above remain applicable.

### 6.2 Knee ROM summaries

| Quantity | Value | Denominator |
|---|---:|---|
| Mean camera subject ROM across all saved subjects | 59.224° | 15 subjects |
| Mean camera subject ROM restricted to comparable subjects | 59.276° | 12 subjects |
| Mean reference subject ROM | 57.995° | Same 12 comparable subjects |
| Mean absolute paired subject-ROM difference | 3.001° | Same 12 subjects |

Reference ROM is unavailable in the saved table for subjects 7, 9 and 10. The matched 12-subject mean camera/reference difference is not itself the mean absolute error: signs can cancel when means are subtracted. The reported 3.001° is calculated from absolute subject-wise differences. Because trial/window matching is limited, the result should be described as ROM-summary agreement, not complete knee-kinematics validation.

### 6.3 Toronto four-estimator results

| Estimator | Mean subject summary error | Median subject summary error | Recorded availability |
|---|---:|---:|---:|
| AlphaPose | 0.94% | 0.99% | 99.92% |
| Detectron | 1.81% | 1.16% | 98.39% |
| MediaPipe | 3.50% | 2.99% | 75.01% |
| OpenPose | 5.65% | 3.57% | 99.98% |

Each estimator has 11 subject records. AlphaPose has the lowest mean summary error in this calculation. This does not establish that it has the best joint angles, the best performance on every stride, the fastest implementation, or the best future Orbbec performance. A recorded subject error of 0.00% can reflect identical rounded median timing summaries; it does not imply error-free landmark tracking.

![Toronto estimator timing comparison](figures/m3_fig_pose_benchmark.png)

**Figure 2.** Saved per-subject estimator comparison. The source chart labels its vertical axis “Stride-Time MAPE”; each bar is actually the subject-level percentage error between median stride summaries defined in Equation 14, not an average over paired individual strides. Differences in missing-frame handling, summary construction and availability definitions must accompany interpretation.

### 6.4 Scope and source-data exclusions

The input inventory contained 117 processed straight trials. Two complete trials were excluded for both cameras, leaving 115 trials and 230 evaluated camera/trial records. All 14 participants still contributed eligible trials.

| Excluded trial | Evidence | Decision |
|---|---|---|
| `participant01_straight_0.3_corridor1` | Skeleton files contain 45 rows; synchronization contains 1,020 rows | Exclude rather than assume which reference samples correspond |
| `participant08_straight_0.3_corridor1` | Released raw folder is marked invalid depth data; expected valid trial path is absent | Exclude rather than rename and treat provider-invalid data as valid |

Within evaluated trials, there are 251 missing depth-frame associations and 5,431 repeated frame rows across camera/trial records. Missing frame points remain in coverage denominators. The analysis attempted 1,772,702 point records per camera per sampling method: 7,090,808 records across two cameras and two methods.

### 6.5 Primary measured-depth accuracy

| Camera | Mean distance | Median distance | RMSE | 95th percentile |
|---|---:|---:|---:|---:|
| Posture | 130.770 mm | 117.818 mm | 225.537 mm | 232.774 mm |
| Gait | 249.813 mm | 244.665 mm | 281.395 mm | 458.287 mm |

| Camera | Attempted points | Valid primary points | Coverage |
|---|---:|---:|---:|
| Posture | 1,772,702 | 1,182,912 | 66.729% |
| Gait | 1,772,702 | 429,970 | 24.255% |

These coverage percentages attempt all 23 joints. They do not mean the gait camera fails to see three quarters of the leg points: most upper-body points are outside that camera's field of view. In the primary per-joint results, right/left lower-leg coverage is approximately 92.0%/90.8%, and right/left foot coverage is approximately 93.2%/93.3%. The posture camera has no valid foot measurements in this evaluated set.

The corresponding mean depth-to-reference distance for the gait camera is approximately 288.6/302.0 mm at the right/left lower-leg landmarks and 273.9/288.5 mm at the right/left foot landmarks. Good visibility therefore does not imply good anatomical position accuracy.

![Per-joint depth error and coverage](figures/m4_joint_error_coverage.png)

**Figure 3.** Error and valid coverage by joint and camera. Blank error entries with zero coverage mean no valid measurement; they are not zero-error results.

### 6.6 Equal-participant summaries

| Camera | Mean participant coverage | Mean participant mean error | Mean participant RMSE |
|---|---:|---:|---:|
| Posture | 66.508% | 131.205 mm | 214.949 mm |
| Gait | 24.271% | 247.456 mm | 267.521 mm |

These values reduce the dominance of longer recordings. They describe a different weighting scheme from the pooled table, and should not be substituted without stating that change.

### 6.7 Median patch compared with one pixel

| Camera | Patch | Coverage | Mean distance | RMSE |
|---|---:|---:|---:|---:|
| Posture | 1×1 | 65.104% | 129.291 mm | 210.283 mm |
| Posture | 3×3 | 66.729% | 130.770 mm | 225.537 mm |
| Gait | 1×1 | 23.456% | 249.616 mm | 280.337 mm |
| Gait | 3×3 | 24.255% | 249.813 mm | 281.395 mm |

The patch improves coverage, but does not improve the pooled mean error in this dataset. On the same valid points under both methods, posture RMSE is 210.283 mm for 1×1 and 210.139 mm for 3×3; gait RMSE is 280.337 and 280.382 mm respectively. These small matched-point differences should not be promoted as a material accuracy gain.

### 6.8 Geometry and synchronization audit results

| Check | Recorded outcome | Interpretation |
|---|---|---|
| Supplied rounded pixel agreement | 100% in every evaluated camera/trial record | Coordinate convention agrees with the released projection |
| Maximum unrounded projection residual to supplied pixels | Approximately 0.500000 pixels | Expected integer-pixel rounding scale |
| Maximum exact reference-depth round-trip error | 3.511×10⁻¹⁶ m | Numerical geometry passes; not a physical accuracy result |
| Maximum absolute depth–Xsens timestamp residual | 62.125 ms | Recorded association quality under the released timing convention |
| Median of camera/trial mean timestamp residuals | +20.486 ms | Reported without fitting a temporal correction |

The timing calculation uses the hardware stamp when available and the exporter's zero-based Xsens sample position at 60 Hz. It does not independently verify the original devices' clock calibration. The supplied repeated rows remain repeated observations, rather than independent new depth images.

### 6.9 Why some errors are large

Actual depth reaches the first visible surface or a background surface, while Xsens estimates an internal joint centre. Surface offsets, image boundary effects, occlusion, missing depth, reference-calibration error and timing differences can all contribute. The released camera transform also contains non-rigid components. This experiment does not independently identify the contribution of each cause.

We retained positive finite depth values even when their errors were large. The largest primary posture residual was approximately 8,637.4 mm at a sampled depth of 9.576 m, near an upper-arm image location. The largest gait residual was approximately 1,380.3 mm at a sampled depth of 2.700 m near a lower-leg location. These cases explain why RMSE and the mean may be affected by a long tail. A proposed depth-range or foreground mask would be a new method requiring separate evaluation; it was not added after seeing the reference errors.

![Largest retained depth residuals](figures/m4_largest_residual_overlay.png)

**Figure 4.** Largest retained primary residual for each camera. The red circle marks the supplied joint pixel. The image shows why a nonzero depth sample alone is not sufficient evidence that the sample corresponds to the intended joint or body surface.

### 6.10 Against the delivered milestone scope

| Criterion | Result | Verdict |
|---|---|---|
| M3 sagittal event comparison | 817 retained trials; aligned HS mean trial MAE 14.319 ms; missing/undefined scores reported | Delivered with reference-alignment limitation |
| M3 knee excursion comparison | 15 camera-ROM subjects; 12 comparable reference summaries; mean absolute difference 3.001° | Delivered as exploratory ROM summaries; waveform accuracy unproven |
| M3 four-estimator benchmark | 44 subject-estimator records from 11 participants | Delivered for subject median stride summaries; no runtime ranking |
| M4 numerical geometry | All 230 evaluated camera/trial audits pass geometry tolerances | Passed consistency checks |
| M4 actual measured depth | 115 eligible trials, 14 participants; error/coverage and exclusions recorded | Delivered; observed physical error remains substantial |
| Clinical / own-hardware joint accuracy | No agreed millimetre threshold, clinical cohort or own-camera validation in these analyses | Not established; separate future validation |

## 7 The code and where everything lives

The package root is `J:\sem7\IP\gait-multimodal`. Source modules are under `src/gait/`, runnable scripts under `scripts/`, tests under `tests/`, settings under `configs/`, and saved summaries under `reports/`. Raw archives remain local inputs. Paths in the following file guides are relative to that package root.

### 7.1 Milestone 3 files

All paths in the file guides are relative to the `gait-multimodal/` package directory. The local workspace root is `J:\sem7\IP`; recipients with another checkout should use their own root path.

| File | Responsibility and important functions |
|---|---|
| `src/gait/io/kuopio.py` | Finds subjects/trials; reads supplied JSON people and laboratory data; `load_canonical_openpose()` calls tracking, canonical mapping and the 100 Hz time vector |
| `src/gait/pose/openpose.py` | `_centroid()`, `track_walker()` and `to_canonical()` implement confidence filtering, person association, walker selection and joint naming |
| `src/gait/pose/frames.py` | `detect_axes()` infers vertical/forward axes; supports 2D input without requiring a Z column |
| `src/gait/events/vision_events.py` | `detect()` forms pelvis-relative foot/toe signals, smooths them, detects extrema and chooses polarity |
| `src/gait/events/force_plate_events.py` | `baseline_correct()` and `contact_events()` turn vertical force into operational contact on/off times; originally shared with Milestone 6 |
| `src/gait/validation/event_scoring.py` | `estimate_lag_events()` aligns event trains; `match_events()` and `score_events()` produce matched errors and tolerance-based detection scores |
| `src/gait/features/kinematics.py` | Vector/interior-angle helpers, `compute_angles()` and reusable cycle normalization; the M3 script specifically reports percentile knee ROM |
| `src/gait/validation/stats.py` | `bland_altman()`, `icc()` and error helpers; shared rather than trained estimators |
| `scripts/m3_kuopio_sagittal.py` | Orchestrates retained Kuopio trials, reference alignment, event scores, approximate stride summaries and sampled Vicon ROM; writes two CSVs |
| `src/gait/io/toronto.py` | Loads Toronto participant data and Xsens joint trajectories |
| `src/gait/pose/mediapipe_pose.py` | Existing pre-trained MediaPipe wrapper and canonical conversion; cached outputs are reused by M3 |
| `src/gait/events/camera_events.py` | `ankle_height()`, `scale_normalise()` and `lowest_point_events()` implement the frontal timing signal |
| `scripts/m3_toronto_pose_benchmark.py` | Reads the four estimator streams; computes subject median stride summaries, percentage errors and estimator-specific availability; writes the 44-row table |
| `scripts/m3_fig_kuopio.py` | Creates saved Kuopio stride-summary Bland–Altman and subject F1 figures |
| `scripts/m34_report_figures.py` | Creates this combined report's Kuopio agreement chart on the stated 495-row subset; preserves the earlier figure |
| `scripts/m3_fig_benchmark.py` | Creates the Toronto per-subject estimator comparison figure |
| `scripts/m3_build_report.py` | Reproduction/console-summary entry point; `--from-csv` summarizes saved outputs rather than rerunning analyses or regenerating all figures |
| `tests/test_m3_sagittal_benchmark.py` | Three focused tests covering 2D axis detection, ICC identity/random cases and straight-leg 2D kinematics |

The reused event and pose modules are listed because they are necessary to understand the delivered pipeline; the table does not imply every module was first created during Milestone 3.

### 7.2 Milestone 4 files

| File | Responsibility and important functions |
|---|---|
| `src/gait/io/multi_gait_posture.py` | Existing processed-data readers plus `RawParticipant`, `DepthFrame`, calibration access, frame-ID indexing, PNG decoding, hardware stamp reading, coordinate transforms and strict `aligned_trial_arrays()` checks |
| `src/gait/pose/depth_lift.py` | `backproject()`, `project()` and `transform_points()` implement geometry; `lift_points()` returns measured depth plus validity/reasons; `lift_landmarks()` adapts normalized MediaPipe coordinates |
| `src/gait/validation/depth.py` | `summarize_points()` computes attempted/valid counts, exclusion-reason counts, coverage, Euclidean statistics, signed per-axis bias and per-axis RMSE |
| `configs/m4_depth_validation.yaml` | Records dataset/report paths, both cameras, all straight trials, every processed row, 3×3 primary and 1×1 comparison patches, and geometry tolerances |
| `scripts/m4_depth_validate.py` | `audit_camera()` checks projection, transforms, frame IDs and timing; `measure_trial()` produces measured point records; `write_audit()` writes the data audit; CLI supports pilot/subset evaluation |
| `scripts/m4_build_report.py` | Runs participant workers, supports resuming finished shards, merges outputs with explicit exclusions, creates pooled/subject/joint and matched-method summaries, then builds figures and a Markdown report |
| `scripts/m4_make_figures.py` | Creates joint-error/coverage plots, first/middle/last pilot overlays for both cameras and the largest-residual overlays |
| `tests/test_m4_depth_lift.py` | Geometry/inverse, invalid depth, edge/outside pixels, median/nearest behavior, focal-length validation, MediaPipe-coordinate and summary-denominator tests |
| `tests/test_m4_depth_io.py` | Tiny ZIP fixture tests for units, exact frame IDs, calibration direction, duplicate-ID rejection and inconsistent CSV row rejection |
| `requirements.txt` | Adds an explicit Pillow dependency for archived PNG decoding; the pipeline also uses NumPy, pandas, SciPy where applicable, PyYAML and PyArrow |
| `.gitignore` | Excludes regenerable large point Parquet files and participant shards while preserving the smaller report summaries |
| `scripts/sync_project_reports.py` | Copies the canonical root milestone HTML report to the three maintained HTML copies; it maintains documentation and does not perform gait analysis |

The M4 run manifest records analysis configuration, code hashes and participant-run metadata. Shard outputs make long jobs inspectable and reusable. Completed software tests protect the implementation; they do not establish physical sensor accuracy.

### 7.3 Who talks to whom

These rows show the main imports and data handoffs. A source module performs a reusable calculation; a script decides which dataset/trials to run and writes the result. The dependency column below is extracted from the current Python source, so helper reuse is visible.

| Caller | Direct project dependencies |
|---|---|
| `scripts/m3_kuopio_sagittal.py` | `gait.events`; `gait.features`; `gait.io`; `gait.pose.frames`; `gait.validation`; `gait.validation.stats` |
| `scripts/m3_toronto_pose_benchmark.py` | `gait.events`; `gait.io`; `gait.pose.frames` |
| `src/gait/io/kuopio.py` | `gait.pose` |
| `src/gait/events/vision_events.py` | `gait.pose.frames` |
| `src/gait/events/camera_events.py` | `gait.preprocess.imu` |
| `scripts/m4_depth_validate.py` | `gait.io.multi_gait_posture`; `gait.pose.depth_lift`; `gait.validation.depth` |
| `scripts/m4_build_report.py` | `gait.io.multi_gait_posture`; `gait.validation.depth`; `m4_depth_validate`; `m4_make_figures` |
| `src/gait/io/multi_gait_posture.py` | No direct internal imports |
| `src/gait/pose/depth_lift.py` | No direct internal imports |
| `src/gait/validation/depth.py` | No direct internal imports |

```text
M3 Kuopio JSON → tracking / canonical skeleton → axes / relative extrema
              → reference alignment → event scores and ROM / stride summaries
M3 Toronto streams → ankle height / filtering → per-foot intervals
                   → subject medians → estimator comparison
M4 ZIP / calibration / sync → exact frame and row checks → depth sampling
                           → camera XYZ → reference frame → residual + validity
                           → worker shards → pooled / subject / joint summaries
Saved results + synchronized Markdown → report builder → shareable Word report
```

### 7.4 Tests and verification

The last full project test run recorded during Milestone 4 passed **64 tests**. The M4 test files contribute 13 executed cases, including the parameterized invalid-patch checks. The M3-focused file contributes three tests; the historical 51-test count was the project total before the M4 cases were added, not 51 tests inside the M3 file.

The verification also checked that all 234 input camera/trial records are accounted for: 230 evaluated and four excluded records representing two full trials. The merged Parquet has 7,090,808 point records. Pooled mean error and RMSE were checked against an independent weighted aggregation of the per-trial summaries. Projection and numerical round-trip tolerances passed on all 230 evaluated camera/trial records.

Pilot depth overlays and the largest residual examples were visually inspected. Project status documents were synchronized and checked for local-link consistency. Those document checks are useful for reproducibility and handover, but are not additional scientific experiments.

### 7.5 Reproducing the analyses

#### 7.5.1 Environment and working directory

Use the project Python environment with its dependencies installed. Raw Kuopio/Vicon reprocessing requires `ezc3d`; it is not needed merely to read the saved result tables. Raw datasets and cached poses are local inputs and are not embedded in this report.

```powershell
Set-Location J:\sem7\IP\gait-multimodal
$env:PYTHONPATH="src;."
python -m pytest -q
```

The project root is included alongside `src` because the M3 wrapper imports the `scripts` namespace when it runs the individual analysis modules.

#### 7.5.2 Milestone 3

```powershell
# Read existing CSVs and print the consolidated M3 tables
python scripts/m3_build_report.py --from-csv

# Recompute analyses from their local inputs
python scripts/m3_kuopio_sagittal.py
python scripts/m3_toronto_pose_benchmark.py

# Regenerate saved figures explicitly
python scripts/m3_fig_kuopio.py
python scripts/m3_fig_benchmark.py
```

`--from-csv` is a saved-results summary path. It does not prove the raw-data pipeline was rerun. The outputs are deterministic calculations under the recorded settings, subject to the installed library environment and the local input files.

#### 7.5.3 Milestone 4

```powershell
# Reproduce the one-trial pilot
python scripts/m4_depth_validate.py --pilot

# Run all available straight-trial participants and build the report
python scripts/m4_build_report.py --workers 4

# Resume completed participant shards after an interruption
python scripts/m4_build_report.py --workers 4 --resume

# Rebuild summaries and figures from the consolidated Parquet
python scripts/m4_build_report.py --from-results
```

The four workers are data-processing subprocesses. They do not train four models. Full source data remain in the original archives. A resumed run's consolidation time should not be interpreted as the time for a fresh complete decode; `m4_run.json` also retains the individual shard timings.

### 7.6 Results and evidence files

| Output | What it contains |
|---|---|
| `reports/m3_kuopio_sagittal.csv` | 817 retained trial-level event and stride-summary records, including missing statistics |
| `reports/m3_kuopio_joint_angles.csv` | 15 camera subject-ROM rows; 12 finite reference/comparison rows |
| `reports/m3_toronto_pose_benchmark.csv` | 44 subject-estimator records, with percentage error and availability |
| `reports/m4_input_manifest.csv` | 234 input camera/trial records, inclusion/exclusion reasons and input provenance |
| `reports/m4_geometry_checks.csv` | 230 evaluated camera/trial geometry and timing audits |
| `reports/m4_depth_points.parquet` | 7,090,808 attempt records with joint, frame, pixel, depth, estimate/reference coordinates, residuals, validity and reason |
| `reports/m4_depth_trial_summary.csv` | Trial/camera/method counts, error statistics and coverage |
| `reports/m4_depth_trial_joint_summary.csv` | Joint-specific statistics within each evaluated trial |
| `reports/m4_depth_joint_summary.csv` | Cohort statistics by joint, camera and method |
| `reports/m4_depth_subject_summary.csv` | Per-participant statistics for equal-participant comparisons |
| `reports/m4_depth_pooled_summary.csv` | Overall point-weighted statistics, by camera/method |
| `reports/m4_depth_matched_sampling.csv` | 1×1 versus 3×3 comparison on the same valid point intersection |
| `reports/m4_data_audit.md` and `reports/m4_run.json` | Conventions, exclusions, source/configuration hashes, timing and run accounting |
| `reports/figures/m3_*.png` and `reports/figures/m4_*.png` | Saved scientific figures and visual QA |

The large point file and worker shards are reproducible local outputs. The Word version of this report embeds its figures so it can be shared independently of the repository. To share the Markdown with its images, keep the referenced `figures/` files alongside it or use the Word document.

The combined report’s maintained text is `reports/Milestones_3_and_4_Report.md`. `scripts/build_milestones_3_4_report.py` creates its Word companion using the Milestone 6 report’s page and component styles, with 25 editable native equations. `scripts/m34_report_figures.py` creates the report-specific 495-trial Kuopio agreement chart; it preserves the earlier 549-pair chart. These document scripts do not change the analysis CSVs or scientific methods.

## 8 Problems found along the way

The table describes observations and the implemented handling. A documented limitation is not automatically a corrected measurement error.

| Observation | Effect | Handling or outcome |
|---|---|---|
| Several people appear in the Kuopio frames | A bystander could become the analysed skeleton | Confidence-filtered association; select the track with greatest horizontal travel; retain the heuristic limitation |
| Kuopio keypoints have only two image axes | Code assuming XYZ could choose a nonexistent axis | Shared axis logic supports 2D; image coordinates stay in pixels |
| Keypoint clips are short; clocks need alignment | Stride summaries are approximate; aligned errors may overstate independent timing accuracy | Document the merged-contact approximation, lag search and finite-result counts |
| Vicon reference ROM is missing for three saved subjects | An all-15 comparison would misstate its denominator | Report 15 camera summaries and 12 comparable pairs separately |
| Depth lifting lacked the measured-data path | Pinhole algebra alone could not validate real PNG depth | Implement ZIP/calibration readers, validity-aware sampling, frame audit and measured residuals |
| Released camera transform name suggests the opposite direction | Applying the name literally would use the wrong frame mapping | Follow the released exporter’s posture-to-gait convention and use a full inverse |
| A skeleton/sync row mismatch and provider-invalid depth trial | The input inventory cannot be evaluated as 117 valid trials | Exclude both full trials with explicit reasons; retain 115 eligible trials |
| Zero depth, out-of-image joints and missing frame associations | Averaging only available errors hides measurement failure | Retain attempted points, validity reasons and coverage denominators |
| Median sampling adds background or far-depth samples | Coverage improves but pooled error can increase | Publish both methods, matched-valid comparison and largest residual overlays |
| Earlier plot used 549 pairs while the table used 495 accepted rows | A chart and its reported bias/limits could disagree | Create a report-specific chart on the same 495 rows and label the earlier population |

## 9 Limitations

- **Reference alignment:** Kuopio timing is scored after alignment to the same reference event train. It is not an independent synchronization test.
- **Incomplete scores:** Undefined F1 and missing toe-off/stride summaries are omitted from the saved means; report their counts together with each mean.
- **Knee evidence:** The comparison is a subject-ROM summary with limited trial sampling and 12 comparable references. No frame-wise knee error or ankle-angle accuracy is established.
- **Estimator comparison:** Toronto uses subject medians, differing availability definitions and supplied/cached streams. It does not provide inference speed, GPU requirements or accuracy on future Orbbec recordings.
- **Physical meaning of depth:** A visible surface or background depth is not an internal anatomical joint centre. Calibration, timing, occlusion and surface offsets are not separately identified here.
- **Geometry check:** Reference-depth round trips reuse the same skeleton in both directions. Passing them establishes numerical consistency, not independent physical accuracy.
- **Coverage:** Overall gait coverage includes all 23 joints, including upper-body points outside the gait camera view. High leg visibility still coexists with large leg-position error.
- **Independence:** Repeated depth frames and multiple points from each participant are correlated observations. The 7,090,808 attempts are not independent participants or independent camera frames.
- **Generalization:** The evaluated public datasets do not establish performance for our own hardware, stroke cohorts or clinical decisions. Side-view camera–IMU angle agreement and fusion remain open.

## 10 What this means for our own recording

These milestones identify requirements for Milestone 10 and prerequisites for evaluating fusion in Milestone 9.

| Requirement | Why it follows from this work |
|---|---|
| Record complete side-view RGB video with the leg visible | Supports sagittal motion and full-cycle timing; short public keypoint windows limit paired angle validation |
| Record actual depth, intrinsics and frame timestamps for each run | Metric reconstruction depends on the correct image, units and device calibration rather than placeholder parameters |
| Record and verify camera-to-reference / sensor-to-segment calibration | An image coordinate, optical frame and segment orientation are different quantities; transform direction must be explicit |
| Provide an independent timing or contact reference in the pilot | Separate clock mismatch from event-detector bias; document actual synchronization residuals |
| Set the required accuracy and coverage before testing | Milestone 4 has no agreed physical millimetre acceptance threshold; choose thresholds appropriate to the intended measurement |
| Evaluate depth sampling / masks as new methods with frozen rules | A foreground/range mask may help but must not be selected by deleting errors after comparison with the reference |
| Validate sagittal MediaPipe and independent camera–IMU joint angles | The completed OpenPose ROM and depth consistency results do not establish those quantities |

## 11 Current status and next steps

Milestone 3 delivered a side-view OpenPose benchmark, an exploratory knee-ROM summary comparison and a four-estimator timing comparison. The results support pursuing side-view capture, but they do not isolate camera viewpoint from estimator/dataset differences. Reference-based alignment, short-window stride approximations, missing scores and limited reference-ROM sampling constrain the conclusions.

Milestone 4 delivered a tested depth-lifting implementation and a reproducible measured-depth evaluation. Numerical consistency is strong, while physical depth-to-reference joint error remains substantial. Correct geometry is a necessary building block, not sufficient evidence of clinical accuracy.

Milestone 9 is the next planned stage: audit paired camera/IMU angles, sensor-to-segment calibration, synchronization and an independent reference before evaluating fusion. If the public data cannot support that pairing, record the dependency on our own synchronized recording in Milestone 10. Sagittal MediaPipe performance and side-view camera–IMU angle validation remain open; neither is solved by these two milestones.

| Order | Work | Evidence required next |
|---|---|---|
| Milestones 3 and 4 completed | Camera benchmark, metric geometry and measured-depth validation | Results and limitations documented in Sections 4–9 |
| Milestone 9 next | Paired-angle calibration and synchronization audit, then camera / IMU / fusion comparison | Suitable paired signals and independent reference; quantify RMSE and ablation |
| Milestone 10 | Own synchronized side-view RGB-D and raw IMU recording | Validate missing sagittal pose and camera–IMU angle evidence if public data cannot supply it |
| Milestone 11 | Dashboard, subject reports and final write-up | Reproducible validated measurements and documented limitations |

## Appendix A Glossary

| Term | Meaning |
|---|---|
| Heel strike / toe off | Initial foot contact / foot leaving the ground; operational times depend on the detector or force threshold |
| Stride / step | Same-foot contact to the next same-foot contact / contact to the opposite-foot contact |
| Sagittal plane | Vertical fore-aft plane in which knee flexion is most directly visible from the side |
| Canonical skeleton | Shared joint names and table columns used after adapting different dataset formats |
| Range of motion or ROM | Here, the 95th minus 5th percentile knee flexion in a retained clip |
| Bias / MAE | Mean signed error / mean absolute error; a small bias can hide large positive and negative errors |
| F1 | Harmonic mean of precision and recall; the saved implementation can return undefined values |
| Bland–Altman limits | Mean difference ±1.96 standard deviations, describing agreement for the supplied pairs |
| ICC | Intraclass correlation; this report uses two-way absolute-agreement single-measure ICC(2,1) |
| Intrinsic calibration | Focal lengths and principal point relating camera rays to image pixels |
| Back-projection | Converting an image pixel and camera-axis depth into camera XYZ |
| Extrinsic / affine transform | Mapping coordinates between frames; a full affine inverse is needed for these released camera matrices |
| Registered depth | Depth images aligned to the image geometry used by the supplied joint pixels |
| Coverage | Valid measurements divided by every attempted measurement, including invalid ones |
| RMSE | Square root of mean squared residual magnitude; large errors influence it strongly |
| Surface depth / joint centre | Visible surface measured by a camera / anatomical position estimated by the reference skeleton |
| Numerical consistency | An implementation reproduces its own projection/inverse relations; independent physical accuracy is a separate test |
| Matched-valid comparison | Compare two sampling methods only on the intersection of points valid under both |

## Appendix B Presentation script and likely questions

### A short explanation you can give

“We completed two different validation stages. In Milestone 3, we used existing public pose data rather than training a new model. We tracked the walker in side-view OpenPose clips, converted the joints into a shared format, detected foot-motion extrema and compared timing and knee range-of-motion summaries against laboratory references. We also compared four pose estimators on the same 11 Toronto participants. AlphaPose had the lowest mean subject-level stride-summary error in that calculation.

“The important qualifications are that the Kuopio event errors were calculated after reference-based alignment, and the 3-degree knee result refers to subject ROM summaries with reference data available for 12 subjects. It is not a 3-degree frame-by-frame knee-angle guarantee.

“In Milestone 4, we implemented the actual depth-to-3D path. We audited calibration, exact frame IDs, units and coordinate signs, then back-projected measured PNG depth into a shared reference frame. Numerical round-trip checks passed. Across 115 eligible trials from 14 participants, however, the measured joint-centre comparison errors were about 131 mm for the posture camera and 250 mm for the gait camera. We reported missing points, coverage and large residuals instead of hiding them.

“So the software and validation are complete, but physical accuracy is still limited. Our next stage is a calibration and synchronization audit before camera–IMU fusion.”

### Questions and answers

**Did we train an AI model?** No. MediaPipe is pre-trained; the other estimator outputs were supplied with the public data. We implemented processing and validation around them.

**Why use side-view data?** Sagittal leg motion is more directly visible from the side. The M3 observations support investigating that setup, but comparing different datasets/estimators does not isolate viewpoint as the only cause of improvement.

**Does the 3° result prove knee-angle accuracy?** No. It is the mean absolute difference of subject-level robust ROM summaries on 12 comparable subjects, with limited trial/window pairing. It is not waveform error or an ankle result.

**Does 14.3 ms mean every heel strike is accurate?** No. It is the mean of retained trial MAEs after alignment. Detection completeness, undefined F1 rows and the distribution of errors also matter.

**Why can the geometry error be nearly zero while the depth error is large?** The geometry check reuses reference-derived pixels/depth to test algebra. The measured experiment uses actual camera depth, which may reach a body surface, background or artifact rather than an internal joint centre.

**Why is gait-camera coverage only 24.3%?** The denominator attempts all 23 joints. Many upper-body joints are outside the lower-body camera. Leg-specific coverage is much higher, but the leg-position errors are still substantial.

**Did a 3×3 patch improve accuracy?** It improved coverage. The pooled mean errors did not improve, and the common-point differences were small. We should not claim a meaningful accuracy improvement from patch sampling here.

**Why keep large errors?** Removing points because they disagree with the reference would bias the evaluation. A foreground/range mask can be investigated later as a separately specified method.

**What did we actually contribute?** Canonical data handling, walker association, 2D-compatible analysis, reproducible benchmark scripts, calibrated depth reading/lifting, explicit validity and provenance, statistical summaries, tests and reports.

**What is not done yet?** Validated fusion, sagittal MediaPipe accuracy, independent side-view camera–IMU angle agreement, own-hardware accuracy and clinical validation. These remain future work.

## References

The implementation files and saved outputs in Sections 7.1, 7.2 and 7.6 are the primary evidence for project behavior and numerical results. The following publications describe the public data and method background; our implementation-specific settings and adaptations are described separately above.

1. Lavikainen and colleagues. Kuopio gait dataset version 1.0.0. [Zenodo release and documentation](https://zenodo.org/records/10559504). Dataset DOI: 10.5281/zenodo.10559504. Associated article: *Gait data from 51 healthy participants with motion capture, inertial measurement units, and computer vision*, Data in Brief 56, 110841, 2024.
2. Mehdizadeh and colleagues. *The Toronto older adults gait archive: video and 3D inertial motion capture data of older adults’ walking*. Scientific Data 9, 398, 2022. [Data descriptor](https://www.nature.com/articles/s41597-022-01495-z).
3. Palermo and colleagues. *A multi-camera and multimodal dataset for posture and gait analysis*. Scientific Data 9, 603, 2022. [Data descriptor](https://www.nature.com/articles/s41597-022-01722-7). [PhysioNet release](https://physionet.org/content/multi-gait-posture/1.0.0/).
4. Zeni, Richards and Higginson. *Two simple methods for determining gait events during treadmill and overground walking using kinematic data*. Gait and Posture 27, 710–714, 2008. [DOI](https://doi.org/10.1016/j.gaitpost.2007.07.007). The current code adapts the relative-coordinate idea and uses an ankle proxy in the default call.
5. Bland and Altman. *Statistical methods for assessing agreement between two methods of clinical measurement*. Lancet, 1986. [DOI](https://doi.org/10.1016/S0140-6736%2886%2990837-8). The project's SD convention is explicitly stated in Section 4.19.
6. Koo and Li. *A guideline of selecting and reporting intraclass correlation coefficients for reliability research*. Journal of Chiropractic Medicine 15, 155–163, 2016. [Full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC4913118/).

**Reporting note:** This combined report refines several shorthand statements in earlier milestone notes by describing the exact aggregation, missing-data handling and reference dependence found in the current code and saved files. It preserves the saved results; no underlying analysis outputs or algorithms were changed to produce this document.
