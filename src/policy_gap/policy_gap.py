"""Consistent policy-gap calculations and uncertainty checks."""

from __future__ import annotations

import math


def economic_policy_gap(expected_policy_pct: float, normative_policy_pct: float) -> float:
    return independent_minus_reference(
        expected_policy_pct,
        normative_policy_pct,
        "expected policy",
        "normative policy",
    )


def market_pricing_gap(expected_policy_pct: float, market_implied_pct: float) -> float:
    return independent_minus_reference(
        expected_policy_pct,
        market_implied_pct,
        "expected policy",
        "market-implied policy",
    )


def consensus_gap(expected_policy_pct: float, consensus_pct: float) -> float:
    return independent_minus_reference(
        expected_policy_pct,
        consensus_pct,
        "expected policy",
        "consensus",
    )


def independent_minus_reference(
    independent_pct: float,
    reference_pct: float,
    independent_name: str,
    reference_name: str,
) -> float:
    if not all(math.isfinite(x) for x in (independent_pct, reference_pct)):
        raise ValueError(f"Both {independent_name} and {reference_name} must be finite")
    return float(independent_pct - reference_pct)


def uncertainty_adjusted_gap(
    gap_pct: float,
    combined_uncertainty_pct: float,
) -> dict[str, float]:
    if not math.isfinite(gap_pct) or not math.isfinite(combined_uncertainty_pct):
        raise ValueError("Gap and uncertainty must be finite")
    if combined_uncertainty_pct < 0:
        raise ValueError("Combined uncertainty must be nonnegative")
    z = 0.0 if combined_uncertainty_pct == 0 else gap_pct / combined_uncertainty_pct
    return {
        "gap_pct": float(gap_pct),
        "uncertainty_pct": float(combined_uncertainty_pct),
        "gap_to_uncertainty": float(z),
    }
