import numpy as np
import pandas as pd
import pytest

from policy_gap import carry_trend as ct
from policy_gap import economic_trend as et


def releases(cpi, unemployment, production, editions=("200012", "200101")):
    """One monthly history per measure, cut two months before each edition."""
    periods = pd.period_range("1993-01", "2000-11", freq="M")
    rows = []
    for edition in editions:
        cut = pd.Period(edition, freq="M") - 2
        for measure, values, activity in (
            ("CP", cpi, "_Z"),
            ("UNEMP", unemployment, "_T"),
            ("PRVM", production, "BTE"),
        ):
            for period, value in zip(periods, values, strict=True):
                if period <= cut:
                    rows.append(("M", measure, activity, edition, str(period), value))
    columns = ["FREQ", "MEASURE", "ACTIVITY", "EDITION", "TIME_PERIOD", "OBS_VALUE"]
    return pd.DataFrame(rows, columns=columns)


def paths(rng, final):
    """Noisy steady growth, with the last year's growth changed by `final`."""
    monthly = 0.002 + rng.normal(0, 0.0005, 95)
    monthly[-13:] += final
    return 100 * np.exp(np.cumsum(monthly))


def test_rising_inflation_and_growth_predict_lower_prices():
    rng = np.random.default_rng(0)
    flat = 5 + rng.normal(0, 0.05, 95)
    falling = flat - np.r_[np.zeros(82), np.linspace(0, 3, 13)]
    hot = et.economic_score(releases(paths(rng, 0.004), falling, paths(rng, 0.004)))
    cold = et.economic_score(
        releases(paths(rng, -0.004), 10 - falling, paths(rng, -0.004))
    )
    assert (hot < -1).all()
    assert (cold > 1).all()
    # The December 2000 edition is usable from January 2001, not before.
    assert hot.index[0] == pd.Timestamp("2001-01-01")


def test_editions_do_not_leak_and_stale_measures_drop():
    rng = np.random.default_rng(1)
    base = releases(paths(rng, 0.003), 5 + rng.normal(0, 0.1, 95), paths(rng, 0))
    changed = base.copy()
    changed.loc[changed.EDITION == "200101", "OBS_VALUE"] *= rng.uniform(
        0.5, 1.5, (changed.EDITION == "200101").sum()
    )
    a, b = et.economic_score(base), et.economic_score(changed)
    assert a.iloc[0] == b.iloc[0]
    assert a.iloc[1] != b.iloc[1]
    cp = base[base.MEASURE == "CP"]
    assert np.isfinite(et.measure_trend(cp, "CP", "M")).all()
    stale = cp[cp.TIME_PERIOD < "2000-05"]
    assert et.measure_trend(stale, "CP", "M").isna().all()


def market(rng, days, drift=0.0):
    index = pd.bdate_range("2005-01-03", periods=days)
    return pd.DataFrame(
        {
            "price": 100 + np.cumsum(rng.normal(drift, 0.3, days)),
            "contract": 20050300 + 100 * (np.arange(days) // 63),
            "annual_roll": rng.normal(0.5, 0.2, days),
        },
        index=index,
    )


@pytest.fixture
def book(monkeypatch):
    rng = np.random.default_rng(2)
    monkeypatch.setattr(
        ct, "fx_to_gbp", lambda currency, dates: pd.Series(0.8, index=dates)
    )
    data = {"A": market(rng, 1200), "B": market(rng, 1200, 0.02)}
    months = pd.date_range("2004-01-01", "2010-01-01", freq="MS")
    scores = pd.Series(rng.normal(0, 1, len(months)), index=months)
    raw = {m: et.raw_forecasts(f, scores) for m, f in data.items()}
    costs = pd.DataFrame(
        {"Pointsize": 1000.0, "Currency": "USD", "spread": 0.005, "commission": 2.0},
        index=["A", "B"],
    )
    return data, raw, costs, scores


def test_price_rules_match_the_earlier_study(book):
    data, raw, _, _ = book
    old = ct.raw_forecasts(data["A"])
    pd.testing.assert_frame_equal(raw["A"][["vol", *ct.RULES]], old[["vol", *ct.RULES]])


def test_accounting_matches_the_earlier_study(book, monkeypatch):
    data, raw, costs, _ = book
    signals, _ = et.forecasts(raw)
    f = signals["trend_and_carry"]
    calendar = data["A"].index
    monkeypatch.setattr(et, "RISK_TARGET", ct.RISK_TARGET)
    new = et.simulate(
        data,
        f,
        {m: raw[m].vol for m in raw},
        costs,
        calendar,
        delay=0,
        filter_costs=False,
    )
    for m, series in f.items():
        series.attrs["vol"] = raw[m].vol
    old = ct.simulate(data, f, costs, calendar)
    pd.testing.assert_frame_equal(new["pnl"], old["pnl"])
    pd.testing.assert_frame_equal(new["positions"], old["positions"])
    assert new["pnl"].abs().to_numpy().sum() > 0


def test_no_future_information(book):
    data, raw, costs, scores = book
    calendar = data["A"].index
    cut = calendar[900]
    future = {m: f.copy() for m, f in data.items()}
    for f in future.values():
        f.loc[f.index > cut, ["price", "annual_roll"]] *= 1.7
    late = scores.copy()
    late[late.index > cut] = 9.0
    changed = {m: et.raw_forecasts(f, late) for m, f in future.items()}
    kept = {}
    for name, d, r in (("a", data, raw), ("b", future, changed)):
        signals, _ = et.forecasts(r)
        vols = {m: x.vol for m, x in r.items()}
        run = et.simulate(d, signals["three_signals"], vols, costs, calendar)
        kept[name] = run["positions"]
    # Positions at the next close still depend only on data up to the cut.
    through = calendar[901]
    pd.testing.assert_frame_equal(kept["a"].loc[:through], kept["b"].loc[:through])
    assert not kept["a"].equals(kept["b"])


def test_expensive_markets_are_forecast_but_not_traded(book):
    data, raw, costs, _ = book
    costs = costs.copy()
    costs.loc["B", "spread"] = 0.5
    signals, _ = et.forecasts(raw)
    vols = {m: x.vol for m, x in raw.items()}
    f = signals["three_signals"]
    run = et.simulate(data, f, vols, costs, data["A"].index)
    assert (run["positions"].B == 0).all()
    assert (run["positions"].A != 0).any()
    assert f["B"].notna().any()


def test_outcomes_are_monthly_and_start_after_the_forecast(book):
    data, raw, _, _ = book
    frame = data["A"]
    panel = et.outcomes(frame, raw["A"].vol, {"s": raw["A"].economic})
    assert (panel.entry > panel.date).all()
    row = panel.iloc[20]
    month = row.date.to_period("M")
    ends = frame.index[frame.index.to_period("M") == month + 2][0]
    assert row.entry == frame.index[frame.index.to_period("M") == month + 1][0]
    assert row.change == frame.price[ends] - frame.price[row.entry]


def test_accuracy_scores_a_perfect_and_an_inverted_forecast():
    rng = np.random.default_rng(3)
    dates = pd.date_range("2013-01-31", periods=100, freq="ME")
    z = rng.normal(0, 1, 100)
    panel = pd.DataFrame({"date": dates, "sessions": 21, "change": z, "z": z})
    panel["good"], panel["bad"] = 10 * np.sign(z), -10 * np.sign(z)
    good, bad = et.accuracy(panel, "good"), et.accuracy(panel, "bad")
    assert good["accuracy"] == 1 and bad["accuracy"] == 0
    assert good["r2"] > 0 > bad["r2"]
    assert good["clark_west_p"] < 0.01 and bad["clark_west_p"] > 0.99
    assert good["accuracy_large_moves"] == 1


def test_verdict_needs_both_prediction_and_profit():
    rates = pd.Series(
        {
            "accuracy": 0.58,
            "accuracy_p": 0.01,
            "r2": 0.01,
            "clark_west_p": 0.01,
            "always_lower": 0.5,
            "accuracy_large_moves": 0.6,
        }
    )
    profit = pd.Series(
        {
            "sharpe": 1.0,
            "nw_p": 0.01,
            "bootstrap_p_5": 0.01,
            "bootstrap_p_10": 0.01,
            "bootstrap_p_20": 0.01,
            "deflated_sharpe_10": 0.97,
            "ex_best_year": 0.2,
            "alpha_annual": 0.03,
            "alpha_p": 0.01,
        }
    )
    assert et.verdict(rates, profit, 0.1, 0.01)["passes"]
    assert not et.verdict(rates, profit, -0.1, 0.01)["passes"]
    weak = rates.copy()
    weak["accuracy_large_moves"] = 0.44
    result = et.verdict(weak, profit, 0.1, 0.01)
    assert result["profitable"] and not result["passes"]
