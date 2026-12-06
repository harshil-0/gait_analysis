# Milestone 8 XGBoost and Neural Network Comparison

XGBoost ranked the full cohort slightly better than the original random forest and identified one additional stroke participant at the existing cutoff. It also raised three additional false positives. The small neural network showed no gain over the forest. These comparisons use the same local data as the original Milestone 8 evaluation.

## Evaluation design

We compared the original walking-speed logistic model, speed-plus-motion logistic model and random forest with two new models. The forest and the two new models receive the same 12 participant-level gait features. All reported scores are from leave-one-subject-out evaluation. The experiment uses the original 187 participants (137 able-bodied, 50 stroke) and separately retrains and evaluates on the 121 participants in the original speed-overlap subset (111 able-bodied, 10 stroke). The runner checks the source-table and baseline-prediction hashes and confirms each model is compared on the same participant IDs.

Both new models select a configuration by mean ROC AUC over three stratified inner folds. Each outer held-out participant is excluded from tuning and training. Both model families use class-balanced weights calculated independently for each training fit. Score 0.50 remains the classification cutoff. The source features and enrollment rules are described in the [original Milestone 8 report](Milestone8_Gait_Classification_Report.md).

| New model | Candidate settings | Fixed settings |
|---|---|---|
| XGBoost | Tree depth 1 or 2, 64 or 144 boosting rounds | Learning rate 0.05, minimum child weight 2, L2 weight 5, CPU histogram trees |
| Small multilayer perceptron (MLP) | One hidden layer with 4 or 8 units, L2 alpha 1 or 5 | Tanh activation, L-BFGS optimizer, training-fold standardization |

XGBoost adds shallow trees sequentially to improve the current classification scores. The MLP forms a weighted combination of nonlinear units. The model configurations are deliberately small for the size of the cohort. Details on the estimators and parameters are in the [XGBoost documentation](https://xgboost.readthedocs.io/en/stable/parameter.html) and [scikit-learn MLP documentation](https://scikit-learn.org/stable/modules/generated/sklearn.neural_network.MLPClassifier.html).

## Results

Detection and false positives refer to the fixed 0.50 cutoff. ROC AUC measures ranking across thresholds. Balanced accuracy averages stroke sensitivity and able-bodied specificity.

| Cohort | Model | ROC AUC | Balanced accuracy | Stroke detected | Healthy false positives |
|---|---|---:|---:|---:|---:|
| Full | Walking speed | 0.9634 | 94.54% | 46/50 | 4/137 |
| Full | Speed plus motion logistic | 0.9888 | 94.27% | 45/50 | 2/137 |
| Full | Random forest | 0.9933 | 95.64% | 46/50 | 1/137 |
| Full | XGBoost | 0.9961 | 95.54% | 47/50 | 4/137 |
| Full | Small MLP | 0.9841 | 94.27% | 45/50 | 2/137 |
| Speed overlap | Walking speed | 0.7802 | 75.54% | 7/10 | 21/111 |
| Speed overlap | Speed plus motion logistic | 0.8649 | 71.85% | 5/10 | 7/111 |
| Speed overlap | Random forest | 0.9730 | 79.10% | 6/10 | 2/111 |
| Speed overlap | XGBoost | 0.9649 | 82.30% | 7/10 | 6/111 |
| Speed overlap | Small MLP | 0.8955 | 72.30% | 5/10 | 6/111 |

On the full cohort, XGBoost’s paired AUC difference relative to the forest was **+0.0028** (95% interval **0.0000 to +0.0077**) and its paired balanced-accuracy difference was **−0.09 percentage points** (**−2.19 to +2.54**). On the speed-overlap subset, XGBoost’s balanced accuracy was **3.20 points higher** (**−13.15 to +19.11**), while its AUC was **0.0081 lower** (**−0.0432 to +0.0225**). The overlap result depends on only ten stroke participants. The MLP’s AUC was **0.0775 lower** than the forest’s on this subset (**−0.1649 to −0.0117**).

![AUC and balanced accuracy by model and cohort](figures/m8_model_comparison.png)

The intervals use 4,000 paired stratified bootstrap samples of the published held-out predictions. They describe variation in the evaluated scores, with no model refitting during resampling. Testing additional model families on this same dataset gives an internal comparison. External performance and an appropriate clinical threshold remain unverified. At the existing threshold, the forest remains the main result because it made fewer false positives and had slightly higher full-cohort balanced accuracy. XGBoost adds a useful sensitivity comparison.

## Reproduce and inspect

Run from the package root using the installed scikit-learn 1.7.2 and XGBoost 3.2.0. The MLP uses the sample-weight interface introduced in scikit-learn 1.7.

```powershell
$env:PYTHONPATH = "src"
python scripts/m8_model_comparison.py
```

- [Metrics and confusion counts](m8_model_comparison_metrics.csv)
- [Paired differences and intervals](m8_model_comparison_deltas.csv)
- [Held-out participant predictions](m8_model_comparison_predictions.csv)
- [Candidate scores and fold selections](m8_model_comparison_tuning.csv)
- [Run settings, versions and hashes](m8_model_comparison_run.json)
