from pathlib import Path
from typing import Any
import pandas as pd


def _clean_optional_str(val: Any) -> str | None:
    if val is None or pd.isna(val):
        return None
    text = str(val).strip()
    return text if text else None


def get_before_after_pairs(ses: pd.DataFrame) -> pd.DataFrame:
    cols = ["participant_id", "phase", "session_id", "timing", "drink_id"]
    if "base" in ses.columns:
        cols.append("base")
    if "data_issue" in ses.columns:
        cols.append("data_issue")

    sub = ses[[c for c in cols if c in ses.columns]].copy()
    if sub.empty or not {"participant_id", "phase", "timing"}.issubset(sub.columns):
        return pd.DataFrame(
            columns=[
                "participant_id",
                "phase",
                "before_sid",
                "before_base",
                "before_issue",
                "after_sid",
                "after_base",
                "drink_id",
                "after_issue",
                "has_issue",
            ]
        )

    if "base" not in sub.columns:
        sub["base"] = sub["session_id"]
    if "data_issue" not in sub.columns:
        sub["data_issue"] = pd.NA

    bef = sub[sub["timing"] == "before"][
        ["participant_id", "phase", "session_id", "base", "data_issue"]
    ].rename(
        columns={
            "session_id": "before_sid",
            "base": "before_base",
            "data_issue": "before_issue",
        }
    )
    aft = sub[sub["timing"] == "after"][
        ["participant_id", "phase", "session_id", "base", "drink_id", "data_issue"]
    ].rename(
        columns={
            "session_id": "after_sid",
            "base": "after_base",
            "data_issue": "after_issue",
        }
    )
    merged = pd.merge(bef, aft, on=["participant_id", "phase"], how="outer")
    merged["has_issue"] = merged["before_issue"].notna() | merged["after_issue"].notna()
    return merged.sort_values(["participant_id", "phase"]).reset_index(drop=True)


def get_gaze_pair_paths(
    gaze_dir: Path | None,
    before_sid: str | None,
    after_sid: str | None,
    position: int,
) -> dict[str, str | None]:
    pos_str = f"{int(position):02d}"
    b_sid = _clean_optional_str(before_sid)
    a_sid = _clean_optional_str(after_sid)
    b_path = (gaze_dir / f"{b_sid}_{pos_str}.png") if (gaze_dir and b_sid) else None
    a_path = (gaze_dir / f"{a_sid}_{pos_str}.png") if (gaze_dir and a_sid) else None
    return {
        "before_gaze": str(b_path) if (b_path and b_path.exists()) else None,
        "after_gaze": str(a_path) if (a_path and a_path.exists()) else None,
    }


def build_participant_report(
    participant_id: str,
    fs: pd.DataFrame,
    mart: pd.DataFrame,
    ses: pd.DataFrame,
    gaze_dir: Path | None = None,
    qc_dir: Path | None = None,
    exclude_flagged: bool = False,
) -> dict[str, Any]:
    p_ses = ses[ses["participant_id"] == participant_id].copy()
    if {"phase", "timing"}.issubset(p_ses.columns):
        p_ses = p_ses.sort_values(["phase", "timing"])
    p_fs = fs[fs["participant_id"] == participant_id].copy() if "participant_id" in fs.columns else pd.DataFrame()
    p_mart = mart[mart["participant_id"] == participant_id].copy() if "participant_id" in mart.columns else pd.DataFrame()

    flagged_phases: set = set()
    if "data_issue" in p_ses.columns and "phase" in p_ses.columns:
        flagged_phases = set(p_ses.loc[p_ses["data_issue"].notna(), "phase"].dropna().unique().tolist())

    if exclude_flagged and flagged_phases:
        if "phase" in p_ses.columns:
            p_ses = p_ses[~p_ses["phase"].isin(flagged_phases)]
        if not p_fs.empty and "phase" in p_fs.columns:
            p_fs = p_fs[~p_fs["phase"].isin(flagged_phases)]
        if not p_mart.empty and "phase" in p_mart.columns:
            p_mart = p_mart[~p_mart["phase"].isin(flagged_phases)]

    delta_cols = [
        c
        for c in [
            "delta_hr_bpm",
            "delta_rmssd_ms",
            "delta_sdnn_ms",
            "delta_pupil_lum_adjusted_mm",
            "delta_blink_rate_per_min",
            "delta_fixation_mean_dur_ms",
            "delta_eeg_beta_alpha",
        ]
        if c in p_mart.columns
    ]

    set_summary = (
        p_mart.groupby(["phase", "drink_id"], as_index=False)[delta_cols]
        .mean()
        .sort_values("phase")
        if not p_mart.empty and delta_cols and {"phase", "drink_id"}.issubset(p_mart.columns)
        else pd.DataFrame()
    )

    tea_vs_mint = None
    if not set_summary.empty and "drink_id" in set_summary.columns:
        tea_rows = set_summary[set_summary["drink_id"] != "mint_control"]
        mint_rows = set_summary[set_summary["drink_id"] == "mint_control"]
        if not tea_rows.empty and not mint_rows.empty:
            t_mean = tea_rows[delta_cols].mean(skipna=True)
            m_mean = mint_rows[delta_cols].mean(skipna=True)
            tea_vs_mint = (
                pd.DataFrame(
                    {
                        "tea_delta": t_mean,
                        "mint_control_delta": m_mean,
                        "tea_minus_mint": t_mean - m_mean,
                    }
                )
                .reset_index()
                .rename(columns={"index": "metric"})
            )

    qc_cols = [
        c
        for c in [
            "session_id",
            "base",
            "phase",
            "timing",
            "drink_id",
            "date",
            "clock_time",
            "worn_frac",
            "pupil_valid_frac",
            "ecg_valid_beat_frac",
            "eeg_bad_frac",
            "data_issue",
        ]
        if c in p_ses.columns
    ]

    pairs_df = get_before_after_pairs(p_ses)
    paired_media = []
    for _, pr in pairs_df.iterrows():
        b_sid = _clean_optional_str(pr.get("before_sid"))
        a_sid = _clean_optional_str(pr.get("after_sid"))
        b_base = _clean_optional_str(pr.get("before_base")) or b_sid
        a_base = _clean_optional_str(pr.get("after_base")) or a_sid
        drink = _clean_optional_str(pr.get("drink_id"))

        b_sig = (qc_dir / f"{b_sid}_{b_base}_signals.png") if (qc_dir and b_sid and b_base) else None
        a_sig = (qc_dir / f"{a_sid}_{a_base}_signals.png") if (qc_dir and a_sid and a_base) else None
        b_con = (qc_dir / f"{b_sid}_{b_base}_contact.jpg") if (qc_dir and b_sid and b_base) else None
        a_con = (qc_dir / f"{a_sid}_{a_base}_contact.jpg") if (qc_dir and a_sid and a_base) else None

        phase_val = int(pr["phase"]) if pd.notna(pr.get("phase")) else None

        paired_media.append(
            {
                "phase": phase_val,
                "drink_id": drink,
                "before_sid": b_sid,
                "after_sid": a_sid,
                "has_issue": bool(pr.get("has_issue", False)),
                "before_signals": str(b_sig) if (b_sig and b_sig.exists()) else None,
                "after_signals": str(a_sig) if (a_sig and a_sig.exists()) else None,
                "before_contact": str(b_con) if (b_con and b_con.exists()) else None,
                "after_contact": str(a_con) if (a_con and a_con.exists()) else None,
            }
        )

    phases = (
        sorted(p_ses["phase"].dropna().unique().tolist())
        if "phase" in p_ses.columns and not p_ses.empty
        else []
    )

    return {
        "participant_id": participant_id,
        "n_sessions": int(len(p_ses)),
        "phases": phases,
        "flagged_phases": sorted(flagged_phases),
        "session_table": p_ses[qc_cols] if qc_cols else p_ses,
        "set_summary": set_summary,
        "tea_vs_mint": tea_vs_mint,
        "paired_media": paired_media,
    }


def render_report_markdown(rep: dict[str, Any], cohort_n: int = 6) -> str:
    lines = [
        f"# Individual Report — {rep['participant_id']}",
        f"- **Sessions:** {rep['n_sessions']}",
        f"- **Phases:** {rep['phases']}",
        f"- *Note: Exploratory per-participant summary for a pilot cohort (N = {cohort_n}).*",
    ]
    if rep.get("flagged_phases"):
        lines.append(f"- **Flagged phases:** {rep['flagged_phases']}")
    if rep.get("set_summary") is not None and not rep["set_summary"].empty:
        lines.append("\n## Mean After − Before Change by Set\n")
        lines.append(rep["set_summary"].round(3).to_markdown(index=False))
    if rep.get("tea_vs_mint") is not None and not rep["tea_vs_mint"].empty:
        lines.append("\n## Mean Within-Person Tea vs. Mint Control (Across Available Sets)\n")
        lines.append(rep["tea_vs_mint"].round(3).to_markdown(index=False))
    return "\n".join(lines)