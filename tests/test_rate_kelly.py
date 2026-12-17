import numpy as np
import pandas as pd
import pytest

from policy_gap.rate_kelly import (
    GBP_PER_BP,
    ewma_volatility,
    first_releases,
    kelly_book,
    kelly_target,
    macro_state,
    rate_accuracy,
)


def test_perfect_forecast_beats_market_and_zero_forecast_ties():
    rng = np.random.default_rng(0)
    y = rng.normal(0, 3, 500)
    perfect = rate_accuracy(y, y)
    assert perfect["oos_r2_vs_market"] == 1
    assert perfect["clark_west_p"] < 0.001
    assert rate_accuracy(np.zeros(500) + 1e-12, y)["oos_r2_vs_market"] == pytest.approx(
        0, abs=1e-9
    )


def test_kelly_target_scales_with_edge_volatility_and_cap():
    full = kelly_target(2.0, 1.0, 100_000, fraction=1.0)
    assert full == pytest.approx(min(100_000 * 2 / (GBP_PER_BP * 21), 50))
    assert kelly_target(0.2, 1.0, 100_000, 1.0) == pytest.approx(
        100_000 * 0.2 / (GBP_PER_BP * 21)
    )
    assert abs(kelly_target(0.2, 2.0, 100_000, 1.0)) < abs(
        kelly_target(0.2, 1.0, 100_000, 1.0)
    )
    assert kelly_target(-50, 1.0, 100_000, 1.0) == -50


def panel(marks, contracts):
    index = pd.bdate_range("2020-01-01", periods=len(marks) - 1)
    return pd.DataFrame(
        {
            "exit": index + pd.offsets.BDay(1),
            "contract_id": contracts,
            "entry_mark": marks[:-1],
            "exit_mark": marks[1:],
        },
        index=index,
    )


def test_kelly_book_charges_rolls_and_final_exit():
    p = panel([99.0, 99.01, 99.02, 99.03], ["a", "a", "b"])
    mean = pd.Series(0.2, index=p.index)
    vol = pd.Series(1.0, index=p.index)
    book = kelly_book(p, mean, vol, fraction=1.0, start=100_000)
    n = int(100_000 * 0.2 / (GBP_PER_BP * 21))
    assert (book.contracts == n).all()
    assert book.traded.tolist() == [n, 0, 2 * n]
    per_side = (12.5 + 2) / 2
    assert book.cost_gbp.sum() == pytest.approx((3 * n + n) * per_side)
    assert book.gross_gbp.iloc[0] == pytest.approx(n * 0.01 * 2500)


def test_volatility_and_macro_state_are_causal():
    changes = pd.Series(np.r_[np.ones(100), np.full(50, 10.0)])
    vol = ewma_volatility(changes)
    assert vol.iloc[:100].eq(1).all() and vol.iloc[100] > 1
    obs = pd.DataFrame(
        {
            "series": "cpi",
            "period": ["2020-01", "2020-02"],
            "period_end": ["2020-01-31", "2020-02-29"],
            "value": [1.0, 2.0],
            "available_at": ["2021-01-01T00:00:00+00:00"] * 2,
        }
    )
    # A 45-day lag after each month end, since the archive vintage came later.
    state = macro_state(
        first_releases(obs),
        pd.to_datetime(["2020-03-15", "2020-03-17", "2020-04-14"]),
    )
    assert np.isnan(state.cpi_level.iloc[0])
    assert state.cpi_level.iloc[1:].tolist() == [1.0, 2.0]
