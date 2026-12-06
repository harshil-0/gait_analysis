"""Reference gait events from a force plate (plan equation 30).

Heel strike is the instant the vertical force first rises above a small
threshold, toe off the instant it falls back below it. Because the plate is the
trusted answer we score both sensors against, this module is deliberately
simple and has no tunable cleverness beyond:

  * baseline correction -- an unloaded plate does not read zero (one plate in
    the PhysioNet set rests near -35 N), so the lowest few percent of the signal
    is taken as the unloaded level and subtracted first;
  * a minimum stance duration, so a brief touch of the foot on the plate edge is
    not counted as a step.

Times are returned in seconds from the start of the recording.
"""
from __future__ import annotations

from dataclasses import dataclass
import numpy as np

DEFAULT_THRESHOLD_N = 20.0     # starting value; configurable
DEFAULT_MIN_STANCE_S = 0.20
DEFAULT_BASELINE_PCT = 5.0


@dataclass
class ContactEvents:
    hs_s: np.ndarray        # heel-strike times (s)
    to_s: np.ndarray        # toe-off times (s)
    baseline_n: float       # unloaded level that was subtracted
    threshold_n: float


def baseline_correct(fz: np.ndarray, pct: float = DEFAULT_BASELINE_PCT) -> tuple[np.ndarray, float]:
    """Subtract the unloaded level, estimated as the median of the lowest `pct`% samples."""
    fz = np.asarray(fz, dtype=float)
    cutoff = np.nanpercentile(fz, pct)
    base = float(np.nanmedian(fz[fz <= cutoff]))
    return fz - base, base


def contact_events(fz, fs: float, threshold_n: float = DEFAULT_THRESHOLD_N,
                   min_stance_s: float = DEFAULT_MIN_STANCE_S,
                   baseline_pct: float = DEFAULT_BASELINE_PCT) -> ContactEvents:
    """Heel strikes and toe offs from a vertical-force trace, eq. (30)."""
    corrected, base = baseline_correct(fz, baseline_pct)
    on = corrected > threshold_n
    edges = np.diff(on.astype(np.int8))
    rises = np.flatnonzero(edges == 1) + 1       # first loaded sample
    falls = np.flatnonzero(edges == -1) + 1      # first unloaded sample

    hs, to = [], []
    for r in rises:
        later = falls[falls > r]
        if later.size == 0:
            continue                              # still loaded at the end: no toe off
        f = later[0]
        if (f - r) / fs >= min_stance_s:
            hs.append(r / fs)
            to.append(f / fs)
    return ContactEvents(np.asarray(hs), np.asarray(to), base, threshold_n)
