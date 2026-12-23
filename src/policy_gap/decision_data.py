"""Policy rates, short market rates and decision dates for eight central banks."""

from __future__ import annotations

import hashlib
import json

import numpy as np
import pandas as pd

from policy_gap.forecast_log import CURVE_FILES, ROOT, parse_curves, read_bank_rate
from policy_gap.term_models import Curves

RAW = ROOT / "data/raw/decisions"
STERLING = ROOT / "data/raw/sterling/2026-12-20"
CALENDAR = ROOT / "research/strengthening/decision_calendar.csv"
DIGESTS = ROOT / "research/strengthening/decision_inputs.json"
UNSEEN = ["US", "EA", "CA", "AU", "SE", "NO", "CZ"]
BANKS = [*UNSEEN, "UK"]
# Calendar days from the announcement until the new rate applies.
EFFECTIVE = {"US": 1, "EA": 6, "CA": 1, "AU": 1, "SE": 7, "NO": 1, "CZ": 1, "UK": 0}
# The ECB's main rate was the refinancing rate until the deposit rate went negative.
ECB_SWITCH = pd.Timestamp("2014-06-01")


def input_files() -> list[str]:
    return sorted(
        str(p.relative_to(ROOT))
        for folder in (RAW, STERLING)
        for p in folder.iterdir()
        if p.is_file()
    )


def verify() -> None:
    for name, digest in json.loads(DIGESTS.read_text()).items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Checksum mismatch for {name}")


def _clean(values, dates, date_format=None) -> pd.Series:
    out = pd.Series(
        pd.to_numeric(pd.Series(np.asarray(values)), errors="coerce").to_numpy(),
        index=pd.to_datetime(np.asarray(dates), format=date_format),
    ).dropna()
    return out[~out.index.duplicated(keep="last")].sort_index()


def _swea(folder, name):
    rows = json.loads((folder / name).read_text())
    return _clean([r["value"] for r in rows], [r["date"] for r in rows])


def _euribor(folder, name):
    rows = pd.read_csv(folder / name, header=None, usecols=[0, 1], encoding="utf-8-sig")
    rows = rows[rows[0].astype(str).str.match(r"\d{4}-\d\d-\d\d$")]
    return _clean(rows[1], rows[0])


def _ecb(folder, name):
    rows = pd.read_csv(folder / name)
    return _clean(rows.OBS_VALUE, rows.TIME_PERIOD)


def united_states(folder):
    rates = pd.DataFrame(json.loads((folder / "effr.json").read_text())["refRates"])
    top = rates.get("targetRateTo", rates.targetRateFrom).fillna(rates.targetRateFrom)
    policy = _clean((rates.targetRateFrom + top) / 2, rates.effectiveDate)
    bills = pd.concat(
        pd.read_csv(p) for p in sorted(folder.glob("ust_*.csv")) if p.stat().st_size
    )
    return policy, *(_clean(bills[c], bills.Date, "%m/%d/%Y") for c in ("1 Mo", "3 Mo"))


def euro_area(folder):
    # The main rate was a minimum bid rate from 2000 to 2008, kept as its own series.
    fixed, bid = _ecb(folder, "ecb_mrr.csv"), _ecb(folder, "ecb_mbr.csv")
    main = fixed.combine_first(bid)
    main, deposit = main[main.index < ECB_SWITCH], _ecb(folder, "ecb_dfr.csv")
    # Only changes and spreads are used, so the two rates are joined without a jump.
    main = main - main.iloc[-1] + deposit[:ECB_SWITCH].iloc[-1]
    policy = pd.concat([main, deposit[ECB_SWITCH:]])
    return policy, _euribor(folder, "bbk_e1m.csv"), _euribor(folder, "bbk_e3m.csv")


def canada(folder):
    text = (folder / "boc_hist.csv").read_text(encoding="utf-8-sig")
    head, body = text.split('"OBSERVATIONS"\n')
    del head
    lines = [line.replace('"', "").split(",") for line in body.strip().splitlines()]
    rows = pd.DataFrame(lines[1:], columns=lines[0])
    return tuple(
        _clean(rows[c], rows.date) for c in ("V39079", "V80691342", "V80691344")
    )


def australia(folder):
    old = pd.read_excel(folder / "rba_f1dhist.xls", sheet_name="Data", header=None)
    old = old[old[0].map(lambda d: hasattr(d, "year"))]
    new = pd.read_csv(
        folder / "rba_f1.csv", skiprows=1, encoding="utf-8-sig", low_memory=False
    )
    new = new[new.Title.astype(str).str.match(r"\d\d-[A-Z][a-z]{2}-\d{4}$")]
    names = ("Cash Rate Target", "EOD 1-month BABs/NCDs", "EOD 3-month BABs/NCDs")
    out = []
    for column, name in zip((1, 4, 5), names, strict=True):
        late = _clean(new[name], new.Title, "%d-%b-%Y")
        early = _clean(old[column], old[0])
        out.append(pd.concat([early[early.index < late.index[0]], late]))
    return tuple(out)


def sweden(folder):
    return tuple(_swea(folder, f"rb_{n}.json") for n in ("pol", "1m", "3m"))


def norway(folder):
    rows = pd.read_csv(folder / "nb_pol.csv", sep=";")
    three = _swea(folder, "no_3m.json")
    return _clean(rows.OBS_VALUE, rows.TIME_PERIOD), three, three


def czechia(folder):
    rows = [
        line.split("|")
        for p in sorted(folder.glob("cnb_[0-9]*.txt"))
        for line in p.read_text(encoding="utf-8-sig").splitlines()
    ]
    width = max(map(len, rows))
    table = pd.DataFrame([r for r in rows if len(r) == width and r[0][:2].isdigit()])
    # Columns are bid and offer pairs: 1 day, 1 week, 2 weeks, 1, 2, 3 months.
    one, three = (_clean(table[i], table[0], "%d %b %Y") for i in (8, 12))
    repo = pd.read_csv(folder / "cnb_repo.txt", sep="|", encoding="utf-8-sig")
    return _clean(repo.iloc[:, 1], repo.iloc[:, 0].astype(str), "%Y%m%d"), one, three


def united_kingdom(folder):
    curves = Curves(parse_curves([folder / name for name in CURVE_FILES]))
    z = np.vstack(
        [curves.zeros(i, [30 / 365, 91 / 365]) for i in range(len(curves.dates))]
    )
    bank = read_bank_rate(folder / "bank_rate.csv")
    return bank, *(pd.Series(z[:, i], index=curves.dates) for i in (0, 1))


def load_rates(folder=RAW, sterling=STERLING) -> dict[str, pd.DataFrame]:
    """Daily table per bank: effective policy rate and 1 and 3-month rates."""
    readers = {
        "US": united_states,
        "EA": euro_area,
        "CA": canada,
        "AU": australia,
        "SE": sweden,
        "NO": norway,
        "CZ": czechia,
    }
    raw = {b: f(folder) for b, f in readers.items()}
    raw["UK"] = united_kingdom(sterling)
    out = {}
    for bank, (policy, one, three) in raw.items():
        last = max(policy.index[-1], one.index[-1], three.index[-1])
        days = pd.date_range(max(policy.index[0], pd.Timestamp("1999-01-04")), last)
        out[bank] = pd.DataFrame(
            {"policy": policy.reindex(days).ffill(), "one": one, "three": three},
            index=days,
        )
    return out


def load_calendar() -> pd.DataFrame:
    table = pd.read_csv(CALENDAR, parse_dates=["date"])
    return table.sort_values(["date", "bank"], ignore_index=True)
