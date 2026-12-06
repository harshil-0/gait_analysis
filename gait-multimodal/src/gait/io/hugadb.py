"""Loader for the HuGaDB dataset (Human Gait Database).

HuGaDB provides 6 IMUs (accel+gyro) on right/left foot, shin, thigh, plus
2 EMG channels on the right/left quadriceps, sampled together at ~56.3 Hz.
Two of our three project modalities (IMU + sEMG) in one small, login-free set.

File format (`HGD_vX_ACT_PR_CNT.txt`):
  - a few metadata lines prefixed with '#'
  - a tab-separated header row of column names
  - tab-separated int rows: 36 IMU cols + 2 EMG cols + 1 activity id = 39 cols

Raw units are sensor counts. Documented calibration (MPU-9250, +/-2g, +/-2000 dps):
  accel_g   = raw / 16384.0
  gyro_dps  = raw / 16.4
EMG is uint8 (0-255), no vendor calibration to volts.

Ref: Chereshnev & Kertesz-Farkas, HuGaDB (AIST 2017).
     https://github.com/romanchereshnev/HuGaDB
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import re
import numpy as np
import pandas as pd

SAMPLE_RATE_HZ = 56.3          # mean sampling rate reported for HuGaDB
ACC_COUNTS_PER_G = 16384.0     # +/-2 g over int16
GYRO_COUNTS_PER_DPS = 16.4     # +/-2000 dps over int16

# Segment order as stored: right foot/shin/thigh, then left foot/shin/thigh
_SEGMENTS = ["rf", "rs", "rt", "lf", "ls", "lt"]
IMU_COLUMNS = [f"{sig}_{seg}_{ax}"
               for seg in _SEGMENTS
               for sig in ("acc", "gyro")
               for ax in ("x", "y", "z")]
EMG_COLUMNS = ["emg_r", "emg_l"]
ALL_COLUMNS = IMU_COLUMNS + EMG_COLUMNS + ["act"]

ACTIVITY_NAMES = {
    1: "walking", 2: "running", 3: "going_up", 4: "going_down",
    5: "sitting", 6: "sitting_down", 7: "standing_up", 8: "standing",
    9: "bicycling", 10: "up_by_elevator", 11: "down_by_elevator",
    12: "sitting_in_car",
}


@dataclass
class HuGaDBTrial:
    path: Path
    activity: str | None
    participant: int | None
    counter: int | None
    data: pd.DataFrame          # columns = ALL_COLUMNS (raw counts)


def _parse_filename(path: Path):
    """(HGD|HuGaDB)_vX_ACT_PR_CNT.txt -> (activity, participant, counter).

    v1 encodes one activity per file (ACT e.g. 'walking'); v2 uses continuous
    recordings labelled per-sample and names ACT 'various'.
    """
    m = re.match(r"(?:HGD|HuGaDB)_v\d+_(?P<act>.+)_(?P<pr>\d+)_(?P<cnt>\d+)\.txt$",
                 path.name)
    if not m:
        return None, None, None
    return m["act"], int(m["pr"]), int(m["cnt"])


def load_trial(path: str | Path) -> HuGaDBTrial:
    """Read one HuGaDB .txt file into a HuGaDBTrial (raw sensor counts).

    Robust to the leading '#'-prefixed metadata lines and to whether the file
    ships an explicit column header.
    """
    path = Path(path)
    header_row = None
    with path.open("r", errors="replace") as fh:
        for i, line in enumerate(fh):
            if line.startswith("#"):
                continue
            # first non-'#' line: is it a name header or already data?
            first = line.split("\t")[0].strip()
            header_row = i if not _looks_numeric(first) else None
            break

    if header_row is not None:
        df = pd.read_csv(path, sep="\t", comment="#", header=0)
        df.columns = [c.strip() for c in df.columns]
        if len(df.columns) == len(ALL_COLUMNS):
            df.columns = ALL_COLUMNS      # normalise to our canonical names
    else:
        df = pd.read_csv(path, sep="\t", comment="#", header=None,
                         names=ALL_COLUMNS)

    act, pr, cnt = _parse_filename(path)
    return HuGaDBTrial(path=path, activity=act, participant=pr, counter=cnt, data=df)


def _looks_numeric(tok: str) -> bool:
    try:
        float(tok)
        return True
    except ValueError:
        return False


def to_physical(df: pd.DataFrame) -> pd.DataFrame:
    """Convert raw counts to physical units: accel in g, gyro in deg/s.

    EMG is left as-is (uint8 counts). Returns a new DataFrame.
    """
    out = df.copy()
    for c in df.columns:
        if c.startswith("acc_"):
            out[c] = df[c] / ACC_COUNTS_PER_G
        elif c.startswith("gyro_"):
            out[c] = df[c] / GYRO_COUNTS_PER_DPS
    return out


def add_time_column(df: pd.DataFrame, fs: float = SAMPLE_RATE_HZ) -> pd.DataFrame:
    out = df.copy()
    out.insert(0, "t", np.arange(len(df)) / fs)
    return out


def list_trials(root: str | Path):
    """Return all HuGaDB .txt trial paths under a directory (recursively).

    Matches both v1 (`HGD_v1_*.txt`) and v2 (`HuGaDB_v2_*.txt`) naming.
    """
    root = Path(root)
    return sorted(set(root.rglob("HGD_v*_*.txt")) | set(root.rglob("HuGaDB_v*_*.txt")))
