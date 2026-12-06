# Milestone 5 Surface Electromyography Report

15 November 2026

## What we built

The sEMG pipeline reads 12 leg-muscle channels, links them to same-foot heel strikes and toe-offs, and measures how muscle activation changes across the stride. The outputs include peak and mean activation, peak phase, the boundaries of the dominant activation burst, the area under the activation curve, and overlap for two muscle pairs. We ran it on the downloaded PhysioNet treadmill recordings and used a separate, provider-segmented healthy overground dataset to check the expected activation phases.

## Inputs and timing

The PhysioNet CSVs contain **mean absolute value (MAV)** in volts. The exported timestamps advance by **62.31 ms**, about **16.05 samples/s**. We use those timestamps directly and treat the supplied MAV as the activation envelope. Raw-waveform filtering and MVC calibration require different inputs.

We matched EMG and force files by participant and speed. The PhysioNet authors describe trigger-started EMG and manually started treadmill recording. Both plates' timestamp and sync columns are all zero in the **167 matching trials**. We therefore used sample index divided by 1000 Hz for force time and assumed the two recording starts aligned in the nominal run. The duration difference between the exports cannot establish the start offset. The shifted runs quantify sensitivity to plausible errors in that assumption. The shifts are scenarios with unknown probability.

The channel order is right then left for each of six muscles. TA is tibialis anterior, VL is vastus lateralis, RF is rectus femoris, GM and GL are the medial and lateral gastrocnemius heads, and ST is semitendinosus.

![Qualitative pilot showing force events and two EMG channels at their recorded starts](figures/m5_pilot_force_emg.png)

## How the features were computed

1. Subtract the median of the lowest 5% of the vertical force readings. The existing force-plate detector uses the upward and downward crossings of 20 N, with a minimum stance of 0.20 s. Each cycle runs from one heel strike to the next strike of the same foot, contains one toe-off, lasts 0.7–2.5 s and has a stance fraction of 35–85%. These broad limits screen out implausible intervals for the treadmill conditions studied here.
2. Preserve the original MAV samples in volts. Treat simultaneous zeros across all 12 channels as missing and keep isolated zero values. Scale each channel within its trial by the 95th percentile of its positive, valid samples, using `A(t) = 100 × MAV(t) / P95`. Values can exceed 100. This is a within-trial amplitude scale. There were no MVC trials in this analysis.
3. Interpolate the recorded envelope onto 101 phase points. For phase fraction `p`, heel-strike time `h`, duration `D` and shift `d`, evaluate the EMG at `h + p × D − d`. Reject channel-strides with unsupported endpoints, missing samples or a time gap within the queried section. Use the same channel-strides for every shift. The 101-point grid supports averaging and integration. The original EMG spacing still limits timing resolution.
4. Compute mean MAV by trapezoidal integration over phase and multiply by stride duration for the MAV area in volt-seconds. Peak phase is the grid location of the largest value. The dominant burst is the contiguous region around that peak above half the within-cycle range added to the minimum. A burst that touches a cycle boundary has an unknown onset or offset at that boundary. This is an envelope feature with a defined threshold.
5. For TA/GM and VL/ST, compute `200 × integral(min(A, B)) / integral(A + B)` using the two within-trial scaled envelopes. The overlap percentage describes similarity of the envelopes over that stride. It does not measure joint force.

## PhysioNet results

The inventory found **169 EMG exports**. Two had no matching force file (S8 at 0.75 m/s and S45 at 1.0 m/s). The other **167 trials from 58 participants** all yielded usable strides. We masked **696 simultaneous zero rows** in the 169-file audit, 688 in the paired subset. No negative or nonfinite MAV cells were found. Across paired trials, 15,221 candidate force cycles became 15,207 plausible cycles and **15,120 common-support cycles**, with **90,720 muscle-stride records** and **30,240 overlap records** at nominal alignment.

The cohort curves average strides within each participant and side, then average the available sides per participant and weight participants equally. Toe-off and overlap medians in the table summarize the retained strides. Percentages for the TA and GM peaks describe the cohort curves.

| Speed (m/s) | Trials | Strides | Median toe-off | TA peak | GM peak | Median TA/GM overlap | Median VL/ST overlap |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.50 | 57 | 4,394 | 67.3% | 75% | 44% | 57.7% | 78.8% |
| 0.75 | 56 | 5,127 | 64.2% | 1% | 39% | 57.5% | 76.7% |
| 1.00 | 54 | 5,599 | 62.2% | 1% | 36% | 58.1% | 74.0% |

Under nominal alignment, TA peaked in swing at the slowest speed and near heel strike at the other two speeds. GM peaked in stance, ahead of toe-off. At 1.0 m/s, shifting EMG by −100 and +100 ms moved the GM peak from 36% to 27% and 45%, respectively. TA can show two bursts and its largest peak can move across the 100%/0% boundary. The results support broad activation-phase interpretation under the stated assumption. Exact treadmill burst timing remains conditional on synchronization. We did not estimate an offset by optimizing the expected muscle pattern.

![Tibialis anterior and medial gastrocnemius group curves for five timing assumptions](figures/m5_timing_sensitivity.png)

## Separate healthy overground reference

We used the downloaded able-bodied MAT file from the healthy and stroke gait release. The provider supplies each stride on a 0–100% phase grid, along with toe-off and envelopes normalized to each muscle's maximum across the available strides. We checked TA and the provider's gastrocnemius channel (GAS). We retained complete, finite, nonnegative, varying stride envelopes with toe-off inside 35–85% of the cycle. Each muscle had 1,689 recorded side-strides before filtering. For TA, 641 were nonfinite and two otherwise finite curves had negative values. For GAS, 358 were nonfinite, five otherwise finite curves had negative values and one more failed the toe-off screen.

| Reference muscle | Participants | Valid strides | Peak of mean curve | Expected peak window | Mean participant fraction in window |
|---|---:|---:|---:|---|---:|
| TA | 107 | 1,046 | 0% | Swing or the first 10% of the cycle | 93.1% |
| GAS | 109 | 1,325 | 39% | 25% of the cycle through just before toe-off | 94.8% |

Median participant toe-off was 61.9% for both groups of valid signals. The phase windows are descriptive checks motivated by expected walking physiology. The overground results show TA activity around heel contact and GAS activity before toe-off without relying on the treadmill recording starts. The reference uses a different cohort, walking protocol and amplitude normalization. We use it to check broad phase patterns and keep the amplitude datasets separate.

![Healthy overground reference showing activation means, participant variability and median toe-off](figures/m5_healthy_reference.png)

## Files and reproduction

| File | Role |
|---|---|
| `src/gait/io/physionet_multimodal.py` | Reads the 12 MAV channels and their timestamps, and exposes both plates' clock fields for the timing audit |
| `src/gait/preprocess/semg.py` | Masks invalid MAV samples and computes the trial/channel P95 scale |
| `src/gait/events/force_plate_events.py` | Existing force-plate gait event detector |
| `src/gait/features/emg_features.py` | Builds strides, interpolates on common support and computes features and overlap |
| `scripts/m5_evaluate.py` | Runs the treadmill audit, stride extraction, timing sensitivity and plotting |
| `scripts/m5_reference.py` | Checks TA and GAS using the provider-segmented healthy overground data |
| `m5_trial_ledger.csv` | Recorded input rates, ranges, quality exclusions and accepted counts |
| `m5_stride_features.csv.gz`, `m5_cocontraction.csv.gz` | Nominal per-stride metrics with participant, speed and side |
| `m5_participant_curves.csv.gz`, `m5_peak_sensitivity.csv` | Per-side participant curves and cohort peaks for each timing scenario |
| `m5_healthy_reference.csv` | Provider-segmented reference summary and waveforms by participant, side and muscle |

Run from the package root in PowerShell:

```powershell
$env:PYTHONPATH = "src"
python scripts/m5_evaluate.py
python scripts/m5_reference.py
python -m pytest -q
```

## Milestone outcome

Milestone 5 delivered the local sEMG pipeline and a broad physiological timing check with existing data. We have no independent per-trial clock offset for the treadmill exports or verified high-rate raw EMG from those CSVs. The local records support envelope features within the documented protocols. Precise burst-onset validation and MVC-normalized amplitudes would require suitable inputs. Milestone 7 can use the separately released stroke and healthy cohort data with provider-segmented strides.

## Sources

- Katmah et al. Dataset methods, release and acquisition timing. [PhysioNet](https://physionet.org/content/multimodal-gait-dataset/1.0.0/)
- Healthy and stroke gait acquisition, normalization and event provenance. [Scientific Data](https://pmc.ncbi.nlm.nih.gov/articles/PMC10692332/)
- Timing and function of lower-limb muscle activity in walking. [Human myoelectric spatial patterns](https://pmc.ncbi.nlm.nih.gov/articles/PMC7718836/)
