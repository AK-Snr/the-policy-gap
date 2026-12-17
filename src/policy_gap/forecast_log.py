"""Prospective log of the frozen rate forecast. See research/strengthening/FORECAST_LOG.md.

`record` downloads the latest Bank of England curves and Bank Rate, runs the frozen
models for the most recent signal whose cutoff has passed and appends one hashed
record to the ledger. `score` judges every record whose outcome is now published.
Neither command edits earlier records.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import subprocess
import urllib.request
import zipfile
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

from policy_gap.rate_kelly import (
    KELLY_FRACTION,
    START_WEALTH,
    ewma_volatility,
    growth_summary,
    kelly_book,
    kelly_target,
    rate_accuracy,
)
from policy_gap.term_models import (
    HORIZON,
    HURDLE_BP,
    MODELS,
    Curves,
    build_features,
    cutoff_for,
    proxy_panel,
    walk_forward,
)

ROOT = Path(__file__).resolve().parents[2]
LEDGER = ROOT / "research/strengthening/rate_forecast_ledger.jsonl"
DOWNLOADS = ROOT / "data/raw/forecast_log"
OUT = ROOT / "outputs/forecast_log"
BOE = "https://www.bankofengland.co.uk/-/media/boe/files/statistics/yield-curves/"
CURVE_FILES = {
    "ois.zip": BOE + "oisddata.zip?la=en",
    "latest_curves.zip": BOE + "latest-yield-curve-data.zip?la=en",
}
BANK_RATE = (
    "https://www.bankofengland.co.uk/boeapps/database/_iadb-fromshowcolumns.asp"
    "?csv.x=yes&Datefrom=01/Jan/1997&Dateto={to}&SeriesCodes=IUDBEDR&CSVF=TN"
    "&UsingCodes=Y&VPD=Y&VFD=N"
)
FROZEN_FILES = [
    "research/strengthening/MODEL_PROTOCOL.md",
    "research/strengthening/KELLY_PROTOCOL.md",
    "research/strengthening/FORECAST_LOG.md",
    "src/policy_gap/term_models.py",
    "src/policy_gap/rate_kelly.py",
    "src/policy_gap/forecast_log.py",
]
MIN_SCORED = 252


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def latest_signal(now: pd.Timestamp) -> pd.Timestamp:
    """Most recent weekday whose 17:00 UTC information cutoff has passed."""
    day = now.tz_convert("UTC").tz_localize(None).normalize()
    while day.weekday() >= 5 or cutoff_for(day) > now:
        day -= pd.Timedelta(days=1)
    return day


def download(folder: Path, today: pd.Timestamp) -> dict[str, str]:
    folder.mkdir(parents=True, exist_ok=True)
    urls = dict(CURVE_FILES)
    urls["bank_rate.csv"] = BANK_RATE.format(to=today.strftime("%d/%b/%Y"))
    digests = {}
    for name, url in urls.items():
        path = folder / name
        if not path.exists():
            request = urllib.request.Request(
                url, headers={"User-Agent": "Mozilla/5.0 (PolicyGap research)"}
            )
            with urllib.request.urlopen(request, timeout=60) as response:
                path.write_bytes(response.read())
        digests[name] = sha256(path.read_bytes())
    return digests


def parse_curves(paths) -> pd.DataFrame:
    """Spot OIS curves from Bank of England workbooks, as in the frozen pipeline."""
    frames = []
    for path in paths:
        with zipfile.ZipFile(path) as archive:
            for member in sorted(archive.namelist()):
                if "OIS" not in member:
                    continue
                book = pd.ExcelFile(io.BytesIO(archive.read(member)))
                for sheet in [s for s in book.sheet_names if "spot" in s]:
                    raw = pd.read_excel(book, sheet_name=sheet, header=None)
                    maturity = pd.to_numeric(raw.iloc[3, 1:], errors="coerce")
                    body = raw.iloc[5:]
                    dates = pd.to_datetime(body.iloc[:, 0], errors="coerce")
                    for j, years in enumerate(maturity):
                        if pd.isna(years):
                            continue
                        values = pd.to_numeric(body.iloc[:, j + 1], errors="coerce")
                        frame = pd.DataFrame(
                            {"date": dates, "maturity": years, "spot_pct_cc": values}
                        )
                        frame["source_member"] = member
                        frames.append(frame.dropna(subset=["date", "spot_pct_cc"]))
    curves = pd.concat(frames, ignore_index=True)
    curves["date"] = curves.date.astype("datetime64[us]")
    curves["available_at"] = pd.to_datetime(curves.date, utc=True) + pd.Timedelta(
        days=2
    )
    return curves.drop_duplicates(["date", "maturity"], keep="last")


def combined_curves(frozen: pd.DataFrame, fresh: pd.DataFrame) -> pd.DataFrame:
    """Frozen history unchanged, extended by newly published dates only."""
    newer = fresh[fresh.date > frozen.date.max()]
    columns = [
        c
        for c in ["date", "maturity", "spot_pct_cc", "source_member", "available_at"]
        if c in frozen and c in fresh
    ]
    combined = pd.concat([frozen[columns], newer[columns]], ignore_index=True)
    return combined.sort_values(["date", "maturity"], ignore_index=True)


def read_bank_rate(path: Path) -> pd.Series:
    bank = pd.read_csv(path)
    return bank.set_index(
        pd.to_datetime(bank.DATE, format="%d %b %Y")
    ).IUDBEDR.sort_index()


def ledger_records(path: Path = LEDGER) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def append(record: dict, path: Path = LEDGER) -> dict:
    """Chain each record to the previous line so later edits are detectable."""
    lines = path.read_text().splitlines() if path.exists() else []
    record["previous_sha256"] = sha256(lines[-1].encode()) if lines else None
    line = json.dumps(record, sort_keys=True, allow_nan=False)
    with path.open("a") as stream:
        stream.write(line + "\n")
    return record


def verify_chain(path: Path = LEDGER) -> int:
    lines = [line for line in path.read_text().splitlines() if line.strip()]
    previous = None
    for line in lines:
        record = json.loads(line)
        if record["previous_sha256"] != (
            sha256(previous.encode()) if previous else None
        ):
            raise ValueError(f"Ledger chain broken at signal {record['signal']}")
        previous = line
    return len(lines)


def forecast_record(curves_frame, rates, signal, now, inputs) -> dict:
    curves = Curves(curves_frame)
    features = build_features(curves, rates)
    year_sessions = curves.dates[
        (curves.dates >= pd.Timestamp(signal.year, 1, 1)) & (curves.dates < signal)
    ]
    # Same refit schedule as the backtest: monthly, and yearly for the Markov model.
    forecasts = walk_forward(
        features, curves, rates, list(year_sessions) + [signal]
    ).loc[signal]
    c = curves.latest(cutoff_for(signal))
    day = curves.dates[c]
    volatility = float(ewma_volatility(features.change_bp).iloc[c])
    row = features.iloc[c]
    start, end = day + pd.Timedelta(days=91), day + pd.Timedelta(days=182)
    target = kelly_target(forecasts.combination, volatility, START_WEALTH)
    return {
        "signal": signal.date().isoformat(),
        "recorded_at": now.isoformat(),
        "information_cutoff": cutoff_for(signal).isoformat(),
        "curve_date": day.date().isoformat(),
        "last_curve_in_data": curves.dates[-1].date().isoformat(),
        "bank_rate_before_signal": float(rates[rates.index < signal].iloc[-1]),
        "target_forward": {
            "start": start.date().isoformat(),
            "end": end.date().isoformat(),
            "rate_pct": float(row.forward),
            "horizon_sessions": HORIZON,
        },
        "forecast_fall_bp": {m: float(forecasts[m]) for m in MODELS},
        "predicted_forward_pct": float(row.forward - forecasts.combination / 100),
        "daily_volatility_bp": volatility,
        "half_kelly_contracts_per_100k": target,
        "half_kelly_whole_contracts_per_100k": int(np.trunc(target)),
        "hurdle_score": float(forecasts.combination / HURDLE_BP),
        "inputs_sha256": inputs,
        "git_commit": git_commit(),
    }


def git_commit() -> str | None:
    try:
        return subprocess.run(
            ["git", "-C", str(ROOT), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def check_frozen_reproduction(curves_frame, rates, signal="2026-11-18") -> None:
    """The live pipeline must reproduce the frozen study's last published forecast."""
    signal = pd.Timestamp(signal)
    frozen = pd.read_csv(
        ROOT / "outputs/term_models/forecasts.csv", parse_dates=["signal"]
    ).set_index("signal")
    curves = Curves(curves_frame)
    features = build_features(curves, rates)
    sessions = curves.dates[
        (curves.dates >= pd.Timestamp(signal.year, 1, 1)) & (curves.dates < signal)
    ]
    live = walk_forward(features, curves, rates, list(sessions) + [signal]).loc[signal]
    expected = frozen.loc[signal, list(MODELS)].astype(float)
    if not np.allclose(live[list(MODELS)].astype(float), expected, atol=1e-9):
        raise ValueError("Live pipeline no longer reproduces the frozen forecast")


def record(now: pd.Timestamp | None = None) -> dict | None:
    now = now or pd.Timestamp(datetime.now(UTC))
    signal = latest_signal(now)
    if any(r["signal"] == signal.date().isoformat() for r in ledger_records()):
        print(f"Already recorded {signal.date()}")
        return None
    folder = DOWNLOADS / now.strftime("%Y-%m-%dT%H%M%SZ")
    inputs = download(folder, now.tz_convert("UTC").tz_localize(None))
    frozen = pd.read_parquet(ROOT / "data/metadata/ois.parquet")
    fresh = parse_curves([folder / name for name in CURVE_FILES])
    rates = read_bank_rate(folder / "bank_rate.csv")
    inputs["data/metadata/ois.parquet"] = sha256(
        (ROOT / "data/metadata/ois.parquet").read_bytes()
    )
    for name in FROZEN_FILES:
        inputs[name] = sha256((ROOT / name).read_bytes())
    curves_frame = combined_curves(frozen, fresh)
    check_frozen_reproduction(curves_frame, rates)
    entry = forecast_record(curves_frame, rates, signal, now, inputs)
    entry["download_folder"] = str(folder.relative_to(ROOT))
    append(entry)
    print(json.dumps({k: entry[k] for k in ("signal", "curve_date")}))
    print(json.dumps(entry["forecast_fall_bp"]))
    return entry


def score_records(records, curves_frame, rates) -> dict[str, pd.DataFrame]:
    """Score matured forecasts against the market forward, and a paper Kelly book."""
    curves = Curves(curves_frame)
    position = {d: i for i, d in enumerate(curves.dates)}
    rows = []
    for r in records:
        day = pd.Timestamp(r["curve_date"])
        i = position.get(day)
        if i is None or i + HORIZON >= len(curves.dates):
            continue
        later = curves.dates[i + HORIZON]
        if curves.available[i + HORIZON] > pd.Timestamp.now(tz="UTC"):
            continue
        start = pd.Timestamp(r["target_forward"]["start"])
        end = pd.Timestamp(r["target_forward"]["end"])
        realised = 100 * (
            r["target_forward"]["rate_pct"] - curves.forward(i + HORIZON, start, end)
        )
        rows.append(
            {
                "signal": r["signal"],
                "recorded_at": r["recorded_at"],
                "curve_date": r["curve_date"],
                "outcome_curve_date": later.date().isoformat(),
                "forecast_fall_bp": r["forecast_fall_bp"]["combination"],
                "realised_fall_bp": realised,
            }
        )
    matured = pd.DataFrame(rows)
    if len(matured):
        # Holiday signals can share a curve; score each curve's first forecast once.
        matured = matured.drop_duplicates("curve_date", keep="first")
    summary = {"matured": len(matured), "minimum_for_judgement": MIN_SCORED}
    if len(matured) > 2:
        summary.update(
            rate_accuracy(matured.forecast_fall_bp, matured.realised_fall_bp)
        )
    out = {"matured": matured, "accuracy": pd.DataFrame([summary])}
    logged = pd.DataFrame(records)
    if len(logged):
        logged["signal"] = pd.to_datetime(logged.signal)
        first = logged.signal.min() + pd.Timedelta(days=1)
        sessions = curves.dates[
            (curves.dates >= first) & (curves.dates < curves.dates[-1])
        ]
        panel = proxy_panel(curves, first, curves.dates[-1]) if len(sessions) else []
        if len(panel):
            by_signal = logged.set_index("signal")
            mean = by_signal.forecast_fall_bp.map(lambda f: f["combination"])
            mean = mean.reindex(pd.DatetimeIndex(panel.signal))
            vol = by_signal.daily_volatility_bp.reindex(pd.DatetimeIndex(panel.signal))
            mean.index = vol.index = panel.index
            book = kelly_book(panel, mean, vol, fraction=KELLY_FRACTION)
            out["paper_kelly"] = pd.DataFrame(
                [{**growth_summary(book), "missing_signals": int(mean.isna().sum())}]
            )
    return out


def score() -> dict[str, pd.DataFrame]:
    records = ledger_records()
    if not records:
        raise ValueError("Empty ledger")
    verify_chain()
    latest = DOWNLOADS / records[-1]["download_folder"].split("/")[-1]
    frozen = pd.read_parquet(ROOT / "data/metadata/ois.parquet")
    fresh = parse_curves([latest / name for name in CURVE_FILES])
    rates = read_bank_rate(latest / "bank_rate.csv")
    results = score_records(records, combined_curves(frozen, fresh), rates)
    OUT.mkdir(parents=True, exist_ok=True)
    for name, table in results.items():
        table.to_csv(OUT / f"{name}.csv", index=False)
    print(results["accuracy"].round(4).to_string(index=False))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["record", "score", "verify"])
    command = parser.parse_args().command
    if command == "record":
        record()
    elif command == "score":
        score()
    else:
        print(verify_chain(), "records, chain intact")


if __name__ == "__main__":
    main()
