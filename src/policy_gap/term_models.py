"""Walk-forward term-structure forecasts of SONIA forward moves.

See research/strengthening/MODEL_PROTOCOL.md. Every forecast uses curves available
at the signal close and parameters estimated only from outcomes known by then.
"""

from __future__ import annotations

import math
from itertools import combinations

import numpy as np
import pandas as pd
from scipy.linalg import solve_discrete_are
from scipy.stats import kurtosis, norm, skew

from policy_gap.regimes import policy_change

HORIZON = 21
DECAY = 0.7308
GRID = np.array([0.25, 0.5, 0.75, 1, 1.5, 2, 2.5, 3, 4, 5])
SPANS = ((8, 24), (16, 48), (32, 96))
HURDLE_BP = 2.16
MODELS = ("nelson_siegel", "macro_ridge", "markov_drift", "trend", "combination")
WARMUP_DAYS = 730


class Curves:
    """Fitted zero curves by session, with interpolation and dated forwards."""

    def __init__(self, ois: pd.DataFrame):
        table = ois.pivot(index="date", columns="maturity", values="spot_pct_cc")
        table = table.sort_index().sort_index(axis=1)
        self.dates = pd.DatetimeIndex(table.index)
        if not self.dates.is_unique:
            raise ValueError("Duplicate curve dates")
        available = ois.groupby("date").available_at.max().reindex(self.dates)
        self.available = pd.DatetimeIndex(available).as_unit("ns")
        maturities = table.columns.to_numpy(dtype=float)
        self.rows = []
        for values in table.to_numpy():
            keep = np.isfinite(values)
            if keep.sum() < 10:
                raise ValueError("Curve too sparse")
            self.rows.append((maturities[keep], values[keep]))
        order = np.argsort(self.available.asi8, kind="stable")
        self._sorted = self.available.asi8[order]
        self._latest = np.maximum.accumulate(order)

    def zeros(self, i: int, years) -> np.ndarray:
        t, z = self.rows[i]
        years = np.asarray(years, dtype=float)
        if (years < 0).any() or (years > t.max() + 1e-9).any():
            raise ValueError("No curve extrapolation beyond the longest maturity")
        years = np.minimum(years, t.max())
        return np.interp(years, t, z, left=z[0])

    def forward(self, i: int, start, end) -> float:
        """Simple ACT/365 percent rate between two dates on curve i."""
        day = self.dates[i]
        a, b = (start - day).days / 365, (end - day).days / 365
        if not 0 <= a < b:
            raise ValueError("Forward must start on or after the curve date")
        za, zb = self.zeros(i, [a, b])
        return 100 * (math.exp(zb * b / 100 - za * a / 100) - 1) / (b - a)

    def latest(self, cutoff: pd.Timestamp) -> int:
        """Most recent curve available by the cutoff, or -1."""
        stamp = cutoff.as_unit("ns").value
        position = np.searchsorted(self._sorted, stamp, side="right") - 1
        return int(self._latest[position]) if position >= 0 else -1


def cutoff_for(signal) -> pd.Timestamp:
    return pd.Timestamp(signal).tz_localize("UTC") + pd.Timedelta(hours=17)


def rate_before(rates: pd.Series, dates) -> np.ndarray:
    dates = pd.DatetimeIndex(dates)
    offsets = rates.index.searchsorted(dates, side="left") - 1
    if (offsets < 0).any():
        raise ValueError("Insufficient policy history")
    return rates.to_numpy()[offsets]


def loadings(years, decay=DECAY) -> np.ndarray:
    x = decay * np.asarray(years, dtype=float)
    slope = np.where(x > 0, (1 - np.exp(-x)) / np.where(x > 0, x, 1), 1.0)
    return np.column_stack([np.ones_like(x), slope, slope - np.exp(-x)])


def ns_forward(beta, start_years, end_years) -> float:
    za, zb = loadings([start_years, end_years]) @ beta
    span = end_years - start_years
    return 100 * (math.exp(zb * end_years / 100 - za * start_years / 100) - 1) / span


def build_features(curves: Curves, rates: pd.Series) -> pd.DataFrame:
    """One row per curve session. Targets end HORIZON sessions later."""
    n = len(curves.dates)
    days = pd.Timedelta(days=1)
    rows = []
    for i, day in enumerate(curves.dates):
        start, end = day + 91 * days, day + 182 * days
        record = {
            "forward": curves.forward(i, start, end),
            "slope": curves.forward(i, day + 456 * days, day + 547 * days)
            - curves.forward(i, start, end),
            "change_bp": np.nan,
            "target_bp": np.nan,
            "target_available": pd.NaT,
        }
        if i:
            prior = curves.dates[i - 1]
            record["change_bp"] = 100 * (
                curves.forward(i, prior + 91 * days, prior + 182 * days)
                - rows[-1]["forward"]
            )
        if i + HORIZON < n:
            record["target_bp"] = 100 * (
                record["forward"] - curves.forward(i + HORIZON, start, end)
            )
            record["target_available"] = curves.available[i + HORIZON]
            record["target_days"] = (curves.dates[i + HORIZON] - day).days
        rows.append(record)
    frame = pd.DataFrame(rows, index=curves.dates)
    frame["available"] = curves.available
    frame["bank_rate"] = rate_before(rates, curves.dates)
    frame["move_bp"] = policy_change(rates, curves.dates)
    frame["grid"] = [curves.zeros(i, GRID) for i in range(n)]
    return frame


# Model 1: dynamic Nelson-Siegel with a discrete Ornstein-Uhlenbeck state.


def fit_state_space(y: np.ndarray) -> dict:
    lam = loadings(GRID)
    beta = np.linalg.lstsq(lam, y.T, rcond=None)[0].T
    residual = y - beta @ lam.T
    x = np.column_stack([np.ones(len(beta) - 1), beta[:-1]])
    coef = np.linalg.lstsq(x, beta[1:], rcond=None)[0]
    intercept, phi = coef[0], coef[1:].T
    shocks = beta[1:] - x @ coef
    q = np.cov(shocks.T) + 1e-10 * np.eye(3)
    r = np.diag(residual.var(axis=0) + 1e-8)
    p = solve_discrete_are(phi.T, lam.T, q, r)
    gain = p @ lam.T @ np.linalg.inv(lam @ p @ lam.T + r)
    mean = np.linalg.solve(np.eye(3) - phi, intercept)
    return {
        "phi": phi,
        "intercept": intercept,
        "mean": mean,
        "gain": gain,
        "lam": lam,
        "start": beta[0],
    }


def filter_states(params: dict, y: np.ndarray) -> np.ndarray:
    phi, c, gain, lam = (params[k] for k in ("phi", "intercept", "gain", "lam"))
    keep = np.eye(3) - gain @ lam
    state = params["start"]
    out = np.empty((len(y), 3))
    for t, obs in enumerate(y):
        if t:
            state = c + phi @ state
        state = keep @ state + gain @ obs
        out[t] = state
    return out


def ns_forecast(params: dict, state: np.ndarray, horizon_days: float) -> float:
    ahead = params["mean"] + np.linalg.matrix_power(params["phi"], HORIZON) @ (
        state - params["mean"]
    )
    now = ns_forward(state, 91 / 365, 182 / 365)
    later = ns_forward(ahead, (91 - horizon_days) / 365, (182 - horizon_days) / 365)
    return 100 * (now - later)


# Model 2: ridge predictive regression.


def ridge_design(gap_bp, slope_bp, move_bp) -> np.ndarray:
    return np.clip(np.column_stack([gap_bp, slope_bp, move_bp]) / 25, -4, 4)


def fit_ridge(x: np.ndarray, y: np.ndarray) -> dict:
    centre, scale = x.mean(axis=0), x.std(axis=0)
    scale[scale == 0] = 1
    z = (x - centre) / scale
    weights = np.linalg.solve(
        z.T @ z + len(y) / 4 * np.eye(z.shape[1]), z.T @ (y - y.mean())
    )
    return {"centre": centre, "scale": scale, "weights": weights, "intercept": y.mean()}


def ridge_predict(params: dict, x: np.ndarray) -> np.ndarray:
    z = (x - params["centre"]) / params["scale"]
    return params["intercept"] + z @ params["weights"]


# Model 3: two-state Gaussian hidden Markov model.


def hmm_fit(x: np.ndarray, iterations=500, tolerance=1e-6) -> dict:
    x = np.asarray(x, dtype=float)
    mu = np.quantile(x, [0.25, 0.75]).astype(float)
    if mu[0] == mu[1]:
        mu = mu + np.array([-1e-3, 1e-3])
    var = np.full(2, x.var() + 1e-8)
    trans = np.array([[0.95, 0.05], [0.05, 0.95]])
    start = np.array([0.5, 0.5])
    previous = -np.inf
    for _ in range(iterations):
        dens = norm.pdf(x[:, None], mu, np.sqrt(var)) + 1e-300
        alpha, scale = _forward(dens, trans, start)
        loglik = np.log(scale).sum()
        beta = _backward(dens, trans, scale)
        gamma = alpha * beta
        gamma /= gamma.sum(axis=1, keepdims=True)
        xi = (
            alpha[:-1, :, None]
            * trans[None]
            * (dens[1:] * beta[1:])[:, None, :]
            / scale[1:, None, None]
        ).sum(axis=0)
        trans = xi / xi.sum(axis=1, keepdims=True)
        start = gamma[0]
        weight = gamma.sum(axis=0)
        mu = gamma.T @ x / weight
        var = np.maximum((gamma * (x[:, None] - mu) ** 2).sum(axis=0) / weight, 1e-8)
        if abs(loglik - previous) < tolerance:
            break
        previous = loglik
    return {"mu": mu, "var": var, "trans": trans, "start": start}


def _forward(dens, trans, start):
    d0, d1 = dens[:, 0].tolist(), dens[:, 1].tolist()
    t00, t01, t10, t11 = trans.ravel().tolist()
    a0, a1 = float(start[0]) * d0[0], float(start[1]) * d1[0]
    first, second, scale = [], [], []
    p0 = p1 = 0.0
    for t in range(len(d0)):
        if t:
            a0, a1 = (p0 * t00 + p1 * t10) * d0[t], (p0 * t01 + p1 * t11) * d1[t]
        s = a0 + a1
        p0, p1 = a0 / s, a1 / s
        first.append(p0)
        second.append(p1)
        scale.append(s)
    return np.column_stack([first, second]), np.array(scale)


def _backward(dens, trans, scale):
    d0, d1 = dens[:, 0].tolist(), dens[:, 1].tolist()
    s = scale.tolist()
    t00, t01, t10, t11 = trans.ravel().tolist()
    n = len(d0)
    b0, b1 = [1.0] * n, [1.0] * n
    for t in range(n - 2, -1, -1):
        u, v = d0[t + 1] * b0[t + 1], d1[t + 1] * b1[t + 1]
        b0[t] = (t00 * u + t01 * v) / s[t + 1]
        b1[t] = (t10 * u + t11 * v) / s[t + 1]
    return np.column_stack([b0, b1])


def hmm_filter(params: dict, x: np.ndarray) -> np.ndarray:
    dens = norm.pdf(x[:, None], params["mu"], np.sqrt(params["var"])) + 1e-300
    return _forward(dens, params["trans"], params["start"])[0]


def hmm_forecast(params: dict, probability: np.ndarray) -> float:
    total, state = 0.0, probability
    for _ in range(HORIZON):
        state = state @ params["trans"]
        total += state @ params["mu"]
    return -total


# Model 4: volatility-normalised trend.


def trend_signal(changes: pd.Series) -> pd.Series:
    index = changes.fillna(0).cumsum()
    price_vol = index.rolling(63).std()
    parts = []
    for fast, slow in SPANS:
        gap = (
            index.ewm(span=fast, adjust=False).mean()
            - index.ewm(span=slow, adjust=False).mean()
        )
        ratio = gap / price_vol
        z = ratio / ratio.rolling(252).std()
        parts.append(z * np.exp(-(z**2) / 4) / 0.89)
    return pd.concat(parts, axis=1).mean(axis=1, skipna=False)


# Walk-forward driver.


def walk_forward(
    features: pd.DataFrame, curves: Curves, rates, signals
) -> pd.DataFrame:
    """Forecasts in basis points of the target forward's fall, by signal date.

    Filters run over the whole history at each refit. They are causal, so the state
    read at curve c depends only on curves up to c, which are available by then.
    """
    signals = pd.DatetimeIndex(signals).sort_values().unique()
    grid = np.vstack(features.grid.to_numpy())
    changes = features.change_bp.to_numpy()
    trend = trend_signal(features.change_bp).to_numpy()
    targets = features.target_bp.to_numpy()
    available = pd.DatetimeIndex(features.available).as_unit("ns").asi8
    target_available = pd.DatetimeIndex(features.target_available).as_unit("ns").asi8
    first_day = features.index[0]
    out = []
    ns = ridge = slope = markov = None
    for k, signal in enumerate(signals):
        cutoff = cutoff_for(signal)
        c = curves.latest(cutoff)
        if c < 0:
            continue
        limit = cutoff.as_unit("ns").value
        usable = np.flatnonzero((target_available <= limit) & np.isfinite(targets))
        if (
            not len(usable)
            or (features.index[usable[-1]] - first_day).days < WARMUP_DAYS
        ):
            continue
        seen = np.flatnonzero(available <= limit)
        if ns is None or signal.to_period("M") != signals[k - 1].to_period("M"):
            ns = fit_state_space(grid[seen])
            ns["days"] = float(np.median(features.target_days.to_numpy()[usable]))
            states = filter_states(ns, grid)
            rows = features.iloc[usable]
            x = ridge_design(
                100 * (rows.forward - rows.bank_rate), 100 * rows.slope, rows.move_bp
            )
            ridge = fit_ridge(x, targets[usable])
            valid = usable[np.isfinite(trend[usable])]
            slope = float(trend[valid] @ targets[valid] / (trend[valid] @ trend[valid]))
        if markov is None or signal.year != signals[k - 1].year:
            markov = hmm_fit(changes[1 : seen[-1] + 1])
            probabilities = np.vstack(
                [np.full(2, np.nan), hmm_filter(markov, changes[1:])]
            )
        row = features.iloc[c]
        gap = 100 * (row.forward - rate_before(rates, [signal])[0])
        move = policy_change(rates, [signal])[0]
        forecast = {
            "signal": signal,
            "curve_date": features.index[c],
            "nelson_siegel": ns_forecast(ns, states[c], ns["days"]),
            "macro_ridge": float(
                ridge_predict(ridge, ridge_design([gap], [100 * row.slope], [move]))[0]
            ),
            "markov_drift": hmm_forecast(markov, probabilities[c]),
            "trend": slope * trend[c],
        }
        forecast["combination"] = float(np.mean([forecast[m] for m in MODELS[:-1]]))
        out.append(forecast)
    return pd.DataFrame(out).set_index("signal")


# Overfitting statistics.


def deflated_sharpe(returns, trials: int) -> dict:
    r = np.asarray(returns, dtype=float)
    n = len(r)
    sd = r.std(ddof=1)
    sharpe = r.mean() / sd if sd > 0 else 0.0
    g3, g4 = skew(r), kurtosis(r, fisher=False)
    euler = 0.5772156649015329
    benchmark = math.sqrt(1 / n) * (
        (1 - euler) * norm.ppf(1 - 1 / trials)
        + euler * norm.ppf(1 - 1 / (trials * math.e))
    )
    denominator = math.sqrt(max(1 - g3 * sharpe + (g4 - 1) / 4 * sharpe**2, 1e-12))
    return {
        "trials": trials,
        "daily_sharpe": sharpe,
        "annual_sharpe": sharpe * math.sqrt(252),
        "skewness": g3,
        "kurtosis": g4,
        "benchmark_sharpe": benchmark,
        "deflated_sharpe": float(
            norm.cdf((sharpe - benchmark) * math.sqrt(n - 1) / denominator)
        ),
    }


def backtest_overfitting(returns: pd.DataFrame, blocks=16) -> dict:
    """Combinatorially symmetric cross-validation over chronological blocks."""
    parts = np.array_split(returns.to_numpy(dtype=float), blocks)
    sums = np.array([p.sum(axis=0) for p in parts])
    squares = np.array([(p**2).sum(axis=0) for p in parts])
    counts = np.array([len(p) for p in parts], dtype=float)

    def sharpe(index):
        n = counts[index].sum()
        mean = sums[index].sum(axis=0) / n
        var = squares[index].sum(axis=0) / n - mean**2
        return mean / np.sqrt(np.where(var > 0, var, np.nan))

    logits, degraded = [], []
    width = returns.shape[1]
    for chosen in combinations(range(blocks), blocks // 2):
        inside = list(chosen)
        outside = [b for b in range(blocks) if b not in chosen]
        sr_in, sr_out = sharpe(inside), sharpe(outside)
        best = int(np.nanargmax(sr_in))
        rank = (np.nan_to_num(sr_out, nan=-np.inf) < sr_out[best]).sum() + 1
        omega = rank / (width + 1)
        logits.append(math.log(omega / (1 - omega)))
        degraded.append(sr_out[best])
    logits = np.array(logits)
    return {
        "splits": len(logits),
        "pbo": float((logits <= 0).mean()),
        "median_logit": float(np.median(logits)),
        "selected_oos_sharpe_median": float(np.nanmedian(degraded)),
    }


# Markets and scoring.

PROXY_FIRST = pd.Timestamp("2011-01-04")
PROXY_END = pd.Timestamp("2024-11-27")
TRIALS = (50, 100, 1000)


def quarterly_start(day: pd.Timestamp) -> pd.Timestamp:
    """First quarterly accrual start strictly after the day."""
    from policy_gap.strengthening_market import third_wednesday

    period = day.to_period("Q")
    while True:
        start = third_wednesday(period.end_time.strftime("%Y%m"))
        if start > day:
            return start
        period += 1


def proxy_panel(curves: Curves, first=PROXY_FIRST, end=PROXY_END) -> pd.DataFrame:
    """Daily one-contract marks priced as dated forwards on each session's curve."""
    dates = curves.dates
    rows = []
    for i in range(1, len(dates) - 1):
        entry = dates[i]
        if entry < first or entry >= end:
            continue
        accrual = quarterly_start(entry)
        maturity = quarterly_start(accrual)
        rows.append(
            {
                "entry": entry,
                "signal": dates[i - 1],
                "exit": dates[i + 1],
                "contract_id": accrual.strftime("%Y%m%d"),
                "entry_mark": 100 - curves.forward(i, accrual, maturity),
                "exit_mark": 100 - curves.forward(i + 1, accrual, maturity),
            }
        )
    return pd.DataFrame(rows).set_index("entry")


def books(panel: pd.DataFrame, forecasts: pd.DataFrame) -> pd.DataFrame:
    from policy_gap.daily_futures import positions

    scores = forecasts.reindex(pd.DatetimeIndex(panel.signal))[list(MODELS)]
    if scores.isna().any().any():
        raise ValueError("Missing forecast for a scored signal")
    scores.index = panel.index
    sides = positions(scores / HURDLE_BP)
    return sides.assign(always_long=1, always_short=-1, cash=0)


def score_samples(samples) -> dict[str, pd.DataFrame]:
    from policy_gap.daily_futures import FEE, TICK, account
    from policy_gap.regimes import evaluate

    summaries, details, years, overfit = [], [], [], []
    for label, panel, sides in samples:
        gross, units = account(panel, sides)
        net = gross - units * (TICK + FEE) / 2
        stressed = net - units * TICK / 2
        summary, detail = evaluate(label, panel, net, stressed, sides)
        for record in summary:
            name = record["strategy"]
            equity = net[name].cumsum()
            record.update(
                round_trips=units[name].sum() / 2,
                active=int(sides[name].abs().sum()),
                max_drawdown_gbp=(equity.cummax().clip(lower=0) - equity).max(),
            )
        summaries.extend(summary)
        details.extend(detail)
        for (year, name), value in (
            net.groupby(panel.exit.dt.year).sum().stack().items()
        ):
            years.append(
                {
                    "sample": label,
                    "strategy": name,
                    "exit_year": year,
                    "net_gbp": value,
                    "double_gbp": stressed.loc[panel.exit.dt.year == year, name].sum(),
                    "active": int(
                        sides.loc[panel.exit.dt.year == year, name].abs().sum()
                    ),
                }
            )
        if label == "proxy":
            for name in MODELS:
                for trials in TRIALS:
                    overfit.append(
                        {
                            "sample": label,
                            "strategy": name,
                            **deflated_sharpe(net[name], trials),
                        }
                    )
            pbo = backtest_overfitting(net[list(MODELS)])
    scores = pd.DataFrame(summaries)
    breakdown = pd.DataFrame(details)
    overfit = pd.DataFrame(overfit)
    return {
        "scores": scores,
        "breakdown": breakdown,
        "annual": pd.DataFrame(years),
        "overfitting": overfit,
        "pbo": pd.DataFrame([pbo]),
    }


def verdict(results: dict) -> pd.DataFrame:
    scores, breakdown, overfit = (
        results[k] for k in ("scores", "breakdown", "overfitting")
    )
    rows = []
    for name in MODELS:
        own = scores[scores.strategy == name].set_index("sample")
        proxy_states = breakdown[
            (breakdown.strategy == name) & (breakdown["sample"] == "proxy")
        ]
        dsr = overfit[
            (overfit.strategy == name) & (overfit.trials == 50)
        ].deflated_sharpe.iloc[0]
        checks = {
            "proxy_sample_tests": bool(own.loc["proxy", "passes_sample"]),
            "proxy_deflated_sharpe": bool(dsr >= 0.95),
            "proxy_regimes": bool(
                (proxy_states.active.ge(20) & proxy_states.double_gbp.gt(0)).all()
                and len(proxy_states) == 3
            ),
        }
        for year in ("broker_2025", "broker_2026"):
            checks[f"{year}_costs_and_concentration"] = bool(
                own.loc[year, "double_gbp"] > 0
                and own.loc[year, "ex_best_month_gbp"] > 0
            )
        rows.append(
            {
                "strategy": name,
                "primary": name == "combination",
                **checks,
                "passes_protocol": all(checks.values()),
                "passes_earlier_strict_standard": bool(
                    own.worst_adjusted_p.lt(0.05).all()
                )
                and all(checks.values()),
                "proxy_deflated_sharpe_50": dsr,
            }
        )
    return pd.DataFrame(rows)


def proxy_validation(curves: Curves, futures: pd.DataFrame) -> pd.DataFrame:
    """How closely the dated-forward proxy tracks named contract marks."""
    shadow = proxy_panel(
        curves, futures.index[0], futures.index[-1] + pd.Timedelta(days=1)
    )
    shadow = shadow.reindex(futures.index)
    actual = 100 * (futures.exit_mark - futures.entry_mark)
    proxy = 100 * (shadow.exit_mark - shadow.entry_mark)
    if proxy.isna().any():
        raise ValueError("Proxy missing on a futures session")
    monthly = (
        pd.DataFrame({"actual": actual, "proxy": proxy})
        .groupby(futures.exit.dt.to_period("M"))
        .sum()
    )
    return pd.DataFrame(
        [
            {
                "sessions": len(actual),
                "daily_correlation": np.corrcoef(actual, proxy)[0, 1],
                "monthly_correlation": monthly.corr().iloc[0, 1],
                "futures_daily_sd_bp": actual.std(),
                "proxy_daily_sd_bp": proxy.std(),
                "futures_total_bp": actual.sum(),
                "proxy_total_bp": proxy.sum(),
            }
        ]
    )


def run(destination=None):
    from policy_gap.daily_futures import SPLIT, daily_panel
    from policy_gap.strengthening import RAW, ROOT, source_manifest
    from policy_gap.strengthening_market import broker_evidence

    destination = destination or ROOT / "outputs/term_models"
    source_manifest()
    bank = pd.read_csv(ROOT / "data/raw/bank_rate.csv")
    rates = bank.set_index(
        pd.to_datetime(bank.DATE, format="%d %b %Y")
    ).IUDBEDR.sort_index()
    ois = pd.read_parquet(ROOT / "data/metadata/ois.parquet")
    curves = Curves(ois)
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
    samples = []
    for label, panel in [("proxy", proxy), ("broker", futures)]:
        panel = panel.assign(
            regime=np.select(
                [
                    policy_change(rates, panel.signal) < 0,
                    policy_change(rates, panel.signal) > 0,
                ],
                ["easing", "tightening"],
                default="flat",
            )
        )
        sides = books(panel, forecasts)
        if label == "proxy":
            samples.append(("proxy", panel, sides))
        else:
            samples.append(
                ("broker_2025", panel[panel.index < SPLIT], sides[panel.index < SPLIT])
            )
            samples.append(
                (
                    "broker_2026",
                    panel[panel.index >= SPLIT],
                    sides[panel.index >= SPLIT],
                )
            )
    results = score_samples(samples)
    results["proxy_validation"] = proxy_validation(curves, futures)
    results["verdict"] = verdict(results)
    results["forecasts"] = forecasts.reset_index()
    destination.mkdir(parents=True, exist_ok=True)
    for name, table in results.items():
        table.to_csv(destination / f"{name}.csv", index=False)
    return results


if __name__ == "__main__":
    run()
