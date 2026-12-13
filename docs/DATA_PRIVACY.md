# Data & privacy

Participants were members of the student team who volunteered for a class project. Their biosignals (ECG, EEG, eye movements, pupil size, scene video) are health-related personal data. The team agreed to publish the project; this repository follows these rules.

## Published
* Analysis code: notebooks (outputs cleared), dashboard code, figure script, tests.
* **Gold-layer feature tables** with pseudonymous IDs P01–P06: derived measures per session and per image viewing, not signals.
* Aggregated statistical result tables (`lakehouse/reports/`) and figures drawn from them.
* The raw-file manifest (pseudonymous file names, sizes, SHA-256 hashes) – it contains no data.

## Not published
* Raw ECG/EEG audio files and eye-tracker exports (bronze layer), and cleaned signals (silver layer).
* Scene-camera video, gaze images and gaze heatmaps.
* Names of participants or team members, and any mapping between people and P01–P06.
* Recording dates and clock times (removed from `dim_session`: `glasses_start_utc`, `date`, `clock_time`).
* Saved notebook outputs: they contained names in printed tables, so all outputs were cleared.
* Presentation slides and poster: they show names.

## Checks performed before publishing
* Every notebook, dashboard file, table and document was searched for team members' names: none found.
* Every figure was inspected visually.
* Automated tests (`tests/test_dashboard_smoke.py`) assert that all participant IDs match `P01`–`P06` and that no timestamp columns are present.
