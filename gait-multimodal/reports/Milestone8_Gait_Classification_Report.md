# Milestone 8 Machine Learning for Gait Classification

**What was built, how it works, and what the results show**

Gait Multimodal project | Leave one subject out evaluation | 15 November 2026

## 1 Summary

We tested whether walking measurements from the local Milestone 7 cohort could distinguish able-bodied participants from stroke survivors when each person was held out in turn. In the main comparison of **187 participants**, walking speed alone reached **94.54% balanced accuracy** and **0.9634 ROC AUC**. A random forest combining speed and movement measurements reached **95.64%** and **0.9933**. The ranking advantage was modest and its paired uncertainty interval was close to zero at the lower end.

In the faster subset with overlapping walking speeds, the comparison was much less certain. Adding the seven EMG features to the logistic model also showed little incremental value among the 78 participants with complete EMG. These are internal results for previously acquired laboratory cohort data. External clinical performance remains unknown.

## 2 Data and feature sets

We used the participant table from Milestone 7, derived from the van Criekinge et al. dataset. Each row summarizes an individual’s overground walking at a preferred pace. Milestone 7 first averaged valid strides within each limb, then averaged the two limbs equally. Absolute side gaps use left and right in the healthy cohort and paretic and non-paretic after stroke. A new prediction would need the same participant-level gait features from comparable measurements. [Dataset paper](https://doi.org/10.1038/s41597-023-02767-y)

| Input set | Features |
|---|---|
| Walking speed | Mean forward center-of-mass speed (m/s) |
| Motion and timing | Hip, knee and ankle ROM, peak swing knee flexion, knee flexion at contact, stride duration, stance fraction, and absolute side gaps in knee ROM, peak swing knee flexion, stride duration and stance fraction |
| EMG | Seven mean envelopes on the normalized gait-cycle grid: TA, GAS, BF, RF, VL, ST and ERS, using the provider’s per-muscle, across-stride normalization |

The participant ID sets the split and the recorded group supplies the outcome. Predictor columns are explicitly selected from the gait table. Demographics, clinical scores, sign-coded side gaps, row counts and missingness indicators are excluded to limit shortcuts. A single healthy participant lacked speed and was excluded from the main comparison so all models used the same people.

| Evaluation set | Able-bodied | Stroke | Total |
|---|---:|---:|---:|
| Main complete gait measurements | 137 | 50 | 187 |
| Walking speed overlap | 111 | 10 | 121 |
| Complete seven-muscle EMG plus gait measurements | 36 | 42 | 78 |

The speed range was fixed from Milestone 7’s observed overlap, **0.801 to 1.361 m/s**. The sensitivity models train and test within that subset. The overlap restriction changes the target population and retains the faster fifth of the stroke cohort. It does not match individuals by speed. In the EMG comparison, complete data were available for 36 of 137 healthy participants and 42 of 50 stroke survivors. This uneven coverage limits how widely the EMG results apply.

## 3 Training and scoring

Leave-one-subject-out evaluation fits a model on the other participants and predicts the held-out individual. Every model predicts each eligible person once. Model settings and the classification cutoff were fixed for the experiment. Each training fold supplies its own class weights and, for logistic regression, its feature means and standard deviations. The models use numeric features directly after this transformation. There is no fold-based search for a better cutoff or hyperparameter.

**Equation 1.** Standardization and logistic score.

<!-- eq:E01 -->
$$
z_j = \frac{x_j - \mu_j}{s_j}, \qquad p = \frac{1}{1+e^{-\eta}}
$$

The feature value is x, the training-fold mean is μ, the training-fold standard deviation is s, and η is the fitted intercept plus the weighted sum of the standardized features. Logistic regression uses L2 regularization with C = 1 and balanced class weights. The random forest uses 120 trees, a minimum leaf size of five, square-root feature sampling, and balanced class weights. The majority baseline uses each training fold’s most frequent label and assigns a constant score so its AUC is 0.5.

**Equation 2.** Balanced accuracy at the fixed cutoff.

<!-- eq:E02 -->
$$
BA = \frac{\text{sensitivity} + \text{specificity}}{2}
$$

Stroke is the positive class. Sensitivity is the fraction of stroke participants identified. Specificity is the fraction of healthy participants correctly identified. The cutoff for model scores is 0.50. AUC describes how well scores rank the two cohorts across thresholds. We also export average precision, accuracy, precision, F1 and every confusion count. Class weighting and the sampling proportions affect score calibration, so scores should be read as cohort-ranking outputs.

We formed 95% percentile intervals from 4,000 stratified bootstrap resamples of the held-out predictions. Model differences resample the same participants together. These descriptive intervals quantify variation in the observed predictions and do not include model refitting uncertainty or performance at a new site. Comparisons are presented without multiplicity correction.

## 4 Main evaluation

The table gives metrics for the same 137 able-bodied and 50 stroke participants.

| Model | Balanced accuracy with 95% interval | ROC AUC with 95% interval | Accuracy |
|---|---:|---:|---:|
| Majority | 50.00% [50.00, 50.00] | 0.5000 [0.5000, 0.5000] | 73.26% |
| Speed | 94.54% [90.18, 98.18] | 0.9634 [0.9161, 0.9974] | 95.72% |
| Motion and timing | 94.27% [89.64, 98.00] | 0.9891 [0.9759, 0.9977] | 96.26% |
| Speed plus motion | 94.27% [89.54, 98.00] | 0.9888 [0.9749, 0.9985] | 96.26% |
| Random forest | 95.64% [91.27, 99.00] | 0.9933 [0.9838, 0.9997] | 97.33% |

The forest identified **46 of 50 stroke participants** and correctly classified **136 of 137 healthy participants**. Its precision was **97.87%** and F1 was **94.85%**. Speed alone identified the same number of stroke participants and misclassified four healthy participants. The two logistic motion models each identified 45 stroke participants and misclassified two healthy participants.

The random forest–speed AUC difference was **+0.0299** (95% interval **+0.0006 to +0.0720**). Balanced accuracy was **+1.09 percentage points** higher (interval **0.00 to +2.55 pp**). Adding motion to the speed-only logistic model changed AUC by **+0.0254** (interval **−0.0016 to +0.0639**) and balanced accuracy by **−0.27 pp** (interval **−4.00 to +3.19 pp**). The difference between the forest and the version of logistic regression with the same inputs was also uncertain (AUC **+0.0045**, interval **−0.0036 to +0.0143**).

![Held-out ROC curves and the random forest confusion matrix](figures/m8_primary_results.png)

**Figure 1.** The ROC panel uses all 187 held-out predictions per model. Confusion counts on the right use the fixed 0.50 cutoff.

## 5 Speed overlap and EMG

The two sensitivity evaluations retrain and score each model on its own participant subset. The comparisons within each subset use identical people.

| Evaluation | Model | Balanced accuracy | ROC AUC |
|---|---|---:|---:|
| Speed overlap | Speed | 75.54% | 0.7802 |
| Speed overlap | Motion and timing | 70.95% | 0.8676 |
| Speed overlap | Speed plus motion | 71.85% | 0.8649 |
| Speed overlap | Random forest | 79.10% | 0.9730 |
| Complete EMG | Speed | 92.66% | 0.9484 |
| Complete EMG | Speed plus motion | 94.05% | 0.9854 |
| Complete EMG | EMG | 84.52% | 0.9147 |
| Complete EMG | Speed plus motion plus EMG | 91.07% | 0.9874 |

In the overlap subset, forest AUC was **0.9730** versus **0.7802** for speed (difference **+0.1928**, 95% interval **+0.0072 to +0.4118**). At the 0.50 cutoff, the forest detected **6 of 10** stroke participants with two false positives. Speed detected **7 of 10** with 21 false positives. The balanced-accuracy difference was **+3.56 pp** (interval **−14.14 to +20.81 pp**). The logistic speed-plus-motion AUC difference versus speed was **+0.0847** (interval **−0.1333 to +0.3117**).

Among participants with complete EMG, adding all seven envelopes to speed plus motion changed AUC by **+0.0020** (95% interval **−0.0146 to +0.0192**) and balanced accuracy by **−2.98 pp** (interval **−9.92 to +3.37 pp**). The study did not establish that the available EMG features improve classification.

## 6 What the model used

We shuffled each feature across held-out participants 40 times, then rescored each row with its own original training-fold logistic model. The mean decrease in pooled AUC summarizes the reliance of the speed-plus-motion logistic model on that feature. The largest drops came from **knee flexion at contact (0.0336)**, **stride duration (0.0290)** and **walking speed (0.0189)**. This ranking is specific to the model and dataset. Correlated measures can substitute for one another, so the ranking cannot isolate a biomechanical cause or establish a diagnostic marker.

![Held-out permutation importance for the speed and motion logistic model](figures/m8_feature_importance.png)

**Figure 2.** Bars show the mean AUC decrease after shuffling one feature, with standard deviation across shuffles.

## 7 Files and reproduction

| File | Purpose |
|---|---|
| `src/gait/ml/dataset.py` | Feature selection, participant validation and leave-one-subject-out splits |
| `src/gait/ml/models.py`, `train.py` | Fixed classifiers, fold-local training and reproducibility refits |
| `src/gait/ml/evaluate.py` | Metrics, paired bootstrap and held-out permutation importance |
| `scripts/m8_evaluate.py` | Runs the three evaluations and generates results and figures |
| `m8_predictions.csv`, `m8_metrics.csv` | Held-out scores, labels, errors and metrics |
| `m8_paired_deltas.csv`, `m8_feature_importance.csv` | Paired model differences and feature reliance |
| `m8_eligibility.csv`, `m8_feature_coverage.csv` | Participant inclusion and feature availability |
| `m8_research_models.joblib`, `m8_run.json` | Research refits, input lists, versions and checksums |

Run from the package root.

```powershell
$env:PYTHONPATH = "src"
python scripts/m8_evaluate.py
python -m pytest -q
```

The model archive contains refits on all eligible participants for repeatable research use. The reported results come from the held-out scores. With scikit-learn 1.7.2, load the locally generated archive with joblib and supply the feature order stored with each estimator.

## 8 Interpretation and project handoff

Milestone 8 shows how much of the separation is available from speed alone and where gait measurements improve ranking in this dataset. The reduced speed overlap, differences in clinical cohort composition, and uneven availability of EMG limit what the experiment can establish. The source measurements come from laboratory motion capture and processed EMG. Model performance on camera- or IMU-derived inputs, other clinics, and previously undiagnosed people remains unknown.

The next project milestone is **Milestone 11**, beginning with the combined report and reproducibility package. The own-recording work in Milestone 10 remains deferred because participants and hardware are unavailable.

## Sources

- Van Criekinge et al. Cohort definitions, acquisition and normalization. [Scientific Data](https://doi.org/10.1038/s41597-023-02767-y).
- Definitions and interpretation of classification metrics and permutation importance. [Scikit-learn model evaluation](https://scikit-learn.org/stable/modules/model_evaluation.html) and [permutation importance](https://scikit-learn.org/stable/modules/permutation_importance.html).
