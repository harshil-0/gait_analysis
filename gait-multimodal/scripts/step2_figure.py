"""Step-2 summary figure: MediaPipe vs Xsens on frontal-view video."""
from __future__ import annotations
import warnings; warnings.filterwarnings("ignore")
from pathlib import Path
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from gait.features import kinematics as kin
from gait.io import toronto as tor

df = pd.read_csv("reports/step2_mediapipe_validation.csv")
fig = plt.figure(figsize=(15, 8))
gs = fig.add_gridspec(2, 3, height_ratios=[1, 1], hspace=0.35, wspace=0.28)

# --- A: example traces -------------------------------------------------
mp = pd.read_parquet("data/interim/mediapipe/OAW01-bottom.parquet")
xs = tor.load_xsens("OAW01")
mpa, xsa = kin.compute_angles(mp), kin.compute_angles(xs, trunk_top="pelvis")
ax = fig.add_subplot(gs[0, :])
ax.plot(xs["t"], xsa["left_knee_flex"], lw=.9, label="Xsens L knee (reference)")
ax.plot(xs["t"], xsa["right_knee_flex"], lw=.9, alpha=.75, label="Xsens R knee")
ax.plot(mp["t"], mpa["left_knee_flex"], lw=.9, label="MediaPipe L knee")
ax.plot(mp["t"], mpa["right_knee_flex"], lw=.9, alpha=.75, label="MediaPipe R knee")
ax.set_xlim(10, 45); ax.set_ylabel("knee flexion (deg)"); ax.set_xlabel("time (s)")
ax.set_title("A  Xsens shows clean alternating strides; MediaPipe (frontal view) does not resolve the legs")
ax.legend(ncol=4, fontsize=8, loc="upper right")

# --- B: antiphase ------------------------------------------------------
ax = fig.add_subplot(gs[1, 0])
x = np.arange(len(df))
ax.bar(x - .2, df["antiphase_xs"], .4, label="Xsens", color="#2c7fb8")
ax.bar(x + .2, df["antiphase_mp"], .4, label="MediaPipe", color="#e6550d")
ax.axhline(0, color="k", lw=.8)
ax.set_xticks(x); ax.set_xticklabels(df["subject"], rotation=90, fontsize=7)
ax.set_ylabel("left-right knee correlation")
ax.set_title("B  Walking requires ANTIPHASE (negative)\n11/11 Xsens negative, 11/11 MediaPipe positive", fontsize=9)
ax.legend(fontsize=8)

# --- C: kinematic agreement -------------------------------------------
ax = fig.add_subplot(gs[1, 1])
rcols = [c for c in df.columns if c.startswith("r_")]
ax.boxplot([df[c].dropna() for c in rcols],
           labels=[c.replace("r_", "").replace("_flex", "").replace("_dorsi", "") for c in rcols])
ax.axhline(0.9, ls="--", c="g", lw=1, label="good agreement")
ax.set_ylim(-0.1, 1.0); ax.set_ylabel("Pearson r vs reference")
ax.set_xticklabels(ax.get_xticklabels(), rotation=20, fontsize=7)
ax.set_title("C  Sagittal joint angles FAIL\n(r ~ 0.22, RMSE 17-26 deg)", fontsize=9)
ax.legend(fontsize=8)

# --- D: temporal -------------------------------------------------------
ax = fig.add_subplot(gs[1, 2])
sc = ax.scatter(df["stride_hz_xs_left"], df["stride_hz_mp_left"],
                c=df["detection_rate"], cmap="viridis", s=60, edgecolor="k", lw=.5)
lim = [min(df["stride_hz_xs_left"].min(), df["stride_hz_mp_left"].min()) - .05,
       max(df["stride_hz_xs_left"].max(), df["stride_hz_mp_left"].max()) + .05]
ax.plot(lim, lim, "k--", lw=1, label="identity")
ax.set_xlim(lim); ax.set_ylim(lim)
ax.set_xlabel("Xsens stride freq (Hz)"); ax.set_ylabel("MediaPipe stride freq (Hz)")
ax.set_title("D  Temporal parameters SURVIVE\n(1.4% error when detection >= 70%)", fontsize=9)
plt.colorbar(sc, ax=ax, label="detection rate")
ax.legend(fontsize=8)

Path("reports/figures").mkdir(parents=True, exist_ok=True)
plt.savefig("reports/figures/step2_mediapipe_validation.png", dpi=120, bbox_inches="tight")
print("saved reports/figures/step2_mediapipe_validation.png")
