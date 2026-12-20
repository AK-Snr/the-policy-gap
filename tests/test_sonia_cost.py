import zipfile

import pandas as pd
import pytest

from policy_gap.sonia_cost import HURDLE, weekly_path
from policy_gap.sonia_cost_forward import outcomes
from policy_gap.sonia_settlements import marks


def test_weekly_executes_once_a_week_and_closes_an_intraweek_roll():
    dates = pd.bdate_range("2026-11-02", periods=8)
    month = pd.Timestamp("2026-12-16")
    next_month = pd.Timestamp("2027-03-17")
    panel = pd.DataFrame({"contract_id": [month] * 3 + [next_month] * 5}, index=dates)
    forecasts = [HURDLE + 0.2, -3, -3, -3, -3, -3, 3, 3]
    assert weekly_path(panel, forecasts) == [1, 1, 1, 0, 0, -1, -1, -1]


def test_clearing_prices_preserve_scale_and_contract_month(tmp_path):
    contents = (
        "10,R,5,20261218,F,20261218,183825,16\n"
        "40,SO3,F,SO3 futures,GBP,10000,1\n"
        "50,20261200,1.000,1.000,1.000,1,20261200\n"
        "60,0,F,1,959000\n"
        "50,20270300,1.000,1.000,1.000,1,20270300\n"
        "60,0,F,1,956325\n"
    )
    path = tmp_path / "sample.zip"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("marks.csv", contents)
    prices = marks(path, pd.Timestamp("2026-12-18"))
    assert prices[pd.Timestamp("2027-03-17")] == 95.6325
    with pytest.raises(ValueError, match="Wrong date"):
        marks(path, pd.Timestamp("2026-12-17"))


def test_forward_score_uses_post_capture_settlement_of_exact_contract(monkeypatch):
    dates = pd.bdate_range("2026-11-02", periods=23)
    contract = pd.Timestamp("2027-03-17")
    requested = []

    def fake_marks(day, now):
        requested.append(day)
        return {contract: 95.0 if day == dates[1] else 95.25}

    monkeypatch.setattr("policy_gap.sonia_cost_forward.get_marks", fake_marks)
    records = [
        {
            "recorded": "2026-11-02T18:30:00Z",
            "start": str(contract.date()),
            "matched_model": 3.0,
            "previous_model_bp": 2.0,
        }
    ]
    scores, count = outcomes(records, dates, pd.Timestamp("2026-12-04T18:30:00Z"))
    assert count == 1
    assert requested == [dates[1], dates[22]]
    assert scores.actual_bp.iloc[0] == 25
