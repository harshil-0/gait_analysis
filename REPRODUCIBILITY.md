# Reproduce the gait project

The package supports a demonstration with synthetic inputs and an evidence review using the included research results. The [combined report](gait-multimodal/reports/Final_Gait_Multimodal_Report.pdf) explains the methods, findings and limits. The [report index](gait-multimodal/reports/REPORT_INDEX.md) links to the milestone reports and evidence.

## Run the demonstration

From the extracted release root, use the quick-start commands in the [README](README.md) and the rehearsal and fallback steps in the [live demonstration guide](LIVE_DEMO.md). Install dependencies on an internet-connected machine. The installed demo and automated tests can run without downloads of gait datasets or pose weights. The dashboard runs the fusion procedure on a generated angle trace and uses the Milestone 8 research refit on fictional gait features when the shipped model is available. Study results shown in the dashboard come from saved tables and are labelled by evaluation scope. The original Milestone 8 run manifest records the SHA-256 of the project-generated scikit-learn refit.

From `gait-multimodal/`, install the test dependencies in the demo environment and run the suite.

```powershell
python -m pip install -r requirements-test.txt
python -m pip check
python -m pytest -q
```

The verified environment is Windows x64 with Python 3.10.11. The demo and test requirements pin direct dependencies, including the scikit-learn version used to serialize the model. Pip resolves platform and transitive dependencies at install time. The shipped tables, figures, and model are the evidence snapshot for v1.0.1.

## Reproduce the research

Use the `gait-multimodal/` directory as the working directory for the commands below. Place the original releases in the paths described in [DATASETS.md](gait-multimodal/data/DATASETS.md) and follow the related milestone report for preparation and configuration. Install research dependencies in a separate environment. Camera evaluations may also require the MediaPipe pose weights, which its wrapper downloads when needed. Install `ezc3d` for the Kuopio C3D inputs and use the original scikit-learn version for the Milestone 8 refit and comparison.

```powershell
python -m pip install -r requirements.txt
python -m pip install -e .
python -m pip install ezc3d==1.7.2 scikit-learn==1.7.2
```

| Milestone | Inputs | Main command(s) |
|---|---|---|
| 0 | Published input inventory | Read the foundation report and [dataset index](gait-multimodal/data/DATASETS.md). |
| 1 | Extracted Multi-gait-posture processed skeletons | `python scripts/step1_validate.py` |
| 2 | Toronto video and Xsens coordinates | `python scripts/step2_run_mediapipe.py --all`, then `python scripts/step2_validate.py`. The MediaPipe cache is under `data/interim/mediapipe`. |
| 3 | Kuopio keypoints and Vicon plus the Toronto pose files and MediaPipe cache | `python scripts/m3_kuopio_sagittal.py` and `python scripts/m3_toronto_pose_benchmark.py`. The Kuopio evaluator uses the released Milestone 6 force-event table. To regenerate that dependency first, use `python scripts/m6_kuopio_imu_vs_plate.py`. |
| 4 | Multi-gait-posture depth PNG archives, calibration, 2D/3D coordinates and frame indices | `python scripts/m4_depth_validate.py --config configs/m4_depth_validation.yaml`. Add `--pilot` for the documented qualification subset. The full run regenerates the point-level Parquet file. |
| 5 | PhysioNet EMG and force plates plus the healthy overground MAT export | `python scripts/m5_evaluate.py` and `python scripts/m5_reference.py` |
| 6 | PhysioNet IMU and force plates, Kuopio inertial/mocap files, and Toronto reference/pose data | Extract each Kuopio measurement archive with `python scripts/m6_extract_kuopio.py <archive.zip>`. Run `python scripts/m6_imu_vs_forceplate.py`, `python scripts/m6_kuopio_imu_vs_plate.py`, `python scripts/m6_imu_knee_check.py` and `python scripts/m6_toronto_camera_imu.py`. |
| 7 | The original able-bodied and stroke MAT files and companion workbooks | `python scripts/m7_evaluate.py`. This regenerates the local participant metadata table as well as the released feature tables. |
| 8 | The bundled Milestone 7 feature table | `python scripts/m8_evaluate.py` |
| 8 comparison | The bundled Milestone 7 feature table and original Milestone 8 predictions and manifest | `python -m pip install scikit-learn==1.7.2 xgboost==3.2.0`, then `python scripts/m8_model_comparison.py`. The comparison checks the original input hashes before scoring. |
| 9 conditional | Kuopio keypoints, orientations and optical/force-plate files | Use the local setup described in the [Milestone 9 report](gait-multimodal/reports/Milestone9_Camera_IMU_Fusion_Report.md). Run `python scripts/m9_evaluate.py --mode prepare`, then `python scripts/m9_evaluate.py --mode evaluate`. `--mode strict` checks the verified-evidence requirements and accepts zero trials with the available evidence. |
| 9 synthetic | Generated signals | `python scripts/m9_fusion_demo.py` |

Use a separate extracted copy when regenerating research outputs. Several historical scripts write into `reports/` by default. Original run tables and manifests record the inputs, model settings or source hashes used for the reported results. Reruns can differ when data preparation, platform, or dependency versions change. The clean-install demo check exercises the supplied outputs, model, and generated fixtures. Full source-data re-execution requires the original datasets and research dependencies.

Milestone 10 remains deferred because local recruitment and hardware acquisition are pending. Strict independent fusion validation would require documented timing and sensor-to-segment calibration and a suitable reference-angle protocol.

## Rebuild the combined report

The release includes the source Markdown, editable Word document, figures and final PDF. The Word builder requires `python-docx`, `lxml` and Pillow. Its native equations use `MML2OMML.XSL` from the installed Microsoft Office 16 directory. From `gait-multimodal/`, run `python scripts/build_final_report.py --qa-dir <scratch-directory>`, then export the resulting DOCX to PDF in Word. The edited Markdown and included PDF remain available for readers without Office.

## Package and verify

Run from the project root.

```powershell
python gait-multimodal/scripts/build_release.py
python gait-multimodal/scripts/build_release.py --verify release/gait-multimodal-github.zip
Get-FileHash -Algorithm SHA256 release/gait-multimodal-github.zip
```

The v1.0.1 ZIP contains the stageable repository tree and `RELEASE_MANIFEST.json` with the handoff revision and each file's role, size and SHA-256 checksum. The verifier checks the archive layout, required deliverables, matching manifest membership and byte integrity. For provenance, compare the full ZIP SHA-256 against the value supplied independently by the project owner. Load the serialized model only from a trusted project copy. The package includes derived participant and trial evidence, with source recordings and videos, external pretrained weights, the local participant metadata export and large intermediate artifacts kept in the research workspace. [Dataset and software attribution](THIRD_PARTY_NOTICES.md)

For a mentor handoff, upload the verified ZIP through the approved channel or use the contents of the extracted `gait-multimodal-release/` directory as the root of a private GitHub repository and invite the intended reviewers. This local handoff includes no remote publishing step. Review source terms, derived participant-level evidence and the project's licensing decision before switching to public visibility. [GitHub import instructions](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github)
