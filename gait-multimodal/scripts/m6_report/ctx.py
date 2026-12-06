"""Numbers for the milestone-6 report, read from the saved result files.

Nothing in the report text is typed in by hand if it can be computed here, so the
document cannot drift from the results. Run the analysis scripts first; this module
only reads reports/*.csv.
"""
from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

R = Path("reports")


def _ba(cam, suit):
    d = (cam - suit) * 1000.0
    return float(d.mean()), float(d.mean() - 1.96 * d.std(ddof=1)), float(d.mean() + 1.96 * d.std(ddof=1))


def load() -> dict:
    C: dict = {}

    # ---------------------------------------------------------------- PhysioNet (IMU vs force plates)
    for tag in ("heldout", "dev"):
        s = pd.read_csv(R / f"m6_physionet_summary_{tag}.csv")
        for _, r in s.iterrows():
            key = f"phys_{tag}_{r['event'].lower()}_{r['alignment']}"
            C[key] = {k: float(r[k]) for k in ("n_det", "n_ref", "bias_ms", "sd_ms", "mae_ms", "f1_50ms",
                                                 "f1_100ms", "precision_50", "recall_50")}
    t = pd.read_csv(R / "m6_physionet_trials.csv")
    held, dev = t[~t["dev"]], t[t["dev"]]
    C["phys_n_trials_heldout"], C["phys_n_trials_dev"] = int(len(held)), int(len(dev))
    C["phys_n_subjects_heldout"] = int(held["subject"].nunique())
    C["phys_offset_median"] = float(held["offset_ms"].median())
    C["phys_offset_q1"], C["phys_offset_q3"] = float(held["offset_ms"].quantile(0.25)), float(held["offset_ms"].quantile(0.75))
    C["phys_offset_min"], C["phys_offset_max"] = float(held["offset_ms"].min()), float(held["offset_ms"].max())
    C["phys_swapped_better"] = int((t["n_pairs_swapped"] > t["n_pairs"]).sum())
    C["phys_trials_total"] = int(len(t))

    # ---------------------------------------------------------------- IMU knee angle vs suit
    k = pd.read_csv(R / "m6_imu_knee_check.csv")
    C["knee_n_legs"], C["knee_n_subjects"] = int(len(k)), int(k["subject"].nunique())
    C["knee_r_mean"], C["knee_rmse_mean"], C["knee_rmse_max"] = float(k["r"].mean()), float(k["rmse"].mean()), float(k["rmse"].max())
    C["knee_rmse_median"] = float(k["rmse"].median())
    C["knee_poor"] = int(((k["r"] < 0.9) | (k["rmse"] > 5)).sum())

    # ---------------------------------------------------------------- Kuopio (IMU vs plates)
    d = pd.read_csv(R / "m6_kuopio_imu_vs_plate.csv")
    near = d[d["error_ms"].abs() <= 250]
    C["ku_n_events"], C["ku_n_subjects"] = int(len(d)), int(d["subject"].nunique())
    for ev in ("HS", "TO"):
        e = near[near["event"] == ev]["error_ms"].to_numpy()
        C[f"ku_{ev.lower()}"] = dict(n=int(len(e)), n_all=int((d["event"] == ev).sum()), bias=float(e.mean()), sd=float(e.std(ddof=1)),
                                    mae=float(np.abs(e).mean()), w50=float((np.abs(e) <= 50).mean()), w100=float((np.abs(e) <= 100).mean()))
    w = near.pivot_table(index=["subject", "trial", "plate"], columns="event", values="error_ms")
    st = (w["TO"] - w["HS"]).dropna()
    C["ku_stance"] = dict(n=int(len(st)), bias=float(st.mean()), sd=float(st.std(ddof=1)), mae=float(st.abs().mean()),
                          median=float(st.median()), w100=float((st.abs() <= 100).mean()))
    per = near.groupby(["subject", "event"])["error_ms"].mean().unstack()
    C["ku_hs_subj_min"], C["ku_hs_subj_max"] = float(per["HS"].min()), float(per["HS"].max())
    C["ku_to_subj_min"], C["ku_to_subj_max"] = float(per["TO"].min()), float(per["TO"].max())
    C["ku_leg"] = near.groupby(["event", "leg"])["error_ms"].mean().round(1).to_dict()
    hsd = near[near["event"] == "HS"]
    share = hsd.groupby("subject")["error_ms"].apply(lambda x: float((x < 35).mean()))
    C["ku_early_overall"] = float((hsd["error_ms"] < 35).mean())
    C["ku_early_min"], C["ku_early_max"], C["ku_early_argmax"] = float(share.min()), float(share.max()), int(share.idxmax())
    nz = int((hsd["error_ms"] < 35).sum())
    C["ku_early_from_argmax"] = float(((hsd["subject"] == C["ku_early_argmax"]) & (hsd["error_ms"] < 35)).sum() / max(nz, 1))
    s2 = pd.read_csv(R / "m6_kuopio_stride_time.csv")
    C["ku_stride"] = dict(n=int(len(s2)), subjects=int(s2["subject"].nunique()), ref=float(s2["ref"].mean()), imu=float(s2["imu"].mean()),
                          bias=float(s2["err_ms"].mean()), sd=float(s2["err_ms"].std()), mae=float(s2["err_ms"].abs().mean()),
                          pct=float(s2["pct"].abs().mean()), w50=float((s2["err_ms"].abs() <= 50).mean()))

    # ---------------------------------------------------------------- Toronto (camera vs suit)
    tor = pd.read_csv(R / "m6_toronto_camera_imu.csv")
    for name in ("MediaPipe", "OpenPose"):
        x = tor[tor["estimator"] == name]
        wgt = x["n_matched"].to_numpy()
        s3 = pd.read_csv(R / f"m6_toronto_strides_{name.lower()}.csv")
        bias, lo, hi = _ba(s3["cam"], s3["suit"])
        C[f"tor_{name.lower()}"] = dict(
            subjects=int(len(x)), matched=int(wgt.sum()), bias=float(np.average(x["bias_ms"], weights=wgt)),
            mae=float(np.average(x["mae_ms"], weights=wgt)), w100=float(np.average(x["within_100"], weights=wgt)),
            n_strides=int(len(s3)), suit=float(s3["suit"].mean()), cam=float(s3["cam"].mean()),
            ba_bias=bias, ba_lo=lo, ba_hi=hi, r=float(np.corrcoef(s3["cam"], s3["suit"])[0, 1]),
            mae_stride=float(1000 * (s3["cam"] - s3["suit"]).abs().mean()),
            pct=float(100 * ((s3["cam"] - s3["suit"]).abs() / s3["suit"]).mean()))
    C["tor_lag_min"], C["tor_lag_max"] = float(tor["lag_s"].min()), float(tor["lag_s"].max())

    # ---------------------------------------------------------------- milestone 2 (head-on MediaPipe angles), for context
    m2 = pd.read_csv(R / "step2_mediapipe_validation.csv")
    C["m2_stride_err"] = float(m2["stride_freq_err_pct"].abs().mean())
    return C


if __name__ == "__main__":
    import json
    print(json.dumps(load(), indent=1, default=str)[:3000])
