import math

import numpy as np
import pandas as pd

from policy_gap.term_models import (
    GRID,
    Curves,
    backtest_overfitting,
    build_features,
    deflated_sharpe,
    filter_states,
    fit_state_space,
    hmm_fit,
    hmm_forecast,
    loadings,
    quarterly_start,
    trend_signal,
    walk_forward,
)


def synthetic_ois(days=1000, seed=3):
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2009-01-02", periods=days)
    maturities = np.arange(1, 61) / 12
    level = 2 + np.cumsum(rng.normal(0, 0.02, days))
    slope = -1 + np.cumsum(rng.normal(0, 0.01, days))
    frames = []
    for day, a, b in zip(dates, level, slope, strict=True):
        frames.append(
            pd.DataFrame(
                {
                    "date": day,
                    "maturity": maturities,
                    "spot_pct_cc": a + b * loadings(maturities)[:, 1],
                    "available_at": (day + pd.Timedelta(days=2)).tz_localize("UTC"),
                }
            )
        )
    return pd.concat(frames, ignore_index=True)


def flat_rates():
    return pd.Series([0.5], index=pd.to_datetime(["2008-01-01"]))


def test_loadings_start_at_level_and_slope():
    lam = loadings([0.0, 30.0])
    assert np.allclose(lam[0], [1, 1, 0])
    assert lam[1, 1] < 0.05 and lam[1, 2] < 0.05


def test_forward_on_flat_curve_matches_simple_compounding():
    ois = synthetic_ois(30)
    ois["spot_pct_cc"] = 4.0
    curves = Curves(ois)
    day = curves.dates[0]
    rate = curves.forward(0, day + pd.Timedelta(days=91), day + pd.Timedelta(days=182))
    span = 91 / 365
    assert math.isclose(rate, 100 * (math.exp(0.04 * span) - 1) / span, rel_tol=1e-12)


def test_kalman_recovers_noise_free_factors():
    rng = np.random.default_rng(1)
    beta = np.cumsum(rng.normal(0, 0.05, (400, 3)), axis=0) + [3, -1, 0.5]
    y = beta @ loadings(GRID).T + rng.normal(0, 1e-4, (400, len(GRID)))
    states = filter_states(fit_state_space(y), y)
    assert np.abs(states[50:] - beta[50:]).max() < 0.01


def test_markov_model_separates_regimes_and_projects_drift():
    rng = np.random.default_rng(7)
    regime = np.repeat([0, 1, 0, 1], 300)
    x = np.where(regime == 0, -2, 2) + rng.normal(0, 0.5, len(regime))
    fit = hmm_fit(x)
    assert np.allclose(np.sort(fit["mu"]), [-2, 2], atol=0.1)
    params = {"mu": np.array([1.0, -1.0]), "trans": np.eye(2)}
    assert hmm_forecast(params, np.array([1.0, 0.0])) == -21


def test_trend_signal_is_causal():
    rng = np.random.default_rng(2)
    changes = pd.Series(rng.normal(0, 1, 600))
    altered = changes.copy()
    altered.iloc[450:] += 50
    a, b = trend_signal(changes), trend_signal(altered)
    assert a.iloc[:450].equals(b.iloc[:450])
    assert a.iloc[400:450].notna().all()


def test_deflated_sharpe_penalises_noise_and_trials():
    rng = np.random.default_rng(4)
    noise = rng.normal(0, 1, 2000)
    strong = noise + 0.3
    assert deflated_sharpe(noise, 50)["deflated_sharpe"] < 0.5
    assert deflated_sharpe(strong, 50)["deflated_sharpe"] > 0.99
    assert (
        deflated_sharpe(noise + 0.05, 1000)["deflated_sharpe"]
        < deflated_sharpe(noise + 0.05, 50)["deflated_sharpe"]
    )


def test_overfitting_probability_is_zero_for_dominant_strategy():
    rng = np.random.default_rng(5)
    returns = pd.DataFrame(rng.normal(0, 1, (640, 4)))
    returns[0] += 1
    assert backtest_overfitting(returns)["pbo"] == 0


def test_quarterly_start_is_strictly_after_entry():
    assert quarterly_start(pd.Timestamp("2025-03-19")) == pd.Timestamp("2025-06-18")
    assert quarterly_start(pd.Timestamp("2025-03-18")) == pd.Timestamp("2025-03-19")


def test_walk_forward_ignores_curves_published_after_signal():
    ois = synthetic_ois()
    curves = Curves(ois)
    rates = flat_rates()
    signals = curves.dates[800:830]
    base = walk_forward(build_features(curves, rates), curves, rates, signals)
    changed = ois.copy()
    late = changed.date > signals[-1] - pd.Timedelta(days=1)
    changed.loc[late, "spot_pct_cc"] += 3
    curves2 = Curves(changed)
    moved = walk_forward(build_features(curves2, rates), curves2, rates, signals)
    assert len(base) == len(signals)
    pd.testing.assert_frame_equal(base, moved)


def test_proxy_panel_respects_its_date_window():
    from policy_gap.term_models import proxy_panel

    curves = Curves(synthetic_ois(300))
    first, end = curves.dates[100], curves.dates[150]
    panel = proxy_panel(curves, first, end)
    assert panel.index.min() == first
    assert panel.index.max() == curves.dates[149]
