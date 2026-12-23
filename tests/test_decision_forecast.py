import numpy as np
import pandas as pd
import pytest
from scipy.optimize import minimize
from scipy.special import log_softmax

from policy_gap import decision_data as dd
from policy_gap import decision_forecast as df

DAY = pd.Timedelta(days=1)


def perfect_market(moves, days=900, gap=0.10):
    """Rates equal to the average policy rate that follows plus a fixed gap."""
    index = pd.date_range("2010-01-01", periods=days)
    policy = pd.Series(3.0, index)
    for day, size in moves.items():
        policy[index >= pd.Timestamp(day)] += size
    longer = policy.reindex(pd.date_range(index[0], periods=days + 100)).ffill()
    rates = pd.DataFrame({"policy": policy})
    for name, m in (("one", 30), ("three", 91)):
        rates[name] = longer.rolling(m).mean().shift(-m).reindex(index) + gap
    return rates


def test_market_step_recovers_a_fully_priced_rise():
    target = pd.Timestamp("2011-06-15")
    rates = perfect_market({target + DAY: 0.25})
    gaps = df.usual_gaps(rates, 183)
    for lead, name, term in ((7, "one", 30), (28, "three", 91)):
        issue = target - lead * DAY
        step = df.market_step(rates, gaps, name, term, 3.0, issue, target, 1)
        assert step == pytest.approx(1, abs=0.06)
    quiet = df.market_step(
        rates, gaps, "one", 30, 3.0, target - 120 * DAY, target - 113 * DAY, 1
    )
    assert quiet == pytest.approx(0, abs=1e-9)


def test_usual_gap_uses_only_finished_terms():
    rates = perfect_market({})
    changed = rates.copy()
    changed.iloc[500:] += 1.0
    before = df.usual_gaps(rates, 183)
    after = df.usual_gaps(changed, 183)
    for name in ("one", "three"):
        pd.testing.assert_series_equal(before[name].iloc[:500], after[name].iloc[:500])


def world(rng, banks=("US", "EA", "UK"), decisions=60):
    """Made-up banks whose moves are partly priced."""
    rows, rates = [], {}
    index = pd.date_range("2003-01-01", periods=45 * decisions + 200)
    for k, bank in enumerate(banks):
        dates = index[120 + 5 * k :: 45][:decisions]
        change = rng.choice([-25.0, 0.0, 25.0], size=len(dates), p=[0.2, 0.6, 0.2])
        policy = pd.Series(3.0, index)
        for day, size in zip(dates, change, strict=True):
            policy[index > day] += size / 100
        table = pd.DataFrame({"policy": policy})
        for name, m in (("one", 30), ("three", 91)):
            table[name] = policy.rolling(m).mean().shift(-m).ffill()
            table[name] += rng.normal(0, 0.02, len(index))
        rates[bank] = table
        rows.append(
            pd.DataFrame(
                {"bank": bank, "date": dates, "scheduled": 1, "change_bp": change}
            )
        )
    calendar = pd.concat(rows).sort_values(["date", "bank"], ignore_index=True)
    months = pd.period_range("2003-01", periods=120, freq="M")
    economy = {b: pd.Series(rng.normal(0, 1, 120), months) for b in banks}
    return calendar, rates, economy


def test_inputs_ignore_everything_from_the_issue_day_on():
    rng = np.random.default_rng(0)
    calendar, rates, economy = world(rng)
    target = calendar[calendar.bank == "US"].date.iloc[30]
    issue = target - 7 * DAY
    start = df.starting_levels(calendar, rates)

    def inputs(calendar, rates):
        gaps = {b: df.usual_gaps(r, 183) for b, r in rates.items()}
        return df.known_inputs(
            "US", target, issue, calendar, rates, gaps, economy, start
        )

    later = {b: r.copy() for b, r in rates.items()}
    for r in later.values():
        r.loc[issue:] += rng.normal(0, 1, r.loc[issue:].shape)
    other = calendar.copy()
    other.loc[other.date >= issue, "change_bp"] = -75.0
    assert inputs(calendar, rates) == inputs(other, later)


def test_wrong_change_in_the_calendar_is_caught():
    calendar, rates, _ = world(np.random.default_rng(5))
    df.check_levels(calendar, rates)
    calendar.loc[10, "change_bp"] += 25
    with pytest.raises(ValueError, match="disagree"):
        df.check_levels(calendar, rates)


def test_newton_fit_matches_a_general_optimiser():
    rng = np.random.default_rng(1)
    x = rng.normal(size=(300, 3, 4))
    actual = rng.integers(3, size=300)
    y = np.eye(3)[actual]

    def value(b):
        return -(log_softmax(x @ b, axis=1) * y).sum() + df.PENALTY * (b @ b)

    other = minimize(value, np.zeros(4), tol=1e-12).x
    np.testing.assert_allclose(df.fit(x, actual), other, atol=1e-4)


def test_cuts_and_rises_mirror_each_other():
    row = {"step_one": 0.8, "step_three": 0.5, "own": 1.0, "world": 0.3}
    table = pd.DataFrame([row, {k: -v for k, v in row.items()}]).assign(bank="US")
    x = df.design(table, "one_week", ("own", "world"), "by_bank")
    beta = np.random.default_rng(2).normal(size=x.shape[2])
    score = x @ beta
    np.testing.assert_allclose(score[0], score[1][::-1])


def test_walk_forward_does_not_use_later_outcomes():
    rng = np.random.default_rng(3)
    calendar, rates, economy = world(rng)
    table = df.build_table(calendar, rates, economy, 183)
    cut = pd.Timestamp("2008-01-01")
    span = (pd.Timestamp("2006-01-01"), pd.Timestamp("2009-12-31"))
    changed = table.copy()
    changed.loc[changed.target >= cut, "actual"] = 0
    a, b = (
        df.walk_forward(t, "one_week", ("own",), "shared", *span)
        for t in (table, changed)
    )
    early = a.issue < cut
    names = list(df.STATES)
    pd.testing.assert_frame_equal(a.loc[early, names], b.loc[early, names])
    assert not np.allclose(a.loc[~early, names], b.loc[~early, names])


def test_choice_rule_prefers_simpler_when_close():
    table = pd.DataFrame(
        {
            "features": ["market", "market", "all", "own", "own"],
            "pooling": ["shared", "by_bank", "shared", "by_bank", "shared"],
            "window": [183, 183, 183, 183, 365],
            "score": [0.50, 0.49, 0.400, 0.404, 0.4049],
        }
    )
    benchmark, model = df.choose(table)
    assert benchmark.name == 1 and model.name == 4


def test_calendar_is_consistent():
    calendar = dd.load_calendar()
    assert set(calendar.bank) == set(dd.BANKS)
    assert not calendar.duplicated(["bank", "date"]).any()
    past = calendar[calendar.date <= df.TEST[1]]
    unseen = past[
        past.bank.isin(dd.UNSEEN) & past.scheduled.eq(1) & (past.date >= df.TEST[0])
    ]
    assert len(unseen) == 787 and (unseen.change_bp != 0).sum() == 204
    assert calendar[calendar.date > df.TEST[1]].change_bp.isna().all()


def test_kelly_tickets_match_a_direct_search():
    p, price = np.array([0.5, 0.45, 0.05]), np.array([0.31, 0.61, 0.11])

    def loss(x):
        stake = np.abs(x)
        if stake.sum() >= 1:
            return 1e3
        return -(p * np.log(1 - stake.sum() + stake / price)).sum()

    best = minimize(loss, [0.1, 0.01, 0.01], method="Nelder-Mead", tol=1e-12)
    stake = df.kelly_tickets(p, price)
    np.testing.assert_allclose(stake, np.abs(best.x), atol=1e-4)
    # Agreeing with the market after costs means no bet.
    assert not df.kelly_tickets(p, p + 0.01).any()


def made_up_results(rng, edge, n=700):
    """The market knows part of the truth. The model knows more when edge is set."""
    truth = np.clip(rng.dirichlet([0.6, 2.0, 0.6], n), 0.01, None)
    truth /= truth.sum(1, keepdims=True)
    market = 0.5 * truth + 0.5 * truth.mean(0)
    model = truth if edge else market[rng.permutation(n)]
    actual = np.array([rng.choice(3, p=p) for p in truth])
    dates = pd.Series(pd.date_range("2013-01-15", periods=n, freq="7D"))
    rows = pd.DataFrame({"target": dates, "actual": actual, "priced_bp": 10.0})
    rows["bank"] = np.array(dd.UNSEEN)[np.arange(n) % 7]
    for name, p in (
        ("model", model),
        ("market", market),
        ("frequency", np.tile(truth.mean(0), (n, 1))),
    ):
        rows[[f"{name}_{s}" for s in df.STATES]] = p
    return rows.assign(growth=df.growth(model, market, actual))


def test_verdict_finds_an_edge_only_when_there_is_one():
    rng = np.random.default_rng(6)
    good = df.verdict(made_up_results(rng, True))
    assert good["beats_the_market"] and good["worth_betting_on"]
    bad = df.verdict(made_up_results(rng, False))
    assert not bad["beats_the_market"] and not bad["worth_betting_on"]


def test_scoring_and_next_forecasts_run_on_made_up_banks(monkeypatch):
    rng = np.random.default_rng(7)
    calendar, rates, economy = world(rng, tuple(dd.BANKS), 90)
    calendar["date"] += pd.Timedelta(days=0)
    monkeypatch.setattr(df, "TEST", (pd.Timestamp("2010-01-01"), calendar.date.max()))
    monkeypatch.setattr(df, "RECENT", pd.Timestamp("2012-01-01"))
    economy = {
        b: pd.Series(0.0, pd.period_range("2003-01", periods=150, freq="M"))
        for b in dd.BANKS
    }
    tables = df.score(calendar, rates, economy)
    assert len(tables["verdict"]) == 2
    # The made-up market knows every move in advance, so there is little to add.
    assert not tables["verdict"].worth_betting_on.any()
    first = tables["results"].iloc[0]
    assert first.model_accuracy > first.hold_accuracy

    today = pd.Timestamp("2012-06-01")
    open_ = calendar.copy()
    open_.loc[open_.date >= today, "change_bp"] = np.nan
    now = {b: r[: today - DAY] for b, r in rates.items()}
    out = df.next_forecasts(open_, now, economy, today)
    assert [r["bank"] for r in out] == dd.BANKS
    for r in out:
        assert sum(r["forecast"].values()) == pytest.approx(1, abs=2e-4)
        assert pd.Timestamp(r["target"]) > today
        assert pd.Timestamp(r["priced_on"]) == today - DAY


def test_new_decisions_are_filled_from_official_rates():
    index = pd.date_range("2026-12-01", periods=70)
    policy = pd.Series(2.5, index)
    policy["2027-01-28":] += 0.25
    dates = pd.to_datetime(["2026-12-09", "2027-01-27", "2027-03-17"])
    calendar = pd.DataFrame({"bank": "US", "date": dates, "scheduled": 1})
    calendar["change_bp"] = [25.0, np.nan, np.nan]
    rates = {"US": pd.DataFrame({"policy": policy})}
    done = dd.complete_calendar(calendar, rates, pd.Timestamp("2027-02-05"))
    assert done.change_bp.iloc[1] == 25 and np.isnan(done.change_bp.iloc[2])
    early = dd.complete_calendar(calendar, rates, pd.Timestamp("2027-01-28"))
    assert np.isnan(early.change_bp.iloc[1])
