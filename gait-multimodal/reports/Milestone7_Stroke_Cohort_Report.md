# Milestone 7 Healthy and Post Stroke Gait

**What was built, how it works, and what the results show**

Gait Multimodal project | Local cohort analysis | 15 November 2026

## 1 Summary

We compared walking in **138 able-bodied adults and 50 stroke survivors** using their downloaded, provider-segmented motion capture and EMG data. At self-selected speed, the stroke cohort had **14.69° less knee range of motion** and **5.03 percentage points more stance asymmetry** on average. Peak swing knee flexion was close to the healthy reference on the paretic side and lower on the non-paretic side in this cohort. The two cohorts walked at substantially different speeds. Within the small subset with overlapping speeds, the stance-asymmetry difference was close to zero with a wide range of plausible values.

Milestone 7 delivers a runnable cohort pipeline, participant- and side-labelled tables, comparisons with uncertainty, and figures. Milestone 8 can use the participant feature table for a separately evaluated classification experiment.

## 2 Data and quality audit

We used the local van Criekinge et al. MAT exports, with their companion workbooks as an integrity check. Participants walked barefoot at a self-selected pace. The MAT files contain 1,001 phase points per stride, the original contact indices, toe-off and processed surface EMG. The original motion-capture rate is 100 Hz in all included MAT records. Each healthy stride uses its own left or right initial contact as phase zero. Each stroke stride uses its own paretic or non-paretic initial contact. Side labels come directly from the provider’s segmentation and data-side cells. The analysis covers the shared motion-capture and EMG measures. The provider reports limited usable kinetics for the stroke cohort.

| Group and side | Event rows | Valid timing | Valid knee | Valid speed |
|---|---:|---:|---:|---:|
| Able-bodied left | 818 | 817 | 793 | 756 |
| Able-bodied right | 871 | 871 | 854 | 813 |
| Stroke paretic | 414 | 413 | 407 | 407 |
| Stroke non-paretic | 417 | 416 | 410 | 410 |
| Total | 2,520 | 2,517 | 2,464 | 2,386 |

Two toe-offs fell outside their contact windows and one row had zero stride duration. We kept those three source rows with missing derived features. A separate issue affected the stroke Sub13 non-paretic gastrocnemius export. It supplies 13 waveform rows and 10 event rows. We left that channel’s stride-derived features missing and retained the matching channels. Waveform coverage varies by signal because the provider stores missing or rejected data as NaN. We also mask constant curves and negative values in the provided EMG envelopes.

All **238 knee curves** in the publisher workbooks reproduced exactly from the original MAT arrays using the publisher’s averaging convention. This covered 138 pooled healthy curves and 100 side-specific stroke curves, each with 1,001 finite phase points. The clinical comparison below then uses its own per-stride checks and gives both healthy sides equal weight.

## 3 How measures were calculated

**Equation 1.** Stride duration and stance percentage.

<!-- eq:E01 -->
$$
D = \frac{f_{stop} - f_{start}}{f_{video}}, \qquad S = \frac{T_{norm}}{10}
$$

Duration uses the difference between consecutive same-side contact frames. Stance ends at the supplied toe-off phase on the 0–1,000 grid. Swing is 100 minus stance percentage. We use the normalized value to stay on the supplied waveform grid. We also compare it against the phase calculated from the frame-index columns. Thirty-one valid rows differed by more than one percentage point. We repeat the main timing-dependent checks after excluding those rows.

**Equation 2.** Mean forward center-of-mass speed over a stride.

<!-- eq:E02 -->
$$
v = \frac{x_{end} - x_{start}}{1000D}
$$

The provider orients forward travel along the positive x direction. We use the change in the supplied center-of-mass x coordinate in millimeters, converted to meters, divided by stride duration. All included advances were positive. This is a speed estimate from the retained stride export. Bilateral speed is available for 137 healthy participants and all 50 stroke participants.

Knee range of motion is maximum minus minimum sagittal flexion across a full stride. Peak swing flexion is the maximum from toe-off through the next same-side contact, with the waveform interpolated at toe-off. Range of motion measures the excursion between two angles, while peak flexion measures the largest angle reached. A leg that stays bent through much of the cycle can have a high peak with a smaller excursion.

**Equation 3.** Absolute side gap and percentage asymmetry index.

<!-- eq:E03 -->
$$
G = |m_A - m_B|, \qquad SI = \frac{100G}{(m_A + m_B)/2}
$$

Average strides within each participant and side first. The sides are left and right for healthy participants, paretic and non-paretic after stroke. The absolute gap keeps the original units and is the main asymmetry outcome. The percentage index is exported for positive measures such as stride duration and stance fraction. Signed stroke differences are paretic minus non-paretic. For cross-cohort comparisons with a single healthy value, we average each participant’s two sides with equal weight. The figures show participant means with one between-participant standard deviation.

Intervals summarize uncertainty in differences between participant-level means. We used 4,000 percentile bootstrap resamples with seed 7. Within the stroke cohort, we take each participant’s side difference before resampling. The comparisons are descriptive and unadjusted.

## 4 Results

Values below are means of participant-level measures. “Stroke bilateral” averages each participant’s two sides. The 95% intervals compare stroke bilateral with the healthy reference.

| Measure | Able-bodied | Stroke bilateral | Difference and 95% interval |
|---|---:|---:|---:|
| Knee range of motion | 56.98° | 42.29° | −14.69° [−17.25, −12.15] |
| Peak swing knee flexion | 58.15° | 52.19° | −5.95° [−8.87, −3.12] |
| Stride duration | 1.056 s | 1.628 s | +0.572 s [+0.445, +0.717] |
| Stance fraction | 61.85% | 70.29% | +8.44 pp [+6.68, +10.29] |
| Forward speed estimate | 1.209 m/s | 0.491 m/s | −0.719 m/s [−0.804, −0.631] |

The knee peak shows why we keep side labels. The paretic mean was **57.97°**, only **0.18° below** the healthy mean (95% interval **−2.87° to +2.49°**). The non-paretic mean was **46.42°**, **11.73° below** healthy (95% interval **−16.27° to −7.42°**). Paretic knee ROM still averaged **47.29°**, **9.70° below** healthy (95% interval **−12.22° to −7.19°**). Non-paretic ROM averaged **37.30°**. We therefore observed smaller overall knee excursions and a heterogeneous peak pattern across the two sides.

The mean absolute side gap in swing knee peak was **16.25°** after stroke and **4.15°** in healthy participants, a **12.10°** difference (95% interval **8.71° to 15.71°**). Mean absolute stance asymmetry was **6.26 pp** after stroke and **1.23 pp** in healthy participants, a **5.03 pp** difference (95% interval **3.33 to 6.87 pp**). In the paired stroke comparison, mean stance was **73.00%** paretic and **67.58%** non-paretic. The signed difference was **+5.42 pp** (95% interval **3.48 to 7.49 pp**).

![Pelvis hip knee and ankle curves at the supplied gait-cycle phases](figures/m7_joint_curves.png)

**Figure 1.** Sagittal pelvis, hip, knee and ankle angles by cohort and side. The shaded bands show one between-participant standard deviation, with 138 healthy and 50 post-stroke participants per side.

![Participant-level absolute side gaps in knee flexion and stance fraction](figures/m7_asymmetry.png)

**Figure 2.** Each dot is one participant. The horizontal bars show group medians. The text reports group means to match the bootstrap comparisons.

## 5 Sensitivity checks and EMG

The two groups’ estimated bilateral speed ranges overlap from **0.801 to 1.361 m/s**. That interval retains **111 of 137** eligible healthy participants and **10 of 50** stroke participants. The paretic swing-peak contrast was **+4.64°** (95% interval **−0.55 to +9.15°**), the paretic knee ROM contrast was **−2.61°** (**−5.33 to +0.36°**) and the absolute stance-asymmetry contrast was **−0.15 pp** (**−0.84 to +0.78 pp**). This check represents the faster subset of the stroke cohort and leaves differences in speed distribution, age, sex and severity unresolved.

Excluding the 31 strides with toe-off discrepancy above one percentage point kept all 188 participants in the timing check. The paretic peak contrast was **−0.18°** and the stance-gap contrast was **+4.98 pp**. Event disagreement alone therefore does little to explain the full-cohort findings.

The feature table retains the seven provider-normalized EMG channels as available. For each accepted stride, we calculate mean envelope area on the normalized phase grid, envelope peak and peak phase. The exported amplitudes are relative to the participant’s across-stride maximum for the muscle. Availability varied from **106 to 109** healthy participants across muscles and **43 to 46** stroke participants per side. The TA and gastrocnemius plots show the available-case waveform shapes. The analysis does not establish absolute amplitude differences or EMG-based diagnostic thresholds.

![Provider-normalized tibialis anterior and gastrocnemius envelopes](figures/m7_emg_curves.png)

**Figure 3.** Provider-normalized EMG shown for the available cases. Sample sizes are per participant and muscle. Shading shows one between-participant standard deviation.

## 6 Files and reproduction

| File | Purpose |
|---|---|
| `src/gait/io/stroke_gait.py` | Existing reader for the local MATLAB arrays and participant metadata |
| `src/gait/features/cohort.py` | Event checks, valid waveform masks, swing peak and normalized EMG area |
| `scripts/m7_evaluate.py` | Cohort joins, workbook audit, summary tables, bootstrap and sensitivity checks |
| `src/gait/viz/plots.py` | Cohort waveforms and participant asymmetry figures |
| `m7_stride_features.csv` | One row per source event, with group, participant, side and stride |
| `m7_side_features.csv` | Participant-side summaries and valid counts by feature |
| `m7_participant_features.csv` | Bilateral participant features, signed differences and absolute side gaps |
| `m7_participant_metadata.csv` | Demographic and clinical descriptors keyed by participant ID |
| `m7_participant_waveforms.csv.gz` | Mean curves by participant, side and signal |
| `m7_cohort_curves.csv` | Phasewise means, standard deviations and participant counts |
| `m7_contrasts.csv`, `m7_sensitivity.csv` | Cohort comparisons, uncertainty and robustness checks |
| `m7_workbook_audit.csv`, `m7_signal_issues.csv` | Integrity checks and source-shape exception |
| `m7_run.json` | Input, source and result hashes, counts and bootstrap settings |

Run from the package root.

```powershell
$env:PYTHONPATH = "src"
python scripts/m7_evaluate.py
python -m pytest -q
```

## 7 Interpretation and next milestone

The full self-paced cohort shows smaller knee excursion and larger side differences after stroke. Peak flexion differs by side. These are observational motion-capture results from participants able to complete the study’s walking protocol. Average age was 51.2 years in the able-bodied group and 64.2 years after stroke. The substantial speed separation and differing cohort composition limit clinical generalization and causal interpretation. The study does not measure camera or IMU accuracy.

Milestone 8 will test classification with participant-separated folds. Use gait-feature inputs with a separately evaluated speed-only baseline. Keep group and participant ID as labels and grouping keys. Clinical fields available only in the stroke cohort, row counts and data-availability indicators can reveal cohort membership and should be kept outside the feature set.

## Sources

- Van Criekinge et al. Cohort recordings, gait-event processing and EMG normalization. [Scientific Data dataset paper](https://doi.org/10.1038/s41597-023-02767-y) and [dataset collection](https://doi.org/10.6084/m9.figshare.c.6503791.v1).
- Walking-speed dependence of knee and temporal measures after stroke. [Primary walking-speed study](https://pmc.ncbi.nlm.nih.gov/articles/PMC9881336/).
