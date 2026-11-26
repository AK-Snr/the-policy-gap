"""Regressions for timing, interval inversion and market accounting."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from policy_gap.causal_identification import (
    hac_cross,
    iv_estimate,
    quadratic_acceptance,
)
from policy_gap.strengthening import monthly_event_sum
from policy_gap.strengthening_forecasts import (
    eligible_history,
    guard_candidates,
    robust_weights,
)
from policy_gap.strengthening_market import audited_bars, sonia_event_study


def test_month_with_missing_event_is_distinct_from_month_without_event():
    span = pd.period_range("2024-01", "2024-03", freq="M")
    keys = pd.PeriodIndex([span[0], span[0], span[2]])
    scheduled = pd.Series(1, index=keys).groupby(level=0).sum()
    shocks = pd.Series([0.15, np.nan, -0.10], index=keys)
    result = monthly_event_sum(shocks, scheduled, span)
    assert result.isna().iloc[0]
    np.testing.assert_allclose(result.iloc[1:].to_numpy(), [0.0, -0.10])


def test_missing_months_preserve_calendar_hac_lags():
    values = np.array([1.0, 2.0, 4.0])
    months = np.array([610, 611, 613])
    assert hac_cross(values, values, 1, months) == pytest.approx(23.0)
    assert hac_cross(values, values, 1) == pytest.approx(31.0)


def test_exact_anderson_rubin_keeps_unbounded_and_bounded_sets():
    assert quadratic_acceptance(-1, 0, 1) == [(None, -1.0), (1.0, None)]
    assert quadratic_acceptance(1, 0, -1) == [(-1.0, 1.0)]
    assert quadratic_acceptance(0, 0, 1) == []
    rng = np.random.default_rng(18)
    z = rng.normal(size=250)
    policy = z + rng.normal(size=250)
    outcomes = -2 * policy + rng.normal(size=250)
    result = iv_estimate(
        outcomes,
        policy,
        z,
        np.ones((250, 1)),
        3,
        np.linspace(-10, 10, 801),
        periods=np.arange(250),
    )
    lo, hi = json.loads(result["ar95_exact_segments"])[0]
    assert lo < -2 < hi < 0
    approx = json.loads(result["ar95_segments"])[0]
    assert lo <= approx["lower"] <= lo + 0.025
    assert hi - 0.025 <= approx["upper"] <= hi


def test_stack_history_uses_available_labels_and_unique_target_periods():
    labels = pd.DataFrame(
        {
            "period": ["2024Q1", "2024Q1", "2024Q2", "2024Q3"],
            "available": pd.to_datetime(
                ["2024-04-20", "2024-04-20", "2024-07-15", "2024-10-15"], utc=True
            ),
        },
        index=pd.to_datetime(
            ["2024-01-02", "2024-02-02", "2024-04-02", "2024-07-02"], utc=True
        ),
    )
    train = eligible_history(labels, pd.Timestamp("2024-06-30", tz="UTC"))
    assert train.index.tolist() == [pd.Timestamp("2024-02-02", tz="UTC")]
    x = np.tile([1.0, 5.0, 8.0], (20, 1))
    weights = robust_weights(x, np.ones(20))
    assert weights[0] == pytest.approx(0.6)
    assert np.sum(weights) == pytest.approx(1.0)
    guarded = guard_candidates(np.array([0.4, 0.4, 0.4, 0.4, -175.0]))
    np.testing.assert_allclose(guarded, [0.4, 0.4, 0.4, 0.4, 0.25])


def test_bad_or_untraded_bars_are_preserved_and_ineligible():
    source = {
        "time": ["2025-02-04T07:00Z", "2025-02-05T07:00Z", "2025-02-06T07:00Z"],
        "open": [90, 90, 90],
        "high": [91, 91, 91],
        "low": [89, 89, 89],
        "close": [90, 92, 90],
        "volume": [1, 10, 0],
    }
    bars = audited_bars(source, 1)
    assert bars.eligible_bar.tolist() == [True, False, False]
    assert bars.exception.tolist() == [
        "",
        "ohlc_inconsistent",
        "nonpositive_reported_volume",
    ]


def test_futures_signal_uses_earlier_price_and_setup_never_rolls_on_missing_data():
    event = "2025-02-06T12:00:00+00:00"
    dates = ["2025-02-04", "2025-02-05", "2025-02-06"]
    contracts = pd.DataFrame(
        {
            "contract_id": [1, 2],
            "contract_month": ["202503", "202506"],
            "family": ["sonia_3m"] * 2,
        }
    )
    bars = pd.DataFrame(
        {
            "contract_id": [1] * 3 + [2] * 3,
            "session_date": dates * 2,
            "close": [96.3, 96.4, 96.5, 96.3, 97, 98],
            "eligible_bar": [True] * 6,
        }
    )
    decisions = pd.DataFrame(
        {
            "event": [event],
            "prior_rate": [4.0],
            "feature_available_at": ["2025-02-01T00:00:00Z"],
            "latest_extra_feature_available_at": ["2025-02-02T00:00:00Z"],
            "growth_latest_available_at": ["2025-02-03T00:00:00Z"],
        }
    )
    pred = pd.DataFrame(
        {
            "event": [event],
            "cut": [0.2],
            "hold": [0.7],
            "hike": [0.1],
            "training_last_event": ["2024-12-19T12:00:00Z"],
        }
    )
    bank = pd.DataFrame({"DATE": ["03 Feb 2025"], "IUDBEDR": [4.0]})
    result = sonia_event_study(
        bars, contracts, decisions, pred, pd.DatetimeIndex(dates), bank
    )
    t = result["futures_event_trades"]
    trade = t[(t.strategy == "policy_gap") & (t.spread_ticks == 1)].iloc[0]
    assert trade.contract_id == 1 and trade.direction == -1
    assert trade.gross_pnl_gbp == pytest.approx(-250.0)
    assert trade.net_pnl_gbp == pytest.approx(-264.5)
    bars.loc[1, "eligible_bar"] = False
    with pytest.raises(ValueError, match="No named-contract"):
        sonia_event_study(
            bars, contracts, decisions, pred, pd.DatetimeIndex(dates), bank
        )


def test_computed_signal_replay_timing_and_probability_invariants():
    path = (
        Path(__file__).resolve().parents[1]
        / "outputs/strengthening/tables/signal_time_mpc_predictions.csv"
    )
    if not path.exists():
        pytest.skip("The strengthening study has not run")
    f = pd.read_csv(path)
    times = pd.to_datetime(f.signal_cutoff, utc=True)
    for col in (
        "training_last_event",
        "feature_available_at",
        "latest_extra_feature_available_at",
        "growth_latest_available_at",
    ):
        assert (pd.to_datetime(f[col], utc=True, format="mixed") <= times).all(), col
    assert (times < pd.to_datetime(f.event, utc=True)).all()
    assert (f[["cut", "hold", "hike"]] >= 0).all().all()
    np.testing.assert_allclose(f[["cut", "hold", "hike"]].sum(axis=1), 1.0)
