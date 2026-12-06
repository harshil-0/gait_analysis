"""Load IMU logs (accel + gyro [+ mag]) into a tidy DataFrame with timestamps."""
from __future__ import annotations
import pandas as pd


def load_imu(path: str) -> pd.DataFrame:
    """Return columns: t, ax, ay, az, gx, gy, gz[, mx, my, mz], sensor_id. TODO."""
    raise NotImplementedError
