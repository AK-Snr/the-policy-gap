"""Offline replay and append-only prospective sterling forecasts. No broker access."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from policy_gap.forecast_log import ROOT, git_commit, sha256
from policy_gap.sterling_data import ASSETS, DAY, FROZEN, RAW, fetch, load, manifest
from policy_gap.sterling_evaluation import BOOKS, portfolios, scoreboard, simulate
from policy_gap.sterling_model import allocation, fund_models, rates
from policy_gap.term_models import HORIZON

OUT = ROOT / "outputs/sterling"
LEDGER = ROOT / "research/strengthening/sterling_ledger.jsonl"
PROTOCOL = ROOT / "research/strengthening/STERLING_PROTOCOL.md"


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True, allow_nan=False).encode())


def version():
    files = ["sterling_data", "sterling_model", "term_models", "forecast_log"]
    inputs = {
        name: sha256(Path(__file__).with_name(name + ".py").read_bytes())
        for name in files
    }
    return digest(inputs | {"protocol": sha256(PROTOCOL.read_bytes())})


def latest(market, forecasts, funds):
    row = forecasts.iloc[-1]
    columns = [
        "bank_bp",
        "ois_change",
        "bank_change",
        "forward_bp",
        "sonia_fall",
        "bank_low",
        "bank_high",
        "bank_down",
        "bank_hold",
        "bank_up",
        "sonia_low",
        "sonia_high",
    ]
    last = market.returns.index[-1]
    snapshot = {
        "curve": str(row.name.date()),
        "bank_target": str(row.bank_target.date()),
        "bank_prediction_pct": (row.bank_bp + row.bank_change) / 100,
        "sonia_prediction_pct": (row.forward_bp - row.sonia_fall) / 100,
        "fund_close": str(last.date()),
        "fund_curve": str(forecasts.index[forecasts.index < last][-1].date()),
        "rate": {key: float(row[key]) for key in columns},
        "funds": {
            key: funds[key].iloc[-1].to_dict()
            for key in ("risk", "excess", "trailing", "ewma")
        },
        "paper_weights": {
            label: dict(
                zip(
                    names,
                    allocation(
                        market, funds, len(market.returns) - 1, names, "model"
                    ).tolist(),
                    strict=True,
                )
            )
            for label, names in BOOKS.items()
        },
    }
    digest(snapshot)  # reject non-finite forecasts before publication
    return snapshot


def save(table, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(path, index=False, float_format="%.12g")


def replay():
    market = load(RAW / DAY, json.loads(FROZEN.read_text()))
    forecasts = rates(market.curves, market.bank)
    funds = fund_models(market, forecasts)
    summary = scoreboard(forecasts, funds)
    tables = portfolios(market, funds) | {"scores": summary, "quality": market.checks}
    for name, table in tables.items():
        save(table, OUT / f"{name}.csv")
    (OUT / "snapshot.json").write_text(
        json.dumps(
            latest(market, forecasts, funds), indent=2, sort_keys=True, allow_nan=False
        )
        + "\n"
    )
    print(
        summary.loc[
            summary.period == "all",
            ["target", "reference", "origins", "skill", "adjusted_p", "passed"],
        ].to_string(index=False)
    )
    print(tables["verdict"].to_string(index=False))


def read_ledger(path=LEDGER):
    if not path.exists():
        return []
    records = []
    prev = None
    for line in path.read_text().splitlines():
        entry = json.loads(line)
        check = entry.pop("sha256")
        if entry["previous"] != prev or digest(entry) != check:
            raise ValueError("Sterling ledger integrity failure")
        if records and (
            entry["recorded"] <= records[-1]["recorded"]
            or entry["version"] != records[0]["version"]
            or any(entry[k] < records[-1][k] for k in ("curve", "fund_close"))
        ):
            raise ValueError("Unordered or incompatible forecast records")
        records.append(entry | {"sha256": check})
        prev = check
    return records


def log(snapshot, inputs, recorded, path=LEDGER):
    records = read_ledger(path)
    today = recorded.tz_convert("UTC").tz_localize(None).normalize()
    if inputs["date"] != str(today.date()):
        raise ValueError("Capture day changed during run")
    keys = ("curve", "fund_close")
    for key in keys:
        gap = (today - pd.Timestamp(snapshot[key])).days
        if gap > 7 or gap < int(key == "curve"):
            raise ValueError("Stale or future data")
    if records:
        last = records[-1]
        if last["version"] != version():
            raise ValueError("Changed forecast model requires a separate ledger")
        if any(snapshot[k] < last[k] for k in keys) or recorded <= pd.Timestamp(
            last["recorded"]
        ):
            raise ValueError("Forecast chronology regressed")
        if all(snapshot[k] == last[k] for k in keys):
            return False
    entry = snapshot | {
        "recorded": recorded.isoformat(),
        "git": git_commit(),
        "version": version(),
        "inputs": digest(inputs),
        "previous": records[-1]["sha256"] if records else None,
    }
    entry["sha256"] = digest(entry)
    with path.open("a") as stream:
        stream.write(json.dumps(entry, sort_keys=True, allow_nan=False) + "\n")
    return True


def prospective(records, market):
    """Score only saved predictions. No retroactive forecasts or overlapping accounts."""
    seen = {"curve": set(), "fund_close": set()}
    rows = []
    dates = market.curves.dates
    for entry in records:
        issue = (
            pd.Timestamp(entry["recorded"])
            .tz_convert("UTC")
            .tz_localize(None)
            .normalize()
        )
        origin, close = pd.Timestamp(entry["curve"]), pd.Timestamp(entry["fund_close"])
        point = entry["rate"]

        def add(key, date, maturity, pred, actual, benchmark, issue=issue, entry=entry):
            if maturity <= issue:
                raise ValueError("Outcome known before forecast")
            rows.append(
                {
                    "target": key,
                    "origin": date.date(),
                    "recorded": entry["recorded"],
                    "maturity": maturity.date(),
                    "model_mse": float(np.mean(np.square(pred - actual))),
                    "benchmark_mse": float(np.mean(np.square(benchmark - actual))),
                }
            )

        if origin not in seen["curve"]:
            seen["curve"].add(origin)
            target = pd.Timestamp(entry["bank_target"])
            if market.bank.index.max() >= target:
                outcome = 100 * market.bank.asof(target) - point["bank_bp"]
                add("bank", origin, target, point["bank_change"], outcome, 0)
                add(
                    "bank_vs_ois",
                    origin,
                    target,
                    point["bank_change"],
                    outcome,
                    point["ois_change"],
                )
            end = dates.get_loc(origin) + HORIZON
            if end < len(dates):
                future = market.curves.forward(
                    end, origin + pd.Timedelta(days=91), origin + pd.Timedelta(days=182)
                )
                add(
                    "sonia",
                    origin,
                    dates[end],
                    point["sonia_fall"],
                    point["forward_bp"] - 100 * future,
                    0,
                )
        if close in seen["fund_close"]:
            continue
        seen["fund_close"].add(close)
        # Never give a late capture a fill before its recorded timestamp.
        fill = market.returns.index.searchsorted(issue, side="right")
        window = market.returns.iloc[fill + 1 : fill + 1 + HORIZON]
        if len(window) == HORIZON:
            actual = (1 + window).prod() - (1 + market.cash.loc[window.index]).prod()
            risk = np.sqrt(252 * (window**2).mean())

            def vector(name, entry=entry):
                return np.array([entry["funds"][name][asset] for asset in ASSETS])

            add(
                "risk",
                close,
                window.index[-1],
                vector("risk"),
                risk.to_numpy(),
                vector("trailing"),
            )
            add(
                "risk_vs_ewma",
                close,
                window.index[-1],
                vector("risk"),
                risk.to_numpy(),
                vector("ewma"),
            )
            add(
                "excess",
                close,
                window.index[-1],
                vector("excess"),
                actual.to_numpy(),
                0,
            )
    return pd.DataFrame(
        rows,
        columns=[
            "target",
            "origin",
            "recorded",
            "maturity",
            "model_mse",
            "benchmark_mse",
        ],
    )


def paper_accounts(records, market):
    """Trade only stored forecasts, after capture. Hold 21 sessions or wait in cash."""
    idx = market.returns.index
    trades = {}
    due = 0
    used = set()
    for record in records:
        if record["fund_close"] in used:
            continue
        used.add(record["fund_close"])
        capture = (
            pd.Timestamp(record["recorded"])
            .tz_convert("UTC")
            .tz_localize(None)
            .normalize()
        )
        fill = idx.searchsorted(capture, side="right")
        if fill < due or fill >= len(idx):
            continue
        trades[fill] = record["paper_weights"]
        due = fill + HORIZON
    if not trades:
        return pd.DataFrame(columns=["date", "cash"])
    dates = idx[min(trades) :]
    cash = market.cash.loc[dates].copy()
    cash.iloc[0] = 0  # capital is first funded at the fill close
    accounts = pd.DataFrame({"cash": 100_000 * (1 + cash).cumprod()})
    for book, names in BOOKS.items():
        orders = {}
        for i, prediction in trades.items():
            orders[idx[i]] = np.array([prediction[book][name] for name in names])
            if i + HORIZON < len(idx):
                orders[idx[i + HORIZON]] = np.zeros(len(names))
        for bp in (10, 20):
            path = simulate(
                market.returns.loc[dates, list(names)], cash, orders, bp / 10000
            )
            accounts[f"{book}_{bp}"] = path.wealth
    return accounts.rename_axis("date").reset_index()


def record():
    now = pd.Timestamp.now(tz="UTC")
    if now.weekday() < 5 and now.hour < 18:
        raise ValueError("Capture after 18:00 UTC on trading days")
    folder = RAW / str(now.date())
    fetch(folder)
    inputs = manifest(folder)
    if folder.name == DAY and inputs != json.loads(FROZEN.read_text()):
        raise ValueError("Changed frozen input files")
    market = load(folder, inputs)
    forecasts = rates(market.curves, market.bank)
    snapshot = latest(market, forecasts, fund_models(market, forecasts))
    added = log(snapshot, inputs, pd.Timestamp.now(tz="UTC"))
    records = read_ledger()
    save(paper_accounts(records, market), OUT / "monitor/paper.csv")
    scored = prospective(records, market)
    save(scored, OUT / "monitor/matured.csv")
    status = []
    for target in ("bank", "bank_vs_ois", "sonia", "risk", "risk_vs_ewma", "excess"):
        sample = scored[scored.target == target]
        base = sample.benchmark_mse.mean()
        skill = 1 - sample.model_mse.mean() / base if base > 0 else np.nan
        status.append(
            {"target": target, "matured": len(sample), "skill": skill, "minimum": 252}
        )
    save(pd.DataFrame(status), OUT / "monitor/accuracy.csv")
    print(f"Recorded: {added}. Records: {len(records)}. Matured scores: {len(scored)}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["replay", "record", "verify"])
    action = parser.parse_args().action
    if action == "replay":
        replay()
    elif action == "record":
        record()
    else:
        records = read_ledger()
        if not records or records[-1]["version"] != version():
            raise ValueError("Missing ledger or changed model")
        print(f"Verified {len(records)} sterling records and model version")


if __name__ == "__main__":
    main()
