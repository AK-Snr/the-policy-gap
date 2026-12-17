import json

import pandas as pd
import pytest
from test_term_models import synthetic_ois

from policy_gap.forecast_log import (
    append,
    combined_curves,
    latest_signal,
    ledger_records,
    score_records,
    verify_chain,
)


def test_signal_waits_for_cutoff_and_skips_weekends():
    utc = lambda s: pd.Timestamp(s, tz="UTC")
    assert latest_signal(utc("2026-12-17 01:30")) == pd.Timestamp("2026-12-16")
    assert latest_signal(utc("2026-12-17 17:00")) == pd.Timestamp("2026-12-17")
    assert latest_signal(utc("2026-12-20 12:00")) == pd.Timestamp("2026-12-18")


def test_chain_detects_edited_record(tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    for day in ("2026-12-16", "2026-12-17"):
        append({"signal": day, "value": 1.0}, ledger)
    assert verify_chain(ledger) == 2
    lines = ledger.read_text().splitlines()
    edited = json.loads(lines[0]) | {"value": 2.0}
    ledger.write_text(json.dumps(edited, sort_keys=True) + "\n" + lines[1] + "\n")
    with pytest.raises(ValueError, match="chain broken"):
        verify_chain(ledger)
    assert len(ledger_records(ledger)) == 2


def test_combined_curves_never_revise_frozen_history():
    frozen = synthetic_ois(40)
    fresh = synthetic_ois(50, seed=9)
    combined = combined_curves(frozen, fresh)
    cut = frozen.date.max()
    old = combined[combined.date <= cut].reset_index(drop=True)
    pd.testing.assert_frame_equal(
        old[["date", "maturity", "spot_pct_cc"]],
        frozen.sort_values(["date", "maturity"], ignore_index=True)[
            ["date", "maturity", "spot_pct_cc"]
        ],
    )
    assert combined.date.max() == fresh.date.max()


def test_scoring_uses_published_outcomes_and_dedupes_curves():
    from policy_gap.term_models import Curves

    ois = synthetic_ois(80)
    curves = Curves(ois)
    day = curves.dates[10]
    start, end = day + pd.Timedelta(days=91), day + pd.Timedelta(days=182)
    rate = curves.forward(10, start, end)
    base = {
        "curve_date": day.date().isoformat(),
        "recorded_at": "2009-01-20T00:00:00+00:00",
        "target_forward": {
            "start": str(start.date()),
            "end": str(end.date()),
            "rate_pct": rate,
        },
        "forecast_fall_bp": {"combination": 1.0},
        "daily_volatility_bp": 1.0,
    }
    records = [base | {"signal": "2009-01-19"}, base | {"signal": "2009-01-20"}]
    rates = pd.Series([0.5], index=pd.to_datetime(["2008-01-01"]))
    out = score_records(records, ois, rates)
    expected = 100 * (rate - curves.forward(31, start, end))
    assert len(out["matured"]) == 1
    assert out["matured"].realised_fall_bp.iloc[0] == pytest.approx(expected)
