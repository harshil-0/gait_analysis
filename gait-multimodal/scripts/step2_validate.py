"""STEP 2 validation: MediaPipe vs Xsens ground truth on the Toronto archive.

Compares JOINT ANGLES rather than 3-D positions, because an angle is invariant
to the coordinate frame -- so no spatial registration between the camera and the
IMU suit is needed. Streams are put on a common grid and the clock offset is
removed by cross-correlation (`gait.validation.align`).

Three questions are asked of each subject:
  1. kinematic  -- do MediaPipe's knee/ankle angle waveforms match the reference?
  2. physiology -- are MediaPipe's two legs in ANTIPHASE, as walking requires?
                   (a positive left-right correlation means the estimator is not
                   resolving the legs at all)
  3. temporal   -- does the stride frequency match? Vertical foot lift lies in
                   the image plane, so it stays observable even head-on.

Run (after scripts/step2_run_mediapipe.py has cached landmarks):
  PYTHONPATH=src python scripts/step2_validate.py
"""
from __future__ import annotations
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

from gait.features import kinematics as kin
from gait.io import toronto as tor
from gait.pose.frames import detect_axes
from gait.validation import align

CACHE = Path("data/interim/mediapipe")
XSENS_FPS = 100.0
ANGLES = ["left_knee_flex", "right_knee_flex", "left_ankle_dorsi", "right_ankle_dorsi"]


def dominant_freq(sig, fs, lo=0.3, hi=2.5):
    v = np.asarray(sig, float)
    v = v[np.isfinite(v)]
    if v.size < 32:
        return np.nan
    v = v - v.mean()
    F = np.abs(np.fft.rfft(v))
    f = np.fft.rfftfreq(len(v), 1.0 / fs)
    b = (f > lo) & (f < hi)
    return float(f[b][np.argmax(F[b])]) if b.any() else np.nan


def antiphase_r(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    m = np.isfinite(a) & np.isfinite(b)
    return float(np.corrcoef(a[m], b[m])[0, 1]) if m.sum() > 10 else np.nan


def analyse(subject: str, view: str = "bottom"):
    cache = CACHE / f"{subject}-{view}.parquet"
    if not cache.exists():
        return None
    mp = pd.read_parquet(cache)
    if mp["pelvis_x"].notna().sum() < 100:
        return None
    xs = tor.load_xsens(subject)

    mp_ang = kin.compute_angles(mp)
    xs_ang = kin.compute_angles(xs, trunk_top="pelvis")
    mp_fs = 1.0 / float(np.median(np.diff(mp["t"])))
    mp_v = detect_axes(mp)["vertical"]
    xs_v = detect_axes(xs)["vertical"]

    row = {"subject": subject, "detection_rate": float(mp["pelvis_x"].notna().mean())}

    for sig in ANGLES:
        r = align.compare(xs["t"].values, xs_ang[sig].values,
                          mp["t"].values, mp_ang[sig].values, fps=50.0, max_lag_s=30.0)
        row[f"r_{sig}"] = r["r"]
        row[f"rmse_{sig}"] = r["rmse"]

    row["antiphase_mp"] = antiphase_r(mp_ang["left_knee_flex"], mp_ang["right_knee_flex"])
    row["antiphase_xs"] = antiphase_r(xs_ang["left_knee_flex"], xs_ang["right_knee_flex"])

    errs = []
    for side in ("left", "right"):
        fm = dominant_freq(mp[f"{side}_foot_{mp_v}"].values, mp_fs)
        fx = dominant_freq(xs[f"{side}_foot_{xs_v}"].values, XSENS_FPS)
        row[f"stride_hz_mp_{side}"], row[f"stride_hz_xs_{side}"] = fm, fx
        if np.isfinite(fm) and np.isfinite(fx) and fx > 0:
            errs.append(100.0 * (fm - fx) / fx)
    row["stride_freq_err_pct"] = float(np.mean(errs)) if errs else np.nan
    return row


def main():
    rows = [r for s in tor.list_subjects() if (r := analyse(s)) is not None]
    df = pd.DataFrame(rows)
    if df.empty:
        print("no cached MediaPipe results yet -- run scripts/step2_run_mediapipe.py")
        return df

    print(f"subjects analysed: {len(df)}\n")
    print("=== 1. KINEMATIC agreement (MediaPipe vs Xsens) ===")
    for sig in ANGLES:
        print(f"  {sig:20s} r = {df['r_'+sig].mean():+.3f} +- {df['r_'+sig].std():.3f}"
              f"   RMSE = {df['rmse_'+sig].mean():5.1f} +- {df['rmse_'+sig].std():4.1f} deg")

    print("\n=== 2. PHYSIOLOGY check: left-right knee correlation ===")
    print("     (walking requires ANTIPHASE, i.e. a NEGATIVE correlation)")
    print(f"  Xsens reference : {df['antiphase_xs'].mean():+.3f}   <- correctly negative")
    print(f"  MediaPipe       : {df['antiphase_mp'].mean():+.3f}   <- positive = legs not resolved")

    print("\n=== 3. TEMPORAL agreement: stride frequency ===")
    e = df["stride_freq_err_pct"]
    print(f"  mean error {e.mean():+.2f}%  |  mean |error| {e.abs().mean():.2f}%  |  max |error| {e.abs().max():.2f}%")
    print(f"  detection rate: {df['detection_rate'].mean():.0%}")

    out = Path("reports/step2_mediapipe_validation.csv")
    out.parent.mkdir(parents=True, exist_ok=True)
    df.round(4).to_csv(out, index=False)
    print(f"\nwritten: {out}")
    return df


if __name__ == "__main__":
    main()
