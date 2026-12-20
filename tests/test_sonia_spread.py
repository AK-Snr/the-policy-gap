import numpy as np
import pandas as pd
from test_term_models import synthetic_ois

from policy_gap.sonia_spread import (
    Curves,
    diagnostics,
    opportunities,
    quarterly_start,
    trades,
)


def test_spread_does_not_use_prices_after_decision():
    curves = Curves(synthetic_ois(100))
    dates = curves.dates
    start = dates[30]
    near = quarterly_start(start)
    far = quarterly_start(near)
    quotes = pd.DataFrame({near: 97.0, far: 96.0}, index=dates)
    first = opportunities(curves, quotes, start, dates[35]).iloc[0]
    quotes.loc[start:, near] = 96.0
    quotes.loc[dates[35], far] = 97.0
    later = opportunities(curves, quotes, start, dates[35]).iloc[0]
    assert first.forecast_bp == later.forecast_bp
    assert first.actual_bp == 0 and later.actual_bp == -100


def test_two_legs_and_no_entry_on_exit():
    idx = pd.bdate_range("2025-01-01", periods=12)
    frame = pd.DataFrame(
        {
            "issue": idx[:6],
            "entry": idx[1:7],
            "exit": idx[6:12],
            "near": 1,
            "far": 2,
            "forecast_bp": [3.0, 4.0, 4.0, 4.0, 3.0, 3.0],
            "actual_bp": np.full(6, 3.0),
        }
    )
    book = trades(frame)
    assert len(book) == 1
    assert (
        book.iloc[0].net == 46
        and book.iloc[0].double == 21
        and book.iloc[0].four == -29
    )
    frame["forecast_bp"] = 2.1
    assert trades(frame).empty
    assert not diagnostics(frame, trades(frame))["passed"]
