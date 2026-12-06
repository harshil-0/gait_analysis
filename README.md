# Gait Multimodal

Audited research release **v1.0.1** · 18 November 2026

Gait Multimodal is a Python research project for walking analysis. It brings together camera keypoints, calibrated depth, inertial motion, laboratory reference events, and surface EMG across six public data families. The release includes the algorithms, test suite, milestone reports, and evidence needed to explain the results to a mentor.

## Final submission

- [Final project report PDF](gait-multimodal/reports/Final_Gait_Multimodal_Report.pdf) is the presentation copy.
- [Editable Word report](gait-multimodal/reports/Final_Gait_Multimodal_Report.docx) and [Markdown report](gait-multimodal/reports/Final_Gait_Multimodal_Report.md) use the same research narrative.
- [Detailed reports and evidence](gait-multimodal/reports/REPORT_INDEX.md) links the milestone reports and study outputs. Saved figures and CSVs are under [reports](gait-multimodal/reports/).
- [Reproducibility guide](REPRODUCIBILITY.md) covers the demo, dependency setup, and rerunning studies that need the provider data. [Dataset and software attribution](THIRD_PARTY_NOTICES.md) records source terms and citations.
- [Project status](PROJECT_STATUS.md) records completed scope and deferred validation.
- [Adversarial audit](gait-multimodal/reports/Milestone11_Adversarial_Audit.md) records milestone verdicts, reproduction checks and publication limits.

## Run the demo

Follow the [live demonstration guide](LIVE_DEMO.md) for the meeting walkthrough, failure rehearsal, and offline setup. From the repository root on Windows PowerShell, use 64-bit Python 3.10:

```powershell
cd gait-multimodal
py -3.10 -m venv .venv
.\.venv\Scripts\python -m pip install --isolated -r requirements-demo.txt
.\.venv\Scripts\python -m pip install --isolated -e .
.\.venv\Scripts\python -m streamlit run apps/dashboard/app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

The dashboard runs synthetic knee-angle fusion and separately scores fictional gait features with the saved research forest. It shows recorded research evidence and exports a standalone fictional participant report. Missing or invalid inputs withhold the affected result. Real sensor capture and a sensor-to-classifier pipeline remain unavailable.

Open the [example participant report](gait-multimodal/reports/m11_example_participant.html) for a preview of the generated HTML.

For a command-line demonstration, run this from the same directory:

```powershell
.\.venv\Scripts\python scripts/run_pipeline.py --mode all --out-dir demo-output
```

To run the tests, install the test dependencies and invoke pytest from `gait-multimodal/`.

```powershell
.\.venv\Scripts\python -m pip install -r requirements-test.txt
.\.venv\Scripts\python -m pytest -q
```

## Project outcome

- Gait-engine speed error was **4.62%** across 116 trials using supplied skeletons and prescribed-speed labels.
- The sagittal OpenPose benchmark measured **14.32 ms** after fitting lag to the force-plate reference. Mean heel-strike F1 was **0.649** for the 754 finite trials and **0.599** when including 63 zero-true-positive trials.
- In the laboratory cohort, the random forest reached **95.64% balanced accuracy** for 187 held-out participants. Walking speed alone reached **94.54%**.
- Conditional Kuopio fusion reached **9.927°** knee-angle RMSE. Both paired improvement intervals included zero, and strict independently qualified evaluation had zero eligible trials.

Milestone 10 awaits synchronized acquisition hardware and participants. A shared clock, measured sensor-to-segment calibration and an independent joint-angle reference are needed to validate real camera–IMU fusion. Clinical performance of the classifier and performance on camera or IMU features remain unverified.

## Upload to GitHub

Use the prepared release tree as the repository root. It is a local handoff. The project data catalogue and attribution files identify the provider downloads. Raw recordings and large regenerable outputs stay in local data folders. Before publishing, choose repository visibility and a project license and review the participant-level derived tables for your intended audience. Commit and push from the verified release tree. [GitHub instructions for adding local code](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github)
