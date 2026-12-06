import numpy as np
import pandas as pd
import pytest

from gait.ml import dataset, evaluate, train


def test_loader_accepts_one_record_per_subject_and_excludes_metadata(tmp_path):
    rows = {"participant_id": ["test_b", "test_a"], "group": ["stroke", "able"],
            **{col: [0.5, 1.0] for col in dataset.SPEED + dataset.MOTION + dataset.EMG},
            "POMA": [20, np.nan], "source_strides": [3, 1]}
    path = tmp_path / "features.csv"
    pd.DataFrame(rows).to_csv(path, index=False)
    result = dataset.load_features(path)
    assert list(result.participant_id) == ["test_a", "test_b"]
    assert {"POMA", "source_strides"}.isdisjoint(result)
    pd.DataFrame(rows).assign(participant_id="duplicate").to_csv(path, index=False)
    with pytest.raises(ValueError, match="one row"):
        dataset.load_features(path)


def test_loso_group_split_never_shares_participant_rows():
    frame = pd.DataFrame({"subject": ["p1", "p2", "p1", "p3"]})
    folds = list(dataset.loso_splits(frame))
    assert len(folds) == 3
    for development, holdout in folds:
        assert set(frame.subject.iloc[development]).isdisjoint(frame.subject.iloc[holdout])
    assert sorted(np.concatenate([val for _, val in folds])) == list(range(len(frame)))


def test_fold_scaler_sees_training_rows_only_and_out_of_fold_scores_are_reproducible():
    x = np.array([0.2, 0.4, 1.5, 10.0])
    frame = pd.DataFrame({"participant_id": ["b", "a", "d", "c"],
                          "group": ["stroke", "stroke", "able", "able"], "speed": x})
    table, models = train.train_and_predict(frame, ("speed",), "logistic")
    assert list(table.participant_id) == list(frame.participant_id)
    for i, estimator in models.items():
        assert estimator[0].mean_[0] == pytest.approx(np.delete(x, i).mean())
        assert table.score.iloc[i] == pytest.approx(estimator.predict_proba(x[i:i + 1, None])[0, 1])
    ranking = evaluate.held_out_importance(frame, ("speed",), table, models, repeats=4)
    assert len(ranking) == 1 and ranking[0]["feature"] == "speed"


def test_tied_majority_auc_and_bootstrap_stay_at_chance():
    frame = pd.DataFrame({"participant_id": list("abcde"),
                          "group": ["able"] * 3 + ["stroke"] * 2})
    predictions, _ = train.train_and_predict(frame, (), "majority")
    values = evaluate.scores_from_predictions(predictions)
    assert values["accuracy"] == 0.6
    assert values["auc"] == 0.5
    assert values["balanced_accuracy"] == 0.5
    for draws in evaluate.metric_draws(predictions).values():
        assert (draws == 0.5).all()
