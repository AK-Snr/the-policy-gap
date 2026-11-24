"""All displayed workspaces must run against actual research outputs."""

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
