from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[2]
DASH_DIR = Path(__file__).resolve().parents[1]
for p in (str(ROOT_DIR), str(DASH_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from flask import Flask, jsonify, render_template, request
import pandas as pd
from data_loader import load_lakehouse_data
from individual_report import build_participant_report, render_report_markdown
from ml_section import (
    DEFAULT_FEATURES,
    load_saved_6model_benchmark,
    run_live_lopo_before_after,
    score_trial_anomalies,
)
from node_charts.renderer import (
    render_category_comparison_chart,
    render_conclusive_effects_chart,
    render_ecg_before_after_chart,
    render_eeg_before_after_chart,
    render_lopo_6models_chart,
    render_lopo_chart,
    render_pupil_by_drink_chart,
    render_sequential_position_chart,
    render_tea_vs_mint_chart,
)

app = Flask(
    __name__,
    template_folder=str(Path(__file__).resolve().parent / "templates"),
)

DATA = load_lakehouse_data(ROOT_DIR)


def _df_to_records(df: pd.DataFrame | None) -> list[dict]:
    if df is None or df.empty:
        return []
    clean = df.where(pd.notna(df), None)
    return clean.to_dict(orient="records")


@app.route("/")
def index():
    ses = DATA["session"]
    fs = DATA["fact_session"]
    fv = DATA["fact_viewing"]
    mart = DATA["mart"]
    saved_6m = load_saved_6model_benchmark(DATA.get("nb4_out_dir"))

    participants = sorted(ses["participant_id"].dropna().unique().tolist()) if "participant_id" in ses.columns else []
    selected_p = request.args.get("participant") or (participants[0] if participants else "P01")
    exclude_flagged = request.args.get("exclude_flagged", "false").lower() == "true"

    charts = {
        "tea_vs_mint": render_tea_vs_mint_chart(DATA.get("tea_vs_mint")).name,
        "lopo": render_lopo_chart(DATA.get("ml")).name,
        "lopo_6models": render_lopo_6models_chart(saved_6m.get("lopo_6models")).name,
        "eeg": render_eeg_before_after_chart(fs, participant_id=selected_p).name,
        "ecg": render_ecg_before_after_chart(fs, participant_id=selected_p).name,
        "pupil": render_pupil_by_drink_chart(fv).name,
        "seq_pupil": render_sequential_position_chart(fv, metric="pupil_lum_adjusted_mm").name,
        "cat_fixation": render_category_comparison_chart(fv, metric="fixation_rate_hz").name,
        "conclusive": render_conclusive_effects_chart(DATA.get("power")).name,
    }

    rep = build_participant_report(
        selected_p,
        fs,
        mart,
        ses,
        gaze_dir=DATA.get("gaze_dir"),
        qc_dir=DATA.get("qc_dir"),
        exclude_flagged=exclude_flagged,
    )

    return render_template(
        "index.html",
        meta=DATA.get("meta", {}),
        participants=participants,
        selected_participant=selected_p,
        exclude_flagged=exclude_flagged,
        charts=charts,
        lopo_6models_rows=_df_to_records(saved_6m.get("lopo_6models")),
        report_markdown=render_report_markdown(rep, cohort_n=DATA.get("meta", {}).get("n_participants", 6)),
    )


@app.route("/api/lopo-6models")
def api_lopo_6models():
    saved_6m = load_saved_6model_benchmark(DATA.get("nb4_out_dir"))
    saved_df = saved_6m.get("lopo_6models")
    if saved_df is not None and not saved_df.empty:
        return jsonify({"source": "saved_nb4_outputs", "rows": _df_to_records(saved_df)})

    fv = DATA.get("fact_viewing")
    feats = [c for c in DEFAULT_FEATURES if fv is not None and c in fv.columns]
    live_df = run_live_lopo_before_after(fv, features=feats, n_permutations=50, seed=42)
    return jsonify({"source": "live_lopo", "rows": _df_to_records(live_df)})


@app.route("/api/anomalies")
def api_anomalies():
    fv = DATA.get("fact_viewing")
    feats = [c for c in DEFAULT_FEATURES if fv is not None and c in fv.columns]
    anom_df = score_trial_anomalies(fv, features=feats, random_state=42)
    return jsonify({"rows": _df_to_records(anom_df.head(100))})


if __name__ == "__main__":
    app.run(debug=True, port=5000)