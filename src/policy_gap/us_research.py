"""Public-data UK-US research helpers without executable-market claims."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from urllib.request import urlopen

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

FRED_SERIES = {
    "headline_cpi": "CPIAUCSL",
    "core_pce": "PCEPILFE",
    "pce": "PCEPI",
    "gdp": "GDPC1",
    "unemployment": "UNRATE",
    "employment": "PAYEMS",
    "fed_funds_effective": "FEDFUNDS",
    "treasury_2y": "DGS2",
    "treasury_10y": "DGS10",
}

NY_FED_SOFR = "https://markets.newyorkfed.org/api/rates/all/latest.json"
FRED_BASE = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={series}"


def fetch_text(url: str) -> str:
    with urlopen(url, timeout=30) as response:
        if response.status != 200:
            raise RuntimeError(f"Source returned HTTP {response.status}: {url}")
        return response.read().decode("utf-8")


def ingest_us(root: Path = ROOT) -> dict:
    raw = root / "data" / "raw" / "us"
    raw.mkdir(parents=True, exist_ok=True)
    records = []

    for name, series in FRED_SERIES.items():
        url = FRED_BASE.format(series=series)
        text = fetch_text(url)
        path = raw / f"{series}.csv"
        path.write_text(text, encoding="utf-8")
        frame = pd.read_csv(path)
        date_column = "observation_date"
        if date_column not in frame or series not in frame:
            raise ValueError(f"Unexpected FRED schema for {series}")
        numeric = pd.to_numeric(frame[series], errors="coerce")
        if numeric.notna().sum() == 0:
            raise ValueError(f"No numeric observations for {series}")
        records.append(
            {
                "name": name,
                "series": series,
                "url": url,
                "path": str(path.relative_to(root)),
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "retrieved_at": datetime.now(UTC).isoformat(),
            }
        )

    sofr_text = fetch_text(NY_FED_SOFR)
    sofr_path = raw / "ny_fed_rates_latest.json"
    sofr_path.write_text(sofr_text, encoding="utf-8")
    records.append(
        {
            "name": "ny_fed_rates",
            "series": "SOFR,OBFR,EFFR",
            "url": NY_FED_SOFR,
            "path": str(sofr_path.relative_to(root)),
            "sha256": hashlib.sha256(sofr_path.read_bytes()).hexdigest(),
            "retrieved_at": datetime.now(UTC).isoformat(),
        }
    )

    manifest = root / "data" / "metadata" / "us_manifest.json"
    manifest.parent.mkdir(parents=True, exist_ok=True)
    result = {"records": records, "generated_at": datetime.now(UTC).isoformat()}
    manifest.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def read_us_observations(root: Path = ROOT) -> pd.DataFrame:
    manifest_path = root / "data" / "metadata" / "us_manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError("Run us-research ingestion before reading US observations")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    frames = []
    for record in manifest["records"]:
        path = root / record["path"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]:
            raise ValueError(f"US source integrity failure: {record['path']}")
        if record["series"].startswith("SOFR"):
            continue
        frame = pd.read_csv(path)
        series = record["series"]
        values = pd.to_numeric(frame[series], errors="coerce")
        result = pd.DataFrame(
            {
                "series": record["name"],
                "period": pd.to_datetime(frame["observation_date"], utc=True),
                "value": values,
                "source_url": record["url"],
                "retrieved_at": record["retrieved_at"],
            }
        )
        frames.append(result.dropna(subset=["value"]))
    if not frames:
        raise ValueError("No usable US FRED observations")
    return pd.concat(frames, ignore_index=True)


def classical_taylor(
    inflation_pct: float,
    output_gap_pct: float,
    *,
    neutral_real_pct: float = 2.0,
    inflation_target_pct: float = 2.0,
    inflation_weight: float = 1.5,
    output_weight: float = 0.5,
) -> float:
    """Return a transparent classical Taylor-rule nominal-rate prescription."""
    return (
        neutral_real_pct
        + inflation_pct
        + inflation_weight * (inflation_pct - inflation_target_pct)
        + output_weight * output_gap_pct
    )


def cross_country_policy_gap(
    uk_expected_policy_pct: float,
    us_expected_policy_pct: float,
) -> float:
    """Return the UK-minus-US expected-policy difference in percentage points."""
    for name, value in (
        ("UK expected policy", uk_expected_policy_pct),
        ("US expected policy", us_expected_policy_pct),
    ):
        if not pd.notna(value):
            raise ValueError(f"Missing {name}")
    return float(uk_expected_policy_pct - us_expected_policy_pct)


def overnight_status(root: Path = ROOT) -> dict:
    manifest_path = root / "data" / "metadata" / "us_manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError("Run us-research ingestion before reading overnight rates")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    record = next(r for r in manifest["records"] if r["name"] == "ny_fed_rates")
    path = root / record["path"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]:
        raise ValueError("NY Fed source integrity failure")
    payload = json.loads(path.read_text(encoding="utf-8"))
    return {
        "payload": payload,
        "source_url": record["url"],
        "retrieved_at": record["retrieved_at"],
        "not_a_policy_endpoint": True,
    }
