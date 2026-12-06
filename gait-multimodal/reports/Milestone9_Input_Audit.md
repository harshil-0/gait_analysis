# Milestone 9 input suitability audit

Milestone 9 closed on 14 November 2026 under the revised local-data scope. The [final report](Milestone9_Camera_IMU_Fusion_Report.md) records the conditional real-data results and the deferred strict validation. This audit inventories local inputs without deriving camera–reference alignment or sensor calibration from evaluation truth.

This is a file-availability inventory, not the accepted Milestone 3 subset or an approval of trial/reference quality. Participant invalid-trial metadata, missing markers and per-trial timestamp/calibration validity still require qualification before admission.

## Kuopio local evidence

- 932 IMU trial files across 15 subjects.
- 926 candidates also have OpenPose frames and a Vicon C3D file.
- 926 of those camera clips begin at counter zero; median nominal span 1.150 s at the loader's 100 Hz convention.
- 0 inspected first-frame JSONs expose a recognized absolute-time field.
- One MAT per subject was inspected. The actual sensor fields and timestamp diagnostics are saved in `m9_input_audit.json`; this sampling does not validate every trial's clock or calibration.
- Pairing evidence manifest exists: **False**. No evidence entries have been verified or ingested by this inventory. **0 trials are currently approved for independent angle-fusion evaluation.** This is an evidence gate, not proof that the dataset could never support the experiment.

The released readme specifies sensor orientation and sensor locations. The inspected pilot MAT fields do not explicitly supply the limb-axis calibration required by our angle definition. Existing Milestone 6 segment-axis defaults must not be applied to strapped sensor quaternions as if that calibration were known. Camera contact alignment from Milestone 3 also does not independently establish a unique full-waveform camera-to-trial clock mapping.

## Other available datasets

| Dataset | Use and limitation for Milestone 9 |
|---|---|
| Toronto | Camera and Xsens timing streams exist. Current camera evidence is head-on; Xsens cannot simultaneously be the fused IMU input and its independent reference. |
| Multi-gait-posture | Measured depth and Xsens association were audited in M4. Supplied 2D joint pixels are projected from Xsens; reusing those pixels and the same skeleton as independent pose truth would be circular. |
| PhysioNet multimodal gait | Supports IMU/force-plate timing and implementation checks; the current local data path does not provide an independent camera-angle stream. |

## Required evidence before real-data ablation

1. Document a camera-clip-to-trial time mapping from an independent synchronization/calibration source, preserving gaps and actual timestamps.
2. Document sensor-to-segment axes, common joint, plane, sign, angular units and zero. Fit any necessary calibration on development/calibration data only.
3. Identify an independent reference and freeze participant-level development/evaluation membership. Do not fit per-trial offsets, signs or gain to held-out reference angles.
4. Compare camera-only, IMU-only and fused errors on the same finite sample intersection, and report each method's available coverage separately.
5. If this cannot be established from public data, run the required Milestone 10 pilot as a dependency before claiming Milestone 9's empirical result. Unit tests and a synthetic demo cannot close that evidence gap.

## Reproduction and outputs

Run `python scripts/m9_input_audit.py --config configs/m9_fusion.yaml` from the package root. Inventory: `reports/m9_kuopio_input_inventory.csv`. Pilot metadata, blockers and source hashes: `reports/m9_input_audit.json`.
