"""Metrics for measured depth reconstruction, with explicit attempted counts."""
from __future__ import annotations
import numpy as np
import pandas as pd


def summarize_points(points: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    """One record per group, including groups with no valid measurements.

    Euclidean MAE means mean Euclidean distance (not mean absolute XYZ).
    No reference-dependent rejection or winsorization is performed.
    """
    rows = []
    for key, group in points.groupby(keys, sort=True, observed=True):
        if len(keys) == 1:
            key = (key,) if not isinstance(key, tuple) else key
        row = dict(zip(keys, key))
        valid = group[group.valid]
        n = len(valid)
        row.update(attempted=len(group), valid=n, coverage_pct=100*n/len(group))
        for reason in ("out_of_image", "invalid_depth", "missing_frame", "nonfinite_pixel", "invalid_reference"):
            row[f"n_{reason}"] = int((group.reason == reason).sum())
        e = valid.error_mm.to_numpy()
        row.update(mean_error_mm=float(e.mean()) if n else np.nan,
                   median_error_mm=float(np.median(e)) if n else np.nan,
                   rmse_mm=float(np.sqrt(np.mean(e**2))) if n else np.nan,
                   p95_error_mm=float(np.percentile(e, 95)) if n else np.nan)
        for axis in "xyz":
            delta = valid[f"delta_{axis}_mm"].to_numpy()
            row[f"bias_{axis}_mm"] = float(delta.mean()) if n else np.nan
            row[f"rmse_{axis}_mm"] = float(np.sqrt(np.mean(delta**2))) if n else np.nan
        rows.append(row)
    return pd.DataFrame(rows)
