# Data dictionary

Gold layer of the lakehouse (`lakehouse/gold/`). All tables are CSV, UTF-8, comma-separated.
Keys: `participant_id` (P01–P06), `session_id` (S01–S30), `drink_id`, `stimulus_id`.

Column types, completeness and ranges below are generated from the published files. Units are part of the column name where they apply (`_bpm`, `_ms`, `_mm`, `_hz`, `_s`, `_px`).

## `dim_participant` (6 rows × 3 columns)

One row per pseudonymised participant (P01–P06): number of sessions and study phases attended.

| Column | Type | Non-null | Range / example |
|---|---|---|---|
| `participant_id` | text | 6/6 | P01, P02, P03, P04 … |
| `n_sessions` | number | 6/6 | 2 … 6 |
| `phases` | text | 6/6 | 1,2,3, 1,3, 3 |

## `dim_session` (30 rows × 42 columns)

One row per recording session (30): participant, phase, before/after timing, drink, device settings, signal-quality and synchronisation diagnostics. Recording dates and clock times were removed for privacy.

| Column | Type | Non-null | Range / example |
|---|---|---|---|
| `session_id` | text | 30/30 | S01, S02, S03, S04 … |
| `base` | text | 30/30 | P01_ph1_before, P01_ph1_after, P02_ph1_before, P02_ph1_after … |
| `participant_id` | text | 30/30 | P01, P02, P03, P04 … |
| `phase` | number | 30/30 | 1 … 3 |
| `timing` | text | 30/30 | before, after |
| `drink_id` | text | 30/30 | none, black_tea_mint, mint_control, green_tea_mint … |
| `stimulus_block_expected` | text | 30/30 | baseline, unverified, black_tea_ginger |
| `stimulus_block` | text | 30/30 | baseline, green_tea_mint, black_tea_ginger |
| `glasses_duration_s` | number | 30/30 | 150.5 … 205.9 |
| `imu_decoded` | bool | 30/30 | True |
| `gaze_samples` | number | 30/30 | 2.936e+04 … 4.041e+04 |
| `gaze_rate_hz` | number | 30/30 | 199.5 … 199.7 |
| `worn_frac` | number | 30/30 | 0.9512 … 1 |
| `n_blinks_total` | number | 30/30 | 2 … 162 |
| `fixation_type_code` | number | 30/30 | 1 … 1 |
| `wav_fs` | number | 30/30 | 5000 … 5000 |
| `wav_channels` | number | 30/30 | 2 … 2 |
| `wav_duration_s` | number | 30/30 | 149.6 … 236 |
| `n_markers_raw` | number | 30/30 | 10 … 11 |
| `n_markers_kept` | number | 30/30 | 10 … 11 |
| `ecg_channel` | number | 30/30 | 0 … 1 |
| `eeg_channel` | number | 30/30 | 0 … 1 |
| `ecg_score_ch0` | number | 30/30 | 0 … 0.8894 |
| `ecg_score_ch1` | number | 30/30 | 0 … 0.874 |
| `hr_guess_ch0` | number | 28/30 | 66.06 … 160.7 |
| `hr_guess_ch1` | number | 30/30 | 57.94 … 118.5 |
| `ecg_channel_confident` | bool | 30/30 | False, True |
| `ecg_polarity_flipped` | bool | 30/30 | False, True |
| `ecg_valid_beat_frac` | number | 30/30 | 0.8924 … 1 |
| `eeg_bad_frac` | number | 30/30 | 0 … 0.1815 |
| `offset_s` | number | 30/30 | -1.814 … 2.656 |
| `align_method` | text | 30/30 | luminance_step, audio_click, assumed_simultaneous |
| `click_offset_s` | number | 30/30 | -5.619 … 5.919 |
| `click_matches` | number | 30/30 | 2 … 9 |
| `click_spread_s` | number | 30/30 | 0.1172 … 0.3095 |
| `lum_offset_s` | number | 30/30 | -1.814 … 2.656 |
| `lum_matches` | number | 30/30 | 5 … 10 |
| `lum_spread_s` | number | 30/30 | 0.06596 … 0.245 |
| `n_cues_used` | number | 30/30 | 10 … 11 |
| `pupil_valid_frac` | number | 30/30 | 0.5948 … 0.9844 |
| `notes` | text | 10/30 | click and luminance offsets disagree (4.48 vs 2.11 s), dropped marker 10 at 138.682s (1.70 |
| `data_issue` | text | 1/30 | glasses_copy |

## `dim_drink` (5 rows × 8 columns)

One row per drink condition, including the mint-water control.

| Column | Type | Non-null | Range / example |
|---|---|---|---|
| `drink_id` | text | 5/5 | none, black_tea_mint, green_tea_mint, mint_control … |
| `drink_label` | text | 5/5 | No drink (baseline), Black tea + mint, Green tea + mint, Mint water (control) … |
| `tea_type` | text | 5/5 | none, black, green |
| `contains_caffeine` | number | 5/5 | 0 … 1 |
| `contains_mint` | number | 5/5 | 0 … 1 |
| `contains_ginger` | number | 5/5 | 0 … 1 |
| `is_control` | number | 5/5 | 0 … 1 |
| `role` | text | 5/5 | baseline, intervention, control |

## `dim_stimulus` (30 rows × 10 columns)

One row per stimulus image (30): task family, category and target.

| Column | Type | Non-null | Range / example |
|---|---|---|---|
| `stimulus_id` | text | 30/30 | BL01, BL02, BL03, BL04 … |
| `block` | text | 30/30 | baseline, black_tea_ginger, green_tea_mint |
| `position` | number | 30/30 | 1 … 10 |
| `test_code` | text | 30/30 | spiral, face_scene, depth, figure_ground … |
| `test_name` | text | 30/30 | Spiral Motion (Static Image), Face in Scene (Natural), 3D Depth Illusion (Complex), Figure |
| `category` | text | 30/30 | illusion, hidden_figure, ambiguous, hidden_shape … |
| `cognitive_demand` | text | 30/30 | illusory motion, pattern recognition, illusory depth, bistable perception … |
| `has_single_answer` | number | 30/30 | 0 … 1 |
| `target_content` | text | 30/30 | black-white spiral that seems to rotate, man's face in profile hidden in a forest with wat |
| `what_it_probes` | text | 30/30 | motion-illusion susceptibility; visual discomfort, holistic face detection inside clutter, |

## `fact_viewing` (300 rows × 52 columns)

Grain: one session × one image (300 rows). Per-viewing heart, HRV, EEG band-power, pupil, blink, fixation and gaze measures.

| Column | Type | Non-null | Range / example |
|---|---|---|---|
| `session_id` | text | 300/300 | S01, S02, S03, S04 … |
| `participant_id` | text | 300/300 | P01, P02, P03, P04 … |
| `drink_id` | text | 300/300 | none, black_tea_mint, mint_control, green_tea_mint … |
| `stimulus_id` | text | 300/300 | BL01, BL02, BL03, BL04 … |
| `phase` | number | 300/300 | 1 … 3 |
| `timing` | text | 300/300 | before, after |
| `position` | number | 300/300 | 1 … 10 |
| `test_code` | text | 300/300 | spiral, face_scene, depth, figure_ground … |
| `category` | text | 300/300 | illusion, hidden_figure, ambiguous, hidden_shape … |
| `window_s` | number | 300/300 | 10.06 … 18 |
| `pupil_mean_mm` | number | 300/300 | 2.508 … 5.019 |
| `pupil_sd_mm` | number | 300/300 | 0.06048 … 0.6106 |
| `pupil_rel_change_pct` | number | 300/300 | -32.6 … 17.93 |
| `pupil_late_minus_early_mm` | number | 300/300 | -1.244 … 1.125 |
| `pupil_valid_frac` | number | 300/300 | 0.4437 … 1 |
| `eyelid_aperture_mm` | number | 300/300 | 2.2 … 12.18 |
| `blink_count` | number | 300/300 | 0 … 21 |
| `blink_rate_per_min` | number | 300/300 | 0 … 84.05 |
| `blink_mean_dur_ms` | number | 210/300 | 160.1 … 485.4 |
| `fixation_count` | number | 300/300 | 0 … 49 |
| `fixation_rate_hz` | number | 300/300 | 0 … 2.829 |
| `fixation_mean_dur_ms` | number | 298/300 | 194.7 … 2.793e+04 |
| `fixation_max_dur_ms` | number | 298/300 | 570.6 … 2.793e+04 |
| `saccade_count` | number | 300/300 | 0 … 49 |
| `saccade_mean_amp_deg` | number | 298/300 | 0.7191 … 9.378 |
| `saccade_mean_peak_vel` | number | 298/300 | 1098 … 1.336e+04 |
| `gaze_dispersion_px` | number | 300/300 | 9.194 … 210.6 |
| `scanpath_length_px` | number | 293/300 | 16.69 … 5331 |
| `head_rot_deg_s` | number | 300/300 | 0.4717 … 5.073 |
| `scene_luminance` | number | 300/300 | 57.67 … 126.8 |
| `n_beats` | number | 300/300 | 5 … 27 |
| `valid_beat_frac` | number | 300/300 | 0.5556 … 1 |
| `hr_bpm` | number | 300/300 | 63.86 … 105 |
| `sdnn_ms` | number | 300/300 | 7.789 … 110.4 |
| `rmssd_ms` | number | 299/300 | 6.721 … 112.8 |
| `pnn50` | number | 299/300 | 0 … 0.7059 |
| `eeg_clean_segments` | number | 300/300 | 0 … 17 |
| `eeg_delta_abs` | number | 298/300 | 0.0112 … 6.533e+06 |
| `eeg_delta_rel` | number | 298/300 | 0.03905 … 0.9152 |
| `eeg_theta_abs` | number | 298/300 | 0.01327 … 1.219e+06 |
| `eeg_theta_rel` | number | 298/300 | 0.04661 … 0.4172 |
| `eeg_alpha_abs` | number | 298/300 | 0.01501 … 5.908e+05 |
| `eeg_alpha_rel` | number | 298/300 | 0.005027 … 0.4528 |
| `eeg_beta_abs` | number | 298/300 | 0.04589 … 5.121e+05 |
| `eeg_beta_rel` | number | 298/300 | 0.004357 … 0.5374 |
| `eeg_gamma_abs` | number | 298/300 | 0.008302 … 2.898e+04 |
| `eeg_gamma_rel` | number | 298/300 | 0.0001999 … 0.1599 |
| `eeg_beta_alpha` | number | 298/300 | 0.1909 … 5.153 |
| `eeg_theta_beta` | number | 298/300 | 0.1147 … 40.3 |
| `eeg_engagement` | number | 298/300 | 0.02342 … 3.239 |
| `eeg_alpha_peak_hz` | number | 298/300 | 7 … 14 |
| `pupil_lum_adjusted_mm` | number | 300/300 | 2.507 … 4.766 |

## `fact_session` (30 rows × 30 columns)

Grain: one session (30 rows). Whole-recording HRV and EEG measures.

| Column | Type | Non-null | Range / example |
|---|---|---|---|
| `session_id` | text | 30/30 | S01, S02, S03, S04 … |
| `sess_n_beats` | number | 30/30 | 143 … 318 |
| `sess_valid_beat_frac` | number | 30/30 | 0.8924 … 1 |
| `sess_hr_bpm` | number | 30/30 | 65.63 … 98.95 |
| `sess_sdnn_ms` | number | 30/30 | 24.14 … 58.5 |
| `sess_rmssd_ms` | number | 30/30 | 13.12 … 84.39 |
| `sess_pnn50` | number | 30/30 | 0 … 0.4733 |
| `sess_eeg_clean_segments` | number | 30/30 | 110 … 191 |
| `sess_eeg_delta_abs` | number | 30/30 | 0.01378 … 3.014e+06 |
| `sess_eeg_delta_rel` | number | 30/30 | 0.1105 … 0.7672 |
| `sess_eeg_theta_abs` | number | 30/30 | 0.01825 … 6.817e+05 |
| `sess_eeg_theta_rel` | number | 30/30 | 0.1154 … 0.2665 |
| `sess_eeg_alpha_abs` | number | 30/30 | 0.02089 … 4.177e+05 |
| `sess_eeg_alpha_rel` | number | 30/30 | 0.01548 … 0.2552 |
| `sess_eeg_beta_abs` | number | 30/30 | 0.05393 … 3.745e+05 |
| `sess_eeg_beta_rel` | number | 30/30 | 0.01226 … 0.4324 |
| `sess_eeg_gamma_abs` | number | 30/30 | 0.009451 … 2.039e+04 |
| `sess_eeg_gamma_rel` | number | 30/30 | 0.0006077 … 0.07578 |
| `sess_eeg_beta_alpha` | number | 30/30 | 0.3861 … 2.582 |
| `sess_eeg_theta_beta` | number | 30/30 | 0.3385 … 12.95 |
| `sess_eeg_engagement` | number | 30/30 | 0.07036 … 1.378 |
| `sess_eeg_alpha_peak_hz` | number | 30/30 | 7 … 11 |
| `sess_pupil_median_mm` | number | 30/30 | 2.882 … 4.406 |
| `sess_blink_rate_per_min` | number | 30/30 | 0.7765 … 61.3 |
| `sess_fixation_mean_dur_ms` | number | 30/30 | 414 … 1276 |
| `sess_fixation_rate_hz` | number | 30/30 | 0.7128 … 2.066 |
| `participant_id` | text | 30/30 | P01, P02, P03, P04 … |
| `phase` | number | 30/30 | 1 … 3 |
| `timing` | text | 30/30 | before, after |
| `drink_id` | text | 30/30 | none, black_tea_mint, mint_control, green_tea_mint … |

## `mart_before_after` (150 rows × 49 columns)

Grain: one before/after pair × one image (150 rows). Within-person changes (after − before) used by the statistics.

| Column | Type | Non-null | Range / example |
|---|---|---|---|
| `participant_id` | text | 150/150 | P01, P02, P03, P04 … |
| `phase` | number | 150/150 | 1 … 3 |
| `position` | number | 150/150 | 1 … 10 |
| `drink_id` | text | 150/150 | black_tea_mint, mint_control, green_tea_mint, black_tea_ginger |
| `test_code` | text | 150/150 | spiral, face_scene, depth, figure_ground … |
| `category` | text | 150/150 | illusion, hidden_figure, ambiguous, hidden_shape … |
| `delta_window_s` | number | 150/150 | -4.164 … 4.812 |
| `delta_pupil_mean_mm` | number | 150/150 | -1.098 … 1.006 |
| `delta_pupil_sd_mm` | number | 150/150 | -0.5152 … 0.4723 |
| `delta_pupil_rel_change_pct` | number | 150/150 | -31.65 … 15.45 |
| `delta_pupil_late_minus_early_mm` | number | 150/150 | -1.459 … 1.068 |
| `delta_pupil_valid_frac` | number | 150/150 | -0.3344 … 0.1542 |
| `delta_eyelid_aperture_mm` | number | 150/150 | -6.205 … 4.739 |
| `delta_blink_count` | number | 150/150 | -6 … 14 |
| `delta_blink_rate_per_min` | number | 150/150 | -23.29 … 56 |
| `delta_blink_mean_dur_ms` | number | 88/150 | -122.7 … 100.8 |
| `delta_fixation_count` | number | 150/150 | -28 … 37 |
| `delta_fixation_rate_hz` | number | 150/150 | -1.871 … 1.928 |
| `delta_fixation_mean_dur_ms` | number | 148/150 | -2.643e+04 … 3888 |
| `delta_fixation_max_dur_ms` | number | 148/150 | -1.929e+04 … 1.692e+04 |
| `delta_saccade_count` | number | 150/150 | -28 … 38 |
| `delta_saccade_mean_amp_deg` | number | 148/150 | -7.047 … 7.245 |
| `delta_saccade_mean_peak_vel` | number | 148/150 | -6322 … 5304 |
| `delta_gaze_dispersion_px` | number | 150/150 | -100.4 … 86.87 |
| `delta_scanpath_length_px` | number | 143/150 | -2672 … 3379 |
| `delta_head_rot_deg_s` | number | 150/150 | -3.341 … 4.087 |
| `delta_scene_luminance` | number | 150/150 | -14.43 … 47.01 |
| `delta_n_beats` | number | 150/150 | -12 … 14 |
| `delta_valid_beat_frac` | number | 150/150 | -0.2857 … 0.4444 |
| `delta_hr_bpm` | number | 150/150 | -6.846 … 15.17 |
| `delta_sdnn_ms` | number | 150/150 | -42.05 … 87.18 |
| `delta_rmssd_ms` | number | 149/150 | -49.75 … 71.24 |
| `delta_pnn50` | number | 149/150 | -0.3681 … 0.2778 |
| `delta_eeg_clean_segments` | number | 150/150 | -14 … 8 |
| `delta_eeg_delta_abs` | number | 148/150 | -1.357e+06 … 6.531e+06 |
| `delta_eeg_delta_rel` | number | 148/150 | -0.5406 … 0.7975 |
| `delta_eeg_theta_abs` | number | 148/150 | -3.464e+05 … 1.208e+06 |
| `delta_eeg_theta_rel` | number | 148/150 | -0.1961 … 0.1933 |
| `delta_eeg_alpha_abs` | number | 148/150 | -5.253e+04 … 5.869e+05 |
| `delta_eeg_alpha_rel` | number | 148/150 | -0.1822 … 0.2505 |
| `delta_eeg_beta_abs` | number | 148/150 | -8986 … 5.086e+05 |
| `delta_eeg_beta_rel` | number | 148/150 | -0.429 … 0.2921 |
| `delta_eeg_gamma_abs` | number | 148/150 | -348.6 … 2.877e+04 |
| `delta_eeg_gamma_rel` | number | 148/150 | -0.08832 … 0.1177 |
| `delta_eeg_beta_alpha` | number | 148/150 | -2.631 … 1.871 |
| `delta_eeg_theta_beta` | number | 148/150 | -27.4 … 39.91 |
| `delta_eeg_engagement` | number | 148/150 | -1.398 … 0.9348 |
| `delta_eeg_alpha_peak_hz` | number | 148/150 | -6.5 … 6 |
| `delta_pupil_lum_adjusted_mm` | number | 150/150 | -1.098 … 0.8158 |

## Result tables (`lakehouse/reports/`)

| File | Content |
|---|---|
| `nb04_pairs_tests.csv` | Within-person before/after tests per measure and drink group: mean change, 95% bootstrap CI, pairs up, Hedges g_z, exact permutation p, Holm-adjusted p |
| `nb04_did_mixed.csv` | Tea − mint-water difference-in-differences (mixed model): control change β0, extra tea effect β1, CI, within-person permutation p |
| `nb04_did_images.csv` | Image-level tea effect and tea × illusion interaction (standardised) |
| `nb04_mixed_after_family.csv` | Mixed models: after-drink effect and task-family effects |
| `nb04_tea_vs_mint_paired.csv`, `nb04_tea_vs_mint_paired_clean.csv` | Tea vs mint water within the 5 people who had both (clean = without the flagged duplicate file) |
| `nb04_power.csv` | Power analysis: smallest detectable effect with 5 people, people needed for d_z = 0.5 |
| `nb04_ml.csv`, `nb04_ml_improved.csv`, `nb04_ml_paired.csv` | Machine-learning evaluations from notebook 04 |

## Expected input format for new recordings

The pipeline expects, per session `P<nn>_ph<phase>_<before|after>`: the eye-tracker export (gaze, pupil, blinks, fixations, IMU, scene video) and one WAV file from the ECG/EEG recorder (5 kHz, 2 channels: ECG and 1-channel EEG). All 992 raw files are listed with size and SHA-256 hash in `lakehouse/bronze/manifest.csv` (60 ECG/EEG files, 932 eye-tracker files). Raw files are not published (see `DATA_PRIVACY.md`).
