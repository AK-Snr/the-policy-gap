"""Delayed, same-expiry SONIA mark simulation. See research/strengthening/DAILY_PROTOCOL.md."""

from __future__ import annotations

from itertools import pairwise

import numpy as np
import pandas as pd

from policy_gap.strengthening_market import (
    SONIA_POINT_VALUE,
    SONIA_STANDARD_TICK,
    third_wednesday,
)

TICK = SONIA_POINT_VALUE * SONIA_STANDARD_TICK
FEE = 2.0
SPLIT = pd.Timestamp("2026-01-01")
RULES = (
    "anchor",
    "extrapolation",
    "trend_5",
    "trend_20",
    "trend_60",
    "reversal_5",
    "reversal_20",
    "reversal_60",
)


def daily_panel(
    bars, registry, sessions, bank, *, first="2024-11-27", last="2026-11-20"
):
    """Identify the expiry by calendar before consulting eligible observations."""
    curve = registry[registry.family == "sonia_3m"].copy()
    curve["start"] = curve.contract_month.map(third_wednesday)
    curve = curve.sort_values("start")
    if curve.start.duplicated().any():
        raise ValueError("Ambiguous quarterly expiry")
    prices = bars[bars.eligible_bar].pivot(
        index="session_date", columns="contract_id", values="close"
    )
    prices.index = pd.to_datetime(prices.index)
    dates = sessions[(sessions >= first) & (sessions <= last)]
    if not dates.is_monotonic_increasing or not dates.is_unique or len(dates) < 63:
        raise ValueError("Expected an ordered session calendar with sufficient history")
    prices = prices.reindex(dates)
    rate = bank.set_index(
        pd.to_datetime(bank.DATE, format="%d %b %Y")
    ).IUDBEDR.sort_index()
    rows = []
    for i in range(61, len(dates) - 1):
        signal, entry, exit_day = dates[i - 1 : i + 2]
        if entry < SPLIT <= exit_day:
            continue
        contract = curve[curve.start > entry].iloc[0]
        marks = prices[contract.contract_id]
        if marks.iloc[i : i + 2].isna().any():
            raise ValueError(
                f"Missing required mark on {entry.date()} or {exit_day.date()}"
            )
        past = marks.iloc[:i]
        spot = rate.loc[rate.index < signal].iloc[-1] - 0.05
        anchor = (100 - past.iloc[-1] - spot) / 0.10
        scores = {"anchor": anchor, "extrapolation": -anchor}
        vol = past.tail(21).diff().std() if past.tail(21).notna().all() else np.nan
        for window in (5, 20, 60):
            scale = 0.5 * np.sqrt(window) * vol
            change = past.iloc[-1] - past.iloc[-window - 1]
            strength = change / scale if scale > 0 else np.nan
            scores[f"trend_{window}"] = strength
            scores[f"reversal_{window}"] = -strength
        rows.append(
            dict(
                signal=signal,
                entry=entry,
                exit=exit_day,
                contract_id=contract.contract_id,
                start=contract.start,
                entry_mark=marks.iloc[i],
                exit_mark=marks.iloc[i + 1],
                **scores,
            )
        )
    return pd.DataFrame(rows).set_index("entry")


def positions(scores: pd.DataFrame) -> pd.DataFrame:
    """Hysteresis prevents repeated entry costs for signals drifting inside the band."""
    state = np.zeros(scores.shape[1], dtype=int)
    history = []
    for values in scores.to_numpy():
        state = np.where(np.isfinite(values) & (values * state > 0), state, 0)
        state = np.where(
            np.isfinite(values) & (np.abs(values) >= 1), np.sign(values), state
        )
        history.append(state)
    return pd.DataFrame(history, index=scores.index, columns=scores.columns).astype(int)


def account(panel, sides):
    """Each column is a separate one-contract strategy on identical sessions."""
    if not panel.index.equals(sides.index) or not sides.isin([-1, 0, 1]).all().all():
        raise ValueError("Unmatched or invalid daily positions")
    previous = sides.shift(fill_value=0)
    turnover = (sides - previous).abs()
    roll = panel.contract_id.ne(panel.contract_id.shift())
    turnover.loc[roll] = (sides.abs() + previous.abs()).loc[roll]
    turnover.iloc[-1] += sides.iloc[-1].abs()
    gross = sides.mul((panel.exit_mark - panel.entry_mark) * SONIA_POINT_VALUE, axis=0)
    return gross, turnover


def eligible(net, sides):
    ratio = net.mean() / net.std().replace(0, np.nan)
    valid = (net.sum() - net.max() > 0) & (net.sum() > 0) & (sides.abs().sum() >= 20)
    return (
        ratio[valid].dropna().sort_index().sort_values(ascending=False, kind="stable")
    )


def select(panel, sides):
    """Fit once on development, then refit the separate committee monthly."""
    audit = []
    committee = pd.Series(0, index=sides.index, dtype=int)
    locked = "cash"
    for month, block in panel.groupby(panel.index.to_period("M")):
        cutoff = block.signal.iloc[0]
        history = panel.index[panel.exit < cutoff]
        if len(history) < 20:
            continue
        if block.index[0] >= SPLIT and not any(a["kind"] == "locked" for a in audit):
            development = history[history < SPLIT]
            gross, units = account(panel.loc[development], sides.loc[development])
            rank = eligible(gross - units * (TICK + FEE) / 2, sides.loc[development])
            locked = rank.index[0] if len(rank) else "cash"
            audit.append(
                {
                    "kind": "locked",
                    "month": str(month),
                    "cutoff": cutoff,
                    "last_exit": panel.loc[development[-1], "exit"],
                    "selected": locked,
                    "observations": len(development),
                }
            )
        recent = history[-126:]
        gross, units = account(panel.loc[recent], sides.loc[recent])
        rank = eligible(gross - units * (TICK + FEE) / 2, sides.loc[recent])
        chosen = rank.index[:3]
        if len(chosen):
            committee.loc[block.index] = np.sign(
                sides.loc[block.index, chosen].sum(axis=1)
            ).astype(int)
        audit.append(
            {
                "kind": "committee",
                "month": str(month),
                "cutoff": cutoff,
                "last_exit": panel.loc[recent[-1], "exit"],
                "selected": ",".join(chosen) or "cash",
                "observations": len(recent),
            }
        )
    return locked, committee, pd.DataFrame(audit)


def bootstrap(net, block=10):
    """Paired circular blocks preserve cross-rule dependence and short-run clustering."""
    rng = np.random.default_rng(20261216)
    n = len(net)
    if not 1 <= block <= n:
        raise ValueError("Invalid resampling block length")
    starts = rng.integers(n, size=(4000, (n + block - 1) // block, 1))
    indices = ((starts + np.arange(block)) % n).reshape(4000, -1)[:, :n]
    values = net.to_numpy()
    draws = np.column_stack([column[indices].sum(axis=1) for column in values.T])
    observed = values.sum(axis=0)
    se = draws.std(axis=0, ddof=1)
    active = se > 1e-10
    adjusted = np.ones(len(se))
    if active.any():
        maximum = ((draws[:, active] - observed[active]) / se[active]).max(axis=1)
        adjusted[active] = (
            1 + (maximum[:, None] >= observed[active] / se[active]).sum(axis=0)
        ) / (len(draws) + 1)
    return pd.DataFrame(
        {
            "lower95": np.quantile(draws, 0.025, axis=0),
            "upper95": np.quantile(draws, 0.975, axis=0),
            "adjusted_p": adjusted,
        },
        index=net.columns,
    )


def daily_study(broker, sessions, bank):
    panel = daily_panel(
        broker["broker_historical_bars"],
        broker["broker_contract_registry"],
        sessions,
        bank,
    )
    sides = positions(panel[list(RULES)])
    locked, committee, selection = select(panel, sides)
    sides = sides.assign(committee=committee, always_long=1, always_short=-1, cash=0)
    results, curves, audit = [], [], []
    for sample, subset in (
        ("development", panel[panel.index < SPLIT]),
        ("evaluation", panel[panel.index >= SPLIT]),
    ):
        book = sides.loc[subset.index]
        gross, units = account(subset, book)
        net = gross - units * (TICK + FEE) / 2
        inference = bootstrap(net)
        monthly = net.groupby(net.index.to_period("M")).sum()
        for name in book:
            pnl = net[name]
            equity = pnl.cumsum()
            trips = units[name].sum() / 2
            total = pnl.sum()
            stress = total - trips * TICK
            ex_month = total - monthly[name].max()
            test = inference.loc[name]
            results.append(
                dict(
                    sample=sample,
                    strategy=name,
                    locked=name == locked and sample == "evaluation",
                    sessions=len(pnl),
                    exposed=int(book[name].abs().sum()),
                    round_trips=trips,
                    gross_gbp=gross[name].sum(),
                    net_gbp=total,
                    double_gbp=stress,
                    four_ticks_gbp=total - 3 * trips * TICK,
                    drawdown_gbp=(equity.cummax().clip(lower=0) - equity).max(),
                    ex_best_day_gbp=total - pnl.max(),
                    ex_best_month_gbp=ex_month,
                    break_even_ticks=(gross[name].sum() / trips - FEE) / TICK
                    if trips
                    else np.nan,
                    **test.to_dict(),
                    passes_screen=sample == "evaluation"
                    and stress > 0
                    and ex_month > 0
                    and test.adjusted_p < 0.05,
                )
            )
            curves.append(
                pd.DataFrame(
                    {
                        "sample": sample,
                        "strategy": name,
                        "date": subset.exit,
                        "cumulative_gbp": equity,
                        "cumulative_sides": units[name].cumsum(),
                    }
                )
            )
            audit.append(
                subset.assign(
                    strategy=name,
                    side=book[name],
                    turnover=units[name],
                    gross_gbp=gross[name],
                    net_gbp=pnl,
                )
            )
    # Only publish month-end summaries. Contract-level marks stay in the local audit.
    curves = pd.concat(curves, ignore_index=True)
    monthly_curves = curves.groupby(
        ["sample", "strategy", curves.date.dt.to_period("M")]
    ).tail(1)
    return {
        "daily_metrics": pd.DataFrame(results),
        "daily_curves": monthly_curves,
        "daily_selection": selection,
    }, pd.concat(audit).reset_index()


def dated_forward(curve, valuation, start):
    """ACT/365 simple percent rate implied by two discount factors 91 days apart."""
    from policy_gap.relative_value import zero_price

    years = (start - valuation).days / 365
    tenor = 91 / 365
    return (
        100 * (zero_price(curve, years) / zero_price(curve, years + tenor) - 1) / tenor
    )


def historical_challenge(curves, bank):
    """Post-selection check using disjoint, latest-vintage fitted OIS history."""
    curves = curves[curves.date < "2024-11-01"]
    available = curves.groupby("date").available_at.max().sort_index()
    dates = available.index
    entries = dates[~dates.to_period("M").duplicated()]
    marks = curves.pivot(
        index="date", columns="maturity", values="spot_pct_cc"
    ).sort_index(axis=1)
    rates = bank.set_index(
        pd.to_datetime(bank.DATE, format="%d %b %Y")
    ).IUDBEDR.sort_index()
    records = []
    for entry, exit_day in pairwise(entries[1:]):
        signal = dates[dates.get_loc(entry) - 1]
        cutoff = signal.tz_localize("UTC") + pd.Timedelta(hours=17)
        source = available.index[available <= cutoff][-1]
        start = entry + pd.Timedelta(days=91)
        signal_rate, initial, final = (
            dated_forward(marks.loc[day].dropna(), day, start)
            for day in (source, entry, exit_day)
        )
        gap = signal_rate - (rates.loc[rates.index < signal].iloc[-1] - 0.05)
        records.append(
            {
                "signal": signal,
                "source": source,
                "available_at": available.loc[source],
                "entry": entry,
                "exit": exit_day,
                "start": start,
                "gap_bp": 100 * gap,
                "long_change_bp": 100 * (initial - final),
            }
        )
    frame = pd.DataFrame(records)
    anchor = positions(frame[["gap_bp"]] / 10).gap_bp
    rows = []
    for name, side in [
        ("anchor", anchor),
        ("extrapolation", -anchor),
        ("always_long", 1),
        ("always_short", -1),
    ]:
        out = frame.assign(strategy=name, side=side)
        out["gross_gbp"] = out.long_change_bp * out.side * SONIA_POINT_VALUE / 100
        out["net_gbp"] = out.gross_gbp - out.side.abs() * (TICK + FEE)
        out["double_gbp"] = out.net_gbp - out.side.abs() * TICK
        rows.append(out)
    return pd.concat(rows, ignore_index=True)
