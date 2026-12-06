"""Compare nested XGBoost and a small MLP with the published Milestone 8 models."""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import warnings

import matplotlib
import numpy as np
import pandas as pd
import sklearn
import xgboost
from sklearn.exceptions import ConvergenceWarning
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.utils.class_weight import compute_sample_weight
from threadpoolctl import threadpool_limits

from gait.ml import dataset, evaluate, train
from m8_evaluate import SPEED, MOTION, cohorts

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
FEATURES = SPEED + MOTION
PANELS = ("primary", "speed_overlap")
REFERENCES = ("Speed", "Speed plus motion", "Random forest")
INNER_SEED = 82
MODEL_SEED = 83
N_SPLITS = 3
SEARCH = {
    "XGBoost": (
        {"max_depth": 1, "n_estimators": 64},
        {"max_depth": 1, "n_estimators": 144},
        {"max_depth": 2, "n_estimators": 64},
        {"max_depth": 2, "n_estimators": 144},
    ),
    "Small MLP": (
        {"hidden_layer_sizes": (4,), "alpha": 5.0},
        {"hidden_layer_sizes": (4,), "alpha": 1.0},
        {"hidden_layer_sizes": (8,), "alpha": 5.0},
        {"hidden_layer_sizes": (8,), "alpha": 1.0},
    ),
}
FIXED = {
    "XGBoost": {"objective": "binary:logistic", "eval_metric": "logloss", "tree_method": "hist",
                "learning_rate": 0.05, "min_child_weight": 2.0, "reg_lambda": 5.0,
                "n_jobs": 1, "random_state": MODEL_SEED},
    "Small MLP": {"activation": "tanh", "solver": "lbfgs", "max_iter": 1500,
                  "max_fun": 20000, "random_state": MODEL_SEED},
}


def fit(model, params, x, y):
    weights = compute_sample_weight("balanced", y)
    options = {**FIXED[model], **params}
    if model == "XGBoost":
        return xgboost.XGBClassifier(**options).fit(x, y, sample_weight=weights)
    pipeline = make_pipeline(StandardScaler(), MLPClassifier(**options))
    return pipeline.fit(x, y, mlpclassifier__sample_weight=weights)


def select(model, x, y, inner_folds):
    candidates = SEARCH[model]
    means = []
    for params in candidates:
        fold_scores = []
        for fit_rows, val_rows in inner_folds:
            estimator = fit(model, params, x[fit_rows], y[fit_rows])
            scores = estimator.predict_proba(x[val_rows])[:, 1]
            fold_scores.append(roc_auc_score(y[val_rows], scores))
        means.append(float(np.mean(fold_scores)))
    best = int(np.argmax(means))  # equal scores select the first candidate
    return best + 1, candidates[best], means


def nested_predictions(frame, panel):
    x = frame.loc[:, list(FEATURES)].to_numpy(dtype=float)
    y = frame.group.map(dataset.OUTCOME).to_numpy(dtype=int)
    if np.bincount(y, minlength=2).min() <= N_SPLITS:
        raise ValueError(f"{panel} must have at least {N_SPLITS + 1} participants per class")
    predictions, tuning = [], []
    splitter = StratifiedKFold(n_splits=N_SPLITS, shuffle=True, random_state=INNER_SEED)
    for outer_train, holdout in dataset.loso_splits(frame, "participant_id"):
        train_x, train_y = x[outer_train], y[outer_train]
        inner_folds = list(splitter.split(train_x, train_y))
        i = holdout.item()
        identity = frame.iloc[i]
        for label in SEARCH:
            choice, params, means = select(label, train_x, train_y, inner_folds)
            score = fit(label, params, train_x, train_y).predict_proba(x[holdout])[0, 1]
            predictions.append({"panel": panel, "model": label, "participant_id": identity.participant_id,
                                "group": identity.group, "actual": y[i], "score": float(score),
                                "predicted": int(score >= train.THRESHOLD)})
            for candidate, auc in enumerate(means, 1):
                tuning.append({"panel": panel, "model": label, "participant_id": identity.participant_id,
                               "candidate": candidate, "inner_mean_auc": auc,
                               "selected": candidate == choice})
    return pd.DataFrame(predictions), tuning


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def reference_scores(frame, panel, published):
    expected = frame.set_index("participant_id")["group"].sort_index()
    rows = []
    for model in REFERENCES:
        subset = published.loc[(published.panel == panel) & (published.model == model)].copy()
        actual = subset.set_index("participant_id")["group"].sort_index()
        if not actual.equals(expected) or not subset.actual.eq(subset.group.map(dataset.OUTCOME)).all():
            raise ValueError(f"Published predictions disagree with {panel} enrollment for {model}")
        rows.append(subset)
    return pd.concat(rows, ignore_index=True)


def summarize(predictions):
    metrics, contrasts = [], []
    for panel, trials in predictions.groupby("panel", sort=False):
        summary, draws = {}, {}
        for label, subset in trials.groupby("model", sort=False):
            subset = subset.sort_values("participant_id")
            stat = evaluate.scores_from_predictions(subset)
            draws[label] = evaluate.metric_draws(subset)
            for metric, sample in draws[label].items():
                stat[metric + "_lo"], stat[metric + "_hi"] = np.quantile(sample, [0.025, 0.975])
            summary[label] = stat
            metrics.append({"panel": panel, "model": label, **stat})
        for label, reference in itertools.product(SEARCH, REFERENCES):
            for metric in ("auc", "balanced_accuracy"):
                difference = draws[label][metric] - draws[reference][metric]
                low, high = np.quantile(difference, [0.025, 0.975])
                contrasts.append({"panel": panel, "model": label, "reference": reference, "metric": metric,
                                  "difference": summary[label][metric] - summary[reference][metric],
                                  "low": low, "high": high})
    return pd.DataFrame(metrics), pd.DataFrame(contrasts)


def comparison_figure(metrics, path):
    fig, axes = plt.subplots(2, 2, sharex=True, figsize=(10.4, 5.9), layout="constrained")
    for row, (panel, dataset_title) in enumerate(zip(PANELS, ("Full cohort", "Speed overlap"))):
        table = metrics.loc[metrics.panel == panel].set_index("model")
        for column, (metric, title) in enumerate((("auc", "ROC AUC"), ("balanced_accuracy", "Balanced accuracy"))):
            ax = axes[row, column]
            for i, label in enumerate((*REFERENCES, *SEARCH)):
                value = table.loc[label, metric]
                low, high = table.loc[label, [metric + "_lo", metric + "_hi"]]
                ax.errorbar(value, i, xerr=[[max(value - low, 0)], [max(high - value, 0)]],
                            fmt="o", color="#ad542f" if label in SEARCH else "#264762", capsize=3)
            ax.set(yticks=range(5), yticklabels=(*REFERENCES, *SEARCH), xlim=(0.50, 1.012),
                   title=f"{dataset_title} · {title}")
            ax.grid(axis="x", alpha=0.23)
            ax.invert_yaxis()
            ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(path, dpi=175)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reports", type=Path, default=ROOT / "reports")
    args = parser.parse_args()
    reports = args.reports
    features = reports / "m7_participant_features.csv"
    baseline = reports / "m8_predictions.csv"
    original = json.loads((reports / "m8_run.json").read_text(encoding="utf-8"))
    if sha(features) != original["source_table_sha256"] or sha(baseline) != original["result_sha256"][baseline.name]:
        raise ValueError("Input features and published predictions must match the original M8 run")
    published = pd.read_csv(baseline)
    enrollment = cohorts(dataset.load_features(features))
    predictions, tuning = [], []
    with threadpool_limits(limits=1), warnings.catch_warnings(record=True) as diagnostics:
        warnings.simplefilter("always", ConvergenceWarning)
        for panel in PANELS:
            frame = enrollment[panel]
            prior = reference_scores(frame, panel, published)
            candidate, selections = nested_predictions(frame, panel)
            predictions.extend([prior, candidate])
            tuning.extend(selections)
            print(f"Finished {panel}: {len(frame)} outer participants.", flush=True)
    convergence = sum(issubclass(d.category, ConvergenceWarning) for d in diagnostics)
    out = pd.concat(predictions, ignore_index=True)
    metrics, contrasts = summarize(out)
    results = {"m8_model_comparison_metrics.csv": metrics, "m8_model_comparison_deltas.csv": contrasts,
               "m8_model_comparison_predictions.csv": out, "m8_model_comparison_tuning.csv": pd.DataFrame(tuning)}
    for name, data in results.items():
        data.to_csv(reports / name, index=False, float_format="%.17g")
    figure = reports / "figures/m8_model_comparison.png"
    figure.parent.mkdir(exist_ok=True)
    comparison_figure(metrics, figure)
    manifest = {
        "input_hashes": {path.name: sha(path) for path in (features, baseline)},
        "code_hashes": {Path(module.__file__).name: sha(Path(module.__file__))
                        for module in (dataset, evaluate, train)},
        "script_sha256": sha(Path(__file__)),
        "outputs": {name: sha(reports / name) for name in (*results, "figures/m8_model_comparison.png")},
        "versions": {"scikit_learn": sklearn.__version__, "xgboost": xgboost.__version__,
                     "pandas": pd.__version__, "numpy": np.__version__},
        "inner_folds": N_SPLITS, "inner_seed": INNER_SEED, "fixed": FIXED, "search": SEARCH,
        "search_metric": "mean ROC AUC across inner folds", "features": FEATURES,
        "threshold": train.THRESHOLD, "bootstrap_resamples": evaluate.N_RESAMPLES,
        "bootstrap_seed": evaluate.SEED, "convergence_warnings": convergence,
    }
    (reports / "m8_model_comparison_run.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(metrics[["panel", "model", "n", "auc", "balanced_accuracy", "tp", "fp", "fn", "tn"]]
          .round(5).to_string(index=False))
    print(contrasts[contrasts.reference.eq("Random forest")].round(5).to_string(index=False))
    print(f"Convergence warnings: {convergence}")


if __name__ == "__main__":
    main()
