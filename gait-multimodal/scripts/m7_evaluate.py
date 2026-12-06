"""Build and compare participant-level gait measures from the downloaded MAT cohorts."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from openpyxl import load_workbook

from gait.features import cohort as c
from gait.io import stroke_gait as sg
from gait.viz.plots import joint_angle_curves, gait_asymmetry

matplotlib.use("Agg")
ROOT = Path(__file__).resolve().parents[1]
SIDES = {"able": ("L", "R"), "stroke": ("P", "N")}
SIDE_LABELS = {"L": "left", "R": "right", "P": "paretic", "N": "non_paretic"}
JOINTS = ("pelvis", "hip", "knee", "ankle")
SIGNALS = {**{f"{joint}_deg": (joint.capitalize() + "Angles", "x") for joint in JOINTS},
           **{f"{m}_rel": (m + "norm", None) for m in sg.EMG_CHANNELS}}
MAIN = ("knee_swing_peak_deg", "knee_rom_deg", "stride_time_s", "stance_pct", "com_speed_m_s")
KEY = ["group", "participant_id", "side"]
RESAMPLES = 4000
SEED = 7


def subject_strides(file, events, group, index, side, fps):
    """Keep one output row per provider event row, even when a feature is missing."""
    prefix = f"{side}_"
    start, stop, toe, norm = [events[prefix + name].ravel()
                              for name in ("ICstart", "ICstop", "TO", "TOnorm")]
    dt, stance, toe_delta, valid = c.stride_timing(start, stop, toe, norm, fps)
    participant_id = f"{group}_Sub{index + 1:02d}"
    keys = {"group": group, "participant_id": participant_id, "side": SIDE_LABELS[side]}
    table = pd.DataFrame({
        **keys, "provider_side": side, "stride_index": np.arange(len(start)) + 1,
        "source_trial": events.get(prefix + "Trial", np.full(len(start), np.nan)).ravel(),
        "ic_start_frame": start, "ic_stop_frame": stop, "toe_off_frame": toe,
        "source_toe_off_0_1000": norm, "video_fps": fps,
        "stride_time_s": dt, "stance_pct": stance, "swing_pct": 100 - stance,
        "toe_off_discrepancy_pp": toe_delta, "valid_events": valid,
    })
    com_x = sg.get_signal(file, "CentreOfMass", index, "x", side, "B")
    forward, good = c.signal_rows(com_x, len(start))
    advance_m = (forward[:, -1] - forward[:, 0]) / 1000
    table["com_advance_m"] = np.where(valid & good & (advance_m > 0), advance_m, np.nan)
    table["com_speed_m_s"] = table["com_advance_m"] / dt

    waveforms, shapes = [], []
    raw_knee = None
    for name, (field, axis) in SIGNALS.items():
        raw = sg.get_signal(file, field, index, axis, side, side)
        if name == "knee_deg":
            raw_knee = raw
        is_emg = axis is None
        arr, good = c.signal_rows(raw, len(start), envelope=is_emg)
        if raw.shape != (len(start), sg.NORM_POINTS):
            shapes.append({**keys, "field": field, "event_rows": len(start),
                           "signal_shape": "x".join(map(str, raw.shape))})
        good &= valid
        if good.any():
            waveforms.append({**keys, "signal": name, "strides": int(good.sum()),
                              **dict(enumerate(arr[good].mean(axis=0)))})
        values = arr[good]
        if is_emg:
            table.loc[good, name + "_mean"] = c.envelope_area(values)
            table.loc[good, name + "_peak"] = values.max(axis=1)
            table.loc[good, name + "_peak_phase_pct"] = c.PHASE[values.argmax(axis=1)]
        else:
            joint = name.split("_")[0]
            table.loc[good, f"{joint}_rom_deg"] = np.ptp(values, axis=1)
            table.loc[good, f"{joint}_at_contact_deg"] = values[:, 0]
            table.loc[good, f"{joint}_peak_deg"] = values.max(axis=1)
            if joint == "knee":
                table.loc[good, "knee_swing_peak_deg"] = [
                    c.swing_knee_peak(y, phase) for y, phase in zip(values, stance[good])
                ]
    return table, waveforms, shapes, raw_knee


def read_cohorts(base):
    strides, waveforms, issues, audits, demographics = [], [], [], [], []
    for group, sides in SIDES.items():
        mat = sg.mat_path(group, base)
        demo = sg.subject_table(group, base).rename(columns={"subject": "mat_index"})
        demo["participant_id"] = [f"{group}_Sub{i + 1:02d}" for i in demo["mat_index"]]
        demographics.append(demo)
        with sg.open_file(group, base) as file, mat.with_suffix(".xlsx").open("rb") as source:
            workbook = load_workbook(source, data_only=True, read_only=True)
            for index in range(len(demo)):
                events = sg.get_events(file, index)
                measurement = file[file["Sub"]["meas_char"][index, 0]]
                fps = measurement["VideoFrameRate"][()].item()
                knees = {}
                for side in sides:
                    rows, curves, bad_shapes, knees[side] = subject_strides(
                        file, events, group, index, side, fps)
                    strides.append(rows)
                    waveforms.extend(curves)
                    issues.extend(bad_shapes)
                sheet = workbook[f"Sub{index + 1:02d}"]
                iterator = sheet.iter_rows(values_only=True)
                headers = next(iterator)
                book_rows = list(iterator)
                references = ({"both": np.concatenate(list(knees.values()))}
                              if group == "able" else knees)
                for side, values in references.items():
                    column = "KneeAngles" if side == "both" else f"{side}side_KneeAngles"
                    idx = headers.index(column)
                    book = np.array([row[idx] for row in book_rows[:sg.NORM_POINTS]], dtype=float)
                    if len(book) != sg.NORM_POINTS:
                        raise ValueError(f"Unexpected knee curve length in {sheet.title}")
                    mean = np.nanmean(values, axis=0)
                    common = np.isfinite(mean) & np.isfinite(book)
                    match = np.allclose(mean, book, rtol=0, atol=1e-8, equal_nan=True)
                    if not match:
                        raise ValueError(f"Knee waveform and workbook disagree in {group} {sheet.title} {side}")
                    audits.append({"group": group, "sheet": sheet.title, "provider_side": side,
                                   "finite_phase_points": int(common.sum()),
                                   "max_abs_diff_deg": float(np.max(np.abs(mean[common] - book[common])))})
            workbook.close()
    return (pd.concat(strides, ignore_index=True), pd.DataFrame(waveforms),
            pd.DataFrame(issues), pd.DataFrame(audits), pd.concat(demographics, ignore_index=True))


def aggregate(strides):
    features = [*MAIN, "swing_pct", "com_advance_m"]
    features += [name for name in strides if name.endswith(("_rom_deg", "_at_contact_deg",
                                                            "_peak_deg", "_rel_mean", "_rel_peak"))
                 and name not in features]
    groups = strides.groupby(KEY)
    sides = groups[features].mean().join(groups[features].count().add_suffix("_n"))
    sides = sides.join(groups.size().rename("source_strides")).reset_index()
    wide = sides.pivot(index=["group", "participant_id"], columns="side", values=features)
    people = []
    for group, (a, b) in SIDES.items():
        cohort = wide.loc[group]
        first = cohort.xs(SIDE_LABELS[a], axis=1, level="side")
        second = cohort.xs(SIDE_LABELS[b], axis=1, level="side")
        means = (first + second) / 2
        differences = first.loc[:, MAIN] - second.loc[:, MAIN]
        asymmetric = differences.abs().add_suffix("_abs_side_difference")
        metrics = means.join(asymmetric).join(differences.add_suffix("_signed_side_difference"))
        for feature in ("stride_time_s", "stance_pct"):
            metrics[f"{feature}_asymmetry_index_pct"] = 100 * differences[feature].abs() / means[feature]
        people.append(metrics.assign(group=group).reset_index())
    return sides, pd.concat(people, ignore_index=True)


def mean_contrast(a, b=None):
    """Bootstrap the mean or a difference in independent participant means."""
    a = np.asarray(pd.Series(a).dropna(), dtype=float)
    second = None if b is None else np.asarray(pd.Series(b).dropna(), dtype=float)
    n_second = len(a) if second is None else len(second)
    counts = {"n_first": len(a), "n_second": n_second}
    if not len(a) or not n_second:
        return {"estimate": np.nan, "ci_low": np.nan, "ci_high": np.nan, **counts}
    rng = np.random.default_rng(SEED)
    estimate = a.mean()
    draws = rng.choice(a, (RESAMPLES, len(a)), replace=True).mean(axis=1)
    if second is not None:
        estimate -= second.mean()
        draws -= rng.choice(second, (RESAMPLES, len(second)), replace=True).mean(axis=1)
    lo, hi = np.quantile(draws, [0.025, 0.975])
    return {"estimate": estimate, "ci_low": lo, "ci_high": hi, **counts}


def contrasts(sides, people):
    healthy = people[people.group == "able"].set_index("participant_id")
    stroke = people[people.group == "stroke"].set_index("participant_id")
    paretic = sides[sides.side == "paretic"].set_index("participant_id")
    non_paretic = sides[sides.side == "non_paretic"].set_index("participant_id")
    rows = []
    for metric in MAIN:
        for role, a in (("paretic", paretic), ("non_paretic", non_paretic), ("stroke bilateral", stroke)):
            rows.append({"contrast": f"{role} minus able", "metric": metric,
                         **mean_contrast(a[metric], healthy[metric])})
        rows.append({"contrast": "paretic minus non_paretic, paired", "metric": metric,
                     **mean_contrast(paretic[metric] - non_paretic[metric])})
        name = f"{metric}_abs_side_difference"
        rows.append({"contrast": "stroke minus able, absolute side difference", "metric": metric,
                     **mean_contrast(stroke[name], healthy[name])})
    return pd.DataFrame(rows)


def sensitivity(sides, people, strides):
    healthy = people[people.group == "able"].set_index("participant_id")
    stroke = people[people.group == "stroke"].set_index("participant_id")
    paretic = sides[sides.side == "paretic"].set_index("participant_id")
    # A descriptive sensitivity check within the observed subject-level speed overlap.
    lo = max(healthy.com_speed_m_s.min(), stroke.com_speed_m_s.min())
    hi = min(healthy.com_speed_m_s.max(), stroke.com_speed_m_s.max())
    common_h = healthy[healthy.com_speed_m_s.between(lo, hi)]
    common_s = stroke[stroke.com_speed_m_s.between(lo, hi)]
    rows = []
    for metric in ("knee_swing_peak_deg", "knee_rom_deg", "stance_pct_abs_side_difference"):
        values = paretic[metric] if metric in ("knee_swing_peak_deg", "knee_rom_deg") else stroke[metric]
        rows.append({"check": "observed speed overlap", "metric": metric,
                     "speed_min_m_s": lo, "speed_max_m_s": hi,
                     **mean_contrast(values.reindex(common_s.index), common_h[metric])})
    strict = strides[strides.toe_off_discrepancy_pp <= 1.0]
    side_means = strict.groupby(KEY)[["knee_swing_peak_deg", "stance_pct"]].mean().reset_index()
    strict_healthy = side_means[side_means.group == "able"].pivot(
        index="participant_id", columns="side", values=["knee_swing_peak_deg", "stance_pct"])
    strict_stroke = side_means[side_means.group == "stroke"].pivot(
        index="participant_id", columns="side", values=["knee_swing_peak_deg", "stance_pct"])
    rows.append({"check": "toe-off discrepancy at most 1 pp", "metric": "knee_swing_peak_deg",
                 **mean_contrast(strict_stroke["knee_swing_peak_deg"]["paretic"],
                                 strict_healthy["knee_swing_peak_deg"].mean(axis=1, skipna=False))})
    ss, hh = strict_stroke["stance_pct"], strict_healthy["stance_pct"]
    rows.append({"check": "toe-off discrepancy at most 1 pp", "metric": "stance_pct_abs_side_difference",
                 **mean_contrast((ss.paretic - ss.non_paretic).abs(), (hh.left - hh.right).abs())})
    return pd.DataFrame(rows)


def cohort_curves(waves):
    phase = list(range(sg.NORM_POINTS))
    # Healthy reference contributes one curve per participant using equal available sides.
    healthy = waves[waves.group == "able"].groupby(["signal", "participant_id"])[phase].mean()
    healthy = healthy.reset_index().assign(side="able_bilateral")
    combined = pd.concat([healthy, waves[waves.group == "stroke"]], ignore_index=True)
    groups = combined.groupby(["signal", "side"])
    rows = []
    for key, part in groups:
        mean = part[phase].mean().to_numpy()
        sd = part[phase].std().to_numpy()
        rows.append(pd.DataFrame({"signal": key[0], "side": key[1], "phase_pct": c.PHASE,
                                  "n_participants": len(part), "mean": mean, "sd": sd}))
    return pd.concat(rows, ignore_index=True)


def hashes(paths):
    output = {}
    for path in paths:
        digest = hashlib.sha256()
        with path.open("rb") as file:
            for chunk in iter(lambda: file.read(1024 * 1024), b""):
                digest.update(chunk)
        output[path.name] = digest.hexdigest()
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, default=ROOT / sg.DEFAULT_BASE)
    parser.add_argument("--out", type=Path, default=ROOT / "reports")
    args = parser.parse_args()
    figures = args.out / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    strides, waveforms, shapes, audit, demographics = read_cohorts(args.base)
    sides, people = aggregate(strides)
    effects = contrasts(sides, people)
    checks = sensitivity(sides, people, strides)
    curves = cohort_curves(waveforms)
    outputs = {"stride_features.csv": strides, "side_features.csv": sides,
               "participant_features.csv": people, "participant_metadata.csv": demographics,
               "signal_issues.csv": shapes,
               "workbook_audit.csv": audit, "contrasts.csv": effects, "sensitivity.csv": checks,
               "participant_waveforms.csv.gz": waveforms, "cohort_curves.csv": curves}
    for name, frame in outputs.items():
        frame.to_csv(args.out / f"m7_{name}", index=False, float_format="%.10g")
    joint_angle_curves(curves, figures / "m7_joint_curves.png")
    joint_angle_curves(curves[curves.signal.str.endswith("_rel")], figures / "m7_emg_curves.png",
                   signals=("TA_rel", "GAS_rel"), ylabel="Relative activation")
    gait_asymmetry(people, figures / "m7_asymmetry.png")
    output_paths = [args.out / f"m7_{name}" for name in outputs]
    output_paths.extend(figures / f"m7_{name}.png" for name in ("joint_curves", "emg_curves", "asymmetry"))
    inputs = [path for group in SIDES for path in (sg.mat_path(group, args.base),
              sg.mat_path(group, args.base).with_suffix(".xlsx"))]
    manifest = {"bootstrap_resamples": RESAMPLES, "seed": SEED, "input_sha256": hashes(inputs),
                "source_sha256": hashes([Path(__file__).resolve(), Path(c.__file__), Path(sg.__file__),
                                         ROOT / "src/gait/viz/plots.py"]),
                "output_sha256": hashes(output_paths),
                "participants": people.groupby("group").size().to_dict(),
                "source_strides": len(strides), "valid_event_strides": int(strides.valid_events.sum()),
                "matched_workbook_curves": len(audit)}
    (args.out / "m7_run.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(effects[effects.metric.isin(("knee_swing_peak_deg", "stance_pct"))].round(3).to_string(index=False))
    print(checks.round(3).to_string(index=False))
    print(f"Source strides {len(strides)}, event-valid {strides.valid_events.sum()}, workbook matches {len(audit)}.")


if __name__ == "__main__":
    main()
