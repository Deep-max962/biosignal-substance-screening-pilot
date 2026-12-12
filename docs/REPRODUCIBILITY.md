# Reproducibility

## Environment
* Python 3 with the packages in `requirements.txt` (`pip install -r requirements.txt`).
* The original analysis ran on Kaggle Notebooks; any machine with Python 3 works.

## Run order
1. `01` Business & data understanding – load the raw-file inventory and check completeness.
2. `02` Data preparation & signal processing – bronze → silver → gold: synchronisation (screen-luminance step), ECG R-peaks and HRV, EEG band power, pupil / blink / fixation features, gaze heatmaps.
3. `03` Exploration & insights – descriptive statistics per task family, participant and session.
4. `04` Modelling & evaluation – permutation tests, Hedges g_z, Holm correction, mixed-effects difference-in-differences, power analysis.
5. `05` Conclusions & next steps.
6. `06` Six-model ML comparison – logistic regression, k-NN, random forest, XGBoost, LightGBM, MLP with leave-one-participant-out cross-validation and permutation baselines.

## Determinism
* Fixed random seeds for permutations, bootstraps and models.
* A SHA-256 manifest of the raw files lets anyone verify that the same input data was used.

## Expected key outputs
| Output | Value |
|---|---|
| Bronze manifest | 992 files, 3.33 GB |
| Gold `fact_viewing` | 300 rows (30 sessions × 10 images) |
| Heart-rate change, 15 pairs | +2.2 bpm (95% CI +0.5 to +3.8), exact p = 0.026, Holm-adjusted p = 0.33 |
| Tea − mint-water effect | −0.01 bpm (95% CI −3.6 to +3.6), p = 0.93 |
| Participants needed (d_z = 0.5, 80% power) | 34 |

## Data access
The raw recordings are personal health-related data and are not distributed (see `DATA_PRIVACY.md`). Without them, the notebooks serve as a documented, executed reference of the method.
