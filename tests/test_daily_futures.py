"""Chronology, revaluation, concentration and archive regressions."""

import hashlib

import numpy as np
import pandas as pd
import pytest

from policy_gap.daily_futures import RULES, account, positions, select
from policy_gap.macro_lab import evaluation_sample
from policy_gap.restore import restore
from policy_gap.strengthening import ROOT


def test_boundary_and_release_instant():
    rows = pd.DataFrame(
        {
            "origin": ["2022-10-01", "2022-11-30", "2023-01-01"],
            "target_available_at": ["2022-12-31", "2023-01-01", "2023-02-01"],
        }
    )
    assert evaluation_sample(rows).tolist() == [
        "pre_2023_development",
        "boundary_embargo",
        "secondary_2023_plus",
    ]
    rows.loc[0, "target_available_at"] = rows.origin.iloc[0]
    with pytest.raises(ValueError):
        evaluation_sample(rows)


def test_roll_reversal_exit_and_constant_price_gap():
    frame = pd.DataFrame(
        {
            "contract_id": [1, 1, 2, 2],
            "entry_mark": [90, 91, 93, 92],
            "exit_mark": [91, 92, 92, 91],
        }
    )
    gross, turns = account(frame, pd.DataFrame({"x": [1, 1, 1, -1]}))
    assert turns.x.tolist() == [1, 0, 2, 3]
    assert gross.x.tolist() == [2500, 2500, -2500, 2500]
    assert positions(pd.DataFrame({"x": [1, 0.2, -0.1, -2, np.nan]})).x.tolist() == [
        1,
        1,
        0,
        -1,
        0,
    ]


def test_selector_cannot_see_future_marks():
    dates = pd.bdate_range("2025-07-01", "2026-04-30")
    panel = pd.DataFrame(
        {
            "contract_id": 1,
            "signal": dates - pd.offsets.BDay(),
            "exit": dates + pd.offsets.BDay(),
            "entry_mark": 95.0,
            "exit_mark": 95.02,
        },
        index=dates,
    )
    sides = pd.DataFrame(1, columns=RULES, index=dates)
    sides["anchor"] = -1
    locked, committee, audit = select(panel, sides)
    assert (audit.last_exit < audit.cutoff).all()
    assert locked == "extrapolation"
    panel.loc["2026-02-01":, "exit_mark"] = 90
    again, alternate, _ = select(panel, sides)
    assert again == locked
    pd.testing.assert_series_equal(committee.loc[:"2026-02"], alternate.loc[:"2026-02"])


def test_archive_rejects_drift_and_preserves_existing_cache(tmp_path):
    source = tmp_path / "source"
    dest = tmp_path / "dest"
    name = "data/raw/series.csv"
    record = {"path": name, "sha256": hashlib.sha256(b"vintage").hexdigest()}
    (source / name).parent.mkdir(parents=True)
    (source / name).write_bytes(b"later")
    with pytest.raises(ValueError, match="Hash mismatch"):
        restore([record], dest, source)
    assert not (dest / name).exists()
    (source / name).write_bytes(b"vintage")
    restore([record], dest, source)
    (dest / name).write_bytes(b"user")
    with pytest.raises(ValueError, match="Hash mismatch"):
        restore([record], dest, source)
    assert (dest / name).read_bytes() == b"user"


def test_published_scores_exclude_embargo():
    for folder, prefix in (("completion", "macro_lab"), ("strengthening", "combined")):
        base = ROOT / "outputs" / folder / "tables"
        f = pd.read_csv(base / f"{prefix}_forecasts.csv")
        assert np.array_equal(f["sample"], evaluation_sample(f))
        scores = pd.read_csv(base / f"{prefix}_scores.csv")
        assert set(scores["sample"]) == {"pre_2023_development", "secondary_2023_plus"}
        keys = ["series", "horizon_months", "model", "sample"]
        loss = (
            f[f["sample"] != "boundary_embargo"]
            .groupby(keys)
            .error.apply(lambda e: e.abs().mean())
        )
        column = "mae" if folder == "completion" else "origin_weighted_mae"
        pd.testing.assert_series_equal(
            loss.sort_index(),
            scores.set_index(keys)[column].sort_index(),
            check_names=False,
        )


def test_published_daily_costs_and_rollup():
    base = ROOT / "outputs/strengthening/tables"
    metrics = pd.read_csv(base / "daily_metrics.csv")
    curves = pd.read_csv(base / "daily_curves.csv")
    assert metrics.locked.sum() == 1
    assert np.allclose(metrics.gross_gbp - 14.5 * metrics.round_trips, metrics.net_gbp)
    assert np.allclose(metrics.net_gbp - 12.5 * metrics.round_trips, metrics.double_gbp)
    keys = ["sample", "strategy"]
    total = curves.groupby(keys).cumulative_gbp.last()
    assert np.allclose(total, metrics.set_index(keys).net_gbp.sort_index())


def test_earlier_challenge_revalues_the_same_dated_forward():
    from policy_gap.daily_futures import dated_forward

    start = pd.Timestamp("2020-06-01")
    curve = pd.Series([4.0, 4.0], index=[0.05, 1.0])
    rate = 100 * np.expm1(0.04 * 91 / 365) / (91 / 365)
    for days in (60, 91, 95):
        assert dated_forward(
            curve, start - pd.Timedelta(days=days), start
        ) == pytest.approx(rate)
    archive = pd.read_csv(
        ROOT / "outputs/strengthening/tables/historical_ois_challenge.csv"
    )
    dates = pd.to_datetime(archive.signal, utc=True)
    assert (pd.to_datetime(archive.available_at, utc=True) <= dates).all()
    assert (dates < pd.to_datetime(archive.entry, utc=True)).all()
    assert (archive.exit < archive.start).all()
    assert archive.exit.max() < "2024-11-27"
    assert np.allclose(
        archive.net_gbp,
        archive.long_change_bp * archive.side * 25 - 14.5 * archive.side.abs(),
    )


def test_event_and_impact_sensitivity():
    folder = ROOT / "outputs/strengthening/tables"
    sensitivity = pd.read_csv(folder / "event_influence.csv")
    assert (sensitivity.without_best_gbp <= sensitivity.without_worst_gbp).all()
    post = pd.read_csv(folder / "post_impact_gva.csv")
    original = pd.read_csv(folder / "monthly_iv.csv")
    original = original[
        (original.outcome == "log_monthly_gva") & (original.horizon_months >= 12)
    ]
    fields = ["sample", "instrument", "lags_months", "horizon_months"]
    assert (
        len(original)
        == len(post)
        == len(original.merge(post, on=fields, validate="one_to_one"))
    )
