"""Independent public-rate monitoring. No orders and no asset portfolio inputs."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd
import requests

from policy_gap.daily_futures import account
from policy_gap.forecast_log import (
    BANK_RATE,
    CURVE_FILES,
    ROOT,
    combined_curves,
    parse_curves,
    read_bank_rate,
    sha256,
)
from policy_gap.sonia_book import HURDLE, net, side_path
from policy_gap.sonia_signal import (
    HORIZON,
    PROTOCOL,
    RAW,
    REFERENCE,
    SPEC,
    Curves,
    align,
    forecasts,
    gilt_series,
    treasury,
)
from policy_gap.sterling import digest, save

LEDGER = SPEC.with_name("sonia_shadow.jsonl")
SEED = RAW / "initial_rates.csv"
REPORT = ROOT / "reports/strengthening/sonia_monitor.md"
MONITOR = ROOT / "outputs/sonia_signal/private/monitor"
BASE = pd.Timestamp("2026-12-17")


def request_file(path, url):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        response = requests.get(
            url, headers={"User-Agent": "Mozilla/5.0 (PolicyGap research)"}, timeout=180
        )
        response.raise_for_status()
        magic = (
            b"PK"
            if path.suffix == ".zip"
            else (b"DATE," if path.name == "bank_rate.csv" else b"Date,")
        )
        if not response.content.startswith(magic):
            raise ValueError(f"Invalid rates download for {path.name}")
        tmp = path.with_suffix(".part")
        tmp.write_bytes(response.content)
        tmp.replace(path)
    return path


def revision():
    names = [
        "sonia_signal",
        "sonia_book",
        "term_models",
        "sterling_model",
        "daily_futures",
        "forecast_log",
    ]
    return digest(
        {
            key: sha256(Path(__file__).with_name(key + ".py").read_bytes())
            for key in names
        }
        | {
            "protocol": sha256(PROTOCOL.read_bytes()),
            "seed": SPEC.with_name("sonia_seed.sha256").read_text().strip(),
        }
    )


def capture(day):
    """Keep pinned features and price history. Extend only by later published dates."""
    stored = json.loads(SPEC.read_text())
    paths = [REFERENCE / name for name in (*CURVE_FILES, "bank_rate.csv")]
    for path in paths:
        if sha256(path.read_bytes()) != stored["files"][str(path.relative_to(ROOT))]:
            raise ValueError("Changed base curve")
    if (
        sha256(SEED.read_bytes())
        != SPEC.with_name("sonia_seed.sha256").read_text().strip()
    ):
        raise ValueError("Changed rate history")
    seed = pd.read_csv(
        SEED,
        index_col="date",
        parse_dates=True,
        converters={k: float for k in ("us", "uk", "inflation")},
    )
    original = parse_curves(paths[:2])
    bank = read_bank_rate(paths[2])
    folder = RAW / "live" / str(day.date())
    shared = REFERENCE.parent / str(day.date())
    urls = CURVE_FILES | {
        "bank_rate.csv": BANK_RATE.format(to=day.strftime("%d/%b/%Y"))
    }
    if shared != REFERENCE:
        new = [
            shared / k if (shared / k).exists() else request_file(folder / k, v)
            for k, v in urls.items()
        ]
        paths.extend(new)
        original = combined_curves(original, parse_curves(new[:2]))
        extra = read_bank_rate(new[2])
        bank = pd.concat([bank, extra.loc[extra.index > BASE]])
    curves = Curves(original[original.date < day])
    dates = curves.dates
    if not dates.equals(bank.loc[dates[0] : dates[-1]].index) or not dates[
        dates <= BASE
    ].equals(seed.index):
        raise ValueError("Missing OIS dates. Wait for the monthly archive.")
    extension = dates[dates > BASE]
    if len(extension):
        sources = stored["sources"]
        us = []
        for year in range(BASE.year, dates[-1].year + 1):
            url = sources["us_2026.csv"].replace("2026", str(year))
            dest = folder if year == day.year else RAW / "live" / "annual"
            us.append(request_file(dest / f"us_{year}.csv", url))
        paths.extend(us)
        aligned = {"us": treasury(us)}
        for key, kind, term in (
            ("uk", "Nominal", 2.0),
            ("inflation", "Inflation", 5.0),
        ):
            latest = gilt_series(new[1], kind, term)
            if len(extension[extension < latest.index.min()]):
                name = f"glc{kind.lower()}.zip"
                monthly = RAW / "live" / str(day.to_period("M")) / name
                archive = request_file(monthly, sources[name])
                history = gilt_series(archive, kind, term)
                needed = extension[extension < latest.index.min()]
                if history.index.max() < needed[-1]:
                    # The Bank may update the previous month a day after the OIS series.
                    archive = request_file(folder / name, sources[name])
                    history = gilt_series(archive, kind, term)
                paths.append(archive)
                latest = pd.concat(
                    [history.loc[history.index < latest.index.min()], latest]
                )
            aligned[key] = latest
        seed = pd.concat([seed, align(aligned, extension)])
    hashes = {str(p.relative_to(ROOT)): sha256(p.read_bytes()) for p in paths}
    return curves, bank, seed, hashes


def ledger(path=LEDGER):
    records = []
    if not path.exists():
        return records
    for line in path.read_text().splitlines():
        row = json.loads(line)
        checksum = row.pop("sha256")
        last = records[-1] if records else None
        if (
            row["previous"] != (last["sha256"] if last else None)
            or checksum != digest(row)
            or (
                last
                and (
                    row["curve"] <= last["curve"]
                    or row["recorded"] <= last["recorded"]
                    or row["revision"] != last["revision"]
                )
            )
        ):
            raise ValueError("Invalid SONIA monitoring history")
        records.append(row | {"sha256": checksum})
    return records


def append(frame, hashes, now, path=LEDGER, *, model_revision=None):
    records = ledger(path)
    model_revision = revision() if model_revision is None else model_revision
    if records and records[-1]["revision"] != model_revision:
        raise ValueError("New model needs a separate ledger")
    row = frame.iloc[-1]
    age = (now.tz_convert("UTC").tz_localize(None).normalize() - row.name).days
    if age <= 0 or (records and pd.Timestamp(records[-1]["curve"]) > row.name):
        raise ValueError("Invalid or regressing curve date")
    if age > 7 or (records and pd.Timestamp(records[-1]["curve"]) == row.name):
        return False
    keys = [
        "original_model",
        "original_low",
        "original_high",
        "matched_model",
        "matched_low",
        "matched_high",
        "forward_bp",
        "previous",
        "quarter_pct",
    ]
    item = {k: float(row[k]) for k in keys}
    item.update(
        curve=str(row.name.date()),
        start=str(row.start.date()),
        end=str(row.end.date()),
        recorded=now.isoformat(),
        revision=model_revision,
        inputs=hashes,
        previous_model_bp=item.pop("previous"),
        previous=records[-1]["sha256"] if records else None,
    )
    item["sha256"] = digest(item)
    with path.open("a") as out:
        out.write(json.dumps(item, allow_nan=False, sort_keys=True) + "\n")
    return True


def monitoring(records, curves):
    """Paper price changes only. Never enter a missed trade retroactively."""
    dates = curves.dates
    results = []
    entries = {}
    for record in records:
        origin = pd.Timestamp(record["curve"])
        at = (
            pd.Timestamp(record["recorded"])
            .tz_convert("UTC")
            .tz_localize(None)
            .normalize()
        )
        if at <= origin:
            raise ValueError("Invalid capture time")
        i = dates.get_loc(origin)
        fill = dates.searchsorted(at, side="right")
        if fill < len(dates) - 1:
            entries.setdefault(fill, record)
        for key, stop in (("original", i + HORIZON), ("matched", fill + HORIZON)):
            if stop >= len(dates) or dates[stop] <= at:
                continue
            if key == "original":
                a = origin + pd.Timedelta(days=91)
                b = origin + pd.Timedelta(days=182)
                actual = record["forward_bp"] - 100 * curves.forward(stop, a, b)
            else:
                a, b = pd.Timestamp(record["start"]), pd.Timestamp(record["end"])
                actual = 100 * (curves.forward(fill, a, b) - curves.forward(stop, a, b))
            results.append(
                {
                    "curve": origin,
                    "target": key,
                    "outcome": dates[stop],
                    "actual_bp": actual,
                    "forecast_bp": record[key + "_model"],
                    "previous_bp": record["previous_model_bp"],
                }
            )
    marks = []
    for i in range(min(entries, default=len(dates)), len(dates) - 1):
        if i not in entries:
            marks.append((dates[i], "flat", 0.0, 0.0, 0.0))
            continue
        r = entries[i]
        a, b = pd.Timestamp(r["start"]), pd.Timestamp(r["end"])
        marks.append(
            (
                dates[i],
                r["start"],
                100 - curves.forward(i, a, b),
                100 - curves.forward(i + 1, a, b),
                r["matched_model"],
            )
        )
    paper = pd.DataFrame(
        marks, columns=["date", "contract_id", "entry_mark", "exit_mark", "signal"]
    ).set_index("date")
    if len(paper):
        sides = pd.DataFrame(
            {"model": side_path(paper.signal, paper.contract_id)}, index=paper.index
        )
        gross, turnover = account(paper, sides)
        paper = paper.assign(
            side=sides.model,
            net=net(gross, turnover, 1).model,
            double=net(gross, turnover, 2).model,
        )
    return pd.DataFrame(
        results,
        columns=[
            "curve",
            "target",
            "outcome",
            "actual_bp",
            "forecast_bp",
            "previous_bp",
        ],
    ), paper


def report(records, results, paper, now, *, added):
    r = records[-1]
    age = (
        now.tz_convert("UTC").tz_localize(None).normalize() - pd.Timestamp(r["curve"])
    ).days
    freshness = (
        "Stale curve. No new signal is eligible."
        if age > 7
        else (
            "Recorded a new curve." if added else "No new curve since the last capture."
        )
    )
    lines = [
        "# SONIA forward test",
        "",
        (
            f"Last check {now.strftime('%d %B %Y %H:%M UTC')}. "
            f"Latest recorded curve {r['curve']}. Distinct origins {len(records)}. {freshness}"
        ),
        "",
        "**Research only. The historical tests failed. No orders or live capital.**",
        "",
        (
            f"The entry threshold is {HURDLE:.2f} bp including double spreads and fees. "
            f"The latest forecast {'cleared' if abs(r['matched_model']) > HURDLE else 'did not clear'} that threshold."
        ),
        "",
        "Positive forecasts mean a rate fall. Figures below are in basis points, with empirical 80% ranges.",
        "",
        "| Target | Forecast | Range | Matured | Skill vs no change |",
        "|---|---:|---:|---:|---:|",
    ]
    for key, title in (
        ("original", "91–182 day forward"),
        ("matched", "Quarter starting " + r["start"]),
    ):
        obs = results.loc[results.target == key]
        skill = "Pending"
        if len(obs) and obs.actual_bp.pow(2).sum() > 0:
            score = (
                1
                - (obs.forecast_bp - obs.actual_bp).pow(2).sum()
                / obs.actual_bp.pow(2).sum()
            )
            skill = f"{score:+.2%}"
        lines.append(
            f"| {title} | {r[key + '_model']:+.2f} | {r[key + '_low']:+.2f} to {r[key + '_high']:+.2f} | {len(obs)} | {skill} |"
        )
    lines += [
        "",
        (
            "The original horizon is 21 sessions from the curve. The matched horizon starts at the first eligible close after capture. "
            "Only the matched forecast enters a hypothetical one-contract account based on fitted OIS changes. "
            "The comparison uses no equities, gold or interest income. Missing signals leave the account flat."
        ),
        "",
    ]
    if len(paper):
        lines.append(
            f"Net £{paper.net.sum():,.2f} after costs, £{paper.double.sum():,.2f} at double spreads. "
            f"{int(paper.side.abs().sum())} exposed sessions. Includes a hypothetical final exit."
        )
    else:
        lines.append(
            "Waiting for the first complete holding interval after the initial capture."
        )
    lines += [
        "",
        (
            "No duplicate or retrospective signals. The first review requires 252 matured forecasts per target. "
            "Actual futures execution still needs independent bid, ask and fill evidence."
        ),
    ]
    tmp = REPORT.with_suffix(".part")
    tmp.write_text("\n".join(lines) + "\n")
    tmp.replace(REPORT)


def verify():
    from policy_gap.sonia_cost_forward import LEDGER as COST_LEDGER
    from policy_gap.sonia_cost_forward import model_revision

    records = ledger()
    if not records or records[-1]["revision"] != revision():
        raise ValueError("Missing records or changed SONIA model")
    if (
        sha256(SEED.read_bytes())
        != SPEC.with_name("sonia_seed.sha256").read_text().strip()
    ):
        raise ValueError("Changed seed")
    print(f"Verified {len(records)} SONIA-only records and pinned rate seed")
    candidate = ledger(COST_LEDGER)
    if not candidate or candidate[-1]["revision"] != model_revision():
        raise ValueError("Missing or changed lower-turnover forecast ledger")
    print(f"Verified {len(candidate)} lower-turnover SONIA records")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    if parser.parse_args().verify:
        verify()
        return
    now = pd.Timestamp.now(tz="UTC")
    if now.weekday() < 5 and now.hour < 18:
        raise ValueError("Record after 18:00 UTC")
    curves, bank, external, hashes = capture(now.tz_localize(None).normalize())
    frame = forecasts(curves, bank, external)
    recorded = pd.Timestamp.now(tz="UTC")
    added = append(frame, hashes, recorded)
    records = ledger()
    if not records:
        raise ValueError("No fresh origin for initial capture")
    results, paper = monitoring(records, curves)
    save(results, MONITOR / "scored.csv")
    save(paper.reset_index(), MONITOR / "paper.csv")
    report(records, results, paper, recorded, added=added)
    print(f"SONIA only: added={added}, records={len(records)}, matured={len(results)}")
    from policy_gap.sonia_cost_forward import update

    update(curves, frame, hashes, recorded)


if __name__ == "__main__":
    main()
