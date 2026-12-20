"""Load official ICE clearing marks for an independent SONIA replay."""

from __future__ import annotations

import argparse
import csv
import io
import itertools
import zipfile

import numpy as np
import pandas as pd

from policy_gap.forecast_log import sha256
from policy_gap.sonia_book import score
from policy_gap.sonia_cost import OUT, evaluate, forecast
from policy_gap.sonia_signal import DELAY, HORIZON, ROOT, forecasts, inputs
from policy_gap.sterling import save
from policy_gap.strengthening_market import third_wednesday

RAW = ROOT / "data/raw/sonia_ice_irm"
MANIFEST = ROOT / "research/strengthening/sonia_clearing.sha256"
WINDOWS = {
    "settle22": ("2022-01-04", "2022-12-30", "origin"),
    "settle24": ("2024-01-02", "2024-12-31", "origin"),
    "settle26": ("2026-11-09", "2026-12-18", "sim"),
}


def marks(path, date):
    day = date.strftime("%Y%m%d")
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) != 1 or not names[0].lower().endswith(".csv"):
            raise ValueError(f"Unexpected archive contents in {path.name}")
        with io.TextIOWrapper(archive.open(names[0]), encoding="latin1") as stream:
            rows = csv.reader(stream)
            header = next(rows)
            if header[0] != "10" or header[3:6] != [day, "F", day]:
                raise ValueError(f"Wrong date or non-final file in {path.name}")
            for row in rows:
                if row[:3] == ["40", "SO3", "F"]:
                    if row[4] != "GBP" or float(row[5]) != 10_000:
                        raise ValueError("Unexpected SO3 price scale")
                    break
            else:
                raise ValueError(f"Missing SO3 futures section in {path.name}")
            found = {}
            month = None
            for row in rows:
                if row[0] == "40":
                    break
                if row[0] == "50":
                    month = row[1][:6]
                    if row[1] != month + "00" or row[6] != row[1]:
                        raise ValueError(f"Invalid accrual month in {path.name}")
                if row[:4] == ["60", "0", "F", "1"] and month is not None:
                    start = third_wednesday(month)
                    value = int(row[4]) / 10_000
                    if start in found or not 75 < value < 110:
                        raise ValueError(f"Unexpected SO3 settlement in {path.name}")
                    found[start] = value
                    month = None
    if not found:
        raise ValueError(f"Empty SO3 section in {path.name}")
    return found


def calendars(curve_dates):
    for sample, (start, end, mode) in WINDOWS.items():
        dates = curve_dates[(curve_dates >= start) & (curve_dates <= end)]
        if pd.Timestamp(end) > curve_dates[-1]:
            next_day = curve_dates[-1] + pd.offsets.BDay()
            if next_day != pd.Timestamp(end):
                raise ValueError("Expected only one exchange day beyond the curve")
            dates = dates.append(pd.DatetimeIndex([next_day]))
        yield sample, dates, mode


def match(frame, cash_prices):
    dates = cash_prices.index
    rows = []
    for i, (entry, exit_) in enumerate(itertools.pairwise(dates)):
        origin = frame.iloc[frame.index.searchsorted(entry) - DELAY]
        contract = origin.start
        a, b = cash_prices.loc[[entry, exit_], contract]
        observed = (
            100 * (cash_prices.iloc[i + HORIZON][contract] - a)
            if i + HORIZON < len(dates)
            else np.nan
        )
        if not np.isfinite([a, b]).all() or (
            i + HORIZON < len(dates) and not np.isfinite(observed)
        ):
            raise ValueError(
                f"Missing {contract.date()} marks for entry {entry.date()}"
            )
        rows.append(
            {
                "entry": entry,
                "exit": exit_,
                "origin": origin.name,
                "contract_id": contract,
                "entry_mark": a,
                "exit_mark": b,
                "model": origin.simple,
                "revised": origin.matched_model,
                "local": origin.matched_local,
                "regime": int(origin.regime),
                "horizon": observed,
            }
        )
    return pd.DataFrame(rows).set_index("entry")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample", choices=tuple(WINDOWS), action="append")
    args = parser.parse_args()
    curves, bank, ext = inputs()
    frame = forecasts(curves, bank, ext)
    frame["simple"] = forecast(curves, frame)
    tables = []
    forecast_scores = []
    expected = {
        name: digest
        for digest, name in (line.split() for line in MANIFEST.read_text().splitlines())
    }
    for sample, dates, mode in calendars(curves.dates):
        if args.sample and sample not in args.sample:
            continue
        if not all(f"{day.date()}-{mode}.zip" in expected for day in dates):
            if args.sample:
                raise ValueError(f"Unpinned or incomplete ICE window {sample}")
            print(f"{sample}: incomplete archive; excluded")
            continue
        prices = {}
        for day in dates:
            path = RAW / f"{day.date()}-{mode}.zip"
            if sha256(path.read_bytes()) != expected[path.name]:
                raise ValueError(f"Changed ICE source {path.name}")
            prices[day] = marks(path, day)
        panel = match(frame, pd.DataFrame.from_dict(prices, orient="index"))
        tables.append(evaluate(panel, sample))
        forecast_scores.extend(
            score(sample, panel.horizon, panel.model, panel.revised, panel.local)
        )
        print(f"{sample}: {len(prices)} settlements, {len(panel)} daily intervals")
    if not tables:
        raise ValueError("No complete registered ICE windows")
    save(pd.DataFrame(forecast_scores), OUT / "settlement_forecast.csv")
    for name, rows in zip(
        ("summary", "inference", "regimes"), zip(*tables), strict=True
    ):
        save(pd.concat(rows, ignore_index=True), OUT / f"settlement_{name}.csv")


if __name__ == "__main__":
    main()
