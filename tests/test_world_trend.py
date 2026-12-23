import math

import numpy as np
import pandas as pd
import pytest

from policy_gap import world_trend as wt


def yields(rng, countries=("USA", "DEU", "MEX"), months=240, drift=0.0):
    index = pd.period_range("1990-01", periods=months, freq="M")
    steps = rng.normal(drift, 0.2, (months, len(countries)))
    long = pd.DataFrame(5 + steps.cumsum(axis=0) * 0.5, index, list(countries))
    return long, long - 1


def test_bond_return_is_zero_when_rates_do_as_priced():
    index = pd.period_range("2020-01", periods=2, freq="M")
    long = pd.DataFrame({"A": [4.0, 4.0]}, index)
    flat = wt.bond_returns(long, long)
    assert abs(flat.A.iloc[1]) < 1e-9
    up = wt.bond_returns(pd.DataFrame({"A": [4.0, 4.5]}, index), long)
    # A 10-year 4% bond repriced at 4.5%.
    price = sum(4 / 1.045**k for k in range(1, 11)) + 100 / 1.045**10
    assert abs(up.A.iloc[1] - (price - 100)) < 1e-9
    zero = wt.bond_returns(pd.DataFrame({"A": [0.0, 0.0]}, index), long * 0)
    assert abs(zero.A.iloc[1]) < 1e-4


def test_averaged_random_rates_give_no_false_trend_profit():
    rng = np.random.default_rng(0)
    daily = rng.normal(0, 0.05, (21 * 3000, 1)).cumsum(axis=0)
    monthly = daily.reshape(3000, 21).mean(axis=1)
    change = pd.Series(monthly).diff()
    assert change.corr(change.shift(1)) > 0.15
    assert abs(change.corr(change.shift(2))) < 0.05


def test_signals_from_month_t_earn_month_t_plus_2():
    rng = np.random.default_rng(1)
    long, short = yields(rng)
    returns = wt.bond_returns(long, short)
    vol = wt.volatility(returns)
    rho = pd.Series(0.5, long.index)
    forecast = pd.DataFrame(0.0, long.index, long.columns).where(vol.notna())
    forecast.loc["2000-05", "USA"] = 1.0
    run = wt.simulate(forecast, returns, vol, rho, long, "risk_controlled", 0.0)
    active = run["pnl"].index[run["pnl"].abs().sum(axis=1) > 0]
    assert active.tolist() == [pd.Period("2000-07", "M")]
    risk = wt.TARGET / (vol.loc["2000-05", "USA"] * math.sqrt(12))
    expected = risk * returns.loc["2000-07", "USA"]
    assert run["pnl"].loc["2000-07", "USA"] == pytest.approx(expected)


def test_no_future_information():
    rng = np.random.default_rng(2)
    long, short = yields(rng)
    changed = long.copy()
    changed.iloc[150:] += rng.normal(0, 1, (90, 3))
    kept = []
    for table in (long, changed):
        returns = wt.bond_returns(table, short)
        vol = wt.volatility(returns)
        parts = wt.signals(table, short, returns, vol, {})
        rho = wt.average_correlation(returns)
        forecast = wt.combine(parts, wt.SIGNAL_SETS["all_three"])
        run = wt.simulate(forecast, returns, vol, rho, table, "joint_kelly")
        kept.append(run["risk"])
    pd.testing.assert_frame_equal(kept[0].iloc[:150], kept[1].iloc[:150])
    assert not kept[0].equals(kept[1])


@pytest.mark.parametrize("sizing", ["risk_controlled", "joint_kelly"])
def test_total_risk_is_the_target(sizing):
    f = np.array([1.0, 0.5, np.nan, 1.5])
    rho = 0.4
    w = wt.risk_weights(f, rho, sizing)
    matrix = np.full((4, 4), rho)
    np.fill_diagonal(matrix, 1)
    assert math.sqrt(w @ matrix @ w) == pytest.approx(wt.TARGET)
    assert w[2] == 0


def test_joint_kelly_solves_the_correlated_problem():
    f = np.array([1.0, 0.5, 1.5])
    matrix = np.full((3, 3), 0.4)
    np.fill_diagonal(matrix, 1)
    exact = np.linalg.solve(matrix, f)
    w = wt.risk_weights(f, 0.4, "joint_kelly")
    np.testing.assert_allclose(w / w[0], exact / exact[0])


def test_agreeing_bets_shrink_under_risk_control():
    same = wt.risk_weights(np.array([1.0, 1, 1, 1]), 0.6, "risk_controlled")
    mixed = wt.risk_weights(np.array([1.0, -1, 1, -1]), 0.6, "risk_controlled")
    assert abs(same[0]) < abs(mixed[0])


def test_missing_signals_use_the_others():
    index = pd.period_range("2000-01", periods=1, freq="M")
    parts = {
        "trend": pd.DataFrame({"A": [1.0], "B": [1.0], "C": [np.nan]}, index),
        "economic": pd.DataFrame({"A": [-1.0], "B": [np.nan], "C": [2.0]}, index),
    }
    out = wt.combine(parts, ("trend", "economic")).iloc[0]
    assert out.A == 0 and out.B == 1 and np.isnan(out.C)


def test_choice_rule_prefers_simpler_within_the_margin():
    table = pd.DataFrame(
        {
            "sizing": ["joint_kelly", "risk_controlled", "separate"],
            "signal_count": [3, 1, 1],
            "worse_half": [0.60, 0.57, 0.40],
        }
    )
    assert wt.choose(table).name == 1


def test_verdict_needs_prediction_profit_and_trust():
    rates = {
        "accuracy": 0.56,
        "accuracy_p": 0.01,
        "r2": 0.01,
        "clark_west_p": 0.01,
        "always_lower": 0.52,
        "accuracy_large_moves": 0.6,
    }
    profit = {
        "sharpe": 0.7,
        "nw_p": 0.01,
        "bootstrap_p_3": 0.01,
        "bootstrap_p_6": 0.01,
        "bootstrap_p_12": 0.01,
        "deflated_sharpe_10": 0.96,
        "double_cost_return": 0.5,
        "ex_best_year": 0.5,
        "best_year_share": 0.2,
    }
    trust = {
        "worst_accuracy": 0.54,
        "worst_accuracy_p": 0.03,
        "first_half": 0.5,
        "second_half": 0.4,
        "since_2013": 0.2,
    }
    assert wt.verdict(rates, profit, trust)["passes"]
    for part, key, value in (
        (rates, "accuracy_large_moves", 0.44),
        (profit, "deflated_sharpe_10", 0.94),
        (profit, "best_year_share", 0.3),
        (trust, "worst_accuracy_p", 0.2),
        (trust, "since_2013", -0.1),
    ):
        kept = part[key]
        part[key] = value
        assert not wt.verdict(rates, profit, trust)["passes"]
        part[key] = kept


def test_scoring_runs_end_to_end_on_made_up_countries(tmp_path, monkeypatch):
    rng = np.random.default_rng(4)
    long, short = yields(rng, wt.TEST, 442)
    monkeypatch.setattr(wt, "verify", lambda: None)
    monkeypatch.setattr(wt, "OUT", tmp_path)
    monkeypatch.setattr(wt, "load_yields", lambda countries, end=None: (long, short))
    monkeypatch.setattr(
        wt, "economic", lambda c: pd.Series(rng.normal(0, 1, 442), long.index)
    )
    tables = wt.score_unseen()
    # Random rates should not pass.
    assert not tables["verdict"].passes.iloc[0]
    assert len(tables["countries"]) == len(wt.TEST)
    assert (tmp_path / "summary.csv").exists()
