import numpy as np
import pandas as pd
import pytest

from policy_gap import carry_trend as ct


def synthetic_market(seed: int, drift: float = 0.0, roll: float = 0.5, days=1800):
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2010-01-04", periods=days)
    price = 100 + np.cumsum(drift + rng.normal(0, 0.3, days))
    quarter = (dates.year * 100 + ((dates.month - 1) // 3 * 3 + 3)) * 100
    return pd.DataFrame(
        {"price": price, "contract": quarter + 300, "annual_roll": roll}, index=dates
    )


def forecasts_for(data, weights):
    raw = {m: ct.raw_forecasts(frame) for m, frame in data.items()}
    scalars = ct.yearly_scalars(raw)
    rules = {m: ct.scaled(raw[m], scalars) for m in data}
    fdm = ct.yearly_fdm(rules, weights)
    out = {}
    for m in data:
        f = ct.combine(rules[m], weights, fdm)
        f.attrs["vol"] = raw[m].vol
        out[m] = f
    return out


def costs_for(names):
    return pd.DataFrame(
        {
            "Pointsize": 1000.0,
            "Currency": "GBP",
            "spread": 0.01,
            "commission": 2.0,
        },
        index=names,
    )


@pytest.fixture(autouse=True)
def pounds(monkeypatch):
    monkeypatch.setattr(ct, "fx_to_gbp", lambda currency, dates: pd.Series(1.0, dates))


def test_contract_months():
    assert np.diff(ct.months([20240900, 20241200, 20250300])).tolist() == [3, 3]


def test_trend_and_carry_signs():
    up = ct.raw_forecasts(synthetic_market(1, drift=0.2, roll=1.0))
    down = ct.raw_forecasts(synthetic_market(1, drift=-0.2, roll=-1.0))
    assert up.iloc[:256].isna().all().all()
    assert (up[ct.TREND_RULES].iloc[400:] > 0).mean().min() > 0.9
    assert (down[ct.TREND_RULES].iloc[400:] < 0).mean().min() > 0.9
    assert (up.carry.iloc[300:] > 0).all() and (down.carry.iloc[300:] < 0).all()


def test_scalars_use_only_earlier_years():
    data = {"A": synthetic_market(2), "B": synthetic_market(3)}
    raw = {m: ct.raw_forecasts(f) for m, f in data.items()}
    before = ct.yearly_scalars(raw)
    raw["A"].loc["2014":, "carry"] *= 50
    after = ct.yearly_scalars(raw)
    pd.testing.assert_frame_equal(before.loc[:2014], after.loc[:2014])
    assert not before.loc[2015:].equals(after.loc[2015:])


def test_buffer_trades_to_the_edge():
    held = ct.position_path(
        np.array([10, 10.5, 12, 8, 8.5]),
        np.full(5, 10.0),
        np.array([True, True, True, True, False]),
    )
    assert held.tolist() == [9, 9.5, 11, 9, 9]


def test_diversification_multiplier():
    w = np.full(4, 0.25)
    assert ct.multiplier(np.eye(4), w) == pytest.approx(2.0)
    assert ct.multiplier(np.ones((4, 4)), w) == pytest.approx(1.0)
    negative = np.full((2, 2), -0.9) + 1.9 * np.eye(2)
    assert ct.multiplier(negative, np.full(2, 0.5)) == pytest.approx(np.sqrt(2))
    assert ct.multiplier(np.eye(16), np.full(16, 1 / 16)) == ct.MAX_MULTIPLIER


def test_simulation_is_causal():
    data = {m: synthetic_market(s) for m, s in [("A", 4), ("B", 5), ("C", 6)]}
    calendar = data["A"].index
    weights = ct.WEIGHTS["combined"]
    first = ct.simulate(data, forecasts_for(data, weights), costs_for(data), calendar)
    cut = pd.Timestamp("2015-06-01")
    later = {m: f.copy() for m, f in data.items()}
    for frame in later.values():
        frame.loc[frame.index > cut, "price"] += np.linspace(
            0, 40, (frame.index > cut).sum()
        )
    second = ct.simulate(
        later, forecasts_for(later, weights), costs_for(data), calendar
    )
    early = calendar[calendar < cut]
    pd.testing.assert_frame_equal(
        first["positions"].loc[early], second["positions"].loc[early]
    )
    pd.testing.assert_frame_equal(first["pnl"].loc[early], second["pnl"].loc[early])


def test_roll_and_trade_costs():
    frame = synthetic_market(7, drift=0.3)
    data = {"A": frame}
    result = ct.simulate(
        data, forecasts_for(data, ct.WEIGHTS["trend"]), costs_for(data), frame.index
    )
    held = result["positions"].A
    per = 0.01 * 1000 + 2.0
    turnover = held.diff().abs().fillna(held.abs())
    roll = frame.contract.ne(frame.contract.shift()) & frame.contract.shift().notna()
    turnover += 2 * held.shift().abs().fillna(0) * roll
    np.testing.assert_allclose(result["costs"].A, turnover * per)
    assert (held.abs() > 0).any() and result["costs"].A[roll].gt(0).any()


def test_newey_west_without_lags_matches_plain_error():
    x = np.random.default_rng(8).normal(size=500)
    mean, se = ct.newey_west(x, lags=0)
    assert mean == pytest.approx(x.mean())
    assert se == pytest.approx(x.std() / np.sqrt(len(x)))


def test_alpha_regression_recovers_intercept():
    rng = np.random.default_rng(9)
    x = rng.normal(0, 0.01, 4000)
    y = 0.001 + 0.5 * x + rng.normal(0, 0.002, 4000)
    fit = ct.alpha_regression(y, x)
    assert fit["beta"] == pytest.approx(0.5, abs=0.02)
    assert fit["alpha_annual"] == pytest.approx(0.252, rel=0.1)
    assert fit["alpha_p"] < 0.001
