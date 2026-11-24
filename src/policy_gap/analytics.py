"""Explicit rate conventions, simple benchmarks and financial accounting."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd


def discount(rate: float, maturity: float) -> float:
    """Continuously compounded annual decimal zero rate, maturity in years."""
    if not math.isfinite(rate) or not math.isfinite(maturity) or maturity < 0:
        raise ValueError("Finite rate and nonnegative maturity required")
    return math.exp(-rate * maturity)


def forward(z1: float, t1: float, z2: float, t2: float) -> float:
    """Annual decimal continuously compounded interval forward, NOT instantaneous."""
    if not all(math.isfinite(x) for x in (z1, t1, z2, t2)) or not 0 <= t1 < t2:
        raise ValueError("Require finite rates and 0 <= t1 < t2")
    return (z2 * t2 - z1 * t1) / (t2 - t1)


def bond_price(
    yield_rate: float,
    coupon_rate: float,
    years: int,
    face: float = 100,
    frequency: int = 2,
) -> float:
    """Regular coupon bond at coupon date, nominal annual yield compounded frequency.

    No accrued interest, stub periods, ex-dividend or actual gilt calendar support.
    Do not use this educational pricer for executable gilt quotations.
    """
    if (
        frequency <= 0
        or years <= 0
        or int(years * frequency) != years * frequency
        or face <= 0
    ):
        raise ValueError("Positive regular schedule required")
    if (
        not all(math.isfinite(x) for x in (yield_rate, coupon_rate, face))
        or yield_rate <= -frequency
    ):
        raise ValueError("Invalid bond inputs")
    n = int(years * frequency)
    return sum(
        (face * coupon_rate / frequency + (face if j == n else 0))
        / (1 + yield_rate / frequency) ** j
        for j in range(1, n + 1)
    )


def bond_risk(y: float, coupon: float, years: int) -> dict:
    price = bond_price(y, coupon, years)
    down, up = (
        bond_price(y - 0.0001, coupon, years),
        bond_price(y + 0.0001, coupon, years),
    )
    return {
        "price": price,
        "dv01": (down - up) / 2,
        "convexity": (down + up - 2 * price) / (price * 0.0001**2),
    }


def dv01_neutral(first_dv01: float, second_dv01: float, first_units: float) -> float:
    if (
        not all(math.isfinite(x) for x in (first_dv01, second_dv01, first_units))
        or min(first_dv01, second_dv01) <= 0
    ):
        raise ValueError("Positive finite instrument DV01 required")
    return -first_units * first_dv01 / second_dv01


def net_pnl(
    units: float,
    entry: float,
    exit: float,
    cashflows: float,
    financing: float,
    cost: float,
) -> float:
    if financing < 0 or cost < 0:
        raise ValueError(
            "Financing and total round-trip cost must be nonnegative cash charges"
        )
    return units * (exit - entry + cashflows) - financing - cost


def taylor(
    inflation: float,
    output_gap: float,
    real_neutral: float,
    target: float = 2,
    phi_pi: float = 0.5,
    phi_x: float = 0.5,
) -> float:
    """All inputs percent units. Conditional sensitivity rule, not welfare optimum."""
    if not all(
        math.isfinite(x)
        for x in (inflation, output_gap, real_neutral, target, phi_pi, phi_x)
    ):
        raise ValueError("Finite rule inputs required")
    return real_neutral + inflation + phi_pi * (inflation - target) + phi_x * output_gap


def categorical_scores(probabilities: list[float], outcome: int) -> dict:
    p = np.asarray(probabilities, dtype=float)
    if (
        p.ndim != 1
        or not np.isfinite(p).all()
        or (p < 0).any()
        or not np.isclose(p.sum(), 1)
        or not 0 <= outcome < len(p)
    ):
        raise ValueError("Invalid probability distribution or outcome")
    return {
        "brier": float(np.sum((p - np.eye(len(p))[outcome]) ** 2)),
        "log_loss": float(-np.log(max(p[outcome], 1e-15))),
    }


def forecast(train: np.ndarray, method: str) -> float:
    if len(train) < 3 or not np.isfinite(train).all():
        raise ValueError("Need at least three finite training values")
    if method == "unchanged":
        return float(train[-1])
    if method == "mean":
        return float(train.mean())
    if method != "ar1":
        raise ValueError("Unknown model")
    x = np.column_stack([np.ones(len(train) - 1), train[:-1]])
    beta = np.linalg.lstsq(x, train[1:], rcond=None)[0]
    return float(np.array([1, train[-1]]) @ beta)


def retrospective_diagnostic(values: pd.Series, minimum: int) -> pd.DataFrame:
    """Chronological expanding training, latest-vintage targets; NOT real-time evidence."""
    rows = []
    a = values.to_numpy(dtype=float)
    for i in range(minimum, len(a)):
        for method in ("unchanged", "mean", "ar1"):
            f = forecast(a[:i], method)
            rows.append(
                {
                    "period": str(values.index[i]),
                    "model": method,
                    "actual": a[i],
                    "forecast": f,
                    "error": a[i] - f,
                    "mode": "LATEST_VINTAGE_DIAGNOSTIC_NOT_REAL_TIME",
                }
            )
    return pd.DataFrame(rows)
