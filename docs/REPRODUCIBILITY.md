# Reproducibility

## What can be reproduced from this repository
| Part | How | Verified |
|---|---|---|
| Streamlit dashboard | `streamlit run dashboard/streamlit_app/app.py` | Rendered without exceptions (Streamlit AppTest) |
| Flask dashboard | `python dashboard/flask_app/app.py` | `/` and `/api/anomalies` return HTTP 200 |
| Participant reports, live LOPO benchmark, heart-rate rule | through the dashboards | Smoke tests pass |
| Result figures | `python src/make_result_figures.py` | Drawn from `lakehouse/reports/` |
| Privacy rules (pseudonymised IDs, no recording timestamps) | `pytest -q` | Tested |

Tested on 12 December 2026 in a fresh virtual environment with **Python 3.13** and the versions pinned in `requirements.txt`: **10 of 10 tests pass**. The chart renderer uses Node.js with Chart.js if available (`dashboard/node_charts/package.json`) and otherwise falls back to matplotlib automatically.

## What cannot be reproduced from this repository
The six notebooks were executed on Kaggle Notebooks with the full raw data. They cannot be re-run from this repository because:
1. **Missing helper package.** Every notebook imports `teapipe` (`from teapipe import analysis, biosignal`), the project's own module for loading the lakehouse, signal processing and plotting. It was not part of the project archive used for this repository, so it is not published here and has not been re-created.
2. **Private raw data.** Building bronze → silver → gold needs the raw ECG/EEG and eye-tracking recordings, which are personal health data and are not published.

The notebooks therefore serve as a documented record of the method; their saved outputs were cleared for privacy. The numbers in the README come from `lakehouse/reports/`, which notebook 04 wrote in the final run.

## Re-running the full pipeline (team members with data access)
1. Place the `teapipe/` package in the repository root (the notebooks add the parent folder of `notebooks/` to `sys.path`).
2. Place the raw recordings where `teapipe` expects them; check them against `lakehouse/bronze/manifest.csv` (SHA-256).
3. Run notebooks 01 → 06 in order from the `notebooks/` folder.

## Determinism
Models and permutations use fixed seeds (`random_state=0`, `seed=1`, `seed=7` in notebooks 04 and 06; `seed=42` in the dashboard). Bootstrap confidence intervals can differ in the second decimal between runs.

## Expected key outputs
| Output | Value |
|---|---|
| Bronze manifest | 992 files, 3.33 GB |
| Gold `fact_viewing` | 300 rows (30 sessions × 10 images) |
| Heart-rate change, 15 pairs | +2.2 bpm (95% CI +0.5 to +3.8), exact p = 0.026, Holm-adjusted p = 0.33 |
| Tea − mint-water effect | −0.01 bpm (95% CI −3.6 to +3.6), p = 0.93 |
| Participants needed (d_z = 0.5, 80% power) | 34 |
