"""Rate forecasts with Kelly position sizing. See research/strengthening/KELLY_PROTOCOL.md.

The term-structure models in term_models.py forecast the next 21-session fall in a
SONIA forward. This module judges those forecasts as rate predictions against the
market forward, combines them walk-forward and sizes positions by fractional Kelly
from the forecast mean and a volatility forecast.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
from scipy.stats import norm

from policy_gap.daily_futures import FEE, TICK
from policy_gap.strengthening_market import SONIA_POINT_VALUE
from policy_gap.term_models import HORIZON, MODELS, cutoff_for

GBP_PER_BP = SONIA_POINT_VALUE / 100
BASE = list(MODELS[:-1])
MACRO_SERIES = {"cpi": 45, "unemployment": 50, "regular_pay": 50}
START_WEALTH = 100_000.0
KELLY_FRACTION = 0.5
MARGIN_PER_CONTRACT = 2_000.0
EWMA_DECAY = 0.94
MIN_PAIRS = 250
BAND = 0.5
DEV_END = pd.Timestamp("2018-12-31")
TEST_START = pd.Timestamp("2019-01-01")
TRIALS = (100, 1000)


# Real-time macro information.


def first_releases(observations: pd.DataFrame) -> pd.DataFrame:
    """Earliest archived value of each period and when it was first known.

    Archived vintages begin in October 2015. Earlier periods take the earliest
    archived value and a conservative publication lag after the period end.
    """
    obs = observations[observations.series.isin(MACRO_SERIES)].copy()
    obs["available_at"] = pd.to_datetime(obs.available_at, utc=True, format="mixed")
    obs["period_end"] = pd.to_datetime(obs.period_end)
    obs = obs.sort_values("available_at", kind="stable")
    first = obs.groupby(["series", "period"], as_index=False).first()
    lag = pd.to_timedelta(first.series.map(MACRO_SERIES), unit="D")
    assumed = (first.period_end + lag).dt.tz_localize("UTC")
    first["known_at"] = np.minimum(first.available_at, assumed)
    return first[["series", "period", "period_end", "value", "known_at"]]


def macro_state(releases: pd.DataFrame, signals) -> pd.DataFrame:
    """Latest known value and its six-month change for each series and signal."""
    signals = pd.DatetimeIndex(signals)
    cutoffs = pd.DatetimeIndex([cutoff_for(s) for s in signals]).as_unit("ns")
    out = {}
    for series, group in releases.groupby("series"):
        group = group.sort_values("period_end")
        values = group.set_index("period_end").value
        known = pd.DatetimeIndex(group.known_at).as_unit("ns").asi8
        latest_known = np.maximum.accumulate(known)
        # A period counts once it and every earlier period are known.
        position = np.searchsorted(latest_known, cutoffs.asi8, side="right") - 1
        series_values = values.to_numpy()
        level = np.where(
            position >= 0, series_values[np.clip(position, 0, None)], np.nan
        )
        earlier = np.where(
            position >= 6, series_values[np.clip(position - 6, 0, None)], np.nan
        )
        out[f"{series}_level"] = level
        out[f"{series}_change"] = level - earlier
    return pd.DataFrame(out, index=signals)


# Forecast evaluation as rate predictions.


def newey_west_mean(x: np.ndarray, lags: int = HORIZON - 1) -> tuple[float, float]:
    x = np.asarray(x, dtype=float)
    n = len(x)
    centred = x - x.mean()
    variance = centred @ centred / n
    for k in range(1, lags + 1):
        variance += 2 * (1 - k / (lags + 1)) * (centred[k:] @ centred[:-k]) / n
    return x.mean(), math.sqrt(max(variance, 1e-18) / n)


def rate_accuracy(forecast, realised) -> dict:
    """Compare against the market forward, whose implied forecast change is zero."""
    f = np.asarray(forecast, dtype=float)
    y = np.asarray(realised, dtype=float)
    keep = np.isfinite(f) & np.isfinite(y)
    f, y = f[keep], y[keep]
    adjusted = y**2 - (y - f) ** 2 + f**2
    mean, se = newey_west_mean(adjusted)
    nonzero = f != 0
    return {
        "pairs": len(y),
        "oos_r2_vs_market": 1 - ((y - f) ** 2).sum() / (y**2).sum(),
        "rmse_bp": math.sqrt(((y - f) ** 2).mean()),
        "market_rmse_bp": math.sqrt((y**2).mean()),
        "mae_bp": np.abs(y - f).mean(),
        "market_mae_bp": np.abs(y).mean(),
        "direction_hit_rate": float((np.sign(f) == np.sign(y))[nonzero].mean()),
        "correlation": float(np.corrcoef(f, y)[0, 1]),
        "calibration_slope": float(f @ y / (f @ f)),
        "clark_west_t": mean / se,
        "clark_west_p": float(1 - norm.cdf(mean / se)),
    }


# Walk-forward combination.


def stack_forecasts(
    forecasts: pd.DataFrame,
    targets: pd.Series,
    target_known: pd.Series,
    columns: list[str],
    penalty: float = 0.25,
) -> pd.Series:
    """Monthly ridge regression of realised falls on base forecasts and features.

    A pair enters training once its target is published before the signal.
    Standardised slopes are shrunk with a penalty of `penalty` times the pairs.
    """
    frame = forecasts.copy()
    frame["target"] = targets.reindex(frame.curve_date).to_numpy()
    frame["known"] = (
        pd.DatetimeIndex(target_known.reindex(frame.curve_date)).as_unit("ns").asi8
    )
    known_ok = frame.target.notna().to_numpy()
    x_all = frame[columns].to_numpy(dtype=float)
    y_all = frame.target.to_numpy(dtype=float)
    out = pd.Series(np.nan, index=frame.index)
    params = None
    signals = frame.index
    for k, signal in enumerate(signals):
        if k == 0 or signal.to_period("M") != signals[k - 1].to_period("M"):
            limit = cutoff_for(signal).as_unit("ns").value
            use = known_ok & (frame.known.to_numpy() <= limit)
            use &= np.isfinite(x_all).all(axis=1)
            if use.sum() >= MIN_PAIRS:
                x, y = x_all[use], y_all[use]
                centre, scale = x.mean(axis=0), x.std(axis=0)
                scale[scale == 0] = 1
                z = (x - centre) / scale
                w = np.linalg.solve(
                    z.T @ z + penalty * len(y) * np.eye(len(columns)),
                    z.T @ (y - y.mean()),
                )
                params = (centre, scale, w, y.mean())
        if params is not None and np.isfinite(x_all[k]).all():
            centre, scale, w, intercept = params
            out.iloc[k] = intercept + ((x_all[k] - centre) / scale) @ w
    return out


def calibrate(
    forecasts: pd.DataFrame,
    column: str,
    targets: pd.Series,
    target_known: pd.Series,
    window: int | None = None,
    ceiling: float = np.inf,
) -> pd.Series:
    """Scale a forecast by its walk-forward no-intercept calibration slope.

    The slope uses known pairs, the most recent `window` if given, and is clipped
    to [0, ceiling]. With a ceiling of one it only ever shrinks the forecast.
    """
    frame = forecasts[["curve_date", column]].copy()
    frame["target"] = targets.reindex(frame.curve_date).to_numpy()
    known = pd.DatetimeIndex(target_known.reindex(frame.curve_date)).as_unit("ns").asi8
    f, y = frame[column].to_numpy(), frame.target.to_numpy()
    out = pd.Series(np.nan, index=frame.index)
    slope = None
    for k, signal in enumerate(frame.index):
        if k == 0 or signal.to_period("M") != frame.index[k - 1].to_period("M"):
            use = (
                np.isfinite(y)
                & np.isfinite(f)
                & (known <= cutoff_for(signal).as_unit("ns").value)
            )
            index = np.flatnonzero(use)
            if window:
                index = index[-window:]
            if len(index) >= MIN_PAIRS:
                value = float(f[index] @ y[index] / (f[index] @ f[index]))
                slope = min(max(0.0, value), ceiling)
        if slope is not None:
            out.iloc[k] = slope * f[k]
    return out


# Volatility and Kelly sizing.


def ewma_volatility(changes: pd.Series, decay: float = EWMA_DECAY) -> pd.Series:
    """Daily basis-point volatility known at each curve date."""
    x = changes.fillna(0).to_numpy()
    variance = np.empty(len(x))
    v = np.nan
    for t, value in enumerate(x):
        if t == 0:
            v = value**2
        elif t < 21:
            v = (x[: t + 1] ** 2).mean()
        else:
            v = decay * v + (1 - decay) * value**2
        variance[t] = v
    return pd.Series(np.sqrt(variance), index=changes.index)


def kelly_target(mean_bp, daily_vol_bp, wealth, fraction=KELLY_FRACTION):
    """Contracts that maximise expected log wealth for a Gaussian 21-session P&L.

    One contract gains GBP_PER_BP per basis-point fall. Full Kelly holds
    wealth * mean / (GBP_PER_BP * variance) contracts. The position is capped
    at one contract per MARGIN_PER_CONTRACT of wealth.
    """
    variance = HORIZON * max(daily_vol_bp, 0.25) ** 2
    raw = fraction * wealth * mean_bp / (GBP_PER_BP * variance)
    cap = wealth / MARGIN_PER_CONTRACT
    return float(np.clip(raw, -cap, cap))


def kelly_book(
    panel: pd.DataFrame,
    mean_bp: pd.Series,
    vol_bp: pd.Series,
    *,
    spread_multiple: float = 1.0,
    start=START_WEALTH,
    fraction=KELLY_FRACTION,
    band=BAND,
) -> pd.DataFrame:
    """Integer contracts, rebalanced when the target moves by a quarter or a roll."""
    if not mean_bp.index.equals(panel.index) or not vol_bp.index.equals(panel.index):
        raise ValueError("Unaligned forecasts")
    per_side = (spread_multiple * TICK + FEE) / 2
    wealth, held, previous_contract = start, 0, None
    rows = []
    for (day, row), mu, vol in zip(
        panel.iterrows(), mean_bp.to_numpy(), vol_bp.to_numpy(), strict=True
    ):
        target = kelly_target(mu, vol, wealth, fraction) if np.isfinite(mu) else 0.0
        desired = int(np.trunc(target))
        rolled = previous_contract is not None and row.contract_id != previous_contract
        if rolled:
            traded = abs(held) + abs(desired)
            held = desired
        else:
            if abs(desired - held) >= max(1, band * abs(held)) or np.sign(
                desired
            ) != np.sign(held):
                traded, held = abs(desired - held), desired
            else:
                traded = 0
        cost = traded * per_side
        gross = held * (row.exit_mark - row.entry_mark) * SONIA_POINT_VALUE
        rows.append(
            {
                "entry": day,
                "exit": row.exit,
                "contracts": held,
                "target": target,
                "traded": traded,
                "cost_gbp": cost,
                "gross_gbp": gross,
                "wealth_before": wealth,
            }
        )
        wealth += gross - cost
        previous_contract = row.contract_id
        if wealth <= 0:
            raise ValueError("Ruin")
    book = pd.DataFrame(rows).set_index("entry")
    final = abs(book.contracts.iloc[-1]) * per_side
    book.loc[book.index[-1], "cost_gbp"] += final
    book["net_gbp"] = book.gross_gbp - book.cost_gbp
    book["return"] = book.net_gbp / book.wealth_before
    return book


def growth_summary(book: pd.DataFrame) -> dict:
    r = book["return"].to_numpy()
    wealth = book.wealth_before.iloc[0] + book.net_gbp.cumsum()
    years = (book.exit.iloc[-1] - book.index[0]).days / 365.25
    peak = np.maximum.accumulate(np.r_[book.wealth_before.iloc[0], wealth.to_numpy()])
    drawdown = 1 - np.r_[book.wealth_before.iloc[0], wealth.to_numpy()] / peak
    final = float(wealth.iloc[-1])
    start = float(book.wealth_before.iloc[0])
    return {
        "sessions": len(book),
        "final_wealth_gbp": final,
        "net_gbp": final - start,
        "annual_growth": (final / start) ** (1 / years) - 1 if years > 0 else np.nan,
        "annual_sharpe": r.mean() / r.std(ddof=1) * math.sqrt(252) if r.std() else 0.0,
        "max_drawdown": float(drawdown.max()),
        "mean_abs_contracts": float(book.contracts.abs().mean()),
        "max_abs_contracts": int(book.contracts.abs().max()),
        "costs_gbp": float(book.cost_gbp.sum()),
        "active_sessions": int((book.contracts != 0).sum()),
    }


# Study driver.


def aligned(panel: pd.DataFrame, forecasts: pd.DataFrame, values: pd.Series):
    """Signal-time values re-indexed to panel entries."""
    out = values.reindex(pd.DatetimeIndex(panel.signal))
    if out.isna().any():
        raise ValueError("Missing signal-time value")
    out.index = panel.index
    return out


def signal_volatility(forecasts: pd.DataFrame, vol: pd.Series) -> pd.Series:
    return pd.Series(
        vol.reindex(forecasts.curve_date).to_numpy(), index=forecasts.index
    )


def development(features, forecasts, proxy, macro) -> pd.DataFrame:
    """Reproduce the 2012-2018 comparison that fixed the frozen design."""
    fc = forecasts[forecasts.index <= DEV_END].join(macro)
    targets, known = features.target_bp, features.target_available
    variants = {
        "combination": fc.combination,
        "calibrated_combination": calibrate(fc, "combination", targets, known),
        "stack_base": stack_forecasts(fc, targets, known, BASE),
        "stack_macro": stack_forecasts(fc, targets, known, BASE + list(macro.columns)),
        "trusted_combination": calibrate(
            fc, "combination", targets, known, window=252, ceiling=1.0
        ),
    }
    start = max(v.first_valid_index() for v in variants.values())
    mask = fc.index >= start
    y = targets.reindex(fc.curve_date).to_numpy()
    panel = proxy[(proxy.signal >= start) & (proxy.index <= DEV_END)]
    vol = signal_volatility(fc, ewma_volatility(features.change_bp))
    sigma = aligned(panel, fc, vol)
    rows = []
    configs = [(name, KELLY_FRACTION, BAND) for name in variants] + [
        ("combination", f, b)
        for f in (0.25, 0.5)
        for b in (0.25, 0.5)
        if (f, b) != (KELLY_FRACTION, BAND)
    ]
    for name, fraction, band in configs:
        mean = aligned(panel, fc, variants[name])
        book = kelly_book(panel, mean, sigma, fraction=fraction, band=band)
        stress = kelly_book(
            panel, mean, sigma, fraction=fraction, band=band, spread_multiple=2
        )
        rows.append(
            {
                "variant": name,
                "kelly_fraction": fraction,
                "band": band,
                "first_signal": start,
                **rate_accuracy(variants[name].to_numpy()[mask], y[mask]),
                **growth_summary(book),
                "double_net_gbp": growth_summary(stress)["net_gbp"],
            }
        )
    return pd.DataFrame(rows)


def test_accuracy(features, forecasts) -> pd.DataFrame:
    fc = forecasts[forecasts.curve_date >= TEST_START]
    y = features.target_bp.reindex(fc.curve_date).to_numpy()
    rows = [{"period": "2019-2026", **rate_accuracy(fc.combination, y)}]
    for year, part in fc.groupby(fc.curve_date.dt.year):
        y_part = features.target_bp.reindex(part.curve_date).to_numpy()
        if np.isfinite(y_part).sum() > HORIZON:
            rows.append(
                {"period": str(year), **rate_accuracy(part.combination, y_part)}
            )
    return pd.DataFrame(rows)


def run(destination=None):
    from policy_gap.daily_futures import SPLIT, bootstrap, daily_panel
    from policy_gap.strengthening import RAW, ROOT, source_manifest
    from policy_gap.strengthening_market import broker_evidence
    from policy_gap.term_models import (
        Curves,
        build_features,
        deflated_sharpe,
        proxy_panel,
        walk_forward,
    )

    destination = destination or ROOT / "outputs/kelly"
    source_manifest()
    bank = pd.read_csv(ROOT / "data/raw/bank_rate.csv")
    rates = bank.set_index(
        pd.to_datetime(bank.DATE, format="%d %b %Y")
    ).IUDBEDR.sort_index()
    curves = Curves(pd.read_parquet(ROOT / "data/metadata/ois.parquet"))
    features = build_features(curves, rates)
    proxy = proxy_panel(curves)
    broker = broker_evidence(RAW)
    futures = daily_panel(
        broker["broker_historical_bars"],
        broker["broker_contract_registry"],
        curves.dates,
        bank,
    )
    signals = proxy.signal.tolist() + futures.signal.tolist()
    forecasts = walk_forward(features, curves, rates, signals)
    proxy = proxy[proxy.signal >= forecasts.index.min()]
    observations = pd.concat(
        [
            pd.read_parquet(ROOT / "data/metadata/observations.parquet"),
            pd.read_parquet(ROOT / "data/processed/completion/observations.parquet"),
        ]
    )
    macro = macro_state(first_releases(observations), forecasts.index)
    results = {"development": development(features, forecasts, proxy, macro)}
    results["accuracy"] = test_accuracy(features, forecasts)
    vol = signal_volatility(forecasts, ewma_volatility(features.change_bp))
    samples = [
        ("proxy_2019_2024", proxy[proxy.index >= TEST_START]),
        ("broker_2025", futures[futures.index < SPLIT]),
        ("broker_2026", futures[futures.index >= SPLIT]),
    ]
    growth, years, overfit, books = [], [], [], []
    for label, panel in samples:
        mean = aligned(panel, forecasts, forecasts.combination)
        sigma = aligned(panel, forecasts, vol)
        book = kelly_book(panel, mean, sigma)
        stress = kelly_book(panel, mean, sigma, spread_multiple=2)
        monthly = book.net_gbp.groupby(book.exit.dt.to_period("M")).sum()
        summary = growth_summary(book)
        summary.update(
            sample=label,
            double_net_gbp=growth_summary(stress)["net_gbp"],
            ex_best_month_gbp=summary["net_gbp"] - monthly.max(),
            best_month=str(monthly.idxmax()),
        )
        growth.append(summary)
        for year, part in book.groupby(book.exit.dt.year):
            years.append(
                {
                    "sample": label,
                    "year": year,
                    "net_gbp": part.net_gbp.sum(),
                    "costs_gbp": part.cost_gbp.sum(),
                    "start_wealth_gbp": part.wealth_before.iloc[0],
                    "mean_abs_contracts": part.contracts.abs().mean(),
                    "share_long": (part.contracts > 0).mean(),
                    "share_short": (part.contracts < 0).mean(),
                }
            )
        books.append(
            book.assign(sample=label)[
                ["sample", "contracts", "target", "traded", "wealth_before"]
            ]
            .groupby(book.index.to_period("M"))
            .last()
        )
        if label.startswith("proxy"):
            returns = book[["return"]]
            for trials in TRIALS:
                overfit.append(
                    {"sample": label, **deflated_sharpe(returns["return"], trials)}
                )
            for block in (5, 10, 20):
                overfit[-1][f"bootstrap_p_{block}"] = float(
                    bootstrap(returns, block).adjusted_p.iloc[0]
                )
    growth = pd.DataFrame(growth).set_index("sample").reset_index()
    overfit = pd.DataFrame(overfit)
    whole = results["accuracy"].iloc[0]
    proxy_row = overfit[overfit.trials == 100].iloc[0]
    blocks = overfit.iloc[-1][[f"bootstrap_p_{b}" for b in (5, 10, 20)]]
    checks = {
        "predicts_rates": bool(
            whole.oos_r2_vs_market > 0 and whole.clark_west_p < 0.05
        ),
        "double_spread_positive_every_sample": bool(growth.double_net_gbp.gt(0).all()),
        "positive_without_best_month_every_sample": bool(
            growth.ex_best_month_gbp.gt(0).all()
        ),
        "proxy_deflated_sharpe": bool(proxy_row.deflated_sharpe >= 0.95),
        "proxy_bootstrap": bool(blocks.lt(0.05).all()),
    }
    checks["profitable"] = all(v for k, v in checks.items() if k != "predicts_rates")
    results.update(
        growth=growth,
        annual=pd.DataFrame(years),
        overfitting=overfit,
        positions=pd.concat(books).reset_index(names="month"),
        verdict=pd.DataFrame([checks]),
    )
    destination.mkdir(parents=True, exist_ok=True)
    for name, table in results.items():
        table.to_csv(destination / f"{name}.csv", index=False)
    return results


if __name__ == "__main__":
    run()
