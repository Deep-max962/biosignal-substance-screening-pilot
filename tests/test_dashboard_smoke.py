"""Smoke tests for the published dashboard and the gold-layer data.

They check that the pseudonymised gold tables load, keep their expected shape,
contain no recording dates or personal names, and that the dashboard logic
(participant report, live LOPO benchmark, Flask API, Streamlit page) runs on them.

Run from the repository root:  pytest -q
"""
from pathlib import Path
import re
import sys

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
DASH = ROOT / "dashboard"
sys.path.insert(0, str(DASH))

from data_loader import load_lakehouse_data  # noqa: E402
from individual_report import build_participant_report, render_report_markdown  # noqa: E402
from ml_section import evaluate_paired_hr_after_rule, run_live_lopo_before_after  # noqa: E402


@pytest.fixture(scope="module")
def data():
    return load_lakehouse_data(ROOT)


def test_gold_tables_have_expected_shape():
    gold = ROOT / "lakehouse" / "gold"
    assert len(pd.read_csv(gold / "fact_viewing.csv")) == 300
    assert len(pd.read_csv(gold / "dim_session.csv")) == 30
    assert sorted(pd.read_csv(gold / "dim_participant.csv").participant_id) == [f"P0{i}" for i in range(1, 7)]


def test_no_recording_timestamps_published():
    ses = pd.read_csv(ROOT / "lakehouse" / "gold" / "dim_session.csv")
    assert not {"glasses_start_utc", "date", "clock_time"} & set(ses.columns)


def test_participants_are_pseudonymised_everywhere():
    pattern = re.compile(r"^P0[1-6]$")
    for csv in (ROOT / "lakehouse" / "gold").glob("*.csv"):
        df = pd.read_csv(csv)
        if "participant_id" in df.columns:
            assert df.participant_id.dropna().astype(str).map(pattern.match).all(), csv.name


def test_data_loader_finds_all_gold_tables(data):
    for key in ["participant", "session", "drink", "stimulus"]:
        assert key in data and data[key] is not None and not data[key].empty


def test_final_heart_rate_result_matches_report():
    rep = pd.read_csv(ROOT / "lakehouse" / "reports" / "nb04_pairs_tests.csv")
    hr = rep[(rep.scope == "any drink (15 pairs)") & (rep.measure == "Heart rate (bpm)")].iloc[0]
    assert round(hr.mean_change, 1) == 2.2 and hr.pairs_up == 12
    assert round(hr.p_exact, 3) == 0.026 and round(hr.p_holm, 2) == 0.33


def test_participant_report_builds(data):
    fv = pd.read_csv(ROOT / "lakehouse" / "gold" / "fact_viewing.csv")
    mart = pd.read_csv(ROOT / "lakehouse" / "gold" / "mart_before_after.csv")
    ses = pd.read_csv(ROOT / "lakehouse" / "gold" / "dim_session.csv")
    rep = build_participant_report("P01", fv, mart, ses)
    md = render_report_markdown(rep)
    assert "P01" in md


def test_live_lopo_benchmark_runs():
    fv = pd.read_csv(ROOT / "lakehouse" / "gold" / "fact_viewing.csv")
    res = run_live_lopo_before_after(fv, n_permutations=5)
    assert isinstance(res, pd.DataFrame) and not res.empty


def test_heart_rate_rule_uses_real_pairs():
    fv = pd.read_csv(ROOT / "lakehouse" / "gold" / "fact_viewing.csv")
    out = evaluate_paired_hr_after_rule(fv)
    assert out["n_pairs"] == 15


def test_flask_app_serves_pages():
    sys.path.insert(0, str(DASH / "flask_app"))
    import importlib.util

    spec = importlib.util.spec_from_file_location("flask_dashboard", DASH / "flask_app" / "app.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    client = mod.app.test_client()
    assert client.get("/").status_code == 200
    assert client.get("/api/anomalies").status_code == 200


def test_streamlit_app_renders_without_exceptions():
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(str(DASH / "streamlit_app" / "app.py"), default_timeout=600)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
