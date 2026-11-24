"""Synthetic values below are isolated software fixtures, never empirical results."""

import math

import numpy as np
import pandas as pd
import pytest

from policy_gap.analytics import (
    bond_price,
    bond_risk,
    categorical_scores,
    discount,
    dv01_neutral,
    forecast,
    forward,
    net_pnl,
    taylor,
)
from policy_gap.data import as_of, ons_snapshot


def test_discount_forward_identity():
    assert discount(0.04, 0) == 1
    f = forward(0.03, 1, 0.04, 2)
    assert math.isclose(discount(0.04, 2), discount(0.03, 1) * discount(f, 1))
    assert discount(-0.01, 2) > 1
    with pytest.raises(ValueError):
        forward(0.03, 1, 0.04, 1)


def test_par_bond_and_zero_coupon_closed_form():
    assert bond_price(0.04, 0.04, 10) == pytest.approx(100)
    assert bond_price(0.04, 0, 5) == pytest.approx(100 / (1.02) ** 10)
    with pytest.raises(ValueError):
        bond_price(-2, 0.04, 5)


def test_risk_neutrality_and_convexity():
    a, b = bond_risk(0.04, 0.04, 2), bond_risk(0.04, 0.04, 10)
    assert a["dv01"] > 0 and b["dv01"] > a["dv01"]
    assert a["convexity"] > 0
    q = dv01_neutral(a["dv01"], b["dv01"], 1000)
    assert 1000 * a["dv01"] + q * b["dv01"] == pytest.approx(0, abs=1e-10)
    shock = 0.0001
    approx = -b["dv01"] * shock / 0.0001 + 0.5 * b["price"] * b["convexity"] * shock**2
    actual = bond_price(0.04 + shock, 0.04, 10) - b["price"]
    assert approx == pytest.approx(actual, abs=1e-9)


def test_accounting_long_short_costs():
    assert net_pnl(2, 100, 101, 1, 0.5, 0.2) == pytest.approx(3.3)
    assert net_pnl(-2, 100, 101, 1, 0.5, 0.2) == pytest.approx(-4.7)
    assert net_pnl(2, 100, 101, 1, 0.5, 0.4) < net_pnl(2, 100, 101, 1, 0.5, 0.2)


def test_rule_and_probability_scores():
    assert taylor(2, 0, 1) == 3
    assert categorical_scores([0.2, 0.6, 0.2], 1)["brier"] == pytest.approx(0.24)
    with pytest.raises(ValueError):
        categorical_scores([0.2, 0.2, 0.2], 1)
    with pytest.raises(ValueError):
        categorical_scores([float("nan"), 1], 1)


def test_forecast_training_only():
    a = np.arange(1.0, 11.0)
    assert forecast(a, "ar1") == pytest.approx(11)
    assert forecast(a, "unchanged") == 10
    with pytest.raises(ValueError):
        forecast(np.array([1, 2, float("nan")]), "ar1")


def test_vintage_revision_no_leakage():
    d = pd.DataFrame(
        [
            {
                "series": "gdp",
                "period": "2020Q1",
                "value": 1,
                "available_at": "2020-05-01T00:00Z",
                "vintage": "2020-05-01T00:00Z",
            },
            {
                "series": "gdp",
                "period": "2020Q1",
                "value": 2,
                "available_at": "2020-06-01T00:00Z",
                "vintage": "2020-06-01T00:00Z",
            },
        ]
    )
    assert as_of(d, "2020-04-01T00:00Z").empty
    assert as_of(d, "2020-05-15T00:00Z").value.item() == 1
    assert as_of(d, "2020-06-15T00:00Z").value.item() == 2
    with pytest.raises(ValueError):
        as_of(d, "2020-05-15")


def test_midnight_source_is_delayed_conservatively():
    d = {
        "description": {"releaseDate": "2020-02-01T00:00:00Z"},
        "months": [{"date": "2020 JAN", "value": "2"}],
    }
    f = ons_snapshot(d, "cpi", "fixture://synthetic", "2026-01-01T00:00Z")
    assert as_of(f, "2020-02-01T12:00Z").empty
    assert len(as_of(f, "2020-02-02T00:00Z")) == 1
    d["months"] *= 2
    with pytest.raises(ValueError):
        ons_snapshot(d, "cpi", "fixture://synthetic", "2026-01-01T00:00Z")


def test_source_revision_after_release_is_rejected():
    d = {
        "description": {"releaseDate": "2020-02-01T00:00:00Z"},
        "months": [
            {"date": "2020 JAN", "value": "2", "updateDate": "2020-03-01T00:00:00Z"}
        ],
    }
    with pytest.raises(ValueError, match="postdates"):
        ons_snapshot(d, "cpi", "fixture://synthetic", "2026-01-01T00:00Z")
