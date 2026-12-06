# Milestone 9 local-first dataset investigation

**Update 3 November 2026:** The [full M9 report](Milestone9_Camera_IMU_Fusion_Report.md) supersedes the sampled timestamp-length uncertainty below. Zero padding and uint16 rollover were resolved across the full local IMU cohort; conditional real-data results are now available. Verified clip-origin and anatomical-calibration evidence remain missing. The following 24 October investigation is retained as a dated record.

**Closeout on 14 November 2026:** Milestone 9 closed under the revised local-data scope. The original strict evaluation remains deferred, along with the Milestone 10 pilot.

## What was inspected locally

The existing Kuopio archive contains 115,974 entries. Its directory was inspected without extracting or redownloading the archive. Actual IMU and walking C3D content was inspected for one trial per available subject (15 subjects, 105 sensor streams). This sampling does not certify every trial. Details and source hashes are in `m9_local_metadata_probe.json`.

## New evidence

- **72 optical calibration C3D files** are present, including static, SARA and SCoRE-labelled captures. The walking C3D processing parameters also retain optical segment/axis information. These support investigation of an independent optical knee reference; they are not automatically IMU sensor-to-segment calibration.
- **0 calibration/static-named IMU archive entries** and **0 raw-video entries** were found by the stated filename search. This does not prove that usable calibration cannot be recovered from other recording segments.
- Walking C3Ds expose candidate analog channels such as `Electric Potential.StartStop` and `Electric Potential.EEGSync`. Channel ranges are recorded per pilot. A label or pulse alone does not identify the camera clip's first frame or establish which IMU sample corresponds to it.
- **105/105 pilot IMU streams have unequal clock and quaternion row counts.** For subject 01 `l_comf_01`, the first sensor has 971 timestamps and 972 orientation rows; the optical trial has 973 frames. Dropping or appending a sample without evidence would introduce an unknown alignment convention.
- OpenPose stance clips restart their frame counters at zero, as established in the preceding 926-clip inventory. The supplied MATLAB reader extracts keypoints but does not supply a clip-to-trial time-origin map.

## Original local data qualification plan

1. Qualify a small local knee-flexion pilot, starting with Kuopio subject 01. Parse optical static/functional calibration, analog channels and raw-IMU metadata. Establish the timestamp/orientation row convention before deriving angular rates from sensor orientations.
2. Recover the camera clip origin from documented acquisition/cropping metadata or a uniquely identifiable independent sync event. Do not use the evaluated optical angle to select a per-trial lag, phase, sign or scale.
3. Calibrate sensor-to-segment rotation using a separately designated static/functional calibration recording. Development-only axis estimation is an alternative only when its transfer to the evaluation recordings and sensor remounting assumptions are documented. Optical calibration labels alone are insufficient.
4. Freeze an explicit participant split after eligibility is known, preserving separate calibration, development and evaluation roles. Do not use held-out optical angles for tuning, exclusions or synchronization.
5. Produce camera-only, IMU-only and fused knee angles, evaluate identical valid reference samples, and report separate coverage and dropout recovery. Keep the optical reference independent of fusion inputs.
6. If steps 1-3 cannot be supported by the released local files, consult the provider's acquisition documentation online for the missing mapping/calibration evidence. New data are a fallback, not the default. If the evidence is not released, collect the minimum synchronized local pilot under Milestone 10 as a dependency, with an independent angle reference.

## Original strict validation gate

Deliver a validated input adapter/evidence manifest, frozen configuration and participant split, real-data signals and ablation tables, uncertainty/failure analysis, reproducible scripts and a shareable Milestone 9 report. Record whether fusion beats both baselines; a negative empirical result is reportable, while synthetic improvement is not real-data validation. **0 trials are admitted by this probe.**

See the [current project status](../../PROJECT_STATUS.md) for the active milestone and recording status.

Run from the package root with `PYTHONPATH=src`: `python scripts/m9_local_metadata_probe.py`.
