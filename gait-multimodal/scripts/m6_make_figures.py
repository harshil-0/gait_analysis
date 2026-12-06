"""Milestone 6 figures, drawn from the saved results and the data on disk.

Writes PNGs to reports/figures/:
  m6_fig_events_example.png    one treadmill trial: shank angular velocity, IMU events, force-plate stance
  m6_fig_physionet_errors.png  held-out timing-error histograms (heel strike, toe off)
  m6_fig_kuopio_errors.png     Kuopio timing errors and stance-duration error
  m6_fig_toronto_ba.png        Bland-Altman of stride time, camera vs suit, both estimators
  m6_fig_file_flow.png         how the code files hand data to one another

Run:  PYTHONPATH=src python scripts/m6_make_figures.py
"""
from __future__ import annotations
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")
sys.path.insert(0, "scripts")
from gait.io import physionet_multimodal as pm
from gait.events import imu_events as ie, force_plate_events as fpe
from gait.validation import event_scoring as es
from m6_fig_file_flow import fig_file_flow

OUT = Path("reports/figures")
OUT.mkdir(parents=True, exist_ok=True)
INK, MUTED, ACC, REF, GOOD = "#14202B", "#66727D", "#C4501A", "#2C5A86", "#2D7549"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": INK,
                     "ytick.color": INK, "axes.spines.top": False, "axes.spines.right": False,
                     "figure.dpi": 150, "savefig.dpi": 200})


def fig_events_example():
    sub, spd = next(t for t in pm.list_trials() if t[0] >= 30 and t[1] == "0.75")   # a held-out trial that exists
    side = "left"
    av = pm.load_imu_sheet(sub, spd, pm.SHEET_ANGULAR_VELOCITY)
    fp = pm.load_force_plates(sub, spd)
    e = ie.detect_shank_events(pm.segment_xyz(av, f"{side.capitalize()} Lower Leg"), pm.IMU_FS)
    ref = fpe.contact_events(fp[f"{side}_fz"], fp["fs"])
    t = av["t"].to_numpy()
    lag, _ = es.estimate_offset([(e.hs_s, ref.hs_s)])
    lo, hi = 10.0, 22.0
    fig, ax = plt.subplots(2, 1, figsize=(8.6, 5.2), sharex=True, gridspec_kw={"height_ratios": [2.2, 1]})
    ax[0].plot(t + lag, e.omega_smooth, color=REF, lw=1.3, label="shank angular velocity (smoothed)")
    ax[0].axhline(ie.DEFAULT_THRESHOLD_DPS, color=MUTED, ls=":", lw=1)
    ax[0].text(hi - 0.1, ie.DEFAULT_THRESHOLD_DPS + 12, "peak threshold 100 deg/s", ha="right", color=MUTED, fontsize=8)
    for k, x in enumerate(e.mid_swing_s + lag):
        ax[0].plot(x, np.interp(x, t + lag, e.omega_smooth), "o", color=INK, ms=4, label="mid-swing peak" if k == 0 else None)
    ax[0].plot(e.to_s + lag, np.interp(e.to_s + lag, t + lag, e.omega_smooth), "v", color=ACC, ms=7, label="IMU toe off")
    ax[0].plot(e.hs_s + lag, np.interp(e.hs_s + lag, t + lag, e.omega_smooth), "^", color=GOOD, ms=7, label="IMU heel strike")
    ax[0].set_ylim(-210, 440); ax[0].set_ylabel("deg/s"); ax[0].legend(loc="upper left", ncol=4, frameon=False, fontsize=8)
    ax[0].set_title(f"One treadmill trial (subject {sub}, {spd} m/s, {side} leg): IMU events against the force plate", fontsize=10, loc="left")
    tf = np.arange(len(fp[f"{side}_fz"])) / fp["fs"]
    fz, _ = fpe.baseline_correct(fp[f"{side}_fz"])
    ax[1].plot(tf, fz, color=MUTED, lw=0.9)
    ax[1].axhline(fpe.DEFAULT_THRESHOLD_N, color=MUTED, ls=":", lw=1)
    for h, o in zip(ref.hs_s, ref.to_s):
        ax[1].axvline(h, color=GOOD, lw=1); ax[1].axvline(o, color=ACC, lw=1)
        ax[1].axvspan(h, o, color=MUTED, alpha=0.12)
    ax[1].set_ylabel("plate force (N)"); ax[1].set_xlabel("time (s)  -  IMU shifted by its estimated clock offset")
    ax[1].set_ylim(-60, 760)
    ax[1].text(hi - 0.05, 700, "green = plate heel strike   orange = plate toe off   grey = stance", fontsize=8, color=MUTED, ha="right")
    ax[1].set_xlim(lo, hi)
    fig.tight_layout(); fig.savefig(OUT / "m6_fig_events_example.png"); plt.close(fig)


def fig_physionet_errors():
    import m6_imu_vs_forceplate as m
    hs, to = [], []
    for sub, spd in [t for t in pm.list_trials() if t[0] > m.DEV_MAX_SUBJECT]:
        row, scores, _ = m.analyse_trial(sub, spd)
        hs += [x.errors_s for x in scores[("hs", "aligned")]]
        to += [x.errors_s for x in scores[("to", "aligned")]]
    hs, to = 1000 * np.concatenate(hs), 1000 * np.concatenate(to)
    fig, ax = plt.subplots(1, 2, figsize=(8.6, 3.2), sharey=True)
    bins = np.arange(-200, 201, 10)
    for a, e, name, c in ((ax[0], hs, "Heel strike", GOOD), (ax[1], to, "Toe off", ACC)):
        a.hist(e, bins=bins, color=c, alpha=0.85)
        a.axvline(0, color=INK, lw=1)
        a.axvline(np.mean(e), color=INK, ls="--", lw=1)
        a.set_title(f"{name}: bias {np.mean(e):.0f} ms, mean abs error {np.mean(np.abs(e)):.0f} ms", fontsize=9, loc="left")
        a.set_xlabel("IMU minus force plate (ms)")
    ax[0].set_ylabel("events")
    fig.suptitle("PhysioNet, held-out subjects 21-59, clock offset removed per trial", fontsize=9, x=0.01, ha="left")
    fig.tight_layout(); fig.savefig(OUT / "m6_fig_physionet_errors.png"); plt.close(fig)


def fig_kuopio_errors():
    df = pd.read_csv("reports/m6_kuopio_imu_vs_plate.csv")
    df = df[df.error_ms.abs() <= 250]
    w = df.pivot_table(index=["subject", "trial", "plate"], columns="event", values="error_ms")
    st = (w["TO"] - w["HS"]).dropna()
    fig, ax = plt.subplots(1, 3, figsize=(9.2, 3.2), sharey=True)
    bins = np.arange(-250, 251, 10)
    for a, e, name, c in ((ax[0], df[df.event == "HS"].error_ms, "Heel strike", GOOD),
                          (ax[1], df[df.event == "TO"].error_ms, "Toe off", ACC),
                          (ax[2], st, "Stance duration", REF)):
        a.hist(e, bins=bins, color=c, alpha=0.85)
        a.axvline(0, color=INK, lw=1); a.axvline(np.mean(e), color=INK, ls="--", lw=1)
        a.set_title(f"{name}\nbias {np.mean(e):.0f} ms, SD {np.std(e, ddof=1):.0f} ms", fontsize=9, loc="left")
        a.set_xlabel("IMU minus force plate (ms)")
    ax[0].set_ylabel("events / steps")
    fig.tight_layout(); fig.savefig(OUT / "m6_fig_kuopio_errors.png"); plt.close(fig)


def fig_toronto_ba():
    fig, ax = plt.subplots(1, 2, figsize=(8.6, 3.5), sharey=True)
    for a, name, c in ((ax[0], "mediapipe", ACC), (ax[1], "openpose", REF)):
        s = pd.read_csv(f"reports/m6_toronto_strides_{name}.csv")
        mean = 1000 * (s.cam + s.suit) / 2
        diff = 1000 * (s.cam - s.suit)
        bias, sd = diff.mean(), diff.std(ddof=1)
        a.scatter(mean, diff, s=14, color=c, alpha=0.7)
        a.axhline(bias, color=INK, lw=1)
        for k in (-1.96, 1.96):
            a.axhline(bias + k * sd, color=MUTED, ls="--", lw=1)
        a.axhline(0, color=MUTED, lw=0.5)
        a.set_title(f"{name.capitalize()}: {len(s)} strides, bias {bias:.0f} ms, limits {bias - 1.96 * sd:.0f} to {bias + 1.96 * sd:.0f} ms", fontsize=8.5, loc="left")
        a.set_xlabel("mean of camera and suit stride time (ms)")
    ax[0].set_ylabel("camera minus suit (ms)")
    fig.tight_layout(); fig.savefig(OUT / "m6_fig_toronto_ba.png"); plt.close(fig)


if __name__ == "__main__":
    for f in (fig_file_flow, fig_events_example, fig_kuopio_errors, fig_toronto_ba, fig_physionet_errors):
        f()
        print("wrote", f.__name__)
