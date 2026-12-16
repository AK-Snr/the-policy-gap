"""Additional primary data, isolated from immutable version-1 experiment inputs."""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path
from urllib.error import URLError

import pandas as pd

from policy_gap.data import fetch, ons_snapshot

ROOT = Path(__file__).resolve().parents[2]


def normalise_record(record: dict) -> dict:
    p = Path(record["path"])
    return {**record, "path": str(p.relative_to(ROOT)) if p.is_absolute() else str(p)}


def verify_title(payload: dict, spec: dict) -> None:
    title = payload["description"]["title"]
    code = spec["path"].split("/")[-2].upper()
    if (
        spec["title_contains"].lower() not in title.lower()
        and title.strip() not in spec.get("title_aliases", [])
    ) or payload["description"]["cdid"].upper() != code:
        raise ValueError(f"Series identity mismatch: {title}, expected {code}")


def parse_snapshot(payload: dict, key: str, spec: dict, record: dict) -> pd.DataFrame:
    verify_title(payload, spec)
    f = ons_snapshot(
        payload,
        "cpi" if spec["frequency"] == "M" else "gdp",
        record["url"],
        record["retrieved_at"],
    )
    f["series"] = key
    f["unit"] = spec["unit"]
    f["seasonal_adjustment"] = (
        "seasonally adjusted"
        if key in ("gdp_level", "unemployment", "regular_pay", "total_pay")
        else "not seasonally adjusted"
    )
    f["title"] = payload["description"]["title"]
    return f


def ingest() -> None:
    config = json.loads((ROOT / "configs/completion.json").read_text())
    records = []
    failures = []
    base = ROOT / "data/raw/completion"
    for name, url in config["reference_sources"].items():
        record = fetch(url, base / name)
        records.append(
            {
                **normalise_record(record),
                "kind": "dmo_prices" if name.endswith(".xls") else "reference",
            }
        )
    # A rejected CDID candidate is never silently relabelled as the desired series.
    for key, spec in config["macro_series"].items():
        name = {"regular_pay": "wages_regular", "total_pay": "wages_total"}.get(
            key, key
        )
        path = base / (name + ".json")
        url = "https://www.ons.gov.uk/" + spec["path"] + "/data"
        record = fetch(url, path)
        verify_title(json.loads(path.read_text()), spec)
        records.append(
            {**normalise_record(record), "series": key, "kind": "ons_snapshot"}
        )
    decisions = pd.read_csv(ROOT / "outputs/tables/mpc_decisions.csv")
    dates = sorted(pd.to_datetime(decisions.event, utc=True).unique())
    from policy_gap.policy_calendar import official_calendar, realised_additions

    calendar_path = base / "mpc_calendar.html"
    if calendar_path.exists():
        calendar = official_calendar(calendar_path)
        additions = realised_additions(
            calendar, decisions.event.iloc[-1], config["as_of"], base
        )
        if not additions.empty:
            dates = sorted(
                set(dates) | set(pd.to_datetime(additions.Datetime, utc=True))
            )
    requests = []
    for key in ("services", "core", "unemployment", "regular_pay"):
        name = "wages_regular" if key == "regular_pay" else key
        payload = json.loads((base / (name + ".json")).read_text())
        versions = sorted(
            payload["versions"], key=lambda v: pd.Timestamp(v["updateDate"])
        )
        chosen = {}
        for date in dates:
            # Index timestamp marks replacement; inspect the still-valid archive.
            later = [v for v in versions if pd.Timestamp(v["updateDate"]) > date]
            if later:
                chosen[later[0]["label"]] = later[0]
        for label, version in sorted(chosen.items(), key=lambda item: int(item[0][1:])):
            requests.append(
                (
                    key,
                    "https://www.ons.gov.uk" + version["uri"] + "/data?format=json",
                    ROOT / "data/vintages/completion" / key / (label + ".json"),
                )
            )
    for index, (key, url, path) in enumerate(requests):
        try:
            if not path.with_suffix(".json.metadata.json").exists():
                time.sleep(1)
            record = fetch(url, path)
            verify_title(json.loads(path.read_text()), config["macro_series"][key])
            records.append(
                {**normalise_record(record), "series": key, "kind": "ons_snapshot"}
            )
            if (index + 1) % 40 == 0:
                print(f"Archive progress {index + 1}/{len(requests)}", flush=True)
        except (URLError, OSError, TimeoutError, ValueError) as error:
            failures.append(
                {
                    "series": key,
                    "url": url,
                    "path": str(path.relative_to(ROOT)),
                    "error": str(error),
                }
            )
            if getattr(error, "code", None) == 429:
                for later_key, later_url, later_path in requests[index + 1 :]:
                    meta = later_path.with_suffix(".json.metadata.json")
                    if meta.exists():
                        records.append(
                            {
                                **normalise_record(fetch(later_url, later_path)),
                                "series": later_key,
                                "kind": "ons_snapshot",
                            }
                        )
                    else:
                        failures.append(
                            {
                                "series": later_key,
                                "url": later_url,
                                "path": str(later_path.relative_to(ROOT)),
                                "error": "Deferred after source rate limit",
                            }
                        )
                break
    out = ROOT / "data/metadata/completion"
    (out / "manifest.json").write_text(
        json.dumps(sorted(records, key=lambda r: r["path"]), indent=2)
    )
    (out / "download_errors.json").write_text(json.dumps(failures, indent=2))
    print(
        f"Completion sources: {len(records)}, unresolved requests: {len(failures)}",
        flush=True,
    )


def observations() -> pd.DataFrame:
    config = json.loads((ROOT / "configs/completion.json").read_text())
    frames = []
    for record in json.loads(
        (ROOT / "data/metadata/completion/manifest.json").read_text()
    ):
        p = ROOT / record["path"]
        if hashlib.sha256(p.read_bytes()).hexdigest() != record["sha256"]:
            raise ValueError(f"Source hash mismatch: {p}")
        if record["kind"] == "ons_snapshot":
            frames.append(
                parse_snapshot(
                    json.loads(p.read_text()),
                    record["series"],
                    config["macro_series"][record["series"]],
                    record,
                )
            )
    f = pd.concat(frames, ignore_index=True).drop_duplicates(
        ["series", "period", "vintage"]
    )
    destination = ROOT / "data/processed/completion/observations.parquet"
    destination.parent.mkdir(parents=True, exist_ok=True)
    f.to_parquet(destination, index=False)
    return f


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["ingest", "validate"])
    args = parser.parse_args()
    if args.command == "ingest":
        ingest()
    else:
        print(observations().groupby("series").size().to_string())
