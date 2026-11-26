"""Named-gilt reference data, independent pricing checks and cashflow accounting.

Reference mid prices are not executable bid/ask or fills. All financing/borrow
charges are scenario assumptions and are retained with simulated results.
"""

from __future__ import annotations

import re
from fractions import Fraction
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
import QuantLib as ql

CALENDAR = ql.UnitedKingdom(ql.UnitedKingdom.Exchange)
DAYCOUNT = ql.ActualActual(ql.ActualActual.Bond)


def qdate(date) -> ql.Date:
    t = pd.Timestamp(date)
    return ql.Date(t.day, t.month, t.year)


def timestamp(date: ql.Date) -> pd.Timestamp:
    return pd.Timestamp(date.year(), date.month(), date.dayOfMonth())


def coupon_from_name(name: str) -> float:
    name = name.strip()
    if "%" in name:
        text = name.split("%")[0]
    else:
        legacy = re.match(r"^([\d\s./¼½¾⅛⅜⅝⅞]+)\s+Treasury", name, re.IGNORECASE)
        if legacy is None:
            raise ValueError("Unrecognised gilt coupon name")
        text = legacy[1]
    for fraction, ascii_value in {
        "¼": "1/4",
        "½": "1/2",
        "¾": "3/4",
        "⅛": "1/8",
        "⅜": "3/8",
        "⅝": "5/8",
        "⅞": "7/8",
    }.items():
        text = text.replace(fraction, " " + ascii_value)
    return sum(float(Fraction(part)) for part in text.split()) / 100


def instrument(maturity, coupon: float) -> ql.FixedRateBond:
    m = qdate(maturity)
    # Backward quasi-coupon schedule; pricing is restricted to standard
    # semiannual issues. First-coupon anomalies are surfaced by validation.
    start = m - ql.Period(100, ql.Years)
    schedule = ql.Schedule(
        start,
        m,
        ql.Period(6, ql.Months),
        CALENDAR,
        ql.Unadjusted,
        ql.Unadjusted,
        ql.DateGeneration.Backward,
        False,
    )
    return ql.FixedRateBond(
        1,
        100,
        schedule,
        [coupon],
        DAYCOUNT,
        ql.Following,
        100,
        ql.Date(),
        CALENDAR,
        ql.Period(6, ql.Days),
        CALENDAR,
        ql.Unadjusted,
        False,
    )


def settlement(trade_date) -> pd.Timestamp:
    return timestamp(CALENDAR.advance(qdate(trade_date), 1, ql.Days))


def read_dmo(root: Path, years: list[int]) -> tuple[pd.DataFrame, pd.DataFrame]:
    frames = []
    audit = []
    for year in years:
        path = root / "data/raw/completion" / f"dmo{year}.xls"
        raw = pd.read_excel(path, header=4, engine="xlrd").rename(
            columns=lambda c: re.sub(r"\s+", " ", str(c)).strip()
        )
        identity = ["Gilt Name", "ISIN Code", "Redemption Date"]
        raw[identity] = raw[identity].ffill()
        raw = raw.dropna(subset=["Close of Business Date", "Clean Price (£)"])
        excluded = raw["Gilt Name"].str.contains(
            "index|i-l|strip|undated|irredeemable", case=False, na=True
        )
        excluded |= ~raw["Gilt Name"].str.contains(
            r"\b(?:19|20)\d{2}$", regex=True, na=False
        )
        excluded |= ~raw["Gilt Name"].str.strip().str.match(
            r"^\d.*(?:%|Treasury)", na=False
        )
        f = raw.loc[~excluded].copy()
        mapping = {
            "Gilt Name": "name",
            "ISIN Code": "isin",
            "Redemption Date": "maturity",
            "Close of Business Date": "date",
            "Clean Price (£)": "clean",
            "Dirty Price (£)": "dirty",
            "Accrued Interest (£)": "accrued",
            "Yield (%)": "yield_pct",
            "Modified Duration": "duration",
        }
        f = f.rename(columns=mapping)
        missing = set(mapping.values()) - set(f.columns)
        if missing:
            raise ValueError(f"DMO schema missing {missing}")
        for col in ["clean", "dirty", "accrued", "yield_pct", "duration"]:
            f[col] = pd.to_numeric(f[col], errors="coerce")
        for col in ["date", "maturity"]:
            f[col] = pd.to_datetime(f[col], errors="raise")
        f["coupon"] = f.name.map(coupon_from_name)
        invalid = (
            f[["clean", "dirty", "accrued", "yield_pct", "duration"]].isna().any(axis=1)
            | (f.dirty <= 0)
            | (f.duration <= 0)
        )
        audit.append(
            {
                "year": year,
                "reference_rows": len(raw),
                "excluded_nonconventional_rows": int(excluded.sum()),
                "invalid_conventional_rows": int(invalid.sum()),
                "usable_conventional_rows": int((~invalid).sum()),
                "source_grade": "REVISED_REFERENCE_MID_PRICES_NOT_EXECUTABLE",
            }
        )
        f = f.loc[~invalid].copy()
        f["source_year"] = year
        frames.append(f)
    quotes = pd.concat(frames, ignore_index=True).sort_values(["date", "isin"])
    if quotes.duplicated(["date", "isin"]).any():
        raise ValueError("Duplicate DMO instrument/date quote")
    quotes["first_seen"] = quotes.groupby("isin").date.transform("min")
    quotes["seasoned_regular_schedule"] = (
        quotes.date - quotes.first_seen
    ).dt.days >= 365
    quotes["settlement"] = quotes.date.map(settlement)
    quotes["clean_dirty_identity_residual"] = (
        quotes.dirty - quotes.clean - quotes.accrued
    )
    quotes["reference_dv01_per_100"] = quotes.dirty * quotes.duration * 0.0001
    return quotes, pd.DataFrame(audit)


def validate_prices(quotes: pd.DataFrame, maximum: int = 1500) -> pd.DataFrame:
    ordered = quotes.sort_values(["isin", "date"])
    indices = np.unique(
        np.linspace(0, len(ordered) - 1, min(maximum, len(ordered))).astype(int)
    )
    sample = ordered.iloc[indices]
    bonds = {}
    rows = []
    for row in sample.itertuples():
        if row.isin not in bonds:
            bonds[row.isin] = instrument(row.maturity, row.coupon)
        bond = bonds[row.isin]
        settle = qdate(row.settlement)
        ql.Settings.instance().evaluationDate = qdate(row.date)
        calc_dirty = bond.dirtyPrice(
            row.yield_pct / 100, DAYCOUNT, ql.Compounded, ql.Semiannual, settle
        )
        calc_accrued = bond.accruedAmount(settle)
        rows.append(
            {
                "isin": row.isin,
                "date": str(row.date.date()),
                "name": row.name,
                "source_dirty": row.dirty,
                "source_yield_pct": row.yield_pct,
                "ql_dirty": calc_dirty,
                "dirty_error_per_100": calc_dirty - row.dirty,
                "source_accrued": row.accrued,
                "ql_accrued": calc_accrued,
                "accrued_error_per_100": calc_accrued - row.accrued,
                "clean_dirty_identity_error": row.clean_dirty_identity_residual,
                "seasoned_regular_schedule": row.seasoned_regular_schedule,
                "pricing_within_1p_per_100": abs(calc_dirty - row.dirty) <= 0.01,
                "accrual_within_1p_per_100": abs(calc_accrued - row.accrued) <= 0.01,
            }
        )
    return pd.DataFrame(rows)


def coupon_value_between(
    bond: ql.FixedRateBond, entry, exit, cash_rate: float
) -> tuple[float, float]:
    """Value at exit of coupon rights earned at ex-dividend during ownership.

    Cash paid by exit accrues to exit; earned but unpaid coupon is a discounted
    receivable. Buying during an existing ex-dividend window earns no coupon.
    """
    entry = pd.Timestamp(entry)
    exit = pd.Timestamp(exit)
    paid = 0.0
    receivable = 0.0
    for cashflow in bond.cashflows():
        coupon = ql.as_coupon(cashflow)
        if coupon is None:
            continue
        ex_date = timestamp(coupon.exCouponDate())
        pay_date = timestamp(coupon.date())
        if entry < ex_date <= exit:
            value = coupon.amount() * np.exp(
                cash_rate * (exit - pay_date).days / 365.25
            )
            if pay_date <= exit:
                paid += value
            else:
                receivable += value
    return paid, receivable


def price_risk(row, shock_bp: float) -> float:
    bond = instrument(row.maturity, row.coupon)
    ql.Settings.instance().evaluationDate = qdate(row.date)
    return bond.dirtyPrice(
        row.yield_pct / 100 + shock_bp / 10000,
        DAYCOUNT,
        ql.Compounded,
        ql.Semiannual,
        qdate(row.settlement),
    )


def observed_trade(
    entry: pd.DataFrame,
    exit: pd.DataFrame,
    direction: int,
    halfspread_bp: float,
    cash_rate_pct: float,
    capital: float = 1_000_000,
    funding_bp: float = 50,
    borrow_bp: float = 50,
    risk_per_leg: float = 100,
    sizing_quotes: pd.DataFrame | None = None,
    risk_weights: np.ndarray | None = None,
) -> dict:
    weights = (
        np.array([1.0, -1.0])
        if risk_weights is None
        else np.asarray(risk_weights, float)
    )
    if (
        len(entry) != len(weights)
        or len(exit) != len(weights)
        or not np.isfinite(weights).all()
        or direction not in (-1, 0, 1)
        or halfspread_bp < 0
        or capital <= 0
    ):
        raise ValueError(
            "Matched legs, finite risk weights and valid simulation assumptions required"
        )
    if entry["isin"].tolist() != exit["isin"].tolist():
        raise ValueError("Entry and exit instrument mismatch")
    e = entry.iloc[0].settlement
    x = exit.iloc[0].settlement
    dt = (x - e).days / 365.25
    if not 0 < dt < 1:
        raise ValueError("Invalid settlement holding interval")
    p0 = entry.dirty.to_numpy()
    p1 = exit.dirty.to_numpy()
    d0 = entry.reference_dv01_per_100.to_numpy()
    d1 = exit.reference_dv01_per_100.to_numpy()
    sizing = entry if sizing_quotes is None else sizing_quotes
    target_dv01 = sizing.reference_dv01_per_100.to_numpy()
    q = direction * risk_per_leg * weights / target_dv01
    gross = float(np.abs(q) @ sizing.dirty.to_numpy())
    scale = min(1.0, 2 * capital / gross) if gross > 0 else 1.0
    q *= scale
    cash = -float(q @ p0)
    cash_rate = cash_rate_pct / 100
    coupons = []
    receivables = []
    for row in entry.itertuples():
        b = instrument(row.maturity, row.coupon)
        paid, owed = coupon_value_between(b, e, x, cash_rate)
        coupons.append(paid)
        receivables.append(owed)
    coupon_cash = float(q @ np.array(coupons))
    coupon_receivable = float(q @ np.array(receivables))
    long_value = float(np.maximum(q, 0) @ p0)
    short_value = float(np.maximum(-q, 0) @ p0)
    funding = long_value * funding_bp / 10000 * dt
    borrow = short_value * borrow_bp / 10000 * dt
    spread = float(np.abs(q) @ (d0 + d1)) * halfspread_bp
    mark = float(q @ (p1 - p0))
    cash_interest = float(cash * np.expm1(cash_rate * dt))
    pnl = (
        mark
        + coupon_cash
        + coupon_receivable
        + cash_interest
        - funding
        - borrow
        - spread
    )
    direct = (
        float(q @ p1 + cash * np.exp(cash_rate * dt))
        + coupon_cash
        + coupon_receivable
        - funding
        - borrow
        - spread
    )
    if not np.isclose(pnl, direct, atol=1e-7):
        raise ValueError("Observed-instrument cash accounting failed")
    return {
        "mark_to_market": mark,
        "coupon_cash_value_at_exit": coupon_cash,
        "coupon_receivable_at_exit": coupon_receivable,
        "cash_financing": cash_interest,
        "funding_charge": funding,
        "borrow_charge": borrow,
        "spread_cost": spread,
        "net_pnl_currency": pnl,
        "capital_gbp": capital,
        "excess_return_on_fixed_capital": pnl / capital,
        "sizing_net_dv01": float(q @ target_dv01),
        "entry_net_dv01": float(q @ d0),
        "exit_net_dv01": float(q @ d1),
        "gross_leverage": float(np.abs(q) @ p0) / capital,
        "margin_fraction_assumed": 0.1,
        "margin_used": float(np.abs(q) @ p0) * 0.1,
        "q_short_tenor": q[0],
        "q_long_tenor": q[1],
        "sized_positions_per_100": ",".join(f"{value:.12g}" for value in q),
        "key_rate_dv01_at_entry": ",".join(f"{value:.12g}" for value in q * d0),
        "hold_years": dt,
        "entry_settlement": str(e.date()),
        "exit_settlement": str(x.date()),
    }


def instrument_study(
    quotes: pd.DataFrame, bank: pd.DataFrame, config: dict
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    dates = pd.Series(sorted(quotes.date.unique()))
    monthly = dates.groupby(dates.dt.to_period("M")).max().tolist()
    trades = []
    selection = []
    bydate = {
        pd.Timestamp(date): g.set_index("isin", drop=False)
        for date, g in quotes.groupby("date")
    }
    for origin, exitdate in pairwise(monthly):
        # DMO reference-price publication is not an intraday trade signal. Allow
        # two business days for information to be available before simulated entry.
        eligible_dates = dates[
            (dates > origin + pd.Timedelta(days=2)) & (dates < exitdate)
        ]
        if eligible_dates.empty:
            continue
        entrydate = eligible_dates.iloc[0]
        entryset = bydate[entrydate]
        exitset = bydate[exitdate]
        # Instruments must exist and have valid observations at both dates.
        candidates = bydate[pd.Timestamp(origin)].copy()
        candidates = candidates[candidates.seasoned_regular_schedule]
        candidates["years_remaining"] = (candidates.maturity - origin).dt.days / 365.25
        candidates = candidates[
            (candidates.years_remaining >= 1) & (candidates.years_remaining <= 10)
        ]
        if len(candidates) < 2:
            continue
        short = candidates.iloc[(candidates.years_remaining - 2).abs().argmin()]
        long_candidates = candidates[candidates["isin"] != short["isin"]]
        long = long_candidates.iloc[
            (long_candidates.years_remaining - 5).abs().argmin()
        ]
        sizing = pd.DataFrame([short, long]).reset_index(drop=True)
        if not set(sizing["isin"]).issubset(entryset.index) or not set(
            sizing["isin"]
        ).issubset(exitset.index):
            raise ValueError(
                "Preselected instrument lacks future mark; disclose missing mark, do not substitute another survivor"
            )
        entry = entryset.loc[sizing["isin"]].reset_index(drop=True)
        exit = exitset.loc[entry["isin"]].reset_index(drop=True)
        prior = bank[bank.date < entrydate]
        if prior.empty:
            continue
        rate = float(prior.rate.iloc[-1])
        selection.append(
            {
                "source_date": str(origin.date()),
                "entry_date": str(entrydate.date()),
                "exit_date": str(exitdate.date()),
                "short_isin": short["isin"],
                "long_isin": long["isin"],
                "short_name": short["name"],
                "long_name": long["name"],
                "short_years": short.years_remaining,
                "long_years": long.years_remaining,
                "signal": "UNCONDITIONAL_DURATION_NEUTRAL_BENCHMARK",
                "macro_strategy_not_inferred": "Source-price overlap too short for a 24-macro-decision training window",
            }
        )
        for strategy, direction in [
            ("long_short_curve", 1),
            ("short_long_curve", -1),
            ("cash", 0),
        ]:
            for spread in config["halfspread_bp"]:
                pnl = observed_trade(
                    entry,
                    exit,
                    direction,
                    spread,
                    rate,
                    config["starting_capital_gbp"],
                    config["funding_spread_bp"],
                    50,
                    config["risk_per_leg_gbp_per_bp"],
                    sizing_quotes=sizing,
                )
                trades.append(
                    {
                        "strategy": strategy,
                        "halfspread_bp": spread,
                        "entry_date": str(entrydate.date()),
                        "exit_date": str(exitdate.date()),
                        "short_isin": short["isin"],
                        "long_isin": long["isin"],
                        **pnl,
                        "price_grade": "OBSERVED_REFERENCE_MID_NOT_EXECUTABLE",
                        "cost_grade": "ASSUMED_HALFSPREAD_FUNDING_BORROW",
                    }
                )
    f = pd.DataFrame(trades)
    summary = []
    for (strategy, spread), g in f.groupby(["strategy", "halfspread_bp"]):
        cumulative = g.net_pnl_currency.cumsum()
        peaks = np.maximum.accumulate(np.r_[0, cumulative])[1:]
        r = g.excess_return_on_fixed_capital
        summary.append(
            {
                "strategy": strategy,
                "halfspread_bp": spread,
                "months": len(g),
                "net_pnl_currency": g.net_pnl_currency.sum(),
                "cumulative_excess_return_fixed_capital": g.net_pnl_currency.sum()
                / config["starting_capital_gbp"],
                "max_drawdown_currency": float((peaks - cumulative).max()),
                "max_gross_leverage": g.gross_leverage.max(),
                "max_abs_entry_net_dv01": g.entry_net_dv01.abs().max(),
                "sharpe_monthly_excess_annualised": float(
                    np.sqrt(12) * r.mean() / r.std(ddof=1)
                )
                if r.std(ddof=1) > 1e-12
                else float("nan"),
                "return_basis": "Monthly excess P&L / fixed £1m capital, not compounded NAV return",
            }
        )
    return f, pd.DataFrame(summary), pd.DataFrame(selection)


def stress_book(
    quotes: pd.DataFrame, selection: pd.DataFrame, config: dict
) -> pd.DataFrame:
    row = selection.iloc[-1]
    date = pd.Timestamp(row.entry_date)
    chosen = (
        quotes[
            (quotes.date == date) & quotes["isin"].isin([row.short_isin, row.long_isin])
        ]
        .set_index("isin")
        .loc[[row.short_isin, row.long_isin]]
        .reset_index(drop=True)
    )
    dv = chosen.reference_dv01_per_100.to_numpy()
    q = np.array([100 / dv[0], -100 / dv[1]])
    scenarios = [
        ("parallel_up_100", 100, 100),
        ("parallel_down_100", -100, -100),
        ("parallel_up_300", 300, 300),
        ("parallel_down_300", -300, -300),
        ("bear_steepener", 25, 100),
        ("bull_flattener", -25, -100),
        ("adverse_twist", 100, -100),
        ("reverse_twist", -100, 100),
    ]
    results = []
    for name, s1, s2 in scenarios:
        changed = np.array(
            [price_risk(r, shock) for r, shock in zip(chosen.itertuples(), [s1, s2])]
        )
        # Reprice the base with the same oracle to isolate the shock from source rounding.
        base = np.array([price_risk(r, 0) for r in chosen.itertuples()])
        plus = np.array([price_risk(r, 1) for r in chosen.itertuples()])
        minus = np.array([price_risk(r, -1) for r in chosen.itertuples()])
        oracle_dv01 = (minus - plus) / 2
        shocks = np.array([s1, s2])
        linear_oracle = float(-q @ (oracle_dv01 * shocks))
        quadratic = (
            linear_oracle + float(q @ ((plus + minus - 2 * base) * shocks**2)) / 2
        )
        pnl = float(q @ (changed - base))
        results.append(
            {
                "scenario": name,
                "short_shock_bp": s1,
                "long_shock_bp": s2,
                "full_revaluation_pnl": pnl,
                "linear_dv01_pnl": float(-q @ (dv * np.array([s1, s2]))),
                "oracle_linear_dv01_pnl": linear_oracle,
                "duration_convexity_approximation_pnl": quadratic,
                "linear_approximation_error": linear_oracle - pnl,
                "quadratic_approximation_error": quadratic - pnl,
                "capital_fraction": pnl / config["starting_capital_gbp"],
                "basis": "Last observed-reference benchmark entry; instantaneous yield scenarios, no probability assigned",
            }
        )
    return pd.DataFrame(results)
