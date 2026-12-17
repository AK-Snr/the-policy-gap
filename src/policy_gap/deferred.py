"""Reproducible deferred SONIA screen. See DEFERRED_PROTOCOL.md."""

from hashlib import sha256
from io import BytesIO

import numpy as np
import pandas as pd
import requests

from policy_gap.daily_futures import FEE, SPLIT, TICK, account
from policy_gap.regimes import STATES, evaluate, policy_change
from policy_gap.strengthening import RAW, ROOT, source_manifest
from policy_gap.strengthening_market import broker_evidence, third_wednesday

REV = "bbf5cf823e16be1cca27493a94099eb8cf33f6e7"
URL = f"https://raw.githubusercontent.com/pst-group/pysystemtrade/{REV}/data/futures/multiple_prices_csv/SONIA3.csv"
DIGEST = "c4071feabc087b881851a720670d4ce4f47c55770b3a36f39323ba44e4a4ef0d"


def fetch(path):
    if path.exists():
        raw = path.read_bytes()
    else:
        response = requests.get(URL, timeout=45)
        response.raise_for_status()
        raw = response.content
    if sha256(raw).hexdigest() != DIGEST:
        raise ValueError("SONIA3 archive checksum mismatch")
    if not path.exists():
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(raw)
    return pd.read_csv(BytesIO(raw), parse_dates=["DATETIME"]).set_index("DATETIME")


def public_marks(data):
    if not data.index.is_unique or not data.index.is_monotonic_increasing:
        raise ValueError("Duplicate or unordered observations")
    data = data[data.index.second == 0]
    valid = data.dropna(subset=["PRICE"])
    last = valid.groupby(valid.index.normalize()).tail(1)
    if len(last) != data.index.normalize().nunique():
        raise ValueError("Missing full day of central marks")
    ids = last.PRICE_CONTRACT // 100
    near = last.CARRY_CONTRACT // 100
    months = lambda s: (s // 100) * 12 + s % 100
    if (
        not (months(ids) - months(near)).eq(3).all()
        or not (ids % 100).isin([3, 6, 9, 12]).all()
    ):
        raise ValueError("Invalid adjacent quarter")
    rows = []
    prior = None
    for stamp, row in last.iterrows():
        cid = int(ids.loc[stamp])
        exit_time = stamp
        old = row.PRICE
        if prior is not None and cid != prior:
            day = data.loc[stamp.normalize() : stamp]
            observed = pd.concat(
                [
                    day.loc[day[k + "_CONTRACT"] == prior * 100, k].dropna()
                    for k in ("PRICE", "CARRY", "FORWARD")
                ]
            ).sort_index()
            if observed.empty:
                raise ValueError(f"Missing exit for {prior} on {stamp}")
            old = observed.iloc[-1]
            exit_time = observed.index[-1]
        rows.append(
            (stamp.normalize(), cid, row.PRICE, row.CARRY, old, stamp, exit_time)
        )
        prior = cid
    return pd.DataFrame(
        rows,
        columns=["date", "contract_id", "price", "near", "old", "stamp", "exit_time"],
    ).set_index("date")


def broker_marks(broker, sessions):
    registry = broker["broker_contract_registry"]
    curve = (
        registry[registry.family == "sonia_3m"].set_index("contract_id").contract_month
    )
    bars = broker["broker_historical_bars"]
    prices = (
        bars[bars.eligible_bar & bars.contract_id.isin(curve.index)]
        .pivot(index="session_date", columns="contract_id", values="close")
        .rename(columns=curve.astype(int).to_dict())
    )
    prices.index = pd.to_datetime(prices.index)
    dates = sessions[(sessions >= "2024-11-27") & (sessions <= "2026-09-15")]
    rows = []
    prior = None
    for date in dates:
        q = date.to_period("Q")
        if date >= third_wednesday(q.end_time.strftime("%Y%m")):
            q += 1
        near, cid = [int(t.end_time.strftime("%Y%m")) for t in (q, q + 1)]
        marks = prices.loc[date]
        rows.append((date, cid, marks[cid], marks[near], marks[prior or cid]))
        prior = cid
    return pd.DataFrame(
        rows, columns=["date", "contract_id", "price", "near", "old"]
    ).set_index("date")


def decisions(marks, rates):
    if (
        not marks.index.is_unique
        or not marks.index.is_monotonic_increasing
        or not np.isfinite(marks[["price", "old"]]).all().all()
    ):
        raise ValueError("Unusable holding marks")
    change = marks.old - marks.price.shift()
    trend = np.sign(sum(np.sign(change.rolling(n).sum().round(8)) for n in (5, 20, 60)))
    carry = np.sign(marks.near - marks.price).fillna(0)
    move = pd.Series(policy_change(rates, marks.index), index=marks.index)
    policy = -np.sign(move)
    total = trend + carry + policy
    votes = pd.DataFrame(
        {
            "consensus": np.sign(total).where(total.abs() >= 2, 0),
            "trend": trend,
            "carry": carry,
            "policy": policy,
            "long": 1,
            "short": -1,
            "cash": 0,
        },
        index=marks.index,
    )
    dates = marks.index.to_series()
    panel = pd.DataFrame(
        {
            "signal": dates.shift(),
            "exit": dates.shift(-1),
            "contract_id": marks.contract_id,
            "entry_mark": marks.price,
            "exit_mark": marks.old.shift(-1),
            "regime": np.select(
                [move.shift() < 0, move.shift() > 0],
                ["easing", "tightening"],
                default="flat",
            ),
        },
        index=marks.index,
    ).iloc[61:-1]
    return panel, votes.shift().loc[panel.index].astype(int)


def score(public, broker, rates):
    past, a = decisions(public, rates)
    recent, b = decisions(broker, rates)
    summaries, details, years = [], [], []
    for label, group, sides in [
        ("public", past, a),
        ("broker_2025", recent[recent.exit < SPLIT], b),
        ("broker_2026", recent[recent.index >= SPLIT], b),
    ]:
        book = sides.loc[group.index]
        gross, units = account(group, book)
        net = gross - units * (TICK + FEE) / 2
        summary, detail = evaluate(label, group, net, net - units * TICK / 2, book)
        stressed = net - units * TICK / 2
        for record in summary:
            name = record["strategy"]
            equity = net[name].cumsum()
            record.update(
                round_trips=units[name].sum() / 2,
                quadruple_gbp=(net[name] - 3 * units[name] * TICK / 2).sum(),
                double_ex_tightening_gbp=stressed.loc[
                    group.regime.ne("tightening"), name
                ].sum(),
                max_drawdown_gbp=(equity.cummax().clip(lower=0) - equity).max(),
            )
            for year, part in group.groupby(group.exit.dt.year):
                years.append(
                    {
                        "sample": label,
                        "strategy": name,
                        "exit_year": year,
                        "observations": len(part),
                        "active": book.loc[part.index, name].abs().sum(),
                        "net_gbp": net.loc[part.index, name].sum(),
                        "double_gbp": stressed.loc[part.index, name].sum(),
                    }
                )
        summaries.extend(summary)
        details.extend(detail)
    scores = pd.DataFrame(summaries)
    scores["two_family_p"] = (2 * scores.worst_adjusted_p).clip(upper=1)
    scores["passes_sample"] &= scores.two_family_p.lt(0.05)
    breakdown = pd.DataFrame(details)
    states = breakdown.groupby(["strategy", "regime"], as_index=False)[
        ["observations", "active", "net_gbp", "double_gbp"]
    ].sum()
    states["passes_regime"] = states.active.ge(20) & states.double_gbp.gt(0)
    passed = (
        scores.groupby("strategy").passes_sample.all()
        & states.groupby("strategy").passes_regime.all()
    )
    if set(states.regime) != set(STATES):
        raise ValueError("Incomplete regime report")
    scores["passes_all"] = scores.strategy.eq("consensus") & scores.strategy.map(passed)
    return {
        "annual": pd.DataFrame(years),
        "scores": scores,
        "breakdown": breakdown,
        "regimes": states,
    }


def run():
    source_manifest()
    public = public_marks(fetch(ROOT / "data/raw/deferred/SONIA3.csv"))
    sessions = pd.DatetimeIndex(
        pd.read_parquet(ROOT / "data/metadata/ois.parquet").date.unique()
    ).sort_values()
    broker = broker_marks(broker_evidence(RAW), sessions)
    bank = pd.read_csv(ROOT / "data/raw/bank_rate.csv")
    rates = bank.set_index(
        pd.to_datetime(bank.DATE, format="%d %b %Y")
    ).IUDBEDR.sort_index()
    results = score(public, broker, rates)
    print(
        len(public),
        "dates,",
        public.stamp.ne(public.exit_time).sum(),
        "asynchronous exits,",
        public.near.isna().sum(),
        "missing near",
    )
    destination = ROOT / "outputs/deferred"
    destination.mkdir(exist_ok=True, parents=True)
    for name, table in results.items():
        table.to_csv(destination / (name + ".csv"), index=False)
        print(table[table.strategy == "consensus"].round(4).to_string(index=False))


if __name__ == "__main__":
    run()
