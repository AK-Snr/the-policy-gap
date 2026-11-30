import hashlib
import json

import pandas as pd


def test_taylor_rule_and_cross_country_gap_are_explicit():
    from policy_gap.us_research import classical_taylor, cross_country_policy_gap

    # 3.5% inflation, 1.0% positive output gap, 2.0% target.
    assert classical_taylor(3.5, 1.0) == 8.25
    assert cross_country_policy_gap(3.75, 4.25) == -0.5


def test_us_observations_preserve_source_and_chronology(tmp_path):
    import policy_gap.us_research as us

    raw = tmp_path / "data/raw/us"
    raw.mkdir(parents=True)
    fred = raw / "TEST.csv"
    fred.write_text(
        "observation_date,TEST\n2024-01-01,5.25\n2024-02-01,5.30\n",
        encoding="utf-8",
    )
    manifest = tmp_path / "data/metadata/us_manifest.json"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(
        json.dumps(
            {
                "records": [
                    {
                        "name": "fed_funds_effective",
                        "series": "TEST",
                        "url": "https://example.invalid/TEST",
                        "path": "data/raw/us/TEST.csv",
                        "sha256": hashlib.sha256(fred.read_bytes()).hexdigest(),
                        "retrieved_at": "2024-03-01T00:00:00Z",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    observations = us.read_us_observations(tmp_path)
    assert len(observations) == 2
    assert observations.series.eq("fed_funds_effective").all()
    assert pd.to_datetime(observations.period, utc=True).is_monotonic_increasing


def test_tampered_us_source_is_rejected(tmp_path):
    import policy_gap.us_research as us

    raw = tmp_path / "data/raw/us"
    raw.mkdir(parents=True)
    fred = raw / "TEST.csv"
    fred.write_text("observation_date,TEST\n2024-01-01,5.25\n", encoding="utf-8")
    manifest = tmp_path / "data/metadata/us_manifest.json"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(
        json.dumps(
            {
                "records": [
                    {
                        "name": "fed_funds_effective",
                        "series": "TEST",
                        "url": "https://example.invalid/TEST",
                        "path": "data/raw/us/TEST.csv",
                        "sha256": "0" * 64,
                        "retrieved_at": "2024-03-01T00:00:00Z",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    try:
        us.read_us_observations(tmp_path)
    except ValueError as error:
        assert "integrity failure" in str(error)
    else:
        raise AssertionError("Tampered source cache was accepted")
