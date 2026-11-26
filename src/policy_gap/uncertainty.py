"""Prequential residual intervals; time-series coverage is measured, never assumed."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd


def residual_quantile(errors: np.ndarray, coverage: float) -> float:
    if not 0 < coverage < 1:
        raise ValueError("Coverage must lie in (0,1)")
    errors = np.abs(np.asarray(errors, dtype=float))
    if not np.isfinite(errors).all() or not len(errors):
        raise ValueError("Finite residual history required")
    rank = math.ceil((len(errors) + 1) * coverage)
    if rank > len(errors):
        return float("inf")
    return float(np.sort(errors)[rank - 1])


def prequential_intervals(
    forecasts: pd.DataFrame, window: int = 36, minimum: int = 24
) -> tuple[pd.DataFrame, pd.DataFrame]:
    f = forecasts.copy()
    f["origin_time"] = pd.to_datetime(f.origin, utc=True)
    f["target_time"] = pd.to_datetime(f.target_available_at, utc=True)
    rows = []
    for (series, model), g in f.groupby(["series", "model"]):
        g = g.sort_values("origin_time")
        for row in g.itertuples():
            earlier = g[
                (g.origin_time < row.origin_time) & (g.target_time <= row.origin_time)
            ].tail(window)
            if len(earlier) < minimum:
                continue
            for coverage in (0.8, 0.95):
                q = residual_quantile(earlier.error.to_numpy(), coverage)
                rows.append(
                    {
                        "series": series,
                        "model": model,
                        "origin": row.origin,
                        "period": row.period,
                        "coverage_nominal": coverage,
                        "forecast": row.forecast,
                        "actual": row.actual,
                        "lower": row.forecast - q,
                        "upper": row.forecast + q,
                        "covered": abs(row.error) <= q,
                        "width": 2 * q,
                        "residual_n": len(earlier),
                        "latest_calibration_target_available_at": str(
                            earlier.target_time.max()
                        ),
                        "sample": "secondary_holdout"
                        if row.origin_time >= pd.Timestamp("2023-01-01T00:00Z")
                        else "development",
                        "interpretation": "ROLLING_RESIDUAL_INTERVAL_NO_EXCHANGEABILITY_GUARANTEE",
                    }
                )
    predictions = pd.DataFrame(rows)
    metrics = (
        predictions.groupby(["series", "model", "sample", "coverage_nominal"])
        .agg(
            n=("covered", "size"),
            empirical_coverage=("covered", "mean"),
            mean_width=("width", "mean"),
        )
        .reset_index()
    )
    return predictions, metrics
