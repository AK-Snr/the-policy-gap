"""Policy rates, short market rates and decision dates for eight central banks."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from policy_gap.forecast_log import (
    BANK_RATE,
    CURVE_FILES,
    ROOT,
    parse_curves,
    read_bank_rate,
)
from policy_gap.term_models import Curves

RAW = ROOT / "data/raw/decisions"
STERLING = ROOT / "data/raw/sterling/2026-12-20"
LIVE = RAW / "live"
CALENDAR = ROOT / "research/strengthening/decision_calendar.csv"
DIGESTS = ROOT / "research/strengthening/decision_inputs.json"
UNSEEN = ["US", "EA", "CA", "AU", "SE", "NO", "CZ"]
BANKS = [*UNSEEN, "UK"]
# Calendar days from the announcement until the new rate applies.
EFFECTIVE = {"US": 1, "EA": 6, "CA": 1, "AU": 1, "SE": 7, "NO": 1, "CZ": 1, "UK": 0}
# The ECB's main rate was the refinancing rate until the deposit rate went negative.
ECB_SWITCH = pd.Timestamp("2014-06-01")


ECB = "https://data-api.ecb.europa.eu/service/data/FM/D.U2.EUR.4F.KR."
BUNDESBANK = "https://api.statistiken.bundesbank.de/rest/data/BBIG1/D.D0.EUR.MMKT."
RIKSBANK = "https://api.riksbank.se/swea/v1/Observations/"
CNB = "https://www.cnb.cz/en/"


OWNERS = {
    "effr": "US",
    "ust_": "US",
    "ecb_": "EA",
    "bbk_": "EA",
    "boc_": "CA",
    "rba_": "AU",
    "rb_": "SE",
    "no_": "NO",
    "nb_": "NO",
    "cnb_": "CZ",
}


def bank_of(name: str) -> str:
    return next((b for start, b in OWNERS.items() if name.startswith(start)), "UK")


def live_sources(today: pd.Timestamp) -> dict[str, str]:
    """Files that change from day to day. Years before 2026 come from the saved copy."""
    day = today.date().isoformat()
    span = f"1999-01-01/{day}"
    yearly = {}
    for year in range(2026, today.year + 1):
        yearly[f"ust_{year}.csv"] = (
            "https://home.treasury.gov/resource-center/data-chart-center/"
            f"interest-rates/daily-treasury-rates.csv/{year}/all?type="
            f"daily_treasury_yield_curve&field_tdr_date_value={year}&page&_format=csv"
        )
        yearly[f"cnb_{year}.txt"] = (
            f"{CNB}financial-markets/money-market/pribor/fixing-of-interest-rates-"
            f"on-interbank-deposits-pribor/year.txt?year={year}"
        )
    return yearly | {
        "effr.json": "https://markets.newyorkfed.org/api/rates/unsecured/effr/"
        f"search.json?startDate=2000-07-03&endDate={day}&type=rate",
        "ecb_mrr.csv": ECB + "MRR_FR.LEV?format=csvdata",
        "ecb_dfr.csv": ECB + "DFR.LEV?format=csvdata",
        "bbk_e1m.csv": BUNDESBANK + "EURIBOR.M01.BID._Z?format=csv&lang=en",
        "bbk_e3m.csv": BUNDESBANK + "EURIBOR.M03.BID._Z?format=csv&lang=en",
        "boc_hist.csv": "https://www.bankofcanada.ca/valet/observations/"
        "V80691342,V80691344,V80691345,V39079,V39078/csv?start_date=1995-01-01",
        "rba_f1.csv": "https://www.rba.gov.au/statistics/tables/csv/f1-data.csv",
        "rb_pol.json": f"{RIKSBANK}SECBREPOEFF/{span}",
        "rb_1m.json": f"{RIKSBANK}SETB1MBENCHC/{span}",
        "rb_3m.json": f"{RIKSBANK}SETB3MBENCH/{span}",
        "no_3m.json": f"{RIKSBANK}EUDP3MNOK/{span}",
        "nb_pol.csv": "https://data.norges-bank.no/api/data/IR/B.KPRA.SD.R"
        "?format=csv&startPeriod=1995-01-01",
        "cnb_repo.txt": f"{CNB}faq/.galleries/development_of_the_cnb_2w_repo_rate.txt",
        **CURVE_FILES,
        "bank_rate.csv": BANK_RATE.format(to=today.strftime("%d/%b/%Y")),
    }


def download(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "research-client/1.0"})
    for wait in (20, 60, None):
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            # Slow down when a site asks for it. Any other refusal is final.
            if error.code != 429 or wait is None:
                raise
            time.sleep(wait)
    raise AssertionError


def fetch(today: pd.Timestamp, live=LIVE) -> set[str]:
    """Download what is still missing for today. Returns the files that failed."""
    folder = live / today.date().isoformat()
    folder.mkdir(parents=True, exist_ok=True)
    failed = set()

    def get(item):
        name, url = item
        if (folder / name).exists():
            return
        try:
            (folder / name).write_bytes(download(url))
        except OSError as error:
            # A new year's file may not exist until its first business day.
            if today.month == 1 and str(today.year) in name:
                return
            print(f"{name}: {error}")
            failed.add(name)

    with ThreadPoolExecutor(6) as pool:
        list(pool.map(get, live_sources(today).items()))
    return failed


def assemble(today: pd.Timestamp, live=LIVE):
    """One folder with today's files, else the newest earlier copy of each."""
    view = live / "view"
    shutil.rmtree(view, ignore_errors=True)
    view.mkdir(parents=True)
    day = today.date().isoformat()
    days = sorted((p for p in live.glob("20*") if p.name <= day), reverse=True)
    for folder in [*days, RAW, STERLING]:
        for path in folder.iterdir():
            if path.is_file() and not (view / path.name).exists():
                os.link(path, view / path.name)
    return view


def prune(today: pd.Timestamp, keep: set[str], live=LIVE) -> None:
    """Delete downloads over 30 days old, except for days that count."""
    oldest = (today - pd.Timedelta(days=30)).date().isoformat()
    for folder in live.glob("20[0-9][0-9]-[0-9][0-9]-[0-9][0-9]"):
        if folder.name < oldest and folder.name not in keep:
            shutil.rmtree(folder)


def live_rates(today: pd.Timestamp, live=LIVE) -> tuple:
    """Rates by bank, the folder they came from and the files that are not today's."""
    failed = fetch(today, live)
    view = assemble(today, live)
    out = {}
    for bank, reader in READERS.items():
        try:
            out[bank] = daily_table(*reader(view))
        except Exception as error:  # noqa: BLE001
            # The site answered with something else. Use the last good copy instead.
            print(f"{bank}: unreadable download ({type(error).__name__})")
            for name in live_sources(today):
                if bank_of(name) == bank:
                    (live / today.date().isoformat() / name).unlink(missing_ok=True)
                    failed.add(name)
            view = assemble(today, live)
            out[bank] = daily_table(*reader(view))
    return out, view, failed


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


READERS = {
    "US": united_states,
    "EA": euro_area,
    "CA": canada,
    "AU": australia,
    "SE": sweden,
    "NO": norway,
    "CZ": czechia,
    "UK": united_kingdom,
}


def daily_table(policy, one, three) -> pd.DataFrame:
    """Every day's effective policy rate and 1 and 3-month rates."""
    last = max(policy.index[-1], one.index[-1], three.index[-1])
    days = pd.date_range(max(policy.index[0], pd.Timestamp("1999-01-04")), last)
    return pd.DataFrame(
        {"policy": policy.reindex(days).ffill(), "one": one, "three": three},
        index=days,
    )


def load_rates() -> dict[str, pd.DataFrame]:
    """The saved history used for development and the test."""
    return {
        bank: daily_table(*reader(STERLING if bank == "UK" else RAW))
        for bank, reader in READERS.items()
    }


def load_calendar() -> pd.DataFrame:
    table = pd.read_csv(CALENDAR, parse_dates=["date"])
    return table.sort_values(["date", "bank"], ignore_index=True)


def complete_calendar(calendar, rates, today: pd.Timestamp) -> pd.DataFrame:
    """Fill in decisions made since the calendar was written from official rates.

    A decision stays empty until its new rate has had time to appear in the data.
    """
    out = calendar.copy()
    for i, row in out[out.change_bp.isna() & (out.date < today)].iterrows():
        policy = rates[row.bank].policy
        applies = row.date + pd.Timedelta(days=EFFECTIVE[row.bank])
        own = out[(out.bank == row.bank) & (out.date < row.date)]
        if applies > policy.index[-1] or applies >= today or own.change_bp.isna().any():
            continue
        before = policy.asof(row.date - pd.Timedelta(days=1))
        out.loc[i, "change_bp"] = round(100 * (policy.asof(applies) - before), 1)
    return out
