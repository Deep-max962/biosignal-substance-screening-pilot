# Methodology and architecture

## Process model
The project follows **KDD** (selection → pre-processing → transformation → data mining → interpretation) mapped onto **CRISP-DM** phases.

| Notebook | Content | KDD step | CRISP-DM phase |
|---|---|---|---|
| `nb01_business_and_data_understanding` | Goals, study design, raw-file inventory, completeness | Selection | 1 Business understanding, 2 Data understanding |
| `nb02_data_preparation_signal_processing` | Bronze → silver → gold: synchronisation, ECG/EEG/eye features, star schema | Pre-processing, transformation | 3 Data preparation |
| `nb03_exploratory_insights` | Descriptive statistics by task family, participant and session | Data mining (descriptive) | 4 Modelling |
| `nb04_modeling_evaluation` | Paired permutation tests, effect sizes, Holm correction, mixed models, difference-in-differences, power analysis, ML checks | Data mining, evaluation | 4 Modelling, 5 Evaluation |
| `nb05_conclusions_and_next_steps` | Interpretation, limitations, design of a confirmatory study | Interpretation | 5 Evaluation, 6 Deployment |
| `nb06_multi_model_ml_comparison` | Six-model comparison with leave-one-participant-out CV and permutation baselines | Data mining, evaluation | 4 Modelling, 5 Evaluation |

## Lakehouse (medallion architecture)
* **Bronze – raw and immutable.** 992 files (3.33 GB): 60 ECG/EEG WAV files and 932 eye-tracker files. A SHA-256 manifest (`lakehouse/bronze/manifest.csv`) proves later layers were built from unchanged inputs.
* **Silver – cleaned, one clock.** 483 CSV tables: filtered ECG and EEG, pupil, blinks, fixations and gaze, with all devices aligned on one time axis.
* **Gold – star schema.** `fact_viewing` (session × image, 300 rows), `fact_session` (30 rows), `mart_before_after` (within-person changes), dimensions `dim_participant`, `dim_session`, `dim_drink`, `dim_stimulus`. See `DATA_DICTIONARY.md`.

## Synchronisation
The eye-tracker and the ECG/EEG recorder have separate clocks. At each image change the screen brightness jumps; the jump is visible in the scene camera and in the recorder markers. The offset between devices (−1.8 s to +2.7 s) was estimated per session and verified in 29 of 30 sessions; the remaining session is flagged (`align_method`, `notes` in `dim_session`).

## Signal processing
* **ECG:** R-peak detection with channel and polarity checks; heart rate, RMSSD, SDNN, pNN50; valid-beat fraction 89–100% per session.
* **EEG (1 channel):** clean-segment selection, absolute and relative band power (delta, theta, alpha, beta, gamma), beta/alpha ratio, engagement index, alpha peak frequency.
* **Eyes:** pupil diameter, also adjusted for screen brightness; blink rate; fixation rate and duration; scan-path length; gaze heatmaps with head-motion correction (ORB features + RANSAC homography).

## Statistics
Small repeated-measures design (15 before/after pairs, 6 people), so:
* **Exact sign-flip permutation tests** on within-person changes; **Hedges g_z** effect sizes; **bootstrap 95% CIs**.
* **Holm correction** across the 12 main measures.
* **Tea − mint-water difference-in-differences:** linear mixed model of the within-person change on a tea indicator with participant as random effect, plus a within-person permutation test.
* **Mixed models** for task-family (illusion vs pattern vs number) effects over all 300 viewings.
* **Power analysis** (statsmodels `TTestPower`) for a paired confirmatory study.

## Machine learning
* Models: logistic regression, k-NN, random forest, XGBoost, LightGBM, MLP (scikit-learn pipelines with imputation and scaling).
* Validation: **leave-one-participant-out** cross-validation, so no person is in both training and test data.
* Each model's AUC is compared with a label-permutation null distribution; Holm correction across models.
* Tasks: "before or after drinking?" and "tea or mint water?". No model beat chance in either task.

## Dashboard
`dashboard/` contains a Streamlit app and a Flask app built on the gold tables: cohort overview, before/after comparisons, tea vs mint control, per-participant reports (pseudonymised), an Isolation-Forest artefact screen and a live LOPO benchmark that refits models in the browser session.
