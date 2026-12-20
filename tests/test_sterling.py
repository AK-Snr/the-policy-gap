import json

import numpy as np
import pandas as pd
import pytest
from test_term_models import synthetic_ois

from policy_gap.sterling import latest, log, prospective, read_ledger
from policy_gap.sterling_data import (
    ASSETS,
    BONDS,
    Market,
    cash_returns,
    close_prices,
    total_returns,
)
from policy_gap.sterling_evaluation import (
    portfolios,
    score_forecast,
    scoreboard,
    simulate,
)
from policy_gap.sterling_model import (
    allocation,
    fund_models,
    future_sum,
    rates,
    rolling_ridge,
    weights,
)
from policy_gap.term_models import Curves


@pytest.fixture(scope="module")
def synthetic():
    size = 2450
    panel = synthetic_ois(size)
    panel["date"] += pd.Timedelta(weeks=260)
    panel["available_at"] += pd.Timedelta(weeks=260)
    dates = pd.DatetimeIndex(panel.date.unique())
    rng = np.random.default_rng(31)
    bank = pd.Series(2 + np.floor(np.arange(size) / 120) / 4, index=dates)
    returns = pd.DataFrame(
        rng.normal(0.0001, 0.007, (size, len(ASSETS))), columns=ASSETS, index=dates
    )

    bank = pd.concat(
        [pd.Series([2.0], index=[dates[0] - pd.Timedelta(days=500)]), bank]
    )

    def build(n):
        data = Market(
            Curves(panel.loc[panel.date <= dates[n - 1]]),
            bank.iloc[: n + 1],
            returns.iloc[:n],
            cash_returns(bank.iloc[: n + 1], dates[:n]),
            pd.DataFrame(),
        )
        forecasts = rates(data.curves, data.bank)
        return data, forecasts, fund_models(data, forecasts)

    return build(1997), build(size)


def test_rate_forecasts_and_fund_weights_invariant_to_future(synthetic):
    (old, r0, f0), (new, r1, f1) = synthetic
    features = [c for c in r0.columns if not c.endswith(("_actual", "_target"))]
    pd.testing.assert_frame_equal(r0[features], r1.loc[r0.index, features])
    for key in ("risk", "excess", "model", "control"):
        pd.testing.assert_frame_equal(f0[key], f1[key].loc[r0.index])
    i = len(old.returns) - 1
    np.testing.assert_allclose(
        allocation(old, f0, i, BONDS, "model"), allocation(new, f1, i, BONDS, "model")
    )
    probs = r0[["bank_up", "bank_hold", "bank_down"]].dropna()
    np.testing.assert_allclose(probs.sum(axis=1), 1)
    assert ((probs >= 0) & (probs <= 1)).all().all()
    assert r0.bank_actual.isna().sum() == 65
    assert r0.sonia_actual.isna().sum() == 21
    assert f0["risk_actual"].isna().sum().eq(22).all()


def test_ridge_only_learns_matured_outcomes():
    x = np.ones((400, 1, 1))
    y = np.zeros((400, 1))
    ends = np.arange(400) + 22
    y[294 - 21] = 1
    result = rolling_ridge(x, y, ends)
    assert result[294] == 0 and result[315] > 0
    with pytest.raises(ValueError):
        rolling_ridge(x, y, ends - 22)


def test_next_close_delays_return_and_uses_exactly_21():
    x = pd.DataFrame({"x": np.arange(24)})
    targets = future_sum(x)
    assert targets.x.iloc[0] == sum(range(2, 23))
    assert targets.x.iloc[1] == sum(range(3, 24))
    assert np.isnan(targets.x.iloc[2])


def test_dividend_over_missing_day_and_positive_volume():
    dates = pd.date_range("2025-01-01", periods=3)
    raw = {
        "meta": {"symbol": "SWDA.L", "currency": "GBp", "dataGranularity": "1d"},
        "timestamp": [int(d.timestamp()) for d in dates],
        "indicators": {"quote": [{"volume": [1, 0, 1], "close": [1000, 1350, 950]}]},
    }
    prices = close_prices(json.dumps({"chart": {"result": [raw]}}).encode(), "SWDA")
    assert prices.isna().sum() == 1
    assert (
        total_returns(prices.dropna(), pd.Series([0.5], index=dates[1:2])).iloc[-1] == 0
    )
    raw["meta"]["currency"] = "GBP"
    with pytest.raises(ValueError):
        close_prices(json.dumps({"chart": {"result": [raw]}}).encode(), "SWDA")


def test_carry_accrues_over_weekend_using_fridays_rate():
    dates = pd.to_datetime(["2025-01-03", "2025-01-06"])
    cash = cash_returns(pd.Series([4.0, 5.0], index=dates), dates)
    assert cash.iloc[-1] == pytest.approx((1 + 3.75 / 36500) ** 3 - 1)


def test_cap_risk_budget_and_missing_forecast():
    w = weights(np.ones(3), np.array([0.4, 0.3, 0.2]), np.eye(3))
    assert w.max() <= 0.4 and w.sum() <= 1
    assert np.linalg.norm(w * np.array([0.4, 0.3, 0.2])) == pytest.approx(0.07)
    with pytest.raises(ValueError):
        weights(np.array([np.nan]), np.array([0.1]), np.eye(1))


def test_trading_uses_no_fill_day_return_and_charges_both_sides():
    dates = pd.bdate_range("2025-01-02", periods=3)
    r = pd.DataFrame({"asset": [0.50, 0.10, 0.20]}, index=dates)
    path = simulate(r, pd.Series(0.0, index=dates), {dates[0]: np.ones(1)}, 0.001)
    assert path.wealth.iloc[-1] == pytest.approx(100000 / 1.001 * 1.1 * 1.2 * 0.999)
    assert path.fees.iloc[1] == 0 and (path.cash_weight >= -1e-12).all()
    assert path.wealth.iloc[-1] == pytest.approx(
        100000 + path.asset.sum() - path.fees.sum()
    )
    with pytest.raises(ValueError):
        simulate(r, pd.Series(0.0, index=dates), {dates[0]: np.array([1.01])}, 0.001)


def test_matched_loss_pools_assets_by_day():
    target = pd.DataFrame(
        np.ones((600, 5)), index=pd.bdate_range("2019-01-02", periods=600)
    )
    row = score_forecast("risk", target, target, {"zero": 0})[0]
    assert row["origins"] == 600 and row["passed"] and row["skill"] == 1
    assert not score_forecast("risk", target * 0, target, {"zero": 0})[0]["passed"]


def test_end_to_end_synthetic_scores_and_accounts(synthetic):
    market, forecasts, funds = synthetic[1]
    scores = scoreboard(forecasts, funds)
    assert len(scores.loc[scores.period == "all"]) == 6
    results = portfolios(market, funds)
    assert len(results["verdict"]) == 2
    for item in results["attribution"].fillna(0).to_dict("records"):
        wealth = results["wealth"][f"{item['book']}_{item['rule']}_{item['bp']}"]
        assert wealth.iloc[-1] == pytest.approx(
            100000 + sum(item[k] for k in ASSETS) + item["interest"] - item["fees"]
        )


def test_first_record_integrity_and_maturity(synthetic, tmp_path):
    early, late = synthetic
    snap = latest(*early)
    path = tmp_path / "records.jsonl"
    now = pd.Timestamp(snap["curve"], tz="UTC") + pd.Timedelta(days=3, hours=20)
    inputs = {"date": str(now.date())}
    assert log(snap, inputs, now, path)
    assert not log(snap, inputs, now + pd.Timedelta(minutes=1), path)
    records = read_ledger(path)
    assert prospective(records, early[0]).empty
    matured = prospective(records * 2, late[0])
    assert len(matured) == 6
    fills = late[0].returns.index[late[0].returns.index > now.tz_localize(None)]
    assert (
        matured.loc[matured.target == "excess", "maturity"].iloc[0] == fills[21].date()
    )
    records[0]["rate"]["bank_change"] = 9
    path.write_text(json.dumps(records[0]) + "\n")
    with pytest.raises(ValueError, match="integrity"):
        read_ledger(path)


def test_paper_account_waits_for_capture_and_exits_if_no_new_signal(synthetic):
    from policy_gap.sterling import paper_accounts

    first, market = synthetic[0], synthetic[1][0]
    entry = latest(*first)
    entry["recorded"] = (
        pd.Timestamp(entry["fund_close"], tz="UTC") + pd.Timedelta(days=4)
    ).isoformat()
    assert paper_accounts([entry], first[0]).empty
    path = paper_accounts([entry, entry], market)
    assert path.date.iloc[0] > pd.Timestamp(entry["recorded"]).tz_localize(None)
    assert path.bonds_20.iloc[0] < path.bonds_10.iloc[0] < path.cash.iloc[0]
    np.testing.assert_allclose(
        path.bonds_10.pct_change().iloc[22:], path.cash.pct_change().iloc[22:]
    )
