"""Secondary, fixed-window challenge on individual ICE SO3 daily bars."""

import argparse
import hashlib
from io import BytesIO
from pathlib import Path

import numpy as np
import pandas as pd

from policy_gap.daily_futures import (
    FEE,
    RULES,
    TICK,
    account,
    daily_panel,
    historical_challenge,
    positions,
    select,
)
from policy_gap.regimes import evaluate, features, policy_change, signals_for
from policy_gap.strengthening import ROOT
from policy_gap.strengthening_market import audited_bars, third_wednesday

FIRST, LAST = "2018-06-04", "2024-11-26"


def read_archive(directory):
    frames, manifest = [], []
    for path in sorted(directory.rglob("*.csv")):
        raw = path.read_bytes()
        frame = pd.read_csv(BytesIO(raw), dtype=str)
        if "contract_month" not in frame and "contractName" in frame:
            codes = frame.contractName.str.extract(r"^SO3(\d{4})([HMUZ])$")
            frame["contract_month"] = codes[0] + codes[1].map(
                {"H": "03", "M": "06", "U": "09", "Z": "12"}
            )
        if "close" not in frame and "lastPrice" in frame:
            frame["close"] = frame.lastPrice
        required = ["contract_month", "date", "open", "high", "low", "close", "volume"]
        if missing := set(required) - set(frame):
            raise ValueError(f"{path.name} missing {sorted(missing)}")
        if not frame.contract_month.str.fullmatch(
            r"\d{4}(03|06|09|12)", na=False
        ).all():
            raise ValueError("Expected quarterly SO3 accrual months")
        frame["date"] = pd.to_datetime(
            frame.date.str.replace("-", "", regex=False),
            format="%Y%m%d",
            errors="raise",
        ).dt.strftime("%Y-%m-%d")
        frames.append(frame[required])
        manifest.append(
            {
                "file": str(path.relative_to(directory)),
                "rows": len(frame),
                "sha256": hashlib.sha256(raw).hexdigest(),
            }
        )
    if not frames:
        raise ValueError("No individual SO3 CSV files")
    data = pd.concat(frames, ignore_index=True).rename(columns={"date": "time"})
    if (
        data.empty
        or data.time.isna().any()
        or data.duplicated(["contract_month", "time"]).any()
    ):
        raise ValueError("Empty, undated or duplicate contract sessions")
    bars = pd.concat(
        [
            audited_bars(group.to_dict("list"), int(month))
            for month, group in data.groupby("contract_month")
        ],
        ignore_index=True,
    )
    registry = pd.DataFrame({"contract_month": sorted(data.contract_month.unique())})
    registry["contract_id"] = registry.contract_month.astype(int)
    registry["family"] = "sonia_3m"
    return bars, registry, pd.DataFrame(manifest)


def archive_panel(bars, registry, sessions, bank, *, first=FIRST, last=LAST):
    dates = sessions[(sessions >= first) & (sessions <= last)]
    if (
        len(dates) < 63
        or dates[0] != pd.Timestamp(first)
        or dates[-1] != pd.Timestamp(last)
    ):
        raise ValueError("Incomplete session calendar")
    quarters = pd.period_range(dates[61], dates[-2], freq="Q")
    months = [q.end_time.strftime("%Y%m") for q in [*quarters, quarters[-1] + 1]]
    starts = pd.DatetimeIndex([third_wednesday(m) for m in months])
    required = set(np.array(months)[starts.searchsorted(dates[61:-1], side="right")])
    if missing := required - set(registry.contract_month):
        raise ValueError(f"Missing quarterly contracts {sorted(missing)}")
    panel = daily_panel(bars, registry, sessions, bank, first=first, last=last)
    if not np.isfinite(panel[list(RULES)]).all().all():
        raise ValueError("Incomplete signals or undefined volatility in archive")
    return panel


def replay(panel, curves, bank):
    rates = bank.set_index(
        pd.to_datetime(bank.DATE, format="%d %b %Y")
    ).IUDBEDR.sort_index()
    earlier = historical_challenge(curves, bank)
    history = earlier[earlier.strategy == "anchor"].set_index("entry")
    train = features(history.gap_bp.to_numpy(), policy_change(rates, history.signal))
    daily, targets = signals_for(
        panel.assign(gap_bp=panel.anchor * 10), rates, history, train
    )
    if not daily.index.equals(panel.index):
        raise ValueError("Incomplete training history")
    base = positions(panel[list(RULES)])
    _, committee, audit = select(panel, base)
    book = base.assign(
        committee=committee, always_long=1, always_short=-1, cash=0
    ).join(targets)
    gross, units = account(panel, book)
    net = gross - units * (TICK + FEE) / 2
    summary, detail = evaluate(
        "archive_2018_2024", daily, net, net - units * TICK / 2, book
    )
    states = pd.DataFrame(detail)
    states["passes_regime"] = states.active.ge(20) & states.double_gbp.gt(0)
    return {
        "scores": pd.DataFrame(summary),
        "regimes": states,
        "committee": audit,
        "panel": daily.reset_index(),
        "positions": book.reset_index(),
        "net": net.reset_index(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    bars, registry, manifest = read_archive(args.directory)
    curves = pd.read_parquet(ROOT / "data/metadata/ois.parquet")
    sessions = pd.DatetimeIndex(curves.date.unique()).sort_values()
    bank = pd.read_csv(ROOT / "data/raw/bank_rate.csv")
    panel = archive_panel(bars, registry, sessions, bank)
    results = replay(panel, curves, bank)
    destination = ROOT / "outputs/archive_replay"
    destination.mkdir(parents=True, exist_ok=True)
    for name, frame in dict(
        results, manifest=manifest, exceptions=bars[~bars.eligible_bar]
    ).items():
        frame.to_csv(destination / f"{name}.csv", index=False)
    print(results["scores"].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
