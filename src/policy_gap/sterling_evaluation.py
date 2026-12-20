"""Matched losses, delayed trading and the predeclared decision rules."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import norm

from policy_gap.rate_kelly import newey_west_mean
from policy_gap.sterling_data import ASSETS, BONDS
from policy_gap.sterling_model import MOVE, START, YEAR, allocation
from policy_gap.term_models import HORIZON, deflated_sharpe

BOOKS = {"bonds": BONDS, "diversified": ASSETS}
RULES = ("model", "control", "equal")


def periods(index):
    yield "all", np.ones(len(index), dtype=bool)
    yield "2019-24", index.year < 2025
    yield "2025+", index.year >= 2025
    for year in index.year.unique():
        yield str(year), index.year == year


def p_value(difference, lags, family):
    """One-sided test for improvement. Withhold significance on tiny samples."""
    if len(difference) <= 2 * lags:
        return np.nan
    mean, se = newey_west_mean(np.asarray(difference), lags)
    return min(1.0, family * norm.sf(mean / se))


def directions(values):
    return np.where(np.abs(values) > MOVE, np.sign(values), 0)


def score_forecast(name, pred, actual, benchmarks, bounds=None):
    """Compare on matched origins. Cross-sectional observations share one date."""
    lag = 90 if name == "bank" else 42
    dates = actual.index
    shape = (len(dates), -1)
    forecast = np.asarray(pred).reshape(shape)
    outcome = np.asarray(actual).reshape(shape)
    known = np.isfinite(outcome).all(axis=1)
    rows = []
    for period, subset in periods(dates):
        select = known & subset
        if not select.any():
            continue
        obs, estimate = outcome[select], forecast[select]
        loss = np.square(obs - estimate).mean(axis=1)
        if not np.isfinite(loss).all():
            raise ValueError(f"Missing {name} prediction")
        row = {
            "target": name,
            "period": period,
            "origins": len(obs),
            "rmse": np.sqrt(loss.mean()),
            "mae": np.abs(obs - estimate).mean(),
            "bias": (estimate - obs).mean(),
        }
        if bounds is not None:
            low, high = [np.asarray(b)[select] for b in bounds]
            moves = directions(obs[:, 0])
            correct = moves == directions(estimate[:, 0])
            row.update(
                coverage_80=((low <= obs[:, 0]) & (obs[:, 0] <= high)).mean(),
                width_80=(high - low).mean(),
                accuracy=correct.mean(),
                moves=int((moves != 0).sum()),
                move_accuracy=correct[moves != 0].mean() if moves.any() else np.nan,
            )
        for reference, base in benchmarks.items():
            baseline = np.broadcast_to(np.asarray(base), actual.shape).reshape(shape)[
                select
            ]
            naive = np.square(obs - baseline).mean(axis=1)
            if not np.isfinite(naive).all():
                raise ValueError("Unmatched forecast benchmark")
            skill = 1 - loss.mean() / naive.mean() if naive.mean() else np.nan
            adjusted = p_value(naive - loss, lag, 4) if period == "all" else np.nan
            item = dict(
                row,
                reference=reference,
                reference_rmse=np.sqrt(naive.mean()),
                skill=skill,
                adjusted_p=adjusted,
            )
            if bounds is not None:
                hits = moves == directions(baseline[:, 0])
                item.update(
                    reference_accuracy=hits.mean(),
                    reference_move_accuracy=hits[moves != 0].mean()
                    if moves.any()
                    else np.nan,
                )
            if period == "all":
                item["passed"] = bool(skill > 0 and adjusted < 0.05)
            rows.append(item)
    return rows


def scoreboard(forecast, funds):
    rates = forecast.loc[START:]
    rows = score_forecast(
        "bank",
        rates.bank_change,
        rates.bank_actual,
        {"unchanged": 0, "ois": rates.ois_change},
        (rates.bank_low, rates.bank_high),
    )
    rows += score_forecast(
        "sonia",
        rates.sonia_fall,
        rates.sonia_actual,
        {"unchanged": 0},
        (rates.sonia_low, rates.sonia_high),
    )
    f = {k: v.loc[START:] for k, v in funds.items()}
    rows += score_forecast(
        "risk",
        f["risk"],
        f["risk_actual"],
        {"trailing": f["trailing"], "ewma": f["ewma"]},
    )
    rows += score_forecast("excess", f["excess"], f["excess_actual"], {"cash": 0})
    return pd.DataFrame(rows)


def simulate(returns, cash, orders, cost):
    """Orders keyed by fill date. Drift holdings, trade to net weights, liquidate.

    Account weights at each trading close are fractions of wealth AFTER fees.
    Solve the one-way turnover fee fixed point so the cash balance stays funded.
    """
    if (
        not returns.index.equals(cash.index)
        or not returns.index.is_unique
        or not returns.index.is_monotonic_increasing
    ):
        raise ValueError("Mismatched account dates")
    if not 0 <= cost < 0.1 or not set(orders).issubset(returns.index):
        raise ValueError("Invalid orders or cost")
    holdings = np.zeros(returns.shape[1])
    balance = 100_000.0
    path = []
    for date, change, interest in zip(
        returns.index, returns.to_numpy(), cash.to_numpy(), strict=True
    ):
        initial = holdings.sum() + balance
        income = balance * interest
        pnl = change * holdings
        holdings += pnl
        balance += income
        trade = fee = 0.0
        target = orders.get(date)
        if target is not None:
            if (
                not np.isfinite(target).all()
                or np.min(target) < 0
                or np.sum(target) > 1 + 1e-12
                or np.shape(target) != holdings.shape
            ):
                raise ValueError("Infeasible allocation")
            wealth = balance + holdings.sum()
            for _ in range(14):
                trade = np.abs(target * (wealth - fee) - holdings).sum()
                fee = cost * trade
            holdings = target * (wealth - fee)
            balance = wealth - fee - holdings.sum()
        if date == returns.index[-1]:
            fee += cost * holdings.sum()
            trade += holdings.sum()
            balance += (1 - cost) * holdings.sum()
            holdings[:] = 0
        end = holdings.sum() + balance
        if not np.isfinite(end) or end <= 0 or balance < -1e-6:
            raise ValueError("Unfunded or invalid account")
        path.append([end / initial - 1, end, balance / end, fee, trade, income, *pnl])
    columns = [
        "daily",
        "wealth",
        "cash_weight",
        "fees",
        "traded",
        "interest",
        *returns.columns,
    ]
    return pd.DataFrame(path, columns=columns, index=returns.index)


def compound(x):
    return np.prod(1 + np.asarray(x)) - 1


def metrics(daily, cash):
    curve = np.r_[1.0, np.cumprod(1 + daily)]
    excess = daily - cash
    sd = excess.std(ddof=1)
    return {
        "sessions": len(daily),
        "total": curve[-1] - 1,
        "cash": compound(cash),
        "cagr": curve[-1] ** (YEAR / len(daily)) - 1,
        "volatility": daily.std(ddof=1) * np.sqrt(YEAR),
        "sharpe": excess.mean() / sd * np.sqrt(YEAR) if sd else np.nan,
        "drawdown": (curve / np.maximum.accumulate(curve) - 1).min(),
    }


def book_verdict(paths, cash):
    normal = paths["model", 10].daily
    stress = paths["model", 20].daily
    relative = (1 + stress) / (1 + cash)
    monthly = relative.groupby(relative.index.to_period("M")).prod()
    prior = stress.index.year < 2025
    results = {
        "stress_early": compound(stress[prior]),
        "stress_late": compound(stress[~prior]),
        "stress_ex_best_month_relative": monthly.drop(monthly.idxmax()).prod() - 1,
        "p_cash": p_value(normal - cash, 42, 2),
        "p_equal": p_value(normal - paths["equal", 10].daily, 42, 2),
        "p_control": p_value(normal - paths["control", 10].daily, 42, 2),
        "dsr_100": deflated_sharpe(normal - cash, 100)["deflated_sharpe"],
    }
    results["passed"] = all(
        value < 0.05
        if name.startswith("p_")
        else value >= 0.95
        if name == "dsr_100"
        else value > 0
        for name, value in results.items()
    )
    return results


def portfolios(market, funds):
    idx = market.returns.index
    start = idx.searchsorted(START)
    cash = market.cash.iloc[start + 1 :]
    summary, verdict, breakdown = [], [], []
    wealth = pd.DataFrame({"cash": 100_000 * (1 + cash).cumprod()})
    paths = {}
    for label, names in BOOKS.items():
        returns = market.returns.loc[cash.index, list(names)]
        for rule in RULES:
            orders = {
                idx[i + 1]: allocation(market, funds, i, names, rule)
                for i in range(start, len(idx) - 1, HORIZON)
            }
            for bp in (10, 20):
                path = simulate(returns, cash, orders, bp / 10000)
                paths[rule, bp] = path
                wealth[f"{label}_{rule}_{bp}"] = path.wealth
                breakdown.append(
                    dict(
                        book=label,
                        rule=rule,
                        bp=bp,
                        **path[[*names, "interest", "fees"]].sum().to_dict(),
                    )
                )
                for period, select in periods(cash.index):
                    if not select.any():
                        continue
                    part = path[select]
                    summary.append(
                        dict(
                            book=label,
                            rule=rule,
                            bp=bp,
                            period=period,
                            costs=part.fees.sum(),
                            average_cash=part.cash_weight.mean(),
                            **metrics(part.daily, cash[select]),
                        )
                    )
        verdict.append(dict(book=label, **book_verdict(paths, cash)))
    return {
        "portfolios": pd.DataFrame(summary),
        "verdict": pd.DataFrame(verdict),
        "attribution": pd.DataFrame(breakdown),
        "wealth": wealth.rename_axis("date").reset_index(),
    }
