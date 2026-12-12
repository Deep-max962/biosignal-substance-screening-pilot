# Tea, Mint & Ginger vs. the Perceiving Body
### A multimodal biosignal pipeline (EEG · ECG · eye-tracking) for substance-effect screening

![Python](https://img.shields.io/badge/Python-3.13-blue) ![scikit-learn](https://img.shields.io/badge/scikit--learn-ML-orange) ![statsmodels](https://img.shields.io/badge/statsmodels-statistics-green) ![Streamlit](https://img.shields.io/badge/Streamlit-dashboard-red) ![tests](https://img.shields.io/badge/tests-10%20passing-brightgreen)

> Group project (6 students) · M.Sc. Applied Data Science and Artificial Intelligence · SRH University Heidelberg, Munich Campus · November – December 2026
> A pilot study motivated by AI-driven drug discovery, following KDD and CRISP-DM.
>
> ⚠️ An exploratory research pilot with 6 participants. It is not a medical or clinical tool.

---

## 1. Motivation
Before an AI system can screen substances for their effects on people, it needs a **repeatable, automatic read-out of what a substance does to the body**. This pilot builds and stress-tests such a read-out, using three body signals and a simple, everyday "substance": tea.

**Research questions**
1. **Drink effect:** after black or green tea, do heart, eyes and brain change *more* than after a mint-water control, in the same person?
2. **Task effect:** does the body react differently to optical illusions than to pattern-search and number tasks?
3. **Individuals:** do all participants respond in the same direction?

## 2. Study design
| | |
|---|---|
| Participants | 6, pseudonymised as P01–P06 |
| Recordings | 30 sessions of about 2.5 min each (November 2026) |
| Stimuli | 10 images per session (illusions, pattern recognition, numbers), about 15 s each → 300 image viewings |
| Design | before vs after a drink, within the same person → 15 before/after pairs |
| Drinks | black tea + mint, green tea + mint, black tea + ginger, **mint water (control)** |
| Sensors | eye-tracking glasses (200 Hz); ECG and 1-channel EEG (5 kHz) |

## 3. Architecture

```
 BRONZE  (raw, immutable)         SILVER  (clean, one clock)            GOLD  (star schema)   ← published
 992 files · 3.33 GB        ──►   483 CSV tables                 ──►    dim_participant · dim_session
 SHA-256 manifest ← published     filtered ECG / EEG / pupil / gaze      dim_drink · dim_stimulus
                                  all devices on one time axis           fact_viewing (300 rows)
                                                                         fact_session · mart_before_after
         │
         └──►  notebooks 01–06 (KDD + CRISP-DM)  ──►  lakehouse/reports  ──►  Streamlit & Flask dashboards
                                                       ← published            ← published, tested
```
Details: [`docs/METHODOLOGY.md`](docs/METHODOLOGY.md) · columns: [`docs/DATA_DICTIONARY.md`](docs/DATA_DICTIONARY.md)

## 4. Repository structure
```
├── notebooks/            the six analysis notebooks (code and text; outputs cleared for privacy)
├── dashboard/            Streamlit app, Flask app, data loader, participant report, live ML benchmark
├── lakehouse/
│   ├── gold/             pseudonymised star-schema tables (input of the dashboard)
│   ├── reports/          final statistical result tables written by notebook 04
│   └── bronze/           manifest of the 992 raw files (path, size, SHA-256) – no raw data
├── results/figures/      headline figures, drawn from lakehouse/reports
├── src/                  figure script; note on the missing helper package (see below)
├── tests/                10 smoke tests for data, privacy rules and both dashboards
├── docs/                 methodology, data dictionary, reproducibility, data privacy
└── requirements.txt
```

## 5. Methods (summary)
* **Signal processing:** ECG R-peak detection (89–100% valid beats) and heart-rate variability (RMSSD, SDNN, pNN50); EEG band power from delta to gamma, beta/alpha ratio, engagement index; brightness-adjusted pupil, blinks, fixations; gaze heatmaps with head-motion correction (ORB features + RANSAC homography).
* **Synchronisation:** the screen's brightness jump at each image change aligns glasses and recorder (offsets −1.8 s to +2.7 s), verified in 29 of 30 sessions.
* **Statistics** for a small repeated-measures sample: exact sign-flip permutation tests, Hedges g_z, bootstrap 95% CIs, Holm correction, tea − mint-water difference-in-differences with a linear mixed model, mixed models for task families, power analysis.
* **Machine learning:** logistic regression, k-nearest neighbours, random forest, XGBoost, LightGBM and an MLP, evaluated with leave-one-participant-out cross-validation against permutation null distributions.

## 6. Results

![Change after drinking](results/figures/paired_effects_any_drink.png)
![Heart rate by drink](results/figures/heart_rate_change_by_drink.png)

| Question | Result (from `lakehouse/reports/`) |
|---|---|
| Heart rate after drinking (15 pairs) | **+2.2 bpm** (95% CI +0.5 to +3.8); up in 12 of 15 pairs; exact p = 0.026, *not significant after Holm correction across 12 measures* (p = 0.33) |
| Tea vs mint-water control | extra tea effect **−0.01 bpm** (95% CI −3.6 to +3.6), p = 0.93: mint water raised heart rate just as much |
| Illusions vs other tasks (300 viewings) | −0.45 SD fixations per second (p < 0.001); +0.15 SD brightness-adjusted pupil (p = 0.009) |
| ML: "before or after drinking?" | AUC 0.54–0.67 across six models (best: LightGBM); 0 of 6 above chance after Holm correction. The rule "the recording with higher heart rate is *after*" was right in 80% of pairs (p = 0.018) |
| ML: "tea or mint water?" | AUC 0.26–0.36; 0 of 6 models above chance |
| Sample size for a real study | about **34 participants** (paired design, d_z = 0.5, α = 0.05, 80% power) |

**Conclusion:** drinking slightly activates the heart, but the control shows it is *not the tea*. The limit is the amount of data, not the algorithm.

## 7. Limitations
* Only 15 before/after pairs, with 1–4 pairs per tea.
* The "after" recording was always the second one, so time and order effects are mixed with the drink effect.
* Rooms and lighting differed between study phases.
* No key-press answers, so task performance was not measured.
* A single EEG channel.
* One eye-tracking file was a duplicate; results are also reported without it.

## 8. How to run

```bash
git clone https://github.com/Deep-max962/biosignal-substance-screening-pilot.git
cd biosignal-substance-screening-pilot
python -m venv .venv
source .venv/bin/activate                 # Windows: .venv\Scripts\activate
pip install -r requirements.txt

pytest -q                                 # 10 smoke tests (≈ 15 s)
streamlit run dashboard/streamlit_app/app.py
python dashboard/flask_app/app.py         # Flask version
python src/make_result_figures.py         # redraw results/figures from the result tables
```

### Reproducibility status – please read
| Part | Status |
|---|---|
| Dashboards (Streamlit, Flask), participant reports, live LOPO model benchmark | ✅ Run from the published gold tables; tested in a fresh Python 3.13 environment (10/10 tests pass) |
| Result figures | ✅ Regenerated from `lakehouse/reports/` |
| Notebooks 01–06 | ⚠️ **Code and documentation only.** They import a project helper package, `teapipe` (signal processing, lakehouse loading, plotting), which is not part of this repository, and they need the private raw recordings. They cannot be re-executed from this repository alone. See [`src/README.md`](src/README.md) and [`docs/REPRODUCIBILITY.md`](docs/REPRODUCIBILITY.md). |

## 9. Data & privacy
Raw biosignals are health-related personal data and are **not published**. Participants appear only as P01–P06; no names, recording dates or clock times are included, and notebook outputs were cleared. See [`docs/DATA_PRIVACY.md`](docs/DATA_PRIVACY.md).

## 10. Team & my role
Group project by six M.Sc. students at SRH University Heidelberg, Munich Campus; published with the team's agreement.
**Deepa Narayanaswamy – work shared across the team:** data collection; biosignal processing and device synchronisation; medallion lakehouse; statistical analysis; ML benchmark; Streamlit/Flask dashboard; final presentation and poster. Repository cleaning, privacy review, tests and documentation for publication.
