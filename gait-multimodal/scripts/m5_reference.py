"""Check expected activation patterns in the downloaded able-bodied overground data."""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from gait.features.emg_features import PHASE_PCT
from gait.io import stroke_gait as sg

ROOT = Path(__file__).resolve().parents[1]


def reference_curves(base):
    rows, data = [], []
    with sg.open_file("able", base) as file:
        for subject in range(file["Sub"]["events"].shape[0]):
            events = sg.get_events(file, subject)
            for side in ("L", "R"):
                toe_off = events[f"{side}_TOnorm"].ravel() / 10
                for muscle in ("TA", "GAS"):
                    values = sg.get_signal(file, f"{muscle}norm", subject, seg=side, data_side=side)
                    if values.ndim != 2 or values.shape != (len(toe_off), sg.NORM_POINTS):
                        raise ValueError(f"Unexpected shape for healthy subject {subject}, {side} {muscle}")
                    good = (np.isfinite(values).all(axis=1) & (values >= 0).all(axis=1)
                            & (np.ptp(values, axis=1) > 0)
                            & np.isfinite(toe_off) & (toe_off > 35) & (toe_off < 85))
                    if not good.any():
                        continue
                    strides = values[good]
                    phases = np.linspace(0, 100, sg.NORM_POINTS)
                    peaks = phases[strides.argmax(axis=1)]
                    if muscle == "TA":
                        expected = (peaks <= 10) | (peaks >= toe_off[good])
                    else:
                        expected = (peaks >= 25) & (peaks < toe_off[good])
                    rows.append({"subject_index": subject, "side": side, "muscle": muscle,
                                 "source_strides": len(values), "usable_strides": int(good.sum()),
                                 "median_toe_off_pct": np.median(toe_off[good]),
                                 "expected_peak_fraction": expected.mean()})
                    data.append(100 * np.interp(PHASE_PCT, phases, strides.mean(axis=0)))
    summary = pd.DataFrame(rows)
    return pd.concat([summary, pd.DataFrame(data, columns=PHASE_PCT)], axis=1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, default=ROOT / sg.DEFAULT_BASE)
    parser.add_argument("--out", type=Path, default=ROOT / "reports")
    args = parser.parse_args()
    sides = reference_curves(args.base)
    figures = args.out / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    sides.to_csv(args.out / "m5_healthy_reference.csv", index=False, float_format="%.8g")
    people = sides.groupby(["muscle", "subject_index"]).mean(numeric_only=True)
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.8), sharey=True, layout="constrained")
    for ax, muscle, title in zip(axes, ("TA", "GAS"), ("Tibialis anterior", "Gastrocnemius")):
        group = people.loc[muscle]
        waves = group[PHASE_PCT]
        mean, sd = waves.mean().to_numpy(), waves.std().to_numpy()
        toe_off = group["median_toe_off_pct"].median()
        ax.plot(PHASE_PCT, mean, color="#23364d", label="Participant mean")
        ax.fill_between(PHASE_PCT, mean - sd, mean + sd, color="#607994", alpha=0.23, label="±1 SD")
        ax.axvline(toe_off, color="#765941", linestyle=":", label="Median toe-off")
        ax.set(xlim=(0, 100), xlabel="Gait cycle (%)", title=f"{title} (n={len(group)})")
        ax.spines[["top", "right"]].set_visible(False)
        print(muscle, "participants", len(group), "strides",
              sides.loc[sides.muscle == muscle, "usable_strides"].sum(),
              "peak", PHASE_PCT[np.argmax(mean)], "toe-off", round(toe_off, 1),
              "expected peak fraction", round(group.expected_peak_fraction.mean(), 3))
    axes[0].set_ylabel("% of provider across-stride maximum")
    axes[1].legend(frameon=False, fontsize=8)
    fig.suptitle("Able-bodied overground reference with provider-segmented strides")
    fig.savefig(figures / "m5_healthy_reference.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
