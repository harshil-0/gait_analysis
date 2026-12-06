# Live demonstration guide

The audited research release runs on a laptop without the six public datasets or any sensor hardware. During the meeting, the filter runs on generated knee motion, the classifier scores a separate fictional participant, and the evidence dashboard displays saved study results.

## Set up once

Extract the GitHub handoff ZIP. From its repository root, run these Windows PowerShell commands. Use 64-bit Python 3.10 and internet access for the initial dependency install.

```powershell
cd gait-multimodal
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --isolated -r requirements-demo.txt
.\.venv\Scripts\python.exe -m pip install --isolated -e .
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m streamlit run apps/dashboard/app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

Open `http://127.0.0.1:8501` if Streamlit leaves the browser closed. Reuse the environment on meeting day. From the repository root, you can also open the [final report PDF](gait-multimodal/reports/Final_Gait_Multimodal_Report.pdf) and the [saved fictional participant report](gait-multimodal/reports/m11_example_participant.html) before the meeting.

## Six minute walkthrough

| Time | Show | What to say |
|---|---|---|
| 0:00–0:45 | Final PDF executive summary | We built a runnable gait research prototype. The measurements come from distinct published datasets with different reference systems. |
| 0:45–2:15 | Fusion demo | Use the default sliders (0.8 s camera dropout and 0.5 s time constant). Fused RMSE is 1.209° on 1,120 common synthetic samples, displayed as 1.21°. The shaded dropout starts at 4 s. Show the brief coast, gap and recovery. |
| 2:15–3:15 | Classifier demo | Select **Faster walking** to show a stroke-cohort score of about 0.006, then choose **Download fictional participant report**. The feature values are entered separately and the score is uncalibrated. |
| 3:15–4:15 | Deliberate classifier failure | Open **Edit the gait measurements**. Set **Walking speed (m/s)** to `0.00`, then press Enter. Show that there is no score or new report, then choose **Restore preset values**. |
| 4:15–5:15 | PDF fusion and classification chapters | On conditional Kuopio data, fusion averaged 9.927° RMSE and both improvement intervals included zero. The strict gate admitted zero trials. On the laboratory cohort, speed alone already achieved 94.54% balanced accuracy. |
| 5:15–6:00 | PDF fallback and future validation chapters | Explain how a missing or stale input produces missing output, then describe the next research dependency. The pilot needs synchronized recording, sensor-to-segment calibration and an independent optical reference. |

## Rehearse without the dashboard

From `gait-multimodal/`, give each CLI run a separate new directory. `--mode all` runs both lanes. `--mode fusion` or `--mode classifier` runs one lane.

```powershell
.\.venv\Scripts\python.exe scripts/run_pipeline.py --mode all --out-dir demo-rehearsal
Get-Content demo-rehearsal/demo_status.json
Import-Csv demo-rehearsal/simulated_fusion_signals.csv | Group-Object mode | Select-Object Name, Count
.\.venv\Scripts\python.exe scripts/run_pipeline.py --mode fusion --out-dir demo-fusion-only
.\.venv\Scripts\python.exe scripts/run_pipeline.py --mode classifier --out-dir demo-classifier-only
```

The status file records `completed`, `unavailable` or `skipped` for each lane. A partial failure returns a nonzero exit status and retains outputs for the lane that completed. Open the HTML file named in the status JSON for the participant example. For terminal failure rehearsal, use a spare extraction and temporarily rename its `m8_research_models.joblib`. Check that `--mode all` still generates the fusion outputs and records classification as unavailable with a reason. Restore the model in the spare copy after rehearsal.

## Recover during a meeting

| Problem | Fallback |
|---|---|
| Streamlit cannot use port 8501 | Add `--server.port 8502` to the launch command or run the CLI. |
| One demo lane is unavailable | Run the healthy lane with `--mode`, read its status file, and show the archived evidence for the other lane. |
| Classifier refuses a profile | Inspect the feature error. Use a built-in fictional preset to exercise the released model. The per-feature gates cover only the marginal training ranges. |
| Model is missing, changed or incompatible | Keep the score unavailable. Run fusion and open the archived example for the classifier discussion. |
| Python, browser or internet setup fails | Use the PDF and saved HTML on the meeting laptop. If HTML is unavailable, use the PDF's recorded figures and participant example description. Label all of these outputs as archived. |

In the default fusion configuration, held camera data expire after 0.12 seconds and the filter then coasts for at most 0.50 seconds from the last accepted correction. Because a held observation may correct more than once, the total since the last unique camera observation can approach 0.62 seconds. After timeout the fused estimate is missing, and a valid camera observation resets it.

The full evidence catalogue lists the tables behind the figures and the commands for rechecking them. [Report index](gait-multimodal/reports/REPORT_INDEX.md) · [Reproducibility guide](REPRODUCIBILITY.md)
