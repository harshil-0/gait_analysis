# Gait Multimodal Final Project Report

**What was built, how it works, and what the results show**

Gait Multimodal project | Audited research release v1.0.1 | 18 November 2026

## Executive summary

Gait Multimodal is a Python research project for studying walking. It reads six public data families, maps observations into a common representation and evaluates gait measures against available references. The local release includes a dashboard, a live synthetic camera–IMU experiment, a separate research classifier that scores fictional feature inputs, and an example participant report.

| Research question | Main result | What the measurement supports |
|---|---|---|
| Can the gait calculations recover walking speed? | 4.62% mean absolute percentage error over 116 trials | Gait calculations on supplied skeletons against prescribed-speed labels |
| Is the sagittal camera pathway useful? | 14.32 ms aligned heel-strike MAE, F1 0.649 | Post-fit agreement on supplied side-view OpenPose, with incomplete detection |
| Does depth recover anatomical joint centers? | 130.8 mm posture and 249.8 mm gait mean errors | Geometry works. Measured depth yields large errors and frequent missing points |
| What differs after stroke? | 14.69° smaller knee excursion and 5.03 pp greater stance asymmetry | Differences in the observed self-paced laboratory cohort |
| What can machine learning distinguish? | 95.64% balanced accuracy, 0.9933 ROC AUC for random forest | Internal held-out discrimination with a strong walking-speed baseline |
| Did camera–IMU fusion help? | 9.927° fused versus 10.815° camera and 10.191° IMU RMSE | A conditional ordering. Both paired intervals span zero improvement |

The audit withdraws any claim of validated live capture, independent fusion benefit or clinical classification. Zero trials passed strict fusion qualification, and the recording study is deferred because hardware and participants are unavailable. The software can coast briefly on IMU input during camera dropout, return to a valid camera angle when IMU data fail, or withhold an estimate. The release also withholds a classifier score when input or model checks fail. Chapters 11–14 document the verdicts, exact fallback behavior and the experiments still needed.

## 1 Foundation and research design

The project was motivated by a published single-patient RGB-D gait study and asks how a modular pipeline can evaluate camera, depth, wearable motion and muscle signals across larger cohorts. We began with data readers and a common skeleton, tested gait calculations on supplied reference skeletons, then introduced camera estimation and depth lifting. The inertial and EMG paths added events and muscle activation. Cohort comparisons and machine learning used laboratory inputs with explicit source and reference definitions.

| Dataset | Role in this project | Input or comparator |
|---|---|---|
| Multi-gait-posture | Gait calculations and depth audit | Supplied Xsens skeletons, prescribed speeds, depth images and camera calibration |
| Toronto older adults | Frontal pose baseline and estimator comparison | RGB clips, released estimator outputs and Xsens reference summaries |
| Kuopio multimodal walking | Side-view pose timing, IMU events and conditional fusion | OpenPose keypoints, seven IMUs, optical motion capture and force plates |
| PhysioNet multimodal gait | Inertial event detection and EMG envelopes | Xsens, split-belt force plates and processed EMG |
| Healthy and post-stroke full-body gait | Clinical cohort description and classification | Provider-segmented Vicon kinematics and processed EMG |
| HuGaDB | Wearable input-reader coverage | Sensor counts, activity labels and two EMG channels |

Milestone 0 established the source layout, six loaders, configuration, tests, and a separation between downloaded inputs and research outputs. Measurement units, event conventions and references stay attached to each experiment. The datasets supply distinct tests of the system. Matching features across studies requires compatible measurements from the same inputs and task.

The code lives in `gait-multimodal/src/gait/`. The experiment scripts, configurations, tests and result artifacts sit beside it. The source datasets remain available from the original providers. The dataset catalogue and acquisition notes are linked from the repository README. Full bibliographic sources appear at the end of this report.

## 2 Gait engine and frontal camera baseline

### Milestone 1 gait calculations

We used pelvis-relative foot motion to identify initial contact and toe-off in the supplied skeletons. Consecutive contacts yield stride timing and cadence. Foot separation along the direction of travel yields spatial features, while hip-knee-ankle vectors give joint angles. The same engine can consume different pose inputs after mapping their units and axes.

| Quantity | Result | Evaluation basis |
|---|---|---|
| Walking speed MAPE | 4.621% | 116 eligible straight trials from 14 participants |
| Walking speed MAE | 0.025 m/s | Estimated speed compared with prescribed labels |
| Pearson correlation | 0.987 | Three prescribed speed groups across eligible trials |

![Estimated walking speed against prescribed trial groups](figures/m012_speed_validation.png)

**Figure 1.** Gait-engine speed estimates using supplied skeletons. The prescribed label measures consistency with the trial setting.

### Milestone 2 frontal MediaPipe baseline

Pretrained MediaPipe was run on Toronto head-on clips. Across 11 participants, landmark availability averaged 75.01%. Joint-angle correlations were about 0.22 with 16.74° to 26.20° RMSE. Among eight participants with at least 70% detection, the historical subject-averaged frequency error was 1.40%, or 1.92% when side errors were made absolute first. Across all 11, the corresponding errors were 2.12% and 3.30%. These results motivated side-view evaluation for sagittal angles. See [Milestones 0–2 evidence](Milestones_0_1_and_2_Report.md).

## 3 Side view and pose estimator comparison

### Milestone 3 sagittal OpenPose

The Kuopio files supply BODY_25 keypoints from side-view clips. We map the hip and foot landmarks to the common representation and locate candidate contacts using foot extrema relative to the pelvis. Force plates provide contact events and Vicon provides knee angle summaries. A per-trial lag is fitted using the same reference heel strikes used to score agreement.

| Quantity | Result | Denominator and definition |
|---|---|---|
| Heel-strike MAE | 14.319 ms | Matched-event statistic, 817 scored trial records |
| Heel-strike mean F1 | 0.649 | ±50 ms window and 754 finite trial scores among 817 records |
| Toe-off mean trial MAE | 39.588 ms | 461 finite trial rows |
| Knee ROM absolute difference | 3.001° | Paired subject-level ROM summaries from 12 participants |

With zero assigned to the 63 zero-true-positive trials, mean heel-strike F1 falls to 0.599. Knee ROM uses the 95th minus the 5th angle percentile. It compares participant-level summaries drawn from different trial sets. Kuopio stride error was 8.05% across 495 comparable rows using a first-step approximation.

![Four pretrained pose estimators compared on Toronto stride timing summaries](figures/m3_fig_pose_benchmark.png)

**Figure 2.** Toronto head-on stride summary errors for 11 participants. AlphaPose 0.94%, Detectron 1.81%, MediaPipe 3.50% and OpenPose 5.65%. The source chart’s MAPE label refers to percentage differences between participant median stride summaries.

The sagittal benchmark uses OpenPose. Testing sagittal MediaPipe on our own rig remains part of the deferred recording study. See [Milestones 3–4 methods and evidence](Milestones_3_and_4_Report.md).

## 4 Depth to metric three dimensional coordinates

### Milestone 4 geometry and measured depth

For each calibrated camera, we sampled the depth PNG at each supplied 2D joint pixel and converted millimeters to meters. Given depth Z and camera intrinsics, the pinhole equations recover camera X and Y. Extrinsics then map the point into the Xsens reference frame. We matched frame IDs explicitly and reported availability with error so invalid or out-of-view joints remained visible in the denominator.

**Equation 1.** Pinhole back-projection of a pixel (u, v).

<!-- eq:E01 -->
$$
X=\frac{(u-c_x)Z}{f_x}, \qquad Y=\frac{(v-c_y)Z}{f_y}
$$

| Camera | Valid coverage | Mean 3D error | Error RMSE |
|---|---:|---:|---:|
| Posture | 66.73% | 130.77 mm | 225.54 mm |
| Gait | 24.26% | 249.81 mm | 281.39 mm |

The primary 3×3 median-depth sample covered 115 of 117 straight trials across 14 participants, giving 230 camera-trial combinations. A single-pixel sample had lower coverage, 65.10% for posture and 23.46% for gait, but lower RMSE, 210.28 and 280.34 mm. The reference-depth round trip agreed within 3.6 × 10⁻¹⁶ m under the same supplied transforms. This checks inversion algebra.

The supplied 2D joint locations are projections of the Xsens reference skeleton. The measured-depth benchmark therefore tests depth lifting at reference-seeded pixels. Depth records visible surfaces, while anatomical joint centers lie inside the body. View boundaries, missing depth, occlusion and remaining alignment uncertainty affect coverage and distance. See [depth validation and joint-level evidence](Milestone4_Depth_3D_Report.md).

![Measured depth accuracy and coverage separated by joint and camera](figures/m4_joint_error_coverage.png)

**Figure 3.** Joint-level measured error and valid coverage. The companion figure can be opened at full resolution in the repository.

## 5 Muscle activation and inertial gait timing

### Milestone 5 surface electromyography

We matched PhysioNet EMG and force files by participant and speed, and segmented cycles using same-side force-plate events. The released EMG files give mean absolute value (MAV) envelopes at 16.05 samples/s. The loader preserves timestamps, marks rows that are zero across all 12 muscles, and expresses each muscle relative to its within-trial positive-sample 95th percentile. Cycle features include peak, average, phase, area and a co-contraction overlap index.

From 169 local EMG files, 167 matched force trials from 58 participants yielded **15,120 usable strides**. The treadmill recording started manually and its exported sync fields were zero. At 1.0 m/s, a +100 ms EMG shift moved the medial gastrocnemius peak from 36% to 45% of the cycle. A separate, provider-segmented overground reference placed tibialis anterior around heel contact or swing and gastrocnemius during stance. Amplitudes retain dataset-specific normalization. See [EMG methods and results](Milestone5_sEMG_Report.md).

![Provider segmented healthy muscle activation curves](figures/m5_healthy_reference.png)

**Figure 4.** Healthy overground activation curves and median toe-off. This reference does not require alignment of the PhysioNet export starts.

### Milestone 6 inertial sensing

We implemented Madgwick orientation and a shank angular-velocity event detector. On 113 held-out PhysioNet trials from 38 participants, recorded-time heel strikes scored **45.33 ms MAE and 0.639 F1** at ±50 ms. After retrospective alignment, these were **19.74 ms and 0.868**. Toe-off MAE worsened from 48.04 to 57.09 ms, with aligned events 52.29 ms early on average. Kuopio stride-time error averaged 2.88% across 884 strides. Toronto paired camera–Xsens stride errors were 6.21% for MediaPipe and 5.20% for OpenPose after reference alignment. Real-data knee checks used supplied orientations. See [Milestone 6 report](Milestone6_Camera_IMU_Report.docx).

## 6 Healthy and post stroke walking

### Milestone 7 cohort comparison

The laboratory MAT files and companion workbooks supply provider-segmented Vicon movement and EMG. We reconstructed all 238 workbook knee curves from the MAT rows, applied event and waveform checks, then averaged strides within each side and participants equally within each cohort. Gait cycles use 1,001 phase points. The comparison includes **138 able-bodied adults, 50 stroke survivors and 2,517 timing-valid strides**. Three source event rows failed the timing audit, and one gastrocnemius channel had a row-count mismatch.

| Participant mean | Able-bodied | Stroke | Difference and 95% interval |
|---|---:|---:|---|
| Knee ROM | 56.98° | 42.29° | −14.69° [−17.25, −12.15] |
| Absolute stance side gap | 1.23 pp | 6.26 pp | +5.03 pp [3.33, 6.87] |
| Stride duration | 1.056 s | 1.628 s | +0.572 s [0.445, 0.717] |
| Mean forward speed estimate | 1.209 m/s | 0.491 m/s | −0.719 m/s [−0.804, −0.631] |

Peak swing knee flexion averaged 57.97° on the paretic side and 46.42° on the non-paretic side. The healthy mean was 58.15°. In speed overlap, the paretic-versus-healthy knee ROM difference shrank from −9.70° to −2.61° (95% interval −5.33 to +0.36°). The stance gap changed to −0.15 pp (−0.84 to +0.78 pp). The subset retained 111 able-bodied and 10 stroke participants. See [clinical cohort report](Milestone7_Stroke_Cohort_Report.md).

![Participant-weighted mean knee hip ankle and pelvis waveforms](figures/m7_joint_curves.png)

**Figure 5.** Sagittal joint curves by cohort and stroke side. Shading spans one between-participant standard deviation.

## 7 Gait classification

### Milestone 8 main and sensitivity experiments

The classifier distinguishes the two recorded laboratory cohorts. It uses participant-level speed, joint angles, stride timing and absolute side gaps. Leave-one-subject-out evaluation holds out every participant in turn. The logistic model scales features within training folds. Nested tuning for XGBoost and the small multilayer perceptron uses only training participants. The cutoff is 0.50 and ROC AUC measures ranking across cutoffs.

| Model | Balanced accuracy | ROC AUC | Detected stroke and false positives |
|---|---:|---:|---|
| Speed alone | 94.54% | 0.9634 | 46/50 and 4/137 |
| Speed plus motion logistic | 94.27% | 0.9888 | 45/50 and 2/137 |
| Random forest | 95.64% | 0.9933 | 46/50 and 1/137 |
| XGBoost | 95.54% | 0.9961 | 47/50 and 4/137 |
| Small neural network | 94.27% | 0.9841 | 45/50 and 2/137 |

The forest remains the main demonstration model at the published cutoff. Its full-cohort balanced accuracy was highest among these five models and it produced the fewest false positives. In the speed-overlap subset, the forest and XGBoost reached 79.10% and 82.30% balanced accuracy. That difference is uncertain with ten stroke participants. Adding all seven EMG channels to the logistic gait model in the 78 complete cases changed AUC by +0.0020 with a 95% interval from −0.0146 to +0.0192. The saved refit is a research classifier and its score has no validated clinical probability interpretation.

![Model comparison by cohort with intervals for AUC and balanced accuracy](figures/m8_model_comparison.png)

**Figure 6.** Held-out model estimates and 95% intervals. See [classification report](Milestone8_Gait_Classification_Report.md) and [model comparison](Milestone8_Model_Comparison.md).

## 8 Camera and inertial sensor fusion

### Milestone 9 conditional experiment

The causal complementary filter integrates the joint-rate estimate between camera observations and uses the latest valid camera angle to correct drift. It expires stale measurements, limits propagation during gaps and reinitializes when observations return. A full local audit examined 932 IMU trials and 6,524 streams. It resolved verified all-zero export padding and recorded 91 counter rollovers.

**Equation 2.** Prediction and complementary correction for sample i.

<!-- eq:E02 -->
$$
p_i=\hat{\theta}_{i-1}+\omega_i\Delta t_i, \qquad
\hat{\theta}_i=\alpha p_i+(1-\alpha)\theta_{cam}, \qquad
\alpha=\frac{\tau}{\tau+\Delta t_i}
$$

We estimated camera clip timing from a candidate heel strike and a central force-plate event. Standing supplied assumed limb axes. Of 932 local IMU trials, 88 development trials from five people and 157 evaluation trials from seven different people qualified conditionally. All methods were scored on 15,346 common finite samples of 18,539 within the selected reference windows.

| Method | Mean trial RMSE | Mean trial MAE | Availability |
|---|---:|---:|---:|
| Camera | 10.815° | 9.498° | 83.21% |
| IMU | 10.191° | 9.792° | 100.00% |
| Fused | 9.927° | 9.327° | 100.00% |

Participant-weighted improvement was +0.888° versus camera (95% interval −0.401 to +2.168°) and +0.264° versus IMU (−1.538 to +1.981°). A −100 ms camera shift raised fused RMSE to 24.160°. The known-signal software experiment yielded 1.706° fused RMSE under its simulated conditions. Strict real-data qualification admitted **zero** trials because verified clip timing and anatomical calibration were unavailable. The project closed Milestone 9 on its revised local-data scope. See [fusion closeout and ablation](Milestone9_Camera_IMU_Fusion_Report.md).

![Conditional fusion error across camera timing perturbations](figures/m9_clock_sensitivity.png)

**Figure 7.** Sensitivity to camera timing with a fixed filter. The nominal clock uses the stated conditional protocol.

## 9 Working release and deferred work

### Milestone 11 local delivery

The dashboard explores recorded aggregate evidence. Its fusion and classifier lanes run independently. Fusion uses simulated movement and the saved random forest uses editable fictional gait features. Neither lane takes live sensor input. The command-line demo exports traces, a standalone fictional participant report, and individual lane statuses. Launch and failure rehearsal instructions are in the [live demonstration guide](../../LIVE_DEMO.md).

The default 12-second simulation produced 1,200 output rows and 1,120 common finite samples. RMSE was 4.900° for camera, 6.831° for IMU and 1.209° for fusion. The fictional faster-walking profile scored 0.006 for the recorded stroke cohort with the Milestone 8 research refit at cutoff 0.50. This score is uncalibrated. The feature vector is supplied directly, so there is no trace-to-classifier validation in the demo.

| Release component | Location |
|---|---|
| Dashboard and example report generation | `gait-multimodal/apps/dashboard/` and `gait-multimodal/scripts/run_pipeline.py` |
| Algorithms and experiment entry points | `gait-multimodal/src/`, `gait-multimodal/configs/` and `gait-multimodal/scripts/` |
| Test suite | `gait-multimodal/tests/` |
| Study figures and results | `gait-multimodal/reports/figures/` and result files listed in the evidence index |
| Reproducibility and release scope | Repository README, report index and release checksum inventory |

### Milestone 10 own synchronized capture

The planned recording work needs a side-view RGB-D camera, calibrated thigh and shank IMUs, a shared timing event, documented consent and an independent joint-angle reference. A pilot would establish camera clip time, align clocks and determine sensor-to-segment axes before independent comparison. Own recordings and a validated live hardware acquisition path remain deferred because the project had no hardware or participants available.

The deliverable is a local runnable software and evidence release. The GitHub archive is a prepared upload. The repository owner must choose visibility and licensing and review participant-level derived tables before public publication.

## 10 Evidence directory and reproduction

The release keeps the detailed milestone reports and evidence files alongside this synthesis. The original reports record formula definitions, exclusions and settings in more detail. Their historical roadmap statements describe the stage when each was written. The current status file records the final milestone order.

| Milestone | Detailed report in the reports folder | Primary supporting evidence |
|---|---|---|
| 0–2 | Milestones_0_1_and_2_Report | m012_report_evidence.json, m1_speed_validation.csv, step2_mediapipe_validation.csv |
| 3–4 | Milestones_3_and_4_Report | m3_kuopio_sagittal.csv, m3_toronto_pose_benchmark.csv, m4_depth_pooled_summary.csv, m4_run.json |
| 5 | Milestone5_sEMG_Report | m5_trial_ledger.csv, m5_peak_sensitivity.csv, m5_healthy_reference.csv |
| 6 | Milestone6_Camera_IMU_Report | m6_physionet_summary_heldout.csv, m6_kuopio_stride_time.csv, m6_toronto_camera_imu.csv |
| 7 | Milestone7_Stroke_Cohort_Report | m7_contrasts.csv, m7_sensitivity.csv, m7_cohort_curves.csv, m7_run.json |
| 8 | Milestone8_Gait_Classification_Report and Milestone8_Model_Comparison | m8_metrics.csv, m8_paired_deltas.csv, m8_model_comparison_metrics.csv and respective run manifests |
| 9 | Milestone9_Camera_IMU_Fusion_Report | m9_conditional_ablation.csv, m9_conditional_run.json, m9_strict_admission.json, m9_synthetic_ablation.csv |

The [evidence index](REPORT_INDEX.md) links to the full reports, and the respective experiment manifests record versions, conditions or checksums. Replaying source-data studies requires the provider releases and experiment-specific dependencies. The demo and software tests run with the shipped code and assets.

### Audit and demonstration entry points

Use [Milestone11_Adversarial_Audit.md](Milestone11_Adversarial_Audit.md) for the claim-by-claim verdict and validation log. Use [LIVE_DEMO.md](../../LIVE_DEMO.md) at the repository root for launch, dropout rehearsal and the offline presentation path. [m11_example_participant.html](m11_example_participant.html) is an archived example of successful standalone inference.

## 11 Audit verdicts for milestones 0–5

| Milestone | Supported result | Claim the evidence cannot support |
|---|---|---|
| 0 | Six public-data readers and common data structures for offline analysis. | A working acquisition system. Camera, IMU, EMG and shared-clock hardware paths were never verified. |
| 1 | 4.62% MAPE on 116 supplied-skeleton trials versus prescribed speed. One of 117 straight candidates was excluded for nonfinite speed. | Independent absolute speed accuracy on newly recorded motion. The protocol supplies the speed labels and the frame rate is assumed. |
| 2 | A frontal timing baseline with 75.01% average landmark availability. The 1.40% subject-averaged frequency result used 8 of 11 people. | Dependable frontal joint angles. RMSE was 16.74° to 26.20°. The full-cohort side-first frequency error was 3.30%. |
| 3 | Side-view post-fit F1 was 0.649 among 754 finite trial scores. Including 63 zero-true-positive trials gives 0.599. | Reference-free contact timing or framewise knee accuracy. The evaluated reference events also determined the trial lag. |
| 4 | Back-projection geometry passed. Measured depth had 66.73% posture and 24.26% gait coverage, with 130.77 and 249.81 mm errors. | Accurate anatomical 3D from independently detected pixels. Pixels were seeded from Xsens and measured depth represents visible surfaces. |
| 5 | Provider EMG envelopes and 15,120 accepted strides support descriptive activation. A separate overground source supports broad phase descriptions. | Raw high-rate EMG, muscle force, MVC-normalized amplitudes or exact treadmill phases. A +100 ms shift moved one median peak nine phase points. |

The saved evidence preserves exclusions and missingness. Use the recorded denominator and compare estimates with the reference that actually generated each metric. The appendix audit maps the verdicts to specific files and reruns.

## 12 Audit verdicts for milestones 6–11

| Milestone | Supported result | Claim the evidence cannot support |
|---|---|---|
| 6 | Heel-strike agreement improved under retrospective alignment. The same shift worsened toe-off MAE, from 48.04 to 57.09 ms. | Independent live timing, raw-IMU orientation accuracy or aligned angular agreement for our hardware. |
| 7 | Stroke bilateral ROM differed by −14.69° overall. Paretic ROM and stance-gap contrasts included zero in speed overlap. | Causal or speed-independent stroke effects. Only 10 stroke participants remained in speed overlap. |
| 8 | Internal leave-one-participant-out discrimination. Forest balanced accuracy was 95.64% and speed-only was 94.54%. Forest detected 6 of 10 stroke participants in speed overlap. | External diagnosis, calibrated probability, general superiority over simple baselines, or transfer to camera and IMU features. |
| 9 | The filter runs on known signals and a conditional 157-trial comparison was scored on common finite samples. | Independent real-data accuracy or a reliable improvement over either single sensor. Both paired intervals cross zero and strict qualification admitted zero trials. |
| 10 | The proposed acquisition pilot and validation requirements are documented. | A hardware path, participant dataset or any experimental result. The milestone remains deferred. |
| 11 | Runnable local software, archived evidence and a fictional example. Invalid classifier inputs and faulty model artifacts withhold output. | A sensor-to-score pipeline, production deployment, a new clinical result, or a published GitHub repository. |

The cohort and classifier results share source participants and are evidence from one laboratory cohort. Recomputing scores and rerunning the released pipeline can check the published calculation. Independent performance requires new participants and a measurement pathway matching intended use.

## 13 Implemented fallbacks and stopping rules

| Failure | Implemented response |
|---|---|
| Camera absent or too old | A held camera angle expires after 0.12 s by default. With valid IMU rate, the filter propagates for at most 0.50 s since the last accepted camera correction, then reports timeout and withholds the angle. |
| IMU unavailable or timing gap | A valid, recent camera angle can reset the estimate. If neither input supports an estimate, the output is missing until a valid camera reset. |
| Invalid feature or unavailable classifier | The demo checks all 12 features against observed per-feature training ranges and verifies the pinned model and manifest. It withholds the score on failure. Marginal ranges cannot detect all unfamiliar profiles. |
| Dashboard evidence or one demo lane fails | Where configured, the dashboard uses a verified saved figure if the evidence table fails. Run a healthy lane from the CLI and inspect `demo_status.json`. Without local execution, open the archived example and figures. |
| Missing strict timing or axis evidence | Preserve the rejection reason and the zero-trial result. The conditional protocol and synthetic replay remain available as separately scoped evidence. |

The filter can correct at several IMU ticks using the same held camera observation. At default settings, the last correction may follow the last unique camera observation by up to 0.12 s, so the angle may persist for approximately 0.62 s from that observation. This is a software stopping rule. The logs do not establish an acceptable real-world delay or error. During IMU coast, the estimate can drift.

The public-data depth and timing studies report missing measurements instead of treating them as zero. The project has no deployed alternate capture rig, no validated real-time signal-quality monitor and no IMU-only diagnostic classifier. If hardware capture or synchronization is unavailable, the available demonstration is synthetic replay and evidence review.

## 14 Future validation and acceptance criteria

### 1. Establish independent sensor references

When Milestone 10 becomes feasible, obtain permission and recruit participants under an approved recording protocol. Record raw camera and wearable channels, timestamp both ends of each trial with a shared observable event, calibrate segment axes and retain a separate optical angle and force reference. Verify clip boundaries, clock offset and drift, units, signs and repeated calibration before any accuracy runs. Collect examples with occlusion, sensor loss and irregular gait as well as clean walking.

### 2. Test each measurement before fusion

Measure walking speed independently. Evaluate sagittal pose and 3D joint centers from camera-detected pixels against optical references, retaining coverage and separate error for each task. Test raw wearable orientation and toe-off with hardware synchronization. For EMG, collect synchronized raw signals with a documented normalization protocol if absolute or precise timing claims are required. Establish application-specific acceptance limits before data are examined.

### 3. Compare fusion and quantify recovery on held-out people

Freeze the camera detector, time mapping, calibration rules and filter on development data. Evaluate camera, IMU and fusion on the same independently eligible samples. Track missing output, time since the last unique observation, coast drift, recovery and participant-weighted paired intervals. Compare one correction per unique camera frame with the existing held-angle updates. A superiority claim needs a supported improvement over both baselines at useful coverage, including under realistic dropout.

### 4. Validate the intended classifier inputs externally

Use an independent cohort, including comparable speeds and ages, varied impairments and the actual sensor-derived features intended for use. Compare with speed alone, calibrate on separate data, set a research threshold in advance and measure error by subgroup and missing-feature pattern. Introduce and evaluate abstention for unfamiliar inputs before making any individual-level claim.

## Sources and terminology

- Chang et al. The single-patient RGB-D gait study that motivated the project. [Base study](https://pmc.ncbi.nlm.nih.gov/articles/PMC12957859/)
- Multi-camera posture and gait study, calibration and depth release. [Multi-gait-posture](https://physionet.org/content/multi-gait-posture/1.0.0/)
- Toronto older-adult reference recordings and pose comparisons. [Toronto data collection](https://doi.org/10.6084/m9.figshare.c.5515953.v1)
- Lavikainen et al. Optical, inertial, force-plate and OpenPose walking records. [Kuopio data release](https://zenodo.org/records/10559504)
- Katmah et al. Split-belt treadmill data including force plates, IMUs and muscle activation. [PhysioNet multimodal gait](https://physionet.org/content/multimodal-gait-dataset/1.0.0/)
- Van Criekinge et al. Full-body laboratory gait in able-bodied and post-stroke adults. [Scientific Data article](https://doi.org/10.1038/s41597-023-02767-y) · [Dataset collection](https://doi.org/10.6084/m9.figshare.c.6503791.v1)
- Chereshnev and Kertesz-Farkas. Inertial and muscle activity recordings for human motion. [HuGaDB](https://github.com/romanchereshnev/HuGaDB)
- Zeni et al. Kinematic gait event detection. [Primary methods paper](https://doi.org/10.1016/j.gaitpost.2007.07.007)
- Bland and Altman. Measurement agreement and limits of agreement. [Primary methods paper](https://doi.org/10.1016/S0140-6736%2886%2990837-8)

| Term | Meaning |
|---|---|
| IMU and sEMG | Inertial measurement unit and surface electromyography |
| MAE and RMSE | Mean absolute error and root mean squared error |
| ROM and pp | Range of motion and percentage points |
| F1 | Harmonic mean of precision and recall at a chosen decision rule |
| ROC AUC | Ranking performance across classification thresholds |
| Paretic and non-paretic | Provider-labelled affected and less-affected sides in the stroke cohort |
