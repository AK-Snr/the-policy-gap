"""Reproducible source ingestion, development analytics and transparent reporting."""

from __future__ import annotations

import argparse
import io
import json
import logging
import time
import zipfile
from pathlib import Path
from urllib.error import URLError

import numpy as np
import pandas as pd

from policy_gap.analytics import forecast, forward, retrospective_diagnostic, taylor
from policy_gap.data import ONS, SOURCES, as_of, fetch, ons_snapshot

ROOT = Path(__file__).resolve().parents[2]
LOG = logging.getLogger(__name__)


def ingest() -> None:
    records, failures = [], []
    for key, url in SOURCES.items():
        suffix = (
            ".json"
            if key in ONS
            else ".csv"
            if key == "bank_rate"
            else ".html"
            if key == "official_rate_history"
            else ".xlsx"
            if key == "ukmpd"
            else ".zip"
        )
        records.append(fetch(url, ROOT / "data/raw" / f"{key}{suffix}"))
    jobs = []
    for key in ONS:
        payload = json.loads((ROOT / "data/raw" / f"{key}.json").read_text())
        for version in payload["versions"]:
            jobs.append(
                (
                    "https://www.ons.gov.uk" + version["uri"] + "/data?format=json",
                    ROOT / "data/vintages" / key / (version["label"] + ".json"),
                )
            )
    # Serial archive requests, one per second when uncached; respect rate limits.
    for url, path in jobs:
        try:
            if not path.with_suffix(path.suffix + ".metadata.json").exists():
                time.sleep(1)
            records.append(fetch(url, path))
        except (URLError, TimeoutError, OSError, ValueError) as error:
            failures.append({"url": url, "path": str(path), "error": str(error)})
            if getattr(error, "code", None) == 429:
                LOG.warning("ONS rate limit reached; stopping new archive requests")
                # Remaining uncached paths remain explicitly listed for a later run.
                for later_url, later_path in jobs[jobs.index((url, path)) + 1 :]:
                    meta = later_path.with_suffix(later_path.suffix + ".metadata.json")
                    if meta.exists():
                        records.append(fetch(later_url, later_path))
                    else:
                        failures.append(
                            {
                                "url": later_url,
                                "path": str(later_path),
                                "error": "Deferred after HTTP 429",
                            }
                        )
                break
    (ROOT / "data/metadata/manifest.json").write_text(
        json.dumps(
            sorted(
                [
                    {
                        **r,
                        "path": str(Path(r["path"]).relative_to(ROOT))
                        if Path(r["path"]).is_absolute()
                        else r["path"],
                    }
                    for r in records
                ],
                key=lambda x: x["path"],
            ),
            indent=2,
        )
    )
    (ROOT / "data/metadata/download_errors.json").write_text(
        json.dumps(failures, indent=2)
    )
    LOG.info(
        "Verified %d downloads; %d failed archive requests", len(records), len(failures)
    )


def build_observations() -> pd.DataFrame:
    frames = []
    for record in json.loads((ROOT / "data/metadata/manifest.json").read_text()):
        path = ROOT / record["path"]
        if path.suffix != ".json" or not ("vintages" in path.parts or path.stem in ONS):
            continue
        key = path.parent.name if "vintages" in path.parts else path.stem
        frames.append(
            ons_snapshot(
                json.loads(path.read_text()), key, record["url"], record["retrieved_at"]
            )
        )
    result = pd.concat(frames, ignore_index=True).drop_duplicates(
        ["series", "period", "vintage"]
    )
    if not np.isfinite(result.value).all():
        raise ValueError("Nonfinite source values")
    if (
        pd.to_datetime(result.available_at, utc=True)
        < pd.to_datetime(result.publication_timestamp, utc=True)
    ).any():
        raise ValueError("Invalid chronology")
    result.to_parquet(ROOT / "data/metadata/observations.parquet", index=False)
    return result


def ois_curves(asof: str) -> pd.DataFrame:
    """Read source spot curves, retain maturities and percent CC convention.

    Current-month and archival curves may be revised. These are latest-vintage
    market-curve diagnostics, never asserted to be historical tradable quotations.
    """
    frames = []
    for name in ("ois", "latest_curves"):
        with zipfile.ZipFile(ROOT / "data/raw" / f"{name}.zip") as archive:
            for member in sorted(archive.namelist()):
                if "OIS" not in member:
                    continue
                book = pd.ExcelFile(io.BytesIO(archive.read(member)))
                for sheet in [s for s in book.sheet_names if "spot" in s]:
                    raw = pd.read_excel(book, sheet_name=sheet, header=None)
                    maturity = pd.to_numeric(raw.iloc[3, 1:], errors="coerce")
                    body = raw.iloc[5:].copy()
                    dates = pd.to_datetime(body.iloc[:, 0], errors="coerce")
                    for j, years in enumerate(maturity):
                        if pd.isna(years):
                            continue
                        values = pd.to_numeric(body.iloc[:, j + 1], errors="coerce")
                        f = pd.DataFrame(
                            {"date": dates, "maturity": years, "spot_pct_cc": values}
                        )
                        f["source_member"] = member
                        frames.append(f.dropna(subset=["date", "spot_pct_cc"]))
    curves = pd.concat(frames, ignore_index=True)
    # Date-only records become available conservatively two calendar days later.
    # Actual publication target is next business day noon, but history not verified.
    curves["available_at"] = pd.to_datetime(curves.date, utc=True) + pd.Timedelta(
        days=2
    )
    curves = curves.loc[curves.available_at <= pd.Timestamp(asof)]
    curves = curves.drop_duplicates(["date", "maturity"], keep="last").sort_values(
        ["date", "maturity"]
    )
    if curves.empty or (curves.maturity <= 0).any():
        raise ValueError("Missing usable OIS curve")
    curves.to_parquet(ROOT / "data/metadata/ois.parquet", index=False)
    return curves


def archived_forecasts(obs: pd.DataFrame, config: dict) -> pd.DataFrame:
    """Development sample before holdout; inputs from archived snapshots only.

    Targets are earliest available ARCHIVED estimates, not guaranteed first releases.
    Every forecast requires the immediately next calendar observation to be unseen.
    No incomplete or future vintage is silently substituted.
    """
    rows = []
    for series, group in obs.groupby("series"):
        freq = "M" if series == "cpi" else "Q"
        earliest = group.sort_values("available_at").drop_duplicates("period")
        targets = earliest.set_index("period")
        for stamp in sorted(group.available_at.unique()):
            if pd.Timestamp(stamp) >= pd.Timestamp(config["holdout_start"], tz="UTC"):
                continue
            train = as_of(group, stamp).sort_values("period")
            train = train[train.period_end >= str(config["start_year"]) + "-01-01"]
            if len(train) < config["minimum_training_observations"]:
                continue
            next_period = str(pd.Period(train.period.iloc[-1], freq=freq) + 1)
            if next_period not in targets.index:
                continue
            target = targets.loc[next_period]
            if pd.Timestamp(target.available_at) <= pd.Timestamp(stamp):
                raise ValueError("Forecast target already available")
            if pd.Period(next_period, freq=freq).start_time >= pd.Timestamp(
                config["holdout_start"]
            ):
                continue
            a = train.value.to_numpy()
            for method in ("unchanged", "mean", "ar1"):
                pred = forecast(a, method)
                rows.append(
                    {
                        "series": series,
                        "origin": stamp,
                        "period": next_period,
                        "model": method,
                        "forecast": pred,
                        "actual": target.value,
                        "error": target.value - pred,
                        "target_available_at": target.available_at,
                        "mode": "ARCHIVED_SNAPSHOT_DEVELOPMENT",
                    }
                )
    result = pd.DataFrame(rows).drop_duplicates(
        ["series", "period", "model"], keep="last"
    )
    return result


def research() -> None:
    config = json.loads((ROOT / "configs/research.json").read_text())
    observations = build_observations()
    current = as_of(observations, config["as_of"])
    out = ROOT / "outputs/tables"
    current.to_csv(out / "available_observations.csv", index=False)
    metrics, latest = [], []
    for key, group in current.groupby("series"):
        group = group.sort_values("period")
        group = group[group.period_end >= str(config["start_year"]) + "-01-01"]
        last = group.iloc[-1]
        for method in ("unchanged", "mean", "ar1"):
            latest.append(
                {
                    "series": key,
                    "period": last.period,
                    "latest": last.value,
                    "model": method,
                    "forecast": forecast(group.value.to_numpy(), method),
                    "forecast_period": str(
                        pd.Period(last.period, freq="M" if key == "cpi" else "Q") + 1
                    ),
                    "release": last.publication_timestamp,
                }
            )
        values = group.set_index("period").value
        # Holdout metrics intentionally never calculated here.
        dev = values[values.index < ("2023-01" if key == "cpi" else "2023Q1")]
        diag = retrospective_diagnostic(dev, config["minimum_training_observations"])
        diag.to_csv(out / f"{key}_latest_vintage_development.csv", index=False)
    pd.DataFrame(latest).to_csv(out / "current_forecasts.csv", index=False)
    historical = archived_forecasts(observations, config)
    historical.to_csv(out / "archived_development_forecasts.csv", index=False)
    for (series, method), group in historical.groupby(["series", "model"]):
        metrics.append(
            {
                "series": series,
                "model": method,
                "n": len(group),
                "mae": group.error.abs().mean(),
                "rmse": np.sqrt((group.error**2).mean()),
                "mode": "PRE_2023_ARCHIVED_DEVELOPMENT_ONLY",
            }
        )
    pd.DataFrame(metrics).to_csv(out / "development_metrics.csv", index=False)
    cpi = current[current.series == "cpi"].sort_values("period").iloc[-1]
    normative = [
        {
            "inflation_pct": cpi.value,
            "real_neutral_pct": r,
            "assumed_output_gap_pct": x,
            "normative_rate_pct": taylor(
                cpi.value, x, r, config["inflation_target_pct"]
            ),
        }
        for r in config["real_neutral_scenarios_pct"]
        for x in config["output_gap_scenarios_pct"]
    ]
    pd.DataFrame(normative).to_csv(out / "normative_sensitivity.csv", index=False)
    curves = ois_curves(config["as_of"])
    last_date = curves.date.max()
    curve = curves[curves.date == last_date].set_index("maturity").spot_pct_cc
    forwards = []
    for t1, t2 in [(1 / 12, 3 / 12), (0.25, 0.5), (0.5, 1), (1, 2), (2, 3)]:
        a = curve.index.to_numpy(dtype=float)
        if t1 < a.min() or t2 > a.max():
            continue
        z1, z2 = np.interp([t1, t2], a, curve.to_numpy()) / 100
        forwards.append(
            {
                "curve_date": str(last_date.date()),
                "start_year": t1,
                "end_year": t2,
                "forward_pct_cc": forward(z1, t1, z2, t2) * 100,
                "interpolation": "linear zero rate if necessary; no extrapolation",
            }
        )
    pd.DataFrame(forwards).to_csv(out / "ois_interval_forwards.csv", index=False)
    events = pd.read_excel(ROOT / "data/raw/ukmpd.xlsx", sheet_name="surprises")
    factors = pd.read_excel(ROOT / "data/raw/ukmpd.xlsx", sheet_name="factors")
    if (
        events.duplicated(["Datetime", "isMPC"]).any()
        or factors.duplicated(["Datetime", "isMPC"]).any()
    ):
        raise ValueError("Duplicate UKMPD event key")
    joined = events.merge(factors, on=["Datetime", "isMPC"], validate="one_to_one")
    # GMT timestamps documented by source readme. Full-sample estimated factors
    # are descriptive research only, never real-time trading features.
    joined["Datetime"] = pd.to_datetime(joined.Datetime, utc=True)
    joined = joined[joined.Datetime <= pd.Timestamp(config["as_of"])]
    joined.to_csv(out / "ukmpd_events.csv", index=False)
    event_rows = []
    for ismpc, subset in joined.groupby("isMPC"):
        for factor in ("Target", "Path", "QE"):
            for yield_col in ("GB2YT=RR", "GB5YT=RR", "GB10YT=RR"):
                sample = subset[[factor, yield_col]].dropna()
                event_rows.append(
                    {
                        "isMPC": ismpc,
                        "factor": factor,
                        "yield": yield_col,
                        "n": len(sample),
                        "correlation": sample.corr().iloc[0, 1],
                        "interpretation": "DESCRIPTIVE_ONLY_FACTORS_SHARE_UNDERLYING_PRICES",
                    }
                )
    pd.DataFrame(event_rows).to_csv(out / "event_associations.csv", index=False)
    summary = {
        "as_of": config["as_of"],
        "source_snapshot_rows": len(observations),
        "eligible_observations": len(current),
        "ois_date": str(last_date.date()),
        "event_count": len(joined),
        "archived_forecast_rows": len(historical),
        "final_holdout": "NOT_EVALUATED",
        "investment_performance": "NOT_COMPUTED",
        "status": "INCOMPLETE_TIER_1",
    }
    from policy_gap.extensions import execute

    summary.update(execute(ROOT, observations, current, curves, joined, config))
    (ROOT / "outputs/summary.json").write_text(json.dumps(summary, indent=2))
    LOG.info("Research outputs: %s", summary)
    from policy_gap.reporting import publish

    publish(ROOT, summary)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["ingest", "research", "all"])
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if args.command in ("ingest", "all"):
        ingest()
    if args.command in ("research", "all"):
        research()


if __name__ == "__main__":
    main()
