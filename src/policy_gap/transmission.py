"""Conditional local projections; causal identification is explicitly not asserted."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import t as student_t


def hac_ols(x: np.ndarray, y: np.ndarray, lags: int) -> tuple[np.ndarray, np.ndarray]:
    n, k = x.shape
    if n <= k + 5 or np.linalg.matrix_rank(x) < k:
        raise ValueError("Insufficient or singular local projection")
    inverse = np.linalg.inv(x.T @ x)
    beta = inverse @ x.T @ y
    u = y - x @ beta
    scores = x * u[:, None]
    meat = scores.T @ scores
    for lag in range(1, min(lags, n - 1) + 1):
        gamma = scores[lag:].T @ scores[:-lag]
        meat += (1 - lag / (lags + 1)) * (gamma + gamma.T)
    variance = inverse @ meat @ inverse * n / (n - k)
    return beta, np.sqrt(np.maximum(np.diag(variance), 0))


def local_projections(
    current: pd.DataFrame, events: pd.DataFrame, cutoff: str
) -> pd.DataFrame:
    # Latest-vintage outcomes: transparent retrospective associations, not real-time forecasts.
    events = events.copy()
    events["Datetime"] = pd.to_datetime(events.Datetime, utc=True)
    events = events[events.Datetime < pd.Timestamp(cutoff, tz="UTC")]
    rows = []
    for series, freq, horizons in [("cpi", "M", range(7)), ("gdp", "Q", range(5))]:
        f = current[current.series == series].copy()
        f.index = pd.PeriodIndex(f.period, freq=freq)
        y = f.value.sort_index()
        y = y[y.index.to_timestamp() < pd.Timestamp(cutoff)]
        factors = events[["Target", "Path", "QE"]].copy()
        factors.index = events.Datetime.dt.tz_localize(None).dt.to_period(freq)
        # Missing periods represent no events only within documented event coverage.
        factors = factors.groupby(level=0).sum(min_count=1)
        start = events.Datetime.min().tz_localize(None).to_period(freq)
        end = events.Datetime.max().tz_localize(None).to_period(freq)
        factors = factors.reindex(pd.period_range(start, end, freq=freq), fill_value=0)
        for h in horizons:
            dependent = y.shift(-h) - y.shift(1)
            sample = pd.concat(
                [dependent.rename("dependent"), y.shift(1).rename("lag_y"), factors],
                axis=1,
            ).dropna()
            x = np.column_stack(
                [
                    np.ones(len(sample)),
                    sample[["lag_y", "Target", "Path", "QE"]].to_numpy(),
                ]
            )
            target = sample.dependent.to_numpy()
            beta, se = hac_ols(x, target, h + 1)
            critical = student_t.ppf(0.975, len(sample) - x.shape[1])
            for j, label in enumerate(["Target", "Path", "QE"], start=2):
                rows.append(
                    {
                        "series": series,
                        "horizon": h,
                        "horizon_unit": "month" if freq == "M" else "quarter",
                        "factor": label,
                        "coefficient": beta[j],
                        "lower95": beta[j] - critical * se[j],
                        "upper95": beta[j] + critical * se[j],
                        "n": len(sample),
                        "hac_lags": h + 1,
                        "interpretation": "CONDITIONAL_ASSOCIATION_NOT_IDENTIFIED_CAUSAL_EFFECT",
                    }
                )
    return pd.DataFrame(rows)
