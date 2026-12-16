"""Regime study information timing and inference checks."""

import numpy as np
import pandas as pd

from policy_gap.daily_futures import bootstrap
from policy_gap.regimes import ROOT, expanding_predictions, policy_change


def test_policy_regime_excludes_same_day_changes():
    rates = pd.Series(
        [3.0, 4.0, 5.0, 6.0],
        index=pd.to_datetime(["2024-12-31", "2025-01-01", "2025-04-01", "2025-04-02"]),
    )
    np.testing.assert_equal(policy_change(rates, ["2025-04-02"]), [200.0])


def test_outcomes_remain_hidden_until_available():
    days = pd.date_range("2010-01-01", periods=62, freq="MS")
    history = pd.DataFrame({"exit": days, "long_change_bp": np.ones(len(days))})
    x = np.ones((62, 3))
    signals = days[-2] + pd.to_timedelta([1, 2], unit="D")
    first, counts = expanding_predictions(history, x, signals, x[:2])
    np.testing.assert_equal(counts, [60, 61])
    history.loc[60, "long_change_bp"] = 1000
    changed, _ = expanding_predictions(history, x, signals, x[:2])
    assert first[0] == changed[0] and first[1] != changed[1]


def test_family_adjustment_cannot_reward_more_searches():
    rng = np.random.default_rng(3)
    returns = pd.DataFrame(rng.normal(size=(90, 5)))
    alone = bootstrap(returns[[0]], block=6)
    family = bootstrap(returns, block=6)
    assert family.loc[0, "adjusted_p"] >= alone.loc[0, "adjusted_p"]


def test_gate_fails_when_one_state_is_underrepresented():
    folder = ROOT / "outputs/regimes"
    scores = pd.read_csv(folder / "scores.csv")
    states = pd.read_csv(folder / "regimes.csv")
    for name, group in scores[scores.candidate].groupby("strategy"):
        state = states[states.strategy == name]
        assert len(group) == 3 and len(state) == 6
        covered = state.active >= np.where(state.market == "daily", 20, 6)
        assert state.covered.equals(covered)
        passing = (covered & state.double_gbp.gt(0)).all() and group.passes_sample.all()
        assert group.passes_all.eq(passing).all()
        assert np.allclose(
            group.worst_adjusted_p, group.filter(regex="^p_block").max(axis=1)
        )
