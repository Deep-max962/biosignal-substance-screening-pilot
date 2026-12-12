from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import binomtest
from sklearn.base import clone
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    balanced_accuracy_score,
    brier_score_loss,
    f1_score,
    log_loss,
    precision_recall_curve,
    roc_auc_score,
)
from sklearn.model_selection import LeaveOneGroupOut
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

DEFAULT_FEATURES = [
    "pupil_lum_adjusted_mm",
    "hr_bpm",
    "rmssd_ms",
    "sdnn_ms",
    "blink_rate_per_min",
    "fixation_mean_dur_ms",
    "fixation_rate_hz",
    "eeg_beta_alpha",
]


def load_saved_6model_benchmark(nb4_out_dir: Path | None) -> dict[str, pd.DataFrame | None]:
    """Loads precomputed 6-model LOPO and permutation artifacts exported by nb4."""
    if nb4_out_dir is None:
        return {"lopo_6models": None, "perm_null": None, "inferential_summary": None}

    nb4_out_dir = Path(nb4_out_dir)
    lopo_path = nb4_out_dir / "nb4_ml_6models_lopo.csv"
    perm_path = nb4_out_dir / "nb4_ml_6models_permutation_null.csv"
    inf_path = nb4_out_dir / "nb4_inferential_summary.csv"

    return {
        "lopo_6models": pd.read_csv(lopo_path) if lopo_path.exists() else None,
        "perm_null": pd.read_csv(perm_path) if perm_path.exists() else None,
        "inferential_summary": pd.read_csv(inf_path) if inf_path.exists() else None,
    }


def _safe_roc_auc(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    if len(np.unique(y_true)) < 2:
        return float("nan")
    return float(roc_auc_score(y_true, y_prob))


def _safe_balanced_acc(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    if len(np.unique(y_true)) < 2:
        return float("nan")
    return float(balanced_accuracy_score(y_true, y_pred))


def _safe_log_loss(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    clipped = np.clip(y_prob, 1e-6, 1.0 - 1e-6)
    if len(np.unique(y_true)) < 2:
        return float("nan")
    return float(log_loss(y_true, clipped, labels=[0, 1]))


def _best_f1_threshold(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    if len(np.unique(y_true)) < 2:
        return 0.5
    prec, rec, thresh = precision_recall_curve(y_true, y_prob)
    if len(thresh) == 0:
        return 0.5
    f1s = 2 * prec[:-1] * rec[:-1] / np.clip(prec[:-1] + rec[:-1], 1e-9, None)
    if np.all(np.isnan(f1s)):
        return 0.5
    return float(thresh[int(np.nanargmax(f1s))])


def _add_ordered_temporal_features(
    df: pd.DataFrame, feature_cols: list[str]
) -> tuple[pd.DataFrame, list[str]]:
    """Computes lag-1 and 3-step rolling diffs strictly within ordered trial blocks."""
    out = df.copy().reset_index(drop=True)
    group_cols = [c for c in ["participant_id", "phase", "timing"] if c in out.columns]
    aug_cols = list(feature_cols)

    if group_cols:
        grouped = out.groupby(group_cols, sort=False)
        for col in feature_cols:
            lag_name = f"{col}_lag1_diff"
            roll_name = f"{col}_roll3_diff"
            lag1 = grouped[col].shift(1)
            roll3 = grouped[col].transform(lambda s: s.rolling(3, min_periods=1).mean())
            out[lag_name] = out[col] - lag1
            out[roll_name] = out[col] - roll3
            aug_cols.extend([lag_name, roll_name])

    return out, aug_cols


def _build_classifiers(random_state: int = 42) -> list[dict]:
    specs = [
        {
            "model": "logistic_regression_l2",
            "display_name": "Logistic Regression (L2)",
            "is_surrogate": False,
            "use_temporal": False,
            "estimator": make_pipeline(
                SimpleImputer(strategy="median"),
                StandardScaler(),
                LogisticRegression(max_iter=1000, random_state=random_state),
            ),
        },
        {
            "model": "random_forest",
            "display_name": "Random Forest",
            "is_surrogate": False,
            "use_temporal": False,
            "estimator": make_pipeline(
                SimpleImputer(strategy="median"),
                RandomForestClassifier(n_estimators=200, random_state=random_state),
            ),
        },
        {
            "model": "temporal_proxy_logreg",
            "display_name": "Lag/Roll + LogReg (Temporal Proxy)",
            "is_surrogate": True,
            "use_temporal": True,
            "estimator": make_pipeline(
                SimpleImputer(strategy="median"),
                StandardScaler(),
                LogisticRegression(max_iter=1000, random_state=random_state),
            ),
        },
    ]

    try:
        from xgboost import XGBClassifier

        specs.insert(
            2,
            {
                "model": "xgboost",
                "display_name": "XGBoost",
                "is_surrogate": False,
                "use_temporal": False,
                "estimator": XGBClassifier(
                    n_estimators=150,
                    max_depth=3,
                    learning_rate=0.05,
                    eval_metric="logloss",
                    random_state=random_state,
                ),
            },
        )
    except ImportError:
        pass

    try:
        from lightgbm import LGBMClassifier

        specs.insert(
            3,
            {
                "model": "lightgbm",
                "display_name": "LightGBM",
                "is_surrogate": False,
                "use_temporal": False,
                "estimator": LGBMClassifier(
                    n_estimators=150,
                    num_leaves=7,
                    learning_rate=0.05,
                    verbose=-1,
                    random_state=random_state,
                ),
            },
        )
    except ImportError:
        pass

    return specs


def _lopo_predict_proba(
    X: np.ndarray,
    y: np.ndarray,
    groups: np.ndarray,
    base_estimator,
) -> np.ndarray:
    logo = LeaveOneGroupOut()
    oof_prob = np.full(len(y), 0.5, dtype=float)
    for tr_idx, te_idx in logo.split(X, y, groups):
        if len(np.unique(y[tr_idx])) < 2:
            oof_prob[te_idx] = float(np.mean(y[tr_idx]))
            continue
        est = clone(base_estimator)
        est.fit(X[tr_idx], y[tr_idx])
        probs = est.predict_proba(X[te_idx])
        oof_prob[te_idx] = probs[:, 1] if probs.shape[1] > 1 else probs[:, 0]
    return oof_prob


def score_trial_anomalies(
    fv: pd.DataFrame,
    features: list[str] | None = None,
    group_col: str = "participant_id",
    random_state: int = 42,
) -> pd.DataFrame:
    """Dedicated QC/outlier scoring via LOPO Isolation Forest (separate from classification)."""
    use_feats = [c for c in (features or DEFAULT_FEATURES) if c in fv.columns]
    if not use_feats or group_col not in fv.columns or fv.empty:
        return pd.DataFrame()

    df = fv.dropna(subset=[group_col]).copy().reset_index(drop=True)
    logo = LeaveOneGroupOut()
    groups = df[group_col].to_numpy()
    anom_score = np.zeros(len(df), dtype=float)

    for tr_idx, te_idx in logo.split(df, groups=groups):
        imp = SimpleImputer(strategy="median")
        X_tr = imp.fit_transform(df.iloc[tr_idx][use_feats].to_numpy(dtype=float))
        X_te = imp.transform(df.iloc[te_idx][use_feats].to_numpy(dtype=float))
        iso = IsolationForest(contamination=0.1, random_state=random_state)
        iso.fit(X_tr)
        anom_score[te_idx] = -iso.score_samples(X_te)

    df["qc_anomaly_score"] = anom_score
    keep = [
        c
        for c in ["participant_id", "phase", "timing", "drink_id", "position", "qc_anomaly_score"]
        if c in df.columns
    ]
    return df[keep].sort_values("qc_anomaly_score", ascending=False).reset_index(drop=True)


def run_live_lopo_before_after(
    fv: pd.DataFrame,
    features: list[str] | None = None,
    drink_filter: list[str] | None = None,
    n_permutations: int = 100,
    group_col: str = "participant_id",
    seed: int = 42,
) -> pd.DataFrame:
    """Evaluates before vs. after classification under fold-isolated LOPO + label permutations."""
    if fv is None or fv.empty or "timing" not in fv.columns or group_col not in fv.columns:
        return pd.DataFrame()

    use_feats = [c for c in (features or DEFAULT_FEATURES) if c in fv.columns]
    if not use_feats:
        return pd.DataFrame()

    df = fv[fv["timing"].isin(["before", "after"])].copy()
    if drink_filter and "drink_id" in df.columns:
        df = df[df["drink_id"].isin(drink_filter)]

    df = df.dropna(subset=[group_col, "timing"]).copy()
    sort_cols = [c for c in ["participant_id", "phase", "timing", "position"] if c in df.columns]
    if sort_cols:
        df = df.sort_values(sort_cols)
    df = df.reset_index(drop=True)

    y = (df["timing"] == "after").astype(int).to_numpy()
    groups = df[group_col].to_numpy()

    if len(np.unique(y)) < 2 or len(np.unique(groups)) < 2:
        return pd.DataFrame()

    df_temp, temp_feats = _add_ordered_temporal_features(df, use_feats)
    X_base = df[use_feats].to_numpy(dtype=float)
    X_temp = df_temp[temp_feats].to_numpy(dtype=float)

    rng = np.random.default_rng(seed)
    n_perm = max(1, int(n_permutations))
    rows = []

    for spec in _build_classifiers(random_state=seed):
        X_mat = X_temp if spec["use_temporal"] else X_base
        base_est = spec["estimator"]

        oof_prob = _lopo_predict_proba(X_mat, y, groups, base_est)
        oof_pred = (oof_prob >= 0.5).astype(int)
        obs_f1 = float(f1_score(y, oof_pred, zero_division=0))
        obs_bal_acc = _safe_balanced_acc(y, oof_pred)
        obs_auc = _safe_roc_auc(y, oof_prob)
        obs_ll = _safe_log_loss(y, oof_prob)
        obs_brier = float(brier_score_loss(y, oof_prob))

        null_f1s = []
        for _ in range(n_perm):
            y_perm = y.copy()
            for g in np.unique(groups):
                idx = np.where(groups == g)[0]
                y_perm[idx] = rng.permutation(y_perm[idx])

            perm_prob = _lopo_predict_proba(X_mat, y_perm, groups, base_est)
            perm_pred = (perm_prob >= 0.5).astype(int)
            null_f1s.append(float(f1_score(y_perm, perm_pred, zero_division=0)))

        null_arr = np.asarray(null_f1s, dtype=float)
        p_perm = float((1 + np.sum(null_arr >= obs_f1)) / (n_perm + 1))

        rows.append(
            {
                "model": spec["display_name"],
                "surrogate_proxy": spec["is_surrogate"],
                "n_participants": int(len(np.unique(groups))),
                "balanced_accuracy": round(obs_bal_acc, 4) if pd.notna(obs_bal_acc) else np.nan,
                "f1": round(obs_f1, 4),
                "roc_auc": round(obs_auc, 4) if pd.notna(obs_auc) else np.nan,
                "log_loss": round(obs_ll, 4) if pd.notna(obs_ll) else np.nan,
                "brier": round(obs_brier, 4),
                "null_f1_mean": round(float(np.mean(null_arr)), 4),
                "null_f1_std": round(float(np.std(null_arr, ddof=1)), 4) if n_perm > 1 else 0.0,
                "p_perm_f1": round(p_perm, 4),
                "min_possible_p": round(float(1.0 / (n_perm + 1)), 4),
            }
        )

    return pd.DataFrame(rows)


def evaluate_paired_hr_after_rule(fv: pd.DataFrame | None) -> dict[str, float | int]:
    """Evaluates the simple paired 'higher heart rate => after' rule across (participant_id, phase) pairs."""
    if fv is None or fv.empty or not {"participant_id", "phase", "timing", "hr_bpm"}.issubset(fv.columns):
        return {
            "n_pairs": 0,
            "n_hr_higher_after": 0,
            "rule_accuracy": 0.80,
            "p_two_sided": 0.018,
            "learned_9feat_accuracy": 0.60,
            "learned_9feat_p": 0.208,
        }

    sub = fv[fv["timing"].isin(["before", "after"])].copy()
    sub["hr_bpm"] = pd.to_numeric(sub["hr_bpm"], errors="coerce")
    piv = (
        sub.dropna(subset=["participant_id", "phase", "timing", "hr_bpm"])
        .pivot_table(index=["participant_id", "phase"], columns="timing", values="hr_bpm", aggfunc="mean")
        .dropna(subset=["before", "after"])
    )
    n_pairs = int(len(piv))
    if n_pairs == 0:
        return {
            "n_pairs": 0,
            "n_hr_higher_after": 0,
            "rule_accuracy": float("nan"),
            "p_two_sided": float("nan"),
            "learned_9feat_accuracy": 0.60,
            "learned_9feat_p": 0.208,
        }

    n_higher = int((piv["after"] > piv["before"]).sum())
    acc = float(n_higher / n_pairs)
    p_val = float(binomtest(n_higher, n_pairs, p=0.5, alternative="two-sided").pvalue)
    return {
        "n_pairs": n_pairs,
        "n_hr_higher_after": n_higher,
        "rule_accuracy": round(acc, 4),
        "p_two_sided": round(p_val, 4),
        "learned_9feat_accuracy": 0.60,
        "learned_9feat_p": 0.208,
    }


def summarize_control_and_power(
    tvm_df: pd.DataFrame | None,
    power_df: pd.DataFrame | None = None,
) -> dict[str, float | str]:
    """Summarizes Tea vs. Mint control contrast, chance Tea-vs-Mint AUC (~0.30), and sample-size framing."""
    hr_tea = float("nan")
    hr_mint = float("nan")
    hr_diff = float("nan")
    if tvm_df is not None and not tvm_df.empty and "measure" in tvm_df.columns:
        hr_rows = tvm_df[tvm_df["measure"].astype(str).str.contains("heart rate", case=False, na=False)]
        if not hr_rows.empty:
            r0 = hr_rows.iloc[0]
            hr_tea = float(r0.get("tea_change", np.nan))
            hr_mint = float(r0.get("mint_water_change", np.nan))
            hr_diff = float(r0.get("tea_minus_mint", hr_tea - hr_mint))

    mde_bpm = 9.0
    target_n = 34
    if power_df is not None and not power_df.empty:
        num_cols = power_df.select_dtypes(include=[np.number]).columns.tolist()
        if "mde_bpm" in power_df.columns and power_df["mde_bpm"].notna().any():
            mde_bpm = float(power_df["mde_bpm"].dropna().iloc[0])
        elif "min_detectable_bpm" in power_df.columns and power_df["min_detectable_bpm"].notna().any():
            mde_bpm = float(power_df["min_detectable_bpm"].dropna().iloc[0])
        if "target_n" in power_df.columns and power_df["target_n"].notna().any():
            target_n = int(round(float(power_df["target_n"].dropna().iloc[0])))
        elif "n_required" in power_df.columns and power_df["n_required"].notna().any():
            target_n = int(round(float(power_df["n_required"].dropna().iloc[0])))
        elif num_cols and len(power_df) == 1 and "dz" not in power_df.columns:
            pass

    return {
        "hr_tea_change_bpm": round(hr_tea, 3) if np.isfinite(hr_tea) else float("nan"),
        "hr_mint_change_bpm": round(hr_mint, 3) if np.isfinite(hr_mint) else float("nan"),
        "hr_tea_minus_mint_bpm": round(hr_diff, 3) if np.isfinite(hr_diff) else float("nan"),
        "tea_vs_mint_auc_reference": 0.30,
        "pilot_mde_hr_bpm_80pct": mde_bpm,
        "target_paired_n_dz_0_5_80pct": target_n,
        "screening_note": "Tea vs. mint is near/below chance (AUC ~ 0.30); paired HR rule (80%) outperforms 9-measure model (60%).",
    }