import numpy as np
import pytest


def test_policy_gap_signs_and_uncertainty():
    from policy_gap.policy_gap import (
        consensus_gap,
        economic_policy_gap,
        market_pricing_gap,
        uncertainty_adjusted_gap,
    )

    assert economic_policy_gap(3.75, 2.5) == 1.25
    assert market_pricing_gap(3.75, 4.9) == pytest.approx(-1.15)
    assert consensus_gap(3.75, 4.0) == -0.25
    assert uncertainty_adjusted_gap(-1.15, 0.25)["gap_to_uncertainty"] == -4.6
    with pytest.raises(ValueError):
        uncertainty_adjusted_gap(1.0, -0.1)


def test_ois_curve_never_treats_overnight_as_policy_endpoint():
    from policy_gap.ois_curve import continuously_compounded_forward, horizon_forward

    maturities = np.array([1.0, 2.0, 5.0])
    zeros = np.array([0.03, 0.04, 0.045])
    forwards = continuously_compounded_forward(maturities, zeros)
    assert forwards.tolist() == pytest.approx([0.03, 0.05, 0.0483333333333])
    assert horizon_forward(maturities, zeros, 1.0, 2.0) == pytest.approx(0.05)
    with pytest.raises(ValueError):
        horizon_forward(maturities, zeros, 2.0, 2.0)


def test_reaction_function_bounds_and_finite_window():
    from policy_gap.reaction_function import (
        historical_average,
        persistence_benchmark,
        rolling_taylor_fit,
        taylor_recommendation,
    )

    policy = np.linspace(1.0, 5.0, 24)
    inflation_gap = np.linspace(-1.0, 2.0, 24)
    output_gap = np.linspace(-1.5, 1.5, 24)
    average = historical_average(policy)
    assert average["lower_95"] < average["estimate"] < average["upper_95"]
    assert persistence_benchmark(policy) == 5.0
    assert taylor_recommendation(3.0, 1.0, 1.0) == 6.0
    rolling = rolling_taylor_fit(policy, inflation_gap, output_gap, 12)
    assert len(rolling["inflation_weight"]) == 13
    with pytest.raises(ValueError):
        rolling_taylor_fit(policy, inflation_gap, output_gap, 2)


def test_pricing_facade_matches_reference_math():
    from policy_gap.pricing import (
        dv01_neutral_units,
        price_fixed_coupon_bond,
        risk_fixed_coupon_bond,
    )

    assert price_fixed_coupon_bond(0.04, 0.04, 10) == pytest.approx(100)
    risk = risk_fixed_coupon_bond(0.04, 0.04, 10)
    assert risk["dv01"] > 0
    assert dv01_neutral_units(risk["dv01"], risk["dv01"], 100) == -100
