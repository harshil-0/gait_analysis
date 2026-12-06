"""Audit and analyse the local PhysioNet MAV EMG release using force-plate cycles."""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from gait.events.force_plate_events import baseline_correct, contact_events
from gait.features import emg_features as ef
from gait.io import physionet_multimodal as pm
from gait.preprocess.semg import prepare_mav

ROOT = Path(__file__).resolve().parents[1]
OFFSETS_S = (-0.25, -0.10, 0.0, 0.10, 0.25)
SIDES = ("left", "right")


def analyse_trial(subject, speed, base):
    emg = pm.load_emg(subject, speed, base)
    channels = emg.loc[:, pm.EMG_CHANNELS]
    clean, scales = prepare_mav(channels)
    row = {
        "subject": subject, "speed_m_s": float(speed), "emg_rows": len(emg),
        "emg_fs_hz": emg.attrs["fs_hz"], "emg_first_s": emg["t"].iloc[0],
        "emg_last_s": emg["t"].iloc[-1],
        "emg_max_gap_s": emg["t"].diff().max(),
        "all_zero_rows": int(channels.eq(0).all(axis=1).sum()),
        "bad_mav_cells": int((~np.isfinite(channels) | channels.lt(0)).sum().sum()),
        "usable_channels": int(scales.notna().sum()),
    }
    if not pm.fp_path(subject, speed, base).is_file():
        return {**row, "status": "missing_force_file"}, None

    force = pm.load_force_plates(subject, speed, base, include_clock=True)
    if not all(np.isfinite(force[f"{side}_fz"]).all() and len(force[f"{side}_fz"])
               for side in SIDES):
        return {**row, "status": "invalid_force_signal"}, None
    events = {side: contact_events(force[f"{side}_fz"], force["fs"]) for side in SIDES}
    cycles = ef.stride_cycles(events)
    features, pairs, waves = ef.compute(clean.assign(t=emg["t"]), scales, cycles, OFFSETS_S)
    row.update(
        status="analysed" if len(features) else "no_usable_cycles",
        force_rows=len(force["left_fz"]), force_last_s=(len(force["left_fz"]) - 1) / force["fs"],
        force_clock_fields_all_zero=all(np.all(force[f"{side}_{field}"] == 0)
                                        for side in SIDES for field in ("timestamp", "sync")),
        force_candidate_cycles=sum(max(len(event.hs_s) - 1, 0) for event in events.values()),
        force_plausible_cycles=len(cycles),
        common_cycles=len(waves[["side", "cycle"]].drop_duplicates()),
        common_channel_cycles=len(waves) // len(OFFSETS_S),
    )
    return row, (features, pairs, waves)


def pilot_figure(base, output):
    """Show the first matching trial on both native timebases."""
    subject, speed = 1, "1"
    emg = pm.load_emg(subject, speed, base)
    force = pm.load_force_plates(subject, speed, base)
    events = contact_events(force["left_fz"], force["fs"])
    if len(events.hs_s) < 5:
        return
    lo, hi = events.hs_s[1], events.hs_s[4]
    t = np.arange(len(force["left_fz"])) / force["fs"]
    v, _ = baseline_correct(force["left_fz"])
    xmin, xmax = lo - 0.15, hi + 0.15
    shown = (t >= xmin) & (t <= xmax)
    emg_shown = emg["t"].between(xmin, xmax)
    fig, axes = plt.subplots(3, 1, figsize=(9, 6.1), sharex=True, layout="constrained")
    axes[0].plot(t[shown], v[shown], color="#23364d", linewidth=1)
    axes[0].set_ylabel("Left vertical force (N)")
    for ax, muscle, color in zip(axes[1:], ("TA", "GM"), ("#285e9b", "#b35420")):
        ax.plot(emg.loc[emg_shown, "t"], 1000 * emg.loc[emg_shown, f"left_{muscle}"],
                ".-", color=color, markersize=3)
        ax.set_ylabel(f"Left {muscle} MAV (mV)")
    for ax in axes:
        ax.set_xlim(xmin, xmax)
        for i, hs in enumerate(events.hs_s[1:5]):
            ax.axvline(hs, color="#4a4a4a", linewidth=0.9, linestyle="--",
                       label="Heel strike" if i == 0 else "_nolegend_")
        for i, to in enumerate(events.to_s[1:4]):
            ax.axvline(to, color="#7f7f7f", linewidth=0.9, linestyle=":",
                       label="Toe-off" if i == 0 else "_nolegend_")
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].legend(frameon=False, ncol=2)
    axes[-1].set_xlabel("Seconds from each export's own start")
    fig.suptitle("Pilot trial S1 at 1.0 m/s\nNominal alignment of recording starts")
    fig.savefig(output, dpi=170)
    plt.close(fig)


def cohort_figure(waves, toe_off_by_speed, output):
    fig, axes = plt.subplots(2, 3, figsize=(11.5, 6), sharex=True, sharey=True, layout="constrained")
    colors = ("#a5669b", "#75a2c6", "#162d46", "#d59449", "#a34332")
    for col, (speed, subset) in enumerate(waves.groupby("speed_m_s")):
        for row, muscle in enumerate(("TA", "GM")):
            ax = axes[row, col]
            for color, (shift, curve) in zip(colors, subset[subset["muscle"] == muscle].groupby("offset_s")):
                ax.plot(ef.PHASE_PCT, curve[ef.PHASE_PCT].iloc[0], color=color,
                        linewidth=2.2 if shift == 0 else 1.2,
                        label=f"{shift * 1000:+.0f} ms" if shift else "Nominal")
            ax.axvline(toe_off_by_speed.loc[speed], color="#555555", linestyle=":",
                       linewidth=1, label="Median toe-off")
            ax.grid(axis="y", color="#dddddd", linewidth=0.6)
            ax.spines[["top", "right"]].set_visible(False)
            if row == 0:
                ax.set_title(f"{speed:g} m/s")
            if row == 1:
                ax.set_xlabel("Gait cycle (%)")
            if col == 0:
                ax.set_ylabel(f"{muscle} (% of own trial P95)")
    axes[0, 2].legend(loc="upper right", frameon=False, fontsize=8)
    fig.suptitle("Participant-averaged EMG curves under possible recording offsets")
    fig.savefig(output, dpi=175)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, default=ROOT / pm.DEFAULT_BASE)
    parser.add_argument("--out", type=Path, default=ROOT / "reports")
    args = parser.parse_args()
    trials = pm.list_emg_trials(args.base)
    if not trials:
        parser.error(f"No EMG trials found under {args.base}")
    args.out.mkdir(parents=True, exist_ok=True)
    figures = args.out / "figures"
    figures.mkdir(exist_ok=True)
    ledger, features, pairs, waves = [], [], [], []
    for subject, speed in trials:
        try:
            row, result = analyse_trial(subject, speed, args.base)
        except (OSError, ValueError) as exc:
            row = {"subject": subject, "speed_m_s": float(speed),
                   "status": "read_error", "reason": str(exc)}
            result = None
        ledger.append(row)
        if result is None or result[0].empty:
            continue
        channel, pair, wave = result
        tags = {"subject": subject, "speed_m_s": float(speed)}
        features.append(channel[channel["offset_s"] == 0].assign(**tags))
        if not pair.empty:
            pairs.append(pair[pair["offset_s"] == 0].assign(**tags))
        waves.append(wave.groupby(["offset_s", "side", "muscle"])[ef.PHASE_PCT]
                     .mean().reset_index().assign(**tags))

    ledger_df = pd.DataFrame(ledger)
    ledger_df.to_csv(args.out / "m5_trial_ledger.csv", index=False)
    if not features:
        parser.error("No usable force-aligned EMG cycles. See m5_trial_ledger.csv.")
    feature_table = pd.concat(features, ignore_index=True)
    feature_table.to_csv(args.out / "m5_stride_features.csv.gz", index=False, float_format="%.8g")
    pair_columns = ["side", "cycle", "start_s", "toe_off_s", "stop_s", "offset_s",
                    "pair", "overlap_pct", "subject", "speed_m_s"]
    pair_table = pd.concat(pairs, ignore_index=True) if pairs else pd.DataFrame(columns=pair_columns)
    pair_table.to_csv(args.out / "m5_cocontraction.csv.gz", index=False, float_format="%.8g")
    participant = pd.concat(waves, ignore_index=True)
    participant.to_csv(args.out / "m5_participant_curves.csv.gz", index=False, float_format="%.8g")
    # First weight each available side equally within a participant/speed.
    person = participant.groupby(["speed_m_s", "offset_s", "muscle", "subject"])[ef.PHASE_PCT].mean()
    groups = person.groupby(["speed_m_s", "offset_s", "muscle"])
    mean = groups.mean().reset_index()
    peak = mean[ef.PHASE_PCT].to_numpy().argmax(axis=1)
    summary = mean.iloc[:, :3].assign(peak_phase_pct=ef.PHASE_PCT[peak],
                                     participants=groups.size().to_numpy())
    summary.to_csv(args.out / "m5_peak_sensitivity.csv", index=False)
    strides = feature_table.drop_duplicates(["subject", "speed_m_s", "side", "cycle"])
    stance_pct = 100 * (strides["toe_off_s"] - strides["start_s"]) / (strides["stop_s"] - strides["start_s"])
    toe_off_by_speed = stance_pct.groupby(strides["speed_m_s"]).median()
    cohort_figure(mean, toe_off_by_speed, figures / "m5_timing_sensitivity.png")
    if pm.emg_path(1, "1", args.base).exists() and pm.fp_path(1, "1", args.base).exists():
        pilot_figure(args.base, figures / "m5_pilot_force_emg.png")
    print(ledger_df["status"].value_counts().to_string())
    print(f"Common-support cycles: {ledger_df['common_cycles'].sum():.0f}")


if __name__ == "__main__":
    main()
