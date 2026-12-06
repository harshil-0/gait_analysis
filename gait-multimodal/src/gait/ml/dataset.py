"""Feature and participant definitions for the healthy versus stroke benchmark."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.model_selection import LeaveOneGroupOut

SPEED = ("com_speed_m_s",)
MOTION = (
    "hip_rom_deg", "knee_rom_deg", "ankle_rom_deg", "knee_swing_peak_deg",
    "knee_at_contact_deg", "stride_time_s", "stance_pct",
    "knee_swing_peak_deg_abs_side_difference", "knee_rom_deg_abs_side_difference",
    "stride_time_s_abs_side_difference", "stance_pct_abs_side_difference",
)
EMG = tuple(f"{muscle}_rel_mean" for muscle in ("TA", "GAS", "BF", "RF", "VL", "ST", "ERS"))
OUTCOME = {"able": 0, "stroke": 1}


def load_features(path) -> pd.DataFrame:
    """Read just the prespecified gait variables plus grouping key and outcome."""
    columns = ["participant_id", "group", *SPEED, *MOTION, *EMG]
    df = pd.read_csv(path, usecols=columns)
    ids = df["participant_id"]
    if ids.isna().any() or ids.duplicated().any() or ids.astype(str).str.strip().eq("").any():
        raise ValueError("Expected one row per non-missing participant ID")
    if set(df["group"]) != set(OUTCOME):
        raise ValueError("Expected both able and stroke cohort labels")
    values = df.loc[:, [*SPEED, *MOTION, *EMG]].apply(pd.to_numeric, errors="raise")
    if np.isinf(values).any().any():
        raise ValueError("Infinite gait features are invalid")
    df[values.columns] = values
    return df.loc[:, columns].sort_values("participant_id").reset_index(drop=True)


def loso_splits(df, subject_col="subject"):
    """Yield positional train/test indices, keeping every row of a subject together."""
    return LeaveOneGroupOut().split(df, groups=df[subject_col])
