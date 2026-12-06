# Gait Multimodal Professor and TA Demo Guide

**Audited release v1.0.1 · Windows PowerShell · 20 November 2026**

The demo answers three questions. Can the reviewer run the code from a clean copy? Can they trace a headline result to a saved CSV and figure? Can they see how the system handles inputs it cannot trust?

## 1. What to show in eight minutes

| Time | What to do | What to say |
|---|---|---|
| 0:00–0:40 | Open the repository README and the final PDF executive summary. | “We built a gait research prototype and tested its components across six public data families. The live demo has two independent paths, and the saved study results have their own references and limits.” |
| 0:40–2:25 | Open **Fusion demo**. Use the default settings, then increase camera occlusion to `2.0` s. | “We know the true angle in this simulation. The synthetic camera temporarily drops out, the estimate coasts briefly on the IMU, then the fused line has a gap. A valid camera observation resets the estimate.” |
| 2:25–3:40 | Open **Classifier demo**, select **Faster walking**, and download the fictional HTML report. Set walking speed to `0.00` and restore the preset. | “The model scores a separate fictional feature record. It declines the invalid value. This is an uncalibrated cohort score from laboratory features.” |
| 3:40–5:25 | Open **Research evidence → Classifier comparison**. Switch from **Full cohort** to **Walking speed overlap**. Show the model figure and CSV. | “The random forest scored 95.64% balanced accuracy and speed alone 94.54%. In the speed-overlap subset, the forest detected only six of ten stroke participants. That changes how we interpret the headline score.” |
| 5:25–6:45 | Select **Conditional camera–IMU fusion** and open the clock sensitivity figure. | “These are recorded, retrospective data under a timing and calibration assumption. Fusion is lowest at 9.927° RMSE, but the paired improvements are uncertain. The independently verified gate admitted zero trials.” |
| 6:45–8:00 | Show the CLI output folder, or a prepared video pose preview if rehearsed. Close on the PDF’s future validation page. | “A fresh clone can recreate the demo. The optional video example can extract pose landmarks. A synchronized capture pilot and an external comparison are the next steps for testing the real workflow.” |

For a five-minute review, show fusion, classifier refusal and one saved result with its CSV. Keep video and the other evidence ready for questions. Install everything and run the commands below before the meeting. Start the presentation with the dashboard already open.

## 2. Upload the audited release to GitHub

### Prepare the account and files

1. Sign in to GitHub. Install Git for Windows if `git --version` fails, then reopen PowerShell. [Git for Windows](https://git-scm.com/install/windows)
2. Use `J:\sem7\IP\release\v1.0.1\gait-multimodal-github.zip`. The project’s full work folder also contains provider downloads and intermediate data. The ZIP contains the selected handoff files. Use a private repository for the class review because some included research tables retain provider participant IDs or cohort labels.
3. Put a fresh extraction in a folder you can find easily. From PowerShell on the project laptop, run the block below. Pick a fresh destination if `gait-upload-v1.0.1` already exists. `$HOME` refers to your Windows user folder.

```powershell
git --version
$zip = 'J:\sem7\IP\release\v1.0.1\gait-multimodal-github.zip'
Get-FileHash -Algorithm SHA256 -LiteralPath $zip
$upload = Join-Path $HOME 'gait-upload-v1.0.1'
Expand-Archive -LiteralPath $zip -DestinationPath $upload
Set-Location (Join-Path $upload 'gait-multimodal-release')
Get-ChildItem -Force -Name
```

The ZIP hash should be `C73A38674D63CE6F4F5C732DDAE26D67E21835A6A17DECB4B47E4633DAAACA2C`. The folder listing should show `README.md`, `RELEASE_MANIFEST.json` and the inner `gait-multimodal` folder side by side. Add this guide to the upload copy beside `README.md` so the reviewer can open it online. It is a supplement to the audited ZIP and its manifest.

```powershell
Copy-Item -LiteralPath 'J:\sem7\IP\PROFESSOR_DEMO_GUIDE.md' -Destination .
```

### Create the remote and push

1. On GitHub, choose **New repository**, name it `gait-multimodal`, and select **Private**. Leave the repository empty by skipping the README, `.gitignore` and license options, since the local release already has its own files. Copy the HTTPS remote URL. [GitHub’s instructions for adding local code](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github?platform=windows)
2. In PowerShell, stay in the extracted `gait-multimodal-release` folder. Replace the author details below with yours. GitHub supplies a no-reply commit email in **Settings → Emails** if you use email privacy.

```powershell
git init -b main
git config --local user.name "YOUR NAME"
git config --local user.email "YOUR GITHUB COMMIT EMAIL"
git add .
git status --short
git diff --cached --name-only
```

3. Check the staged list before committing. Expect 305 audited files, `RELEASE_MANIFEST.json`, and this guide. The root `README.md`, PDF, code and example HTML should appear. Keep credentials, participant videos, raw provider downloads, demo output folders and `.venv` out of Git. If anything unexpected is staged, fix the staging list before pushing.
4. Replace the example URL with the exact one GitHub provided. Run the commands below. If Git opens a browser sign-in, use the account that owns the repository. If the URL is wrong and `origin` is already set, correct it with `git remote set-url origin $repoUrl`. If the push is rejected because the remote already has a commit, use a new empty remote for this first upload or reconcile the remote history before proceeding. [GitHub on HTTPS credentials](https://docs.github.com/en/get-started/git-basics/caching-your-github-credentials-in-git)

```powershell
$repoUrl = 'https://github.com/YOUR-USERNAME/gait-multimodal.git'
git commit -m "Publish audited gait research release and demo guide"
git remote add origin $repoUrl
git remote -v
git push -u origin main
```

5. Refresh the GitHub page. Check that `main` displays the expected root files. Open the PDF, this guide and one CSV from the GitHub file list. Copy the repository URL and record the commit ID from `git rev-parse HEAD` for the submission. HTML pages in the repository can be downloaded and opened locally in a browser.
6. In the repository, use **Settings → Collaborators → Add people** to invite your professor or TA. They need to accept before a private clone works. Personal repository collaborators get write access. If your course requires read-only access, follow the course’s organization or private ZIP submission workflow. Share the repository URL, commit ID and guide link through your course channel. [GitHub collaborator instructions](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/repository-access-and-collaboration/inviting-collaborators-to-a-personal-repository) · [Personal repository permissions](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/repository-access-and-collaboration/permission-levels-for-a-personal-account-repository)

## 3. Start from the reviewer’s copy

From a folder where the reviewer can write, clone into a new directory. Use their invited account for a private repository. A reviewer who wants only the files can sign in and use **Code → Download ZIP**, extract it, and open PowerShell in the folder containing `README.md`. [GitHub clone instructions](https://docs.github.com/en/repositories/creating-and-managing-repositories/cloning-a-repository)

```powershell
Set-Location $HOME
git clone https://github.com/YOUR-USERNAME/gait-multimodal.git gait-demo-review
Set-Location gait-demo-review
git log -1 --oneline
Get-ChildItem -Name
Set-Location gait-multimodal
```

The last command takes you into the **inner** `gait-multimodal` folder. `Get-ChildItem -Name` there should show `apps`, `configs`, `reports`, `scripts`, and `requirements-demo.txt`. A private clone reporting “repository not found” usually calls for checking the URL, GitHub account and invitation acceptance first.

### Set up and run locally

Use 64-bit Python and internet access for the initial dependency install. For a new setup, use Python **3.13**. The original release passed on 3.10.11, and this guide was rehearsed against the same release on 3.13.6. Python 3.10 is now out of support. If you need Python, install the Windows Python Install Manager and run `py install 3.13`. [Python on Windows](https://docs.python.org/3/using/windows.html) · [Python 3.10 support status](https://www.python.org/downloads/release/python-31011/)

```powershell
$basePython = 'python'
# On the original project laptop, use this assignment instead to select 3.13.
# $basePython = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python313\python.exe'
& $basePython --version
& $basePython -c "import struct; print(struct.calcsize('P') * 8); assert struct.calcsize('P') == 8"
if ($LASTEXITCODE -ne 0) { throw 'Select a 64-bit Python executable before creating the environment.' }
& $basePython -m venv .venv
$demoPython = '.\.venv\Scripts\python.exe'
& $demoPython -m pip install --isolated -r requirements-demo.txt
& $demoPython -m pip install --isolated -e .
& $demoPython -m pip check
& $demoPython -m streamlit run apps/dashboard/app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

For a new setup, look for `3.13.x` and `64`. If `python` picks a different version or opens the Microsoft Store, assign the full 3.13 executable path to `$basePython` and rerun the setup. If the Windows launcher recognizes 3.13, `py -V:3.13 -m venv .venv` can create the environment and you can continue at `$demoPython = ...`. The existing tested 3.10 environment also runs the core demo. Make the environment in a fresh clone or a fresh `.venv` directory if changing interpreter versions. Calling the environment’s Python directly avoids PowerShell activation policy issues. Set `$demoPython` again in a new shell.

Open `http://127.0.0.1:8501` in the browser. Keep the terminal open and stop the demo with **Ctrl+C**. If the port is occupied, rerun with `--server.port 8502` and open `http://127.0.0.1:8502`. The dashboard runs on the presentation computer. Share that window or have the reviewer launch their own copy. Once installed, the core demo uses only the shipped assets.

To repeat the release’s automated checks, stop the server or open a second terminal in the inner folder.

```powershell
$demoPython = '.\.venv\Scripts\python.exe'
& $demoPython -m pip install --isolated -r requirements-test.txt
& $demoPython -m pip check
& $demoPython -m pytest -q
```

The audited release reported **118 passing tests**. They exercise the software and known failure cases. Patient accuracy is assessed separately from software correctness.

## 4. Run the demo from start to finish

### In the dashboard

1. Select **Fusion demo**. Start at camera occlusion `0.8 s` and time constant `0.50 s`. Point out the known angle, camera estimate, IMU estimate and fused angle. The 12-second run has 1,200 rows. The three methods share 1,120 finite evaluation samples. Expect these default values before dashboard rounding.

   | Method | Common-sample RMSE | Availability over the simulation |
   |---|---:|---:|
   | Camera | 4.900° | 93.333% |
   | IMU | 6.831° | 100.000% |
   | Fused | 1.209° | 97.500% |

2. Change **Camera occlusion** to `2.0 s` for a clearly visible gap. This changes the run, so use the default values only when the default sliders are restored. The camera measurement can be held for 0.12 s. The estimate can then coast for 0.50 s after the last accepted correction, or up to around 0.62 s after the last unique camera observation. After timeout, the fused output is missing until valid camera data return. Select **Download simulated signals** to show that the chart has row-level data behind it.
3. Select **Classifier demo → Faster walking**. Expect **Able-bodied** as the assigned study cohort and about **0.006** as the stroke-cohort score. Open **Download fictional participant report**. Show that the HTML contains the 12 inputs, the model score, cutoff `0.50` and scope. The HTML is a fictional example generated from feature values entered independently of the fusion trace.
4. Open **Edit the gait measurements**, enter `0.00` for **Walking speed (m/s)**, then press Enter. The app should show an out-of-range message and withhold the score and new report. Use **Restore preset values** and confirm that `0.006` comes back. The range check screens individual features. It cannot detect every unfamiliar combination.
5. Select **Research evidence**. Start with **Classifier comparison**, switch to **Walking speed overlap**, and optionally select **Stroke cohort → Knee angle (°)**. End with **Conditional camera–IMU fusion**, where the archived table and strict admission count appear together. Use the download button to open the evidence CSV for the selected study.

### In the terminal

From the inner project folder, run the complete demonstration. The timestamped output goes under ignored `data/interim` so it stays out of Git. `run_pipeline.py` requires a new or empty output directory.

```powershell
$demoPython = '.\.venv\Scripts\python.exe'
$run = "data\interim\professor-demo\run-$(Get-Date -Format 'yyyyMMdd-HHmmss-fff')"
& $demoPython scripts/run_pipeline.py --mode all --out-dir $run
Get-ChildItem -LiteralPath $run -Name
Get-Content -LiteralPath "$run\demo_status.json"
Import-Csv -LiteralPath "$run\simulated_fusion_metrics.csv" |
    Format-Table method, common_rmse_deg, coverage_pct, common_samples
Import-Csv -LiteralPath "$run\simulated_fusion_signals.csv" |
    Group-Object mode | Format-Table Name, Count
Import-Csv -LiteralPath "$run\simulated_fusion_signals.csv" |
    Where-Object { $_.mode -in 'camera_timeout', 'camera_reset' } |
    Format-Table t, mode, valid, fused_angle_deg
Invoke-Item -LiteralPath "$run\example_subject_report.html"
```

| Generated file | What the reviewer can inspect |
|---|---|
| `demo_status.json` | Both lanes should say `completed`. A failed lane records `unavailable` with a reason. |
| `simulated_fusion_signals.csv` | One row per simulated IMU time tick. `t` is in seconds. `mode` shows `imu_coast`, `camera_timeout`, or `camera_reset` around the dropout. An empty `fused_angle_deg` means no estimate. |
| `simulated_fusion_metrics.csv` | Three methods, common-sample RMSE in degrees, coverage and the shared sample count. |
| `example_subject_report.html` | Standalone fictional report, readable in a local browser. |

If one lane fails, run `--mode fusion` or `--mode classifier` with a **new** `$run` path. A partial failure returns exit code `1` and preserves the outputs from the successful lane. The [short live guide](LIVE_DEMO.md) has a rehearsal for a missing model. If the laptop or environment fails, use the PDF, the figures and the [saved HTML example](gait-multimodal/reports/m11_example_participant.html) and label them as archived.

## 5. Bring the figures and CSVs into the discussion

Open the figures from the [evidence index](gait-multimodal/reports/REPORT_INDEX.md) or the `reports/figures/` folder. For each figure, state the source, unit, denominator, reference and principal limitation. Open the CSV beside it and point to the columns that support your sentence. In Excel, use **Data → From Text/CSV** and choose the comma delimiter if the file opens in one column. Use a copy if you want to annotate it.

| Question | Open this evidence | What to say while pointing at the result |
|---|---|---|
| How well did the side-view pose method detect contacts? | [Kuopio F1 figure](gait-multimodal/reports/figures/m3_fig_kuopio_f1.png), [Kuopio trial CSV](gait-multimodal/reports/m3_kuopio_sagittal.csv), final PDF p. 4 | Show `hs_mae_ms` and `hs_f1` in the CSV. Heel-strike MAE was 14.32 ms after fitting to the scored reference. The historical F1 figure uses 754 finite scores, averaging 0.649. The audit gives 0.599 when including 63 zero-true-positive trials. |
| Did depth produce usable anatomical 3D points? | [M4 error and coverage figure](gait-multimodal/reports/figures/m4_joint_error_coverage.png), [pooled depth CSV](gait-multimodal/reports/m4_depth_pooled_summary.csv), final PDF p. 5 | Filter `primary` to `True`. The posture view had 66.73% coverage and 130.77 mm mean error. The gait view had 24.26% coverage and 249.81 mm mean error. The inputs were reference-seeded joint pixels. Geometry worked, while measured depth frequently missed the anatomical target. |
| What did the two cohorts do differently? | [M7 joint curves](gait-multimodal/reports/figures/m7_joint_curves.png), [contrasts CSV](gait-multimodal/reports/m7_contrasts.csv), [speed sensitivity CSV](gait-multimodal/reports/m7_sensitivity.csv), final PDF p. 7 | The plot uses percent of the stride on the horizontal axis and joint angle in degrees on the vertical axis. The bilateral knee ROM difference was −14.69° across the full cohort. The stance gap shrank from +5.03 to −0.15 percentage points in the overlapping-speed subset, which contained only 10 stroke participants. |
| Did a complex classifier beat a simple baseline? | [M8 comparison figure](gait-multimodal/reports/figures/m8_model_comparison.png), [model metrics CSV](gait-multimodal/reports/m8_model_comparison_metrics.csv), [paired deltas CSV](gait-multimodal/reports/m8_model_comparison_deltas.csv), final PDF p. 8 | Filter `panel` to `primary` and compare `balanced_accuracy`, `auc`, `tp` and `fp`. Random forest BA was 95.64%, speed-only 94.54%, and XGBoost 95.54%. Multiply the CSV’s BA proportions by 100. In `speed_overlap`, the forest reached 79.10% BA and six stroke detections out of ten. XGBoost’s primary paired BA interval against the forest includes zero. |
| Did fusion help on real data? | [M9 clock sensitivity figure](gait-multimodal/reports/figures/m9_clock_sensitivity.png), [conditional ablation CSV](gait-multimodal/reports/m9_conditional_ablation.csv), [strict admission JSON](gait-multimodal/reports/m9_strict_admission.json), final PDF p. 9 | Compare camera 10.815°, IMU 10.191° and fused 9.927° RMSE across 157 selected evaluation trials from seven people. Both participant-weighted improvement intervals cross zero. A −100 ms camera shift yielded 24.160° fused RMSE in the archived sensitivity comparison. |

To display a readable saved table in PowerShell during questions, run from the inner project folder.

```powershell
Import-Csv reports/m8_model_comparison_metrics.csv |
    Where-Object { $_.model -in 'Speed', 'Random forest', 'XGBoost' } |
    Format-Table panel, model, n, n_stroke, balanced_accuracy, tp, fp
Import-Csv reports/m9_conditional_ablation.csv |
    Format-Table method, evaluation_subjects, evaluation_trials, equal_subject_mean_trial_rmse_deg
Get-Content reports/m9_strict_admission.json
```

## 6. Run and review a specific recorded video

To run one specific recording, pass its **local file path** to the MediaPipe wrapper. The clip stays on the computer. This workflow produces estimated pose landmarks and a detection summary. The release has no video upload portal or validated patient-video scoring workflow. The fictional classifier expects laboratory features that this video code cannot produce.

Use a provider-approved example or your own authorized demonstration recording. The Toronto archive has face-blurred RGB clips. On the original project laptop, `data\external\toronto-older-adults-gait\Videos\OAW06-bottom.mp4` under the inner research folder is a candidate. Review the provider terms before displaying a clip. Keep the local video and the extracted participant landmarks out of GitHub. Real patient footage belongs in your institution’s approved workflow, with the permissions appropriate to the recording and use. [Toronto dataset catalogue](gait-multimodal/data/DATASETS.md) · [Provider collection](https://doi.org/10.6084/m9.figshare.c.5515953.v1)

Use a stationary camera, one person, good light, and a clear full-body view with both feet visible. Choose a side view to illustrate sagittal motion when you control the recording. The Toronto `bottom` example is a frontal-view pipeline illustration. Rehearse the clip and cache the pose model before the meeting. Keep the optional packages in their own environment so the main dashboard setup stays independent.

### Step 1. Set up the video environment

From the inner `gait-multimodal` directory, set up the video environment once. The sample was verified on the project laptop’s existing 64-bit Python 3.10.11. Keep this environment under ignored `data/interim`. If the model is absent, the first run downloads it from the provider into `models/`. [MediaPipe Pose Landmarker API](https://ai.google.dev/edge/mediapipe/solutions/vision/pose_landmarker/python)

```powershell
$videoBasePython = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python310\python.exe'
# On a different machine, use its Python executable path.
& $videoBasePython -m venv data/interim/video-venv
$videoPython = '.\data\interim\video-venv\Scripts\python.exe'
& $videoPython -m pip install --isolated 'numpy==2.2.6' 'pandas==2.3.3' 'mediapipe==0.10.32' 'opencv-contrib-python==4.13.0.92' 'matplotlib==3.10.8'
& $videoPython -m pip install --isolated -e .
& $videoPython -m pip check
```

### Step 2. Choose the exact file

Save the approved recording as a local MP4 in a folder you may use for this work. Copy its full path from Windows File Explorer. Paste the path **without surrounding quotes** when the command prompts you. You can reuse the commands for a different clip by pasting that clip’s path on the next run. For class, use a permitted example or authorized demo recording. The project laptop already has the `OAW06-bottom.mp4` Toronto sample in the path shown below.

```powershell
$videoPython = '.\data\interim\video-venv\Scripts\python.exe'
$env:GAIT_DEMO_VIDEO = $null
$videoPath = Read-Host 'Paste the full path to the approved local MP4, without quotes'
$env:GAIT_DEMO_VIDEO = (Resolve-Path -LiteralPath $videoPath -ErrorAction Stop).Path
$env:GAIT_DEMO_VIDEO
# For the existing Toronto rehearsal, the path to paste is:
# J:\sem7\IP\gait-multimodal\data\external\toronto-older-adults-gait\Videos\OAW06-bottom.mp4
```

If you already downloaded the provider’s `Videos.zip`, the command below extracts just `Videos/OAW06-bottom.mp4`. The full provider video archive is about 2.35 GB. Use the already-local sample if you have it.

```powershell
# Optional, only if you have the provider archive. Replace its path first.
& $videoPython -c "import sys, zipfile; zipfile.ZipFile(sys.argv[1]).extract('Videos/OAW06-bottom.mp4', sys.argv[2])" 'C:\path\to\Videos.zip' 'data/external/toronto-older-adults-gait'
```

### Step 3. Process the recording

`full` attempts every decodable frame in the selected clip. For a quick rehearsal, change it to `preview` to sample every third frame, up to 180 sampled frames from the start. If the walk starts late in the clip, use `full` so you include the walking interval. Each run writes to a new folder.

```powershell
$env:GAIT_DEMO_VIDEO_MODE = 'full'
$env:GAIT_DEMO_VIDEO_OUTPUT = "data\interim\professor-demo\pose-$(Get-Date -Format 'yyyyMMdd-HHmmss-fff')"

@'
import json
import os
from pathlib import Path

from gait.pose.mediapipe_pose import run_video

video_path = os.environ.get('GAIT_DEMO_VIDEO')
if not video_path or not Path(video_path).is_file():
    raise SystemExit('Set GAIT_DEMO_VIDEO to an existing local clip in Step 2.')
video = Path(video_path)
output = Path(os.environ['GAIT_DEMO_VIDEO_OUTPUT'])
mode = os.environ['GAIT_DEMO_VIDEO_MODE']

sampling = {'full': (1, None), 'preview': (3, 180)}
if mode not in sampling:
    raise SystemExit('Choose full or preview for GAIT_DEMO_VIDEO_MODE.')
stride, limit = sampling[mode]
pose, metadata = run_video(video, stride=stride, max_frames=limit, progress_every=60)
if metadata['processed'] == 0:
    raise SystemExit('No frames could be decoded from the selected clip.')
metadata.update(mode=mode, stride=stride, max_frames=limit)

output.mkdir(parents=True, exist_ok=False)
pose.to_csv(output / 'pose_landmarks.csv', index=False)
(output / 'pose_run.json').write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf-8')
print(json.dumps(metadata, indent=2))
print(f'Saved {output.resolve()}')
if metadata['detected'] == 0:
    raise SystemExit('No pose was detected. The exported files record zero detections.')
'@ | & $videoPython -
```

### Step 4. Review what was extracted

1. Open the clip locally and note when the person enters, walks and leaves the frame. Confirm that only the intended person is visible during the section you plan to show. The wrapper estimates one pose per frame and cannot confirm the subject's identity if another person enters. Open `pose_run.json` and check `mode`, `processed`, `detected` and `detection_rate`. The rate is the fraction of **processed** frames with a detected pose, including any frames where nobody was visible. In `full` mode, compare `processed` with the reported `total_frames` if the latter is positive. A mismatch calls for checking the clip because decoding may have ended early or the container frame count may be inaccurate.
2. Open `pose_landmarks.csv`. It has one row per processed frame. The `frame` column identifies the original video frame and `t` gives its time in seconds based on nominal video FPS. Use `t` to compare missing rows with the video. Check whether gaps coincide with the person leaving the frame, occlusion or poor image quality. Blank landmark values mean the detector supplied no estimate for those rows. For a variable-frame-rate clip, the computed `t` can differ from actual frame presentation times.
3. Show a few detected rows. `visibility_mean` is the model's confidence about landmark visibility. `left_lower_leg_x` is the estimated left knee coordinate in a hip-relative frame. Detection can exist even if a landmark is misplaced. Use these checks to review extraction; measuring gait accuracy would require an independent, synchronized reference.

```powershell
Invoke-Item -LiteralPath $env:GAIT_DEMO_VIDEO
Get-Content "$env:GAIT_DEMO_VIDEO_OUTPUT\pose_run.json"
Import-Csv "$env:GAIT_DEMO_VIDEO_OUTPUT\pose_landmarks.csv" |
    Where-Object { $_.visibility_mean -ne '' } |
    Select-Object -First 5 frame, t, visibility_mean, left_lower_leg_x |
    Format-Table
Import-Csv "$env:GAIT_DEMO_VIDEO_OUTPUT\pose_landmarks.csv" |
    Where-Object { $_.visibility_mean -eq '' } |
    Select-Object -First 5 frame, t | Format-Table
```

With the Toronto clip and cached model, **preview** processed 180 rows, detected 89 and took about 13 seconds on the project laptop. **Full** processed all 2,050 frames, detected 1,325 and took about 2 minutes 38 seconds. These rates include frames with no visible walker and describe only the tested clip and sampling settings. For a short presentation, run the full clip before the meeting and use preview live. If decoding fails, use the previously tested clip. If the clip decodes with zero detections, the files document that outcome.

**What to tell the TA:** “This is the output from the specific recording I passed to the code. It shows where the software estimated landmarks and where estimates are missing. Validated joint angles, gait measurements and a clinical report would require a separate measurement and validation workflow.”

## 7. How good is the project?

**7.5/10 as a course research prototype.** This is my judgment, independent of the course rubric. The project earns points for the breadth of evidence, careful baselines and runnable delivery. The biggest deduction is the gap between running the component demos and validating a full recording-to-results workflow.

| Criterion | Score | Reason |
|---|---:|---|
| Reproducibility and delivery | 2.5 / 3 | Clean-install rehearsal, test suite, downloadable outputs, archived evidence and clear setup. Input acquisition is still manual. |
| Analysis and transparency | 2 / 2 | Speed-only baseline, held-out participants, failure analysis, sensitivity checks and explicit reporting of zero strict admissions. |
| Measurement and model validation | 2 / 3 | Broad reference comparisons, but retrospective alignment for some results, unverified depth and fusion accuracy, and no external classifier cohort. |
| Practical integration | 1 / 2 | Working synthetic fusion, fictional feature inference and separate video pose extraction. Measured live acquisition and video-to-validated-results remain open. |

The main contribution is a structured engineering comparison across six existing datasets, accompanied by transparent failure cases and reproducible outputs. The datasets answer different questions. They do not make a single synchronized multimodal cohort. The algorithms themselves build on established pose estimators, gait-event rules, a complementary filter and standard classifiers.

The earlier milestones have limits worth knowing if the reviewer asks. M1's 4.62% speed error used supplied skeletons, an assumed frame rate and prescribed speeds. M2's frontal camera joint-angle RMSE was 16.74°–26.20°. M5’s processed EMG envelopes supported descriptive patterns, while a 100 ms clock shift moved a median activation peak from 36% to 45% of stride. In M6, the retrospective shift improved heel-strike agreement but worsened toe-off MAE from 48.04 to 57.09 ms. The full milestone-by-milestone claims and reproduction record are in the [adversarial audit](gait-multimodal/reports/Milestone11_Adversarial_Audit.md).

### Compare it with published work

| Published study | What it actually demonstrated | How our project compares |
|---|---|---|
| Chang et al. (2026) | Captured 20 Orbbec RGB-D trials in one stroke patient and compared gait before and after an ankle-foot orthosis. Reliability was low, and changes did not exceed minimal detectable change. [RGB-D single-case study](https://doi.org/10.12701/jyms.2026.43.15) | Our study covers more datasets and modalities. It did not replicate the direct capture or orthosis experiment. |
| Stenum et al. (2024) | Compared video pose and simultaneous motion capture in 44 post-stroke and 19 Parkinson’s participants. For post-stroke sagittal video they reported knee waveform MAE of 4.0° and speed MAE of 0.04 m/s. [Clinical gait analysis from video](https://doi.org/10.1371/journal.pdig.0000467) | The literature study gives stronger direct video validation for the intended population. Our M3 knee result is a difference between ROM summaries and cannot be ranked against their waveform error. |
| Uhlrich et al. (2023) | Validated calibrated two-phone OpenCap against marker-based motion capture and force plates in ten healthy participants across several tasks. Overall joint-angle MAE was 4.5°. [OpenCap validation study](https://doi.org/10.1371/journal.pcbi.1011462) | Our 9.927° result is conditional knee-only RMSE with a different setup and sample. The useful comparison is the independent reference protocol and complete acquisition workflow. |
| Ha and Kim (2026) | Evaluated hardware-synchronized camera and IMU recordings against Vicon in 11 unimpaired participants. Their held-out full workflow had 10.09° average RMSE across hip, knee and ankle. [Camera–IMU hybrid validation](https://doi.org/10.3390/s26123828) | The numerical metrics have different joint coverage and timing assumptions. Our main gap is independently verified synchronization and calibration on separate recorded participants. |

**Likely TA question:** “Why is the model’s accuracy so high?” The laboratory groups differed in walking speed, and speed alone scored 94.54% balanced accuracy. The held-out test keeps participants separate, but everyone comes from the same dataset. The speed-overlap subset and the 6/10 forest detections show why the internal result needs an independent check. The data descriptor records preferred-speed laboratory walking. Separate research also found that speed influences some post-stroke gait measures differently from others. [Van Criekinge et al. dataset](https://doi.org/10.1038/s41597-023-02767-y) · [Kettlety et al. walking speed study](https://doi.org/10.1186/s12984-023-01139-2)

**Likely TA question:** “What happens to a patient’s score if the camera drops out?” The current software has no patient score from the camera. The fusion estimate is a joint angle; it expires when camera loss is too long. The classifier is tested independently on laboratory features. A future integrated system must validate those derived features and explicitly withhold output when the required measurements are missing.

### Future work in dependency order

1. **Validate a camera-only workflow.** Bundle a permitted sample clip and expected outputs, then build a reproducible local video-to-landmarks-to-timing path with timestamps, view checks and missing-data flags. Use an independently timed distance and optical joint angles to verify a small set of measures. Report error and coverage together.
2. **Resume Milestone 10 when resources are available.** Collect consented side-view RGB-D and thigh/shank IMU recordings against synchronized force and optical references. Verify the per-trial clock mapping, limb axes, occlusion and reset behavior. Freeze timing and filter settings before testing new participants, and compare against both single-sensor baselines on the same eligible samples.
3. **Validate transfer and abstention.** Collect an external cohort with overlapping ages and walking speeds. Extract the intended camera/IMU features, verify units and repeatability, compare with speed alone and calibrate on separate data. Evaluate where the model should withhold a score before interpreting an individual result.

## 8. Final readiness check

- [ ] The TA or professor has accepted the private repository invitation, or has a permitted local copy.
- [ ] The dashboard launches from a clean copy, the default fusion run shows about 1.21° RMSE and the classifier returns 0.006 after a reset.
- [ ] The local CLI run produced two CSVs, a status JSON and a fictional HTML report.
- [ ] The PDF, selected figures and corresponding CSVs are bookmarked or open. The default and failure demonstrations have been rehearsed offline.
- [ ] Any optional video clip and its output were inspected and are available locally. The core presentation works without this section.
- [ ] You can explain the difference between synthetic software verification, retrospective evidence and independent measurement validation in one sentence.

This guide is sufficient for the graded software and evidence demo once the readiness checks pass. Keep the [final PDF](gait-multimodal/reports/Final_Gait_Multimodal_Report.pdf) for methods and the [adversarial audit](gait-multimodal/reports/Milestone11_Adversarial_Audit.md) for questions about individual milestones. The reviewer can start with this guide and follow the same commands from their own clean copy.
