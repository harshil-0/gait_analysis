"""Participant metrics and paired uncertainty for fixed out-of-fold predictions."""
from __future__ import annotations

import numpy as np
from sklearn.metrics import average_precision_score, confusion_matrix, roc_auc_score

N_RESAMPLES = 4000
SEED = 81


def scores_from_predictions(table):
    y, score, label = (table[col].to_numpy() for col in ("actual", "score", "predicted"))
    tn, fp, fn, tp = confusion_matrix(y, label, labels=[0, 1]).ravel()
    sensitivity, specificity = tp / (tp + fn), tn / (tn + fp)
    return {"n": len(y), "n_able": tn + fp, "n_stroke": tp + fn,
            "tn": tn, "fp": fp, "fn": fn, "tp": tp,
            "accuracy": (tp + tn) / len(y), "balanced_accuracy": (sensitivity + specificity) / 2,
            "sensitivity": sensitivity, "specificity": specificity,
            "precision": tp / (tp + fp) if tp + fp else np.nan,
            "f1": 2 * tp / (2 * tp + fp + fn),
            "auc": roc_auc_score(y, score), "average_precision": average_precision_score(y, score)}


def metric_draws(table):
    """Stratified participant bootstrap, with identical draws across model comparisons."""
    # The runner keeps the same participant order for each model in a cohort.
    neg = table[table.actual == 0]
    pos = table[table.actual == 1]
    rng = np.random.default_rng(SEED)
    pn = rng.integers(len(neg), size=(N_RESAMPLES, len(neg)))
    pp = rng.integers(len(pos), size=(N_RESAMPLES, len(pos)))
    ba = (1 - neg.predicted.to_numpy()[pn].mean(axis=1) + pos.predicted.to_numpy()[pp].mean(axis=1)) / 2
    # The AUC numerator averages pairwise wins (half for a tied score). This
    # computes the same result as ranking each bootstrap sample, with reuse.
    diff = pos.score.to_numpy()[:, None] - neg.score.to_numpy()[None, :]
    wins = (diff > 0).astype(float) + 0.5 * (diff == 0)
    auc = np.empty(N_RESAMPLES)
    for start in range(0, N_RESAMPLES, 200):
        end = start + 200
        auc[start:end] = wins[pp[start:end, :, None], pn[start:end, None, :]].mean(axis=(1, 2))
    return {"balanced_accuracy": ba, "auc": auc}


def held_out_importance(frame, features, table, models, *, repeats=40):
    """Shuffle held-out features and score each participant with its frozen fold model."""
    y, score = table.actual, table.score
    original_auc = roc_auc_score(y, score)
    X = frame.loc[:, list(features)].to_numpy(dtype=float)
    # One row of slopes per held-out subject. Each scaling step was fitted
    # only on that fold's training participants.
    slopes = np.vstack([models[i][-1].coef_[0] / models[i][0].scale_ for i in range(len(X))])
    linear = np.array([models[i].decision_function(X[i:i + 1]).item() for i in range(len(X))])
    # AUC depends only on order. Logistic probabilities and logits should
    # give the same ranking in these finite data.
    if not np.isclose(roc_auc_score(y, linear), original_auc):
        raise ValueError("Held-out logits must reproduce the baseline AUC")
    rng = np.random.default_rng(SEED)
    rows = []
    for j, feature in enumerate(features):
        loss = []
        for _ in range(repeats):
            delta = slopes[:, j] * (rng.permutation(X[:, j]) - X[:, j])
            loss.append(original_auc - roc_auc_score(y, linear + delta))
        rows.append({"feature": feature, "mean_auc_drop": np.mean(loss),
                     "sd_across_shuffles": np.std(loss, ddof=1), "shuffles": repeats})
    return rows
