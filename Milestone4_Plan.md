# Milestone 4 plan for depth to metric 3D validation

**Planned:** 2026-10-23  
**Status:** COMPLETED on the documented eligible subset — 2026-10-23

**Result:** 14 participants, 115 eligible straight trials; mean measured errors 130.8 mm (posture) / 249.8 mm (gait), coverage 66.7% / 24.3%. Geometry checks pass; surface-versus-joint and calibration limitations remain.

[Validation report](gait-multimodal/reports/Milestone4_Depth_3D_Report.md). Next: Milestone 9, starting with paired-angle calibration and synchronization checks.  
**Prerequisites completed:** milestones 0, 1, 2, 3 and 6  
**Active scope:** camera + IMU; milestones 5, 7 and 8 remain parked

## Goal and completion evidence

Validate the conversion of image coordinates and measured depth into metric 3D joint estimates, using the downloaded multi-gait-posture data. Report errors in millimetres against the supplied aligned Xsens skeleton, in the same camera coordinate frame and at explicitly matched times. This establishes the geometry needed by the future Orbbec capture path.

The implementation now provides vectorized back-projection, projection, validity-aware depth sampling and a MediaPipe adapter. The dataset loader reads calibration and raw depth directly from ZIP members and verifies row/frame associations. No full participant extraction is needed. The Orbbec camera YAML contains placeholder intrinsics and must not be used as this dataset's calibration.

## Data already available

All paths below are relative to `gait-multimodal/` unless stated otherwise.

| Input | Location or meaning |
|---|---|
| Raw participant archives | `data/external/multi-gait-posture/raw_data/participant00.zip` through `participant13.zip` |
| Processed trials | `data/external/multi-gait-posture/processed_data/participantXX/.../` |
| Image landmarks | `aligned_skeleton_2d_posture.csv` and `aligned_skeleton_2d_gait.csv`; supplied projections in pixel units |
| Reference 3D | `aligned_skeleton_3d.csv`; metres relative to the posture camera |
| Frame associations | `synchronized_data_idx.csv`; depth posture, depth gait and Xsens indices |
| Raw depth | Archive folders `posture_depth_registered` and `gait_depth_registered`; uint16 depth in millimetres, filenames containing index and timestamp |
| Calibration | Participant `camera_intrinsics` and `*_extrinsic_calibration.json`; verify actual archive names and transform direction |
| Dataset method | Local `raw_data_description.txt`, `processed_data_description.txt`, and `code/scripts/preprocess_data.py` / `utils.py` |

The dataset code supplies nominal 640×480 intrinsics for both cameras. Inspect participant calibration first and record the source used. Confirm whether registered depth and projected pixels share the same image grid and distortion convention. Avoid resizing; if required, document and apply the corresponding intrinsic scaling.

## Work packages and order

### 4A Inspect archives and establish the data contract

- [x] List one participant ZIP without extracting all participants. Start with participant00, provided it has a usable straight trial and calibration; otherwise record why another participant was chosen.
- [x] Read calibration and the pilot trial directly from the ZIP, then stream the cohort; leave downloaded archives unchanged and avoid full extraction.
- [x] Record depth shape and dtype, depth units, zero/invalid encodings, camera intrinsics, extrinsic convention, joint ordering and image-coordinate convention.
- [x] Verify whether indices are zero- or one-based and map each processed row through `synchronized_data_idx.csv` to its actual depth frame. Record missing and duplicate associations and timestamp residuals where timestamps exist.
- [x] Begin with the posture camera because the aligned reference is already in its frame. Add the gait camera only after verifying the gait-to-posture transform from metadata and dataset preprocessing code.

**Output:** `reports/m4_data_audit.md` and an input manifest containing participant, trial, camera, calibration source, coordinate frame, units, frame mapping and exclusions. If calibration or associations cannot be verified, complete the audit and report the blocker rather than silently guessing.

### 4B Implement depth sampling and camera geometry

- [x] Extend `src/gait/io/multi_gait_posture.py` to read audited calibration, selected depth frames and explicit frame associations.
- [x] Finish `src/gait/pose/depth_lift.py` with a reusable point-list interface; keep an adapter for MediaPipe's 33 landmarks rather than hard-coding that count into the dataset path.
- [x] Convert millimetres to metres once at the loader boundary. Reject non-finite or non-positive depth and out-of-image pixels. Never clamp an out-of-image joint onto the image edge.
- [x] Compare nearest-pixel sampling with a clipped 3×3 median patch that ignores invalid depth. Freeze the primary sampling rule after the pilot and record per-point validity and the number of valid patch samples.
- [x] Use `X=(u-cx)Z/fx`, `Y=(v-cy)Z/fy`, `Z=depth_m` with the verified camera model. Apply the verified supplied affine transform before comparing gait-camera estimates with posture-frame reference coordinates.
- [x] Return missing estimates with a validity mask and reason, rather than replacing them with reference depth, zero, or unlabelled MediaPipe coordinates.

**Output:** reusable depth and geometry code, a milestone 4 configuration with calibration provenance, and meaningful tests for units, camera transforms, invalid depth, image boundaries and frame association.

### 4C Validate one trial with two separate experiments

**Geometry consistency check:** project reference 3D points into the camera, then back-project using their reference camera-axis depth. Check numerical agreement within floating-point and source rounding tolerance. This tests projection and transform consistency. It is not independent sensor validation because both sides derive from the same reference skeleton.

**Measured-depth comparison:** sample the actual PNG depth at the supplied 2D joint pixels, reconstruct 3D and compare with the aligned reference. Use fixed calibration and supplied synchronization, without fitting a pose or translation to the evaluation skeleton. If any fitted correction is investigated, label it separately and keep it outside the primary metric.

Inspect depth images with joint overlays and per-joint residuals for several frames. The depth camera measures the visible body surface while Xsens estimates internal joint centres. Occlusion, background pixels, clothing and anatomical offsets can create systematic residuals; these belong in the interpretation and must not be hidden as a geometry failure or removed using reference-dependent filtering.

**Output:** pilot point errors and visual QA, with a frozen primary sampling configuration and explicit inclusion rules before broader evaluation.

### 4D Expand validation and produce summaries

- [x] Evaluate every eligible straight trial for the pilot participant across available speeds, then expand to the other available participants using selective archive reads/extraction and bounded storage.
- [x] Keep gait and posture camera results separate; include the gait camera only when calibration and frame alignment pass the audit. Report the exact evaluated subset and reasons for every excluded trial.
- [x] Save per-point records: participant, trial, speed, camera, joint, processed row, depth frame ID, pixel location, sampled depth, estimate/reference XYZ, signed XYZ residuals, Euclidean error, validity and exclusion reason.
- [x] Report per-axis signed bias and RMSE plus mean, median, RMSE and 95th percentile of Euclidean error in millimetres. Include valid/attempted counts and coverage by joint, camera, trial and participant.
- [x] Distinguish pooled point summaries from participant-averaged summaries so long trials do not silently dominate the conclusion. Use participant resampling if confidence intervals are reported.
- [x] Generate joint error plots, coverage plots and example overlays. Freeze settings before extending beyond the pilot participant; any later change requires rerunning the evaluated set consistently.

### 4E Reproduce, report and close the milestone

- [x] Add a validation CLI with pilot and batch modes, explicit input/output paths, camera selection, and a configuration/manifest recorded alongside results.
- [x] Write a report explaining geometry checks, measured-depth errors, coverage, frame/calibration verification and surface-versus-joint-centre limitations.
- [x] Reproduce the outputs with one documented entry point, run the relevant geometry and loader tests plus existing gait-engine regression checks, and update status documents only after measured results exist.

## Delivered implementation files

| Path | Planned change |
|---|---|
| `src/gait/io/multi_gait_posture.py` | Raw depth, calibration and frame-index access |
| `src/gait/pose/depth_lift.py` | Validity-aware depth sampling and 3D reconstruction |
| `configs/m4_depth_validation.yaml` | Paths, audited calibration source, sampling and inclusion rules |
| `scripts/m4_depth_validate.py` | Geometry consistency, pilot and batch comparisons |
| `scripts/m4_make_figures.py` | Error, coverage and overlay figures |
| `scripts/m4_build_report.py` | Reproducible report entry point |
| `tests/test_m4_depth_lift.py` | Geometry, units, transforms and invalid-depth behavior |
| `tests/test_m4_depth_io.py` | Calibration parsing and exact frame associations |

These files are implemented. `src/gait/validation/depth.py` additionally supplies coverage-aware metric aggregation. The full test suite passes 64 tests. The cohort report documents the source-data exclusions and measured limitations.

## Delivered results

- `reports/m4_data_audit.md`
- `reports/m4_input_manifest.csv`
- `reports/m4_geometry_checks.csv`
- `reports/m4_depth_points.parquet`
- `reports/m4_depth_trial_summary.csv`
- `reports/m4_depth_joint_summary.csv`
- `reports/m4_depth_subject_summary.csv`
- `reports/figures/m4_*.png`
- `reports/Milestone4_Depth_3D_Report.md`

## Exit criteria

Milestone 4 is achieved when calibration, coordinate frames, unit conversion and frame associations are verified; geometry consistency tests pass; the real-depth comparison has been run on the documented eligible subset; error statistics in millimetres and coverage are saved; visual QA is complete; and the entire result is reproducible.

The implemented geometry checks pass, the documented eligible subset has been measured, and report figures have been visually inspected. No empirical millimetre threshold had been agreed. The current exit criterion is a transparent quantified validation, not a promised accuracy number. Report whether remaining error supports the intended use, and separate any proposed future acceptance threshold from observed results. A reference-depth round trip alone cannot complete this milestone.

## Following milestone

Proceed to **milestone 9 — camera–IMU fusion and ablation** after milestone 4. First audit whether paired camera/IMU angles, segment calibration and synchronization support a defensible comparison against Vicon. Milestones 3 and 6 provide baselines but do not resolve those paired-angle limitations. If public data cannot support that experiment, carry the missing validation into milestone 10 and document the dependency.

**Roadmap update — 2026-10-24:** Milestone 9 has started; see [Milestone9_Plan.md](Milestone9_Plan.md). After 9 is completed, unpark 5, 7 and 8 and implement them next, starting with 5. The planned order is **9 → 5 → 7 → 8 → 10 → 11**; a required own-recording pilot can run earlier as a dependency of independent Milestone 9 validation.
