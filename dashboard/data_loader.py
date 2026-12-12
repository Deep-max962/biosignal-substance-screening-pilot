from pathlib import Path
import json
from typing import Any
import pandas as pd


STUDY_CAVEATS: list[str] = [
    "Un-counterbalanced timing order: 'after' recordings always occurred after 'before' recordings.",
    "Room/lighting difference across phases: Phase 1 (dark room) differed from Phases 2-3 (bright office).",
    "Pilot sample size & power: small N (5 total / 4 clean paired participants); large tea effect (~9 bpm at 80% power) detectable, while N=34 paired is needed for dz=0.5 at 80% power.",
    "Signal/task constraints: single-channel EEG, cardiac spikes in Phase 3, 1-4 pairs per tea, and no key-press accuracy or reaction-time logs.",
]


def _read_csv_if_exists(path: Path) -> pd.DataFrame | None:
    if not path.exists():
        return None
    return pd.read_csv(path)


def _read_json_if_exists(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _enrich_stimulus_columns(df: pd.DataFrame | None) -> pd.DataFrame | None:
    """Adds non-breaking stimulus/family aliases while keeping test_code and category intact."""
    if df is None or df.empty:
        return df
    out = df.copy()
    if "test_code" in out.columns and "stimulus_name" not in out.columns:
        out["stimulus_name"] = out["test_code"].astype(str)
    if "category" in out.columns and "task_family" not in out.columns:
        out["task_family"] = out["category"].astype(str)
    return out


def _prepare_tea_vs_mint_summary(df: pd.DataFrame | None) -> pd.DataFrame | None:
    """Normalizes Tea vs. Mint paired tables for plotting effect sizes and control contrasts."""
    if df is None or df.empty:
        return None
    out = df.copy()
    if "measure" in out.columns and "metric" not in out.columns:
        out["metric"] = out["measure"].astype(str)
    if {"tea_change", "mint_water_change"}.issubset(out.columns) and "tea_minus_mint" not in out.columns:
        out["tea_minus_mint"] = pd.to_numeric(out["tea_change"], errors="coerce") - pd.to_numeric(
            out["mint_water_change"], errors="coerce"
        )
    return out


def get_project_root(root: Path | str | None = None) -> Path:
    if root is not None:
        return Path(root).resolve()
    here = Path(__file__).resolve()
    candidates = [Path.cwd(), *here.parents]
    for cand in candidates:
        if (cand / "lakehouse" / "gold").exists():
            return cand
    return Path.cwd()


def load_lakehouse_data(root: Path | str | None = None) -> dict[str, Any]:
    base = get_project_root(root)
    gold_dir = base / "lakehouse" / "gold"
    silver_dir = base / "lakehouse" / "silver"
    bronze_dir = base / "lakehouse" / "bronze"
    rep_dir = base / "lakehouse" / "reports"
    gaze_dir = base / "lakehouse" / "gaze"
    qc_dir = base / "lakehouse" / "qc"
    nb_exec_dir = base / "notebooks" if (base / "notebooks").exists() else base / "notebooks_executed"
    nb4_out_dir = nb_exec_dir / "nb4_outputs"
    nb5_out_dir = nb_exec_dir / "nb5_outputs"

    required_gold = {
        "participant": gold_dir / "dim_participant.csv",
        "session": gold_dir / "dim_session.csv",
        "drink": gold_dir / "dim_drink.csv",
        "stimulus": gold_dir / "dim_stimulus.csv",
        "fact_session": gold_dir / "fact_session.csv",
        "fact_viewing": gold_dir / "fact_viewing.csv",
        "mart": gold_dir / "mart_before_after.csv",
    }
    missing = [str(p) for p in required_gold.values() if not p.exists()]
    if missing:
        raise FileNotFoundError(
            f"Missing required gold lakehouse files under '{gold_dir}': {', '.join(missing)}"
        )

    data: dict[str, Any] = {
        "root": base,
        "gold_dir": gold_dir,
        "silver_dir": silver_dir,
        "bronze_dir": bronze_dir,
        "rep_dir": rep_dir,
        "gaze_dir": gaze_dir,
        "qc_dir": qc_dir,
        "nb4_out_dir": nb4_out_dir,
        "nb5_out_dir": nb5_out_dir,
    }

    for key, path in required_gold.items():
        df_loaded = pd.read_csv(path)
        if key in {"fact_viewing", "mart", "stimulus"}:
            df_loaded = _enrich_stimulus_columns(df_loaded)
        data[key] = df_loaded

    optional_csvs: dict[str, Path] = {
        "sessions_qc": silver_dir / "sessions_qc.csv",
        "slides_all": silver_dir / "slides_all.csv",
        "image_features_all": silver_dir / "image_features_all.csv",
        "manifest": bronze_dir / "manifest.csv",
        "gaze_index": gaze_dir / "index.csv",
        "ml": rep_dir / "nb04_ml.csv",
        "ml_improved": rep_dir / "nb04_ml_improved.csv",
        "ml_paired": rep_dir / "nb04_ml_paired.csv",
        "tea_vs_mint": rep_dir / "nb04_tea_vs_mint_paired.csv",
        "tea_vs_mint_clean": rep_dir / "nb04_tea_vs_mint_paired_clean.csv",
        "pairs_tests": rep_dir / "nb04_pairs_tests.csv",
        "did_mixed": rep_dir / "nb04_did_mixed.csv",
        "did_images": rep_dir / "nb04_did_images.csv",
        "mixed_after_family": rep_dir / "nb04_mixed_after_family.csv",
        "power": rep_dir / "nb04_power.csv",
        "nb4_inferential_summary": nb4_out_dir / "nb4_inferential_summary.csv",
        "nb4_ml_6models_lopo": nb4_out_dir / "nb4_ml_6models_lopo.csv",
        "nb4_ml_6models_permutation_null": nb4_out_dir / "nb4_ml_6models_permutation_null.csv",
        "nb5_action_roadmap": nb5_out_dir / "nb5_action_roadmap.csv",
        "nb5_inferential_synthesis": nb5_out_dir / "nb5_inferential_synthesis.csv",
        "nb5_ml_synthesis": nb5_out_dir / "nb5_ml_synthesis.csv",
    }
    for key, path in optional_csvs.items():
        loaded = _read_csv_if_exists(path)
        if key in {"tea_vs_mint", "tea_vs_mint_clean"}:
            loaded = _prepare_tea_vs_mint_summary(loaded)
        data[key] = loaded

    # Convenience aliases for downstream chart helpers without breaking existing keys
    data["tea_vs_mint_summary"] = data["tea_vs_mint"]
    data["tea_vs_mint_clean_summary"] = data["tea_vs_mint_clean"]
    data["effect_sizes_summary"] = data["tea_vs_mint_clean"] if data["tea_vs_mint_clean"] is not None else data["tea_vs_mint"]

    data["nb4_run_metadata"] = _read_json_if_exists(nb4_out_dir / "nb4_run_metadata.json")
    data["nb5_executive_summary"] = _read_json_if_exists(nb5_out_dir / "nb5_executive_summary.json")

    log_path = rep_dir / "pipeline_log.txt"
    data["pipeline_log"] = log_path.read_text(encoding="utf-8", errors="replace") if log_path.exists() else ""

    ses = data["session"]
    mart = data["mart"]

    flag_cols = [c for c in ["participant_id", "phase", "session_id", "data_issue"] if c in ses.columns]
    if not ses.empty and "data_issue" in ses.columns and flag_cols:
        flagged_rows = ses.loc[ses["data_issue"].notna(), flag_cols]
    else:
        flagged_rows = pd.DataFrame(columns=flag_cols or ["participant_id", "phase", "session_id", "data_issue"])

    n_participants = (
        int(ses["participant_id"].nunique())
        if not ses.empty and "participant_id" in ses.columns
        else 0
    )
    n_pairs = (
        int(mart[["participant_id", "phase"]].drop_duplicates().shape[0])
        if not mart.empty and {"participant_id", "phase"}.issubset(mart.columns)
        else 0
    )

    data["meta"] = {
        "n_participants": n_participants,
        "n_sessions": int(len(ses)),
        "n_pairs": n_pairs,
        "flagged_pairs": flagged_rows.to_dict(orient="records"),
        "study_caveats": list(STUDY_CAVEATS),
        "power_reference": {
            "pilot_detectable_hr_shift_bpm_80pct": 9.0,
            "target_paired_n_dz_0_5_80pct": 34,
            "paired_hr_rule_accuracy": 0.80,
            "paired_hr_rule_p": 0.018,
            "tea_vs_mint_chance_auc": 0.30,
        },
    }
    return data


def load_silver_session_file(silver_dir: Path, base_name: str, filename: str) -> pd.DataFrame | None:
    target = silver_dir / base_name / filename
    return _read_csv_if_exists(target)