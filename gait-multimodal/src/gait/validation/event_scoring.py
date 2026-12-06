"""Score detected gait events against reference events (plan equations 34-35).

Both detectors (camera, IMU) and the reference (force plate) produce event
TIMES in seconds, so they can be compared directly regardless of sample rate.

Matching is one-to-one and nearest-first: every detected event is paired with
the closest still-unpaired reference event within `max_match_s`. Unpaired
detections are false positives, unpaired references false negatives. A pair is a
true positive only if its timing error is within the tolerance W (eq. 35); the
errors of ALL pairs (matched or not by tolerance) feed the bias and spread of
eq. (34), so a detector that is consistently 80 ms late is reported as such
rather than as a string of misses.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import numpy as np

DEFAULT_TOLERANCE_S = 0.050     # W in eq. (35), starting value
DEFAULT_MAX_MATCH_S = 0.250     # how far apart a pair may be and still be paired


@dataclass
class EventScore:
    n_det: int
    n_ref: int
    errors_s: np.ndarray = field(default_factory=lambda: np.array([]))   # det - ref, per pair
    tp: int = 0
    fp: int = 0
    fn: int = 0

    @property
    def bias_ms(self) -> float:
        return float(1000 * np.mean(self.errors_s)) if self.errors_s.size else np.nan

    @property
    def sd_ms(self) -> float:
        return float(1000 * np.std(self.errors_s, ddof=1)) if self.errors_s.size > 1 else np.nan

    @property
    def mae_ms(self) -> float:
        return float(1000 * np.mean(np.abs(self.errors_s))) if self.errors_s.size else np.nan

    @property
    def precision(self) -> float:
        return self.tp / (self.tp + self.fp) if (self.tp + self.fp) else np.nan

    @property
    def recall(self) -> float:
        return self.tp / (self.tp + self.fn) if (self.tp + self.fn) else np.nan

    @property
    def f1(self) -> float:
        p, r = self.precision, self.recall
        return 2 * p * r / (p + r) if np.isfinite(p) and np.isfinite(r) and (p + r) else np.nan


def match_events(det_s, ref_s, max_match_s: float = DEFAULT_MAX_MATCH_S):
    """One-to-one nearest matching. Returns list of (det_index, ref_index)."""
    det = np.asarray(det_s, dtype=float)
    ref = np.asarray(ref_s, dtype=float)
    if det.size == 0 or ref.size == 0:
        return []
    # all candidate pairs within range, closest first
    d = np.abs(det[:, None] - ref[None, :])
    cand = np.argwhere(d <= max_match_s)
    cand = cand[np.argsort(d[cand[:, 0], cand[:, 1]])]
    used_d, used_r, pairs = set(), set(), []
    for i, j in cand:
        if i in used_d or j in used_r:
            continue
        used_d.add(i)
        used_r.add(j)
        pairs.append((int(i), int(j)))
    return pairs


def score_events(det_s, ref_s, tolerance_s: float = DEFAULT_TOLERANCE_S,
                 max_match_s: float = DEFAULT_MAX_MATCH_S) -> EventScore:
    """Timing error (eq. 34) and precision/recall/F1 (eq. 35) of detections vs reference."""
    det = np.asarray(det_s, dtype=float)
    ref = np.asarray(ref_s, dtype=float)
    pairs = match_events(det, ref, max_match_s)
    errs = np.array([det[i] - ref[j] for i, j in pairs])
    tp = int(np.sum(np.abs(errs) <= tolerance_s)) if errs.size else 0
    return EventScore(n_det=int(det.size), n_ref=int(ref.size), errors_s=errs,
                      tp=tp, fp=int(det.size) - tp, fn=int(ref.size) - tp)


def pool(scores) -> EventScore:
    """Combine several EventScore objects (e.g. all trials) into one."""
    scores = list(scores)
    if not scores:
        return EventScore(0, 0)
    return EventScore(
        n_det=sum(s.n_det for s in scores), n_ref=sum(s.n_ref for s in scores),
        errors_s=np.concatenate([s.errors_s for s in scores]) if scores else np.array([]),
        tp=sum(s.tp for s in scores), fp=sum(s.fp for s in scores), fn=sum(s.fn for s in scores))


def _nearest_errors(det_s, ref_s):
    """For each detection, (nearest reference time - detection time), kept if within half a stride."""
    det = np.asarray(det_s, dtype=float)
    ref = np.sort(np.asarray(ref_s, dtype=float))
    if det.size == 0 or ref.size < 2:
        return np.array([])
    half = 0.5 * float(np.median(np.diff(ref)))
    idx = np.clip(np.searchsorted(ref, det), 1, len(ref) - 1)
    cand = np.where(np.abs(det - ref[idx - 1]) < np.abs(det - ref[idx]), ref[idx - 1], ref[idx])
    err = cand - det
    return err[np.abs(err) <= half]


def estimate_offset(pairs) -> tuple[float, int]:
    """Clock offset between two systems, as a phase within one stride (seconds).

    `pairs` is a list of (detected_times, reference_times), e.g. both legs of one
    trial. For every detection the signed distance to the nearest reference event
    is taken; their median is the offset. Add it to the detections to align them.

    Walking is periodic, so an offset of one or more WHOLE strides is
    indistinguishable from none -- and also harmless, because it pairs each
    detection with an equivalent event one stride away. Only the phase within a
    stride matters, which is what this returns. Both legs share the clocks, so
    pooling them makes the estimate steadier.

    Caution when reporting: an offset estimated from heel strikes forces the
    heel-strike BIAS to zero by construction. What remains meaningful is the
    offset itself (system sync + detector delay), the spread of the errors after
    aligning, and the toe-off error relative to heel strike.
    """
    errs = [_nearest_errors(d, r) for d, r in pairs]
    errs = np.concatenate(errs) if errs else np.array([])
    return (float(np.median(errs)) if errs.size else 0.0), int(errs.size)


def estimate_lag_events(det_s, ref_s, search_s: float = 20.0, step_s: float = 0.02,
                        tol_s: float = 0.10):
    """Whole-recording clock lag between two event trains (seconds), by hit counting.

    For independent recorders that did not start together (a camera and an inertial
    suit) the offset can be many seconds. Every lag in +-search_s is tried; the one
    that lands the most detections within tol_s of a reference event wins, and a
    tie goes to the SMALLEST |lag| (periodic gait makes lags one stride apart score
    alike). The winner is refined to the median error of its hits. Add the result
    to the detections to align them. Returns (lag_s, n_hits).
    """
    det = np.asarray(det_s, dtype=float)
    ref = np.sort(np.asarray(ref_s, dtype=float))
    if det.size == 0 or ref.size < 2:
        return 0.0, 0
    best_lag, best_hits = 0.0, -1
    for lag in np.arange(-search_s, search_s + step_s / 2, step_s):
        sh = det + lag
        idx = np.clip(np.searchsorted(ref, sh), 1, len(ref) - 1)
        near = np.minimum(np.abs(sh - ref[idx - 1]), np.abs(sh - ref[idx]))
        hits = int(np.sum(near <= tol_s))
        if hits > best_hits or (hits == best_hits and abs(lag) < abs(best_lag)):
            best_lag, best_hits = float(lag), hits
    sh = det + best_lag
    idx = np.clip(np.searchsorted(ref, sh), 1, len(ref) - 1)
    cand = np.where(np.abs(sh - ref[idx - 1]) < np.abs(sh - ref[idx]), ref[idx - 1], ref[idx])
    err = (cand - sh)[np.abs(cand - sh) <= tol_s]
    return (best_lag + float(np.median(err)) if err.size else best_lag), best_hits
