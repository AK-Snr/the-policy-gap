"""Chronological MPC probability research; no performance-directed parameter selection."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import logsumexp, softmax

from policy_gap.analytics import categorical_scores
from policy_gap.data import as_of

FEATURES = ["prior_rate", "inflation_gap", "growth", "inflation_momentum"]
CLASSES = ["cut", "hold", "hike"]


def macro_features(obs: pd.DataFrame, when: str, prior_rate: float) -> dict | None:
    rows = as_of(obs, when)
    cpi = rows[rows.series == "cpi"].sort_values("period")
    gdp = rows[rows.series == "gdp"].sort_values("period")
    if len(cpi) < 2 or gdp.empty:
        return None
    if pd.Period(cpi.period.iloc[-1], freq="M") - pd.Period(
        cpi.period.iloc[-2], freq="M"
    ) != pd.offsets.MonthEnd(1):
        raise ValueError("CPI momentum requires consecutive source periods")
    latest = pd.concat([cpi.tail(2), gdp.tail(1)])
    return {
        "prior_rate": float(prior_rate),
        "inflation_gap": float(cpi.value.iloc[-1] - 2),
        "growth": float(gdp.value.iloc[-1]),
        "inflation_momentum": float(cpi.value.iloc[-1] - cpi.value.iloc[-2]),
        "feature_available_at": str(
            pd.to_datetime(latest.available_at, utc=True).max()
        ),
    }


def decision_dataset(
    events: pd.DataFrame, bank: pd.DataFrame, obs: pd.DataFrame
) -> pd.DataFrame:
    bank = bank.sort_values("date")
    if bank.date.duplicated().any() or not np.isfinite(bank.rate).all():
        raise ValueError("Invalid Bank Rate observations")
    rows = []
    for event in events.loc[events.isMPC].itertuples():
        stamp = pd.Timestamp(event.Datetime)
        date = stamp.tz_localize(None).normalize()
        earlier = bank[bank.date < date]
        current = bank[bank.date == date]
        if earlier.empty or current.empty:
            raise ValueError(f"Bank Rate history missing around event {date}")
        prior = float(earlier.rate.iloc[-1])
        after = float(current.rate.iloc[-1])
        row = macro_features(obs, stamp.isoformat(), prior)
        if row is None:
            continue
        change = round(after - prior, 6)
        rows.append(
            {
                **row,
                "event": stamp.isoformat(),
                "post_rate": after,
                "change": change,
                "outcome": 0 if change < 0 else 2 if change > 0 else 1,
                "label_source": "UKMPD MPC date + official daily Bank Rate",
            }
        )
    result = pd.DataFrame(rows)
    if result.empty or result.event.duplicated().any():
        raise ValueError("Empty or duplicate MPC decisions")
    if (
        pd.to_datetime(result.feature_available_at, utc=True)
        >= pd.to_datetime(result.event, utc=True)
    ).any():
        raise ValueError("Features not strictly before decision")
    return result.sort_values("event").reset_index(drop=True)


class PolicyLogit:
    """Reference-category ridge multinomial logistic regression; standardise on fit only."""

    def fit(self, x: np.ndarray, y: np.ndarray) -> PolicyLogit:
        x = np.asarray(x, dtype=float)
        y = np.asarray(y, dtype=int)
        if (
            x.ndim != 2
            or len(x) != len(y)
            or len(x) < 3
            or not np.isfinite(x).all()
            or not np.isin(y, [0, 1, 2]).all()
        ):
            raise ValueError("Invalid policy model training data")
        self.mean = x.mean(axis=0)
        self.scale = np.maximum(x.std(axis=0), 1e-6)
        design = np.column_stack([np.ones(len(x)), (x - self.mean) / self.scale])
        target = np.eye(3)[y]

        def objective(flat):
            weights = flat.reshape(design.shape[1], 2)
            logits = np.column_stack([design @ weights, np.zeros(len(x))])
            prob = softmax(logits, axis=1)
            loss = np.sum(logsumexp(logits, axis=1) - np.sum(target * logits, axis=1))
            # Weak intercept regularisation prevents absent-class separation.
            penalty = np.full_like(weights, 2.0)
            penalty[0] = 0.1
            loss += 0.5 * np.sum(penalty * weights**2)
            grad = design.T @ (prob - target)[:, :2] + penalty * weights
            return float(loss), grad.ravel()

        fit = minimize(
            objective,
            np.zeros(design.shape[1] * 2),
            jac=True,
            method="L-BFGS-B",
            options={"maxiter": 500, "ftol": 1e-10},
        )
        if not fit.success:
            raise ValueError(f"Policy model optimisation failed: {fit.message}")
        self.weights = fit.x.reshape(design.shape[1], 2)
        return self

    def predict(self, x: np.ndarray) -> np.ndarray:
        x = np.atleast_2d(np.asarray(x, dtype=float))
        if not np.isfinite(x).all():
            raise ValueError("Nonfinite policy features")
        design = np.column_stack([np.ones(len(x)), (x - self.mean) / self.scale])
        return softmax(
            np.column_stack([design @ self.weights, np.zeros(len(x))]), axis=1
        )


def policy_validation(
    decisions: pd.DataFrame, cutoff: str, test_start: str | None = None
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    dev = decisions[
        pd.to_datetime(decisions.event, utc=True) < pd.Timestamp(cutoff, tz="UTC")
    ]
    rows = []
    for i in range(24, len(dev)):
        train = dev.iloc[:i]
        test = dev.iloc[i]
        if test_start is not None and pd.Timestamp(test.event) < pd.Timestamp(
            test_start, tz="UTC"
        ):
            continue
        model = PolicyLogit().fit(train[FEATURES].to_numpy(), train.outcome.to_numpy())
        predictions = {
            "macro_logit": model.predict(test[FEATURES].to_numpy(dtype=float))[0],
            "empirical": (np.bincount(train.outcome, minlength=3) + 0.5)
            / (len(train) + 1.5),
            "hold90": np.array([0.05, 0.9, 0.05]),
        }
        for name, p in predictions.items():
            rows.append(
                {
                    "event": test.event,
                    "model": name,
                    "outcome": int(test.outcome),
                    **dict(zip(CLASSES, p)),
                    **categorical_scores(p.tolist(), int(test.outcome)),
                    "training_last_event": train.event.iloc[-1],
                }
            )
    forecasts = pd.DataFrame(rows)
    if forecasts.empty:
        raise ValueError("Insufficient development decisions for policy validation")
    metrics = forecasts.groupby("model")[["brier", "log_loss"]].mean().reset_index()
    metrics["n"] = forecasts.groupby("model").size().to_numpy()
    reliability = []
    for name, g in forecasts.groupby("model"):
        for outcome, label in enumerate(CLASSES):
            bins = pd.cut(g[label], np.linspace(0, 1, 6), include_lowest=True)
            for interval, subset in g.groupby(bins, observed=True):
                reliability.append(
                    {
                        "model": name,
                        "class": label,
                        "bin": str(interval),
                        "n": len(subset),
                        "predicted": subset[label].mean(),
                        "observed": (subset.outcome == outcome).mean(),
                    }
                )
    return forecasts, metrics, pd.DataFrame(reliability)


def paired_bootstrap(forecasts: pd.DataFrame, seed: int) -> pd.DataFrame:
    """Circular five-decision blocks; uncertainty conditional on this small development sample."""
    rng = np.random.default_rng(seed)
    rows = []
    for score in ("brier", "log_loss"):
        pivot = forecasts.pivot(index="event", columns="model", values=score)
        for benchmark in ("empirical", "hold90"):
            d = (pivot.macro_logit - pivot[benchmark]).to_numpy()
            n = len(d)
            starts = rng.integers(0, n, size=(2000, (n + 4) // 5))
            indices = ((starts[:, :, None] + np.arange(5)) % n).reshape(2000, -1)[:, :n]
            draws = d[indices].mean(axis=1)
            rows.append(
                {
                    "score": score,
                    "benchmark": benchmark,
                    "mean_difference": d.mean(),
                    "lower95": np.quantile(draws, 0.025),
                    "upper95": np.quantile(draws, 0.975),
                    "interpretation": "Negative favours macro logit; development-only, no multiplicity correction",
                }
            )
    return pd.DataFrame(rows)


def project_paths(
    model: PolicyLogit,
    features: np.ndarray,
    history: pd.DataFrame,
    seed: int,
    count: int = 4000,
) -> np.ndarray:
    """Conditional 8-opportunity/year scenarios, not an official MPC calendar forecast."""
    rng = np.random.default_rng(seed)
    x = np.repeat(np.asarray(features, dtype=float)[None, :], count, axis=0)
    result = [x[:, 0].copy()]
    cuts = history.loc[history.change < 0, "change"].to_numpy()
    hikes = history.loc[history.change > 0, "change"].to_numpy()
    if len(cuts) == 0 or len(hikes) == 0:
        raise ValueError("Both move directions required for empirical size draws")
    for _ in range(8):
        p = model.predict(x)
        u = rng.random(count)
        move = np.where(
            u < p[:, 0],
            rng.choice(cuts, count),
            np.where(u < p[:, 0] + p[:, 1], 0, rng.choice(hikes, count)),
        )
        x[:, 0] += move
        result.append(x[:, 0].copy())
    return np.column_stack(result)


def interval_path_mean(
    paths: np.ndarray, start: float, end: float, basis_bp: float = 0
) -> np.ndarray:
    """Average piecewise policy rates over same horizons as OIS, annual decimal CC to pct.

    Policy rates are annual quoted overnight-rate proxy with daily compounding.
    This explicit conversion is a scenario convention, not SONIA daily accrual replication.
    """
    if not 0 <= start < end <= 1 or paths.shape[1] != 9 or np.any(paths <= -100):
        raise ValueError("Invalid policy interval/path")
    boundaries = np.arange(10) / 8
    weights = np.maximum(
        0, np.minimum(boundaries[1:9], end) - np.maximum(boundaries[:8], start)
    )
    cc = 100 * 365 * np.log1p((paths[:, :8] + basis_bp / 100) / 36500)
    return cc @ weights / (end - start)
