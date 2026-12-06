# Milestone 4 depth to metric 3D validation report

**Updated:** 2026-10-23  
**Status:** Validation completed on the documented eligible subset, with measurement limitations  
**Previously completed:** milestones 0, 1, 2, 3 and 6

## Outcome

The depth lifting implementation and archive reader are built. The reference-depth geometry checks pass, and actual PNG depth has been compared with the aligned Xsens skeleton. The measured residuals quantify the limitations of this public-data reconstruction; they are not evidence of clinical joint-centre accuracy. No empirical millimetre acceptance threshold had been agreed for this milestone.

Evaluated **14 participants, 115 straight trials and 230 camera/trial combinations**, at the available speeds **0.3, 0.5, 0.7 m/s**. Frame step: **1**. Both cameras are evaluated separately. Every selected processed row attempts all 23 joints with both nearest-pixel and 3×3 median depth. Missing/out-of-image points remain in the denominators.

## Input scope and exclusions

The input inventory contains 117 processed straight trials. There are 4 excluded camera/trial records. Complete trials with irreconcilable skeleton/sync rows or absent/provider-marked-invalid depth folders are excluded rather than repaired by guessing. All such cases are listed below. Missing joints within evaluated trials remain in coverage denominators.

| participant | trial | detail |
| --- | --- | --- |
| participant01 | participant01_straight_0.3_corridor1 | Input association error: Reference and sync row identifiers differ or repeat |
| participant08 | participant08_straight_0.3_corridor1 | No matching depth frames; released raw trial path is absent or vendor-marked invalid |

## Primary measured-depth results

The primary method is the 3×3 median of finite, positive depth samples. Errors are Euclidean distances in the aligned reference frame, in millimetres. Mean distance, RMSE and 95th percentile summarize valid points only; coverage includes all attempted points.

| camera | attempted | valid | coverage_pct | mean_error_mm | median_error_mm | rmse_mm | p95_error_mm |
| --- | --- | --- | --- | --- | --- | --- | --- |
| posture | 1772702 | 1182912 | 66.729 | 130.77 | 117.818 | 225.537 | 232.774 |
| gait | 1772702 | 429970 | 24.255 | 249.813 | 244.665 | 281.395 | 458.287 |

Participant averages below give every participant equal weight. RMSE here is the mean of participant RMSEs, not the pooled RMSE. Coverage remains limited by the camera's field of view and missing depth.

| camera | coverage_pct | mean_error_mm | rmse_mm |
| --- | --- | --- | --- |
| gait | 24.271 | 247.456 | 267.521 |
| posture | 66.508 | 131.205 | 214.949 |

![Per-joint measured error and coverage](figures/m4_joint_error_coverage.png)

## Geometry and calibration checks

- The maximum supplied-pixel projection residual is **0.500000 pixels**. The supplied integer pixels match the rounded projection on **100.000%** of finite projected points or more in every evaluated camera/trial record.
- The maximum exact projection/backprojection error is **3.511e-16 metres**. This is a numerical consistency test using reference depth, separate from the measured-depth results above.
- The saved skeleton's X/Y signs are flipped for optical projection. The supplied camera transform is applied in the direction used by the dataset exporter, despite its name. It is not assumed orthonormal; the full matrix inverse is used to reconstruct the aligned reference frame.
- Camera transforms have rotation-block determinant range **0.991703 to 1.040502** and orthogonality-residual norm range **0.129665 to 0.529232**. These are released calibration properties; no rigid fit was substituted.
- Depth images are 480×640 with integer millimetres; loaders convert once to metres. Intrinsics come from participant JSONs; no Orbbec placeholder calibration is used.

## Frame mapping and timing

There are **251 missing frame associations** and **5431 repeated depth-frame rows** across evaluated camera/trial records. The supplied exact filename IDs are used without shifting or reindexing. Repeated associations are retained, so the primary analysis weights supplied synchronized rows, not unique depth images.

Using available hardware stamps and the exporter convention Xsens sample/60, the largest absolute depth-to-Xsens timestamp residual is **62.125 ms**. The median across camera/trial records of the mean residual is **20.486 ms**. Supplied synchronization is preserved; no reference-dependent temporal correction is fitted. Timestamp residuals describe recorded alignment rather than independent verification of device-clock calibration.

## Nearest-pixel comparison

| camera | patch | coverage_pct | mean_error_mm | rmse_mm |
| --- | --- | --- | --- | --- |
| posture | 1 | 65.104 | 129.291 | 210.283 |
| posture | 3 | 66.729 | 130.77 | 225.537 |
| gait | 1 | 23.456 | 249.616 | 280.337 |
| gait | 3 | 24.255 | 249.813 | 281.395 |

The comparison below uses only the same joint/frame points that have valid estimates with both sampling methods. It prevents a coverage change from being mistaken for improved accuracy.

| camera | patch | common_valid | mean_error_mm | rmse_mm |
| --- | --- | --- | --- | --- |
| posture | 1 | 1154097 | 129.291 | 210.283 |
| posture | 3 | 1154097 | 129.296 | 210.139 |
| gait | 1 | 415801 | 249.616 | 280.337 |
| gait | 3 | 415801 | 249.675 | 280.382 |

## Visual inspection

The pilot is participant00, straight 0.3 m/s corridor1. The primary 3×3 rule was specified before cohort evaluation and compared with nearest sampling on the pilot. First, middle and last frames are inspected for each camera. These overlays use supplied reference-derived image pixels; they do not test a pose estimator.

![Pilot posture depth overlays](figures/m4_pilot_posture_overlay.png)

![Pilot gait depth overlays](figures/m4_pilot_gait_overlay.png)

The largest retained residual from each camera is shown below. Positive depth readings can still be background or sensor artifacts; the primary rule rejects only non-positive/non-finite samples. A depth-range or foreground mask would be a separate method requiring its own validation, rather than an adjustment chosen to improve these results.

![Largest retained residuals](figures/m4_largest_residual_overlay.png)

## Interpretation and limitations

1. Numerical projection and unit handling are consistent. The reference-depth round trip is not independent validation: 2D pixels were generated from the same Xsens skeleton.
2. A depth camera measures visible surfaces, while Xsens estimates anatomical joint centres. Surface offsets, occlusion, background samples and released calibration/synchronization errors all contribute to measured residuals. No outlier rejection based on reference distance is applied.
3. The fields of view differ substantially. Whole-body coverage percentages must not be interpreted as lower-limb coverage; consult the per-joint CSV and plot. Missing points are not interpolated or filled using the reference.
4. The released gait/posture transform is non-rigid. Reproducing it verifies the dataset's convention but does not independently certify its physical calibration.
5. These results do not establish sagittal MediaPipe performance, the Orbbec rig's accuracy, accurate metric step length from raw depth, clinical validity or a benefit from fusion.

## Reproduction and outputs

From the package root, with the project dependencies installed:

```powershell
$env:PYTHONPATH="src"
python -m pytest -q
python scripts/m4_depth_validate.py --pilot
python scripts/m4_build_report.py --workers 4
# Rebuild summaries, figures and this report without re-decoding depth PNGs:
python scripts/m4_build_report.py --from-results
```

Calibration and frame audit: [m4_data_audit.md](m4_data_audit.md). The manifest, geometry checks, per-point Parquet, per-trial/joint/participant summaries, pooled summaries, matched-method comparison and `m4_run.json` are saved alongside this report. The run manifest records configuration, source hashes, timing and any exclusions. Participant shards and logs are retained in `m4_shards/` for inspection; no raw archive is extracted.

## Following work

Milestone 9 is the next planned implementation stage after this validation. Begin by auditing paired camera/IMU angle calibration, synchronization and Vicon reference suitability. Milestone 4's measured residuals must not be hidden or treated as proof of sufficient absolute position accuracy. Sagittal MediaPipe and side-view camera–IMU angle validation remain requirements for our own recording in milestone 10. Milestones 5, 7 and 8 remain parked.
