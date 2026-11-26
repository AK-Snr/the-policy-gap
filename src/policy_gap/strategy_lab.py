"""Declared 2s10s, 2s5s10s and front-end reference-price benchmarks."""

from __future__ import annotations

from itertools import pairwise

import numpy as np
import pandas as pd

from policy_gap.gilts import observed_trade


def primary_strategy_study(
    quotes: pd.DataFrame, bank: pd.DataFrame, config: dict
) -> dict:
    dates = pd.Series(sorted(quotes.date.unique()))
    monthly = dates.groupby(dates.dt.to_period("M")).max().tolist()
    bydate = {
        pd.Timestamp(day): f.set_index("isin", drop=False)
        for day, f in quotes.groupby("date")
    }
    definitions = {
        "curve_2s10s": (np.array([2.0, 10.0]), np.array([1.0, -1.0])),
        "butterfly_2s5s10s": (np.array([2.0, 5.0, 10.0]), np.array([0.5, -1.0, 0.5])),
        "front_end_duration": (np.array([2.0, 5.0]), np.array([1.0, 0.0])),
    }
    output, selections = [], []
    for origin, exit_date in pairwise(monthly):
        eligible = dates[(dates > origin + pd.Timedelta(days=2)) & (dates < exit_date)]
        if eligible.empty:
            continue
        entry_date = eligible.iloc[0]
        for strategy, (tenors, weights) in definitions.items():
            universe = bydate[pd.Timestamp(origin)].copy()
            universe["years"] = (universe.maturity - origin).dt.days / 365.25
            universe = universe[
                universe.seasoned_regular_schedule & universe.years.between(1, 15)
            ]
            chosen = []
            for tenor in tenors:
                candidate = universe.loc[(universe.years - tenor).abs().idxmin()]
                chosen.append(candidate)
                universe = universe.drop(index=candidate["isin"])
            sizing = pd.DataFrame(chosen).reset_index(drop=True)
            for day in (entry_date, exit_date):
                if not set(sizing["isin"]).issubset(bydate[day].index):
                    raise ValueError(
                        "Lagged strategy selection lacks later reference mark; no survivor substitution"
                    )
            entry = bydate[entry_date].loc[sizing["isin"]].reset_index(drop=True)
            exit_quotes = bydate[exit_date].loc[sizing["isin"]].reset_index(drop=True)
            rate = float(bank[bank.date < entry_date].rate.iloc[-1])
            selections.append(
                {
                    "strategy": strategy,
                    "source_date": str(origin.date()),
                    "entry_date": str(entry_date.date()),
                    "exit_date": str(exit_date.date()),
                    "instruments": ",".join(sizing["isin"]),
                    "source_maturities_years": ",".join(
                        f"{x:.6f}" for x in sizing.years
                    ),
                    "target_key_rate_weights": ",".join(map(str, weights)),
                    "signal": "UNCONDITIONAL_BENCHMARK_NOT_POLICY_ALPHA",
                }
            )
            for direction in (-1, 1):
                for spread in config["halfspread_bp"]:
                    result = observed_trade(
                        entry,
                        exit_quotes,
                        direction,
                        spread,
                        rate,
                        config["starting_capital_gbp"],
                        config["funding_spread_bp"],
                        config["borrow_spread_bp"],
                        config["risk_per_leg_gbp_per_bp"],
                        sizing_quotes=sizing,
                        risk_weights=weights,
                    )
                    output.append(
                        {
                            "strategy": strategy,
                            "direction": direction,
                            "halfspread_bp": spread,
                            "entry_date": str(entry_date.date()),
                            "exit_date": str(exit_date.date()),
                            "instruments": ",".join(sizing["isin"]),
                            **result,
                            "grade": "OBSERVED_REFERENCE_MIDS_WITH_ASSUMED_COSTS",
                        }
                    )
    trades = pd.DataFrame(output)
    scores = []
    for (strategy, direction, spread), f in trades.groupby(
        ["strategy", "direction", "halfspread_bp"]
    ):
        cumulative = f.net_pnl_currency.cumsum()
        peak = np.maximum.accumulate(np.r_[0, cumulative])[1:]
        returns = f.excess_return_on_fixed_capital
        gross = f.net_pnl_currency + f.spread_cost
        dv_cost = f.spread_cost / spread
        scores.append(
            {
                "strategy": strategy,
                "direction": direction,
                "halfspread_bp": spread,
                "months": len(f),
                "net_pnl_currency": f.net_pnl_currency.sum(),
                "total_excess_return_fixed_capital": returns.sum(),
                "max_drawdown_currency": float((peak - cumulative).max()),
                "max_gross_leverage": f.gross_leverage.max(),
                "max_abs_entry_net_dv01": f.entry_net_dv01.abs().max(),
                "sharpe_monthly_excess_annualised": np.sqrt(12)
                * returns.mean()
                / returns.std(ddof=1),
                "spread_break_even_bp_after_other_assumed_costs": gross.sum()
                / dv_cost.sum(),
                "return_basis": "Monthly excess P&L / fixed capital; not compounded NAV or executable alpha",
            }
        )
    return {
        "primary_strategy_trades": trades,
        "primary_strategy_metrics": pd.DataFrame(scores),
        "primary_strategy_selection": pd.DataFrame(selections),
    }
