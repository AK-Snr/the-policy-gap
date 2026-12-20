"""Point-in-time rate, volatility and reward forecasts for the sterling study."""

from __future__ import annotations

import numpy as np
import pandas as pd

from policy_gap.sterling_data import ASSETS, BONDS, Market
from policy_gap.term_models import HORIZON, Curves, build_features

START = pd.Timestamp("2019-01-02")
MOVE = 12.5  # bp
YEAR = 252


def rolling_ridge(x: np.ndarray, y: np.ndarray, ends: np.ndarray) -> np.ndarray:
    """Pool assets by date. At refit i, require the outcome to be known at i.

    Features and labels are scaled in economic units upstream. Ends are integer
    maturity indices, allowed to extend beyond the observed sample.
    """
    n, assets, columns = x.shape
    if y.shape != (n, assets) or ends.shape != (n,) or (ends <= np.arange(n)).any():
        raise ValueError("Invalid target chronology")
    observed = np.isfinite(x).all(axis=2) & np.isfinite(y)
    predictions = np.full(y.shape, np.nan)
    for i in range(0, n, HORIZON):
        rows, names = np.where(observed[:i] & (ends[:i, None] <= i))
        if len(rows) < YEAR * assets:
            continue
        design = x[rows, names]
        weights = np.exp2((rows - i) / (2 * YEAR)) / assets
        weighted = design.T * weights
        # 126 equivalent unit observations of shrinkage, 21 on the constant.
        penalty = np.diag([21.0, *([126.0] * (columns - 1))])
        beta = np.linalg.solve(weighted @ design + penalty, weighted @ y[rows, names])
        predictions[i : i + HORIZON] = x[i : i + HORIZON] @ beta
    return predictions


def error_distribution(pred, actual, scale, ends):
    """Empirical forecast distribution from the last 756 matured scaled errors."""
    result = np.full((len(pred), 5), np.nan)
    errors = (actual - pred) / scale
    if np.any(np.diff(ends) < 0):
        raise ValueError("Outcome dates must be ordered")
    for i, point in enumerate(pred):
        stop = np.searchsorted(ends, i, side="right")
        sample = errors[max(0, stop - 3 * YEAR) : stop]
        sample = sample[np.isfinite(sample)]
        if len(sample) < YEAR or not np.isfinite(point):
            continue
        scenarios = point + sample * scale[i]
        lower, upper = np.quantile(scenarios, [0.1, 0.9])
        down, up = np.mean(scenarios < -MOVE), np.mean(scenarios > MOVE)
        result[i] = lower, upper, down, 1 - (down + up), up
    return result


def rates(curves: Curves, bank: pd.Series) -> pd.DataFrame:
    """bp changes from the origin. A positive SONIA forecast means a fall."""
    dates = curves.dates
    f = build_features(curves, bank)
    n = len(f)
    base = bank.loc[dates].to_numpy() * 100
    day = pd.Timedelta(days=1)

    def forwards(a, b):
        return np.array(
            [
                100 * curves.forward(i, d + a * day, d + b * day)
                for i, d in enumerate(dates)
            ]
        )

    front = forwards(0, 30)
    ois = forwards(61, 122) - base
    basis = pd.Series(front - base).rolling(126, min_periods=63).median().clip(-10, 10)
    anchor = ois - basis.to_numpy()
    target_dates = dates + 91 * day
    bank_end = dates.searchsorted(target_dates)
    actual = bank.reindex(target_dates, method="ffill").to_numpy() * 100 - base
    actual[bank_end >= n] = np.nan
    implied = f.forward * 100
    vol = f.change_bp.ewm(halflife=35, min_periods=63).std().to_numpy().clip(0.5, 25)
    policy_scale = np.clip(25 + 0.5 * np.abs(anchor) + 3 * vol, 25, 150)
    forward_scale = np.sqrt(HORIZON) * vol
    shift = pd.Series(base).diff(63).to_numpy()
    direction = implied.diff(21).to_numpy() / forward_scale
    x = np.column_stack(
        [
            np.ones(n),
            anchor / policy_scale,
            shift / policy_scale,
            (front - base) / 25,
            (implied - base - ois) / 25,
            f.slope * 2,
            direction,
            implied.diff(5).to_numpy() / (vol * np.sqrt(5)),
            implied.diff(63).to_numpy() / (vol * np.sqrt(63)),
            np.log(vol / 2),
            direction * np.sign(shift) * np.sign(anchor),
        ]
    ).clip(-3, 3)[:, None, :]

    def fit(y, ends):
        return rolling_ridge(x, np.clip(y, -4, 4)[:, None], ends)[:, 0].clip(
            -0.75, 0.75
        )

    bank_pred = 0.9 * anchor + 0.5 * policy_scale * fit(
        (actual - anchor) / policy_scale, bank_end
    )
    sonia = f.target_bp.to_numpy()
    forward_end = np.arange(n) + HORIZON
    sonia_pred = 0.5 * forward_scale * fit(sonia / forward_scale, forward_end)
    out = pd.DataFrame(
        {
            "bank_bp": base,
            "bank_target": target_dates,
            "ois_change": ois,
            "bank_change": bank_pred,
            "bank_actual": actual,
            "forward_bp": implied,
            "sonia_fall": sonia_pred,
            "sonia_actual": sonia,
            "sonia_target": pd.Series(dates, index=dates).shift(-HORIZON),
        },
        index=dates,
    )
    for key, point, outcome, scale, ends in (
        ("bank", bank_pred, actual, policy_scale, bank_end),
        ("sonia", sonia_pred, sonia, forward_scale, forward_end),
    ):
        fields = ["low", "high", "down", "hold", "up"]
        out[[f"{key}_{field}" for field in fields]] = error_distribution(
            point, outcome, scale, ends
        )
    return out


def future_sum(x: pd.DataFrame) -> pd.DataFrame:
    """Origin t, trade t+1, earn returns t+2 through t+22 inclusive."""
    return x.rolling(HORIZON).sum().shift(-HORIZON - 1)


def fund_models(market: Market, forecasts: pd.DataFrame) -> dict[str, pd.DataFrame]:
    r = market.returns
    n = len(r)
    end = np.arange(n) + HORIZON + 1
    excess = np.log1p(r).sub(np.log1p(market.cash), axis=0)
    unit = np.ones(r.shape)
    risk = np.sqrt(future_sum(r**2) * YEAR / HORIZON)
    ewma = np.sqrt((r**2).ewm(halflife=20, min_periods=63).mean() * YEAR).clip(
        lower=0.01
    )

    def rms(period):
        return np.sqrt((r**2).rolling(period).mean() * YEAR).clip(lower=0.01)

    short = rms(21)
    lags = [np.log(rms(span) / ewma) for span in (5, 21, 63, 252)]
    vol_x = np.stack([unit, *lags, np.log(ewma / 0.10)], axis=2).clip(-3, 3)
    vol_y = np.log(risk.clip(lower=0.001) / ewma).to_numpy().clip(-2, 2)
    change = rolling_ridge(vol_x, vol_y, end).clip(-0.7, 0.7)
    # Shrink log-volatility adjustments to EWMA to reduce regime extrapolation.
    sigma = ewma * (0.5 + 0.5 * np.exp(change))
    horizon_vol = sigma * np.sqrt(HORIZON / YEAR)

    def trend(span):
        values = excess.rolling(span).sum() / (ewma * np.sqrt(span / YEAR))
        return values.clip(-2, 2)

    trends = [trend(span) for span in (21, 63, 126, 252)]
    momentum = sum(trends[1:]) / 3
    realised = np.expm1(future_sum(np.log1p(r))).sub(
        np.expm1(future_sum(np.log1p(market.cash).to_frame())).iloc[:, 0], axis=0
    )
    # Release only after a strictly earlier curve is available, including on holidays.
    past = forecasts.reindex(
        r.index - pd.Timedelta(days=1), method="ffill", tolerance=pd.Timedelta(days=7)
    )
    sensitivity = np.array([1 if name in BONDS else 0 for name in ASSETS])
    easing = -np.outer(past.bank_change, sensitivity) / 50
    rally = np.outer(past.sonia_fall, sensitivity) / 10
    policy = (0.5 * (easing + rally)).clip(-1, 1)
    prior = np.array([0.20, 0.20, 0.20, 0.35, 0.10])
    base = [unit, *trends, np.log(short / ewma), unit * sensitivity]
    target = (realised / horizon_vol).to_numpy().clip(-3, 3)
    result = {
        "risk": sigma,
        "risk_actual": risk,
        "trailing": short,
        "ewma": ewma,
        "excess_actual": realised,
    }
    for key, extra in (("model", [easing, rally]), ("control", [])):
        design = np.stack(base + extra, axis=2).clip(-3, 3)
        learned = rolling_ridge(design, target, end) * np.sqrt(YEAR / HORIZON)
        reward = prior + 0.35 * momentum + 0.25 * learned.clip(-1, 1)
        if extra:
            reward += 0.3 * policy
        result[key] = reward.clip(-1, 1.5)
    result["excess"] = result["model"] * sigma * HORIZON / YEAR
    return result


def weights(scores, sigma, corr):
    """Positive-only allocation. Unused budget is left in cash."""
    if not np.isfinite(np.r_[scores, sigma, corr.ravel()]).all() or (sigma <= 0).any():
        raise ValueError("Incomplete risk or return inputs")
    raw = np.maximum(0, 0.60 + scores) / len(scores)
    weights = np.minimum(0.40, raw / max(1, raw.sum()))
    exposure = weights * sigma
    risk = np.sqrt(max(0, exposure @ corr @ exposure))
    return weights * (0.07 / max(0.07, risk))


def allocation(market, funds, i, names, rule):
    if rule == "equal":
        return np.full(len(names), 1 / len(names))
    correlation = (
        market.returns.iloc[i - YEAR + 1 : i + 1][list(names)].corr().to_numpy()
    )
    cols = list(names)
    return weights(
        funds[rule].iloc[i][cols].to_numpy(),
        funds["risk"].iloc[i][cols].to_numpy(),
        correlation,
    )
