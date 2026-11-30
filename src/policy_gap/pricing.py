"""Fixed-income pricing facade with explicit educational limitations."""

from __future__ import annotations

from policy_gap.analytics import bond_price, bond_risk, dv01_neutral


def price_fixed_coupon_bond(
    yield_rate: float,
    coupon_rate: float,
    years: int,
    face: float = 100,
    frequency: int = 2,
) -> float:
    return bond_price(yield_rate, coupon_rate, years, face, frequency)


def risk_fixed_coupon_bond(
    yield_rate: float,
    coupon_rate: float,
    years: int,
) -> dict[str, float]:
    return bond_risk(yield_rate, coupon_rate, years)


def dv01_neutral_units(
    first_dv01: float,
    second_dv01: float,
    first_units: float,
) -> float:
    return dv01_neutral(first_dv01, second_dv01, first_units)
