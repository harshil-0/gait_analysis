"""Same-sample camera / IMU / fused ablation with explicit reference provenance."""
from __future__ import annotations
import numpy as np
import pandas as pd


def ablation_metrics(reference_deg, camera_deg, imu_deg, fused_deg, *, reference_independent=False):
    """Report shared-intersection errors AND each method's available coverage.

    No lag, offset, scale or parameter is fitted here. Inputs must already be
    aligned. reference_independent is an evidence declaration, not a property
    this numerical helper can infer. Synthetic truth is valid for software
    verification only; it does not establish real-data sensor performance.
    """
    if reference_independent is not True:
        raise ValueError('An independent reference must be documented before ablation')
    arrays = [np.asarray(x, dtype=float) for x in (reference_deg,camera_deg,imu_deg,fused_deg)]
    if any(x.ndim != 1 or len(x) != len(arrays[0]) for x in arrays):
        raise ValueError('All inputs must be one-dimensional arrays of matching length')
    reference, *estimates = arrays
    ref_ok = np.isfinite(reference); n_ref = int(ref_ok.sum())
    common = ref_ok & np.isfinite(np.column_stack(estimates)).all(axis=1)
    rows = []
    for method, estimate in zip(('camera','imu','fused'),estimates):
        available = ref_ok & np.isfinite(estimate)
        error = estimate[common] - reference[common]
        available_error = estimate[available] - reference[available]
        rows.append(dict(method=method, reference_samples=n_ref,
            available_samples=int(available.sum()),
            coverage_pct=100*float(available.sum())/n_ref if n_ref else np.nan,
            common_samples=int(common.sum()),
            common_rmse_deg=float(np.sqrt(np.mean(error**2))) if error.size else np.nan,
            common_mae_deg=float(np.mean(np.abs(error))) if error.size else np.nan,
            common_bias_deg=float(np.mean(error)) if error.size else np.nan,
            available_rmse_deg=float(np.sqrt(np.mean(available_error**2))) if available_error.size else np.nan))
    return pd.DataFrame(rows)
