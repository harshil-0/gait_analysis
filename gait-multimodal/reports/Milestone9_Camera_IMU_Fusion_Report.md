# Milestone 9 Camera and IMU Fusion Report

**What was built, how it works, and what the results show**

Gait Multimodal project | Local data experiments and milestone closeout | 14 November 2026

## 1 Summary and milestone status

Milestone 9 combines a camera knee-angle observation with an inertial joint-rate estimate and evaluates camera-only, IMU-only and fused estimates. The software, input checks, local conditional experiment, sensitivity analyses and reproducible reporting have been delivered. **The project owner closed Milestone 9 on this local-data scope on 14 November 2026.** The original independent real-data acceptance criterion remains unmet. Verified camera-clip acquisition timing and anatomical sensor-to-segment calibration are not available in the released local evidence inspected here.

The conditional experiment uses real local Kuopio recordings, contact-assisted timing and a neutral-standing calibration assumption. A frozen participant split separated parameter selection from evaluation. Across **157 evaluation trials from 7 participants**, fusion achieved an equal-participant mean trial RMSE of **9.927 degrees**, compared with **10.815 degrees for camera** and **10.191 degrees for IMU**. There were **15,346 shared finite comparison samples**. These measurements describe the conditional protocol, not verified standalone sensor accuracy.

Fusion had a lower point estimate than both baselines, but the paired participant confidence intervals include zero improvement. Changing the assumed camera time offset also changes the conclusion. Thus the experiment provides an encouraging hypothesis and quantified failure modes, not a defensible claim that fusion generally improves accuracy.

The strict evidence check admitted **0 trials**. Strict validation and the Milestone 10 recording pilot are deferred because hardware and participants are unavailable. **Milestone 5 (sEMG) is active**, followed by Milestones 7 and 8.

## 2 What and why

### 2.1 The measurement problem

Camera estimates can lose landmarks during occlusion or produce unstable angles. Inertial integration can accumulate bias, while sensor orientation depends on how the unit is attached to the limb. Fusion should exploit complementary information only after both streams describe the same joint quantity and timeline.

The project therefore tests a scalar complementary filter before introducing a more complex state estimator. This makes the integration, weighting, missing-data behavior and assumptions inspectable. It does not assume that adding a sensor automatically improves an estimate.

### 2.2 Connection with completed milestones

M3 supplied camera event/ROM benchmarking and showed why reference-aligned timing is not deployment synchronization. M4 implemented calibrated depth geometry and showed that numerical consistency does not establish anatomical accuracy. M6 supplied inertial processing and event-validation components. M9 adds an explicit fusion experiment and three-method ablation. It does not merge unrelated participants or datasets into artificial synchronized recordings.

### 2.3 Two experiments with different claims

The synthetic experiment has known truth, timing and calibration by construction. It verifies software behavior under stated noise, drift and dropout conditions.

The conditional real-data experiment has an independent optical angle comparator, but its clock mapping is estimated from camera and force contact events, and limb axes are assumed from initial standing. Those assumptions were not independently certified. The strict path refuses to promote this experiment into verified accuracy evidence.

## 3 Local data and input repair

### 3.1 Files examined

The local Kuopio inventory contains 932 IMU trials across 15 participants. The preceding inventory found 926 trials with OpenPose files and optical C3Ds. The deeper archive inspection found 72 optical calibration captures. They are useful optical-reference assets; their presence does not establish the strapped IMU's anatomical calibration.

For this run, every IMU trial was offered to the input checks. **932 trials passed the full seven-sensor timestamp/quaternion/rotation check**, covering **6,524 sensor streams**. Initially, 13 trials appeared to contain reversed clocks. Inspecting the stored unsigned 16-bit counters established rollover from 65,535 to zero. The loader now unwraps only a high-to-low transition consistent with that stored modulus; duplicates, small reversals and arbitrary float-clock resets still fail. This run identified **91 sensor-counter rollovers in 13 trials**. There were 0 remaining clock failures.

### 3.2 Resolving the extra orientation row

The earlier 105-stream pilot found one more orientation row than timestamps. Actual row inspection now establishes an all-zero trailing quaternion and all-zero trailing rotation matrix. Across the fully checked trials, the loader removed **6,524 proven zero-padding rows**, one per checked sensor stream.

The loader removes only all-zero rows beyond the timestamp length, preserves every timestamp-associated row, checks unit quaternion norms, and verifies agreement with the supplied rotation matrices. An unexplained nonzero extra row, invalid quaternion, internal gap in orientation validity or nonmonotonic clock is rejected rather than silently repaired.

**Equation 1 Timestamp conversion**

<!-- eq:E01 -->
$$
t_i=(c_i-c_0)/100.
$$

c is the recorded counter after typed-counter rollover handling, and 100 is the documented counter rate. Missing counter steps remain timing gaps. No arbitrary row truncation, time stretching or angle-based temporal fit is used.

### 3.3 Trial disposition

| Disposition | Trials |
| --- | --- |
| non_dominant_view | 473 |
| conditional_candidate | 245 |
| ambiguous_camera_contact | 65 |
| missing_independent_joint_centres | 63 |
| input_rejected | 35 |
| inconsistent_sensor_clocks | 32 |
| provider_invalid | 17 |
| missing_short_camera | 2 |

Disposition rules are ordered. Non-dominant camera views are outside this conditional protocol after their IMU checks. Provider-invalid trials are excluded before analysis. Missing optical joint centres and ambiguous contacts are qualification failures. The generic input rejections include 0 remaining clock failures and 35 moving neutral intervals. Inconsistent thigh/shank timelines are reported separately. These categories must not be interpreted as angle-error-based outlier removal.

There are 245 conditional candidates: 88 development trials from participants 01-05, and 157 evaluation trials from participants 06, 08, 12, 13, 15, 16, 17. The frozen evaluation roster also included 07, 09 and 10; none contributed an accepted comparison under the required reference/input rules. The restricted subset limits generalization.

## 4 How the conditional inputs were prepared

### 4.1 Camera angle and person tracking

The existing walker tracker selects the moving person in OpenPose BODY_25 JSONs. Confident hip, knee and ankle landmarks are mapped into the shared skeleton. Low-confidence landmarks remain missing. The angle is the geometric flexion magnitude, computed as 180 degrees minus the interior hip-knee-ankle angle.

**Equation 2 Geometric knee flexion magnitude**

<!-- eq:E02 -->
$$
\theta=180^\circ-\arccos\left(\frac{(H-K)\cdot(A-K)}{\lVert H-K\rVert\lVert A-K\rVert}\right).
$$

Arccosine is converted to degrees. Camera coordinates are 2D; the optical reference uses 3D joint-centre positions. Projection and anatomical-definition differences therefore remain part of the comparison. This is not a complete signed anatomical joint-coordinate model.

### 4.2 Neutral-standing IMU calibration assumption

The first 0.5 seconds of each trial define a candidate standing interval. Each sensor must remain within 3 degrees of its mean orientation during that interval. Stillness alone does not prove a straight anatomical knee. We assume both limb long axes point vertically downward and express that direction in each sensor's coordinates.

**Equation 3 Assumed limb axis in sensor coordinates**

<!-- eq:E03 -->
$$
a_s=R_{s,0}^T(0,0,-1)^T.
$$

The local axis is then rotated by each recorded orientation. The included angle between the resulting thigh and shank vectors is the inertial flexion magnitude.

**Equation 4 Inertial limb vectors and angle**

<!-- eq:E04 -->
$$
v_s(t)=R_s(t)a_s,\qquad \theta_I(t)=\arccos\bigl(v_T(t)\cdot v_S(t)\bigr).
$$

The vectors have unit length. No evaluated optical angles are used to choose axes, zero offsets or gains. However, assumed vertical bones can be wrong for an otherwise motionless participant. This is precisely why the strict anatomical-calibration flag remains false.

### 4.3 Joint rate from orientation

The local release supplies vendor-filtered orientations. The implemented joint-rate input is a backward difference of the resulting scalar knee angle, with each rate belonging to the interval ending at the current sample.

**Equation 5 Right-endpoint angular rate**

<!-- eq:E05 -->
$$
\omega_i=(\theta_{I,i}-\theta_{I,i-1})/(t_i-t_{i-1}).
$$

Units are degrees per second. Long intervals remain invalid. This experiment does not validate a raw gyroscope, our own Madgwick filter, or removal of raw-gyro integration drift. Using vendor orientations is a distinct input assumption.

### 4.4 Contact-assisted timing

Only camera-visible dominant-leg views are included. The known dominant leg is associated with the middle force-plate contact. The existing camera detector must produce exactly one heel-strike candidate for that leg, and the middle plate must yield exactly one qualifying contact. Their difference supplies an exploratory clip offset.

**Equation 6 Conditional camera time offset**

<!-- eq:E06 -->
$$
\delta=t_{HS,force}-t_{HS,camera},\qquad t_{camera,trial}=t_{camera,clip}+\delta.
$$

This offset uses contact timing, not the evaluated optical angle. It nevertheless depends on the correctness of the camera event and its presumed correspondence with the middle-plate contact. The cropped clip's original acquisition time is not independently recovered, and its residual uncertainty is unknown. It must not be called verified synchronization or unaligned timing accuracy.

The publication describes triggered IMU/optical acquisition and cropped camera-derived keypoints. That acquisition context is helpful, but it does not provide a per-clip crop-origin map or certify the assumed anatomical axes used here. The strict protocol requires those additional measurements or supporting evidence.

## 5 Fusion algorithm and missing data

### 5.1 Prediction and correction

**Equation 7 Inertial prediction**

<!-- eq:E07 -->
$$
p_i=\hat\theta_{i-1}+\omega_i\Delta t_i.
$$

**Equation 8 Complementary correction**

<!-- eq:E08 -->
$$
\alpha_i=\tau/(\tau+\Delta t_i),\qquad \hat\theta_i=\alpha_i p_i+(1-\alpha_i)\theta_{C,i}.
$$

Tau controls the relative rate of camera correction. Camera samples are held from the most recent past frame only; future observations are never used. A missing camera frame immediately stops correction, rather than being bridged by interpolation. With no available state, a valid camera observation initializes the filter. A missing absolute angle cannot be invented from angular rate alone.

### 5.2 Validity and recovery

The filter can coast through a camera gap for at most 0.5 seconds. Longer gaps invalidate the output until a camera observation returns. An invalid rate or IMU interval above 0.1 seconds breaks propagation. Every output records its operating mode, effective alpha, camera age and validity.

These causal properties apply to the fusion core after the input timeline is constructed. The overall experiment is offline: person tracking, initial-standing calibration and force-assisted clip alignment are preprocessing steps. Causal filtering alone does not make the complete experiment a live deployment test.

### 5.3 Baselines and initialization

Camera-only is the held valid camera angle. IMU-only is the angle from the assumed neutral calibration. Fusion follows its camera-initialization behavior. The IMU baseline is a separately initialized orientation estimate under the standing assumption, not gyro integration seeded by evaluation truth. Its initialization differs from the fused camera initialization; the report preserves that distinction rather than implying identical absolute-angle priors.

## 6 Evaluation and parameter selection

### 6.1 Frozen participant split

Development participants are 01-05. Evaluation participants were specified as 06-10, 12, 13 and 15-17 before the conditional cohort evaluation. Input quality determined the contributing subset; evaluation angles did not determine eligibility. No per-trial angle lag, sign, scale or zero was optimized against evaluation truth.

The tau grid was 0.05, 0.10, 0.25, 0.50 and 1.00 seconds. The selected value minimized the mean of participant mean trial fused RMSEs on development data only.

| Tau | Development mean trial RMSE | Development trials |
| --- | --- | --- |
| 0.05 s | 10.108 deg | 88 |
| 0.10 s | 9.891 deg | 88 |
| 0.25 s | 9.574 deg | 88 |
| 0.50 s | 9.345 deg | 88 |
| 1.00 s | 9.223 deg | 88 |

Tau was frozen at **1.00 seconds**. It is the best tested grid point, not proof of a globally optimal parameter. It lies at the grid boundary. Evaluation results were not used to expand or choose the grid.

### 6.2 Same-sample errors and separate availability

For each trial, all three methods are compared on the same intersection of finite optical, camera, IMU and fused values. A minimum of 20 common samples is required. Optical interpolation uses only adjacent finite samples and never extrapolates or fills across a missing reference interval.

**Equation 9 Error magnitudes**

<!-- eq:E09 -->
$$
RMSE=\sqrt{N^{-1}\sum_i(\hat\theta_i-\theta_{ref,i})^2},\qquad MAE=N^{-1}\sum_i|\hat\theta_i-\theta_{ref,i}|.
$$

Bias is the mean signed estimate-minus-reference residual. Each method's available coverage is reported separately from the common comparison mask.

**Equation 10 Available coverage**

<!-- eq:E10 -->
$$
Coverage=100N_{available}/N_{reference}.
$$

Headline RMSE gives each participant equal weight after averaging their trial RMSEs. It is not a pooled sample RMSE.

**Equation 11 Participant-weighted summary**

<!-- eq:E11 -->
$$
E_m=S^{-1}\sum_s T_s^{-1}\sum_j RMSE_{s,j,m}.
$$

We bootstrap the 7 contributing evaluation participants 2,000 times with seed 42. Each resampled participant retains all methods together. These intervals describe participant variability in this restricted conditional experiment, not uncertainty from unknown synchronization or anatomical calibration.

**Equation 12 Paired improvement**

<!-- eq:E12 -->
$$
\Delta_m=S^{-1}\sum_s(E_{s,m}-E_{s,fused}).
$$

Positive values favor fusion. A confidence interval spanning zero does not establish a consistent advantage.

## 7 Real local-data results under the stated assumptions

### 7.1 Primary conditional ablation

| Method | Mean trial RMSE | 95% participant interval | Mean trial MAE | Mean coverage |
| --- | --- | --- | --- | --- |
| Camera | 10.815 deg | 7.785 to 14.173 deg | 9.498 deg | 83.21% |
| Imu | 10.191 deg | 6.339 to 15.193 deg | 9.792 deg | 100.00% |
| Fused | 9.927 deg | 7.433 to 13.547 deg | 9.327 deg | 100.00% |

Camera, IMU and fused mean trial biases were -7.696, -9.445 and -6.560 degrees, respectively. Shared-sample comparison controls the immediate scoring population; it does not remove uncertain calibration or timing.

### 7.2 Paired improvement and uncertainty

| Comparison | Mean paired improvement | 95% participant interval |
| --- | --- | --- |
| Baseline camera minus fused | 0.888 deg | -0.401 to 2.168 deg |
| Baseline imu minus fused | 0.264 deg | -1.538 to 1.981 deg |

The conditional point-estimate target is met. Both intervals include zero, so a reliable improvement across participants is not established. Unknown clock/calibration uncertainty further weakens any accuracy claim.

![Conditional camera IMU and fusion error comparison](figures/m9_conditional_ablation.png)

**Figure 1.** Equal-participant mean trial RMSE with participant-bootstrap 95% intervals. These are conditional real-data results, not strictly qualified sensor accuracy.

### 7.3 Participant results

All errors in the following table are participant means of trial RMSEs in degrees.

| Participant | Trials | Camera RMSE | IMU RMSE | Fused RMSE |
| --- | --- | --- | --- | --- |
| 06 | 28 | 19.133 | 22.806 | 19.897 |
| 08 | 29 | 12.450 | 12.168 | 8.723 |
| 12 | 23 | 4.979 | 6.037 | 6.783 |
| 13 | 23 | 10.498 | 9.864 | 10.101 |
| 15 | 27 | 12.610 | 10.695 | 10.148 |
| 16 | 14 | 7.035 | 6.973 | 6.370 |
| 17 | 13 | 9.001 | 2.798 | 7.469 |

Fusion beats both participant-level baselines for **3/7 participants**. It can worsen an already better baseline. Participant 17, for example, has a much lower IMU error than fused error. An overall mean should not hide such failures.

![First evaluation trial waveform](figures/m9_conditional_trace.png)

**Figure 2.** The first accepted evaluation trial in subject/trial order, selected without ranking its accuracy. Missing camera observations are shown as gaps. The example is illustrative and does not replace the complete cohort table.

## 8 Timing sensitivity and dropout replay

### 8.1 Timing sensitivity

The assumed camera offset was perturbed by -100, -50, 0, +50 and +100 milliseconds, using the frozen tau. These perturbations are sensitivity scenarios, not independently measured corrections. No best shift was selected as the reported nominal result.

| Camera shift | Camera RMSE | IMU RMSE | Fused RMSE |
| --- | --- | --- | --- |
| -100 ms | 15.805 deg | 10.284 deg | 24.160 deg |
| -50 ms | 11.708 deg | 10.263 deg | 15.230 deg |
| +0 ms | 10.815 deg | 10.191 deg | 9.927 deg |
| +50 ms | 14.666 deg | 10.144 deg | 9.116 deg |
| +100 ms | 19.564 deg | 10.056 deg | 15.937 deg |

![Fusion sensitivity to camera time offset](figures/m9_clock_sensitivity.png)

**Figure 3.** Timing uncertainty can dominate the small nominal fusion gain. Each scenario recomputes its own common finite sample intersection, so even the fixed IMU signal's scored RMSE can change slightly with the available scoring population. Every method is compared on identical samples within a scenario.

The fused RMSE rises to about 24.16 degrees for a -100 ms perturbation. A +50 ms perturbation happens to lower the fused result, but using that evaluated optimum to correct the input would be reference leakage. Verified timing is required to distinguish genuine angle error from this effect.

### 8.2 Controlled dropout replay

We removed camera observations in a central 0.2-second or 0.8-second window of each recorded clip, leaving the original IMU and optical signals unchanged. This is an artificial dropout replay over real motion. It is not the measured natural dropout performance of a future system.

| Injected camera gap | Method | Common RMSE | Available coverage |
| --- | --- | --- | --- |
| 0.2 s | Camera | 11.199 deg | 66.16% |
| 0.2 s | Imu | 9.782 deg | 100.00% |
| 0.2 s | Fused | 9.889 deg | 99.60% |
| 0.8 s | Camera | 9.467 deg | 21.43% |
| 0.8 s | Imu | 9.599 deg | 100.00% |
| 0.8 s | Fused | 10.173 deg | 65.64% |

The longer injected gap exceeds the 0.5-second coasting limit. Fused coverage falls rather than reporting unlimited unsupported angles. Error statistics use different common sample populations between dropout scenarios; lower camera error in a heavily masked replay must not be interpreted as a better camera.

## 9 Synthetic software verification

The deterministic 20-second example uses a known sinusoidal angle, camera noise with 5-degree SD, rate bias of 0.8 degrees/s, rate noise with 0.8 degrees/s SD and camera gaps. The camera runs at 30 Hz and the fusion grid at 100 Hz. The demonstration uses tau 0.5 seconds from the starting synthetic configuration, separately from the 1.0-second conditional local-data selection.

| Method | Common RMSE | Common MAE | Coverage |
| --- | --- | --- | --- |
| Camera | 4.992 deg | 3.956 deg | 86.65% |
| Imu | 10.195 deg | 9.103 deg | 100.00% |
| Fused | 1.706 deg | 0.992 deg | 92.50% |

All synthetic errors use 1,733 common samples. Known truth and calibration make this suitable for software verification. Its strong improvement does not establish public-data, hardware or clinical accuracy. Synthetic initialization seeds its IMU integration baseline from the first camera angle; this differs from the local-data orientation baseline described above.

## 10 Code responsibilities and reproducibility

| File | Responsibility |
|---|---|
| `src/gait/fusion/fusion.py` | Complementary filter, causal camera hold, output validity/modes and DataFrame adapter |
| `src/gait/fusion/inputs.py` | Proven padding repair, clock/orientation checks, geometric angles, conditional neutral calibration and hashed strict evidence validation |
| `src/gait/validation/fusion.py` | Identical-sample ablation errors and separate method coverage |
| `scripts/m9_input_audit.py` | Initial availability inventory and sampled metadata audit |
| `scripts/m9_local_metadata_probe.py` | Historical deeper archive/optical calibration and analog metadata inspection |
| `scripts/m9_evaluate.py` | Local cohort preparation, frozen-split tuning/evaluation, sensitivity/dropout replay and strict evidence admission |
| `configs/m9_fusion.yaml` | Original filter defaults; public-data calibration and synchronization flags remain false |
| `configs/m9_evaluation.yaml` | Frozen conditional cohort, quality rules, tau grid, sensitivity settings and bootstrap settings |
| `scripts/m9_fusion_demo.py` | Deterministic synthetic experiment, separate from real recordings |
| `tests/test_m9_fusion.py` | Original causal filter and ablation checks |
| `tests/test_m9_inputs.py` | Padding, orientation convention, invalid clocks, known geometry, neutral motion and evidence-integrity checks |
| `tests/test_m9_evaluation.py` | Missing-reference interpolation and strict refusal without evidence |
| `scripts/m9_make_report.py` | Read recorded outputs and build figures plus the maintained Markdown |
| `scripts/build_milestone9_report.py` | Create the corresponding reference-styled Word report with editable equations |

The full project suite passed **96 tests** on 3 November 2026: the original 83 plus 13 new input/evaluation cases. Tests establish behavior for the covered inputs; they do not certify a missing acquisition map or anatomical calibration.

### 10.1 Analysis commands

Run from `J:\sem7\IP\gait-multimodal` using the project Python environment.

```powershell
$env:PYTHONPATH="src"
python scripts/m9_evaluate.py --mode prepare --workers 4
python scripts/m9_evaluate.py --mode evaluate
python scripts/m9_evaluate.py --mode strict
python scripts/m9_fusion_demo.py
python -m pytest -q
```

Preparation checks the local MATs and caches accepted conditional arrays under `data/interim/m9_conditional`. Evaluation selects tau on development participants, freezes it and evaluates the held-out participants. Strict mode reads a separate verified evidence manifest; the conditional experiment never populates that manifest or turns its verification flags on.

### 10.2 Evidence outputs

| Output | Contents |
|---|---|
| `reports/m9_local_trial_ledger.csv` | All 932 local IMU trial dispositions, padding checks and conditional input hashes |
| `reports/m9_conditional_tuning.csv` | Development-only tau comparison |
| `reports/m9_conditional_trial_metrics.csv` | Per-trial three-method errors, common sample counts and coverage |
| `reports/m9_conditional_subject_metrics.csv` | Equal-trial participant summaries |
| `reports/m9_conditional_ablation.csv` | Headline conditional results and bootstrap intervals |
| `reports/m9_conditional_signals.csv.gz` | Every accepted evaluation waveform, camera age and filter mode |
| `reports/m9_conditional_clock_sensitivity.csv` | Five timing perturbations with same-sample comparisons within each scenario |
| `reports/m9_conditional_dropout_replay.csv` | Artificial camera-gap replay over real motion |
| `reports/m9_conditional_run.json` | Configuration, roster, denominators, uncertainty, limitations and source hashes |
| `reports/m9_strict_admission.json` | Strict admission outcome; currently zero eligible trials |
| `reports/m9_synthetic_ablation.csv` | Separately labelled simulated experiment |
| `reports/m9_synthetic_run.json` | Simulation parameters and source hashes |

Do not edit saved metric cells manually. Regenerate analysis outputs from the recorded methods, then rebuild this Markdown and its Word companion. Conditional outputs do not overwrite the completed M3, M4 or M6 results.

## 11 Closeout and deferred validation

| Criterion | Current evidence | Decision |
|---|---|---|
| Causal fusion and bounded missing-data behavior | Implemented and tested | Delivered |
| Explicit error and coverage ablation | Synthetic and conditional real-data runs | Delivered |
| Local input investigation and safe padding repair | 932-trial ledger; 6,524 checked sensor streams | Delivered |
| Participant-separated conditional parameter selection | 88 development and 157 evaluation trials | Delivered under stated assumptions |
| Verified acquisition/crop timing | Event-estimated mapping only; residual uncertainty unknown | Unmet |
| Verified anatomical calibration | Stillness plus assumed vertical limb axes | Unmet |
| Strict independent real-data evaluation | Zero admitted trials | Unmet |
| General improvement over both sensors | Small conditional mean gain; paired intervals span zero | Not established |

Future strict validation requires a documented per-clip time origin or a verified synchronization event with measured uncertainty. It also requires measured sensor-to-segment calibration and an independent angle reference. With those inputs, rerun the participant-separated evaluation and report the observed result for each of the three methods.

The release describes the acquisition procedure. The local files lack a verified per-clip timing map and anatomical calibration record. A future Milestone 10 pilot could supply these and an independent optical knee-angle reference. Force plates can supply contact timing.

Hardware and participants are unavailable, so the owner deferred Milestone 10 and closed Milestone 9 on the implementation and conditional local-data results. Milestone 5 starts with the existing PhysioNet EMG files. Milestones 7 and 8 follow.

## Appendix A What to say in a meeting

“Milestone 9 now has a tested fusion implementation and a complete local conditional experiment. We repaired export padding and counter rollover and checked all 932 IMU trial files. After qualification, we used 88 development trials to choose the filter setting and evaluated 157 trials from 7 different participants.

“The conditional average errors were 10.815 degrees for camera, 10.191 for IMU and 9.927 for fusion. Fusion had the best mean, but its improvement was small, varied by participant, and its confidence intervals included no improvement. Timing perturbations changed the result substantially.

“We closed Milestone 9 on the local-data work. The reported errors depend on our timing and calibration assumptions. Strict validation is deferred until we have verified inputs. We are moving to Milestone 5 using the downloaded EMG recordings.”

## Appendix B Questions and answers

**What did Milestone 9 close with?** We delivered the tested implementation, audited input files, conditional experiments and report. Strict validation is deferred. The strict check admitted zero trials.

**Are the real-data numbers simulated?** No. They use downloaded Kuopio sensor, pose and optical recordings. Their timing and neutral calibration are conditional, which limits the accuracy claim. The sinusoidal software demonstration is a separate simulated experiment.

**Why does the IMU baseline have an error if the axes were calibrated?** The conditional method assumes a straight vertical-leg pose during standing. Stillness cannot certify that assumption, and sensor/reference definitions can differ. It is not a measured anatomical calibration.

**Why not select the timing shift with the lowest error?** That would use the held-out reference angle to tune synchronization and make the evaluation optimistic. Sensitivity results are retained without choosing an evaluation-time correction.

**Does 100% fused coverage mean 100% correctness?** No. It means a finite estimate was available relative to the finite reference samples in the accepted nominal clips. Error, coverage and uncertainty answer different questions.

**Why can the synthetic improvement be much larger?** Its noise, bias, calibration and clock are known by construction and were selected as a software exercise. Real recordings include additional model and timing uncertainties.

**What did we contribute?** A causal validity-aware complementary filter, safe local input repair and qualification, reference-provenance checks, frozen participant evaluation, uncertainty/sensitivity analysis, reproducible result tables and a transparent acceptance assessment.

## References and provenance

The numerical results are generated by the listed local scripts and saved tables. The primary acquisition context is Lavikainen and colleagues, *Gait data from 51 healthy participants with motion capture, inertial measurement units, and computer vision*, Data in Brief 56, 110841 (2024), [full article](https://pmc.ncbi.nlm.nih.gov/articles/PMC11385067/). The original release and sensor-location documentation are available at the [Kuopio Zenodo release](https://zenodo.org/records/10559504), version 1.0.0, DOI 10.5281/zenodo.10559504. Publication context is not substituted for missing per-clip/calibration evidence.

Equation numbers are local to this report. The run manifest records source and input hashes.
