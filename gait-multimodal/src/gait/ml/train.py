"""Build leave-one-subject-out predictions and a separate full-cohort refit."""
from __future__ import annotations

import numpy as np
import pandas as pd

from gait.ml.dataset import OUTCOME, loso_splits
from gait.ml.models import make_baseline

THRESHOLD = 0.5


def train_and_predict(frame: pd.DataFrame, features, kind: str):
    """Return one prediction per participant plus the fitted fold models."""
    if frame.participant_id.duplicated().any():
        raise ValueError("Evaluation expects one row per participant")
    y = frame["group"].map(OUTCOME).to_numpy(dtype=int)
    if np.any(np.bincount(y, minlength=2) < 2):
        raise ValueError("Leave-one-out requires at least two participants from each class")
    X = frame.loc[:, list(features)].to_numpy(dtype=float)
    if not np.isfinite(X).all():
        raise ValueError("The evaluation panel requires complete finite features")
    scores, predicted = np.empty(len(y)), np.empty(len(y), dtype=int)
    models = {}
    for train, test in loso_splits(frame, "participant_id"):
        if kind == "majority":
            predicted[test] = int(y[train].mean() > 0.5)
            # Scores tie across outer folds to express the no-information baseline.
            scores[test] = 0.5
        else:
            model = make_baseline(kind).fit(X[train], y[train])
            scores[test] = model.predict_proba(X[test])[:, 1]
            predicted[test] = scores[test] >= THRESHOLD
            models[test.item()] = model
    result = frame[["participant_id", "group"]].assign(
        actual=y, score=scores, predicted=predicted
    )
    return result, models


def refit(frame: pd.DataFrame, features, kind: str):
    """Fit the same specification on every eligible participant after evaluation."""
    return make_baseline(kind).fit(frame.loc[:, list(features)].to_numpy(),
                                   frame["group"].map(OUTCOME))
