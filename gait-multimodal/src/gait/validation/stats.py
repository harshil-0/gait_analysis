"""Cross-modal validation: Bland-Altman, ICC, MAE/RMSE, event-timing error."""
from __future__ import annotations
import numpy as np


def bland_altman(a, b) -> dict:
    a, b = np.asarray(a, float), np.asarray(b, float)
    diff = a - b
    return {
        "mean_diff": float(diff.mean()),
        "loa_low": float(diff.mean() - 1.96 * diff.std()),
        "loa_high": float(diff.mean() + 1.96 * diff.std()),
    }


def mae_rmse(a, b) -> dict:
    a, b = np.asarray(a, float), np.asarray(b, float)
    return {"mae": float(np.mean(np.abs(a - b))),
            "rmse": float(np.sqrt(np.mean((a - b) ** 2)))}


def icc(a, b) -> float:
    """Intraclass correlation ICC(2,1): two-way random effects, absolute agreement, single rater."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    valid = np.isfinite(a) & np.isfinite(b)
    a, b = a[valid], b[valid]
    n = len(a)
    if n < 2:
        return np.nan
    k = 2
    Y = np.column_stack([a, b])
    grand_mean = np.mean(Y)
    ss_tot = np.sum((Y - grand_mean) ** 2)
    ss_r = k * np.sum((np.mean(Y, axis=1) - grand_mean) ** 2)
    ms_r = ss_r / (n - 1)
    ss_c = n * np.sum((np.mean(Y, axis=0) - grand_mean) ** 2)
    ms_c = ss_c / (k - 1)
    ss_e = ss_tot - ss_r - ss_c
    ms_e = max(0.0, ss_e / (n - 1))
    denom = ms_r + (k - 1) * ms_e + (k / n) * (ms_c - ms_e)
    return float((ms_r - ms_e) / denom) if denom > 0 else np.nan

