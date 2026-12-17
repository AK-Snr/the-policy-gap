import numpy as np
import pandas as pd
import pytest

from policy_gap.deferred import decisions, fetch, public_marks


def snapshots():
    return pd.DataFrame(
        {
            "PRICE": [95.0, 94.0, 99.0, 97.0],
            "PRICE_CONTRACT": [20250900, 20250900, 20251200, 20260300],
            "CARRY": [94.0, 93.0, 99.0, 96.0],
            "CARRY_CONTRACT": [20250600, 20250600, 20250900, 20251200],
            "FORWARD": [96.0, 95.0, 97.0, 98.0],
            "FORWARD_CONTRACT": [20251200, 20251200, 20260300, 20260600],
        },
        index=pd.to_datetime(
            [
                "2023-07-14 23:00:00",
                "2023-07-17 14:00:00",
                "2023-07-17 14:00:01",
                "2023-07-17 23:00:00",
            ]
        ),
    )


def test_double_roll_uses_original_contract_and_ignores_inserted_tick():
    marks = public_marks(snapshots())
    assert marks.old.iloc[1] - marks.price.iloc[0] == -1
    assert marks.price.iloc[1] == 97
    assert marks.exit_time.iloc[1].hour == 14


def test_missing_exit_cannot_be_bridged_with_other_contract():
    with pytest.raises(ValueError, match="Missing exit"):
        public_marks(snapshots().iloc[[0, 2, 3]])


def test_signal_ignores_entry_price_and_future_policy():
    dates = pd.bdate_range("2022-01-01", periods=80)
    prices = 90 + np.arange(len(dates)) * 0.01
    marks = pd.DataFrame(
        {"price": prices, "old": prices, "near": prices + 0.01, "contract_id": 202503},
        index=dates,
    )
    rates = pd.Series(1.0, index=pd.date_range("2021-01-01", "2023-01-01"))
    panel, sides = decisions(marks, rates)
    assert panel.signal.iloc[0] == dates[60]
    assert sides.consensus.iloc[0] == 1
    marks.loc[dates[61] :, ["price", "old"]] = 99
    rates.loc[dates[60] :] = 3.0
    _, changed = decisions(marks, rates)
    pd.testing.assert_series_equal(sides.iloc[0], changed.iloc[0])
    assert changed.consensus.iloc[1] == 0


def test_bad_download_is_rejected(tmp_path):
    cached = tmp_path / "SONIA3.csv"
    cached.write_bytes(b"wrong")
    with pytest.raises(ValueError, match="checksum"):
        fetch(cached)
