"""Forecast realised overnight compounding separately from future price changes."""

from __future__ import annotations

import json
from fractions import Fraction

import numpy as np
import pandas as pd

from policy_gap.forecast_log import (
    CURVE_FILES,
    ROOT,
    parse_curves,
    read_bank_rate,
    sha256,
)
from policy_gap.mpc_forecast import EMERGENCY, votes
from policy_gap.sonia_book import HURDLE, broker
from policy_gap.sonia_signal import RAW, REFERENCE, SPEC, validate
from policy_gap.sterling import save
from policy_gap.sterling_evaluation import p_value
from policy_gap.strengthening_market import audited_bars, third_wednesday
from policy_gap.term_models import Curves, quarterly_start

OUT = ROOT / "outputs/sonia_accrual"
NEW_DATE = pd.Timestamp("2022-09-22")
ANNOUNCED = pd.Timestamp("2022-09-09")


def read_rate(path, field):
    raw = pd.read_csv(path)
    s = raw.set_index(pd.to_datetime(raw.DATE, format="%d %b %Y"))[field].sort_index()
    if not s.index.is_unique or not np.isfinite(s).all():
        raise ValueError("Missing or duplicate rate")
    return s


def compounded(rates, days):
    """Annualised simple percent from unevenly spaced daily percent fixings."""
    if (
        len(days) != len(rates)
        or len(days) == 0
        or min(days) <= 0
        or not np.isfinite(rates).all()
    ):
        raise ValueError("Invalid fixing intervals")
    return (
        36500
        * np.expm1(np.log1p(np.asarray(rates) * np.asarray(days) / 36500).sum())
        / sum(days)
    )


def settle(fixings, days):
    """ICE delivery rate rounded to four decimal places, in percent."""
    if not np.isfinite(fixings).all() or min(days) <= 0:
        raise ValueError("Incomplete accrual")
    amount = Fraction(1)
    for rate, n in zip(fixings, days, strict=True):
        amount *= 1 + Fraction(str(rate)) * int(n) / 36500
    rate = (amount - 1) * 36500 / int(sum(days))
    # Keep recurring fractions exact until the final half-tick decision.
    return (rate * 10000 + Fraction(1, 2)) // 1 / 10000


def announced(calendar, issue):
    known = calendar.difference(EMERGENCY)
    if issue < ANNOUNCED:
        known = known.where(known != NEW_DATE, NEW_DATE - pd.Timedelta(days=7))
    return known


def path(curves, bank, fixings, meetings, sessions, issue, dates):
    """Only access facts published at the issue close. Sessions include future holidays."""
    j = sessions.get_loc(issue)
    previous = sessions[j - 1]
    eligible = sessions[j - 22 : j - 1]
    observations = fixings.reindex(eligible)
    if len(eligible) != 21 or observations.isna().any():
        raise ValueError("Need 21 published fixings")
    basis = (observations - bank.loc[eligible]).median()
    policy = bank.loc[issue]
    initial = policy + basis
    terms = np.arange(1, 4) / 12
    quoted = 36500 * np.expm1(
        curves.zeros(curves.dates.get_loc(previous), terms) / 36500
    )
    periods = terms * 365
    baseline = (
        initial + (bank.loc[previous] - policy) * (issue - previous).days / periods
    )
    events = announced(meetings, issue)
    events = events[
        (events > issue) & (events <= previous + pd.Timedelta(days=periods.max()))
    ]
    distances = (events - previous).days.to_numpy()
    exposure = np.maximum(0, 1 - distances[None, :] / periods[:, None])
    delta = np.linalg.solve(
        exposure.T @ exposure + 0.05 * np.eye(len(events)),
        exposure.T @ (quoted - baseline),
    )
    projection = (
        initial + np.r_[0, delta.cumsum()][events.searchsorted(dates, side="right")]
    )
    # Last unpublished fixing may predate a rate decision at the issue close.
    prior = dates <= issue
    projection[prior] = bank.loc[dates[prior]].to_numpy() + basis
    known = dates <= eligible[-1]
    projection[known] = fixings.loc[dates[known]].to_numpy()
    return projection


def compare(rows):
    result = []
    for period, part in [("all", rows), *rows.groupby(rows.issue.dt.year)]:
        err = 100 * (part.predicted - part.actual)
        for benchmark in ("ois", "last"):
            base = (100 * (part[benchmark] - part.actual)) ** 2
            loss = err**2
            result.append(
                {
                    "period": period,
                    "n": len(part),
                    "reference": benchmark,
                    "rmse_bp": np.sqrt(loss.mean()),
                    "reference_rmse_bp": np.sqrt(base.mean()),
                    "mae_bp": err.abs().mean(),
                    "skill": 1 - loss.mean() / base.mean()
                    if base.mean() > 0
                    else np.nan,
                    "adjusted_p": p_value(base - loss, 42, 4)
                    if period == "all"
                    else np.nan,
                }
            )
    return pd.DataFrame(result)


def rate_replay(curves, bank, fixings, meetings, index):
    dates = curves.dates
    rows = []
    for j in range(dates.searchsorted("2019-01-01"), len(dates) - 22):
        issue = dates[j]
        span = dates[j + 1 : j + 23]
        if span[-1] > index.index[-1]:
            continue
        days = np.diff(span.to_numpy(dtype="datetime64[D]")).astype(int)
        predicted = path(curves, bank, fixings, meetings, dates, issue, span[:-1])
        actual = compounded(fixings.loc[span[:-1]].to_numpy(), days)
        official = (index.loc[span[-1]] / index.loc[span[0]] - 1) * 36500 / days.sum()
        if abs(actual - official) > 0.0001:
            raise ValueError("SONIA index does not reconcile")
        rows.append(
            {
                "issue": issue,
                "predicted": compounded(predicted, days),
                "actual": actual,
                "ois": curves.forward(j - 1, span[0], span[-1]),
                "last": compounded(np.full(len(days), fixings.loc[dates[j - 2]]), days),
            }
        )
    return pd.DataFrame(rows)


def expiry_replay(curves, bank, fixings, meetings, index):
    prices = broker()
    code = 522330841
    payload = json.loads(
        (ROOT / f"data/raw/strengthening/history_{code}.json").read_text()
    )
    bars = audited_bars(payload, code)
    usable = bars.loc[bars.eligible_bar].set_index("session_date").close
    usable.index = pd.to_datetime(usable.index)
    prices[third_wednesday("202412")] = usable
    sessions = curves.dates
    rows = []
    for month in pd.date_range("2024-12-01", periods=8, freq="QS-DEC"):
        start = third_wednesday(month.strftime("%Y%m"))
        end = quarterly_start(start)
        last = sessions.get_loc(end)
        issue, entry = sessions[last - 43 : last - 41]
        span = sessions[sessions.get_loc(start) : last + 1]
        days = np.diff(span.to_numpy(dtype="datetime64[D]")).astype(int)
        estimate = path(curves, bank, fixings, meetings, sessions, issue, span[:-1])
        predicted = 100 - compounded(estimate, days)
        delivery = 100 - settle(fixings.loc[span[:-1]].to_numpy(), days)
        verified = 100 - (index.loc[end] / index.loc[start] - 1) * 36500 / days.sum()
        if abs(verified - delivery) > 0.0001:
            raise ValueError("Settlement failed index cross-check")
        decision, fill = prices.loc[[issue, entry], start].to_numpy()
        if not np.isfinite([decision, fill]).all():
            raise ValueError("No eligible futures mark")
        edge = 100 * (predicted - decision)
        direction = int(np.sign(edge))
        qty = direction if abs(edge) > HURDLE else 0
        change = 2500 * (delivery - fill)
        rows.append(
            {
                "delivery": str(start.date()),
                "issue": str(issue.date()),
                "entry": str(entry.date()),
                "expiry": str(end.date()),
                "year": end.year,
                "edge_bp": edge,
                "side": qty,
                "forecast_error_bp": 100 * (predicted - delivery),
                "market_error_bp": 100 * (decision - delivery),
                "fill_error_bp": 100 * (fill - delivery),
                "gross": change * qty,
                "net": change * qty - 14.5 * abs(qty),
                "double": change * qty - 27 * abs(qty),
                "four": change * qty - 52 * abs(qty),
                "forced": change * direction - 14.5 * abs(direction),
                "long": change - 14.5,
                "short": -change - 14.5,
            }
        )
    return pd.DataFrame(rows)


def verdict(scores, book):
    overall = scores.loc[scores.period == "all"]
    mse = (book.forecast_error_bp**2).mean()
    skill = 1 - mse / (book.market_error_bp**2).mean()
    result = {
        "rate_pass": bool(((overall.skill > 0) & (overall.adjusted_p < 0.05)).all()),
        "quarters": len(book),
        "trades": int(book.side.abs().sum()),
        "settlement_skill": skill,
        "skill_against_fill": 1 - mse / (book.fill_error_bp**2).mean(),
        "without_best": book.net.sum() - book.net.max(),
        **book[["gross", "net", "double", "four", "forced", "long", "short"]]
        .sum()
        .to_dict(),
    }
    result["economic_screen"] = bool(
        skill > 0
        and (book.groupby("year").double.sum() > 0).all()
        and result["without_best"] > 0
        and result["net"] > max(0, result["long"], result["short"])
    )
    return pd.DataFrame([result])


def main():
    validate()
    sources = json.loads(SPEC.with_name("sonia_accrual_inputs.json").read_text())
    for name, expected in sources["files"].items():
        if sha256((ROOT / name).read_bytes()) != expected:
            raise ValueError(f"Changed input {name}")
    bank = read_bank_rate(REFERENCE / "bank_rate.csv")
    curves = Curves(parse_curves([REFERENCE / f for f in CURVE_FILES]))
    meetings = votes(REFERENCE / "mpc.xlsx", bank).index
    fixing = read_rate(REFERENCE / "sonia.csv", "IUDSOIA")
    index = read_rate(RAW / "sonia_index.csv", "IUDZOS2")
    rows = rate_replay(curves, bank, fixing, meetings, index)
    scores = compare(rows)
    book = expiry_replay(curves, bank, fixing, meetings, index)
    summary = verdict(scores, book)
    for name, table in (("forecast", scores), ("expiries", book), ("verdict", summary)):
        save(table, OUT / f"{name}.csv")
    print(scores.head(2).round(4).to_string(index=False))
    print(summary.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
