# Tea, Mint & Ginger vs. the Perceiving Body
### A multimodal biosignal pipeline (EEG · ECG · eye-tracking) for substance-effect screening

![Python](https://img.shields.io/badge/Python-3-blue) ![scikit-learn](https://img.shields.io/badge/scikit--learn-ML-orange) ![statsmodels](https://img.shields.io/badge/statsmodels-statistics-green) ![Streamlit](https://img.shields.io/badge/Streamlit-dashboard-red)

> Group project (6 students) · M.Sc. Applied Data Science and Artificial Intelligence · SRH University Heidelberg, Munich Campus · November – December 2026
> A pilot study motivated by AI-driven drug discovery, following KDD and CRISP-DM.
>
> ⚠️ An exploratory research pilot with 6 participants. It is not a medical or clinical tool.

**Topics:** `biosignal-processing` `eeg` `ecg` `eye-tracking` `heart-rate-variability` `data-lakehouse` `medallion-architecture` `permutation-test` `mixed-effects-model` `machine-learning` `healthcare-ai` `crisp-dm`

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
| Participants | 6 (pseudonymised P01–P06) |
| Recordings | 30 sessions of about 2.5 min each, recorded 3–23 Nov 2026 |
| Stimuli | 10 images per session (illusions, pattern recognition, numbers), about 15 s each → 300 image viewings |
| Design | before vs after a drink, within the same person → 15 before/after pairs |
| Drinks | black tea + mint, green tea + mint, black tea + ginger, **mint water (control)** |
| Sensors | eye-tracking glasses (200 Hz); ECG and 1-channel EEG (5 kHz) |

## 3. Architecture

```
 BRONZE  (raw, immutable)         SILVER  (clean, one clock)            GOLD  (star schema)
 992 files · 3.33 GB        ──►   483 CSV tables                 ──►    dim_participant · dim_session
 SHA-256 manifest                 filtered ECG / EEG / pupil / gaze      dim_drink · dim_stimulus
                                  all devices on one time axis           fact_viewing (300 rows)
                                                                         fact_session · mart_before_after
         │
         └──►  notebooks 01–06 (KDD + CRISP-DM)  ──►  lakehouse/reports  ──►  Streamlit & Flask dashboards
```

* **Raw-data integrity:** a SHA-256 manifest of all raw files proves the bronze layer was never changed.
* **Synchronisation:** the screen's brightness jump at each image change gives the offset between the glasses and the recorder (−1.8 s to +2.7 s). It was verified frame by frame in 29 of 30 sessions.
* **Signal processing:**
  * ECG: R-peak detection (89–100% valid beats); heart-rate variability (RMSSD, SDNN, pNN50)
  * EEG: band power from delta to gamma, beta/alpha ratio, engagement index
  * Eyes: brightness-adjusted pupil, blinks, fixations
  * Gaze heatmaps with head-motion correction (ORB features + RANSAC homography)

## 4. Repository structure
```
├── README.md              project overview (this file)
├── docs/
│   ├── REPRODUCIBILITY.md  environment, run order, expected outputs
│   └── DATA_PRIVACY.md     what is and is not published, and why
├── requirements.txt       Python dependencies
└── .gitignore             keeps raw / personal data out of the repository
```
Source code and executed notebooks were written by the whole team. They will be added once all team members agree and the notebook outputs have been pseudonymised. The analysis pipeline consists of six notebooks:

| # | Notebook | KDD step | CRISP-DM phase |
|---|---|---|---|
| 01 | Business & data understanding | Selection | 1–2 |
| 02 | Data preparation & signal processing | Pre-processing, transformation | 3 |
| 03 | Exploration & insights | Data mining (descriptive) | 4 |
| 04 | Modelling & evaluation | Data mining, evaluation | 4–5 |
| 05 | Conclusions & next steps | Interpretation | 5–6 |
| 06 | Six-model ML comparison | Data mining, evaluation | 4–5 |

## 5. Methods
**Statistics** (designed for a small repeated-measures sample):
* exact sign-flip permutation tests on within-person changes
* Hedges g_z effect sizes and bootstrap 95% confidence intervals
* Holm correction across measures
* tea − mint-water difference-in-differences, estimated with a linear mixed model (participant as random effect)
* mixed models for task-family effects
* power analysis with statsmodels `TTestPower`

**Machine learning:**
* models: logistic regression, k-nearest neighbours, random forest, XGBoost, LightGBM and a neural network (MLP)
* validation: leave-one-participant-out cross-validation, so no person appears in both training and test data
* every model is compared against a permutation null distribution, with Holm correction

## 6. Results
| Question | Result |
|---|---|
| Heart rate after drinking (15 pairs) | **+2.2 bpm** (95% CI +0.5 to +3.8); up in 12 of 15 pairs; exact p = 0.026, *not significant after Holm correction across 12 measures* (p = 0.33) |
| Tea vs mint-water control | extra tea effect **−0.01 bpm** (95% CI −3.6 to +3.6), p = 0.93: mint water raised heart rate just as much |
| Illusions vs other tasks (300 viewings) | −0.45 SD fixations per second (p < 0.001); +0.15 SD brightness-adjusted pupil (p = 0.009) |
| ML: "before or after drinking?" | AUC 0.54–0.67 across six models (best: LightGBM); 0 of 6 above chance after Holm correction. The simple rule "the recording with higher heart rate is *after*" was right in 80% of pairs (p = 0.018) |
| ML: "tea or mint water?" | AUC 0.26–0.36; 0 of 6 models above chance |
| Sample size for a real study | about **34 participants** (paired design, d_z = 0.5, α = 0.05, 80% power) |

**Conclusion:** drinking slightly activates the heart, but the control shows it is *not the tea*. The limit is the amount of data, not the algorithm. The pipeline itself is ready: new recordings go into bronze, and every notebook re-runs unchanged.

## 7. Limitations
* Only 15 before/after pairs, with 1–4 pairs per tea.
* The "after" recording was always the second one, so time and order effects are mixed with the drink effect.
* Rooms and lighting differed between study phases.
* No key-press answers, so task performance was not measured.
* A single EEG channel.
* One eye-tracking file was a duplicate; results are also reported without it.

## 8. How to reproduce
```bash
git clone https://github.com/Deep-max962/biosignal-substance-screening-pilot.git
cd biosignal-substance-screening-pilot
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```
The analysis was developed and run on Kaggle Notebooks (notebooks 01 → 06 in order, then the Streamlit dashboard). The run order, random seeds and expected outputs are documented in [`docs/REPRODUCIBILITY.md`](docs/REPRODUCIBILITY.md). The notebooks need the private raw recordings (see section 9).

## 9. Data & privacy
Raw biosignals are health-related personal data and are **not part of this repository**. Participants are referred to only by pseudonyms (P01–P06). This repository currently contains documentation only; see [`docs/DATA_PRIVACY.md`](docs/DATA_PRIVACY.md).

## 10. Team & my role
Group project by six M.Sc. students at SRH University Heidelberg, Munich Campus.
**Deepa Narayanaswamy, with the work shared across the team:** data collection; biosignal processing and device synchronisation; medallion lakehouse; statistical analysis; ML benchmark; Streamlit/Flask dashboard; final presentation and poster.
<!-- Add teammates' names and GitHub profiles here only with their consent. -->

---
