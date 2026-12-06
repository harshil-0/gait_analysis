"""Evaluate fixed gait classifiers against walking speed on held-out participants."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import joblib
import matplotlib
import numpy as np
import pandas as pd
import sklearn
from sklearn.metrics import roc_curve

from gait.ml import dataset, evaluate, models, train

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
SPEED_OVERLAP = (0.8007681908, 1.361450624)  # documented in M7 before classification
SPEED, MOTION, EMG = dataset.SPEED, dataset.MOTION, dataset.EMG
CORE_MODELS = (
    ("Majority", "majority", ()),
    ("Speed", "logistic", SPEED),
    ("Motion and timing", "logistic", MOTION),
    ("Speed plus motion", "logistic", SPEED + MOTION),
)
FOREST = ("Random forest", "rf", SPEED + MOTION)
PANELS = {
    "primary": CORE_MODELS + (FOREST,),
    "speed_overlap": CORE_MODELS + (FOREST,),
    "complete_emg": CORE_MODELS + (
        ("EMG", "logistic", EMG), ("Speed plus motion plus EMG", "logistic", SPEED + MOTION + EMG),
    ),
}
COMPARISONS = {
    "primary": (("Motion and timing", "Speed"), ("Speed plus motion", "Speed"),
                ("Random forest", "Speed"), ("Random forest", "Speed plus motion")),
    "speed_overlap": (("Motion and timing", "Speed"), ("Speed plus motion", "Speed"),
                      ("Random forest", "Speed")),
    "complete_emg": (("EMG", "Speed"), ("Speed plus motion plus EMG", "Speed plus motion")),
}


def cohorts(frame):
    core = frame.dropna(subset=list(SPEED + MOTION)).reset_index(drop=True)
    return {
        "primary": core,
        "speed_overlap": core[core[SPEED[0]].between(*SPEED_OVERLAP)].reset_index(drop=True),
        "complete_emg": core.dropna(subset=list(EMG)).reset_index(drop=True),
    }


def interval(draws):
    return np.quantile(draws, [0.025, 0.975])


def compare(frame, panel):
    predictions, draws, summary = {}, {}, []
    importance = []
    for label, kind, features in PANELS[panel]:
        pred, fold_models = train.train_and_predict(frame, features, kind)
        draws[label] = evaluate.metric_draws(pred)
        row = evaluate.scores_from_predictions(pred)
        for metric, values in draws[label].items():
            row[f"{metric}_lo"], row[f"{metric}_hi"] = interval(values)
        predictions[label] = pred
        summary.append({"panel": panel, "model": label, **row})
        if panel == "primary" and label == "Speed plus motion":
            importance = evaluate.held_out_importance(frame, features, pred, fold_models)

    gaps = []
    metrics = {row["model"]: row for row in summary}
    for first, second in COMPARISONS[panel]:
        for metric in ("auc", "balanced_accuracy"):
            lo, hi = interval(draws[first][metric] - draws[second][metric])
            gaps.append({"panel": panel, "first": first, "second": second, "metric": metric,
                         "delta": metrics[first][metric] - metrics[second][metric], "lo": lo, "hi": hi})
    tagged = [pred.assign(panel=panel, model=label) for label, pred in predictions.items()]
    return pd.concat(tagged, ignore_index=True), summary, gaps, importance


def model_figures(pred, metrics, importance, figures):
    primary = pred[pred.panel == "primary"]
    names = ["Speed", "Motion and timing", "Speed plus motion", "Random forest"]
    fig, (ax, grid) = plt.subplots(1, 2, figsize=(9.5, 3.8), layout="constrained")
    for label, color in zip(names, ("#90492e", "#087b76", "#233d5b", "#756491")):
        subset = primary[primary.model == label]
        fpr, tpr, _ = roc_curve(subset.actual, subset.score)
        auc = metrics.loc[(metrics.panel == "primary") & (metrics.model == label), "auc"].item()
        ax.plot(fpr, tpr, label=f"{label} ({auc:.3f})", color=color, linewidth=1.65)
    ax.plot([0, 1], [0, 1], "--", color="#a0a0a0", linewidth=0.9)
    ax.set(xlabel="False positive rate", ylabel="True positive rate", title="Held-out ROC curves")
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    row = metrics[(metrics.panel == "primary") & (metrics.model == "Random forest")].iloc[0]
    matrix = np.array([[row.tn, row.fp], [row.fn, row.tp]])
    grid.imshow(matrix, cmap="Blues", vmin=0, vmax=matrix.max())
    for (i, j), count in np.ndenumerate(matrix):
        grid.text(j, i, str(count), ha="center", va="center",
                  color="white" if count > matrix.max() / 2 else "#173653")
    grid.set(xticks=[0, 1], yticks=[0, 1], xticklabels=["Able-bodied", "Stroke"],
             yticklabels=["Able-bodied", "Stroke"], xlabel="Predicted", ylabel="Actual",
             title="Random forest at score 0.50")
    fig.savefig(figures / "m8_primary_results.png", dpi=175)
    plt.close(fig)

    labels = {
        SPEED[0]: "Walking speed", "hip_rom_deg": "Hip range of motion",
        "knee_rom_deg": "Knee range of motion", "ankle_rom_deg": "Ankle range of motion",
        "knee_swing_peak_deg": "Peak swing knee flexion",
        "knee_at_contact_deg": "Knee flexion at contact", "stride_time_s": "Stride duration",
        "stance_pct": "Stance fraction", "knee_swing_peak_deg_abs_side_difference": "Swing knee peak side gap",
        "knee_rom_deg_abs_side_difference": "Knee range of motion side gap",
        "stride_time_s_abs_side_difference": "Stride duration side gap",
        "stance_pct_abs_side_difference": "Stance fraction side gap",
    }
    values = importance.sort_values("mean_auc_drop")
    fig, ax = plt.subplots(figsize=(7.6, 4.3), layout="constrained")
    ax.barh(values.feature.map(labels), values.mean_auc_drop, xerr=values.sd_across_shuffles,
            color=["#90492e" if f == SPEED[0] else "#345675" for f in values.feature],
            error_kw={"elinewidth": 1, "capsize": 2})
    ax.axvline(0, color="#414141", linewidth=0.8)
    ax.set(xlabel="AUC decrease after shuffling (mean ± shuffle SD)",
           title="What the speed-plus-motion model used")
    ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(figures / "m8_feature_importance.png", dpi=175)
    plt.close(fig)


def run(source, output):
    frame = dataset.load_features(source)
    panels = cohorts(frame)
    figures = output / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    predictions, summary, gaps, importance = [], [], [], []
    for panel, subset in panels.items():
        pred, rows, deltas, importances = compare(subset, panel)
        predictions.append(pred)
        summary.extend(rows)
        gaps.extend(deltas)
        importance.extend(importances)
    pred, metrics = pd.concat(predictions, ignore_index=True), pd.DataFrame(summary)
    ranking = pd.DataFrame(importance).sort_values("mean_auc_drop", ascending=False)

    eligibility = frame[["participant_id", "group"]].copy()
    for label, subset in panels.items():
        eligibility[label] = eligibility.participant_id.isin(subset.participant_id)
    availability = frame.groupby("group")[list(SPEED + MOTION + EMG)].count().T
    availability.index.name = "feature"
    outputs = {"m8_predictions.csv": pred, "m8_metrics.csv": metrics, "m8_paired_deltas.csv": pd.DataFrame(gaps),
               "m8_feature_importance.csv": ranking, "m8_eligibility.csv": eligibility,
               "m8_feature_coverage.csv": availability.reset_index()}
    for name, table in outputs.items():
        table.to_csv(output / name, index=False, float_format="%.12g")
    model_figures(pred, metrics, ranking, figures)

    # Research refits for reproduction. Reported scores come from the outer folds.
    refits = {}
    for panel in ("primary", "complete_emg"):
        refits[panel] = {
            label: {"features": features, "estimator": train.refit(panels[panel], features, kind)}
            for label, kind, features in PANELS[panel] if kind != "majority"
        }
    package = output / "m8_research_models.joblib"
    joblib.dump({"threshold": train.THRESHOLD, "sklearn_version": sklearn.__version__,
                 "class_mapping": dataset.OUTCOME, "models": refits}, package, compress=3)

    sources = [Path(__file__), *(Path(m.__file__) for m in (dataset, evaluate, models, train))]
    evidence = [*(output / name for name in outputs), *figures.glob("m8_*.png"), package]
    manifest = {
        "source_file": source.name, "source_table_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "code_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
        "result_sha256": {p.relative_to(output).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in evidence},
        "versions": {"scikit-learn": sklearn.__version__, "numpy": np.__version__, "pandas": pd.__version__},
        "threshold": train.THRESHOLD, "speed_overlap_m_s": SPEED_OVERLAP,
        "bootstrap_seed": evaluate.SEED, "bootstrap_resamples": evaluate.N_RESAMPLES,
        "panel_counts": {name: subset.groupby("group").size().to_dict() for name, subset in panels.items()},
        "specifications": PANELS,
    }
    (output / "m8_run.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(metrics[["panel", "model", "n", "balanced_accuracy", "auc", "tn", "fp", "fn", "tp"]]
          .round(4).to_string(index=False))
    print(pd.DataFrame(gaps).round(4).to_string(index=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--features", type=Path, default=ROOT / "reports/m7_participant_features.csv")
    parser.add_argument("--out", type=Path, default=ROOT / "reports")
    args = parser.parse_args()
    run(args.features, args.out)


if __name__ == "__main__":
    main()
