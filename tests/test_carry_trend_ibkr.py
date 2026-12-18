import json

import numpy as np
import pandas as pd

from policy_gap import carry_trend_ibkr as x


def test_missing_contracts_are_replaced_in_both_roles():
    days = pd.DatetimeIndex(["2026-01-05", "2026-08-31", "2026-09-01"])
    plan = x.schedule("BUND", days, (20260300, 20260600))
    assert plan.held.tolist() == [20260900, 20260900, 20261200]
    assert plan.carry.tolist() == [20261200, 20261200, 20270300]


def test_short_rate_carry_is_the_earlier_contract():
    plan = x.schedule("SOFR", pd.DatetimeIndex(["2025-06-02"]))
    assert x.ct.months(plan.held)[0] - x.ct.months(plan.carry)[0] == 3


def test_trading_dates():
    assert x.trading_date("2026-03-16T06:30:00Z", "OSE.JPN") == pd.Timestamp(
        "2026-03-16"
    )
    assert x.trading_date("2026-03-16T13:30:00Z", "CBOT") == pd.Timestamp("2026-03-16")
    # A Sunday evening session opening counts towards Monday.
    assert x.trading_date("2026-03-15T22:00:00Z", "CME") == pd.Timestamp("2026-03-16")


def test_copy_check_flags_a_spike_and_its_spreads(tmp_path, monkeypatch):
    monkeypatch.setattr(x, "RAW", tmp_path)
    folder = tmp_path / "US10"
    folder.mkdir()
    stamps = [f"2026-03-{d:02d}T13:30:00Z" for d in (2, 3, 4, 5, 6, 9, 10, 11)]
    rng = np.random.default_rng(0)
    near = 110 + np.cumsum(rng.normal(0, 0.1, len(stamps)))
    far = near - 0.5 + rng.normal(0, 0.02, len(stamps))
    near[4] += 5
    for code, close in (("202606", near), ("202609", far)):
        record = {"exchange": "CBOT", "time": stamps, "close": close.tolist()}
        (folder / f"{code}.json").write_text(json.dumps(record))
    flags = x.copy_flags()
    days = set(flags.date.dt.day)
    assert days == {6, 9}
    assert set(flags.contract) == {202606, 202609}


def test_consistency_test():
    rng = np.random.default_rng(1)
    noise = rng.normal(0, 0.01, 2000)
    noise = (noise - noise.mean()) / noise.std(ddof=1) * 0.01
    at_backtest = pd.Series(noise + 0.62 * 0.01 / x.ct.ANNUAL)
    assert abs(x.consistency(at_backtest)["consistency_p"] - 0.5) < 1e-9
    losing = pd.Series(noise - 1.5 * 0.01 / x.ct.ANNUAL)
    assert x.consistency(losing)["consistency_p"] < 0.05


def test_verdict_rules():
    def verdict(total, double, consistency_p, nw_p=0.5):
        summary = pd.DataFrame(
            [
                {
                    "test": "t",
                    "portfolio": "combined",
                    "total_return": total,
                    "consistency_p": consistency_p,
                    "nw_p": nw_p,
                },
                {
                    "test": "t",
                    "portfolio": "combined_double_spread",
                    "total_return": double,
                    "consistency_p": consistency_p,
                    "nw_p": nw_p,
                },
            ]
        )
        return x.tests(summary, "t")["verdict"]

    assert verdict(0.1, 0.05, 0.3) == "held up out of sample"
    assert verdict(0.1, -0.01, 0.3) == "inconclusive"
    assert verdict(-0.1, -0.2, 0.2) == "inconclusive"
    assert verdict(-0.3, -0.4, 0.01) == "broke down"
