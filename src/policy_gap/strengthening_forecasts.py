"""Matched forecast comparisons and development-only prospective selection."""

from __future__ import annotations

import json
from math import ceil

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from policy_gap.macro_lab import evaluation_sample
from policy_gap.uncertainty import residual_quantile

DEV = "pre_2023_development"
MODELS = (
    "persistence",
    "v2_development_choice",
    "equal_mean",
    "median",
    "trimmed_mean",
    "robust_stack",
    "guarded_stack",
)


def robust_weights(predictions: np.ndarray, actual: np.ndarray) -> np.ndarray:
    x, y = np.asarray(predictions, float), np.asarray(actual, float)
    n, k = x.shape
    if k < 2 or y.shape != (n,) or not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError("Finite matched multi-model training examples required")
    equal = np.full(k, 1 / k)
    if n < 12:
        return equal
    scale = max(float(np.median(np.abs(x - y[:, None]))), 0.05)
    errors = (x - y[:, None]) / scale

    def objective(weights):
        r = errors @ weights
        loss = np.where(np.abs(r) <= 1, 0.5 * r**2, np.abs(r) - 0.5).mean()
        return float(loss + 0.1 * np.sum((weights - equal) ** 2))

    def gradient(weights):
        return errors.T @ np.clip(errors @ weights, -1, 1) / n + 0.2 * (weights - equal)

    fit = minimize(
        objective,
        equal,
        jac=gradient,
        method="SLSQP",
        bounds=[(0, 0.6)] * k,
        constraints={
            "type": "eq",
            "fun": lambda w: w.sum() - 1,
            "jac": lambda w: np.ones(k),
        },
        options={"ftol": 1e-10, "maxiter": 300},
    )
    if not fit.success:
        raise ValueError("Forecast stack did not converge: " + fit.message)
    return fit.x


def guard_candidates(values: np.ndarray) -> np.ndarray:
    """Limit a divergent candidate using only forecasts available at that origin."""
    values = np.asarray(values, float)
    median = np.median(values, axis=-1, keepdims=True)
    mad = np.median(np.abs(values - median), axis=-1, keepdims=True)
    radius = 3 * np.maximum(1.4826 * mad, 0.05)
    return np.clip(values, median - radius, median + radius)


def fit_stacks(
    x: pd.DataFrame, training: pd.DataFrame
) -> tuple[np.ndarray, np.ndarray]:
    predictions = x.loc[training.index].to_numpy()
    actual = training.actual.to_numpy()
    return robust_weights(predictions, actual), robust_weights(
        guard_candidates(predictions), actual
    )


def combined_values(
    row: pd.Series, weights: np.ndarray, guarded: np.ndarray, v2_model: str
) -> dict[str, float]:
    values = row.to_numpy(float)
    trim = len(values) // 5
    sorted_values = np.sort(values)
    return {
        "persistence": float(row["unchanged"]),
        "v2_development_choice": float(row[v2_model]),
        "equal_mean": float(values.mean()),
        "median": float(np.median(values)),
        "trimmed_mean": float(sorted_values[trim : len(values) - trim].mean()),
        "robust_stack": float(values @ weights),
        "guarded_stack": float(guard_candidates(values) @ guarded),
    }


def eligible_history(labels: pd.DataFrame, origin: pd.Timestamp) -> pd.DataFrame:
    eligible = labels[(labels.index < origin) & (labels.available <= origin)]
    return eligible[~eligible.period.duplicated(keep="last")].tail(36)


def combine_forecasts(
    forecasts: pd.DataFrame, current: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    forecasts = forecasts.assign(sample=evaluation_sample(forecasts))
    rows, audit, live = [], [], []
    for (series, horizon), group in forecasts.groupby(["series", "horizon_months"]):
        f = group.assign(
            origin=pd.to_datetime(group.origin, utc=True, format="mixed"),
            available=pd.to_datetime(
                group.target_available_at, utc=True, format="mixed"
            ),
        )
        x = f.pivot(index="origin", columns="model", values="forecast").sort_index()
        fields = ["origin", "period", "actual", "available", "sample"]
        metadata = f[fields].drop_duplicates()
        if (
            x.isna().any().any()
            or metadata.origin.duplicated().any()
            or (metadata.available <= metadata.origin).any()
        ):
            raise ValueError(
                "Combinations require identical chronological target labels and matched model rows"
            )
        labels = metadata.set_index("origin").reindex(x.index)
        now = current[(current.series == series) & (current.horizon_months == horizon)]
        (v2_model,) = now.loc[now.selected_from_development, "model"]
        for origin, row in x.iterrows():
            training = eligible_history(labels, origin)
            weights, guarded = fit_stacks(x, training)
            label = labels.loc[origin]
            for name, value in combined_values(row, weights, guarded, v2_model).items():
                rows.append(
                    {
                        "series": series,
                        "horizon_months": horizon,
                        "model": name,
                        "origin": origin.isoformat(),
                        "period": label.period,
                        "forecast": value,
                        "actual": label.actual,
                        "error": value - label.actual,
                        "target_available_at": label.available.isoformat(),
                        "sample": label["sample"],
                    }
                )
            audit.append(
                {
                    "series": series,
                    "horizon_months": horizon,
                    "origin": origin.isoformat(),
                    "unique_training_targets": len(training),
                    "latest_training_target_available_at": training.available.max().isoformat()
                    if len(training)
                    else None,
                    "weights": json.dumps(
                        dict(zip(x.columns, weights.tolist(), strict=True))
                    ),
                    "guarded_weights": json.dumps(
                        dict(zip(x.columns, guarded.tolist(), strict=True))
                    ),
                }
            )
        (now_origin,) = pd.to_datetime(now.origin, utc=True).unique()
        (period,) = now.period.unique()
        training = eligible_history(labels, now_origin)
        weights, guarded = fit_stacks(x, training)
        now_values = now.set_index("model").forecast.reindex(x.columns)
        if not np.isfinite(now_values.to_numpy()).all():
            raise ValueError(
                "Current forecasts must match the historical candidate set"
            )
        for name, value in combined_values(
            now_values, weights, guarded, v2_model
        ).items():
            live.append(
                {
                    "series": series,
                    "horizon_months": horizon,
                    "model": name,
                    "period": period,
                    "origin": now_origin.isoformat(),
                    "forecast": value,
                    "stack_training_targets": len(training),
                    "v2_benchmark_model": v2_model,
                }
            )
    return pd.DataFrame(rows), pd.DataFrame(audit), pd.DataFrame(live)


def forecast_scores(combinations: pd.DataFrame) -> pd.DataFrame:
    """Make unique target periods, not repeated origins, the unit of comparison."""
    combinations = combinations.assign(sample=evaluation_sample(combinations))
    combinations = combinations[combinations["sample"] != "boundary_embargo"]
    rng = np.random.default_rng(20261126)
    rows = []
    for (series, horizon, sample), group in combinations.groupby(
        ["series", "horizon_months", "sample"]
    ):
        losses = (
            group.assign(absolute_error=group.error.abs())
            .groupby(["period", "model"])
            .absolute_error.mean()
            .unstack()
            .sort_index()
        )
        n = len(losses)
        block = min(
            max(4, ceil(horizon / (3 if series == "gdp" else 1)) + 1), max(1, n // 2)
        )
        indices = (
            rng.integers(n, size=(2000, ceil(n / block), 1)) + np.arange(block)
        ) % n
        indices = indices.reshape(2000, -1)[:, :n]
        for model in MODELS:
            f = group[group.model == model].error
            row = {
                "series": series,
                "horizon_months": horizon,
                "sample": sample,
                "model": model,
                "n_origins": len(f),
                "n_targets": n,
                "origin_weighted_mae": f.abs().mean(),
                "target_weighted_mae": losses[model].mean(),
                "origin_weighted_rmse": np.sqrt(np.mean(f**2)),
                "target_block_length": block,
            }
            for benchmark, prefix in (
                ("persistence", "persistence"),
                ("v2_development_choice", "v2"),
            ):
                difference = (losses[model] - losses[benchmark]).to_numpy()
                lo, hi = np.quantile(difference[indices].mean(axis=1), [0.025, 0.975])
                row.update(
                    {
                        f"delta_{prefix}_mae": difference.mean(),
                        f"delta_{prefix}_lower95": lo,
                        f"delta_{prefix}_upper95": hi,
                        f"skill_vs_{prefix}": 1
                        - losses[model].mean() / losses[benchmark].mean()
                        if losses[benchmark].mean() > 0
                        else np.nan,
                    }
                )
            rows.append(row)
    return pd.DataFrame(rows)


def prospective_forecasts(
    live: pd.DataFrame, scores: pd.DataFrame, combinations: pd.DataFrame
) -> pd.DataFrame:
    selected = []
    for (series, horizon), candidates in live.groupby(["series", "horizon_months"]):
        development = scores[
            (scores.series == series)
            & (scores.horizon_months == horizon)
            & (scores["sample"] == DEV)
        ]
        eligible = development[
            (development.n_targets >= 24)
            & (development.delta_persistence_upper95 < 0)
            & development.model.ne("guarded_stack")
        ]
        best = (
            eligible.sort_values(["target_weighted_mae", "model"]).iloc[0].model
            if len(eligible)
            else "persistence"
        )
        row = candidates[candidates.model == best].iloc[0].to_dict()
        history = combinations[
            (combinations.series == series)
            & (combinations.horizon_months == horizon)
            & (combinations.model == best)
        ].copy()
        history["available"] = pd.to_datetime(
            history.target_available_at, utc=True, format="mixed"
        )
        history["origin"] = pd.to_datetime(history.origin, utc=True, format="mixed")
        residuals = eligible_history(
            history.set_index("origin").sort_index(), pd.Timestamp(row["origin"])
        ).error
        for level in (0.80, 0.95):
            width = (
                residual_quantile(residuals.to_numpy(), level)
                if len(residuals) >= 24
                else np.nan
            )
            lo, hi = row["forecast"] - width, row["forecast"] + width
            row[f"lower{int(level * 100)}"], row[f"upper{int(level * 100)}"] = lo, hi
        row["calibration_targets"] = len(residuals)
        row["selection"] = (
            "pre_2023_lower_error" if len(eligible) else "persistence_fallback"
        )
        selected.append(row)
    return pd.DataFrame(selected)
