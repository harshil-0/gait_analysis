"""Milestone 3, Task 1 Figures: Bland-Altman and HS F1 bar chart for Kuopio.

Outputs:
  reports/figures/m3_fig_kuopio_ba.png
  reports/figures/m3_fig_kuopio_f1.png

Run:
  PYTHONPATH=src python scripts/m3_fig_kuopio.py
"""
from __future__ import annotations

from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from gait.validation.stats import bland_altman

REPORTS_DIR = Path("reports")
FIG_DIR = REPORTS_DIR / "figures"
CSV_PATH = REPORTS_DIR / "m3_kuopio_sagittal.csv"


def plot_bland_altman(df: pd.DataFrame, out_path: Path):
    """Bland-Altman plot for stride time (camera vs force plate)."""
    valid = df.dropna(subset=["stride_cam_s", "stride_ref_s"]).copy()
    cam = valid["stride_cam_s"].to_numpy() * 1000.0  # ms
    ref = valid["stride_ref_s"].to_numpy() * 1000.0  # ms
    
    mean = (cam + ref) / 2.0
    diff = cam - ref
    ba = bland_altman(cam, ref)
    md = ba["mean_diff"]
    low = ba["loa_low"]
    high = ba["loa_high"]

    plt.figure(figsize=(7, 5), dpi=150)
    plt.scatter(mean, diff, alpha=0.35, color="#1f77b4", edgecolors="none", s=25, label="Trials (N = %d)" % len(diff))
    plt.axhline(md, color="#d62728", linestyle="-", linewidth=1.8, label=f"Mean diff: {md:+.1f} ms")
    plt.axhline(high, color="#2ca02c", linestyle="--", linewidth=1.4, label=f"+1.96 SD: {high:+.1f} ms")
    plt.axhline(low, color="#2ca02c", linestyle="--", linewidth=1.4, label=f"-1.96 SD: {low:+.1f} ms")
    plt.axhline(0, color="gray", linestyle=":", linewidth=0.8)

    plt.title("Kuopio Sagittal View: Camera vs Force-Plate Stride Time", fontsize=12, fontweight="bold", pad=12)
    plt.xlabel("Mean Stride Time (ms)", fontsize=10)
    plt.ylabel("Difference (Camera - Force Plate) [ms]", fontsize=10)
    plt.legend(frameon=True, fontsize=9, loc="upper right")
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close()
    print(f"Saved: {out_path}")


def plot_f1_bar(df: pd.DataFrame, out_path: Path):
    """Bar chart of Heel-Strike F1 score (@ +-50 ms) per subject."""
    per_sub = df.groupby("subject")["hs_f1"].agg(["mean", "std", "count"]).reset_index()
    
    plt.figure(figsize=(9, 4.8), dpi=150)
    x = np.arange(len(per_sub))
    bars = plt.bar(x, per_sub["mean"], yerr=per_sub["std"], capsize=3, color="#2b5c8f", edgecolor="#1a365d", alpha=0.85)

    mean_f1 = df["hs_f1"].mean()
    plt.axhline(mean_f1, color="#d62728", linestyle="--", linewidth=1.5, label=f"Cohort Mean F1: {mean_f1:.3f}")

    plt.title("Kuopio OpenPose Heel-Strike F1 Score (@ ±50 ms tolerance) per Subject", fontsize=12, fontweight="bold", pad=12)
    plt.xlabel("Subject ID", fontsize=10)
    plt.ylabel("Heel-Strike F1 Score", fontsize=10)
    plt.xticks(x, [f"S{s:02d}" for s in per_sub["subject"]], rotation=0)
    plt.ylim(0, 1.05)
    plt.legend(frameon=True, fontsize=9, loc="lower right")
    plt.grid(axis="y", linestyle="--", alpha=0.5)

    for bar, val in zip(bars, per_sub["mean"]):
        if np.isfinite(val):
            plt.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.03, f"{val:.2f}",
                     ha="center", va="bottom", fontsize=7.5, color="#1a365d")

    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close()
    print(f"Saved: {out_path}")


def main():
    if not CSV_PATH.exists():
        print(f"Error: {CSV_PATH} not found. Run scripts/m3_kuopio_sagittal.py first.")
        return

    FIG_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(CSV_PATH)
    plot_bland_altman(df, FIG_DIR / "m3_fig_kuopio_ba.png")
    plot_f1_bar(df, FIG_DIR / "m3_fig_kuopio_f1.png")


if __name__ == "__main__":
    main()
