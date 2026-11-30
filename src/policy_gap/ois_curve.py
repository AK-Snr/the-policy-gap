"""Small compatible zero/forward curve utilities.

This module handles zero rates and forwards only. It does not infer a policy
endpoint from Treasury yields, SOFR observations or futures prices.
"""

from __future__ import annotations

import math

import numpy as np


def validate_zero_curve(maturities: np.ndarray, zero_rates: np.ndarray) -> None:
    maturities = np.asarray(maturities, dtype=float)
    zero_rates = np.asarray(zero_rates, dtype=float)
    if maturities.ndim != 1 or zero_rates.ndim != 1 or len(maturities) != len(zero_rates):
        raise ValueError("Maturities and zero rates must be equal one-dimensional arrays")
    if len(maturities) < 2:
        raise ValueError("At least two curve points are required")
    if not np.isfinite(maturities).all() or not np.isfinite(zero_rates).all():
        raise ValueError("Curve values must be finite")
    if (maturities <= 0).any() or np.any(np.diff(maturities) <= 0):
        raise ValueError("Maturities must be positive and strictly increasing")


def continuously_compounded_forward(
    maturities: np.ndarray,
    zero_rates: np.ndarray,
) -> np.ndarray:
    validate_zero_curve(maturities, zero_rates)
    maturities = np.asarray(maturities, dtype=float)
    zero_rates = np.asarray(zero_rates, dtype=float)
    forwards = np.empty(len(maturities))
    forwards[0] = zero_rates[0]
    forwards[1:] = (
        zero_rates[1:] * maturities[1:] - zero_rates[:-1] * maturities[:-1]
    ) / np.diff(maturities)
    return forwards


def horizon_forward(
    maturities: np.ndarray,
    zero_rates: np.ndarray,
    start: float,
    end: float,
) -> float:
    validate_zero_curve(maturities, zero_rates)
    if not all(math.isfinite(x) for x in (start, end)) or not 0 <= start < end:
        raise ValueError("Require finite 0 <= start < end")
    maturities = np.asarray(maturities, dtype=float)
    zero_rates = np.asarray(zero_rates, dtype=float)
    if start > maturities[-1] or end > maturities[-1]:
        raise ValueError("Horizon is outside the supplied zero curve")
    z_start = float(np.interp(start, maturities, zero_rates))
    z_end = float(np.interp(end, maturities, zero_rates))
    return float((z_end * end - z_start * start) / (end - start))
