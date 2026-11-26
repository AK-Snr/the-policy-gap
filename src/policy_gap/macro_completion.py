"""Expanded archive-based policy models, ex-ante regimes and fair comparisons."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import norm

from policy_gap.analytics import categorical_scores
from policy_gap.behaviour import CLASSES, FEATURES, PolicyLogit, macro_features
from policy_gap.data import as_of

EXTRA = ["core_gap", "services_gap", "unemployment", "regular_pay_growth"]


def latest_growth_information(
    observations: pd.DataFrame, vintages: pd.DataFrame | None, when: str
) -> dict:
    current = as_of(observations, when)
    last = current[current.series == "gdp"].sort_values("period").iloc[-1]
    choice = {
        "growth_latest_available": float(last.value),
        "growth_latest_period": last.period,
        "growth_latest_available_at": last.available_at,
        "growth_latest_source": "ONS_PN2_RELEASE_ARCHIVE",
    }
    if vintages is not None:
        eligible = vintages[
            pd.to_datetime(vintages.available_at, utc=True) <= pd.Timestamp(when)
        ]
        if not eligible.empty:
            latest = eligible.sort_values(["available_at", "period"]).iloc[-1]
            if latest.period > last.period or (
                latest.period == last.period
                and pd.Timestamp(latest.available_at) > pd.Timestamp(last.available_at)
            ):
                choice = {
                    "growth_latest_available": float(latest.growth_pct),
                    "growth_latest_period": latest.period,
                    "growth_latest_available_at": latest.available_at,
                    "growth_latest_source": "ONS_REALTIME_GDP_MONTH_RESOLUTION",
                }
    return choice


def model_feature_names(name: str) -> list[str]:
    base = [
        "growth_latest_available"
        if feature == "growth" and "timely_gdp" in name
        else feature
        for feature in FEATURES
    ]
    return (
        base
        + ([] if name.startswith("base_") else EXTRA)
        + (["high_inflation", "weak_growth"] if name == "expanded_regime" else [])
    )


def expanded_decisions(
    decisions: pd.DataFrame,
    observations: pd.DataFrame,
    gdp_vintages: pd.DataFrame | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows = []
    audit = []
    for row in decisions.to_dict("records"):
        available = as_of(observations, row["event"])
        selected = []
        features = {}
        missing = []
        for series, key, offset in [
            ("core", "core_gap", 2),
            ("services", "services_gap", 2),
            ("unemployment", "unemployment", 0),
            ("regular_pay", "regular_pay_growth", 0),
        ]:
            f = available[available.series == series].sort_values("period")
            if f.empty:
                missing.append(series)
                continue
            last = f.iloc[-1]
            features[key] = float(last.value - offset)
            selected.append(last)
        if missing:
            audit.append(
                {
                    "event": row["event"],
                    "included": False,
                    "missing_series": ",".join(missing),
                }
            )
            continue
        latest = max(pd.Timestamp(x.available_at) for x in selected)
        if latest >= pd.Timestamp(row["event"]):
            raise ValueError("Expanded feature publication not before MPC decision")
        features.update(
            latest_growth_information(observations, gdp_vintages, row["event"])
        )
        features["high_inflation"] = float(row["inflation_gap"] > 1)
        features["weak_growth"] = float(row["growth"] < 0)
        regime = (
            ("high_inflation" if features["high_inflation"] else "moderate_inflation")
            + "_"
            + ("contracting" if features["weak_growth"] else "growing")
        )
        rows.append(
            {
                **row,
                **features,
                "regime": regime,
                "latest_extra_feature_available_at": latest.isoformat(),
            }
        )
        audit.append({"event": row["event"], "included": True, "missing_series": ""})
    return pd.DataFrame(rows), pd.DataFrame(audit)


def wilson(successes: int, n: int) -> tuple[float, float]:
    if n <= 0:
        return float("nan"), float("nan")
    z = norm.ppf(0.975)
    p = successes / n
    denom = 1 + z * z / n
    middle = (p + z * z / (2 * n)) / denom
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return float(middle - half), float(middle + half)


def compare_models(
    decisions: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    rows = []
    for i in range(24, len(decisions)):
        train = decisions.iloc[:i]
        test = decisions.iloc[i]
        empirical = (np.bincount(train.outcome, minlength=3) + 0.5) / (len(train) + 1.5)
        base = (
            PolicyLogit()
            .fit(train[FEATURES].to_numpy(), train.outcome.to_numpy())
            .predict(test[FEATURES].to_numpy(dtype=float))[0]
        )
        richer = (
            PolicyLogit()
            .fit(train[FEATURES + EXTRA].to_numpy(), train.outcome.to_numpy())
            .predict(test[FEATURES + EXTRA].to_numpy(dtype=float))[0]
        )
        regime_features = FEATURES + EXTRA + ["high_inflation", "weak_growth"]
        regime = (
            PolicyLogit()
            .fit(train[regime_features].to_numpy(), train.outcome.to_numpy())
            .predict(test[regime_features].to_numpy(dtype=float))[0]
        )
        predictions = {
            "base_common_sample": base,
            "expanded": richer,
            "expanded_empirical_50_50": 0.5 * (richer + empirical),
            "expanded_regime": regime,
            "empirical": empirical,
            "hold90": np.array([0.05, 0.9, 0.05]),
        }
        for candidate in ("base_timely_gdp", "expanded_timely_gdp"):
            names = model_feature_names(candidate)
            predictions[candidate] = (
                PolicyLogit()
                .fit(train[names].to_numpy(), train.outcome.to_numpy())
                .predict(test[names].to_numpy(dtype=float))[0]
            )
        predictions["expanded_timely_gdp_empirical_50_50"] = 0.5 * (
            predictions["expanded_timely_gdp"] + empirical
        )
        for model, p in predictions.items():
            rows.append(
                {
                    "event": test.event,
                    "model": model,
                    "outcome": int(test.outcome),
                    "regime": test.regime,
                    **dict(zip(CLASSES, p)),
                    **categorical_scores(p.tolist(), int(test.outcome)),
                    "training_last_event": train.event.iloc[-1],
                    "sample": "secondary_2023_plus"
                    if pd.Timestamp(test.event) >= pd.Timestamp("2023-01-01T00:00Z")
                    else "pre_2023_development",
                }
            )
    f = pd.DataFrame(rows)
    scores = (
        f.groupby(["sample", "model"])
        .agg(
            n=("outcome", "size"),
            brier=("brier", "mean"),
            log_loss=("log_loss", "mean"),
        )
        .reset_index()
    )
    reliability = []
    for (sample, model), g in f.groupby(["sample", "model"]):
        for c, label in enumerate(CLASSES):
            bins = pd.cut(g[label], np.linspace(0, 1, 6), include_lowest=True)
            for interval, h in g.groupby(bins, observed=True):
                count = int((h.outcome == c).sum())
                lo, hi = wilson(count, len(h))
                reliability.append(
                    {
                        "sample": sample,
                        "model": model,
                        "class": label,
                        "bin": str(interval),
                        "n": len(h),
                        "mean_predicted": h[label].mean(),
                        "observed": count / len(h),
                        "wilson_lower95": lo,
                        "wilson_upper95": hi,
                    }
                )
    transitions = pd.crosstab(
        decisions.regime.shift(1), decisions.regime, normalize="index"
    ).reset_index()
    return f, scores, pd.DataFrame(reliability), transitions


def score_uncertainty(forecasts: pd.DataFrame, seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for sample, frame in forecasts.groupby("sample"):
        for score in ("brier", "log_loss"):
            pivot = frame.pivot(index="event", columns="model", values=score)
            for model in [
                name for name in pivot.columns if name not in ("empirical", "hold90")
            ]:
                difference = (pivot[model] - pivot.empirical).to_numpy()
                n = len(difference)
                starts = rng.integers(0, n, size=(2000, (n + 4) // 5))
                ids = ((starts[:, :, None] + np.arange(5)) % n).reshape(2000, -1)[:, :n]
                draws = difference[ids].mean(axis=1)
                rows.append(
                    {
                        "sample": sample,
                        "model": model,
                        "score": score,
                        "mean_difference": difference.mean(),
                        "lower95": np.quantile(draws, 0.025),
                        "upper95": np.quantile(draws, 0.975),
                        "interpretation": "Exploratory paired comparison; not multiplicity-adjusted confirmatory evidence",
                    }
                )
    return pd.DataFrame(rows)


def current_probabilities(
    decisions: pd.DataFrame,
    observations: pd.DataFrame,
    bank: pd.DataFrame,
    cutoff: str,
    scores: pd.DataFrame,
    gdp_vintages: pd.DataFrame | None = None,
) -> pd.DataFrame:
    # Challenger selection uses pre-2023 development only. The old v1 holdout
    # has already been seen; secondary model results are labelled accordingly.
    candidates = scores[
        (scores["sample"] == "pre_2023_development")
        & scores.model.isin(
            [
                "expanded",
                "expanded_empirical_50_50",
                "expanded_regime",
                "expanded_timely_gdp",
                "expanded_timely_gdp_empirical_50_50",
            ]
        )
    ]
    selected = candidates.sort_values(["log_loss", "model"]).iloc[0].model
    rate = float(bank[bank.date < pd.Timestamp(cutoff).tz_localize(None)].rate.iloc[-1])
    base = macro_features(observations, cutoff, rate)
    available = as_of(observations, cutoff)
    for series, key, offset in [
        ("core", "core_gap", 2),
        ("services", "services_gap", 2),
        ("unemployment", "unemployment", 0),
        ("regular_pay", "regular_pay_growth", 0),
    ]:
        base[key] = float(
            available[available.series == series].sort_values("period").value.iloc[-1]
            - offset
        )
    base["high_inflation"] = float(base["inflation_gap"] > 1)
    base["weak_growth"] = float(base["growth"] < 0)
    base.update(latest_growth_information(observations, gdp_vintages, cutoff))
    features = model_feature_names(selected)
    model = PolicyLogit().fit(
        decisions[features].to_numpy(), decisions.outcome.to_numpy()
    )
    probability = model.predict(np.array([base[k] for k in features]))[0]
    if selected.endswith("empirical_50_50"):
        empirical = (np.bincount(decisions.outcome, minlength=3) + 0.5) / (
            len(decisions) + 1.5
        )
        probability = 0.5 * (probability + empirical)
    return pd.DataFrame(
        {
            "class": CLASSES,
            "probability": probability,
            "selected_from_development": selected,
            "data_cutoff": cutoff,
            "latest_training_event": decisions.event.iloc[-1],
        }
    )
