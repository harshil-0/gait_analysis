# Gait Multimodal

**Audited research release v1.0.1** · Modular Python pipeline for multimodal human gait analysis across camera pose, calibrated depth, inertial motion (IMU), surface electromyography (sEMG), and clinical stroke classification.

---

## What This Project Actually Shows

This project extends the single-patient RGB-D gait system of **Chang et al. (2026)** (*Development of an RGB-depth camera-based gait analysis system: a single-case study of a patient with stroke*) by replacing the closed Azure Body Tracking SDK with open-source **MediaPipe**, adding **12-channel sEMG**, scaling from 1 patient to **six public datasets (188+ participants)**, implementing **causal camera–IMU sensor fusion**, and benchmarking **machine learning gait classification** with leave-one-subject-out (LOSO) cross-validation.

### What is verified vs. what is conditional

Because no single public dataset contains synchronized RGB-D video, IMUs, sEMG, and optical motion capture simultaneously, this release uses a **portfolio validation** strategy and an explicit **adversarial self-audit** ([Milestone11_Adversarial_Audit.md](gait-multimodal/reports/Milestone11_Adversarial_Audit.md)):

- **Verified offline algorithms & unit tests:** Core gait engine (Zeni event detection, spatiotemporal metrics, sagittal joint angles), pinhole depth back-projection geometry, sEMG cycle segmentation, complementary fusion filter with dropout/timeout handling, and LOSO ML models all pass unit and integration verification (`pytest`).
- **Validated on public laboratory datasets:** Walking speed estimation on supplied skeletons, sagittal pose timing agreement, healthy vs. post-stroke kinematic contrasts, and internal ML discrimination.
- **Conditional / audited limitations:** Frontal camera joint angles fail agreement (motivating side-view capture); depth sensors recover visible skin surfaces rather than internal joint centers; treadmill EMG lacks a verified hardware sync pulse; and **strict camera–IMU fusion validation admitted 0 real trials** because independent clip clock mapping and sensor-to-segment calibration are unavailable in public data.
- **Deferred (Milestone 10):** Live synchronized hardware capture (RGB-D + calibrated IMUs + shared sync event + optical reference) awaits hardware and participant availability.

---

## Results Summary (Milestones 0–11)

| Milestone | Scope & Dataset | Key Quantitative Result | Interpretation & Honest Limit |
|---|---|---|---|
| **M0 · Foundation** | 6 public dataset loaders | Common DataFrame skeleton & event schema across 6 data families | Offline readers only; live hardware adapters deferred to M10 |
| **M1 · Core Gait Engine** | Multi-Gait-Posture (14 subj, 116 trials) | Walking speed **MAPE 4.621%** (MAE `0.025 m/s`, *r* = `0.987`) | Evaluated on supplied Xsens skeletons against prescribed-speed labels (1/117 excluded for nonfinite speed) |
| **M2 · Frontal Camera** | Toronto Older Adults (11 subj) | Pose availability **75.01%**; stride frequency error **1.40%–1.92%** (8 subjects ≥70% detection) | Frontal joint angles failed (**16.74°–26.20° RMSE**), motivating side-view analysis |
| **M3 · Sagittal Pose & Benchmark** | Kuopio (817 records) & Toronto (11 subj) | Sagittal OpenPose heel-strike **MAE 14.32 ms**, **F1 0.649** (`0.599` zero-filled); Toronto stride MAPE: AlphaPose `0.94%`, Detectron `1.81%`, MediaPipe `3.50%`, OpenPose `5.65%` | Per-trial lag is fitted to reference events (post-fit agreement); knee ROM difference `3.001°` compares unmatched participant summaries |
| **M4 · Depth to 3D** | Multi-Gait-Posture (115 trials) | Geometry round-trip exact (`< 3.6 × 10⁻¹⁶ m`); measured error **130.77 mm** (posture, 66.73% coverage) and **249.81 mm** (gait, 24.26% coverage) | Sampled at Xsens-seeded 2D pixels; consumer depth measures surface points rather than internal joint centers |
| **M5 · Surface EMG** | PhysioNet Multimodal (58 subj, 167 trials) | **15,120 usable strides** across 12 bilateral muscles (~16.05 Hz MAV envelopes); overground healthy phase reference | Treadmill sync fields were zero; a `+100 ms` shift moves medial gastrocnemius peak from `36%` to `45%` of cycle |
| **M6 · IMU Events** | PhysioNet (38 subj, 113 trials), Kuopio, Toronto | PhysioNet heel-strike **MAE 45.33 ms** (recorded) / **19.74 ms** (aligned, **F1 0.868**); Kuopio stride error **2.88%**; Toronto camera–IMU stride gap `5.20%–6.21%` | Alignment improved heel strikes while toe-off MAE worsened (`48.04 → 57.09 ms`); knee checks used supplied orientations |
| **M7 · Stroke Cohort** | Stroke Full-Body (138 able-bodied, 50 stroke) | **2,517 valid strides**; stroke knee ROM **−14.69°** (`42.29°` vs `56.98°`), stance asymmetry **+5.03 pp** (`6.26%` vs `1.23%`) | In walking-speed overlap (111 AB vs 10 stroke), paretic ROM difference shrinks to `−2.61°` (CI crosses 0) — speed is the dominant confounder |
| **M8 · Machine Learning** | LOSO CV across 187 participants | **Random Forest: 95.64% balanced accuracy**, **0.9933 ROC AUC** (46/50 stroke, 1 FP); **Speed alone: 94.54%**, **0.9634 AUC**; XGBoost `95.54%`; MLP `94.27%` | In speed overlap, RF drops to `79.10%` (6/10 stroke); adding 7 EMG channels changed AUC by `+0.0020` (CI crosses 0) |
| **M9 · Camera–IMU Fusion** | Synthetic + Kuopio conditional replay | Synthetic RMSE **1.706°**; conditional Kuopio (157 trials, 7 subj): **9.927° fused** vs `10.815°` camera & `10.191°` IMU RMSE | Both paired improvement intervals cross zero; `−100 ms` clock shift raises fused RMSE to `24.160°`; **strict gate admitted 0 trials** |
| **M10 · Synchronized Capture** | — | Protocol and acceptance criteria documented | **Deferred** (hardware and participants unavailable) |
| **M11 · Delivery & Audit** | Full release | Dashboard, CLI runner, fictional HTML report, 14 test suites, final PDF & adversarial audit | Executable demos are decoupled from live hardware; invalid inputs explicitly withhold predictions |

---

## What We Are Showing in the Demo

The software runs completely offline without requiring the raw multi-gigabyte datasets. It exposes two independent executable lanes plus an archived evidence explorer inside the **Streamlit Dashboard** (`apps/dashboard/app.py`), backed by a **CLI pipeline** (`scripts/run_pipeline.py`):

1. **Live Camera–IMU Complementary Fusion Simulation**
   - Generates a synthetic knee-flexion trajectory (`12 s`, `1,200` samples at `100 Hz` IMU / `30 Hz` camera) with known ground truth.
   - Allows interactive tuning of **camera occlusion duration** (`0.0–3.0 s`) and filter **time constant $\tau$** (`0.1–1.5 s`).
   - Demonstrates real-time **IMU coasting** (up to `0.50 s`), explicit **timeout/withholding** when camera observations expire (`0.12 s` age limit), and **automatic reset** when camera visibility returns. At default settings (`0.8 s` occlusion, $\tau = 0.5\text{ s}$), fused RMSE is **`1.209°`** vs. `4.900°` (camera) and `6.831°` (IMU).
2. **Research Gait Classifier & Input Safety Gating**
   - Loads the audited Milestone 8 Random Forest refit (`m8_research_models.joblib`, verified via SHA-256 and `scikit-learn` version check) to score editable fictional gait profiles (*Faster walking* vs. *Slower walking*).
   - Exports a standalone **HTML participant report** (preview: [m11_example_participant.html](gait-multimodal/reports/m11_example_participant.html)).
   - Demonstrates **fail-safe refusal**: entering out-of-range values (e.g. walking speed `0.00 m/s`) withholds the score and report rather than returning an unverified extrapolation.
3. **Research Evidence Explorer**
   - Interactive tables and plots for saved Milestone 7, 8, and 9 studies, including toggling between **Full cohort** and **Walking speed overlap** views and inspecting fusion clock-sensitivity curves.

---

## How to Run It

All commands below assume **Windows PowerShell** and **64-bit Python 3.10+** (verified on Python `3.10.11` and `3.13.6`) from the `gait-multimodal/` directory.

### 1. Setup Environment

```powershell
cd gait-multimodal
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --isolated -r requirements-demo.txt
.\.venv\Scripts\python.exe -m pip install --isolated -e .
.\.venv\Scripts\python.exe -m pip check
```

### 2. Launch the Interactive Dashboard (Streamlit)

```powershell
.\.venv\Scripts\python.exe -m streamlit run apps/dashboard/app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

Open `http://127.0.0.1:8501` in your browser. See [LIVE_DEMO.md](LIVE_DEMO.md) for the full meeting walkthrough and recovery steps.

### 3. Run the CLI Pipeline Demo

```powershell
.\.venv\Scripts\python.exe scripts/run_pipeline.py --mode all --out-dir demo-output
```

Outputs `demo_status.json`, `simulated_fusion_signals.csv`, `simulated_fusion_metrics.csv`, and an `example_participant.html` report inside `demo-output/`. You can run lanes individually with `--mode fusion` or `--mode classifier`.

### 4. Run the Automated Test Suite

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\.venv\Scripts\python.exe -m pytest -q
```

### 5. Reproduce Full Dataset Studies

To re-run the milestone experiments against the original public datasets (Multi-Gait-Posture, Toronto, Kuopio, PhysioNet, Stroke Cohort, HuGaDB), follow [REPRODUCIBILITY.md](REPRODUCIBILITY.md) and [gait-multimodal/data/DATASETS.md](gait-multimodal/data/DATASETS.md).

---

## Repository Structure & Key Reports

```
.
├── README.md                           # Project overview, results, demo & run instructions
├── PROJECT_STATUS.md                   # Current milestone ledger (M0–M11)
├── LIVE_DEMO.md                        # Dashboard walkthrough, CLI rehearsal & fallbacks
├── REPRODUCIBILITY.md                  # Full dataset study reproduction commands
├── THIRD_PARTY_NOTICES.md              # Dataset citations and software licenses
└── gait-multimodal/
    ├── apps/dashboard/app.py           # Streamlit demonstration application
    ├── configs/                        # YAML configurations (cameras, fusion, signals)
    ├── data/DATASETS.md                # Public dataset portfolio rationale & schemas
    ├── reports/
    │   ├── Final_Gait_Multimodal_Report.pdf   # Final academic report (PDF / DOCX / MD)
    │   ├── Milestone11_Adversarial_Audit.md   # Claim-by-claim audit & reproduction log
    │   ├── REPORT_INDEX.md                    # Index of all milestone reports & CSVs
    │   ├── m11_example_participant.html       # Sample standalone HTML participant report
    │   └── figures/                           # Publication figures across M0–M9
    ├── scripts/                        # Experiment runners, demo CLI & report builders
    ├── src/gait/                       # Core Python package (io, pose, events, features, fusion, ml, validation, viz)
    └── tests/                          # 14 pytest suites covering M1–M11
```

### Essential Documents
- **Final Report:** [Final_Gait_Multimodal_Report.pdf](gait-multimodal/reports/Final_Gait_Multimodal_Report.pdf) ([Markdown](gait-multimodal/reports/Final_Gait_Multimodal_Report.md) · [Word](gait-multimodal/reports/Final_Gait_Multimodal_Report.docx))
- **Adversarial Audit:** [Milestone11_Adversarial_Audit.md](gait-multimodal/reports/Milestone11_Adversarial_Audit.md)
- **Detailed Evidence Index:** [REPORT_INDEX.md](gait-multimodal/reports/REPORT_INDEX.md)
- **Project Status:** [PROJECT_STATUS.md](PROJECT_STATUS.md)

---

## Future Work (Milestone 10 & External Validation)

1. **Synchronized Hardware Capture Pilot (Milestone 10):** Collect side-view RGB-D video (Orbbec Femto Bolt) alongside calibrated thigh and shank IMUs, using a shared observable synchronization event (e.g., heel stomp / hardware trigger) and an independent optical motion capture + force-plate reference.
2. **Independent Sensor-to-Segment Calibration:** Measure anatomical neutral axes rather than assuming static standing alignment, enabling strict admission testing of camera–IMU complementary fusion.
3. **Speed-Matched Clinical ML Validation:** Evaluate the classifier on larger speed- and age-matched cohorts using features derived directly from camera and wearable sensors (rather than laboratory Vicon exports), with prospective probability calibration and abstention rules for out-of-distribution subjects.
4. **Synchronized Raw sEMG:** Record hardware-synchronized raw EMG channels with MVC normalization if amplitude or precise phase-onset comparisons are required.
