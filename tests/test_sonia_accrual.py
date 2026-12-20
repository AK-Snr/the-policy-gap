import numpy as np
import pandas as pd
import pytest
from test_term_models import synthetic_ois

from policy_gap.sonia_accrual import Curves, announced, compounded, path, settle


def test_weekend_rate_accrual_and_half_up():
    x = compounded([4.0, 5.0], [3, 1])
    assert x == pytest.approx(((1 + 12 / 36500) * (1 + 5 / 36500) - 1) * 36500 / 4)
    assert settle([4.00005], [1]) == 4.0001
    assert settle([4.0], [3]) == 4.0
    with pytest.raises(ValueError):
        settle([4.0, np.nan], [1, 3])


def test_meeting_calendar_only_knows_scheduled_decisions():
    meetings = pd.to_datetime(["2020-03-11", "2020-03-19", "2020-03-26", "2022-09-22"])
    assert list(announced(meetings, pd.Timestamp("2022-09-08"))) == list(
        pd.to_datetime(["2020-03-26", "2022-09-15"])
    )
    assert announced(meetings, pd.Timestamp("2022-09-09"))[-1] == meetings[-1]


def test_projection_uses_published_period_only():
    curves = Curves(synthetic_ois(100))
    idx = curves.dates
    bank = pd.Series(2.0, index=idx)
    fix = bank - 0.04
    bank.iloc[50] = 2.25
    meetings = idx[[50, 62, 80]]
    before = path(curves, bank, fix, meetings, idx, idx[50], idx[35:75])
    assert before[0] == pytest.approx(1.96)
    assert before[14] == pytest.approx(1.96)
    assert before[15] == pytest.approx(2.21)
    fix.iloc[49:] += 40
    bank.iloc[51:] -= 25
    np.testing.assert_allclose(
        before, path(curves, bank, fix, meetings, idx, idx[50], idx[35:75])
    )


def test_no_meeting_reverts_to_observed_basis():
    curves = Curves(synthetic_ois(100))
    idx = curves.dates
    bank = pd.Series(4.0, index=idx)
    fix = bank - 0.03
    forecast = path(curves, bank, fix, idx[:1], idx, idx[50], idx[51:72])
    np.testing.assert_allclose(forecast, 3.97)
