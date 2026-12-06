"""Milestone 6, part 3: shank-IMU events vs force plates on Kuopio (second dataset).

The detector is run with the settings frozen on PhysioNet (nothing is re-tuned
here), so this is a cross-dataset test: different people, overground instead of
treadmill, 100 Hz instead of 60 Hz, and angular velocity DERIVED from the sensor
orientation because the files contain no gyroscope.

Reference: force-plate stance events from all five plates (eq. 30). Each trial
steps on three consecutive plates with alternating feet, so a trial gives ~3 heel
strikes and ~3 toe offs. Scoring is REFERENCE-DRIVEN: every plate event is matched
to the nearest IMU event of either leg; IMU events that fall on steps with no plate
are not penalised (there is no reference for them), so precision is undefined here
and only timing error and recall are reported.

Clock offset: IMU and mocap start on a shared trigger and are compared AS RECORDED.
An offset cannot be separated from detector delay here (heel strike comes out late
and toe off early, so any single offset would be arbitrary), so the headline numbers
are (a) the as-recorded timing errors and (b) the STANCE-DURATION error, toe-off
error minus heel-strike error for the same step, which cancels any clock offset.

Run:  PYTHONPATH=src python scripts/m6_kuopio_imu_vs_plate.py [--from-csv]
"""
from __future__ import annotations
import sys
import warnings
from pathlib import Path
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
from gait.io import kuopio as ku
from gait.events import imu_events as ie, force_plate_events as fpe
from gait.preprocess import imu

OUT = Path("reports")
MATCH_S = 0.25


def analyse_trial(subject, trial):
    d = ku.load_imu(subject, trial)
    plates = ku.load_plates(subject, trial)
    ev = {}
    for side in ("left", "right"):
        q = d.get(f"{side}_shank", {}).get("quat")
        if q is None or not np.any(q):
            return []
        ev[side] = ie.detect_shank_events(imu.angular_velocity_from_quat(q, ku.IMU_FS), ku.IMU_FS)
    rows = []
    for p, fz in plates["fz"].items():
        c = fpe.contact_events(fz, plates["fs"])
        for kind, ref, att in (("HS", c.hs_s, "hs_s"), ("TO", c.to_s, "to_s")):
            for r in ref:
                best = None
                for side in ("left", "right"):
                    det = getattr(ev[side], att)
                    if det.size:
                        j = int(np.argmin(np.abs(det - r)))
                        if best is None or abs(det[j] - r) < abs(best[0] - r):
                            best = (det[j], side)
                rows.append(dict(subject=subject, trial=trial, plate=p, event=kind, ref_s=r,
                                 imu_s=best[0] if best else np.nan, leg=best[1] if best else None,
                                 error_ms=1000 * (best[0] - r) if best else np.nan))
    return rows


def report(df):
    df = df.copy()
    df["near"] = df["error_ms"].abs() <= 1000 * MATCH_S
    print(f"\nplate events: {len(df)} ({(df.event=='HS').sum()} HS, {(df.event=='TO').sum()} TO) from {df.subject.nunique()} subjects")
    print("\n--- as recorded (shared trigger, no offset removed) ---")
    for kind in ("HS", "TO"):
        k = df[(df.event == kind) & df.near]; allk = df[df.event == kind]
        e = k["error_ms"].to_numpy()
        print(f"  {kind}: matched {len(k)}/{len(allk)} ({100*len(k)/len(allk):.0f}%) | bias {e.mean():6.1f} ms | SD {e.std(ddof=1):5.1f} | MAE {np.abs(e).mean():5.1f} | within +-50 ms {100*(np.abs(e)<=50).mean():.0f}% | within +-100 ms {100*(np.abs(e)<=100).mean():.0f}%")
    # offset-free: stance duration per plate step = (IMU TO - IMU HS) - (plate TO - plate HS)
    w = df[df.near].pivot_table(index=["subject", "trial", "plate"], columns="event", values="error_ms")
    st = (w["TO"] - w["HS"]).dropna()
    print(f"\n--- stance duration (offset-free): IMU minus plate, {len(st)} steps ---")
    print(f"  bias {st.mean():6.1f} ms | SD {st.std(ddof=1):5.1f} | MAE {st.abs().mean():5.1f} | median {st.median():6.1f} | within +-50 ms {100*(st.abs()<=50).mean():.0f}% | within +-100 ms {100*(st.abs()<=100).mean():.0f}%")
    df["speed"] = df["trial"].str.split("_").str[1]
    print("\nby speed (as recorded, matched events): bias ms [MAE ms]")
    g = df[df.near].groupby(["speed", "event"])["error_ms"].agg(["mean", lambda x: np.abs(x).mean()])
    print(g.round(1).unstack().to_string())
    per = df[df.near].groupby(["subject", "event"])["error_ms"].mean().unstack()
    print(f"\nbetween-subject spread of the mean error: HS {per['HS'].min():.0f}..{per['HS'].max():.0f} ms (SD {per['HS'].std():.0f}), TO {per['TO'].min():.0f}..{per['TO'].max():.0f} ms (SD {per['TO'].std():.0f})")
    legs = df[df.near & (df.plate == 3)]
    print("\nleg that matched plate 3 (middle plate), by walking direction (trial prefix):")
    legs = legs.assign(direction=legs["trial"].str[0])
    print(legs[legs.event == "HS"].groupby(["direction", "leg"]).size().unstack(fill_value=0).to_string())


def main():
    if "--from-csv" in sys.argv:
        report(pd.read_csv(OUT / "m6_kuopio_imu_vs_plate.csv"))
        return
    rows = []
    subs = ku.subjects()
    print(f"subjects: {subs}")
    for s in subs:
        n0 = len(rows)
        for t in ku.trials(s):
            try:
                rows += analyse_trial(s, t)
            except Exception as e:                       # one bad file must not stop the run
                print(f"  skipped {s:02d}/{t}: {type(e).__name__}")
        print(f"  subject {s:02d}: {len(rows) - n0} plate events", flush=True)
    df = pd.DataFrame(rows)
    OUT.mkdir(exist_ok=True)
    df.round(2).to_csv(OUT / "m6_kuopio_imu_vs_plate.csv", index=False)
    report(df)


if __name__ == "__main__":
    main()
