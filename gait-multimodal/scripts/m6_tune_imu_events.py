"""Tune the shank-gyro settings on a DEVELOPMENT subset only (PhysioNet).

Subjects 1-20 are the development set. Whatever is chosen here is frozen before
`m6_imu_vs_forceplate.py` is run on the held-out subjects 21-59, so the reported
accuracy is not fitted to the data it is reported on.

Per trial the IMU/force-plate clock offset is estimated once from heel strikes of
both legs (`event_scoring.estimate_offset`) and applied to every event, then the
events are scored. Selection criterion: mean F1 of heel strike and toe off.

Run:  PYTHONPATH=src python scripts/m6_tune_imu_events.py
"""
from __future__ import annotations
import itertools, warnings
import numpy as np

warnings.filterwarnings("ignore")
from gait.io import physionet_multimodal as pm
from gait.events import imu_events as ie, force_plate_events as fpe
from gait.validation import event_scoring as es

DEV_MAX_SUBJECT = 20
SIDES = ("left", "right")


def load_trial(subject, speed):
    av = pm.load_imu_sheet(subject, speed, pm.SHEET_ANGULAR_VELOCITY)
    fp = pm.load_force_plates(subject, speed)
    omega = {s: pm.segment_xyz(av, f"{s.capitalize()} Lower Leg") for s in SIDES}
    ref = {s: fpe.contact_events(fp[f"{s}_fz"], fp["fs"]) for s in SIDES}
    return omega, ref


def score_trial(omega, ref, **kw):
    ev = {s: ie.detect_shank_events(omega[s], pm.IMU_FS, **kw) for s in SIDES}
    lag, _ = es.estimate_offset([(ev[s].hs_s, ref[s].hs_s) for s in SIDES])
    hs = [es.score_events(ev[s].hs_s + lag, ref[s].hs_s) for s in SIDES]
    to = [es.score_events(ev[s].to_s + lag, ref[s].to_s) for s in SIDES]
    return lag, hs, to


def main():
    trials = [t for t in pm.list_trials() if t[0] <= DEV_MAX_SUBJECT]
    print(f"development trials: {len(trials)} (subjects 1-{DEV_MAX_SUBJECT}); loading...")
    data = [load_trial(*t) for t in trials]
    print(f"{'sign rule':>9s} {'before':>7s} {'after':>6s} | {'HS F1':>6s} {'HS MAE':>7s} | {'TO F1':>6s} {'TO MAE':>7s} | {'mean F1':>7s}")
    best = None
    for rule, wb, wa in itertools.product(("skew", "stance"), (0.4, 0.5, 0.6, 0.7), (0.3, 0.4, 0.5)):
        res = [score_trial(o, r, polarity_rule=rule, window_before_s=wb, window_after_s=wa) for o, r in data]
        hs = es.pool(x for _, h, _ in res for x in h); to = es.pool(x for _, _, t in res for x in t)
        m = (hs.f1 + to.f1) / 2
        print(f"{rule:>9s} {wb:7.1f} {wa:6.1f} | {hs.f1:6.3f} {hs.mae_ms:7.1f} | {to.f1:6.3f} {to.mae_ms:7.1f} | {m:7.3f}")
        if best is None or m > best[0]:
            best = (m, rule, wb, wa)
    print(f"\nchosen on the development set: polarity_rule={best[1]}, window_before={best[2]} s, window_after={best[3]} s (mean F1 {best[0]:.3f})")


if __name__ == "__main__":
    main()
