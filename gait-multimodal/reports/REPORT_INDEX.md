# Milestone report assembly index

Updated 18 November 2026 for v1.0.1. The individual reports retain historical methods, denominators and study figures. Use the [adversarial audit](Milestone11_Adversarial_Audit.md) for current interpretations and reproduction checks across every milestone, including the deferred recording work. See the [live demo guide](../../LIVE_DEMO.md) for execution and recovery.

| Chapters | Shareable report | Markdown source |
|---|---|---|
| 11: final project | [Final Word report](Final_Gait_Multimodal_Report.docx) · [PDF](Final_Gait_Multimodal_Report.pdf) | [Final Markdown](Final_Gait_Multimodal_Report.md) · [Reproducibility guide](../../REPRODUCIBILITY.md) |
| 0: foundation; 1: gait engine; 2: camera baseline | [Word](Milestones_0_1_and_2_Report.docx) · [PDF](Milestones_0_1_and_2_Report.pdf) | [Report source](Milestones_0_1_and_2_Report.md) |
| 3: sagittal benchmark; 4: depth pipeline | [Word](Milestones_3_and_4_Report.docx) · [PDF](Milestones_3_and_4_Report.pdf) | [Report source](Milestones_3_and_4_Report.md) |
| 5: surface EMG | Available in Markdown | [Report and figures](Milestone5_sEMG_Report.md) |
| 6: camera and inertial analysis | [Word](Milestone6_Camera_IMU_Report.docx) · [PDF](Milestone6_Camera_IMU_Report.pdf) | Milestone notes and original results |
| 7: healthy and post-stroke gait | [Word](Milestone7_Stroke_Cohort_Report.docx) · [PDF](Milestone7_Stroke_Cohort_Report.pdf) | [Report and figures](Milestone7_Stroke_Cohort_Report.md) |
| 8: gait classification | [Word](Milestone8_Gait_Classification_Report.docx) · [PDF](Milestone8_Gait_Classification_Report.pdf) | [Report and figures](Milestone8_Gait_Classification_Report.md), [XGBoost and neural network comparison](Milestone8_Model_Comparison.md) |
| 9: fusion closed under the revised local-data scope | [Word](Milestone9_Camera_IMU_Fusion_Report.docx) · [PDF](Milestone9_Camera_IMU_Fusion_Report.pdf) | [Report source](Milestone9_Camera_IMU_Fusion_Report.md), [closeout](../../Milestone9_Plan.md). Strict validation is deferred |

## Assembly rules

1. Give each milestone a chapter, preserving its problem, data, actual implemented method, settings, results, file guide and limitations.
2. Consolidate project motivation and dataset overview once. Preserve modality/reference provenance within every result chapter.
3. Renumber figures, tables and equations globally. Existing report numbers are local; do not concatenate them as global references without adjustment.
4. Keep result denominators, units, exclusions, participant grouping, alignment and averaging definitions. M1 prescribed-speed consistency, M2 camera/reference waveform comparison and M9 conditional fusion ablation answer different questions.
5. Consolidate glossary, references and reproduction instructions. Preserve model/version hashes and result manifests with the final release.
6. Use the current project status for the final roadmap; older reports may describe the roadmap at their writing date.
7. Label synthetic filter verification separately from real-data validation. Include the Milestone 8 internal classification results with their speed and EMG sensitivity checks.

## M0-M2 evidence bundle

- `m1_speed_validation.csv`: 116 accepted straight trials, reproduced with the historical method.
- `m1_trial_ledger.csv`: all 117 straight candidates, including one nonfinite-speed exclusion.
- `m1_speed_groups.csv`: descriptive results by prescribed speed.
- `step2_mediapipe_validation.csv`: retained 11-subject camera comparison, four-decimal saved values.
- `m012_report_evidence.json`: report summary values, inventory scope and source/table SHA-256 hashes.
- `figures/m012_speed_validation.png` and `figures/m012_angle_rmse.png`: figures generated from those tables.

Regeneration entry points: `scripts/m012_report_evidence.py`, `scripts/m012_report_figures.py` and `scripts/build_milestones_0_1_2_report.py`. The last two use the bundled document runtime. Re-render and visually inspect the Word report after content or layout changes.
