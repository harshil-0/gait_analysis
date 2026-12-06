"""Participant-averaged gait curves and bilateral asymmetry plots."""
from __future__ import annotations

import numpy as np

COHORT_STYLES = {
    "able_bilateral": ("#243e5c", "Able-bodied"),
    "paretic": ("#a3462b", "Stroke paretic"),
    "non_paretic": ("#168178", "Stroke non-paretic"),
}


def joint_angle_curves(curves, path, *, signals=("pelvis_deg", "hip_deg", "knee_deg", "ankle_deg"),
                       ylabel="Sagittal angle (degrees)"):
    """Plot cohort means with one between-participant SD on each side."""
    import matplotlib.pyplot as plt

    names = {"pelvis_deg": "Pelvis", "hip_deg": "Hip", "knee_deg": "Knee",
             "ankle_deg": "Ankle", "TA_rel": "Tibialis anterior", "GAS_rel": "Gastrocnemius"}
    rows = (len(signals) + 1) // 2
    fig, axes = plt.subplots(rows, 2, figsize=(9.6, 3.1 * rows), squeeze=False,
                             sharex=True, layout="constrained")
    for idx, (ax, signal) in enumerate(zip(axes.flat, signals)):
        for side, (color, label) in COHORT_STYLES.items():
            subset = curves[(curves.signal == signal) & (curves.side == side)]
            if subset.empty:
                continue
            phase, mean, sd = (subset[col].to_numpy() for col in ("phase_pct", "mean", "sd"))
            n = int(subset.n_participants.iloc[0])
            ax.plot(phase, mean, linewidth=1.8, color=color, label=f"{label} (n={n})")
            ax.fill_between(phase, mean - sd, mean + sd, color=color, alpha=0.11)
        ax.set(title=names.get(signal, signal), xlim=(0, 100))
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=0.22)
        if idx % 2 == 0:
            ax.set_ylabel(ylabel)
        if idx // 2 == rows - 1:
            ax.set_xlabel("Gait cycle (%)")
        if idx == 0 or "rel" in signal:
            ax.legend(frameon=False, loc="best", fontsize=8)
    fig.savefig(path, dpi=170)
    plt.close(fig)


def gait_asymmetry(people, path):
    """Show participant values and cohort medians for two absolute side gaps."""
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(9.3, 3.5), layout="constrained")
    rng = np.random.default_rng(7)
    for ax, (feature, title, unit) in zip(axes, (
        ("knee_swing_peak_deg", "Peak swing knee flexion", "Degrees"),
        ("stance_pct", "Stance fraction", "Percentage points"),
    )):
        for i, (group, label, color) in enumerate((
            ("able", "Able-bodied", "#243e5c"), ("stroke", "Stroke", "#a3462b"),
        )):
            values = people.loc[people.group == group, feature + "_abs_side_difference"].dropna()
            ax.scatter(i + rng.uniform(-0.16, 0.16, len(values)), values, color=color,
                       alpha=0.50, s=14, edgecolor="none")
            ax.hlines(values.median(), i - 0.23, i + 0.23, color=color, linewidth=2.3)
            ax.text(i, 0.97, f"n={len(values)}", transform=ax.get_xaxis_transform(), ha="center",
                    va="top", color=color)
        ax.set(title=title, ylabel=unit, ylim=(0, None), xlim=(-0.48, 1.48),
               xticks=[0, 1], xticklabels=["Able-bodied", "Stroke"])
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=0.22)
    fig.suptitle("Absolute difference between limbs within each participant")
    fig.savefig(path, dpi=170)
    plt.close(fig)
