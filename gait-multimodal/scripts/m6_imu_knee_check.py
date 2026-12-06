"""Milestone 6, part 2: does eq. (27)-(28) reproduce the suit's own knee angle?

Shank and thigh tilt are computed from the segment orientation quaternions
(eq. 27) and subtracted (eq. 28). The comparison value is the Xsens MVN knee
flexion/extension from the same suit. Both come from the same inertial fusion, so
this checks that OUR formulas and conventions are right -- it is an implementation
check, not independent ground truth. Independent truth (Vicon) comes with Kuopio.

Run:  PYTHONPATH=src python scripts/m6_imu_knee_check.py
"""
from __future__ import annotations
import warnings
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
from gait.io import physionet_multimodal as pm
from gait.preprocess import imu
from gait.validation import align

SIDES = ("left", "right")


def knee_from_quats(q_thigh, q_shank):
    f = imu.shared_forward_axis([q_thigh, q_shank])          # one walking plane for both segments
    th_thigh = imu.segment_inclination(q_thigh, forward=f)
    th_shank = imu.segment_inclination(q_shank, forward=f)
    return imu.knee_flexion_from_inclinations(th_shank, th_thigh)


def main():
    rows = []
    for sub, spd in [t for t in pm.list_trials() if 21 <= t[0] <= 59][::3]:   # every 3rd held-out trial
        quat = pm.load_imu_sheet(sub, spd, pm.SHEET_QUATERNION)
        ja = pm.load_imu_sheet(sub, spd, pm.SHEET_JOINT_ANGLES)
        t = quat["t"].to_numpy()
        for s in SIDES:
            S = s.capitalize()
            ours = knee_from_quats(pm.segment_quat(quat, f"{S} Upper Leg"), pm.segment_quat(quat, f"{S} Lower Leg"))
            ref = ja[f"{S} Knee Flexion/Extension"].to_numpy(dtype=float)
            if np.nanmean(ref) < 0:                       # MVN sign convention varies: make flexion positive
                ref = -ref
            r = align.compare(t, ref, t, ours, fps=60.0, max_lag_s=0.3)
            rows.append(dict(subject=sub, speed=spd, side=s, r=r["r"], rmse=r["rmse"], bias=r["bias"],
                             rom_ref=np.ptp(np.nanpercentile(ref, [2, 98])), rom_ours=np.ptp(np.nanpercentile(ours, [2, 98]))))
    df = pd.DataFrame(rows)
    df.round(3).to_csv("reports/m6_imu_knee_check.csv", index=False)
    print(f"{len(df)} legs from {df['subject'].nunique()} held-out subjects")
    print(df[["r", "rmse", "bias", "rom_ref", "rom_ours"]].describe().loc[["mean", "std", "min", "50%", "max"]].round(2).to_string())
    print("\nby speed (mean):"); print(df.groupby("speed")[["r", "rmse"]].mean().round(2).to_string())


if __name__ == "__main__":
    main()
