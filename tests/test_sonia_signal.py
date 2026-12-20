import numpy as np
import pandas as pd
import pytest
from test_term_models import synthetic_ois

from policy_gap.sonia_book import (
    HURDLE,
    comparisons,
    execution,
    net,
    score,
    side_path,
    simulate,
    summarise,
)
from policy_gap.sonia_signal import Curves, adaptive, align, forecasts, nearest


@pytest.fixture(scope="module")
def sample():
    sheet = synthetic_ois(1100)
    sheet["date"] += pd.Timedelta(weeks=450)
    sheet["available_at"] += pd.Timedelta(weeks=450)
    curves = Curves(sheet)
    idx = curves.dates
    bank = pd.Series(
        2.0, index=pd.bdate_range(idx[0] - pd.Timedelta(days=200), idx[-1])
    )
    rates = pd.DataFrame(
        np.random.default_rng(43).normal(0, 0.025, (len(idx), 3)).cumsum(axis=0) + 2,
        index=idx,
        columns=["uk", "us", "inflation"],
    )
    return sheet, curves, bank, rates, forecasts(curves, bank, rates)


def test_adaptive_respects_delayed_maturity():
    x = np.ones((360, 1))
    y = np.zeros(360)
    y[300] = 1.0
    forecast = adaptive(x, y, np.zeros(360), 23)
    assert forecast[322] == 0 and forecast[323] > 0
    with pytest.raises(ValueError):
        adaptive(x, y, np.zeros(360), 20)


def test_future_removal_does_not_change_prediction(sample):
    sheet, curves, bank, rates, full = sample
    date = curves.dates[800]
    earlier = forecasts(
        Curves(sheet.loc[sheet.date <= date]), bank.loc[:date], rates.loc[:date]
    )
    cols = [k for k in full if not k.endswith("actual")]
    pd.testing.assert_frame_equal(earlier[cols], full.loc[:date, cols])
    assert earlier.matched_actual.isna().sum() == 23
    assert earlier.original_actual.isna().sum() == 21


def test_no_backfill_and_stale_data_fail():
    idx = pd.to_datetime(["2020-01-02", "2020-01-06", "2020-01-14"])
    data = pd.Series([1.0, 2.0], index=idx[:2])
    with pytest.raises(ValueError):
        align({"us": data}, idx)
    with pytest.raises(ValueError):
        align({"us": data}, pd.to_datetime(["2020-01-01"]))
    assert align({"us": data}, pd.to_datetime(["2020-01-05"])).us.iloc[0] == 1.0


def test_nearest_imm_and_same_expiry_target(sample):
    _, curves, _, _, frame = sample
    assert nearest(pd.to_datetime(["2026-12-17"]))[0] == pd.Timestamp("2027-03-17")
    panel = execution(curves, frame, None, "proxy")
    assert (panel.origin < panel.signal).all() and (panel.signal < panel.index).all()
    np.testing.assert_allclose(
        panel.horizon.dropna(),
        frame.loc[panel.loc[panel.horizon.notna()].origin, "matched_actual"],
        atol=1e-10,
    )
    assert (panel.contract_id > panel.exit).all()


def test_reentry_requires_cost_clearance_on_roll():
    f = [HURDLE, HURDLE + 0.01, 0.2, 0.2, -2.0, -0.1, 0.01, 1.5]
    assert side_path(f, [0, 0, 0, 1, 1, 1, 1, 1]) == [0, 1, 1, 0, -1, -1, 0, 1]
    with pytest.raises(ValueError):
        side_path([np.nan], [0])


def test_no_phantom_roll_profit_and_all_costs():
    idx = pd.bdate_range("2025-01-01", periods=5)
    panel = pd.DataFrame(
        {
            "contract_id": [1, 1, 2, 2, 2],
            "entry_mark": [97, 97, 90, 90, 90],
            "exit_mark": [97, 97, 90, 90, 90],
            "model": [2, 2, 2, -2, -2],
            "previous": 0.0,
            "local": 0.0,
        },
        index=idx,
    )
    sides, gross, turns = simulate(panel)
    assert gross.model.sum() == 0 and turns.model.sum() == 6
    for ticks, cost in ((1, 14.5), (2, 27), (4, 52)):
        assert net(gross, turns, ticks).model.sum() == -3 * cost
    row = summarise(panel, sides, gross, turns).set_index("rule").loc["model"]
    assert row.rolls == 1 and row.drawdown == -43.5


def test_comparison_ties_fail_and_zero_forecast_has_zero_skill():
    returns = pd.DataFrame(
        0.0, index=range(101), columns=["model", "long", "short", "cash", "previous"]
    )
    assert comparisons(returns).adjusted_p.eq(1).all()
    obs = pd.Series(np.random.default_rng(0).normal(size=101))
    row = score("x", obs, obs * 0, obs * 0, obs * 0)[0]
    assert row["skill"] == 0 and row["adjusted_p"] == 1


def test_shadow_does_not_backdate_trades_or_duplicate_origins(sample, tmp_path):
    from policy_gap.sonia_monitor import append, ledger, monitoring

    _, curves, _, _, frame = sample
    path = tmp_path / "forecasts.jsonl"
    first = frame.iloc[:801]
    now = first.index[-1].tz_localize("UTC") + pd.Timedelta(days=3, hours=20)
    assert append(first, {}, now, path)
    assert not append(first, {}, now + pd.Timedelta(days=1), path)
    records = ledger(path)
    scores, account = monitoring(records, curves)
    assert account.index[0] > now.tz_localize(None)
    assert account.side.iloc[1:].eq(0).all()
    assert len(scores) == 2
    assert scores.query("target=='matched'").outcome.iloc[0] == account.index[21]
    assert scores.query("target=='original'").outcome.iloc[0] == curves.dates[821]
    path.write_text(path.read_text().replace('"previous": null', '"previous": "bad"'))
    with pytest.raises(ValueError, match="Invalid SONIA"):
        ledger(path)


def test_no_entry_on_stale_or_unpublished_curve(sample, tmp_path):
    from policy_gap.sonia_monitor import append

    frame = sample[-1]
    path = tmp_path / "ledger.jsonl"
    today = frame.index[-1].tz_localize("UTC")
    assert not append(frame, {}, today + pd.Timedelta(days=8), path)
    with pytest.raises(ValueError):
        append(frame, {}, today, path)
    assert not path.exists()


def test_same_day_retry_preserves_report_status(sample, tmp_path, monkeypatch):
    from policy_gap import sonia_monitor as monitor

    _, curves, _, _, frame = sample
    path = tmp_path / "forecasts.jsonl"
    target = tmp_path / "report.md"
    monkeypatch.setattr(monitor, "REPORT", target)
    now = frame.index[-1].tz_localize("UTC") + pd.Timedelta(days=1, hours=19)
    for minutes, expected in [(0, "Recorded a new curve"), (10, "No new curve")]:
        at = now + pd.Timedelta(minutes=minutes)
        added = monitor.append(frame, {}, at, path)
        records = monitor.ledger(path)
        scores, account = monitor.monitoring(records, curves)
        monitor.report(records, scores, account, at, added=added)
        assert expected in target.read_text()
        assert len(records) == 1
