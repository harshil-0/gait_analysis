"""STEP 1 validation: does our gait engine recover the LABELLED walking speed?

multi-gait-posture trials are named  participantXX_<direction>_<speed>_<location>
where <speed> is the prescribed walking speed in m/s. That label is an
independent ground truth for the whole event-detection + spatiotemporal chain.

Run:  PYTHONPATH=src python scripts/step1_validate.py
"""
from __future__ import annotations
import warnings
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

from gait.io import multi_gait_posture as mgp
from gait.events import vision_events as ve
from gait.features import spatiotemporal as st

FPS = 30.0


def parse_trial_name(name: str):
    """'participant01_straight_0.5_corridor1' -> ('straight', 0.5)."""
    parts = name.split("_")
    if len(parts) < 4:
        return None, None
    try:
        return parts[1], float(parts[2])
    except ValueError:
        return None, None


def main(direction_filter="straight"):
    rows = []
    for tr in mgp.list_trials():
        direction, speed = parse_trial_name(tr.name)
        if direction is None or speed is None:
            continue
        if direction_filter and direction != direction_filter:
            continue
        try:
            sk = mgp.load_skeleton_3d(tr)
            ev = ve.detect(sk, fps=FPS)
            p = st.compute(sk, ev, fps=FPS)
        except Exception:
            continue
        rows.append(dict(
            trial=tr.name, label_speed=speed, est_speed=p["gait_speed_mps"],
            stride_len=p["stride_length_m"], stride_t=p["stride_time_s"],
            cadence=p["cadence_steps_min"], stance_pct=p["left"]["stance_pct"],
            n_strides=p["left"]["n_strides"],
        ))

    df = pd.DataFrame(rows).dropna(subset=["est_speed"])
    print(f"trials analysed ({direction_filter}): {len(df)}\n")

    g = df.groupby("label_speed").agg(
        n=("est_speed", "size"), est_mean=("est_speed", "mean"),
        est_sd=("est_speed", "std"), stride_len=("stride_len", "mean"),
        stride_t=("stride_t", "mean"), cadence=("cadence", "mean"),
        stance=("stance_pct", "mean")).round(3)
    g["err_pct"] = (100 * (g["est_mean"] - g.index) / g.index).round(1)
    print("=== computed vs LABELLED speed ===")
    print(g.to_string())

    r = float(np.corrcoef(df["label_speed"], df["est_speed"])[0, 1])
    mae = float(np.mean(np.abs(df["est_speed"] - df["label_speed"])))
    mape = float(np.mean(np.abs(df["est_speed"] - df["label_speed"]) / df["label_speed"]) * 100)
    print(f"\ncorrelation r : {r:.3f}")
    print(f"MAE           : {mae:.3f} m/s")
    print(f"MAPE          : {mape:.1f}%")
    return df


if __name__ == "__main__":
    main()
