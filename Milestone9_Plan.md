# Milestone 9 camera and IMU fusion closeout

**Updated:** 2026-11-14  
**Status:** Closed under the revised local-data scope. Delivered the implementation, full local input checks, conditional real-data experiments and report. Strict independent validation is deferred.
**Active work order:** **5 → 7 → 8.** Milestone 10 is deferred until hardware and participants are available.

## Roadmap decision

With Milestone 9 closed, **Milestone 5 is active**. Milestones 7 and 8 are planned in the following order.

1. **Milestone 5 — sEMG:** extend loading/preprocessing, preserve synchronization, derive activation and co-contraction features, and validate signal quality and normalization.
2. **Milestone 7 — stroke cohort:** build subject/group/side-labelled feature tables, cycle summaries and asymmetry comparisons using the documented cohort/reference data.
3. **Milestone 8 — machine learning:** use the validated features and labels, participant-separated evaluation, training-fold-only preprocessing and single-modality baselines; report uncertainty and negative results.

The project owner revised the closure scope on 14 November 2026 because hardware and participants are unavailable for Milestone 10. The original scientific validation gate is recorded below for future work.

## Original aim and success target

Combine a camera joint-angle observation with a calibrated IMU joint angular rate and compare **camera-only, IMU-only and fused** estimates against an independent reference on identical evaluation samples. The target is fused RMSE lower than both individual sensors. Report whether that target is met; do not treat implementation tests, a synthetic improvement or a non-independent reference as real-data success.

Milestones 3, 4 and 6 supply baseline evidence. They do not establish a common signed joint-angle definition, sensor-to-segment calibration or unique camera-clip-to-reference clock mapping for every public-data trial.

## Stage 1 audit the paired inputs

- [x] Inventory local Kuopio IMU, OpenPose and Vicon file availability and camera frame counters.
- [x] Inspect one actual IMU MAT per available subject for channels and timestamp metadata; save the sampling scope and source hashes.
- [x] Record other dataset/reference limitations and the absent verified-pair evidence.
- [x] Inspect the existing ZIP directory for calibration/sync assets and actual clock/orientation lengths plus analog metadata on one walking trial per available subject. Save the scope and all sampled diagnostics.
- [ ] Establish the camera clip's time origin on the IMU/Vicon timeline using documented synchronization evidence rather than fitting the held-out reference angle.
- [ ] Establish sensor-to-segment axes and a shared joint, plane, sign, zero and angular units on calibration/development data.
- [ ] Freeze participant-level development/evaluation membership, independent reference provenance, coverage rules and invalid-data handling.

**Outputs:** `gait-multimodal/reports/Milestone9_Input_Audit.md`, `m9_input_audit.json` and `m9_kuopio_input_inventory.csv`.

The current audit does not ingest/approve an evidence manifest. A manifest's mere existence is not verification. No raw-data trial is currently approved for independent angle ablation.

### Local dataset investigation and future qualification protocol

Use the downloaded Kuopio archive on this machine before seeking a new dataset. Fusion and evaluation will run locally; internet access is a fallback for missing provider acquisition/cropping/calibration documentation or narrowly identified missing files.

The deeper local probe found **72 optical calibration C3D files**, static/functional calibration names and candidate analog channels including `Electric Potential.StartStop` and `Electric Potential.EEGSync`. Those assets are useful leads, not verified camera/IMU synchronization or sensor-to-segment calibration. The filename search found no calibration/static-named IMU entries and no raw video in the archive. This does not rule out usable calibration segments within other recordings.

The historical 105-stream pilot found unequal clock/orientation lengths. The 3 November full audit resolved the extra row as proven all-zero padding and handled typed uint16 counter rollover. All 932 IMU trials passed the seven-sensor orientation/clock check after those repairs: 6,524 streams, 6,524 padding rows and 91 counter rollovers. This repairs input interpretation; it does not establish the cropped camera origin or anatomical limb axes.

A future strict evaluation would qualify paired input trials against three gates.

1. **Sample/time association:** establish which orientation row belongs to each timestamp and how the IMU and optical clocks relate. Inspect raw-IMU export metadata and recorded analog channels; preserve gaps and the actual recorded time vector.
2. **Camera timing:** recover the OpenPose stance clip's time origin from documented cropping/sync evidence or an independent identifiable event. The zero-start clip counter is not an acquisition timestamp. Do not select its offset by minimizing held-out optical angle error.
3. **Anatomical calibration:** qualify an independent optical knee definition from static/functional calibration, and separately establish the IMU sensor-to-segment rotations and common angle/rate convention. Optical SARA/SCoRE fields do not by themselves calibrate strapped IMUs. Deriving a rate from orientation is possible only after the orientation convention, calibration, units and timing are verified; it is not a raw-gyroscope validation.

Then assign explicit calibration/development/evaluation roles and freeze participant membership, parameters, invalid-trial handling and coverage rules. Run camera-only, IMU-only and fusion on the same reference sample intersection; keep the optical reference outside the fusion inputs and all evaluation-time tuning. Preserve individual-method coverage, participant summaries and failures.

Future qualification can use independently verified release documentation or a synchronized recording with an independent angle reference when hardware and participants are available.

Detailed outputs: [local dataset plan](gait-multimodal/reports/Milestone9_Local_Dataset_Plan.md) and `gait-multimodal/reports/m9_local_metadata_probe.json`. Reproduce with `python scripts/m9_local_metadata_probe.py` from the package root. This probe does not admit trials or change the public-data verification flags.

## Stage 2 implement the causal fusion core

- [x] Replace the kinematic fusion stub with a scalar complementary filter and a DataFrame adapter.
- [x] Require explicit calibration/synchronization evidence declarations at the adapter boundary.
- [x] Use only past camera observations; reject stale detections and preserve invalid frames.
- [x] Integrate a **joint angular rate in degrees/s**, not an arbitrary raw sensor-axis gyroscope channel.
- [x] Bound propagation during camera loss; invalidate on IMU gaps and recover from an available camera observation.
- [x] Return validity, effective alpha, observation age and operating mode for every output sample.

For sample interval dt, predict `p[n] = theta[n-1] + omega_joint[n] * dt`, then use `alpha = tau / (tau + dt)` and `theta[n] = alpha*p[n] + (1-alpha)*theta_camera[n]`. During a bounded camera gap alpha is 1. A missing absolute initial angle is not invented from angular rate.

Starting configuration in `configs/m9_fusion.yaml`: tau 0.5 s; camera maximum age 0.12 s; maximum IMU interval 0.10 s; maximum uncorrected coast 0.50 s. These are implementation defaults, not clinically validated or real-data-tuned settings. Public-data verification flags remain false.

**Files:** `src/gait/fusion/fusion.py`; `configs/m9_fusion.yaml`.

## Stage 3 verify software behavior

- [x] Test reconstruction of known motion, drift correction, causality, initialization, invalid rates, stale observations, bounded dropout and malformed inputs.
- [x] Add a deterministic synthetic camera-noise/IMU-drift example with camera occlusions; label every output synthetic.
- [x] Implement ablation metrics on the common valid intersection while reporting each method's separate coverage.
- [ ] Apply the same checks to verified public/own-recording inputs before any empirical accuracy claim.

**Files:** `tests/test_m9_fusion.py`, `src/gait/validation/fusion.py`, `scripts/m9_fusion_demo.py`.

## Stage 4 deferred independent evaluation and ablation

- [x] Build a runner that validates hashed pairing evidence, data content and the frozen participant split before admitting trials; no trial currently passes the strict evidence gate.
- [ ] Estimate calibration/parameters on development data only and freeze them before evaluation.
- [ ] Report camera-only, IMU-only and fused RMSE/MAE/bias on exactly the same reference samples; report coverage, participant summaries, dropout intervals and recovery behavior separately.
- [ ] Do not align each method independently to the held-out reference, remove large errors using the reference, or use fused-input Xsens as independent truth.
- [ ] Inspect waveform overlays and failures. Preserve the configuration and source/input hashes with the run.
- [ ] Record the improvement target as met or not met, together with supported conclusions and remaining hardware dependencies.

## Completion and transition

Milestone 9 closed on 14 November 2026 on the tested fusion implementation, audited local inputs, conditional experiment and published results. Strict admission remains at zero trials. Verified camera timing and anatomical calibration are still required for an independent accuracy claim.

**Milestone 5 is active.** Begin with the downloaded PhysioNet EMG recordings and matching force-plate trials. Milestone 7 follows, then Milestone 8. The Milestone 10 pilot is deferred.

## Reproduction

From `J:\sem7\IP\gait-multimodal`:

```powershell
$env:PYTHONPATH="src"
python scripts/m9_input_audit.py --config configs/m9_fusion.yaml
python scripts/m9_local_metadata_probe.py
python scripts/m9_fusion_demo.py
python -m pytest -q
```

Synthetic outputs: `reports/m9_synthetic_signals.csv`, `m9_synthetic_ablation.csv` and `m9_synthetic_run.json`. The reported synthetic RMSEs must never be presented as public-dataset or clinical results.

## Starting results recorded on 24 October 2026

- **83 project tests passed**, including **19 new fusion/ablation cases**.
- Local inventory: **932 IMU trials across 15 subjects**; **926** also have OpenPose frames and Vicon files. These are file-availability candidates, not accepted scientific evaluation trials.
- All 926 inspected clip counters start at zero. Their median nominal camera span is **1.15 s** under the current loader convention. A verified camera-clip-to-trial mapping and sensor-to-segment calibration remain open.
- **0 real-data angle trials were approved** under the strict evidence criteria.
- **Synthetic software example only:** common-sample RMSE is 4.992° camera-only, 10.195° IMU-only and 1.706° fused across 1,733 common samples. Available coverage is 86.65%, 100% and 92.50%, respectively. Those figures arise from simulated noise/drift/dropouts and do not quantify real sensor accuracy.

## Evaluation recorded on 3 November 2026

Conditional local-data evaluation: 157 trials from 7 evaluation participants; equal-participant mean trial RMSE 10.815° camera / 10.191° IMU / 9.927° fused. Timing and neutral-axis assumptions are unverified; paired improvement intervals span zero. Strict admission remains 0 trials.

- Full local input ledger: 932 trials, with zero padding and counter rollover explicitly checked. A frozen conditional protocol retained 245 candidates: 88 development trials from five participants and 157 evaluation trials from 7 different participants.
- Selected tau: 1.0 s on development participants only. Evaluation uses 15,346 common finite samples, participant-level bootstrap intervals, clock perturbations and controlled dropout replay.
- The nominal conditional point estimate favors fusion, but no consistent improvement is established: both paired confidence intervals include zero and clock sensitivity is substantial.
- **96 project tests passed**, including 13 new input/evaluation checks beyond the original 83.
- A [shareable Word report](gait-multimodal/reports/Milestone9_Camera_IMU_Fusion_Report.docx) and [maintained Markdown report](gait-multimodal/reports/Milestone9_Camera_IMU_Fusion_Report.md) document what/how/why, formulas, all result tables, code responsibilities, reproduction and the unmet acceptance criteria.
- The owner confirmed that only the local downloaded datasets are available. Do not fabricate calibration or a crop-time map. Future strict validation still needs provider evidence or a synchronized pilot with an independent angle reference.

Reproduce from the package root with `PYTHONPATH=src`:

```powershell
python scripts/m9_evaluate.py --mode prepare --workers 4
python scripts/m9_evaluate.py --mode evaluate
python scripts/m9_evaluate.py --mode strict
```

The conditional real-data results and the synthetic verification are available as separate outputs.
