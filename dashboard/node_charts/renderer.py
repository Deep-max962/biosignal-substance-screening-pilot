from pathlib import Path
import json
import subprocess
import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

NODE_CHARTS_DIR = Path(__file__).resolve().parent
GENERATED_DIR = NODE_CHARTS_DIR / "generated"
RENDER_JS = NODE_CHARTS_DIR / "render_chart.js"

PALETTE = ["#0f766e", "#2563eb", "#d97706", "#dc2626", "#7c3aed", "#0891b2"]
TIMING_COLORS = {
    "before": "#2563eb",
    "after": "#d97706",
    "tea": "#0f766e",
    "mint": "#0891b2",
}

EEG_ALIASES = [
    "eeg_beta_alpha",
    "beta_alpha_ratio",
    "eeg_beta_alpha_ratio",
    "engagement",
    "eeg_engagement",
]
ECG_ALIASES = [
    "hr_bpm",
    "ecg_hr_bpm",
    "heart_rate_bpm",
    "mean_hr_bpm",
    "rmssd_ms",
    "ecg_rmssd_ms",
    "sdnn_ms",
    "ecg_sdnn_ms",
]


def _ensure_generated_dir() -> Path:
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    return GENERATED_DIR


def _resolve_metric_col(df: pd.DataFrame | None, candidates: list[str]) -> str | None:
    if df is None or df.empty:
        return None
    for c in candidates:
        if c in df.columns and df[c].notna().any():
            return c
    lower_map = {str(c).lower(): c for c in df.columns}
    for c in candidates:
        match = lower_map.get(c.lower())
        if match and df[match].notna().any():
            return match
    return None


def _normalize_timing_series(s: pd.Series) -> pd.Series:
    mapping = {
        "pre": "before",
        "baseline": "before",
        "post": "after",
    }
    cleaned = s.astype(str).str.strip().str.lower().replace(mapping)
    cleaned = cleaned.where(s.notna() & ~cleaned.isin(["", "nan", "none", "null", "na", "<na>"]), other=np.nan)
    return cleaned


def _attach_timing_if_needed(
    fv: pd.DataFrame,
    ref_df: pd.DataFrame | None = None,
) -> pd.DataFrame:
    out = fv.copy()
    has_valid_timing = (
        "timing" in out.columns
        and _normalize_timing_series(out["timing"]).isin(["before", "after"]).any()
    )
    if has_valid_timing or ref_df is None or ref_df.empty or "timing" not in ref_df.columns:
        return out

    ref = ref_df.copy()
    ref["_t_norm"] = _normalize_timing_series(ref["timing"])
    ref = ref[ref["_t_norm"].isin(["before", "after"])]
    if ref.empty:
        return out

    if "session_id" in out.columns and "session_id" in ref.columns:
        t_map = ref.dropna(subset=["session_id"]).drop_duplicates("session_id").set_index("session_id")["_t_norm"]
        out["timing"] = out["session_id"].map(t_map)
    elif {"participant_id", "phase"}.issubset(out.columns) and {"participant_id", "phase"}.issubset(ref.columns):
        t_df = ref[["participant_id", "phase", "_t_norm"]].drop_duplicates(["participant_id", "phase"])
        out = out.drop(columns=["timing"], errors="ignore").merge(
            t_df, on=["participant_id", "phase"], how="left"
        ).rename(columns={"_t_norm": "timing"})
    return out


def _render_matplotlib_chart(spec: dict, out_path: Path) -> Path:
    fig, ax = plt.subplots(figsize=(8.8, 4.3), dpi=150)
    labels = [str(x) for x in spec.get("labels", [])]
    ctype = spec.get("type", "bar")

    if ctype == "grouped_bar" and spec.get("datasets") and labels:
        datasets = spec["datasets"]
        x = np.arange(len(labels))
        width = min(0.8 / max(len(datasets), 1), 0.36)
        for idx, ds in enumerate(datasets):
            vals = [float(v) if v is not None and np.isfinite(float(v)) else 0.0 for v in ds.get("data", [])]
            offset = (idx - (len(datasets) - 1) / 2.0) * width
            lbl_key = str(ds.get("label", "")).lower()
            color = ds.get("color") or TIMING_COLORS.get(lbl_key) or PALETTE[idx % len(PALETTE)]
            ax.bar(x + offset, vals, width=width, color=color, label=str(ds.get("label", f"Series {idx + 1}")))
        ax.set_xticks(x)
        ax.set_xticklabels(labels, rotation=20, ha="right", fontsize=9)
        ax.legend(fontsize=8.5)
    elif labels and spec.get("values") is not None:
        vals = [float(v) if v is not None and np.isfinite(float(v)) else 0.0 for v in spec["values"]]
        if ctype == "line":
            ax.plot(labels, vals, marker="o", linewidth=2.2, color=PALETTE[1])
        else:
            bar_colors = [
                TIMING_COLORS.get(lbl.lower()) or PALETTE[i % len(PALETTE)]
                for i, lbl in enumerate(labels)
            ]
            ax.bar(labels, vals, color=bar_colors)
        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels(labels, rotation=20, ha="right", fontsize=9)
    else:
        ax.axis("off")
        ax.text(
            0.5,
            0.5,
            str(spec.get("emptyMessage", "No chart data available for selection")),
            ha="center",
            va="center",
            fontsize=11,
            color="#475569",
            transform=ax.transAxes,
        )

    ax.set_title(str(spec.get("title", "Chart")), fontsize=11, fontweight="bold")
    if labels:
        if spec.get("xLabel"):
            ax.set_xlabel(str(spec["xLabel"]), fontsize=9)
        if spec.get("yLabel"):
            ax.set_ylabel(str(spec["yLabel"]), fontsize=9)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)
    return out_path


def _run_node_chart(spec: dict, out_filename: str) -> Path:
    _ensure_generated_dir()
    out_path = GENERATED_DIR / out_filename
    if RENDER_JS.exists():
        try:
            proc = subprocess.run(
                ["node", str(RENDER_JS), str(out_path)],
                input=json.dumps(spec),
                text=True,
                capture_output=True,
                timeout=30,
                check=False,
            )
            if proc.returncode == 0 and out_path.exists() and out_path.stat().st_size > 500:
                return out_path
        except Exception:
            pass
    return _render_matplotlib_chart(spec, out_path)


def _before_after_spec(
    df: pd.DataFrame | None,
    aliases: list[str],
    title_prefix: str,
    y_label_default: str,
    participant_id: str | None = None,
) -> dict:
    scope_lbl = participant_id or "All Participants"
    if df is None or df.empty or "timing" not in df.columns:
        return {
            "type": "bar",
            "title": f"{title_prefix} — {scope_lbl}",
            "emptyMessage": f"Missing timing/metric columns for {scope_lbl}",
        }

    sub = df.copy()
    if participant_id and "participant_id" in sub.columns:
        p_sub = sub[sub["participant_id"] == participant_id]
        if not p_sub.empty:
            sub = p_sub

    col = _resolve_metric_col(sub, aliases) or _resolve_metric_col(df, aliases)
    if not col or col not in sub.columns:
        return {
            "type": "bar",
            "title": f"{title_prefix} — {scope_lbl}",
            "emptyMessage": f"No {title_prefix} metric found for {scope_lbl}",
        }

    sub = sub.copy()
    sub["_timing_norm"] = _normalize_timing_series(sub["timing"])
    sub[col] = pd.to_numeric(sub[col], errors="coerce")
    sub = sub.dropna(subset=["_timing_norm", col])
    sub = sub[sub["_timing_norm"].isin(["before", "after"])]
    grp = sub.groupby("_timing_norm", as_index=False)[col].mean().dropna()

    order_map = {"before": 0, "after": 1}
    grp["_ord"] = grp["_timing_norm"].map(lambda x: order_map.get(x, 99))
    grp = grp.sort_values(["_ord", "_timing_norm"]).reset_index(drop=True)

    if grp.empty:
        return {
            "type": "bar",
            "title": f"{title_prefix} ({col}) — {scope_lbl}",
            "emptyMessage": f"No valid before/after {col} values for {scope_lbl}",
        }

    return {
        "type": "bar",
        "title": f"{title_prefix} ({col}) — {scope_lbl}",
        "labels": grp["_timing_norm"].tolist(),
        "values": [float(v) for v in grp[col].tolist()],
        "xLabel": "Timing",
        "yLabel": col or y_label_default,
    }


def render_tea_vs_mint_chart(df: pd.DataFrame, output_name: str = "tea_vs_mint.png") -> Path:
    if df is None or df.empty:
        return _render_matplotlib_chart(
            {"type": "bar", "title": "Tea vs. Mint Control (Mean Difference)"},
            GENERATED_DIR / output_name,
        )
    metric_col = "measure" if "measure" in df.columns else ("metric" if "metric" in df.columns else df.columns[0])
    val_col = (
        "tea_minus_mint"
        if "tea_minus_mint" in df.columns
        else ("diff" if "diff" in df.columns else df.select_dtypes(include=[np.number]).columns[0])
    )
    rows = df[[metric_col, val_col]].dropna().head(13)
    spec = {
        "type": "bar",
        "title": "Tea vs. Mint Control (Mean Difference)",
        "labels": rows[metric_col].astype(str).tolist(),
        "values": [float(v) for v in rows[val_col].tolist()],
        "xLabel": "Measure",
        "yLabel": "Tea − Mint",
    }
    return _run_node_chart(spec, output_name)


def render_tea_vs_mint_paired_chart(
    df: pd.DataFrame | None,
    output_name: str = "tea_vs_mint_paired.png",
    title: str = "Paired Change: Tea vs. Mint Water Control",
) -> Path:
    if df is None or df.empty or not {"tea_change", "mint_water_change"}.issubset(df.columns):
        return _render_matplotlib_chart(
            {"type": "grouped_bar", "title": title, "emptyMessage": "No paired tea vs. mint change data available"},
            GENERATED_DIR / output_name,
        )
    label_col = "measure" if "measure" in df.columns else ("metric" if "metric" in df.columns else df.columns[0])
    sub = df.copy()
    sub["tea_change"] = pd.to_numeric(sub["tea_change"], errors="coerce")
    sub["mint_water_change"] = pd.to_numeric(sub["mint_water_change"], errors="coerce")
    sub = sub.dropna(subset=[label_col, "tea_change", "mint_water_change"]).head(13)
    if sub.empty:
        return _render_matplotlib_chart(
            {"type": "grouped_bar", "title": title, "emptyMessage": "No valid paired tea vs. mint values"},
            GENERATED_DIR / output_name,
        )
    spec = {
        "type": "grouped_bar",
        "title": title,
        "labels": sub[label_col].astype(str).tolist(),
        "datasets": [
            {
                "label": "Tea Change",
                "color": TIMING_COLORS["tea"],
                "data": [float(v) for v in sub["tea_change"].tolist()],
            },
            {
                "label": "Mint Water Change",
                "color": TIMING_COLORS["mint"],
                "data": [float(v) for v in sub["mint_water_change"].tolist()],
            },
        ],
        "xLabel": "Measure",
        "yLabel": "After − Before Change",
    }
    return _run_node_chart(spec, output_name)


def render_effect_size_gz_chart(
    df: pd.DataFrame | None,
    output_name: str = "effect_sizes_gz.png",
    title: str = "Paired Effect Sizes (Hedges' g_z) — Tea vs. Mint Control",
) -> Path:
    if df is None or df.empty or "hedges_gz" not in df.columns:
        return _render_matplotlib_chart(
            {"type": "bar", "title": title, "emptyMessage": "No Hedges' g_z effect sizes available"},
            GENERATED_DIR / output_name,
        )
    label_col = "measure" if "measure" in df.columns else ("metric" if "metric" in df.columns else df.columns[0])
    sub = df.copy()
    sub["hedges_gz"] = pd.to_numeric(sub["hedges_gz"], errors="coerce")
    sub = sub.dropna(subset=[label_col, "hedges_gz"]).head(13)
    if sub.empty:
        return _render_matplotlib_chart(
            {"type": "bar", "title": title, "emptyMessage": "No valid Hedges' g_z values"},
            GENERATED_DIR / output_name,
        )
    spec = {
        "type": "bar",
        "title": title,
        "labels": sub[label_col].astype(str).tolist(),
        "values": [float(v) for v in sub["hedges_gz"].tolist()],
        "xLabel": "Measure",
        "yLabel": "Hedges' g_z",
    }
    return _run_node_chart(spec, output_name)


def render_stimulus_landscape_chart(
    df: pd.DataFrame | None,
    metric: str = "delta_hr_bpm",
    group_col: str = "test_code",
    output_name: str = "stimulus_landscape.png",
) -> Path:
    if df is None or df.empty:
        return _render_matplotlib_chart(
            {"type": "bar", "title": f"Stimulus Landscape ({metric})", "emptyMessage": "No stimulus data available"},
            GENERATED_DIR / output_name,
        )
    resolved_group = next(
        (c for c in [group_col, "test_code", "stimulus_name", "category", "task_family"] if c in df.columns),
        None,
    )
    resolved_metric = _resolve_metric_col(df, [metric, "delta_hr_bpm", "hr_bpm"])
    if not resolved_group or not resolved_metric:
        return _render_matplotlib_chart(
            {"type": "bar", "title": f"Stimulus Landscape ({metric})", "emptyMessage": "Missing group or metric column"},
            GENERATED_DIR / output_name,
        )
    sub = df.copy()
    sub[resolved_metric] = pd.to_numeric(sub[resolved_metric], errors="coerce")
    sub = sub.dropna(subset=[resolved_group, resolved_metric])
    grp = sub.groupby(resolved_group, as_index=False)[resolved_metric].mean().dropna()
    if grp.empty:
        return _render_matplotlib_chart(
            {"type": "bar", "title": f"Stimulus Landscape ({resolved_metric})", "emptyMessage": "No non-null values"},
            GENERATED_DIR / output_name,
        )
    spec = {
        "type": "bar",
        "title": f"Mean {resolved_metric} by {resolved_group}",
        "labels": grp[resolved_group].astype(str).tolist(),
        "values": [float(v) for v in grp[resolved_metric].tolist()],
        "xLabel": resolved_group,
        "yLabel": resolved_metric,
    }
    return _run_node_chart(spec, output_name)


def render_gaze_spread_chart(
    df: pd.DataFrame | None,
    group_col: str = "category",
    output_name: str = "gaze_spread.png",
) -> Path:
    metric_col = _resolve_metric_col(df, ["gaze_dispersion_px", "delta_gaze_dispersion_px"])
    resolved_group = next(
        (c for c in [group_col, "category", "task_family", "test_code"] if df is not None and c in df.columns),
        None,
    )
    if df is None or df.empty or not metric_col or not resolved_group:
        return _render_matplotlib_chart(
            {"type": "bar", "title": "Gaze Dispersion by Task Category", "emptyMessage": "No gaze dispersion data available"},
            GENERATED_DIR / output_name,
        )
    sub = df.copy()
    sub[metric_col] = pd.to_numeric(sub[metric_col], errors="coerce")
    sub = sub.dropna(subset=[resolved_group, metric_col])
    grp = sub.groupby(resolved_group, as_index=False)[metric_col].mean().dropna()
    if grp.empty:
        return _render_matplotlib_chart(
            {"type": "bar", "title": f"Mean {metric_col} by {resolved_group}", "emptyMessage": "No valid values"},
            GENERATED_DIR / output_name,
        )
    spec = {
        "type": "bar",
        "title": f"Mean {metric_col} by {resolved_group}",
        "labels": grp[resolved_group].astype(str).tolist(),
        "values": [float(v) for v in grp[metric_col].tolist()],
        "xLabel": resolved_group,
        "yLabel": metric_col,
    }
    return _run_node_chart(spec, output_name)


def render_participant_consistency_chart(
    mart_df: pd.DataFrame | None,
    metric: str = "delta_hr_bpm",
    output_name: str = "participant_consistency.png",
) -> Path:
    if mart_df is None or mart_df.empty or "participant_id" not in mart_df.columns:
        return _render_matplotlib_chart(
            {"type": "bar", "title": f"Participant Consistency ({metric})", "emptyMessage": "No participant delta data available"},
            GENERATED_DIR / output_name,
        )
    col = _resolve_metric_col(mart_df, [metric, "delta_hr_bpm", "delta_pupil_lum_adjusted_mm"])
    if not col:
        return _render_matplotlib_chart(
            {"type": "bar", "title": f"Participant Consistency ({metric})", "emptyMessage": "No delta metric found"},
            GENERATED_DIR / output_name,
        )
    sub = mart_df.copy()
    sub[col] = pd.to_numeric(sub[col], errors="coerce")
    sub = sub.dropna(subset=["participant_id", col])
    grp = sub.groupby("participant_id", as_index=False)[col].mean().sort_values("participant_id").dropna()
    if grp.empty:
        return _render_matplotlib_chart(
            {"type": "bar", "title": f"Mean {col} by Participant", "emptyMessage": "No valid participant values"},
            GENERATED_DIR / output_name,
        )
    spec = {
        "type": "bar",
        "title": f"Mean {col} Across Participants",
        "labels": grp["participant_id"].astype(str).tolist(),
        "values": [float(v) for v in grp[col].tolist()],
        "xLabel": "Participant",
        "yLabel": col,
    }
    return _run_node_chart(spec, output_name)


def render_lopo_chart(df: pd.DataFrame, output_name: str = "lopo_auc.png") -> Path:
    if df is None or df.empty:
        return _render_matplotlib_chart({"type": "bar", "title": "LOPO Benchmark"}, GENERATED_DIR / output_name)
    label_col = "model" if "model" in df.columns else df.columns[0]
    score_col = next(
        (c for c in ["roc_auc", "LOPO AUC", "f1", "balanced_accuracy", "accuracy"] if c in df.columns),
        df.select_dtypes(include=[np.number]).columns[0],
    )
    rows = df[[label_col, score_col]].dropna()
    spec = {
        "type": "bar",
        "title": f"LOPO Benchmark ({score_col})",
        "labels": rows[label_col].astype(str).tolist(),
        "values": [float(v) for v in rows[score_col].tolist()],
        "xLabel": "Model",
        "yLabel": score_col,
    }
    return _run_node_chart(spec, output_name)


def render_lopo_6models_chart(
    df_lopo: pd.DataFrame,
    output_name: str = "lopo_6models.png",
) -> Path:
    if df_lopo is None or df_lopo.empty or "model" not in df_lopo.columns:
        return _render_matplotlib_chart(
            {"type": "grouped_bar", "title": "6-Model LOPO Classification Benchmark"},
            GENERATED_DIR / output_name,
        )

    metric_cols = [c for c in ["balanced_accuracy", "f1", "roc_auc"] if c in df_lopo.columns]
    if not metric_cols:
        return render_lopo_chart(df_lopo, output_name=output_name)

    primary_col = metric_cols[0]
    ordered = df_lopo.sort_values(primary_col, ascending=False).reset_index(drop=True)
    datasets = [
        {
            "label": col,
            "color": PALETTE[i % len(PALETTE)],
            "data": [float(v) if pd.notna(v) else 0.0 for v in ordered[col].tolist()],
        }
        for i, col in enumerate(metric_cols)
    ]

    spec = {
        "type": "grouped_bar",
        "title": "6-Model LOPO Classification Benchmark (Before vs. After)",
        "labels": ordered["model"].astype(str).tolist(),
        "datasets": datasets,
        "xLabel": "Model",
        "yLabel": "Score",
    }
    return _run_node_chart(spec, output_name)


def render_eeg_before_after_chart(
    fs: pd.DataFrame,
    participant_id: str | None = None,
    output_name: str = "eeg_before_after.png",
    fallback_df: pd.DataFrame | None = None,
) -> Path:
    spec = _before_after_spec(fs, EEG_ALIASES, "EEG Beta/Alpha", "Beta / Alpha Ratio", participant_id)
    if "values" not in spec and fallback_df is not None:
        spec = _before_after_spec(fallback_df, EEG_ALIASES, "EEG Beta/Alpha", "Beta / Alpha Ratio", participant_id)
    return _run_node_chart(spec, output_name)


def render_ecg_before_after_chart(
    fs: pd.DataFrame,
    participant_id: str | None = None,
    output_name: str = "ecg_before_after.png",
    fallback_df: pd.DataFrame | None = None,
) -> Path:
    spec = _before_after_spec(fs, ECG_ALIASES, "ECG", "hr_bpm", participant_id)
    if "values" not in spec and fallback_df is not None:
        spec = _before_after_spec(fallback_df, ECG_ALIASES, "ECG", "hr_bpm", participant_id)
    return _run_node_chart(spec, output_name)


def render_pupil_by_drink_chart(
    fv: pd.DataFrame,
    output_name: str = "pupil_by_drink.png",
) -> Path:
    col = _resolve_metric_col(fv, ["pupil_lum_adjusted_mm", "pupil_mm", "mean_pupil_mm"])
    if fv is None or fv.empty or not col or "drink_id" not in fv.columns:
        return _render_matplotlib_chart(
            {"type": "bar", "title": "Luminance-Adjusted Pupil Diameter by Drink"},
            GENERATED_DIR / output_name,
        )
    sub = fv.copy()
    sub[col] = pd.to_numeric(sub[col], errors="coerce")
    sub = sub.dropna(subset=["drink_id", col])
    grp = sub.groupby("drink_id", as_index=False)[col].mean().dropna()
    spec = {
        "type": "bar",
        "title": "Luminance-Adjusted Pupil Diameter by Drink",
        "labels": grp["drink_id"].astype(str).tolist(),
        "values": [float(v) for v in grp[col].tolist()],
        "xLabel": "Drink",
        "yLabel": "Pupil (mm)",
    }
    return _run_node_chart(spec, output_name)


def render_sequential_position_chart(
    fv: pd.DataFrame,
    metric: str = "pupil_lum_adjusted_mm",
    output_name: str = "seq_position.png",
) -> Path:
    col = _resolve_metric_col(fv, [metric])
    if fv is None or fv.empty or not col or "position" not in fv.columns:
        return _render_matplotlib_chart(
            {"type": "line", "title": f"Sequential Stimulus Trajectory — {metric}"},
            GENERATED_DIR / output_name,
        )
    sub = fv.copy()
    sub[col] = pd.to_numeric(sub[col], errors="coerce")
    sub["position"] = pd.to_numeric(sub["position"], errors="coerce")
    sub = sub.dropna(subset=["position", col])
    grp = sub.groupby("position", as_index=False)[col].mean().sort_values("position").dropna()
    spec = {
        "type": "line",
        "title": f"Sequential Stimulus Trajectory — {col}",
        "labels": grp["position"].astype(int).astype(str).tolist(),
        "values": [float(v) for v in grp[col].tolist()],
        "xLabel": "Stimulus Position (1..10)",
        "yLabel": col,
    }
    return _run_node_chart(spec, output_name)


def render_category_comparison_chart(
    fv: pd.DataFrame,
    metric: str = "fixation_rate_hz",
    output_name: str = "cat_comparison.png",
    ref_df: pd.DataFrame | None = None,
) -> Path:
    col = _resolve_metric_col(fv, [metric])
    cat_col = next(
        (c for c in ["category", "task_family", "stimulus_category", "drink_id"] if fv is not None and c in fv.columns),
        None,
    )
    if fv is None or fv.empty or not col or not cat_col:
        return _render_matplotlib_chart(
            {"type": "bar", "title": f"Category Comparison — {metric}"},
            GENERATED_DIR / output_name,
        )

    sub = _attach_timing_if_needed(fv, ref_df=ref_df)
    sub[col] = pd.to_numeric(sub[col], errors="coerce")
    sub = sub.dropna(subset=[cat_col, col])
    sub = sub[~sub[cat_col].astype(str).str.strip().str.lower().isin(["", "nan", "none", "null", "na", "<na>"])]
    if sub.empty:
        return _render_matplotlib_chart(
            {"type": "bar", "title": f"Category Comparison — {col}"},
            GENERATED_DIR / output_name,
        )

    if "timing" in sub.columns:
        sub["_timing_norm"] = _normalize_timing_series(sub["timing"])
        valid_sub = sub[sub["_timing_norm"].isin(["before", "after"])]
        timings = [t for t in ["before", "after"] if t in set(valid_sub["_timing_norm"])]
        if len(timings) == 2:
            categories = sorted(valid_sub[cat_col].astype(str).unique().tolist())
            datasets = []
            for t_lbl in timings:
                t_df = valid_sub[valid_sub["_timing_norm"] == t_lbl].groupby(cat_col, as_index=False)[col].mean()
                val_map = dict(zip(t_df[cat_col].astype(str), t_df[col]))
                datasets.append(
                    {
                        "label": t_lbl,
                        "color": TIMING_COLORS[t_lbl],
                        "data": [float(val_map[c]) if c in val_map and pd.notna(val_map[c]) else 0.0 for c in categories],
                    }
                )
            spec = {
                "type": "grouped_bar",
                "title": f"Before vs. After by {cat_col} — {col}",
                "labels": categories,
                "datasets": datasets,
                "xLabel": cat_col,
                "yLabel": col,
            }
            return _run_node_chart(spec, output_name)

    grp = sub.groupby(cat_col, as_index=False)[col].mean().dropna()
    spec = {
        "type": "bar",
        "title": f"Category Comparison — {col}",
        "labels": grp[cat_col].astype(str).tolist(),
        "values": [float(v) for v in grp[col].tolist()],
        "xLabel": cat_col,
        "yLabel": col,
    }
    return _run_node_chart(spec, output_name)


def render_conclusive_effects_chart(
    power_df: pd.DataFrame,
    output_name: str = "conclusive_effects.png",
) -> Path:
    if power_df is None or power_df.empty:
        return _render_matplotlib_chart(
            {"type": "bar", "title": "Conclusive Evaluation"},
            GENERATED_DIR / output_name,
        )
    label_col = next(
        (c for c in ["metric", "outcome", "effect", "model"] if c in power_df.columns),
        power_df.columns[0],
    )
    num_cols = power_df.select_dtypes(include=[np.number]).columns.tolist()
    val_col = next(
        (c for c in ["dz", "cohen_d", "effect_size", "power"] if c in power_df.columns),
        num_cols[0] if num_cols else None,
    )
    if not val_col:
        return _render_matplotlib_chart(
            {"type": "bar", "title": "Conclusive Evaluation"},
            GENERATED_DIR / output_name,
        )
    rows = power_df[[label_col, val_col]].dropna().head(12)
    spec = {
        "type": "bar",
        "title": f"Conclusive Evaluation ({val_col})",
        "labels": rows[label_col].astype(str).tolist(),
        "values": [float(v) for v in rows[val_col].tolist()],
        "xLabel": label_col,
        "yLabel": val_col,
    }
    return _run_node_chart(spec, output_name)