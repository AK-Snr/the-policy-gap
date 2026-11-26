"""Forecast chronology, conditional welfare and multi-leg cashflow regressions."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from policy_gap.communications import dictionary_counts
from policy_gap.macro_lab import (
    regular_history,
    regularised_predict,
    univariate_forecasts,
)
from policy_gap.normative_lab import optimise_policy, simulate_policy

ROOT = Path(__file__).resolve().parents[1]


def table(name):
    path = ROOT / "outputs/completion/tables" / (name + ".csv")
    if not path.is_file():
        pytest.skip("Run make study first")
    return pd.read_csv(path)


def test_seasonal_and_drift_forecasts_use_the_actual_horizon():
    index = pd.period_range("2010-01", periods=48, freq="M")
    y = pd.Series(np.arange(48.0), index=index)
    forecast = univariate_forecasts(y, pd.Period("2014-03", freq="M"))
    assert forecast["seasonal_naive"] == y.loc["2013-03"]
    assert forecast["arima_0_1_0_drift"] == 50
    assert forecast["unchanged"] == 47
    with pytest.raises(ValueError):
        univariate_forecasts(y, index[-1])


def test_histories_do_not_bridge_missing_calendar_periods():
    f = pd.DataFrame(
        {
            "series": ["cpi"] * 3,
            "period": ["2020-01", "2020-03", "2020-04"],
            "value": [1.0, 3.0, 4.0],
        }
    )
    y = regular_history(f, "cpi")
    assert y.index.tolist() == list(pd.period_range("2020-03", "2020-04", freq="M"))


def test_regularised_direct_models_have_training_only_location_scale():
    rng = np.random.default_rng(218)
    x = rng.normal(size=(100, 3))
    y = 3 + x @ np.array([2.0, -1.0, 0.0])
    row = np.array([0.5, 0.2, -0.1])
    for model in ("ridge_ar12", "elastic_net_ar12", "factor_bridge"):
        prediction = regularised_predict(x, y, row, model)
        changed_units = regularised_predict(x * 7 + 100, y, row * 7 + 100, model)
        assert np.isfinite(prediction)
        assert prediction == pytest.approx(changed_units, abs=1e-9)


def test_forecast_laboratory_has_matched_models_and_strict_chronology():
    f = table("macro_lab_forecasts")
    assert f.series.nunique() == 6 and f.model.nunique() == 11
    origins = pd.to_datetime(f.origin, utc=True)
    assert (pd.to_datetime(f.feature_latest_available_at, utc=True) <= origins).all()
    assert (
        pd.to_datetime(f.latest_training_target_available_at, utc=True) <= origins
    ).all()
    assert (pd.to_datetime(f.target_available_at, utc=True) > origins).all()
    assert (
        f.groupby(["series", "horizon_months", "origin"]).model.nunique().eq(11).all()
    )
    assert (
        np.isfinite(f.forecast).all()
        and not f.duplicated(["series", "model", "horizon_months", "origin"]).any()
    )
    scores = table("macro_lab_scores")
    assert (scores.unique_target_periods <= scores.n).all()
    bands = table("macro_lab_intervals")
    assert (
        pd.to_datetime(bands.latest_calibration_target_available_at, utc=True)
        <= pd.to_datetime(bands.origin, utc=True)
    ).all()
    assert (bands.lower <= bands.upper).all()


def test_current_forecast_choices_are_development_only():
    scores, current = table("macro_lab_scores"), table("macro_lab_current")
    best = (
        scores[scores["sample"] == "pre_2023_development"]
        .sort_values(["mae", "model"])
        .groupby(["series", "horizon_months"])
        .head(1)
    )
    chosen = current[current.selected_from_development]
    assert len(chosen) == 29
    actual = chosen.set_index(["series", "horizon_months"]).model.sort_index()
    expected = best.set_index(["series", "horizon_months"]).model.sort_index()
    pd.testing.assert_series_equal(actual, expected)
    assert (
        chosen[["forecast", "lower80", "upper80", "lower95", "upper95"]]
        .notna()
        .all()
        .all()
    )


def test_conditional_loss_minimum_respects_bounds_and_beats_unchanged():
    a = {
        "transmission_lag_quarters": 1,
        "demand_shock": 0.0,
        "supply_shock": 0.0,
        "shock_persistence": 0.5,
        "rho_x": 0.7,
        "sigma": 0.2,
        "rstar": 1.0,
        "rho_pi": 0.7,
        "kappa": 0.15,
        "lambda_output": 1.0,
        "gamma_smoothing": 0.5,
        "beta": 0.99,
    }
    rates, loss = optimise_policy(4.0, 0.0, 3.0, a)
    unchanged, _ = simulate_policy(np.full(12, 3.0), 4.0, 0.0, 3.0, a)
    assert np.all((rates >= 0) & (rates <= 15)) and loss <= unchanged + 1e-8
    f = table("normative_loss_sensitivity")
    assert f.scenario_id.nunique() == 216
    assert (f.loss_excess_over_conditional_minimum >= -1e-5).all()


def test_primary_benchmarks_reconcile_three_leg_costs_and_lagged_selection():
    f = table("primary_strategy_trades")
    assert f.strategy.nunique() == 3 and set(f.direction) == {-1, 1}
    accounting = (
        f.mark_to_market
        + f.coupon_cash_value_at_exit
        + f.coupon_receivable_at_exit
        + f.cash_financing
        - f.funding_charge
        - f.borrow_charge
        - f.spread_cost
    )
    np.testing.assert_allclose(accounting, f.net_pnl_currency, atol=1e-7)
    neutral = f[f.strategy != "front_end_duration"]
    assert neutral.sizing_net_dv01.abs().max() < 1e-8
    assert (f.gross_leverage <= 2).all()
    for _, group in f.groupby(["strategy", "direction", "entry_date"]):
        assert (
            np.diff(group.sort_values("halfspread_bp").net_pnl_currency) <= 1e-8
        ).all()
    selected = table("primary_strategy_selection")
    assert (
        pd.to_datetime(selected.source_date) < pd.to_datetime(selected.entry_date)
    ).all()


def test_communication_dictionary_preserves_word_boundaries_and_availability():
    count = dictionary_counts(
        "Inflation inflationary inflation. Financial stability and wage growth."
    )
    assert count["inflation"] == 2 and count["financial_stability"] == 1
    with pytest.raises(ValueError):
        dictionary_counts("1234")
    f = table("communication_indicators")
    assert len(f) == 4 and f.word_count.min() > 100
    assert (
        pd.to_datetime(f.conservative_available_at) > pd.to_datetime(f.published_at)
    ).all()
