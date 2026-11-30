"""Transparent policy-reaction functions for UK and US research."""

from __future__ import annotations

import math

import numpy as np


def historical_average(values: np.ndarray) -> dict[str, float]:
    if len(values) < 2 or not np.isfinite(values).all():
        raise ValueError("Need at least two finite policy observations")
    mean = float(np.mean(values))
    half_width = 1.96 * float(np.std(values, ddof=1)) / np.sqrt(len(values))
    return {
        "estimate": mean,
        "lower_95": mean - half_width,
        "upper_95": mean + half_width,
    }


def persistence_benchmark(values: np.ndarray) -> float:
    if len(values) < 2 or not np.isfinite(values).all():
        raise ValueError("Need at least two finite policy observations")
    return float(values[-1])


def taylor_recommendation(
    inflation: float,
    output_gap: float,
    neutral_real_rate: float,
    inflation_target: float = 2.0,
    inflation_weight: float = 1.5,
    output_weight: float = 0.5,
) -> float:
    inputs = (
        inflation,
        output_gap,
        neutral_real_rate,
        inflation_target,
        inflation_weight,
        output_weight,
    )
    if not all(math.isfinite(x) for x in inputs):
        raise ValueError("All Taylor-rule inputs must be finite")
    return float(
        neutral_real_rate
        + inflation
        + inflation_weight * (inflation - inflation_target)
        + output_weight * output_gap
    )


def rolling_taylor_fit(
    policy_rate: np.ndarray,
    inflation_gap: np.ndarray,
    output_gap: np.ndarray,
    window: int,
) -> dict[str, np.ndarray]:
    policy_rate = np.asarray(policy_rate, dtype=float)
    inflation_gap = np.asarray(inflation_gap, dtype=float)
    output_gap = np.asarray(output_gap, dtype=float)
    if (
        policy_rate.ndim != 1
        or len(policy_rate) != len(inflation_gap)
        or len(policy_rate) != len(output_gap)
        or window < 12
        or len(policy_rate) < window
    ):
        raise ValueError("Valid equal-length series and window of at least 12 required")
    if not np.isfinite(np.column_stack([policy_rate, inflation_gap, output_gap])).all():
        raise ValueError("Reaction-function inputs must be finite")

    estimates = []
    lower = []
    upper = []
    for end in range(window, len(policy_rate) + 1):
        x = np.column_stack(
            [
                np.ones(window),
                inflation_gap[end - window : end],
                output_gap[end - window : end],
            ]
        )
        y = policy_rate[end - window : end]
        beta, _residuals, rank, _ = np.linalg.lstsq(x, y, rcond=None)
        fitted = x @ beta
        residual = y - fitted
        if rank < 3 or len(residual) <= 3:
            estimates.append(np.nan)
            lower.append(np.nan)
            upper.append(np.nan)
            continue
        covariance = np.linalg.pinv(x.T @ x) * float(residual @ residual) / (len(y) - rank)
        se = float(np.sqrt(max(covariance[1, 1], 0)))
        estimates.append(float(beta[1]))
        lower.append(float(beta[1] - 1.96 * se))
        upper.append(float(beta[1] + 1.96 * se))
    return {
        "inflation_weight": np.asarray(estimates),
        "lower_95": np.asarray(lower),
        "upper_95": np.asarray(upper),
    }
