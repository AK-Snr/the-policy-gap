"""Costed hypothetical cashflow simulation on genuine fitted OIS curves.

This is latest-vintage market-curve development research, not tradable bond returns.
"""

from __future__ import annotations

from itertools import pairwise

import numpy as np
import pandas as pd

from policy_gap.behaviour import (
    FEATURES,
    PolicyLogit,
    interval_path_mean,
    macro_features,
    project_paths,
)


def zero_price(curve: pd.Series, maturity: float) -> float:
    t = curve.index.to_numpy(dtype=float)
    if not np.isfinite(maturity) or maturity < t.min() or maturity > t.max():
        raise ValueError("No curve extrapolation permitted")
    return float(
        100 * np.exp(-np.interp(maturity, t, curve.to_numpy()) / 100 * maturity)
    )


def cashflow_trade(
    entry: pd.Series,
    exit: pd.Series,
    dt: float,
    direction: int,
    halfspread_bp: float,
    funding_bp: float = 50,
    risk_per_leg: float = 100,
) -> dict:
    """Two hypothetical zero-coupon legs, initial cash balances exact marked PV.

    Positive direction longs 2y/shorts 5y. Price risk is currency per 100 face.
    Market curves in annual continuously compounded percent units.
    """
    if (
        not 0 < dt < 1
        or direction not in (-1, 0, 1)
        or halfspread_bp < 0
        or funding_bp < 0
        or risk_per_leg <= 0
    ):
        raise ValueError("Invalid strategy inputs")
    tenors = np.array([2.0, 5.0])
    remaining = tenors - dt
    p0 = np.array([zero_price(entry, t) for t in tenors])
    p1 = np.array([zero_price(exit, t) for t in remaining])
    frozen = np.array([zero_price(entry, t) for t in remaining])
    d0 = tenors * p0 * 0.0001
    d1 = remaining * p1 * 0.0001
    q = direction * np.array([risk_per_leg / d0[0], -risk_per_leg / d0[1]])
    cash = -float(q @ p0)
    short_rate = float(np.interp(1 / 12, entry.index, entry.to_numpy())) / 100
    cash_financing = cash * np.expm1(short_rate * dt)
    gross_value = float(np.abs(q) @ p0)
    funding = gross_value * funding_bp / 10000 * dt
    costs = float(np.abs(q) @ (d0 + d1)) * halfspread_bp
    carry = float(q @ (frozen - p0))
    curve_move = float(q @ (p1 - frozen))
    net = carry + curve_move + cash_financing - funding - costs
    direct = float(q @ p1 + cash * np.exp(short_rate * dt)) - funding - costs
    if not np.isclose(net, direct, atol=1e-7):
        raise ValueError("Trade P&L reconciliation failed")
    return {
        "carry_roll": carry,
        "curve_move": curve_move,
        "cash_financing": cash_financing,
        "funding_charge": funding,
        "spread_cost": costs,
        "net_pnl": net,
        "entry_net_dv01": float(q @ d0),
        "gross_entry_value": gross_value,
        "q2": q[0],
        "q5": q[1],
        "exit_parallel_dv01": float(q @ d1),
        "hold_years": dt,
    }


def run_simulation(
    curves: pd.DataFrame,
    decisions: pd.DataFrame,
    obs: pd.DataFrame,
    bank: pd.DataFrame,
    config: dict,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    frames = {
        pd.Timestamp(date): g.set_index("maturity").spot_pct_cc.sort_index()
        for date, g in curves.groupby("date")
    }
    dates = pd.Series(sorted(frames))
    # Require source curve available before origin; never mark at an earlier curve.
    month_ends = dates.groupby(dates.dt.to_period("M")).max().tolist()
    origins = [
        (a, b)
        for a, b in pairwise(month_ends)
        if b < pd.Timestamp(config["holdout_start"])
    ]
    rows = []
    for date, exitdate in origins:
        stamp = (date + pd.Timedelta(days=3)).tz_localize("UTC")
        if stamp >= exitdate.tz_localize("UTC"):
            continue
        information_cutoff = date.tz_localize("UTC") + pd.Timedelta(hours=17)
        train = decisions[
            pd.to_datetime(decisions.event, utc=True) < information_cutoff
        ]
        # Execution delayed to first actual source curve at/after the signal timestamp.
        eligible = dates[(dates >= stamp.tz_localize(None)) & (dates < exitdate)]
        if len(train) < 24 or eligible.empty:
            continue
        execution = eligible.iloc[0]
        past_bank = bank[bank.date <= information_cutoff.tz_localize(None)]
        if past_bank.empty:
            continue
        f = macro_features(
            obs, information_cutoff.isoformat(), float(past_bank.rate.iloc[-1])
        )
        if f is None:
            continue
        model = PolicyLogit().fit(train[FEATURES].to_numpy(), train.outcome.to_numpy())
        paths = project_paths(
            model, np.array([f[k] for k in FEATURES]), train, config["seed"], count=1000
        )
        predicted = float(interval_path_mean(paths, 0.25, 0.5).mean())
        source = frames[date]
        zero = lambda t, source=source: np.interp(t, source.index, source.to_numpy())
        market = (zero(0.5) * 0.5 - zero(0.25) * 0.25) / 0.25
        gap = predicted - market
        signal = -int(np.sign(gap)) if abs(gap) >= 0.25 else 0
        dt = (exitdate - execution).days / 365.25
        for strategy, direction in [
            ("macro_gap", signal),
            ("unconditional_curve", 1),
            ("cash", 0),
        ]:
            for spread in (0.5, 1.0, 2.0, 5.0):
                pnl = cashflow_trade(
                    frames[execution], frames[exitdate], dt, direction, spread
                )
                rows.append(
                    {
                        "signal_date": stamp.isoformat(),
                        "source_curve_date": date.date().isoformat(),
                        "entry_date": execution.date().isoformat(),
                        "exit_date": exitdate.date().isoformat(),
                        "strategy": strategy,
                        "halfspread_bp": spread,
                        "gap_pct_cc": gap,
                        "direction": direction,
                        "training_last_event": train.event.iloc[-1],
                        **pnl,
                        "classification": "HYPOTHETICAL_CASHFLOWS_LATEST_VINTAGE_CURVE_DEVELOPMENT",
                    }
                )
    trades = pd.DataFrame(rows)
    if trades.empty:
        raise ValueError("Insufficient eligible strategy development origins")
    stats = []
    for (strategy, spread), g in trades.groupby(["strategy", "halfspread_bp"]):
        cumulative = g.net_pnl.cumsum()
        peak = np.maximum.accumulate(np.r_[0, cumulative])
        stats.append(
            {
                "strategy": strategy,
                "halfspread_bp": spread,
                "months": len(g),
                "active_months": int((g.direction != 0).sum()),
                "net_pnl_currency": g.net_pnl.sum(),
                "max_drawdown_currency": float(np.max(peak[1:] - cumulative)),
                "spread_cost_currency": g.spread_cost.sum(),
                "funding_charge_currency": g.funding_charge.sum(),
                "max_abs_entry_net_dv01": g.entry_net_dv01.abs().max(),
                "capital_based_returns": "NOT_REPORTED_NO_CAPITAL_DENOMINATOR",
            }
        )
    return trades, pd.DataFrame(stats)
