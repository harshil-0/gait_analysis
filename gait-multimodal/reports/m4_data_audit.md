# Milestone 4 data audit

Run time in UTC: 2026-10-23T16:39:04.194077+00:00

Evaluated 115 trials from 14 participants; 4 camera/trial records excluded or failed. Cameras: posture, gait. Frame step: 1. Primary patch: 3×3; comparison: 1×1.

## Verified data conventions

- Raw 480×640 single-channel registered PNG depth contains integer millimetres. Zero denotes missing depth. Convert to metres once in `RawParticipant.read_depth()`; sampling rejects non-positive/non-finite depth.
- Participant intrinsic JSONs supply a 4×4 pinhole matrix per camera. The supplied pixels match projection on this registered depth grid. No undistortion or image resizing is applied; no separate distortion coefficients are supplied in those JSONs.
- The aligned skeleton uses a posture-camera-related frame. The dataset exporter flips X and Y signs before image projection. We reproduce this exactly with diag(-1,-1,1,1).
- Although named `CamGaitToPostureTransform`, the exporter applies that matrix to posture optical coordinates to obtain gait optical coordinates. We reproduce the application direction and use its full matrix inverse to return measured points to the aligned reference frame. It is not assumed to be a rigid rotation: determinant and orthogonality residuals are in the geometry CSV.
- Supplied 2D joint pixels are rounded projections of the same supplied Xsens reference. Projection/backprojection consistency and reference-depth quantization are therefore geometry checks, not independent sensor accuracy results.
- Sync CSV rows are paired with identical row identifiers in all skeleton CSVs. Sync depth values are exact filename frame IDs, including repeated IDs. We do not shift indices or pair by row position within a sorted ZIP.
- Xsens sync values are zero-based sample positions at 60 Hz in the exporter. Timestamp residuals are computed from the hardware sync stamp when supplied; no timing shift is fitted. Repeated frames remain in the supplied row-wise evaluation and are counted in the audit.
- Calibration JSONs are read directly from immutable ZIP members; no participant archives are expanded. ZIP reads verify member CRCs. Archive sizes/mtimes and input/calibration hashes are recorded in the input manifest.

## Measurement rules

All 23 supplied joints are attempted. Out-of-image pixels, invalid depth, missing frames and invalid references remain explicit rows with reasons. A nearest-pixel baseline is compared with the median of valid samples in a clipped 3×3 patch. A point outside the image is never clamped to the boundary. No depth is substituted from the reference, and no reference-dependent outlier rejection, alignment fit or accuracy threshold is used.

Primary statistics use actual measured PNG depth. Those depths represent visible body surfaces or other surfaces along the ray, whereas the Xsens reference represents internal joint centres. Occlusion, limited fields of view, clothing and backgrounds remain in the measured residuals. The registered images' distortion convention is established by the released projection/grid agreement, not an independent optical calibration experiment.

See `m4_input_manifest.csv` for per-trial inclusion and exclusions, `m4_geometry_checks.csv` for projection and timestamp checks, and `m4_run.json` for the recorded configuration and code hashes.

Across evaluated camera/trial records: maximum supplied-pixel projection residual 0.500000 px; maximum exact geometry round-trip error 3.511e-16 m; missing frame rows 251; repeated frame rows 5431.

## Exclusions

participant,trial,camera,status,detail
participant01,participant01_straight_0.3_corridor1,posture,excluded,Input association error: Reference and sync row identifiers differ or repeat
participant01,participant01_straight_0.3_corridor1,gait,excluded,Input association error: Reference and sync row identifiers differ or repeat
participant08,participant08_straight_0.3_corridor1,posture,excluded,No matching depth frames; released raw trial path is absent or vendor-marked invalid
participant08,participant08_straight_0.3_corridor1,gait,excluded,No matching depth frames; released raw trial path is absent or vendor-marked invalid
