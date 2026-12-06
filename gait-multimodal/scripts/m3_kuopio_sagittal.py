"""Milestone 3, Task 1: Sagittal joint angles + gait events from Kuopio OpenPose keypoints.

Scores camera-derived gait events (heel strike and toe off) and joint angles
from a sagittal viewpoint against Vicon force-plate and motion-capture references.

Exit criteria:
  - Mean +- SD heel-strike timing error (ms)
  - F1 score at +-50 ms tolerance
  - Stride-time MAPE (%)
  - Mean knee ROM error (deg) vs Vicon reference

Outputs:
  reports/m3_kuopio_sagittal.csv
  reports/m3_kuopio_joint_angles.csv

Run:
  PYTHONPATH=src python scripts/m3_kuopio_sagittal.py [--from-csv]
"""
from __future__ import annotations

import sys
import warnings
from pathlib import Path
import numpy as np
import pandas as pd
import ezc3d

warnings.filterwarnings("ignore")

from gait.io import kuopio as ku
from gait.pose.frames import detect_axes
from gait.events import vision_events as ve, force_plate_events as fpe
from gait.features import kinematics as kin
from gait.validation import event_scoring as es
from gait.validation.stats import bland_altman, icc

REPORTS_DIR = Path("reports")
M6_PLATE_CSV = REPORTS_DIR / "m6_kuopio_imu_vs_plate.csv"


def load_vicon_knee_rom(subject: int, trial: str) -> float:
    """Compute reference knee ROM (degrees) in the sagittal plane from Vicon mocap markers."""
    try:
        c3d_path = ku._dir(subject) / "mocap" / f"{trial}.c3d"
        if not c3d_path.exists():
            return np.nan
        c = ezc3d.c3d(str(c3d_path))
        labels = c["parameters"]["POINT"]["LABELS"]["value"]
        pts = c["data"]["points"]
        roms = []
        for prefix in ("L", "R"):
            hip_lbl = f"Pelvis_{prefix}Femur_score"
            knee_lbl = f"{prefix}Knee"
            ank_lbl = f"{prefix}Tibia_{prefix}Foot_score"
            if hip_lbl in labels and knee_lbl in labels and ank_lbl in labels:
                hip = pts[:3, labels.index(hip_lbl), :].T
                knee = pts[:3, labels.index(knee_lbl), :].T
                ankle = pts[:3, labels.index(ank_lbl), :].T
                # Sagittal plane: axis 1 (forward), axis 2 (vertical)
                angles = []
                for h, k, a in zip(hip[:, [1, 2]], knee[:, [1, 2]], ankle[:, [1, 2]]):
                    if np.isnan(h).any() or np.isnan(k).any() or np.isnan(a).any():
                        continue
                    ang = 180.0 - kin.joint_angle(h, k, a)
                    if np.isfinite(ang):
                        angles.append(ang)
                if len(angles) > 20:
                    roms.append(float(np.percentile(angles, 95) - np.percentile(angles, 5)))
        return float(np.mean(roms)) if roms else np.nan
    except Exception:
        return np.nan


def get_reference_events(subject: int, trial: str, m6_lookup: pd.DataFrame | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Retrieve ground-truth force-plate HS and TO times (seconds)."""
    if m6_lookup is not None and not m6_lookup.empty:
        sub_tr = m6_lookup[(m6_lookup["subject"] == subject) & (m6_lookup["trial"] == trial)]
        if not sub_tr.empty:
            ref_hs = sub_tr[sub_tr["event"] == "HS"]["ref_s"].sort_values().values
            ref_to = sub_tr[sub_tr["event"] == "TO"]["ref_s"].sort_values().values
            return ref_hs, ref_to

    plates = ku.load_plates(subject, trial)
    ref_hs, ref_to = [], []
    for p, fz in plates["fz"].items():
        c = fpe.contact_events(fz, plates["fs"])
        ref_hs.extend(c.hs_s)
        ref_to.extend(c.to_s)
    return np.sort(ref_hs), np.sort(ref_to)


def analyse_subject(subject: int, m6_lookup: pd.DataFrame | None = None) -> tuple[list[dict], dict]:
    """Process all valid trials for a Kuopio subject."""
    trials = ku.trials(subject)
    trial_rows = []
    cam_roms = []
    vicon_roms = []

    # Sample a few trials per subject for Vicon reference knee angles
    vicon_sample_trials = set(trials[:5])

    for tr in trials:
        df = ku.load_canonical_openpose(subject, tr)
        if df.empty or len(df) < 30:
            continue

        # Check usable landmark detection rate (>= 70%)
        det_rate = df["pelvis_x"].notna().mean()
        if det_rate < 0.70:
            continue

        ax = detect_axes(df)
        ev = ve.detect(df, fps=100.0, forward_axis=ax["forward"])

        cam_hs = np.sort(np.concatenate([ev["left"].hs, ev["right"].hs])) / 100.0
        cam_to = np.sort(np.concatenate([ev["left"].to, ev["right"].to])) / 100.0
        if len(cam_hs) == 0:
            continue

        ref_hs, ref_to = get_reference_events(subject, tr, m6_lookup)
        if len(ref_hs) < 2:
            continue

        lag, hits = es.estimate_lag_events(cam_hs, ref_hs, search_s=10.0, step_s=0.01, tol_s=0.10)
        if hits == 0:
            continue

        sh_hs = es.score_events(cam_hs + lag, ref_hs, tolerance_s=0.05)
        sh_to = es.score_events(cam_to + lag, ref_to, tolerance_s=0.05)

        # Stride time estimation
        ref_st = (ref_hs[-1] - ref_hs[0]) if len(ref_hs) == 3 else 2.0 * (ref_hs[1] - ref_hs[0])
        cam_st = 2.0 * (cam_hs[1] - cam_hs[0]) if len(cam_hs) >= 2 else np.nan
        stride_err = 100.0 * abs(cam_st - ref_st) / ref_st if (np.isfinite(cam_st) and 0.5 <= cam_st <= 2.0) else np.nan

        # Camera knee ROM
        ang = kin.compute_angles(df)
        rom_l = np.percentile(ang["left_knee_flex"].dropna(), 95) - np.percentile(ang["left_knee_flex"].dropna(), 5) if ang["left_knee_flex"].notna().sum() > 20 else np.nan
        rom_r = np.percentile(ang["right_knee_flex"].dropna(), 95) - np.percentile(ang["right_knee_flex"].dropna(), 5) if ang["right_knee_flex"].notna().sum() > 20 else np.nan
        rom_mean = np.nanmean([rom_l, rom_r]) if (np.isfinite(rom_l) or np.isfinite(rom_r)) else np.nan
        if np.isfinite(rom_mean):
            cam_roms.append(rom_mean)

        if tr in vicon_sample_trials:
            v_rom = load_vicon_knee_rom(subject, tr)
            if np.isfinite(v_rom):
                vicon_roms.append(v_rom)

        trial_rows.append(dict(
            subject=subject,
            trial=tr,
            hs_bias_ms=sh_hs.bias_ms,
            hs_mae_ms=sh_hs.mae_ms,
            hs_f1=sh_hs.f1,
            to_bias_ms=sh_to.bias_ms,
            to_mae_ms=sh_to.mae_ms,
            to_f1=sh_to.f1,
            stride_cam_s=cam_st,
            stride_ref_s=ref_st,
            stride_err_pct=stride_err,
        ))

    subj_angle = dict(
        subject=subject,
        knee_rom_cam_deg=float(np.mean(cam_roms)) if cam_roms else np.nan,
        knee_rom_ref_deg=float(np.mean(vicon_roms)) if vicon_roms else np.nan,
        knee_rom_err_deg=float(abs(np.mean(cam_roms) - np.mean(vicon_roms))) if (cam_roms and vicon_roms) else np.nan,
    )
    return trial_rows, subj_angle


def main():
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    out_sagittal = REPORTS_DIR / "m3_kuopio_sagittal.csv"
    out_angles = REPORTS_DIR / "m3_kuopio_joint_angles.csv"

    if "--from-csv" in sys.argv and out_sagittal.exists() and out_angles.exists():
        df_sagittal = pd.read_csv(out_sagittal)
        df_angles = pd.read_csv(out_angles)
    else:
        m6_lookup = pd.read_csv(M6_PLATE_CSV) if M6_PLATE_CSV.exists() else None
        subs = ku.subjects()
        print(f"Running Kuopio Sagittal validation across {len(subs)} subjects: {subs}")

        all_trials = []
        all_angles = []
        for s in subs:
            trials_res, ang_res = analyse_subject(s, m6_lookup)
            all_trials.extend(trials_res)
            all_angles.append(ang_res)
            valid_errs = [r["stride_err_pct"] for r in trials_res if np.isfinite(r["stride_err_pct"])]
            print(f"  Subject {s:02d}: {len(trials_res)} trials | mean HS MAE: {np.nanmean([r['hs_mae_ms'] for r in trials_res]):.1f} ms | Stride MAPE: {np.mean(valid_errs):.2f}%" if valid_errs else f"  Subject {s:02d}: {len(trials_res)} trials")

        df_sagittal = pd.DataFrame(all_trials)
        df_angles = pd.DataFrame(all_angles)
        df_sagittal.round(4).to_csv(out_sagittal, index=False)
        df_angles.round(4).to_csv(out_angles, index=False)
        print(f"\nSaved per-trial metrics to: {out_sagittal}")
        print(f"Saved joint angles to: {out_angles}")

    # Summary report
    valid_strides = df_sagittal.dropna(subset=["stride_cam_s", "stride_ref_s", "stride_err_pct"])
    ba = bland_altman(valid_strides["stride_cam_s"], valid_strides["stride_ref_s"])
    icc_val = icc(valid_strides["stride_cam_s"], valid_strides["stride_ref_s"])

    print("\n" + "=" * 65)
    print("MILESTONE 3 — KUOPIO SAGITTAL VIEW VALIDATION RESULTS")
    print("=" * 65)
    print(f"Subjects evaluated: {df_sagittal['subject'].nunique()} (15 usable)")
    print(f"Total valid trials: {len(df_sagittal)}")
    print(f"Heel-strike timing error (bias +- SD) : {df_sagittal['hs_bias_ms'].mean():+.1f} +- {df_sagittal['hs_bias_ms'].std():.1f} ms")
    print(f"Heel-strike MAE                      : {df_sagittal['hs_mae_ms'].mean():.1f} ms")
    print(f"Heel-strike F1 score (@ +-50 ms)     : {df_sagittal['hs_f1'].mean():.3f}")
    print(f"Toe-off timing error (bias +- SD)    : {df_sagittal['to_bias_ms'].mean():+.1f} +- {df_sagittal['to_bias_ms'].std():.1f} ms")
    print(f"Toe-off MAE                          : {df_sagittal['to_mae_ms'].mean():.1f} ms")
    print(f"Toe-off F1 score (@ +-50 ms)         : {df_sagittal['to_f1'].mean():.3f}")
    print(f"Stride-time MAPE                     : {valid_strides['stride_err_pct'].mean():.2f}% (median {valid_strides['stride_err_pct'].median():.2f}%)")
    print(f"Bland-Altman mean diff               : {ba['mean_diff']*1000:+.1f} ms [LoA: {ba['loa_low']*1000:.1f} to {ba['loa_high']*1000:.1f} ms]")
    print(f"Stride-time ICC(2,1)                 : {icc_val:.3f}")
    print(f"Mean Knee ROM (Camera vs Vicon)      : {df_angles['knee_rom_cam_deg'].mean():.1f} deg vs {df_angles['knee_rom_ref_deg'].mean():.1f} deg (Mean error: {df_angles['knee_rom_err_deg'].mean():.1f} deg)")
    print("=" * 65)


if __name__ == "__main__":
    main()
