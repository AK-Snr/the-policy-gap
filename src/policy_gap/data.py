"""Source adapters and conservative point-in-time snapshot selection."""

from __future__ import annotations

import hashlib
import json
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

ONS = {
    "cpi": "https://www.ons.gov.uk/economy/inflationandpriceindices/timeseries/d7g7/mm23",
    "gdp": "https://www.ons.gov.uk/economy/grossdomesticproductgdp/timeseries/ihyq/pn2",
}
BOE = "https://www.bankofengland.co.uk/-/media/boe/files/"
SOURCES = {
    **{k: v + "/data" for k, v in ONS.items()},
    "bank_rate": "https://www.bankofengland.co.uk/boeapps/database/_iadb-fromshowcolumns.asp?csv.x=yes&Datefrom=01/Jan/1997&Dateto=24/Nov/2026&SeriesCodes=IUDBEDR&CSVF=TN&UsingCodes=Y&VPD=Y&VFD=N",
    "official_rate_history": "https://www.bankofengland.co.uk/boeapps/database/Bank-Rate.asp",
    "ois": BOE + "statistics/yield-curves/oisddata.zip?la=en",
    "latest_curves": BOE + "statistics/yield-curves/latest-yield-curve-data.zip?la=en",
    "ukmpd": BOE
    + "working-paper/2023/measuring-monetary-policy-in-the-uk-the-ukmpesd.xlsx?la=en",
}


def fetch(url: str, path: Path) -> dict:
    """Cache successful responses; record hash without treating retrieval as publication."""
    path.parent.mkdir(parents=True, exist_ok=True)
    metadata = path.with_suffix(path.suffix + ".metadata.json")
    if path.exists() and metadata.exists():
        record = json.loads(metadata.read_text())
        if hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]:
            raise ValueError(f"Cached hash mismatch: {path}")
        return record
    request = urllib.request.Request(
        url, headers={"User-Agent": "Mozilla/5.0 (PolicyGap personal research)"}
    )
    with urllib.request.urlopen(request, timeout=40) as response:
        payload = response.read()
    record = {
        "url": url,
        "path": str(path),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "retrieved_at": datetime.now(UTC).isoformat(),
        "bytes": len(payload),
    }
    # Never overwrite a previously downloaded payload lacking provenance: verify it first.
    if path.exists() and path.read_bytes() != payload:
        raise ValueError(
            f"Unversioned source changed: {path}; archive existing file before refresh"
        )
    path.write_bytes(payload)
    metadata.write_text(json.dumps(record, indent=2))
    return record


def ons_snapshot(payload: dict, key: str, url: str, retrieved_at: str) -> pd.DataFrame:
    """Parse a whole archived release; midnight metadata uses next UTC day conservatively.

    Row updateDate is NOT a first-publication timestamp. The release snapshot supplies
    the availability of every value in this vintage. Archives are source-published
    historical snapshots retrieved today, not contemporaneously captured data.
    """
    release = pd.Timestamp(payload["description"]["releaseDate"])
    if release.tzinfo is None:
        raise ValueError("Publication must have a timezone")
    available = release.ceil("D")
    if release == release.normalize():
        available += pd.Timedelta(days=1)
    frequency = "M" if key == "cpi" else "Q"
    rows = []
    items = payload["months" if key == "cpi" else "quarters"]
    if any(
        item.get("updateDate") and pd.Timestamp(item["updateDate"]) > release
        for item in items
    ):
        raise ValueError("Observation revision postdates snapshot release")
    for item in payload["months" if key == "cpi" else "quarters"]:
        try:
            value = float(item["value"])
        except (ValueError, TypeError):
            continue
        period = (
            pd.Period(datetime.strptime(item["date"], "%Y %b"), freq="M")
            if frequency == "M"
            else pd.Period(item["date"].replace(" ", ""), freq="Q")
        )
        rows.append(
            {
                "series": key,
                "period": str(period),
                "period_end": period.end_time.date().isoformat(),
                "value": value,
                "unit": "percent",
                "frequency": frequency,
                "seasonal_adjustment": "not seasonally adjusted"
                if key == "cpi"
                else "seasonally adjusted",
                "publication_timestamp": release.isoformat(),
                "available_at": available.isoformat(),
                "vintage": release.isoformat(),
                "retrieved_at": retrieved_at,
                "source_url": url,
                "source": "ONS",
                "licence": "ONS Open Government Licence; source exceptions apply",
                "revision_status": "source archived release snapshot",
                "transformation": "source rate, no transform",
                "quality": "conservative availability; archive completeness unverified",
            }
        )
    result = pd.DataFrame(rows)
    if result.empty or result.duplicated(["series", "period", "vintage"]).any():
        raise ValueError("Empty or duplicate source snapshot")
    return result


def as_of(observations: pd.DataFrame, when: str) -> pd.DataFrame:
    """Latest eligible vintage for each series/period; reject naive decision times."""
    timestamp = pd.Timestamp(when)
    if timestamp.tzinfo is None:
        raise ValueError("Decision time requires timezone")
    available = pd.to_datetime(observations.available_at, utc=True)
    rows = observations.loc[available <= timestamp].copy()
    rows["_vintage"] = pd.to_datetime(rows.vintage, utc=True)
    return (
        rows.sort_values("_vintage")
        .drop_duplicates(["series", "period"], keep="last")
        .drop(columns="_vintage")
    )
