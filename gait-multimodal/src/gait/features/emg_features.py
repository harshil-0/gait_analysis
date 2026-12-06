"""Activation and co-contraction from timestamped EMG envelopes and foot contacts."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.integrate import trapezoid

PHASE_PCT = np.linspace(0, 100, 101)
COCONTRACTION_PAIRS = (("TA", "GM"), ("VL", "ST"))
# Broad bounds for steady adult treadmill walking at the three tested speeds.
STRIDE_S = (0.7, 2.5)
STANCE_FRACTION = (0.35, 0.85)


def stride_cycles(events) -> pd.DataFrame:
    """Define complete ipsilateral cycles with one toe-off and plausible durations."""
    rows = []
    for side, contacts in events.items():
        for i, (start, stop) in enumerate(zip(contacts.hs_s[:-1], contacts.hs_s[1:]), 1):
            inside = contacts.to_s[(contacts.to_s > start) & (contacts.to_s < stop)]
            if len(inside) != 1 or not STRIDE_S[0] <= stop - start <= STRIDE_S[1]:
                continue
            toe_off = inside[0]
            stance = (toe_off - start) / (stop - start)
            if STANCE_FRACTION[0] <= stance <= STANCE_FRACTION[1]:
                rows.append((side, i, start, toe_off, stop))
    return pd.DataFrame(rows, columns=["side", "cycle", "start_s", "toe_off_s", "stop_s"])


def compute(envelopes: pd.DataFrame, scale_v: pd.Series, cycles: pd.DataFrame,
            offsets_s=(0.0,)) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Return channel features, paired overlap and waveforms on common support.

    The input has seconds in 't' and volt envelopes named 'side_muscle'.
    Positive offsets move EMG later on the force timeline. A channel/cycle
    must have contiguous valid support at every requested offset. Using the
    same cycles lets changes in the results reflect the timing perturbation.
    """
    t = envelopes["t"].to_numpy(dtype=float)
    offsets = np.asarray(offsets_s, dtype=float)
    if len(t) < 2 or not np.isfinite(t).all() or np.any(np.diff(t) <= 0):
        raise ValueError("EMG timestamps must be finite and strictly increasing")
    if offsets.ndim != 1 or offsets.size == 0 or not np.isfinite(offsets).all():
        raise ValueError("Provide one or more finite timing offsets")
    if len(np.unique(offsets)) != len(offsets):
        raise ValueError("Timing offsets must be unique")
    gap_limit = 1.5 * np.median(np.diff(t))
    channel_rows, pair_rows, wave_rows = [], [], []

    for stride in cycles.itertuples(index=False):
        duration = stride.stop_s - stride.start_s
        query = stride.start_s + PHASE_PCT[None, :] / 100 * duration - offsets[:, None]
        if query.min() < t[0] or query.max() > t[-1]:
            continue
        first = np.searchsorted(t, query.min(), side="right") - 1
        last = np.searchsorted(t, query.max(), side="left")
        window = slice(first, last + 1)
        if np.any(np.diff(t[window]) > gap_limit):
            continue

        values = envelopes.iloc[window]
        keys = {"side": stride.side, "cycle": stride.cycle, "start_s": stride.start_s,
                "toe_off_s": stride.toe_off_s, "stop_s": stride.stop_s}
        curves = {}
        for channel, scale in scale_v.items():
            side, muscle = channel.split("_", 1)
            if side != stride.side or not np.isfinite(scale) or scale <= 0:
                continue
            y = values[channel].to_numpy(dtype=float)
            if not np.isfinite(y).all() or np.any(y < 0):
                continue
            volts = np.array([np.interp(times, t[window], y) for times in query])
            curves[muscle] = 100 * volts / scale
            peak_phase = PHASE_PCT[np.argmax(volts, axis=1)]
            for j, offset in enumerate(offsets):
                mean_v = trapezoid(volts[j], dx=0.01)
                peak_pct = float(curves[muscle][j].max())
                onset, end = _dominant_burst(curves[muscle][j])
                channel_rows.append({
                    **keys, "offset_s": offset, "muscle": muscle, "scale_p95_v": scale,
                    "peak_v": volts[j].max(), "mean_v": mean_v,
                    "area_v_s": mean_v * duration, "peak_pct_p95": peak_pct,
                    "mean_pct_p95": 100 * mean_v / scale,
                    "peak_phase_pct": peak_phase[j] if np.ptp(volts[j]) > 0 else np.nan,
                    "burst_onset_pct": onset, "burst_offset_pct": end,
                })
            wave_rows.extend((stride.side, stride.cycle, offset, muscle, *curve)
                             for offset, curve in zip(offsets, curves[muscle]))

        for a, b in COCONTRACTION_PAIRS:
            if a not in curves or b not in curves:
                continue
            total = trapezoid(curves[a] + curves[b], axis=1)
            overlap = 200 * trapezoid(np.minimum(curves[a], curves[b]), axis=1)
            for offset, numerator, denominator in zip(offsets, overlap, total):
                pair_rows.append({
                    **keys, "offset_s": offset, "pair": f"{a}/{b}",
                    "overlap_pct": numerator / denominator if denominator > 0 else np.nan,
                })

    channel_features, paired_features = pd.DataFrame(channel_rows), pd.DataFrame(pair_rows)
    waveforms = pd.DataFrame(wave_rows,
                             columns=["side", "cycle", "offset_s", "muscle", *PHASE_PCT])
    return channel_features, paired_features, waveforms


def _dominant_burst(curve: np.ndarray) -> tuple[float, float]:
    """Describe the main half-range burst. A boundary-truncated end is unknown."""
    low, high = np.min(curve), np.max(curve)
    if high == low:
        return np.nan, np.nan
    peak = np.argmax(curve)
    below = np.flatnonzero(curve < (low + high) / 2)
    left, right = below[below < peak], below[below > peak]
    return (PHASE_PCT[left[-1] + 1] if left.size else np.nan,
            PHASE_PCT[right[0]] if right.size else np.nan)
