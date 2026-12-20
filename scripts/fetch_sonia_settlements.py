"""Retrieve the predeclared ICE SONIA settlement windows into ignored storage."""

from __future__ import annotations

import argparse
import time

import pandas as pd
import requests

from policy_gap.forecast_log import sha256
from policy_gap.sonia_settlements import MANIFEST, RAW, WINDOWS, calendars, marks
from policy_gap.sonia_signal import inputs


def download(session, path, day, mode):
    stamp = day.strftime("%m%d")
    folder = day.strftime("%Y/%m")
    tail = (
        f"iceu/sim/{folder}/LIF{stamp}F_SIM.csv.zip"
        if mode == "sim"
        else f"nyse/{folder}/LIF{stamp}F.csv.zip"
    )
    for _ in range(3):
        try:
            response = session.get(
                f"https://www.ice.com/publicdocs/irm_files/{tail}", timeout=22
            )
        except requests.RequestException:
            time.sleep(10)
            continue
        if response.status_code == 429:
            delay = response.headers.get("Retry-After", "3600")
            if delay.isdecimal():
                wait = int(delay)
            else:
                resume = pd.to_datetime(delay, utc=True, errors="coerce")
                wait = (
                    3600
                    if pd.isna(resume)
                    else (resume - pd.Timestamp.now(tz="UTC")).total_seconds()
                )
            print(
                f"ICE rate limit on {day.date()}. Retrying in {max(wait, 1):.0f} seconds.",
                flush=True,
            )
            time.sleep(max(wait, 1))
            continue
        response.raise_for_status()
        temporary = path.with_suffix(".part")
        temporary.write_bytes(response.content)
        marks(temporary, day)
        temporary.replace(path)
        time.sleep(1.15)
        return
    raise RuntimeError(f"ICE archive unavailable after retries for {day.date()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("samples", nargs="+", choices=tuple(WINDOWS))
    parser.add_argument("--pin", action="store_true", help="Register completed windows")
    args = parser.parse_args()
    curves, _, _ = inputs()
    RAW.mkdir(parents=True, exist_ok=True)
    paths = []
    with requests.Session() as session:
        for sample, dates, mode in calendars(curves.dates):
            if sample not in args.samples:
                continue
            for day in dates:
                path = RAW / f"{day.date()}-{mode}.zip"
                if not path.exists():
                    download(session, path, day, mode)
                paths.append((path, day))
            print(f"{sample}: {len(dates)} downloaded or cached", flush=True)
    if args.pin:
        pinned = set(MANIFEST.read_text().splitlines()) if MANIFEST.exists() else set()
        by_name = {line.split()[1]: line.split()[0] for line in pinned}
        for path, day in paths:
            marks(path, day)
            checksum = sha256(path.read_bytes())
            if path.name in by_name and by_name[path.name] != checksum:
                raise ValueError(f"Previously pinned file changed: {path.name}")
            by_name[path.name] = checksum
        tmp = MANIFEST.with_suffix(".part")
        tmp.write_text(
            "".join(
                f"{checksum}  {name}\n" for name, checksum in sorted(by_name.items())
            )
        )
        tmp.replace(MANIFEST)


if __name__ == "__main__":
    main()
