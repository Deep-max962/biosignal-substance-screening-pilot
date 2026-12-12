from pathlib import Path
import hashlib
import sys

ROOT_DIR = Path(__file__).resolve().parents[2]
DASH_DIR = Path(__file__).resolve().parents[1]
for p in (str(ROOT_DIR), str(DASH_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import pandas as pd
import plotly.express as px
import streamlit as st
from data_loader import STUDY_CAVEATS, load_lakehouse_data
from individual_report import (
    build_participant_report,
    get_gaze_pair_paths,
    render_report_markdown,
)
from ml_section import (
    DEFAULT_FEATURES,
    evaluate_paired_hr_after_rule,
    load_saved_6model_benchmark,
    run_live_lopo_before_after,
    score_trial_anomalies,
    summarize_control_and_power,
)
from node_charts.renderer import (
    render_category_comparison_chart,
    render_conclusive_effects_chart,
    render_ecg_before_after_chart,
    render_eeg_before_after_chart,
    render_effect_size_gz_chart,
    render_gaze_spread_chart,
    render_lopo_chart,
    render_participant_consistency_chart,
    render_pupil_by_drink_chart,
    render_sequential_position_chart,
    render_stimulus_landscape_chart,
    render_tea_vs_mint_chart,
    render_tea_vs_mint_paired_chart,
)

st.set_page_config(page_title="Tea & Visual Perception Studio", layout="wide")

css_path = Path(__file__).resolve().parent / "style.css"
if css_path.exists():
    st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

st.markdown(
    """
    <div class="hero-banner">
      <h1>Tea vs. Mint Control — Multimodal Perception &amp; Physiology Studio</h1>
      <p>All-cohort overview · EEG, ECG &amp; eye-tracking pupilometry with before/after pics · Comparative &amp; sequential curves · 6-model LOPO &amp; conclusive evaluation</p>
    </div>
    """,
    unsafe_allow_html=True,
)


def _df_fingerprint(df: pd.DataFrame | None) -> str:
    if df is None or df.empty:
        return "empty"
    row_hashes = pd.util.hash_pandas_object(df, index=True).to_numpy().tobytes()
    col_sig = "|".join(f"{c}:{dt}" for c, dt in zip(df.columns, df.dtypes))
    payload = col_sig.encode("utf-8") + b"\x00" + row_hashes
    return hashlib.sha256(payload).hexdigest()


def _filter_flagged_df(df: pd.DataFrame | None, ses: pd.DataFrame, exclude_flagged: bool) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame()
    out = df.copy()
    if not exclude_flagged or not {"participant_id", "phase"}.issubset(out.columns):
        return out
    if {"participant_id", "phase", "data_issue"}.issubset(ses.columns):
        flagged_pairs = set(
            zip(
                ses.loc[ses["data_issue"].notna(), "participant_id"],
                ses.loc[ses["data_issue"].notna(), "phase"],
            )
        )
        if flagged_pairs:
            mask = [
                (r.participant_id, r.phase) in flagged_pairs
                for r in out[["participant_id", "phase"]].itertuples(index=False)
            ]
            out = out.loc[[not m for m in mask]].copy()
    return out


def _render_chart_image(chart_path: Path, caption: str | None = None) -> None:
    path = Path(chart_path)
    if path.exists():
        st.image(str(path), caption=caption, width="stretch")


@st.cache_data(show_spinner=False)
def _cached_load_lakehouse(root_str: str) -> dict:
    return load_lakehouse_data(Path(root_str))


@st.cache_data(show_spinner="Running LOPO & permutation tests...")
def _cached_lopo(
    fv_fingerprint: str,
    features: tuple[str, ...],
    drink_filter: tuple[str, ...],
    n_permutations: int,
    seed: int,
    _fv: pd.DataFrame,
) -> pd.DataFrame:
    return run_live_lopo_before_after(
        _fv,
        features=list(features),
        drink_filter=list(drink_filter) if drink_filter else None,
        n_permutations=n_permutations,
        seed=seed,
    )


@st.cache_data(show_spinner=False)
def _cached_anomalies(
    fv_fingerprint: str,
    features: tuple[str, ...],
    seed: int,
    _fv: pd.DataFrame,
) -> pd.DataFrame:
    return score_trial_anomalies(_fv, features=list(features), random_state=seed)


data = _cached_load_lakehouse(str(ROOT_DIR))
ses = data["session"]
fs = data["fact_session"]
fv = data["fact_viewing"]
mart = data["mart"]
meta = data.get("meta", {})
saved_6m = load_saved_6model_benchmark(data.get("nb4_out_dir"))

st.sidebar.header("Global Controls")
exclude_flagged = st.sidebar.checkbox("Exclude flagged session (P04 / S25)", value=False)
drink_options = sorted(mart["drink_id"].dropna().unique().tolist()) if "drink_id" in mart.columns else []
drink_filter = st.sidebar.multiselect(
    "Drinks in mart / ML",
    drink_options,
    default=drink_options,
)
participant_sel = st.sidebar.selectbox(
    "Participant focus",
    sorted(ses["participant_id"].dropna().unique().tolist()),
)
n_perms = st.sidebar.slider("LOPO permutations", 20, 250, 100, 10)

fs_f = _filter_flagged_df(fs, ses, exclude_flagged)
mart_f = _filter_flagged_df(mart, ses, exclude_flagged)
fv_f = _filter_flagged_df(fv, ses, exclude_flagged)
if drink_filter and "drink_id" in mart_f.columns:
    mart_f = mart_f[mart_f["drink_id"].isin(drink_filter)]

n_participants = int(meta.get("n_participants") or ses["participant_id"].nunique())
n_pairs = (
    int(mart_f[["participant_id", "phase"]].drop_duplicates().shape[0])
    if (not mart_f.empty and {"participant_id", "phase"}.issubset(mart_f.columns))
    else 0
)
mean_hr_d = (
    float(mart_f["delta_hr_bpm"].mean())
    if (not mart_f.empty and "delta_hr_bpm" in mart_f.columns)
    else 0.0
)

rf_auc = 0.6576
if data.get("ml") is not None and not data["ml"].empty:
    ml_df = data["ml"]
    auc_col = "roc_auc" if "roc_auc" in ml_df.columns else ("LOPO AUC" if "LOPO AUC" in ml_df.columns else None)
    if "model" in ml_df.columns and auc_col:
        rf_rows = ml_df.loc[ml_df["model"].astype(str).str.lower() == "random forest", auc_col]
        if not rf_rows.empty and pd.notna(rf_rows.iloc[0]):
            rf_auc = float(rf_rows.iloc[0])

st.info(
    f"Pilot cohort: N = {n_participants} participants ({n_pairs} active pairs in view) · "
    f"Permutation resolution at {n_perms} permutations: min p = 1/{n_perms + 1} = {1.0 / (n_perms + 1):.4f}. "
    "Treat subject-level and small-N tests as exploratory (un-counterbalanced order; Phase 1 dark room vs. Phases 2-3 bright office)."
)

k1, k2, k3, k4 = st.columns(4)
k1.markdown(
    f'<div class="kpi-card"><div class="kpi-label">Cohort Sessions</div><div class="kpi-value">{len(ses)}</div><div class="kpi-sub">{n_participants} participants · {len(fv_f)} viewing windows</div></div>',
    unsafe_allow_html=True,
)
k2.markdown(
    f'<div class="kpi-card"><div class="kpi-label">Active Pairs</div><div class="kpi-value">{n_pairs}</div><div class="kpi-sub">Before / after sets in current view</div></div>',
    unsafe_allow_html=True,
)
k3.markdown(
    f'<div class="kpi-card"><div class="kpi-label">Mean Δ Heart Rate</div><div class="kpi-value">{mean_hr_d:+.2f} bpm</div><div class="kpi-sub">After − before across active sets</div></div>',
    unsafe_allow_html=True,
)
k4.markdown(
    f'<div class="kpi-card"><div class="kpi-label">Before/After LOPO AUC</div><div class="kpi-value">{rf_auc:.3f}</div><div class="kpi-sub">Random Forest (nb04 reference)</div></div>',
    unsafe_allow_html=True,
)

tab_cohort, tab_modalities, tab_comp_seq, tab_ind, tab_concl = st.tabs([
    "1. Cohort Overview",
    "2. EEG, ECG & Pupil + Pics",
    "3. Comparative & Sequential",
    "4. Individual Report",
    "5. ML & Conclusive Graphs",
])

with tab_cohort:
    st.markdown(
        '<div class="section-note">Overall comparison across all participants comparing tea formulations against mint water control and before/after shifts (tea vs. mint shows near-zero extra shift).</div>',
        unsafe_allow_html=True,
    )
    c1, c2 = st.columns(2)
    with c1:
        if data.get("tea_vs_mint") is not None:
            _render_chart_image(render_tea_vs_mint_chart(data["tea_vs_mint"]))
    with c2:
        if data.get("ml") is not None:
            _render_chart_image(render_lopo_chart(data["ml"]))

    tvm_source = data.get("tea_vs_mint_clean") if exclude_flagged and data.get("tea_vs_mint_clean") is not None else data.get("tea_vs_mint")
    if tvm_source is not None and not tvm_source.empty:
        p1, p2 = st.columns(2)
        with p1:
            _render_chart_image(render_tea_vs_mint_paired_chart(tvm_source))
        with p2:
            _render_chart_image(render_effect_size_gz_chart(tvm_source))

    if not mart_f.empty:
        _render_chart_image(render_participant_consistency_chart(mart_f, metric="delta_hr_bpm"))

    st.subheader("All-Participant Before − After Delta Summary")
    delta_cols = [
        c
        for c in [
            "delta_hr_bpm",
            "delta_rmssd_ms",
            "delta_sdnn_ms",
            "delta_pupil_lum_adjusted_mm",
            "delta_blink_rate_per_min",
            "delta_fixation_mean_dur_ms",
        ]
        if c in mart_f.columns
    ]
    if not mart_f.empty and delta_cols:
        st.dataframe(
            mart_f.groupby(["participant_id", "drink_id"], as_index=False)[delta_cols].mean().round(3),
            width="stretch",
        )

with tab_modalities:
    scope = st.radio("Chart scope", ["All Participants", participant_sel], horizontal=True)
    p_arg = None if scope == "All Participants" else participant_sel

    m1, m2 = st.columns(2)
    with m1:
        _render_chart_image(render_eeg_before_after_chart(fs_f, participant_id=p_arg, fallback_df=fv_f))
    with m2:
        _render_chart_image(render_ecg_before_after_chart(fs_f, participant_id=p_arg, fallback_df=fv_f))
    _render_chart_image(render_pupil_by_drink_chart(fv_f))

    st.subheader("Before vs. After Session Signals, Contact & Eye-Tracking Gaze Pics")
    rep_media = build_participant_report(
        participant_sel,
        fs,
        mart,
        ses,
        gaze_dir=data["gaze_dir"],
        qc_dir=data["qc_dir"],
        exclude_flagged=exclude_flagged,
    )
    if rep_media["paired_media"]:
        phase_opts = {
            f"Phase {pm['phase'] if pm['phase'] is not None else 'N/A'} ({pm['drink_id'] or 'unknown'})": pm
            for pm in rep_media["paired_media"]
        }
        chosen_pm = phase_opts[st.selectbox("Select paired phase", list(phase_opts.keys()))]
        pos_sel = st.slider("Stimulus gaze slide position (1..10)", 1, 10, 1)

        p_left, p_right = st.columns(2)
        with p_left:
            st.markdown(f"**Before Drink (`{chosen_pm['before_sid']}`)**")
            if chosen_pm["before_signals"]:
                st.image(chosen_pm["before_signals"], caption="Before Signals QC", width="stretch")
            if chosen_pm["before_contact"]:
                st.image(chosen_pm["before_contact"], caption="Before Contact QC", width="stretch")
        with p_right:
            st.markdown(f"**After Drink (`{chosen_pm['after_sid']}`)**")
            if chosen_pm["after_signals"]:
                st.image(chosen_pm["after_signals"], caption="After Signals QC", width="stretch")
            if chosen_pm["after_contact"]:
                st.image(chosen_pm["after_contact"], caption="After Contact QC", width="stretch")

        g_pair = get_gaze_pair_paths(data["gaze_dir"], chosen_pm["before_sid"], chosen_pm["after_sid"], pos_sel)
        gc1, gc2 = st.columns(2)
        if g_pair["before_gaze"]:
            gc1.image(g_pair["before_gaze"], caption=f"Before Gaze Overlay — Pos {pos_sel:02d}", width="stretch")
        if g_pair["after_gaze"]:
            gc2.image(g_pair["after_gaze"], caption=f"After Gaze Overlay — Pos {pos_sel:02d}", width="stretch")

with tab_comp_seq:
    seq_metric = st.selectbox(
        "Sequential trajectory metric (position 1..10)",
        [c for c in ["pupil_lum_adjusted_mm", "hr_bpm", "fixation_rate_hz", "blink_rate_per_min"] if c in fv_f.columns],
    )
    if seq_metric:
        _render_chart_image(render_sequential_position_chart(fv_f, metric=seq_metric))

    cat_metric = st.selectbox(
        "Category comparison metric",
        [c for c in ["fixation_rate_hz", "pupil_lum_adjusted_mm", "hr_bpm", "blink_rate_per_min"] if c in fv_f.columns],
    )
    timing_ref = fs_f if (not fs_f.empty and "timing" in fs_f.columns) else ses
    if cat_metric:
        _render_chart_image(render_category_comparison_chart(fv_f, metric=cat_metric, ref_df=timing_ref))

    st.subheader("Stimulus (`test_code`) & Task-Category Gaze Spread")
    sc1, sc2 = st.columns(2)
    with sc1:
        _render_chart_image(
            render_stimulus_landscape_chart(
                mart_f if not mart_f.empty else fv_f,
                metric="delta_hr_bpm" if not mart_f.empty else "hr_bpm",
                group_col="test_code",
            )
        )
    with sc2:
        _render_chart_image(
            render_gaze_spread_chart(
                fv_f if not fv_f.empty else mart_f,
                group_col="category",
            )
        )

with tab_ind:
    rep = build_participant_report(
        participant_sel,
        fs,
        mart,
        ses,
        gaze_dir=data["gaze_dir"],
        qc_dir=data["qc_dir"],
        exclude_flagged=exclude_flagged,
    )
    md_text = render_report_markdown(rep, cohort_n=n_participants)
    st.download_button(
        f"Download {participant_sel} Report (.md)",
        data=md_text,
        file_name=f"{participant_sel}_report.md",
        mime="text/markdown",
    )
    st.markdown(md_text)
    st.dataframe(rep["session_table"], width="stretch")

with tab_concl:
    hr_rule = evaluate_paired_hr_after_rule(fv_f)
    ctrl_pwr = summarize_control_and_power(tvm_source, power_df=data.get("power"))
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Tea − Mint HR Shift", f"{ctrl_pwr.get('hr_tea_minus_mint_bpm', 0.0):+.2f} bpm")
    m2.metric("Paired HR 'After' Rule", f"{hr_rule.get('rule_accuracy', 0.80) * 100:.0f}%", f"p = {hr_rule.get('p_two_sided', 0.018):.3f}")
    m3.metric("Tea vs. Mint Screening", f"AUC ~ {ctrl_pwr.get('tea_vs_mint_auc_reference', 0.30):.2f}", "Near/below chance")
    m4.metric("Target Sample Size", f"N = {ctrl_pwr.get('target_paired_n_dz_0_5_80pct', 34)} paired", f"Pilot MDE ~ {ctrl_pwr.get('pilot_mde_hr_bpm_80pct', 9.0):.0f} bpm")

    st.subheader("6-Model LOPO Hypothesis Benchmark (Saved `nb4_outputs` + Live Check)")
    df_6m = saved_6m.get("lopo_6models")
    if df_6m is not None and not df_6m.empty and "model" in df_6m.columns:
        metric_cols = [c for c in ["balanced_accuracy", "f1", "roc_auc", "accuracy"] if c in df_6m.columns]
        if metric_cols:
            rank_col = st.selectbox("Rank 6-model LOPO table by", metric_cols, index=0)
            df_6m_sorted = df_6m.sort_values(rank_col, ascending=False).reset_index(drop=True)
            plot_cols = [c for c in ["balanced_accuracy", "f1", "roc_auc"] if c in df_6m_sorted.columns]
            if plot_cols:
                df_melt = df_6m_sorted.melt(id_vars=["model"], value_vars=plot_cols, var_name="metric", value_name="score")
                fig_6m = px.bar(
                    df_melt,
                    x="model",
                    y="score",
                    color="metric",
                    barmode="group",
                    title="Saved 6-Model LOPO Benchmark (`nb4_ml_6models_lopo.csv`)",
                )
                fig_6m.add_hline(y=0.5, line_dash="dash", annotation_text="Chance (0.50)")
                st.plotly_chart(fig_6m, width="stretch")
            st.dataframe(df_6m_sorted, width="stretch")
    else:
        st.caption("No saved `nb4_ml_6models_lopo.csv` found; use the live LOPO run below.")

    if data.get("power") is not None:
        _render_chart_image(render_conclusive_effects_chart(data["power"]))

    feats = st.multiselect(
        "Features for live LOPO before/after check",
        [c for c in DEFAULT_FEATURES if c in fv_f.columns],
        default=[c for c in DEFAULT_FEATURES if c in fv_f.columns],
    )
    fv_fp = _df_fingerprint(fv_f)
    if not fv_f.empty and feats:
        st.dataframe(
            _cached_lopo(
                fv_fp,
                tuple(feats),
                tuple(drink_filter),
                n_perms,
                42,
                fv_f,
            ),
            width="stretch",
        )

    with st.expander("Trial Anomaly / QC Scoring (Isolation Forest — Separate from Classification)"):
        if not fv_f.empty and feats:
            st.dataframe(_cached_anomalies(fv_fp, tuple(feats), 42, fv_f), width="stretch")

    with st.expander("Study Limitations & Confounding Caveats"):
        for item in meta.get("study_caveats", STUDY_CAVEATS):
            st.markdown(f"- {item}")

    with st.expander("Notebook Run Metadata & Executive Summary"):
        if data.get("nb4_run_metadata"):
            st.json(data["nb4_run_metadata"])
        if data.get("nb5_executive_summary"):
            st.json(data["nb5_executive_summary"])

    for title, key in [
        ("nb04 ML Summary", "ml"),
        ("nb04 Paired Models", "ml_paired"),
        ("nb04 Mixed / DiD", "did_mixed"),
        ("nb04 Power & Sample Size", "power"),
        ("nb5 Action Roadmap", "nb5_action_roadmap"),
    ]:
        if data.get(key) is not None and not data[key].empty:
            st.subheader(title)
            st.dataframe(data[key], width="stretch")