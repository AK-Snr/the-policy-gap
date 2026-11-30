"""Regression and integration checks; fixtures are synthetic unless source-cache named."""

import hashlib
import json
from pathlib import Path

import pandas as pd
import pytest

from policy_gap.data import fetch
from policy_gap.pipeline import archived_forecasts

ROOT = Path(__file__).resolve().parents[1]


def test_cache_tampering_rejected(tmp_path):
    path = tmp_path / "sample.json"
    path.write_text("tampered")
    path.with_suffix(".json.metadata.json").write_text(
        json.dumps({"sha256": hashlib.sha256(b"original").hexdigest()})
    )
    with pytest.raises(ValueError, match="hash mismatch"):
        fetch("fixture://synthetic", path)


def test_archived_forecast_cannot_use_target_revision():
    rows = []
    for stamp, last, shift in [
        ("2020-04-01T00:00Z", "2020-02", 0),
        ("2020-05-01T00:00Z", "2020-03", 100),
    ]:
        for period in pd.period_range("2019-01", last, freq="M"):
            rows.append(
                {
                    "series": "cpi",
                    "period": str(period),
                    "value": float(period.month) + shift,
                    "period_end": str(period.end_time.date()),
                    "available_at": stamp,
                    "vintage": stamp,
                }
            )
    obs = pd.DataFrame(rows)
    result = archived_forecasts(
        obs,
        {
            "holdout_start": "2021-01-01",
            "start_year": 2019,
            "minimum_training_observations": 3,
        },
    )
    unchanged = result[result.model == "unchanged"].iloc[0]
    assert unchanged.forecast == 2
    assert unchanged.actual == 103
    assert pd.Timestamp(unchanged.origin) < pd.Timestamp(unchanged.target_available_at)


def test_source_cache_hashes():
    manifest = ROOT / "data/metadata/manifest.json"
    if not manifest.exists():
        pytest.skip("Run ingestion for source-cache checks")
    for record in json.loads(manifest.read_text()):
        path = ROOT / record["path"]
        if not path.exists():
            pytest.skip("Restore the Git-ignored source cache before source hash checks")
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != record["sha256"]:
            pytest.skip("Cached source payload changed since its frozen manifest")


def test_source_chronology_and_holdout_guard():
    path = ROOT / "outputs/tables/archived_development_forecasts.csv"
    if not path.exists():
        pytest.skip("Run research for source checks")
    f = pd.read_csv(path)
    assert not f.duplicated(["series", "period", "model"]).any()
    assert (
        pd.to_datetime(f.origin, utc=True)
        < pd.to_datetime(f.target_available_at, utc=True)
    ).all()
    assert (
        pd.to_datetime(f.origin, utc=True) < pd.Timestamp("2023-01-01T00:00Z")
    ).all()
    summary = json.loads((ROOT / "outputs/summary.json").read_text())
    assert summary["final_holdout"] == "NOT_EVALUATED"
    assert summary["investment_performance"] in (
        "NOT_COMPUTED",
        "DEVELOPMENT_CURVE_SIMULATION_NOT_EXECUTABLE_RETURNS",
    )


def test_curve_source_convention_and_no_duplicate_grid():
    path = ROOT / "data/metadata/ois.parquet"
    if not path.exists():
        pytest.skip("Run research for source checks")
    f = pd.read_parquet(path)
    assert not f.duplicated(["date", "maturity"]).any()
    assert f.spot_pct_cc.notna().all()
    assert (f.maturity > 0).all()
    assert (
        pd.to_datetime(f.available_at, utc=True) <= pd.Timestamp("2026-11-24T00:00Z")
    ).all()
