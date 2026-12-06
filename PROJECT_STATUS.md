# Gait Multimodal project status

**Updated:** 2026-11-18  
**Release:** v1.0.1 audited local research and demonstration package  
**Completed milestones:** 0–9 and 11 (9 closed under its revised local-data scope)  
**Delivery state:** Local release assembled for GitHub publication by the project owner  
**Deferred:** Milestone 10 until hardware and participants are available.

This file is the current status reference. The original phase numbers in the broad project plan describe technical stages; milestone numbers below define our delivery order.

| Milestone | Work | Current status and evidence |
|---|---|---|
| 0 | Foundation | Completed: package scaffold, environment, dataset acquisition and six dataset loaders. Hardware capture remains in milestone 10. |
| 1 | Core gait engine | Completed: events, spatiotemporal parameters and kinematics; labelled walking-speed MAPE 4.6% across 116 trials. |
| 2 | MediaPipe validation | Completed on 11 Toronto participants: frontal joint angles fail; historical mean absolute subject-averaged frequency error 1.4% for the 8 subjects with detection at least 70% (1.92% when absolute errors are taken per side first). |
| 3 | Sagittal validation and four-estimator benchmark | Completed: post-fit Kuopio heel-strike MAE 14.3 ms, F1 0.649 across 754 finite scores or 0.599 including all 817 scored trials. The 3.0° knee ROM difference is between participant summaries. Toronto estimator comparison saved. |
| 4 | Depth to metric 3D validation | Completed: 14 participants, 115 eligible straight trials; mean measured errors 130.8 mm (posture) / 249.8 mm (gait), coverage 66.7% / 24.3%. Geometry checks pass; surface-versus-joint and calibration limitations remain. See [Milestone 4 report](gait-multimodal/reports/Milestone4_Depth_3D_Report.md). |
| 5 | sEMG pipeline | Completed on downloaded EMG. 167 paired trials from 58 participants yielded 15,120 strides. A separate healthy overground reference supported broad activation-phase interpretation. Exact treadmill timing remains conditional. [Milestone 5 report](gait-multimodal/reports/Milestone5_sEMG_Report.md) |
| 6 | IMU pipeline and camera–IMU agreement | Completed: force-plate validation, orientation and knee implementation checks, and camera–suit timing agreement. Side-view camera–IMU joint-angle comparison is deferred to milestone 10. |
| 7 | Stroke cohort | Completed. 138 able-bodied and 50 stroke participants, with 2,517 timing-valid strides. Mean knee ROM was 14.69° lower and absolute stance asymmetry was 5.03 percentage points higher in the full stroke cohort. [Milestone 7 report](gait-multimodal/reports/Milestone7_Stroke_Cohort_Report.md) |
| 8 | Machine learning | Completed. Leave-one-participant-out evaluation on 187 people. Forest 95.64% balanced accuracy and 0.9933 ROC AUC, speed alone 94.54% and 0.9634. The complete-EMG comparison did not establish added value. [Milestone 8 report](gait-multimodal/reports/Milestone8_Gait_Classification_Report.md) |
| 9 | Camera–IMU fusion and ablation | Closed under the revised local-data scope. Conditional local-data evaluation: 157 trials from 7 evaluation participants; equal-participant mean trial RMSE 10.815° camera / 10.191° IMU / 9.927° fused. Timing and neutral-axis assumptions are unverified; paired improvement intervals span zero. Strict admission remains 0 trials. |
| 10 | Own synchronized recording | Deferred. Hardware and participants are unavailable. The capture and independent fusion validation protocol is retained for future work. |
| 11 | Final deliverables | Audited locally. Final report, milestone evidence, working demo with independent failure recovery, fictional participant report and verified release handoff. [Final PDF](gait-multimodal/reports/Final_Gait_Multimodal_Report.pdf) · [Audit](gait-multimodal/reports/Milestone11_Adversarial_Audit.md) · [Live demo](LIVE_DEMO.md) |

## Interpretation of completed work

Milestone 3 measures post-fit agreement of supplied sagittal **OpenPose** keypoints against Vicon and force plates. Timing lag was fitted using the scored reference heel strikes. The Toronto four-estimator comparison concerns participant-level stride timing summaries from head-on clips.

Milestone 6 is complete within its delivered timing and implementation scope. Its knee comparison against the suit is an implementation check, not independent clinical validation. The unresolved side-view camera–IMU angle comparison remains a requirement for milestone 10. The Madgwick implementation has unit checks, but reported public-data results use supplied orientations rather than validating our filter on real raw IMU recordings.

## Work order

Milestone 11 completed the local release. Publishing follows once the owner chooses the GitHub repository and visibility. Milestone 10 remains deferred. On 14 November 2026 the owner closed Milestone 9 on the tested implementation, local-data audit, conditional ablation and reporting. Independently verified camera timing and sensor-to-segment calibration remain prerequisites for a future strict evaluation. Own recording (Milestone 10) is deferred because hardware and participants are unavailable.

The implementation stages, audit, defaults and closeout decision are in [Milestone9_Plan.md](Milestone9_Plan.md). Current audit: [Milestone 9 input suitability](gait-multimodal/reports/Milestone9_Input_Audit.md). The [new M9 report](gait-multimodal/reports/Milestone9_Camera_IMU_Fusion_Report.md) supersedes the historical sampled-input uncertainty: full input checks now repair proven zero padding and uint16 rollover. Conditional real-data ablation is reported separately from strict admission; verified camera timing and anatomical calibration remain unresolved.

Milestone 4 is completed on the documented eligible subset: 14 participants, 115 eligible straight trials; mean measured errors 130.8 mm (posture) / 249.8 mm (gait), coverage 66.7% / 24.3%. Geometry checks pass; surface-versus-joint and calibration limitations remain. It requires no new participant collection. A missing or ambiguous calibration or frame mapping must be reported before measured-depth accuracy can be claimed.

## Evidence and maintained documents

- [Final report PDF](gait-multimodal/reports/Final_Gait_Multimodal_Report.pdf), [release instructions](README.md) and [reproducibility guide](REPRODUCIBILITY.md).

- [Milestone 9 Word report](gait-multimodal/reports/Milestone9_Camera_IMU_Fusion_Report.docx) and [Markdown](gait-multimodal/reports/Milestone9_Camera_IMU_Fusion_Report.md). Independent validation remains pending.

- [Milestones 0, 1 and 2 shareable Word report](gait-multimodal/reports/Milestones_0_1_and_2_Report.docx) and [maintained Markdown](gait-multimodal/reports/Milestones_0_1_and_2_Report.md)
- [Report assembly index](gait-multimodal/reports/REPORT_INDEX.md)
- [Project README](gait-multimodal/README.md)
- [Current milestone report](milestones.html); the other three root HTML reports are synchronized copies.
- Refresh the HTML copies with `python scripts/sync_project_reports.py` from `gait-multimodal/` after editing the canonical report.
- [Milestone 3 report](gait-multimodal/reports/Milestone3_Report.md)
- [Milestone 6 report](gait-multimodal/reports/Milestone6_Camera_IMU_Report.docx)
- Saved milestone 3 and 6 CSVs in `gait-multimodal/reports/`.
- [Milestone 4 completed plan](Milestone4_Plan.md)
- [Milestone 4 validation report](gait-multimodal/reports/Milestone4_Depth_3D_Report.md)
- [Milestone 9 implementation and revised work order](Milestone9_Plan.md)
- [Milestone 9 input audit](gait-multimodal/reports/Milestone9_Input_Audit.md)

Historical dataset research, the milestone 3 coding brief, and the broad technical phases are retained as background. Their current-status notices defer to this milestone table.
