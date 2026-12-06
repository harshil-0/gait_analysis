"""Causal complementary fusion of a calibrated scalar joint angle.

Milestone 9, project equation 33. Inputs must already describe the SAME joint,
plane, sign, zero and clock. A raw sensor-axis gyro channel is not a joint rate.
This module does not estimate calibration, fit an offset to a reference, or
claim that public-data inputs meet those requirements.
"""
from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Mapping
import numpy as np
import pandas as pd


@dataclass(frozen=True)
class FusionResult:
    angle_deg: np.ndarray
    valid: np.ndarray
    mode: np.ndarray
    alpha: np.ndarray


def _vector(value, name, length=None):
    out = np.asarray(value, dtype=float)
    if out.ndim != 1 or (length is not None and len(out) != length):
        raise ValueError(f"{name} must be a one-dimensional array of matching length")
    return out


def _time(value, name):
    out = _vector(value, name)
    if not np.isfinite(out).all() or np.any(np.diff(out) <= 0):
        raise ValueError(f"{name} must be finite and strictly increasing, without duplicates")
    return out


def _positive(value, name):
    try:
        scalar = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be finite and positive") from None
    if isinstance(value, (bool, np.bool_)) or np.ndim(value) != 0 or not np.isfinite(scalar) or scalar <= 0:
        raise ValueError(f"{name} must be finite and positive")
    return scalar


def _mask(value, length, name):
    if value is None:
        return np.ones(length, dtype=bool)
    out = np.asarray(value)
    if out.ndim != 1 or len(out) != length or out.dtype.kind != 'b':
        raise ValueError(f"{name} must be a boolean vector of matching length")
    return out


def complementary_filter(t, camera_angle_deg, joint_rate_deg_s, *, tau_s=0.5,
                         camera_valid=None, imu_valid=None, initial_angle_deg=None,
                         max_imu_gap_s=0.1, max_coast_s=0.5) -> FusionResult:
    """Fuse on an explicitly aligned time grid; rates apply to (t[n-1], t[n]].

    prediction[n] = estimate[n-1] + joint_rate[n] * dt
    alpha = tau / (tau + dt)
    estimate[n] = alpha * prediction[n] + (1-alpha) * camera[n]

    A valid camera sample initializes/resets an unavailable state. Otherwise a
    finite caller-supplied initial angle is required to start IMU integration.
    Camera gaps coast only up to max_coast_s since the last accepted correction
    (or explicit initialization). An invalid rate or an excessive IMU interval
    breaks propagation; future samples cannot integrate across that break.
    Angles are unwrapped anatomical degrees, NOT circular compass headings.
    """
    t = _time(t, 't')
    n = len(t)
    camera = _vector(camera_angle_deg, 'camera_angle_deg', n)
    rate = _vector(joint_rate_deg_s, 'joint_rate_deg_s', n)
    tau = _positive(tau_s, 'tau_s')
    max_dt = _positive(max_imu_gap_s, 'max_imu_gap_s')
    coast = _positive(max_coast_s, 'max_coast_s')
    if initial_angle_deg is not None and not np.isfinite(initial_angle_deg):
        raise ValueError('initial_angle_deg must be finite or None')
    cv = _mask(camera_valid, n, 'camera_valid') & np.isfinite(camera)
    iv = _mask(imu_valid, n, 'imu_valid') & np.isfinite(rate)
    angle = np.full(n, np.nan)
    alpha = np.full(n, np.nan)
    mode = np.full(n, 'uninitialized', dtype=object)
    state = np.nan
    last_correction = np.nan
    for i in range(n):
        if i == 0:
            if cv[i]:
                state = camera[i]; last_correction = t[i]; mode[i] = 'camera_init'
            elif initial_angle_deg is not None:
                state = float(initial_angle_deg); last_correction = t[i]; mode[i] = 'explicit_init'
        else:
            dt = t[i] - t[i-1]
            can_predict = np.isfinite(state) and iv[i] and dt <= max_dt + 1e-12
            if can_predict:
                prediction = state + rate[i] * dt
                if cv[i]:
                    a = tau / (tau + dt)
                    state = a * prediction + (1-a) * camera[i]
                    alpha[i] = a; last_correction = t[i]; mode[i] = 'fused'
                elif t[i] - last_correction <= coast + 1e-12:
                    state = prediction; alpha[i] = 1.; mode[i] = 'imu_coast'
                else:
                    state = np.nan; mode[i] = 'camera_timeout'
            elif cv[i]:
                state = camera[i]; last_correction = t[i]; mode[i] = 'camera_reset'
            else:
                state = np.nan
                mode[i] = 'imu_gap' if dt > max_dt + 1e-12 or not iv[i] else 'uninitialized'
        angle[i] = state
    return FusionResult(angle, np.isfinite(angle), mode, alpha)


def hold_camera_to_grid(camera_t, camera_angle_deg, grid_t, *, valid=None,
                        max_age_s=0.12):
    """Use only the newest past camera sample; never bridge an invalid detection.

    Returns held angles and their age. Missing/stale values stay NaN. Samples
    strictly after a grid time are never read, so this preparation is causal.
    """
    ct = _time(camera_t, 'camera_t'); grid = _time(grid_t, 'grid_t')
    camera = _vector(camera_angle_deg, 'camera_angle_deg', len(ct))
    ok = _mask(valid, len(ct), 'valid') & np.isfinite(camera)
    max_age = _positive(max_age_s, 'max_age_s')
    held = np.full(len(grid), np.nan); age = np.full(len(grid), np.nan)
    if len(ct) == 0:
        return held, age
    index = np.searchsorted(ct, grid, side='right') - 1
    present = index >= 0
    age[present] = grid[present] - ct[index[present]]
    usable = present.copy()
    usable[present] &= ok[index[present]] & (age[present] <= max_age + 1e-12)
    held[usable] = camera[index[usable]]
    return held, age


def fuse_kinematics(vision, imu, cfg):
    """DataFrame adapter on the IMU timeline, with explicit provenance gates.

    vision columns: t, angle_deg, optional boolean valid.
    imu columns: t, joint_rate_deg_s, optional boolean valid.
    cfg must explicitly set calibration_verified and synchronization_verified
    to True. These declarations require external evidence; the filter cannot
    establish them. The remaining keys match complementary_filter, with
    max_camera_age_s controlling causal sample hold (default 0.12 s).
    """
    allowed={'calibration_verified','synchronization_verified','tau_s','max_imu_gap_s',
             'max_coast_s','initial_angle_deg','max_camera_age_s'}
    if not isinstance(cfg, Mapping) or set(cfg)-allowed:
        raise ValueError('cfg must contain only documented fusion configuration keys')
    for field in ('calibration_verified', 'synchronization_verified'):
        if cfg.get(field) is not True:
            raise ValueError(f'{field}=True with documented evidence is required')
    if not isinstance(vision, pd.DataFrame) or not isinstance(imu, pd.DataFrame):
        raise ValueError('vision and imu must be DataFrames')
    for frame, columns in [(vision, ('t','angle_deg')), (imu, ('t','joint_rate_deg_s'))]:
        if not set(columns).issubset(frame.columns):
            raise ValueError(f'missing required columns {columns}')
    t = _time(imu['t'], 'imu.t')
    held, age = hold_camera_to_grid(vision['t'], vision['angle_deg'], t,
        valid=vision['valid'] if 'valid' in vision else None,
        max_age_s=cfg.get('max_camera_age_s', 0.12))
    arguments = {key:cfg[key] for key in ('tau_s','max_imu_gap_s','max_coast_s','initial_angle_deg') if key in cfg}
    result = complementary_filter(t, held, imu['joint_rate_deg_s'],
        imu_valid=imu['valid'] if 'valid' in imu else None, **arguments)
    return pd.DataFrame({'t':t, 'camera_angle_deg':held,
        'joint_rate_deg_s':imu['joint_rate_deg_s'].to_numpy(dtype=float),
        'fused_angle_deg':result.angle_deg, 'valid':result.valid,
        'mode':result.mode, 'alpha':result.alpha, 'camera_age_s':age})


def fuse_features(*feature_frames):  # concat per stride for ML  # TODO
    raise NotImplementedError
