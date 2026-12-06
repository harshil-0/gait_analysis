# Open-Source Gait Datasets — Research & Selection

**Release status — 2026-11-18:** Milestones 0–9 and 11 are complete within their documented scope. Milestone 10 is deferred. The sections below record the research and selection process. See [project status](../../PROJECT_STATUS.md) and [reproducibility guide](../../REPRODUCIBILITY.md).

**Milestone 4 data:** use the already-downloaded multi-gait-posture raw participant archives, camera calibration, aligned 2D/3D skeletons and synchronization indices. Dataset research below is historical background; no new download or participant collection is required to start the audit.

**Purpose:** find public data to develop and validate our multimodal gait pipeline (Orbbec RGB-D + IMU + sEMG, MediaPipe pose), as an **extension of Chang et al. (2026)**.
**Compiled:** 2026-09-01

---

## 0. Relationship to the base paper (important)

**Base paper:** Chang MC, Kim J, Moon JS, Park W, Lee GW, Choo YJ. *Development of an RGB-depth camera-based gait analysis system: a single-case study of a patient with stroke.* **J Yeungnam Med Sci, 2026.**
🔗 https://pmc.ncbi.nlm.nih.gov/articles/PMC12957859/

- **Sensors used:** Orbbec **Femto Bolt** RGB-D (640×576 depth @30 fps; 3840×2160 RGB @30 fps) + the camera's **built-in IMU**, with **Microsoft Azure Kinect Body Tracking SDK** for skeleton estimation. Custom software "GaitCare" (C++/C#).
- **Data:** a **single stroke patient** (10 trials with AFO, 10 without), 4 m walk toward the camera. **No public dataset was released** — data are proprietary (JSON/CSV on a private cloud server).
- **Authors' own proposed extensions:** finer gait sub-phases; pelvic/sacral rotation & hip vertical displacement; circumduction detection; **larger cohorts (healthy + varied pathologies)**; robustness to lighting/clothing/distance.

### What this means for us
1. **We cannot reuse the paper's data** — it is not published. We substitute **open datasets that match our modalities**, listed below.
2. **Our extension differentiators** (all supported by the datasets below):
   - Swap the closed **Azure Body Tracking SDK → open MediaPipe** pose backbone.
   - **Add sEMG** (the paper had no muscle data) → neuromuscular layer.
   - **Multi-subject + a clinical (stroke) validation set** instead of a single case.
   - **Sensor-fusion** (vision + IMU + sEMG) and an ML task, with honest LOSO evaluation.

> ⚠️ **No single public dataset has all three of our modalities (RGB-D video + IMU + sEMG) simultaneously.** The realistic strategy is a **portfolio**: use RGB-D datasets for the vision/pose + depth pipeline, and IMU+EMG datasets for signal processing + fusion + ML, then collect our own small synchronized tri-modal set (per the project plan) as the capstone.

---

## Historical dataset selection (2026-09-07; current work order above)

> **STATUS (2026-09-07): both downloaded & verified.** multi-gait-posture 20 GB, **SHA-256 38/38 OK**, 367 trials, `processed_data` unzipped; loader `gait.io.multi_gait_posture` reads skeleton 2D/3D + sync-idx. stroke set: 2 MAT (v7.3) + 2 xlsx, **50 stroke + 138 able-bodied** subjects load; loader `gait.io.stroke_gait` reads demographics, joint angles, EMG, events. Readers `h5py`/`mat73`/`openpyxl` installed.

Primary datasets for the build, in priority order:

1. **PhysioNet multi-gait-posture** — VISION ANCHOR (depth + IMU + skeleton GT). Open Access, **19.5 GB**. Download (no login):
   ```
   wget -r -N -c -np https://physionet.org/files/multi-gait-posture/1.0.0/
   ```
   Run from `data/external/multi-gait-posture/`. Loader: `gait.io.multi_gait_posture`.
2. **138 able-bodied + 50 stroke** — CLINICAL ANCHOR. Of its **6 links, download 4**:
   - ✅ **MAT-Files — 138 Able-Bodied** (kinematics+kinetics+EMG, stride-normalized)
   - ✅ **MAT-Files — 50 Stroke Survivors**
   - ✅ **Excel Summary — 138 Able-Bodied** (small; spatiotemporal norms)
   - ✅ **Excel Summary — 50 Stroke Survivors** (small)
   - ⏭️ **Raw C3D — both** → SKIP for now (raw markers we don't need; MAT already processed). Get later only if we recompute kinematics from markers or need full-rate raw EMG.

   Put under `data/external/stroke-gait-138-50/`. Loader: `gait.io.stroke_gait`.
3. **HuGaDB** — already downloaded (IMU+EMG prototyping). See below.

> Rationale for the C3D skip: the MAT-Files are the stride-normalized, ready-to-use kinematics/kinetics/EMG — our ML/analysis input. Raw C3D only adds raw marker trajectories, which we don't need because MediaPipe handles our vision kinematics and the MAT files cover validation.

---

## 🔍 Round-2 dataset research (2026-09-09) — closing the RGB / MediaPipe gap

**Problem:** none of our three held datasets contains RGB imagery, so MediaPipe could not be run or validated.

**Verdict after a deep second search:** **no public dataset exists with RGB video + depth + IMU + sEMG for gait, simultaneously.** That combination is genuinely unavailable — which is precisely the gap our own Orbbec+IMU+sEMG collection fills, and is a legitimate novelty argument for the project. The fix is to add two targeted datasets that each close one gap.

### ★ ADD #1 — Toronto Older Adults Gait Archive  *(closes the RGB/MediaPipe gap)*
- **14 older adults** (mean 86.7 y), walking back-and-forth ~13 m.
- **RAW RGB VIDEO** ✅ — MP4, **1080p @30 fps**, two phone cameras at two heights (111 cm, 205 cm), faces blurred.
- **Xsens MVN Awinda, 7 IMUs @100 Hz** (feet, shanks, thighs, sacrum) → 3D inertial mocap = **ground truth**.
- **Pre-computed 2D pose from AlphaPose / OpenPose / Detectron** → free baselines to benchmark MediaPipe against.
- **Clinical metadata:** POMA (gait + balance), Berg Balance Scale, TUG, MMSE, 6-month fall history.
- License **CC BY 4.0**, open download (Figshare): https://doi.org/10.6084/m9.figshare.c.5515953.v1
- No EMG.
- **Why it's the right pick:** the only open set giving us *raw video + synchronised 3D ground truth + clinical scores*. It unblocks MediaPipe validation, lets us benchmark MediaPipe vs OpenPose/AlphaPose, and its **POMA score is the same clinical scale present in our stroke dataset** — a real bridge between the two anchors.

### ★ ADD #2 — PhysioNet "Multimodal gait dataset: brain, muscle, kinematics, forces"  *(upgrades our EMG)*
- **59 healthy young adults**; treadmill at **0.5 / 0.75 / 1.0 m/s**.
- **EMG: 12 bilateral lower-limb muscles** (tibialis anterior, vastus lateralis, rectus femoris, semitendinosus, gastrocnemius medial + lateral) — vs HuGaDB's 2 channels.
- **17 IMUs @60 Hz**, **force plates @1000 Hz** (split-belt), **19-ch EEG @300 Hz**.
- **6.5 GB**, CSV/EDF, **open access CC BY 4.0**, no credentialing.
- https://physionet.org/content/multimodal-gait-dataset/1.0.0/
- No video.
- **Why:** a far stronger sEMG + IMU foundation than HuGaDB (12 muscles vs 2, proper rates, force-plate reference), and it covers the exact muscle set in our project plan.

### Tier-2 options (only if needed later)
| Dataset | What it adds | Catch |
|---|---|---|
| **Gait data from 51 healthy participants** (Data in Brief 2024, [Zenodo](https://zenodo.org/records/10559504)) | Vicon 42 markers @100 Hz + force plates + 7 Xsens IMUs + OpenPose BODY_25 keypoints, 3 speeds, CC BY 4.0 | **No raw video** (keypoints only) → can't run MediaPipe |
| **Azure Kinect Functional Movement Screen** (Sci Data 2022) | RGB **+ depth** + Azure skeleton, 45 subjects → enables direct **MediaPipe vs Azure SDK** comparison (base paper's backbone) | Functional-movement screen, not gait |
| **Pathological gait Kinect** ([GitHub](https://github.com/kooksung/pathological_gait_datasets), IEEE DataPort) | Normal + 5 pathological gaits (antalgic, stiff-legged, lurching, steppage, Trendelenburg), 6 Kinects, 7200 clips | Skeleton only; simulated pathology |
| **Multi-modal indoor/outdoor gait** (Sci Data 2023) | 64 participants, 3120 videos, 8 view angles + digital goniometer | Gait-*recognition* oriented; goniometer not full IMU |
| **GAVD** ([GitHub](https://github.com/Rahmyyy/GAVD)) | 1874 sequences, 400+ subjects, clinical abnormality annotations | Only **URLs to online videos** (link-rot); RGB only, no sensors |

### ❌ Ruled out
- **Health & Gait** (Sci Data 2024, 398 participants) — despite being video-based, it ships **no raw RGB**, only derived pose/silhouette/segmentation/optical-flow. Cannot run MediaPipe on it.

### Decision
**Keep all three current datasets; add Toronto (essential) and PhysioNet multimodal (strongly recommended).** Together these give: raw video ✅, depth ✅, IMU ✅, EMG ✅, clinical labels ✅ — across a portfolio, with our own collection remaining the only place all four coexist in one recording.

---

## 1. Recommended portfolio (quick pick)

| Priority | Dataset | Modalities | Why we pick it |
|---|---|---|---|
| ⭐ **Vision/RGB-D anchor** | **Multi-camera & multimodal posture/gait (PhysioNet)** | Depth cam @30 fps + Xsens IMU + 3D skeleton GT | Closest match to our Orbbec+IMU rig; MIT-licensed processing scripts; skeleton ground truth to validate MediaPipe |
| ⭐ **IMU+EMG workhorse** | **Camargo et al. 2021 (Georgia Tech EPIC)** | 11 EMG + 4 IMU + 3 goniometer + mocap + force plates | Richest scriptable IMU+EMG+kinematics; ideal for fusion + ML + event/joint-angle validation |
| ⭐ **Clinical anchor** | **138 able-bodied + 50 stroke (Scientific Data 2023)** | Mocap kinematics + kinetics + **EMG**; stroke labels | Directly mirrors base paper's stroke focus; gives a pathological class + norms |
| ⭐ **Fast prototyping** | **HuGaDB** | 6 IMU (accel+gyro) + 2 EMG | Small, on Kaggle/GitHub, great for first end-to-end IMU+EMG code |
| ➕ Large EMG kinematics | **Gait120 (Scientific Data 2025)** | Mocap + force plates + sEMG, 120 subjects | Big, modern, HuggingFace-hosted; strong for ML scale |
| ➕ Multimodal + gait phase | **K2MUSE (2025/26)** | Vicon + force + 13-muscle sEMG + A-mode US | Baselines for gait-phase classification & joint-angle estimation |
| ➕ RGB-D + skeleton (sensor twin) | **FMS w/ 2 Azure Kinect (Scientific Data 2022)** | Azure Kinect depth + skeleton, 45 subj | Same Azure skeleton family as base paper — useful pose comparison |
| ➕ Gait phase labels | **Human Gait Phase Dataset (Kaggle)** | IMU-derived gait phases | Ready labels for a gait-phase ML baseline |

---

## 2. Full catalogue (with access details)

### A. RGB-D / vision (for the MediaPipe + depth pipeline)

**A1. A multi-camera and multimodal dataset for posture and gait analysis** — *Scientific Data, 2022*
- 14 healthy subjects, walker-mounted depth cameras @30 fps, **synchronized with Xsens MTw Awinda IMU** and Xsens biomechanical-model skeleton @60 Hz (ground truth). ~92 min, ~166k synced samples. 3 speeds × 3 paths × 3 locations.
- **Access:** PhysioNet (free account/credentialing). Processing scripts on PhysioNet + GitHub (MIT).
- 🔗 https://physionet.org/content/multi-gait-posture/1.0.0/ · Paper: https://www.nature.com/articles/s41597-022-01722-7
- **Use for us:** validate MediaPipe 2D/3D landmarks + our depth-lift against skeleton GT; test sync approach; vision↔IMU alignment.

**A2. Functional Movement Screen dataset with two Azure Kinect sensors** — *Scientific Data, 2022*
- 45 participants; RGB + depth + skeleton from **two Azure Kinect** depth sensors.
- 🔗 https://www.nature.com/articles/s41597-022-01188-7
- **Use for us:** Azure body-tracking skeletons (same family the base paper used) → head-to-head vs MediaPipe on identical depth data.

**A3. Kinect Gait Biometry Dataset** — 164 individuals in front of an Xbox 360 Kinect (skeleton). 🔗 https://www.researchgate.net/publication/275023745
**A4. NTU RGB+D** — 56,880 samples, RGB+depth+3D skeleton (action recognition, incl. walking). Large (1.3 TB). Good for pose pretraining, not clinical gait. (Search "NTU RGB+D ROSE Lab".)
**A5. GRIDDS** — Gait Recognition Image and Depth Dataset (biometrics-oriented). 🔗 https://www.researchgate.net/publication/336090227

> Note: A3–A5 are **biometric/identity** oriented (silhouettes/skeletons), less clinical-kinematics. Prefer A1/A2 for our purposes.

---

### B. IMU + sEMG + kinematics (for signal processing, fusion, ML)

**B1. Camargo et al. 2021 — comprehensive lower-limb biomechanics** — *Journal of Biomechanics 119:110320*
- 22 healthy adults; **right-side 11 EMG + 4 six-axis IMU + 3 goniometers**, bilateral 32-marker mocap + force plates. Conditions: treadmill, level ground, **stairs up/down, ramps up/down**, and transitions. Full kinematics/kinetics/power provided.
- **Access:** public-view **Dropbox** (whole DB or partial files) via EPIC Lab page.
- 🔗 https://www.epic.gatech.edu/opensource-biomechanics-camargo-et-al/ · Paper: https://www.sciencedirect.com/science/article/abs/pii/S0021929021001007
- **Use for us:** primary IMU+EMG feature/fusion/ML dataset; validate IMU-based event detection & joint angles against mocap; terrain/condition classification.

**B2. HuGaDB — Human Gait Database** — *AIST 2017*
- 6 wearable IMUs (accel+gyro) on L/R thigh, shin, foot + **2 EMG on quadriceps**; continuous, segmented, annotated activities (walk, run, stairs, sit, etc.). 38 signals. ~455 MB.
- **Access:** GitHub + **Kaggle** (free).
- 🔗 https://github.com/romanchereshnev/HuGaDB · https://www.kaggle.com/datasets/romanchereshnev/hugadb-human-gait-database
- **Use for us:** quickest end-to-end IMU+EMG prototype; activity/gait segmentation baseline.

**B3. Gait120 — human locomotion & EMG** — *Scientific Data, 2025 (vol 12, art 1023)*
- 120 healthy males; optical mocap + force plates + **sEMG (right lower limb)**; 7 tasks (level, stair ↑/↓, slope ↑/↓, sit-to-stand, stand-to-sit); 6,882 cycles; 15.38 GB.
- **Access:** **HuggingFace** + figshare (Springer Nature).
- 🔗 https://www.nature.com/articles/s41597-025-05391-0 · https://huggingface.co/datasets/amathislab/Gait120-EMG
- **Use for us:** large-scale EMG + kinematics for robust ML and EMG feature norms.

**B4. K2MUSE — lower-limb multimodal walking** — *IJRR / arXiv 2504.14602, 2025–26*
- 30 able-bodied; **13-muscle bilateral sEMG** + A-mode ultrasound + Vicon + instrumented-treadmill force plates. 20 conditions (inclines 0/±5/±10°, speeds 0.5/1.0/1.5 m/s, non-ideal acquisition). Baselines: joint-angle estimation + gait-phase classification (multimodal transformer).
- **Access:** project site / GitHub.
- 🔗 https://github.com/k2muse/k2muse.github.io · https://arxiv.org/abs/2504.14602
- **Use for us:** gait-phase classification & joint-angle regression baselines; rich sEMG.

**B5. High-density EMG + IMU + kinetic/kinematic locomotion** — *(open-source, 2023)*
- 64-channel **HD-sEMG** below the knee (dominant leg) + 6-axis IMU + mocap + force plates + gait-phase timestamps.
- 🔗 https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10638431/
- **Use for us:** high-resolution EMG methods; muscle-activation timing detail.

**B6. German "Gait Analysis Database" (TH Brandenburg)**
- Xsens MTw IMUs (feet, shanks, thighs, pelvis) + **PLUX sEMG** on leg muscles; normal/slow/fast overground + incremental-speed treadmill.
- 🔗 http://gaitanalysis.th-brandenburg.de/
- **Use for us:** IMU+EMG at multiple speeds; close to our sensor placement plan.

---

### C. Clinical / pathological (matches the base paper's stroke focus)

**C1. Full-body mocap gait dataset — 138 able-bodied (21–86 y) + 50 stroke survivors** — *Scientific Data, 2023* ⭐
- Kinematics + kinetics + **EMG**, barefoot preferred-speed walking. Both raw **C3D** and stride-normalized ready-to-use **MAT/Excel**.
- 🔗 https://www.nature.com/articles/s41597-023-02767-y · PMC: https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10692332/
- **Use for us:** the **pathological (stroke) class** + healthy lifespan norms → directly extends the base paper from N=1 to a cohort; symmetry/abnormality analysis.

**C2. REHAB — wearable kinematic dataset, 120 post-stroke patients** — *Scientific Data, 2026*
- Wearable-sensor kinematics over 27 assessment + 16 training movements, with clinical labels.
- 🔗 https://www.nature.com/articles/s41597-026-07802-2
- **Use for us:** clinical labels for rehab-oriented ML (upper/lower body movements).

**C3. PhysioNet gait-in-disease VGRF sets** — Parkinson's / neurodegenerative-disease gait (vertical ground-reaction force under feet). Good for temporal gait + disease classification (no video/EMG). (Search PhysioNet "gaitpdb" / "gaitndd".)

---

### D. Reference indexes (to discover more)

- **Public biomechanics datasets index (curated GitHub):** https://github.com/mkjung99/biomechanics_dataset
- **Kaggle — Human Gait Phase Dataset:** https://www.kaggle.com/datasets/dasmehdixtr/human-gait-phase-dataset
- **Irregular/uneven-surface gait (30 subj, 6 IMU, 9 surfaces):** https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7343872/

---

## 3. How each dataset maps to our pipeline stages

| Pipeline stage (plan §) | Best datasets |
|---|---|
| Vision preproc / MediaPipe + depth lift (§6.1) | A1 ⭐, A2 |
| Vision pose validation vs ground-truth skeleton | A1 (Xsens GT), A2 (Azure GT) |
| IMU preproc + orientation + events (§6.2, §7.2) | B1 ⭐, B2, B6, A1 |
| sEMG preproc + features (§6.3, §8.3) | B1 ⭐, B3, B4, B5, B6, C1 |
| Spatiotemporal + kinematics validation (§8, §11) | B1 (mocap+FP), Gait120, K2MUSE, C1 |
| Sensor fusion (§9) | A1 (vision+IMU), B1 (IMU+EMG) |
| ML — condition/phase/subject (§10) | B1, B3(Gait120), B4(K2MUSE), Kaggle phase set |
| ML — normal vs pathological (§10, clinical story) | C1 ⭐ (stroke), C2 |
| Cross-modal + literature validation (§11) | A1, B1, C1 |

---

## 4. Access checklist & licensing notes

- [ ] **PhysioNet (A1, C3):** create free account; some require credentialing + a data-use agreement. Cite as required.
- [ ] **Dropbox (B1 Camargo):** public-view; large — download partial condition files first.
- [ ] **HuggingFace (B3 Gait120):** `huggingface-cli` or `datasets` library; ~15 GB.
- [x] **HuGaDB v2 (B2)** ✅ **downloaded 2026-09-02** → `data/external/HuGaDB/` (Dropbox, no login). 18 subjects, 364 files, IMU+EMG @56.3 Hz, ~93 min walking. Loader `gait.io.hugadb` validated. See `data/external/HuGaDB/DATASET_CARD.md`. (D phase set still needs Kaggle API token.)
- [ ] **figshare / GitHub (B4 K2MUSE, indexes):** direct download.
- [ ] **Nature Scientific Data (C1, C2, A2, B3):** data links are in each paper's "Data availability" section (Zenodo/figshare/institutional).
- ⚠️ **Licenses vary** (CC-BY, custom research-only, credentialed). Record each dataset's license in `data/external/<name>/LICENSE_NOTE.txt` and **cite every dataset** in the final report. Do not redistribute raw data via our repo (see `.gitignore`).
- ⚠️ **Ethics:** clinical datasets (C1/C2) are de-identified; keep them that way and use only for the stated research purpose.

---

## 5. Immediate data actions

1. ✅ **Done — HuGaDB downloaded** (`data/external/HuGaDB/`, loader validated). Next: build sEMG + IMU preprocessing and a first event/feature pass end-to-end on its ~93 min of walking.
2. **Vision anchor:** request **A1** (PhysioNet multi-gait-posture) → develop MediaPipe + depth-lift and validate landmarks vs skeleton GT.
3. **Depth/scale:** pull **Camargo B1** (Dropbox) → IMU event detection + joint angles validated against mocap; start fusion + ML.
4. **Clinical extension:** obtain **C1** (138+50 stroke) → build the healthy-vs-stroke analysis that turns the base paper's N=1 into a cohort study.
5. Log every download + license in `data/external/<name>/` and add a citation to `reports/`.

---

*Sources are linked inline. Keep this file updated as datasets are obtained (mark ✅ against the checklist).*
