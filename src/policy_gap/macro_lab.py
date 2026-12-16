"""Chronological six-target, multi-horizon forecast comparisons.

All feature vectors are materialised from the information actually eligible at
their origin. Training labels must also be published before the fitting date.
No current-vintage history is substituted for past training feature vectors.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import norm

from policy_gap.data import as_of
from policy_gap.uncertainty import residual_quantile

TARGETS = ("cpi", "core", "services", "regular_pay", "gdp", "unemployment")
MODELS = (
    "unchanged",
    "historical_mean",
    "seasonal_naive",
    "moving_average_3",
    "ar1",
    "arima_0_1_0_drift",
    "ridge_ar12",
    "elastic_net_ar12",
    "ridge_bridge",
    "factor_bridge",
    "local_level_kalman",
)


def regular_history(frame: pd.DataFrame, series: str) -> pd.Series:
    f = frame[frame.series == series].sort_values("period")
    frequency = "Q" if series == "gdp" else "M"
    y = pd.Series(
        f.value.to_numpy(float), index=pd.PeriodIndex(f.period, freq=frequency)
    )
    if y.empty:
        return y
    y = y.reindex(pd.period_range(y.index.min(), y.index.max(), freq=frequency))
    gaps = np.flatnonzero(y.isna().to_numpy())
    return y.iloc[gaps[-1] + 1 :] if len(gaps) else y


def feature_vector(frame: pd.DataFrame, series: str, origin: pd.Timestamp) -> tuple:
    y = regular_history(frame, series)
    if len(y) < 24 or y.iloc[-24:].isna().any():
        raise ValueError("At least 24 consecutive, eligible observations required")
    bridge = []
    for other in TARGETS:
        f = frame[frame.series == other].sort_values("period")
        if f.empty:
            raise ValueError("Incomplete cross-series information set")
        last = f.iloc[-1]
        end = pd.Period(last.period, freq="Q" if other == "gdp" else "M").end_time
        age = (origin.tz_localize(None) - end).days / 30.4375
        bridge.extend([float(last.value), age])
    own = y.iloc[-12:].to_numpy()[::-1]
    return y, own, np.r_[own[:4], bridge]


def regularised_predict(
    x: np.ndarray, y: np.ndarray, row: np.ndarray, model: str
) -> float:
    """Training-only scaling; fixed penalties, no later-period tuning."""
    mean = x.mean(axis=0)
    scale = np.maximum(x.std(axis=0), 1e-8)
    a, b = (x - mean) / scale, (row - mean) / scale
    centre = y.mean()
    target = y - centre
    if model == "factor_bridge":
        _, _, rotation = np.linalg.svd(a, full_matrices=False)
        rotation = rotation[: min(2, len(rotation))].T
        a, b = a @ rotation, b @ rotation
    if model == "elastic_net_ar12":
        # Coordinate descent: mean squared loss/2 + .1*(.5*L1 + .25*L2).
        coef = np.zeros(a.shape[1])
        residual = target.copy()
        for _ in range(100):
            old = coef.copy()
            for j in range(a.shape[1]):
                residual += a[:, j] * coef[j]
                rho = a[:, j] @ residual / len(a)
                coef[j] = (
                    np.sign(rho)
                    * max(abs(rho) - 0.05, 0)
                    / (a[:, j] @ a[:, j] / len(a) + 0.05)
                )
                residual -= a[:, j] * coef[j]
            if np.max(np.abs(old - coef)) < 1e-7:
                break
    else:
        # Fixed ridge penalty .1 on the average-loss scale.
        coef = np.linalg.solve(
            a.T @ a + 0.1 * len(a) * np.eye(a.shape[1]), a.T @ target
        )
    return float(centre + b @ coef)


def univariate_forecasts(y: pd.Series, target: pd.Period) -> dict:
    values = y.dropna().to_numpy(float)
    last = float(values[-1])
    steps = target.ordinal - y.index[-1].ordinal
    if steps <= 0:
        raise ValueError("Forecast target must follow the latest observed period")
    season = 4 if y.index.freqstr.startswith("Q") else 12
    seasonal_period = target - season * int(np.ceil(steps / season))
    seasonal = float(y.loc[seasonal_period]) if seasonal_period in y.index else last
    design = np.column_stack([np.ones(len(values) - 1), values[:-1]])
    intercept, slope = np.linalg.lstsq(design, values[1:], rcond=None)[0]
    ar = last
    for _ in range(steps):
        ar = intercept + slope * ar
    # Local-level state-space filter; fixed Q/R=.25, diffuse initial P/R=100.
    state, variance = float(values[0]), 100.0
    for value in values[1:]:
        variance += 0.25
        gain = variance / (variance + 1)
        state += gain * (value - state)
        variance *= 1 - gain
    return {
        "unchanged": last,
        "historical_mean": float(np.mean(values)),
        "seasonal_naive": seasonal,
        "moving_average_3": float(np.mean(values[-3:])),
        "ar1": float(ar),
        "arima_0_1_0_drift": last + steps * float(np.mean(np.diff(values))),
        "local_level_kalman": state,
    }


def evaluation_sample(frame: pd.DataFrame) -> np.ndarray:
    """Keep crossing forecasts for real-time fitting but exclude them from scoring."""
    boundary = pd.Timestamp("2023-01-01", tz="UTC")
    origins = pd.to_datetime(frame.origin, utc=True, format="mixed")
    releases = pd.to_datetime(frame.target_available_at, utc=True, format="mixed")
    if origins.isna().any() or releases.isna().any() or (releases <= origins).any():
        raise ValueError("Each historical target needs a release after the forecast")
    return np.select(
        [releases < boundary, origins >= boundary],
        ["pre_2023_development", "secondary_2023_plus"],
        default="boundary_embargo",
    )


def forecast_lab(obs: pd.DataFrame, cutoff: str) -> dict[str, pd.DataFrame]:
    end = pd.Timestamp(cutoff)
    source = obs[obs.series.isin(TARGETS)].copy()
    source["available_time"] = pd.to_datetime(source.available_at, utc=True)
    source = source[source.available_time <= end]
    targets = (
        source.sort_values(["available_time", "vintage"])
        .drop_duplicates(["series", "period"], keep="first")
        .set_index(["series", "period"])
    )
    origins = list(
        pd.date_range("2015-11-30", end.tz_localize(None), freq="ME", tz="UTC")
    )
    origins = [
        d + pd.Timedelta(hours=23, minutes=59) for d in origins if d < end.normalize()
    ]
    origins.append(end)
    examples: dict[tuple[str, int], list[dict]] = {}
    output, live, exceptions = [], [], []
    for origin in origins:
        frame = as_of(source, origin.isoformat())
        for series in TARGETS:
            try:
                y, own, bridge = feature_vector(frame, series, origin)
            except ValueError as error:
                exceptions.append(
                    {
                        "origin": origin.isoformat(),
                        "series": series,
                        "reason": str(error),
                    }
                )
                continue
            horizons = (0, 3, 6, 12) if series == "gdp" else (0, 1, 3, 6, 12)
            for horizon in horizons:
                target = (
                    origin.tz_localize(None) + pd.DateOffset(months=horizon)
                ).to_period("Q" if series == "gdp" else "M")
                if target <= y.index[-1]:
                    continue
                key = (series, str(target))
                label = targets.loc[key] if key in targets.index else None
                # A target already observed by the forecast origin is not a forecast.
                if label is not None and label.available_time <= origin:
                    continue
                prior = examples.setdefault((series, horizon), [])
                train = [r for r in prior if r["target_available"] <= origin]
                if len(train) >= 36:
                    prediction = univariate_forecasts(y, target)
                    actuals = np.array([r["actual"] for r in train])
                    for model in (
                        "ridge_ar12",
                        "elastic_net_ar12",
                        "ridge_bridge",
                        "factor_bridge",
                    ):
                        field = "bridge" if "bridge" in model else "own"
                        x = np.array([r[field] for r in train])
                        prediction[model] = regularised_predict(
                            x, actuals, bridge if field == "bridge" else own, model
                        )
                    scale = float(y.diff(4 if series == "gdp" else 12).abs().mean())
                    for model, value in prediction.items():
                        row = {
                            "series": series,
                            "model": model,
                            "horizon_months": horizon,
                            "origin": origin.isoformat(),
                            "period": str(target),
                            "forecast": value,
                            "last_value": float(y.iloc[-1]),
                            "last_observation_period": str(y.index[-1]),
                            "training_n": len(train),
                            "latest_training_target_available_at": max(
                                r["target_available"] for r in train
                            ).isoformat(),
                            "feature_latest_available_at": str(
                                pd.to_datetime(frame.available_at, utc=True).max()
                            ),
                            "mase_scale": scale,
                            "target_grade": "EARLIEST_COLLECTED_ARCHIVE_ESTIMATE_NOT_GUARANTEED_FIRST_RELEASE",
                        }
                        if origin == end:
                            live.append(row)
                        elif label is not None:
                            output.append(
                                {
                                    **row,
                                    "actual": float(label.value),
                                    "target_available_at": label.available_time.isoformat(),
                                    "error": value - float(label.value),
                                }
                            )
                if label is not None:
                    prior.append(
                        {
                            "own": own,
                            "bridge": bridge,
                            "actual": float(label.value),
                            "target_available": label.available_time,
                        }
                    )
    f = pd.DataFrame(output)
    current = pd.DataFrame(live)
    interval_rows = []
    for (series, model, horizon), g in f.groupby(["series", "model", "horizon_months"]):
        g = g.sort_values("origin")
        for row in g.itertuples():
            earlier = g[
                (g.origin < row.origin) & (g.target_available_at <= row.origin)
            ].tail(36)
            if len(earlier) < 24:
                continue
            for level in (0.8, 0.95):
                q = residual_quantile(earlier.error.to_numpy(), level)
                alpha = 1 - level
                lo, hi = row.forecast - q, row.forecast + q
                qloss = ((alpha / 2) - float(row.actual < lo)) * (row.actual - lo)
                qloss += ((1 - alpha / 2) - float(row.actual < hi)) * (row.actual - hi)
                interval_rows.append(
                    {
                        "series": series,
                        "model": model,
                        "horizon_months": horizon,
                        "origin": row.origin,
                        "target_available_at": row.target_available_at,
                        "period": row.period,
                        "coverage_nominal": level,
                        "lower": lo,
                        "upper": hi,
                        "width": 2 * q,
                        "covered": abs(row.error) <= q,
                        "mean_endpoint_quantile_loss": qloss / 2,
                        "residual_n": len(earlier),
                        "latest_calibration_target_available_at": earlier.target_available_at.max(),
                    }
                )
        earlier = g[g.target_available_at <= cutoff].tail(36)
        ix = (
            (current.series == series)
            & (current.model == model)
            & (current.horizon_months == horizon)
        )
        for level in (0.8, 0.95):
            q = (
                residual_quantile(earlier.error.to_numpy(), level)
                if len(earlier) >= 24
                else np.nan
            )
            current.loc[ix, f"lower{int(level * 100)}"] = (
                current.loc[ix, "forecast"] - q
            )
            current.loc[ix, f"upper{int(level * 100)}"] = (
                current.loc[ix, "forecast"] + q
            )
        current.loc[ix, "calibration_n"] = len(earlier)
    f["sample"] = evaluation_sample(f)
    scored = f[f["sample"] != "boundary_embargo"]
    scores = []
    for (series, model, horizon, sample), g in scored.groupby(
        ["series", "model", "horizon_months", "sample"]
    ):
        scores.append(
            {
                "series": series,
                "model": model,
                "horizon_months": horizon,
                "sample": sample,
                "n": len(g),
                "unique_target_periods": g.period.nunique(),
                "mae": g.error.abs().mean(),
                "rmse": np.sqrt(np.mean(g.error**2)),
                "bias_forecast_minus_actual": g.error.mean(),
                "directional_accuracy": np.mean(
                    np.sign(g.forecast - g.last_value)
                    == np.sign(g.actual - g.last_value)
                ),
                "mase": (g.error.abs() / g.mase_scale.replace(0, np.nan)).mean(),
            }
        )
    bands = pd.DataFrame(interval_rows)
    bands["sample"] = evaluation_sample(bands)
    coverage = (
        bands[bands["sample"] != "boundary_embargo"]
        .groupby(["series", "model", "horizon_months", "sample", "coverage_nominal"])
        .agg(
            n=("covered", "size"),
            empirical_coverage=("covered", "mean"),
            mean_width=("width", "mean"),
            mean_endpoint_quantile_loss=("mean_endpoint_quantile_loss", "mean"),
        )
        .reset_index()
    )
    paired = []
    baseline = scored[scored.model == "unchanged"]
    for (series, model, horizon, sample), g in scored[
        scored.model != "unchanged"
    ].groupby(["series", "model", "horizon_months", "sample"]):
        b = baseline[
            (baseline.series == series)
            & (baseline.horizon_months == horizon)
            & (baseline["sample"] == sample)
        ]
        matched = g.merge(
            b[["origin", "error"]], on="origin", suffixes=("", "_benchmark")
        ).sort_values("origin")
        difference = (
            matched.error.abs().to_numpy() - matched.error_benchmark.abs().to_numpy()
        )
        n = len(difference)
        lag = min(max(horizon, 1), n - 1)
        centred = difference - difference.mean()
        variance = float(centred @ centred / n)
        for j in range(1, lag + 1):
            variance += 2 * (1 - j / (lag + 1)) * float(centred[j:] @ centred[:-j] / n)
        se = np.sqrt(max(variance, 0) / n)
        p = 2 * norm.sf(abs(difference.mean() / se)) if n >= 30 and se > 0 else np.nan
        paired.append(
            {
                "series": series,
                "model": model,
                "horizon_months": horizon,
                "sample": sample,
                "n": n,
                "mean_absolute_loss_difference": difference.mean(),
                "hac_lag_months": lag,
                "hac_standard_error": se,
                "normal_approx_two_sided_p": p,
                "interpretation": "EXPLORATORY_PAIRED_HAC_NOT_MULTIPLICITY_ADJUSTED",
            }
        )
    score_frame = pd.DataFrame(scores)
    development = score_frame[score_frame["sample"] == "pre_2023_development"]
    winner = (
        development.sort_values(["mae", "model"])
        .groupby(["series", "horizon_months"])
        .head(1)
    )
    selected = {(r.series, r.horizon_months): r.model for r in winner.itertuples()}
    current["selected_from_development"] = [
        selected[(r.series, r.horizon_months)] == r.model for r in current.itertuples()
    ]
    current["selection_metric"] = "PRE_2023_MAE_ONLY_SECONDARY_LATER_EVALUATION"
    return {
        "macro_lab_forecasts": f,
        "macro_lab_scores": score_frame,
        "macro_lab_intervals": bands,
        "macro_lab_coverage": coverage,
        "macro_lab_current": current,
        "macro_lab_loss_comparisons": pd.DataFrame(paired),
        "macro_lab_missingness": pd.DataFrame(exceptions),
    }
