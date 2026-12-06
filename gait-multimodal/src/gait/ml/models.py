"""Fixed classical models and fold-local transformations for Milestone 8."""
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def make_baseline(kind="rf", **kw):
    if kind == "logistic":
        options = {"C": 1.0, "class_weight": "balanced", "max_iter": 2000, **kw}
        return make_pipeline(StandardScaler(), LogisticRegression(**options))
    if kind == "rf":
        options = {"n_estimators": 120, "min_samples_leaf": 5, "class_weight": "balanced",
                   "max_features": "sqrt", "random_state": 8, "n_jobs": 1, **kw}
        return RandomForestClassifier(**options)
    raise ValueError(f"Unknown baseline model: {kind}")
