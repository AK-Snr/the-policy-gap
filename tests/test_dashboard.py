"""All displayed workspaces must run against actual research outputs."""

import json
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


def test_all_dashboard_workspaces():
    if not (ROOT / "outputs/summary.json").exists():
        pytest.skip("Run research first")
    app = AppTest.from_file(str(ROOT / "src/policy_gap/dashboard.py")).run(timeout=30)
    assert not app.exception
    for page in app.sidebar.radio[0].options:
        app.sidebar.radio[0].set_value(page).run(timeout=30)
        assert not app.exception, page


def test_evaluation_selector_loads_holdout_scores():
    if not (ROOT / "outputs/holdout_summary.json").exists():
        pytest.skip("Run frozen holdout first")
    app = AppTest.from_file(str(ROOT / "src/policy_gap/dashboard.py")).run(timeout=30)
    app.sidebar.radio[0].set_value("Forecast laboratory").run(timeout=30)
    selector = next(x for x in app.selectbox if x.label == "Evaluation sample")
    selector.set_value("Archived holdout (2023 onward)").run(timeout=30)
    assert not app.exception
    assert app.dataframe[0].value["n"].iloc[0] == 27


def test_interval_band_edges_are_not_drawn_as_extra_policy_paths():
    if not (ROOT / "outputs/completion/study_summary.json").exists():
        pytest.skip("Run completion study first")
    app = AppTest.from_file(str(ROOT / "src/policy_gap/dashboard.py")).run(timeout=30)
    figure = json.loads(app.get("plotly_chart")[0].proto.spec)
    assert figure["data"][0]["line"]["width"] == 0
    assert figure["data"][1]["line"]["width"] == 0
    assert figure["data"][0]["mode"] == "lines"
    assert figure["data"][1]["mode"] == "lines"
    visible = [
        trace for trace in figure["data"] if trace.get("line", {}).get("width", 1) > 0
    ]
    assert len(visible) == 3
    assert {trace["name"] for trace in visible} == {
        "Descriptive",
        "Normative scenario median",
        "SONIA OIS",
    }
