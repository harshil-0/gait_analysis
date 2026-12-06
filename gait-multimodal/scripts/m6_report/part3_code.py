"""Report part 3: a file-by-file guide to the code, with dependencies read from the real imports."""
from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(".")

# path -> (what it does, how it does it / formulas, reads -> produces)
SRC = {
    "src/gait/io/physionet_multimodal.py": (
        "Reads the PhysioNet IMU and force-plate files.",
        "Builds file paths from subject and speed, lists the trials that have both IMU and force data (168), reads IMU sheets into tables with a time column, "
        "and reads the two vertical-force channels by column position because three files have no header row.",
        "IMU CSV sheets and force CSVs -> tables and arrays"),
    "src/gait/io/kuopio.py": (
        "Reads the Kuopio IMU, force-plate and OpenPose files.",
        "Loads each trial's MATLAB file (sensor-ID fields mapped to body locations; subjects 1 and 2 have a different left-foot ID), reads the five plates' vertical force "
        "from the C3D analog channels with the ezc3d library, and reads the per-frame OpenPose JSON files. Skips subjects 11, 14, 37 and 49.",
        ".mat, .c3d, .json -> quaternions, force arrays, keypoint arrays"),
    "src/gait/io/toronto.py": (
        "Reads the Toronto suit data and participant table (written in milestone 1).",
        "Renames the suit's joints to the project's common naming so identical code runs on every dataset.",
        "Xsens CSV -> skeleton table"),
    "src/gait/pose/openpose.py": (
        "Picks the walker out of OpenPose frames and gives joints common names.",
        "Links detections frame to frame by nearest centroid, then takes the track that travels furthest across the image as the walker (bystanders stand still). "
        "Converts BODY_25 keypoints to the common joint names and masks low-confidence points.",
        "frames of (people x 25 x 3) -> one walker, named joints"),
    "src/gait/pose/mediapipe_pose.py": (
        "Runs MediaPipe Pose on a video (milestone 2).",
        "Uses MediaPipe's Tasks interface with the downloaded model in video mode; returns the 33 landmarks as named joints, with missing frames kept as missing.",
        "video file -> landmark table (cached to data/interim/mediapipe)"),
    "src/gait/pose/frames.py": (
        "Works out which axis is vertical and which is forward (milestone 1).",
        "Equation (1): vertical is the axis with the largest pelvis-to-foot offset; forward is the axis the feet swing along most.",
        "skeleton table -> axis names"),
    "src/gait/preprocess/imu.py": (
        "All IMU signal processing.",
        "Zero-phase Butterworth smoothing; quaternion algebra; rotation speed from orientation (43); Madgwick orientation filter (25, 26); a shared walking direction "
        "for the leg's segments; segment tilt (27); knee angle (28).",
        "quaternions, rotation speed -> smoothed signals, tilts, knee angle"),
    "src/gait/events/imu_events.py": (
        "Finds heel strikes and toe offs from the shank IMU.",
        "Equations (44, 45, 29): swing axis by principal component, sign by skewness, mid-swing peaks, then the minimum before (toe off) and after (heel strike). "
        "Settings tuned on PhysioNet subjects 1-20 and frozen.",
        "rotation speed (3 axes) -> event times in seconds"),
    "src/gait/events/force_plate_events.py": (
        "Finds the reference events from a force plate.",
        "Equations (46, 30): subtract the unloaded level, then a 20 N threshold with a 0.2 s minimum stance.",
        "vertical force -> heel-strike and toe-off times"),
    "src/gait/events/camera_events.py": (
        "Times the ankle's lowest point from a camera.",
        "Equation (38): ankle height relative to the pelvis, trend removed, divided by apparent size for pixel data, then local minima.",
        "ankle and pelvis coordinates -> event times"),
    "src/gait/events/vision_events.py": (
        "Camera heel strike and toe off by the Zeni method (milestone 1).",
        "Equations (2-4); not used in milestone 6 results because the head-on view hides fore-aft foot position.",
        "3-D skeleton -> events"),
    "src/gait/validation/event_scoring.py": (
        "Compares detected events with reference events and aligns clocks.",
        "One-to-one nearest matching (47); timing error, bias, spread, F1 (34, 35); phase offset (41); stance-duration error (39); whole-recording lag by hit-counting (40).",
        "two lists of event times -> scores, offsets"),
    "src/gait/validation/stats.py": (
        "Agreement statistics.",
        "Bland-Altman bias and limits of agreement (24); mean absolute error and RMSE (19).",
        "paired values -> statistics"),
    "src/gait/validation/align.py": (
        "Resampling and cross-correlation alignment (milestone 2).",
        "Used for the head-on angle comparison in milestone 2; not used by the milestone 6 event scoring.",
        "two signals -> aligned pair, lag"),
    "src/gait/viz/docx_report.py": (
        "Builds this Word document.",
        "A thin helper over python-docx: headings, tables, figures, callouts, and equations typeset as images.",
        "text and numbers -> .docx"),
}

SCRIPTS = {
    "scripts/m6_extract_kuopio.py": ("Unpacks only what milestone 6 needs from the Kuopio archive (IMU .mat, OpenPose JSON, C3D files).", "7.3 GB archive -> 110,310 files"),
    "scripts/fast_download.sh": ("Resumable parallel downloader used to fetch the Kuopio archive in about 25 minutes.", "URL -> file"),
    "scripts/step2_run_mediapipe.py": ("Runs MediaPipe over the Toronto videos and caches landmarks (milestone 2).", "video -> data/interim/mediapipe/*.parquet"),
    "scripts/m6_tune_imu_events.py": ("Tunes the two search windows and the sign rule on PhysioNet subjects 1-20 only.", "-> printed grid, chosen settings"),
    "scripts/m6_imu_vs_forceplate.py": ("Headline IMU event result on PhysioNet, held-out subjects 21-59 (and development subjects separately).", "-> reports/m6_physionet_*.csv"),
    "scripts/m6_imu_knee_check.py": ("Checks the knee-angle formulas against the suit's own knee angle.", "-> reports/m6_imu_knee_check.csv"),
    "scripts/m6_kuopio_imu_vs_plate.py": ("Applies the frozen detector to Kuopio and scores it against the five force plates; also reports stance-duration error.", "-> reports/m6_kuopio_imu_vs_plate.csv"),
    "scripts/m6_toronto_camera_imu.py": ("Compares MediaPipe and OpenPose with the Xsens suit on Toronto (events and stride time).", "-> reports/m6_toronto_*.csv"),
    "scripts/m6_make_figures.py": ("Draws the report figures from the saved results.", "-> reports/figures/m6_fig_*.png"),
    "scripts/m6_build_report.py": ("Assembles this document from scripts/m6_report/*.py and the saved results.", "-> reports/Milestone6_Camera_IMU_Report.docx"),
}

TESTS = {
    "tests/test_m6_imu.py": "19 tests: filter lag, quaternion maths, Madgwick, tilt and knee angle, event detection in an arbitrary sensor frame, force-plate events with a baseline offset, event scoring, offset estimation.",
    "tests/test_m6_camera.py": "10 tests: ankle lowest-point events (including a drifting walker and gaps), clock-lag recovery, one-to-one matching, OpenPose walker tracking.",
    "tests/test_step1_gait_engine.py, test_step2_align.py, test_smoke.py": "19 tests from milestones 0-2 (events, spatiotemporal features, alignment).",
}


def _imports(path: Path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    mods = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom) and n.module and n.module.startswith("gait"):
            mods.add(n.module + ("." + n.names[0].name if n.module == "gait" else ""))
        elif isinstance(n, ast.Import):
            for a in n.names:
                if a.name.startswith("gait"):
                    mods.add(a.name)
    return mods


def _short(mod: str) -> str:
    return mod.replace("gait.", "")


def _dependency_tables():
    files = {str(p).replace("\\", "/"): p for p in list((ROOT / "src/gait").rglob("*.py")) + list((ROOT / "scripts").glob("m6_*.py"))}
    talks = {k: sorted({_short(m) for m in _imports(p)}) for k, p in files.items()}
    return talks


def build(r, C):
    r.h1("7. The code: where everything lives")
    r.p("All code is in the folder `gait-multimodal/`. Source files that other code imports are under `src/gait/`; runnable scripts are under `scripts/`; "
        "tests under `tests/`; results written by the scripts under `reports/`. Data is under `data/external/` and is not part of the repository.")
    r.figure("reports/figures/m6_fig_file_flow.png", 6.6,
             "**Figure 2.** How the files hand data to one another. Each row is a dataset: its reader (io/) turns files into arrays, a processing file prepares them, "
             "an event file finds events, and the scoring files compare those with the reference.")

    r.h2("7.1 Source files (src/gait/)")
    talks = _dependency_tables()
    rows = []
    for path, (what, how, io) in SRC.items():
        p = Path(path)
        lines = len(p.read_text(encoding="utf-8").splitlines()) if p.exists() else 0
        imp = ", ".join(t for t in talks.get(path, []) if t) or "-"
        rows.append([f"`{path.replace('src/gait/', '')}`\n{lines} lines", what, how, io, imp])
    r.table(["File", "What it does", "How (method and equations)", "Reads -> produces", "Imports from the project"],
            rows, widths=[1.2, 1.15, 2.15, 1.2, 0.95], size=7.5)

    r.h2("7.2 Scripts (scripts/)")
    r.table(["Script", "What it does", "Reads -> writes"],
            [[f"`{k.replace('scripts/', '')}`", v[0], v[1]] for k, v in SCRIPTS.items()],
            widths=[2.0, 3.2, 1.45], size=8)
    r.p("The report-building package `scripts/m6_report/` has one file per part: `ctx.py` reads every number from `reports/*.csv`, and `part1_overview.py` to "
        "`part5_close.py` hold the text. Because the numbers are read, not typed, this document cannot disagree with the saved results.")

    r.h2("7.3 Who talks to whom")
    r.p("Read each line as: *this file imports these project files*. It is generated from the code itself.")
    rel = [[f"`{k.replace('src/gait/', '').replace('scripts/', '')}`", ", ".join(v) if v else "(none)"]
           for k, v in sorted(talks.items()) if (k.startswith("scripts/m6_") or k in SRC)]
    r.table(["File", "Imports from the project"], rel, widths=[2.5, 4.15], size=8)

    r.h2("7.4 Tests")
    r.table(["Test file", "What it checks"], [[f"`{k}`", v] for k, v in TESTS.items()], widths=[2.4, 4.25], size=8.5)
    r.p("All 48 tests use synthetic signals with a known correct answer, so they pass without any dataset on disk. Run them with `pytest -q` from `gait-multimodal/`.")

    r.h2("7.5 How to reproduce every result")
    r.code("""cd gait-multimodal
pip install -e .
# IMU events on PhysioNet (needs data/external/physionet-multimodal-gait)
PYTHONPATH=src python scripts/m6_tune_imu_events.py        # development subjects only
PYTHONPATH=src python scripts/m6_imu_vs_forceplate.py      # held-out headline
PYTHONPATH=src python scripts/m6_imu_knee_check.py
# Kuopio (needs the first archive)
PYTHONPATH=src python scripts/m6_extract_kuopio.py
PYTHONPATH=src python scripts/m6_kuopio_imu_vs_plate.py
# Toronto camera vs suit (needs data/interim/mediapipe from step2_run_mediapipe.py)
PYTHONPATH=src python scripts/m6_toronto_camera_imu.py
# figures and this document
PYTHONPATH=src python scripts/m6_make_figures.py
PYTHONPATH="src;scripts" python scripts/m6_build_report.py""")
    r.p("On Windows the `PYTHONPATH` separator is `;`; on Linux and macOS it is `:`.", size=9, color=None)
