"""Milestone 3, Task 2: 4-estimator pose comparison on Toronto.

Benchmarks MediaPipe, OpenPose, AlphaPose, and Detectron against Xsens
inertial mocap ground truth on the 11 older adults from the Toronto dataset.

Outputs:
  reports/m3_toronto_pose_benchmark.csv

Run:
  PYTHONPATH=src python scripts/m3_toronto_pose_benchmark.py
"""
from __future__ import annotations

import glob
import warnings
from pathlib import Path
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

from gait.io import toronto as tor
from gait.pose.frames import detect_axes
from gait.events import camera_events as ce

REPORTS_DIR = Path("reports")
CACHE = Path("data/interim/mediapipe")
BASE = Path("data/external/toronto-older-adults-gait/PoseTracking/Pose Tracking")
ESTIMATORS = ("MediaPipe", "Alphapose", "Detectron", "OpenPose")


def suit_stride_time(subject: str) -> float:
    """Compute reference stride time (seconds) from Xsens joint positions."""
    xs = tor.load_xsens(subject)
    ax = detect_axes(xs)["vertical"]
    sts = []
    for s in ("left", "right"):
        ev = ce.lowest_point_events(
            xs["t"].to_numpy(),
            ce.ankle_height(xs[f"{s}_foot_{ax}"].to_numpy(), xs[f"pelvis_{ax}"].to_numpy()),
        )
        if len(ev) >= 2:
            d = np.diff(ev)
            sts.extend(d[(d >= 0.5) & (d <= 2.5)])
    return float(np.median(sts)) if sts else np.nan


def mediapipe_metrics(subject: str, ref_st: float) -> tuple[float, float]:
    """Compute (stride_mape_pct, detection_rate_pct) for MediaPipe on Toronto bottom camera."""
    mp_file = CACHE / f"{subject}-bottom.parquet"
    if not mp_file.exists():
        return np.nan, np.nan
    mp = pd.read_parquet(mp_file)
    ax = detect_axes(mp)["vertical"]
    sts = []
    for s in ("left", "right"):
        ev = ce.lowest_point_events(
            mp["t"].to_numpy(),
            ce.ankle_height(mp[f"{s}_foot_{ax}"].to_numpy(), mp[f"pelvis_{ax}"].to_numpy()),
        )
        if len(ev) >= 2:
            d = np.diff(ev)
            sts.extend(d[(d >= 0.5) & (d <= 2.5)])
    mp_st = float(np.median(sts)) if sts else np.nan
    det_rate = float(mp["pelvis_x"].notna().mean()) * 100.0
    mape = 100.0 * abs(mp_st - ref_st) / ref_st if np.isfinite(mp_st) else np.nan
    return mape, det_rate


def coco_estimator_metrics(estimator: str, subject: str, ref_st: float) -> tuple[float, float]:
    """Compute (stride_mape_pct, detection_rate_pct) for AlphaPose, Detectron, or OpenPose."""
    n = int(subject[3:])
    files = sorted(glob.glob(str(BASE / estimator / f"{n:02d}" / "*bottom*.csv")))
    if not files:
        return np.nan, np.nan

    sts = []
    det_rates = []
    for f in files:
        df = pd.read_csv(f)
        df.columns = [c.strip() for c in df.columns]
        t = df["time"].to_numpy()
        fs = 1.0 / np.median(np.diff(t))
        hip = ((df["LHip_y"] + df["RHip_y"]) / 2.0).to_numpy()
        for c in ("L", "R"):
            h = ce.scale_normalise(ce.ankle_height(df[f"{c}Ankle_y"].to_numpy(), hip), fs)
            ev = ce.lowest_point_events(t, h)
            if len(ev) >= 2:
                d = np.diff(ev)
                sts.extend(d[(d >= 0.5) & (d <= 2.5)])
        ok = (df["LAnkle_y"].notna() & (df["LAnkle_y"] > 0)) & (df["RAnkle_y"].notna() & (df["RAnkle_y"] > 0))
        det_rates.append(ok.mean())

    est_st = float(np.median(sts)) if sts else np.nan
    mape = 100.0 * abs(est_st - ref_st) / ref_st if np.isfinite(est_st) else np.nan
    det_rate = float(np.mean(det_rates)) * 100.0 if det_rates else np.nan
    return mape, det_rate


def main():
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    out_csv = REPORTS_DIR / "m3_toronto_pose_benchmark.csv"

    subjects = tor.list_subjects()
    print(f"Benchmarking 4 Pose Estimators across {len(subjects)} Toronto subjects: {subjects}")

    rows = []
    for sub in subjects:
        ref_st = suit_stride_time(sub)
        if not np.isfinite(ref_st):
            continue

        for est in ESTIMATORS:
            if est == "MediaPipe":
                mape, det = mediapipe_metrics(sub, ref_st)
            else:
                mape, det = coco_estimator_metrics(est, sub, ref_st)
            rows.append(dict(
                subject=sub,
                estimator=est,
                stride_mape_pct=mape,
                detection_rate_pct=det,
            ))

    df = pd.DataFrame(rows)
    df.round(2).to_csv(out_csv, index=False)
    print(f"Saved benchmark results to: {out_csv}")

    # Pivot table: Subject x Estimator
    p_mape = df.pivot(index="subject", columns="estimator", values="stride_mape_pct")
    p_det = df.pivot(index="subject", columns="estimator", values="detection_rate_pct")

    print("\n" + "=" * 65)
    print("MILESTONE 3 — 4-ESTIMATOR POSE BENCHMARK RESULTS (TORONTO)")
    print("=" * 65)
    print("Per-Subject Stride-Time MAPE (%):")
    print(p_mape.round(2).to_string())

    summary = pd.DataFrame({
        "Mean Stride MAPE (%)": df.groupby("estimator")["stride_mape_pct"].mean(),
        "Median Stride MAPE (%)": df.groupby("estimator")["stride_mape_pct"].median(),
        "Mean Detection Rate (%)": df.groupby("estimator")["detection_rate_pct"].mean(),
    }).loc[list(ESTIMATORS)]

    print("\nBenchmark Summary Table (Head-to-Head Comparison):")
    print(summary.round(2).to_string())
    print("=" * 65)


if __name__ == "__main__":
    main()
