"""Milestone 3, Task 2 Figure: 4-estimator benchmark grouped bar chart.

Outputs:
  reports/figures/m3_fig_pose_benchmark.png

Run:
  PYTHONPATH=src python scripts/m3_fig_benchmark.py
"""
from __future__ import annotations

from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

REPORTS_DIR = Path("reports")
FIG_DIR = REPORTS_DIR / "figures"
CSV_PATH = REPORTS_DIR / "m3_toronto_pose_benchmark.csv"

COLORS = {
    "MediaPipe": "#3b82f6",  # Blue
    "Alphapose": "#10b981",  # Green / Emerald
    "Detectron": "#f59e0b",  # Amber / Orange
    "OpenPose": "#8b5cf6",   # Purple
}


def main():
    if not CSV_PATH.exists():
        print(f"Error: {CSV_PATH} not found. Run scripts/m3_toronto_pose_benchmark.py first.")
        return

    FIG_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(CSV_PATH)

    subjects = sorted(df["subject"].unique())
    estimators = ["MediaPipe", "Alphapose", "Detectron", "OpenPose"]
    
    n_subs = len(subjects)
    n_ests = len(estimators)
    
    x = np.arange(n_subs)
    width = 0.18

    plt.figure(figsize=(11, 5.5), dpi=150)

    for i, est in enumerate(estimators):
        sub_df = df[df["estimator"] == est].set_index("subject")
        vals = [sub_df.loc[s, "stride_mape_pct"] if s in sub_df.index else 0.0 for s in subjects]
        offset = (i - (n_ests - 1) / 2) * width
        plt.bar(x + offset, vals, width, label=est, color=COLORS.get(est, "#666666"), alpha=0.9, edgecolor="black", linewidth=0.5)

    plt.title("Toronto Older Adults Dataset: 4-Estimator Stride-Time MAPE (%) vs Xsens Suit", fontsize=12, fontweight="bold", pad=12)
    plt.xlabel("Participant", fontsize=10)
    plt.ylabel("Stride-Time MAPE (%)", fontsize=10)
    plt.xticks(x, subjects, fontsize=9)
    plt.legend(title="Pose Estimator", frameon=True, fontsize=9, loc="upper right")
    plt.grid(axis="y", linestyle="--", alpha=0.5)
    plt.ylim(0, max(df["stride_mape_pct"]) + 2.0)

    out_path = FIG_DIR / "m3_fig_pose_benchmark.png"
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close()
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    main()
