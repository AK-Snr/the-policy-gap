"""One observation per scheduled Bank of England decision, at each defined lead."""

from __future__ import annotations

import argparse
import json
from datetime import datetime

import numpy as np
import pandas as pd
import requests
from scipy.optimize import minimize
from scipy.special import log_softmax, softmax

from policy_gap.forecast_log import (
    BANK_RATE,
    CURVE_FILES,
    ROOT,
    parse_curves,
    read_bank_rate,
    sha256,
)
from policy_gap.sterling import digest, save
from policy_gap.sterling_data import DAY, FROZEN, RAW
from policy_gap.term_models import Curves

DIR = ROOT / "research/strengthening"
OUT = ROOT / "outputs/mpc"
CALENDAR = ROOT / "outputs/completion/tables/official_calendar.csv"
MPC_INPUTS = DIR / "mpc_inputs.json"
STATES = ("cut", "hold", "rise")
LEADS = ("week", "early")
EMERGENCY = pd.to_datetime(["2020-03-11", "2020-03-19"])
DAY_STEP = pd.Timedelta(days=1)


def votes(path, bank):
    sheet = pd.read_excel(path, sheet_name="Bank Rate Decisions", header=None)
    decisions = sheet.loc[
        sheet[1].map(lambda item: isinstance(item, datetime))
    ].set_index(1)
    decisions.index = pd.DatetimeIndex(decisions.index)
    decisions = decisions.loc["2016":]
    values = decisions.loc[:, 3:].apply(pd.to_numeric, errors="coerce")
    final = decisions[2].astype(float)
    if (
        not final.index.is_unique
        or not final.index.is_monotonic_increasing
        or not values.count(axis=1).between(7, 9).all()
        or not np.allclose(final * 100, bank.loc[final.index])
    ):
        raise ValueError("Inconsistent MPC voting history")
    minority = np.sign(values.sub(final, axis=0)).mean(axis=1)
    return pd.DataFrame(
        {
            "dissent": minority,
            "decision": np.sign(bank.diff().loc[final.index]).astype(int),
        }
    )


def implied_change(curves, bank, sonia, curve, meeting, issue):
    """Overnight-equivalent change in bp inferred from the post-meeting days."""
    if not curve < issue < meeting:
        raise ValueError("Invalid forecast timeline")
    idx = curves.dates.get_loc(curve)
    # Free SONIA is published one working day after the first release (T+2).
    last = bank.index.searchsorted(issue, side="right") - 1
    # Issue can be the next business day beyond the last archived Bank Rate.
    if issue > bank.index[-1] and issue.weekday() < 5:
        last += 1
    available = bank.index[last - 2]
    fixing = sonia.loc[:available].tail(21)
    if len(fixing) != 21 or (available - fixing.index[-1]).days > 5:
        raise ValueError("Missing SONIA history")
    basis = (fixing - bank.loc[fixing.index]).median()
    days = (meeting - curve).days
    span = max(365 / 12, days + 21)
    z = curves.zeros(idx, [span / 365])[0]
    implied = 36500 * np.expm1(z / 36500)
    return 100 * (implied - bank.loc[curve] - basis) * span / (span - days)


def design(priced_bp, dissent, last_choice):
    step = np.clip(priced_bp / 25, -1, 1)
    base = 0.94 * np.array([max(-step, 0), 1 - abs(step), max(step, 0)]) + 0.02
    # Share parameters across tightening and easing by reversing the signed inputs.
    signed = np.array([-1.0, 0.0, 1.0])
    x = np.column_stack(
        [
            abs(signed),
            abs(signed) * abs(step),
            signed * step,
            signed * dissent * 2,
            signed * last_choice,
        ]
    )
    return base, x


def predict(history, base, design_matrix):
    if not history:
        return base.copy(), np.full(3, 1 / 3)
    old, x, target = map(np.asarray, zip(*history, strict=True))
    y = np.eye(3)[target]

    def objective(beta):
        log_p = log_softmax(np.log(old) + x @ beta, axis=1)
        gradient = np.einsum("ij,ijk->k", np.exp(log_p) - y, x) + 4 * beta
        return -(log_p * y).sum() + 2 * (beta @ beta), gradient

    fit = minimize(objective, np.zeros(x.shape[2]), jac=True, method="L-BFGS-B")
    if not fit.success:
        raise ValueError("MPC probability calibration failed")
    return softmax(np.log(base) + design_matrix @ fit.x), (1 + y.sum(axis=0)) / (
        3 + len(y)
    )


def scenario(curves, bank, sonia, table, history, curve, meeting, issue):
    prior = table.loc[:curve].iloc[-1]
    step = implied_change(curves, bank, sonia, curve, meeting, issue)
    base, x = design(step, prior.dissent, prior.decision)
    result, frequency = predict(history, base, x)
    row = {
        "issue": str(issue.date()),
        "curve": str(curve.date()),
        "priced_bp": step,
        "call": STATES[result.argmax()],
    }
    for label, p in (("model", result), ("ois", base), ("frequency", frequency)):
        row.update({f"{label}_{s}": float(q) for s, q in zip(STATES, p, strict=True)})
    return row, base, x


def backtest(curves, bank, sonia, table):
    regular = table.drop(index=EMERGENCY)
    output, training = [], {}
    for lead in LEADS:
        history = []
        for previous, target in zip(regular.index[:-1], regular.index[1:], strict=True):
            if target.year < 2017:
                continue
            if lead == "week":
                issue = target - 7 * DAY_STEP
                i = curves.dates.searchsorted(issue) - 1
            else:
                i = curves.dates.get_loc(previous)
                issue = curves.dates[i + 1]
            scheduled = target
            if target == pd.Timestamp("2022-09-22") and issue < pd.Timestamp(
                "2022-09-09"
            ):
                scheduled -= 7 * DAY_STEP
            row, base, x = scenario(
                curves, bank, sonia, table, history, curves.dates[i], scheduled, issue
            )
            choice = int(table.loc[target, "decision"]) + 1
            history.append((base, x, choice))
            if target.year >= 2019:
                output.append(
                    row
                    | {
                        "lead": lead,
                        "target": str(target.date()),
                        "actual": STATES[choice],
                    }
                )
        training[lead] = history
    return pd.DataFrame(output), training


def block_test(gain):
    values = np.asarray(gain)
    rng = np.random.default_rng(410)
    n = len(values)
    starts = rng.integers(n, size=(10000, (n + 3) // 4, 1))
    indices = ((starts + np.arange(4)) % n).reshape(10000, -1)[:, :n]
    sample = (values - values.mean())[indices].mean(axis=1)
    return min(1.0, 4 * (1 + np.count_nonzero(sample >= values.mean())) / 10001)


def scores(rows):
    stats, confusion = [], []
    for lead, part in rows.groupby("lead", sort=False):
        y = np.array([STATES.index(value) for value in part.actual])
        for rule in ("model", "ois", "frequency", "hold"):
            p = (
                part[[f"{rule}_{s}" for s in STATES]].to_numpy()
                if rule != "hold"
                else np.eye(3)[np.ones_like(y)]
            )
            calls = p.argmax(axis=1)
            losses = np.square(p - np.eye(3)[y]).sum(axis=1)
            if rule == "model":
                model_losses = losses
            item = {
                "lead": lead,
                "rule": rule,
                "meetings": len(y),
                "correct": int((calls == y).sum()),
                "accuracy": (calls == y).mean(),
                "moves": int((y != 1).sum()),
                "move_accuracy": (calls[y != 1] == y[y != 1]).mean(),
                "brier": losses.mean(),
                "log_loss": -np.log(p[np.arange(len(y)), y]).mean()
                if rule != "hold"
                else np.nan,
            }
            if rule in ("ois", "frequency"):
                item["adjusted_p"] = block_test(losses - model_losses)
                item["model_beats"] = bool(
                    losses.mean() > model_losses.mean() and item["adjusted_p"] < 0.05
                )
            stats.append(item)
            for i, name in enumerate(STATES):
                confusion.append(
                    {
                        "lead": lead,
                        "rule": rule,
                        "actual": name,
                        **dict(
                            zip(
                                STATES,
                                np.bincount(calls[y == i], minlength=3),
                                strict=True,
                            )
                        ),
                    }
                )
    return pd.DataFrame(stats), pd.DataFrame(confusion)


def inputs(folder):
    spec = json.loads(MPC_INPUTS.read_text())
    if (
        sha256(CALENDAR.read_bytes()) != spec["calendar"]
        or sha256(FROZEN.read_bytes()) != spec["sterling_inputs"]
    ):
        raise ValueError("Calendar or rate manifest changed")
    names = ["sonia.csv", "mpc.xlsx", "bank_rate.csv", *CURVE_FILES]
    hashes = {name: sha256((folder / name).read_bytes()) for name in names}
    expected = spec | json.loads(FROZEN.read_text())["files"]
    if folder.name == DAY and any(
        hashes[name] != expected[name]["sha256"] for name in names
    ):
        raise ValueError("MPC input changed")
    curves = Curves(parse_curves([folder / name for name in CURVE_FILES]))
    bank = read_bank_rate(folder / "bank_rate.csv")
    series = pd.read_csv(folder / "sonia.csv")
    sonia = series.set_index(
        pd.to_datetime(series.DATE, format="%d %b %Y")
    ).IUDSOIA.sort_index()
    if not sonia.index.is_unique or not np.isfinite(sonia).all():
        raise ValueError("Invalid fixings")
    return (curves, bank, sonia, votes(folder / "mpc.xlsx", bank)), hashes


def update(folder):
    spec = json.loads(MPC_INPUTS.read_text())
    day = pd.Timestamp(folder.name)
    for name in ("mpc.xlsx", "sonia.csv"):
        path = folder / name
        if path.exists():
            continue
        url = (
            spec[name]["source"]
            if name == "mpc.xlsx"
            else BANK_RATE.format(to=day.strftime("%d/%b/%Y")).replace(
                "IUDBEDR", "IUDSOIA"
            )
        )
        response = requests.get(
            url, headers={"User-Agent": "Mozilla/5.0 (PolicyGap research)"}, timeout=60
        )
        response.raise_for_status()
        if not response.content.startswith(b"PK" if name == "mpc.xlsx" else b"DATE,"):
            raise ValueError("Unexpected Bank of England response")
        path.write_bytes(response.content)


def meeting_ledger(path=DIR / "mpc_ledger.jsonl"):
    entries = (
        [json.loads(line) for line in path.read_text().splitlines()]
        if path.exists()
        else []
    )
    prev = None
    for item in entries:
        checksum = item.pop("sha256")
        if item["previous"] != prev or checksum != digest(item):
            raise ValueError("Damaged MPC ledger")
        item["sha256"] = checksum
        prev = checksum
    return entries


def matured_meetings(entries, table):
    """Retain all monitor calls. Only the exact one-week capture is a primary call."""
    rows = []
    for item in entries:
        target = pd.Timestamp(item["target"])
        issue = (
            pd.Timestamp(item["recorded"])
            .tz_convert("UTC")
            .tz_localize(None)
            .normalize()
        )
        if issue >= target or str(issue.date()) != item["issue"]:
            raise ValueError("Invalid timestamp for MPC call")
        if target not in table.index:
            continue
        actual = int(table.loc[target, "decision"]) + 1
        row = {
            "target": item["target"],
            "issued": item["issue"],
            "actual": STATES[actual],
            "call": item["call"],
            "correct": item["call"] == STATES[actual],
            "one_week": (target - issue).days == 7 and not item["monitor_only"],
        }
        for rule in ("model", "ois", "frequency"):
            prob = np.array([item[f"{rule}_{name}"] for name in STATES])
            row[rule + "_brier"] = np.square(prob - np.eye(3)[actual]).sum()
        rows.append(row)
    return pd.DataFrame(
        rows,
        columns=[
            "target",
            "issued",
            "actual",
            "call",
            "correct",
            "one_week",
            "model_brier",
            "ois_brier",
            "frequency_brier",
        ],
    )


def monitor(folder):
    update(folder)
    data, hashes = inputs(folder)
    curves, _bank, _sonia, table = data
    now = pd.Timestamp.now(tz="UTC")
    issue = now.tz_localize(None).normalize()
    if issue.weekday() < 5 and now.hour < 18:
        raise ValueError("Record after 18:00 UTC")
    calendar = pd.DatetimeIndex(pd.read_csv(CALENDAR).date)
    if (
        calendar[calendar <= issue].difference(table.index).size
        or not (calendar > issue).any()
    ):
        raise ValueError("Update meeting records or official calendar")
    target = calendar[calendar > issue][0]
    curve = curves.dates[curves.dates < issue][-1]
    if curve < table.index[-1] or (issue - curve).days > 7:
        raise ValueError("Wait for a post-decision curve")
    _, training = backtest(*data)
    lead = "week" if (target - issue).days <= 7 else "early"
    row, _, _ = scenario(*data, training[lead], curve, target, issue)
    record = row | {
        "target": str(target.date()),
        "calibration": lead,
        "recorded": now.isoformat(),
        "inputs": hashes,
        "monitor_only": (target - issue).days != 7,
    }
    path = DIR / "mpc_ledger.jsonl"
    entries = meeting_ledger(path)
    prev = entries[-1]["sha256"] if entries else None
    save(matured_meetings(entries, table), OUT / "monitor/matured.csv")
    if entries and (
        issue <= pd.Timestamp(entries[-1]["issue"])
        or (record["curve"] <= entries[-1]["curve"] and record["monitor_only"])
    ):
        print("No newer MPC origin")
        return
    record["previous"] = prev
    record["sha256"] = digest(record)
    with path.open("a") as stream:
        stream.write(json.dumps(record, sort_keys=True, allow_nan=False) + "\n")
    print(f"Recorded {record['target']} estimate at {now.isoformat()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["replay", "record"])
    if parser.parse_args().action == "record":
        monitor(RAW / str(pd.Timestamp.now(tz="UTC").date()))
        return
    data, _ = inputs(RAW / DAY)
    rows, _ = backtest(*data)
    if not rows.groupby("lead").size().eq(64).all():
        raise ValueError("Unexpected number of scheduled meetings")
    stats, confusion = scores(rows)
    for name, frame in (
        ("meetings", rows),
        ("scores", stats),
        ("confusion", confusion),
    ):
        save(frame, OUT / f"{name}.csv")
    print(stats.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
