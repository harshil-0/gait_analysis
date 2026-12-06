"""Milestone 6, part 1: shank-IMU gait events scored against force plates.

Dataset: PhysioNet multimodal gait (treadmill, 0.5/0.75/1.0 m/s, Xsens 60 Hz,
force plates 1 kHz). Settings were tuned on subjects 1-20 only
(`m6_tune_imu_events.py`) and frozen; the HEADLINE numbers below are for the
held-out subjects 21-59. Development subjects are reported separately.

Per trial: detect events on each shank (eq. 29), take force-plate contacts as the
reference (eq. 30), estimate ONE clock offset from heel strikes of both legs and
remove it, then score timing error and F1 (eqs. 34-35). An as-recorded score
(no offset removed) is printed too, so the cost of the clock offset is visible.

Run:  PYTHONPATH=src python scripts/m6_imu_vs_forceplate.py
"""
from __future__ import annotations
import warnings
from pathlib import Path
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
from gait.io import physionet_multimodal as pm
from gait.events import imu_events as ie, force_plate_events as fpe
from gait.validation import event_scoring as es

DEV_MAX_SUBJECT = 20
SIDES = ("left", "right")
OUT = Path("reports")


def analyse_trial(subject, speed):
    av = pm.load_imu_sheet(subject, speed, pm.SHEET_ANGULAR_VELOCITY)
    fp = pm.load_force_plates(subject, speed)
    ev, ref = {}, {}
    for s in SIDES:
        ev[s] = ie.detect_shank_events(pm.segment_xyz(av, f"{s.capitalize()} Lower Leg"), pm.IMU_FS)
        ref[s] = fpe.contact_events(fp[f"{s}_fz"], fp["fs"])
    lag, n = es.estimate_offset([(ev[s].hs_s, ref[s].hs_s) for s in SIDES])
    # the same legs paired the wrong way round: is the 'plate 1 = left' assumption sound?
    lag_sw, n_sw = es.estimate_offset([(ev["left"].hs_s, ref["right"].hs_s), (ev["right"].hs_s, ref["left"].hs_s)])
    row = dict(subject=subject, speed=speed, dev=subject <= DEV_MAX_SUBJECT, offset_ms=1000 * lag,
               n_pairs=n, n_pairs_swapped=n_sw)
    scores = {}
    for kind, att in (("hs", "hs_s"), ("to", "to_s")):
        for tag, shift in (("aligned", lag), ("recorded", 0.0)):
            sc = [es.score_events(getattr(ev[s], att) + shift, getattr(ref[s], att)) for s in SIDES]
            scores[(kind, tag)] = sc
    return row, scores, ev


def summarise(rows, scores, tolerances=(0.05, 0.10)):
    out = []
    for kind in ("hs", "to"):
        for tag in ("aligned", "recorded"):
            pooled = []
            for tol in tolerances:
                # re-score at each tolerance from the stored errors
                res = []
                for sc in scores:
                    for x in sc[(kind, tag)]:
                        tp = int(np.sum(np.abs(x.errors_s) <= tol)) if x.errors_s.size else 0
                        res.append(es.EventScore(x.n_det, x.n_ref, x.errors_s, tp, x.n_det - tp, x.n_ref - tp))
                pooled.append(es.pool(res))
            p50, p100 = pooled
            out.append(dict(event=kind.upper(), alignment=tag, n_det=p50.n_det, n_ref=p50.n_ref,
                            bias_ms=p50.bias_ms, sd_ms=p50.sd_ms, mae_ms=p50.mae_ms,
                            f1_50ms=p50.f1, f1_100ms=p100.f1, precision_50=p50.precision, recall_50=p50.recall))
    return pd.DataFrame(out)


def main():
    trials = pm.list_trials()
    print(f"trials with IMU + force plates: {len(trials)}")
    rows, scores = [], []
    for sub, spd in trials:
        r, sc, _ = analyse_trial(sub, spd)
        rows.append(r); scores.append(sc)
    df = pd.DataFrame(rows)
    OUT.mkdir(exist_ok=True)
    df.round(2).to_csv(OUT / "m6_physionet_trials.csv", index=False)

    dev = np.array(df["dev"])
    for name, mask in (("HELD-OUT subjects 21-59 (headline)", ~dev), ("development subjects 1-20", dev)):
        sub_scores = [s for s, m in zip(scores, mask) if m]
        sub_rows = df[mask]
        print(f"\n=== {name}: {int(mask.sum())} trials ===")
        t = summarise(sub_rows, sub_scores)
        print(t.round(3).to_string(index=False))
        t.round(3).assign(group=name.split(' ')[0].lower()).to_csv(OUT / f"m6_physionet_summary_{'heldout' if not mask[0] or name.startswith('HELD') else 'dev'}.csv", index=False)
        o = sub_rows["offset_ms"]
        print(f"IMU-vs-plate clock offset (phase within a stride): median {o.median():.0f} ms, IQR {o.quantile(.25):.0f}..{o.quantile(.75):.0f} ms, range {o.min():.0f}..{o.max():.0f} ms")

    sw = (df["n_pairs_swapped"] > df["n_pairs"]).sum()
    print(f"\nplate-to-leg assumption (plate 1 = left): swapped pairing fits better in {sw} of {len(df)} trials")
    held = df[~dev]
    print("\nheld-out offset by speed (ms, median):", {k: round(v) for k, v in held.groupby('speed')['offset_ms'].median().items()})


if __name__ == "__main__":
    main()
