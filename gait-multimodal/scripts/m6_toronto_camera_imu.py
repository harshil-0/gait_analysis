"""Milestone 6, part 4: camera vs inertial suit on Toronto, for BOTH pose estimators.

The same physical event is timed by the camera and by the Xsens suit: the instant
each ankle is at its lowest point (events/camera_events.py). Because it is the same
landmark in both, no definition of "heel strike" has to be agreed.

  camera A  MediaPipe Pose, run by us on the raw video (data/interim/mediapipe)
  camera B  OpenPose, as supplied with the archive (COCO-17 CSVs, per walking pass)
  suit      Xsens joint positions, 100 Hz, 11 of the 14 participants

The video and the suit are separate recordings; their clock lag (seconds) is found
per subject by event hit-counting, using the MediaPipe events (one continuous
series), and applied to both estimators since they share the video clock. Left/right
labels of a pose estimator are matched to the suit's feet per subject by whichever
pairing fits better. Videos are head-on, where knee/ankle ANGLES fail (milestone 2);
this tests whether TIMING survives.

Reported: event-timing error (ms) and stride-time agreement (Bland-Altman), eqs (34), (24).

Run:  PYTHONPATH=src python scripts/m6_toronto_camera_imu.py
"""
from __future__ import annotations
import glob
import warnings
from pathlib import Path
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
from gait.io import toronto as tor
from gait.pose.frames import detect_axes
from gait.events import camera_events as ce
from gait.validation import event_scoring as es
from gait.validation.stats import bland_altman

MP_DIR = Path("data/interim/mediapipe")
OP_DIR = Path("data/external/toronto-older-adults-gait/PoseTracking/Pose Tracking/OpenPose")
OUT = Path("reports")
TOL = 0.15          # s: how close a camera event must be to count as the same event


def suit_events(subject):
    xs = tor.load_xsens(subject)
    ax = detect_axes(xs)["vertical"]
    return {s: ce.lowest_point_events(xs["t"].to_numpy(),
                                      ce.ankle_height(xs[f"{s}_foot_{ax}"].to_numpy(), xs[f"pelvis_{ax}"].to_numpy()))
            for s in ("left", "right")}


def mediapipe_events(subject):
    mp = pd.read_parquet(MP_DIR / f"{subject}-bottom.parquet")
    ax = detect_axes(mp)["vertical"]
    return {s: ce.lowest_point_events(mp["t"].to_numpy(),
                                      ce.ankle_height(mp[f"{s}_foot_{ax}"].to_numpy(), mp[f"pelvis_{ax}"].to_numpy()))
            for s in ("left", "right")}


def openpose_events(subject, mp_events):
    """Supplied OpenPose events in VIDEO time.

    Each CSV is one walking pass whose `time` column restarts near 0.5-0.9 s, so it
    is a pass-relative clock. Every pass is therefore placed in the video by
    matching its events to the MediaPipe events of the same video (pooled over both
    feet, identity-free), keeping only passes where at least half the events find a
    partner. Returns (events per foot, number of passes used, passes found).
    """
    n = int(subject[3:])
    mp_pool = np.sort(np.concatenate([mp_events["left"], mp_events["right"]]))
    out = {"left": [], "right": []}
    used = found = 0
    for f in sorted(glob.glob(str(OP_DIR / f"{n:02d}" / "*bottom*.csv"))):
        found += 1
        o = pd.read_csv(f)
        t = o["time"].to_numpy()
        fs = 1 / np.median(np.diff(t))
        hip = ((o["LHip_y"] + o["RHip_y"]) / 2).to_numpy()
        per = {}
        for s_, c in (("left", "L"), ("right", "R")):
            h = ce.scale_normalise(ce.ankle_height(o[f"{c}Ankle_y"].to_numpy(), hip), fs)
            per[s_] = ce.lowest_point_events(t, h)
        pool = np.sort(np.concatenate([per["left"], per["right"]]))
        if pool.size < 4:
            continue
        lag, hits = es.estimate_lag_events(pool, mp_pool, search_s=80.0, tol_s=0.10)
        if hits < 0.5 * pool.size:
            continue
        used += 1
        for s_ in out:
            out[s_].append(per[s_] + lag)
    return ({s_: np.sort(np.concatenate(v)) if v else np.array([]) for s_, v in out.items()}, used, found)


def clock_lag(cam, suit):
    """Video-to-suit clock lag from the pooled event trains of both feet."""
    pool_c = np.sort(np.concatenate([cam["left"], cam["right"]]))
    pool_s = np.sort(np.concatenate([suit["left"], suit["right"]]))
    return es.estimate_lag_events(pool_c, pool_s)[0]


def score(cam, suit, lag):
    """Timing errors and stride pairs, trying both left/right pairings and keeping the better."""
    best = None
    for swap in (False, True):
        err, strides = [], []
        for cs, ss in (("left", "right" if swap else "left"), ("right", "left" if swap else "right")):
            c = cam[cs] + lag
            s = suit[ss]
            pairs = es.match_events(c, s, max_match_s=TOL)
            err += [(c[i] - s[j]) for i, j in pairs]
            m = {j: i for i, j in pairs}
            for j in range(len(s) - 1):              # two consecutive same-foot suit events, both matched
                if j in m and (j + 1) in m:
                    strides.append((c[m[j + 1]] - c[m[j]], s[j + 1] - s[j]))
        cost = np.median(np.abs(err)) if err else np.inf
        if best is None or cost < best[0]:
            best = (cost, np.array(err), np.asarray(strides, dtype=float).reshape(-1, 2), swap)
    return best[1], best[2], best[3]


def main():
    rows, strides = [], {"MediaPipe": [], "OpenPose": []}
    for sub in tor.list_subjects():
        suit = suit_events(sub)
        mp = mediapipe_events(sub)
        try:
            op, n_used, n_found = openpose_events(sub, mp)
        except Exception:
            op, n_used, n_found = {"left": np.array([]), "right": np.array([])}, 0, 0
        lag = clock_lag(mp, suit)
        for name, cam in (("MediaPipe", mp), ("OpenPose", op)):
            if min(len(cam["left"]), len(cam["right"])) < 3:
                continue
            err, st, swap = score(cam, suit, lag)
            if err.size == 0:
                continue
            rows.append(dict(subject=sub, estimator=name, lag_s=lag, n_cam=len(cam["left"]) + len(cam["right"]),
                             n_suit=len(suit["left"]) + len(suit["right"]), n_matched=len(err), swap=swap,
                             bias_ms=1000 * np.mean(err), sd_ms=1000 * np.std(err, ddof=1),
                             mae_ms=1000 * np.mean(np.abs(err)), within_50=float(np.mean(np.abs(err) <= 0.05)),
                             within_100=float(np.mean(np.abs(err) <= 0.10)), n_strides=len(st)))
            strides[name].append(pd.DataFrame(st, columns=["cam", "suit"]).assign(subject=sub))
        print(f"  {sub}: video->suit lag {lag:+.2f} s | suit events {len(suit['left']) + len(suit['right'])} | OpenPose passes placed {n_used}/{n_found}", flush=True)
    df = pd.DataFrame(rows)
    OUT.mkdir(exist_ok=True)
    df.round(3).to_csv(OUT / "m6_toronto_camera_imu.csv", index=False)
    for name in strides:
        if strides[name]:
            pd.concat(strides[name]).round(4).to_csv(OUT / f"m6_toronto_strides_{name.lower()}.csv", index=False)
    print("\nper-subject event-timing agreement (camera minus suit):")
    print(df[["subject", "estimator", "n_cam", "n_suit", "n_matched", "bias_ms", "sd_ms", "mae_ms", "within_100"]].round(1).to_string(index=False))
    print("\n=== pooled over subjects ===")
    for name in ("MediaPipe", "OpenPose"):
        d = df[df.estimator == name]
        if d.empty:
            continue
        w = d.n_matched.to_numpy()
        st = pd.concat(strides[name])
        ba = bland_altman(st.cam.to_numpy() * 1000, st.suit.to_numpy() * 1000)
        print(f"{name:9s}: {len(d)} subjects, {int(w.sum())} matched events | timing bias {np.average(d.bias_ms, weights=w):5.1f} ms, "
              f"MAE {np.average(d.mae_ms, weights=w):5.1f} ms, within +-100 ms {100 * np.average(d.within_100, weights=w):.0f}%")
        print(f"           stride time: {len(st)} strides | suit {st.suit.mean():.3f} s, camera {st.cam.mean():.3f} s | "
              f"Bland-Altman bias {ba['mean_diff']:.1f} ms, limits {ba['loa_low']:.0f}..{ba['loa_high']:.0f} ms | "
              f"r={np.corrcoef(st.cam, st.suit)[0, 1]:.2f} | mean abs error {1000 * np.abs(st.cam - st.suit).mean():.1f} ms "
              f"({100 * np.mean(np.abs(st.cam - st.suit) / st.suit):.1f}%)")


if __name__ == "__main__":
    main()
