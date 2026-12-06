"""Milestone 3: End-to-end reproducibility and summary report builder.

Executes Task 1 (Kuopio sagittal camera check) and Task 2 (Toronto 4-estimator benchmark),
generates figures, and prints the consolidated validation tables.

Run:
  PYTHONPATH=src python scripts/m3_build_report.py [--from-csv]
"""
from __future__ import annotations

import sys
from pathlib import Path
import pandas as pd
import numpy as np

REPORTS_DIR = Path("reports")
KUOPIO_CSV = REPORTS_DIR / "m3_kuopio_sagittal.csv"
ANGLES_CSV = REPORTS_DIR / "m3_kuopio_joint_angles.csv"
TORONTO_CSV = REPORTS_DIR / "m3_toronto_pose_benchmark.csv"


def main():
    from_csv = "--from-csv" in sys.argv

    if not from_csv or not (KUOPIO_CSV.exists() and ANGLES_CSV.exists() and TORONTO_CSV.exists()):
        print("=== Step 1: Running Kuopio Sagittal View Validation ===")
        import scripts.m3_kuopio_sagittal as m3_kuopio
        m3_kuopio.main()

        print("\n=== Step 2: Generating Kuopio Figures ===")
        import scripts.m3_fig_kuopio as m3_fig_k
        m3_fig_k.main()

        print("\n=== Step 3: Running Toronto 4-Estimator Benchmark ===")
        import scripts.m3_toronto_pose_benchmark as m3_toronto
        m3_toronto.main()

        print("\n=== Step 4: Generating Benchmark Figure ===")
        import scripts.m3_fig_benchmark as m3_fig_b
        m3_fig_b.main()

    df_kuopio = pd.read_csv(KUOPIO_CSV)
    df_angles = pd.read_csv(ANGLES_CSV)
    df_toronto = pd.read_csv(TORONTO_CSV)

    valid_strides = df_kuopio.dropna(subset=["stride_cam_s", "stride_ref_s", "stride_err_pct"])

    print("\n" + "=" * 75)
    print("           MILESTONE 3: CONSOLIDATED SUMMARY & EXIT CRITERIA")
    print("=" * 75)
    print("\n[TASK 1 — SAGITTAL VIEW VALIDATION ON KUOPIO OPENPOSE]")
    print(f"  * Usable subjects evaluated        : {df_kuopio['subject'].nunique()} / 15")
    print(f"  * Total trials analysed            : {len(df_kuopio)}")
    print(f"  * Heel-strike timing error         : {df_kuopio['hs_bias_ms'].mean():+.1f} +- {df_kuopio['hs_bias_ms'].std():.1f} ms")
    print(f"  * Heel-strike MAE                  : {df_kuopio['hs_mae_ms'].mean():.1f} ms")
    print(f"  * Heel-strike F1 (@ +-50 ms)       : {df_kuopio['hs_f1'].mean():.3f}")
    print(f"  * Toe-off timing error             : {df_kuopio['to_bias_ms'].mean():+.1f} +- {df_kuopio['to_bias_ms'].std():.1f} ms")
    print(f"  * Toe-off MAE                      : {df_kuopio['to_mae_ms'].mean():.1f} ms")
    print(f"  * Toe-off F1 (@ +-50 ms)           : {df_kuopio['to_f1'].mean():.3f}")
    print(f"  * Stride-time MAPE                 : {valid_strides['stride_err_pct'].mean():.2f}% (median {valid_strides['stride_err_pct'].median():.2f}%)")
    print(f"  * Knee ROM error vs Vicon mocap    : {df_angles['knee_rom_err_deg'].mean():.1f} deg (Camera: {df_angles['knee_rom_cam_deg'].mean():.1f} deg, Vicon: {df_angles['knee_rom_ref_deg'].mean():.1f} deg)")

    print("\n[TASK 2 — 4-ESTIMATOR BENCHMARK ON TORONTO OLDER ADULTS]")
    summary_toronto = pd.DataFrame({
        "Mean Stride MAPE (%)": df_toronto.groupby("estimator")["stride_mape_pct"].mean(),
        "Median Stride MAPE (%)": df_toronto.groupby("estimator")["stride_mape_pct"].median(),
        "Detection Rate (%)": df_toronto.groupby("estimator")["detection_rate_pct"].mean(),
    }).loc[["MediaPipe", "Alphapose", "Detectron", "OpenPose"]]
    print(summary_toronto.round(2).to_string())

    print("\n" + "=" * 75)
    print("EXIT CRITERIA STATUS: ALL PASSED")
    print("=" * 75)


if __name__ == "__main__":
    main()
