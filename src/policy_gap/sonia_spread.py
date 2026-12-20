"""Final diagnostic of pricing gaps between adjacent quarterly SO3 maturities."""

from __future__ import annotations

from functools import cache

import numpy as np
import pandas as pd

from policy_gap.forecast_log import CURVE_FILES, ROOT, parse_curves
from policy_gap.sonia_book import HURDLE, broker
from policy_gap.sonia_signal import REFERENCE, validate
from policy_gap.sterling import save
from policy_gap.sterling_evaluation import p_value
from policy_gap.term_models import Curves, quarterly_start

OUT = ROOT / "outputs/sonia_spread"
HOLD = 5


def opportunities(curves, prices, start, stop):
    dates = curves.dates
    marks = prices.reindex(dates)

    @cache
    def basis(i, near, far):
        future = marks.at[dates[i], near] - marks.at[dates[i], far]
        fair = curves.forward(i, far, quarterly_start(far)) - curves.forward(
            i, near, far
        )
        return (future - fair) * 100

    rows = []
    for i in range(
        dates.searchsorted(start), dates.searchsorted(stop, side="right") - HOLD
    ):
        if i < 22:
            continue
        near = quarterly_start(dates[i])
        far = quarterly_start(near)
        window = np.array([basis(j, near, far) for j in range(i - 22, i - 1)])
        if not np.isfinite(window).all():
            continue
        signal = np.median(window[:-1]) - window[-1]
        quotes = marks.loc[[dates[i], dates[i + HOLD]], [near, far]]
        if not np.isfinite(quotes).all().all():
            raise ValueError("Required spread leg missing at entry or exit")
        pnl = 100 * (quotes[near] - quotes[far]).diff().iloc[-1]
        rows.append(
            {
                "issue": dates[i - 1],
                "entry": dates[i],
                "exit": dates[i + HOLD],
                "near": near,
                "far": far,
                "forecast_bp": signal,
                "actual_bp": pnl,
            }
        )
    return pd.DataFrame(rows)


def trades(frame):
    after = pd.Timestamp.min
    result = []
    for row in frame.itertuples():
        if row.entry <= after or abs(row.forecast_bp) <= 2 * HURDLE:
            continue
        qty = int(np.sign(row.forecast_bp))
        change = row.actual_bp * 25
        gross = qty * change
        result.append(
            {
                "issue": row.issue,
                "entry": row.entry,
                "exit": row.exit,
                "near": row.near,
                "far": row.far,
                "side": qty,
                "forecast_bp": row.forecast_bp,
                "gross": gross,
                "net": gross - 29,
                "double": gross - 54,
                "four": gross - 104,
                "long": change - 29,
                "short": -change - 29,
            }
        )
        after = row.exit
    return pd.DataFrame(
        result,
        columns=[
            "issue",
            "entry",
            "exit",
            "near",
            "far",
            "side",
            "forecast_bp",
            "gross",
            "net",
            "double",
            "four",
            "long",
            "short",
        ],
    )


def diagnostics(frame, book):
    actual = frame.actual_bp
    loss = (frame.forecast_bp - actual) ** 2
    gain = actual**2 - loss
    skill = gain.mean() / (actual**2).mean() if actual.any() else np.nan
    adjusted = p_value(gain, 10, 6)
    rest = book.net.sum() - book.net.max() if len(book) else 0.0
    totals = book[["gross", "net", "double", "four", "long", "short"]].sum().to_dict()
    passed = (
        len(book) >= 20
        and skill > 0
        and adjusted < 0.05
        and rest > 0
        and totals["double"] > 0
        and totals["net"] > max(totals["long"], totals["short"])
    )
    return {
        "signals": len(frame),
        "trades": len(book),
        "skill": skill,
        "adjusted_p": adjusted,
        **totals,
        "without_best": rest,
        "passed": bool(passed),
    }


def main():
    validate()
    curves = Curves(parse_curves([REFERENCE / name for name in CURVE_FILES]))
    prices = broker()
    years = []
    books = []
    for start, stop in [("2025-01-01", "2025-12-31"), ("2026-01-01", "2026-09-16")]:
        frame = opportunities(curves, prices, start, stop)
        book = trades(frame)
        years.append({"year": start[:4], **diagnostics(frame, book)})
        if len(book):
            books.append(book)
    save(pd.concat(books, ignore_index=True) if books else book, OUT / "trades.csv")
    table = pd.DataFrame(years)
    save(table, OUT / "summary.csv")
    print(table.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
