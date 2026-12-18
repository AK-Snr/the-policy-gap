"""Score the frozen carry and trend study on later IBKR prices.

See CARRY_TREND_EXTENSION.md. Contract histories were copied from the
Interactive Brokers connector into data/raw/carry_trend_ibkr, one JSON file per
contract, and are verified against research/strengthening/carry_trend_ibkr_inputs.json.
"""

from __future__ import annotations

import hashlib
import json
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from policy_gap import carry_trend as ct

RAW = ct.ROOT / "data/raw/carry_trend_ibkr"
DIGESTS = ct.ROOT / "research/strengthening/carry_trend_ibkr_inputs.json"
OUT = ct.ROOT / "outputs/carry_trend_ibkr"
SEGMENT_START = pd.Timestamp("2025-01-02")
SCORE_START = pd.Timestamp("2025-04-01")
# Amendment 1: daily history before 18 December 2025 is unavailable for these.
LATE_MARKETS = ("SHATZ", "BOBL", "BUND", "BUXL", "OAT", "BTP", "GILT", "JGB")
LATE_MARKETS += ("EURIBOR", "SONIA3")
LATE_START = pd.Timestamp("2026-01-02")
LATE_SCORE_START = pd.Timestamp("2026-04-01")
PRIMARY_MARKETS = tuple(m for m in ct.MARKETS if m not in LATE_MARKETS)


def segment_start(market: str) -> pd.Timestamp:
    return LATE_START if market in LATE_MARKETS else SEGMENT_START


END = pd.Timestamp("2026-12-16")
BACKTEST_SHARPE = 0.62
FX_URL = (
    "https://www.bankofengland.co.uk/boeapps/database/_iadb-fromshowcolumns.asp"
    "?csv.x=yes&Datefrom=01/Jan/2024&Dateto=17/Dec/2026"
    "&SeriesCodes=XUDLERS,XUDLUSS,XUDLJYS,XUDLCDS&CSVF=TN&UsingCodes=Y"
)
# pysystemtrade rollconfig.csv at the pinned commit: roll offset and carry
# offset in the HMUZ cycle, and the approximate expiry day of the month.
ROLLS = {
    "SHATZ": (-5, 1, 6),
    "BOBL": (-5, 1, 6),
    "BUND": (-5, 1, 6),
    "BUXL": (-5, 1, 6),
    "OAT": (-5, 1, 6),
    "BTP": (-5, 1, 6),
    "GILT": (-5, 1, 28),
    "JGB": (-20, 1, 15),
    "CAD10": (-20, 1, 20),
    "US2": (-25, 1, 19),
    "US5": (-25, 1, 19),
    "US10": (-25, 1, 19),
    "US20": (-25, 1, 19),
    "SOFR": (-1000, -1, 18),
    "EURIBOR": (-700, -1, 15),
    "SONIA3": (-1000, -1, 9),
}
# pysystemtrade sysbrokers/IB/config/ib_config_futures.csv at the pinned commit.
IB_SYMBOLS = {
    "SHATZ": ("GBS", "EUREX"),
    "BOBL": ("GBM", "EUREX"),
    "BUND": ("GBL", "EUREX"),
    "BUXL": ("GBX", "EUREX"),
    "OAT": ("OAT", "EUREX"),
    "BTP": ("BTP", "EUREX"),
    "GILT": ("R", "ICEEU"),
    "JGB": ("JGB", "OSE.JPN"),
    "CAD10": ("CGB", "CDE"),
    "US2": ("ZT", "CBOT"),
    "US5": ("ZF", "CBOT"),
    "US10": ("ZN", "CBOT"),
    "US20": ("ZB", "CBOT"),
    "SOFR": ("SOFR3", "CME"),
    "EURIBOR": ("EU3", "EUREX"),
    "SONIA3": ("SONIA.N", "ICEEU"),
}
ZONES = {
    "EUREX": "Europe/Berlin",
    "ICEEU": "Europe/London",
    "OSE.JPN": "Asia/Tokyo",
    "CDE": "America/Toronto",
    "CBOT": "America/Chicago",
    "CME": "America/Chicago",
}


# Roll schedule.


def quarters(first: int, last: int) -> list[int]:
    """HMUZ contract codes (YYYYMM00) from year first to year last."""
    return [(y * 100 + m) * 100 for y in range(first, last + 1) for m in (3, 6, 9, 12)]


def roll_dates(market: str, codes: list[int]) -> pd.DatetimeIndex:
    offset, _, day = ROLLS[market]
    expiry = pd.DatetimeIndex(
        [pd.Timestamp(c // 10000, c // 100 % 100, day) for c in codes]
    )
    return expiry + pd.Timedelta(days=offset)


def schedule(market: str, dates: pd.DatetimeIndex, missing=()) -> pd.DataFrame:
    """Held and carry contract on each date by the calendar roll rule.

    A contract is held until its roll date; carry is the adjacent contract in the
    cycle. A contract with no history is replaced by the next one in the cycle,
    in both roles.
    """
    _, carry_offset, _ = ROLLS[market]
    codes = quarters(dates[0].year - 1, dates[-1].year + 5)
    rolls = roll_dates(market, codes)
    index = np.searchsorted(rolls.values, dates.values, side="right")
    held = np.array(codes)[index]
    carry = np.array(codes)[index + carry_offset]

    def present(code):
        while code in missing:
            code = codes[codes.index(code) + 1]
        return code

    held = [present(c) for c in held]
    carry = [present(c) for c in carry]
    if carry_offset > 0:
        # Amendment 2: when replacement merges the roles, carry is the next one.
        carry = [
            present(codes[codes.index(h) + 1]) if c == h else c
            for h, c in zip(held, carry)
        ]
    return pd.DataFrame({"held": held, "carry": carry}, index=dates)


def fetch_plan(missing: dict[str, tuple] | None = None) -> pd.DataFrame:
    """Contracts each market needs, and the dates each is used."""
    rows = []
    for market in ct.MARKETS:
        days = pd.bdate_range(segment_start(market), END)
        plan = schedule(market, days, (missing or {}).get(market, ()))
        for code in sorted(set(plan.held) | set(plan.carry)):
            used = plan.index[(plan.held == code) | (plan.carry == code)]
            rows.append(
                {
                    "market": market,
                    "contract": code,
                    "first_used": used[0].date(),
                    "last_used": used[-1].date(),
                }
            )
    return pd.DataFrame(rows)


# Inputs.


def trading_date(stamp: str, exchange: str) -> pd.Timestamp:
    """Local exchange date twelve hours after the bar's time stamp.

    Amendment 3: Osaka stamps fall on the trading day itself, at 15:30 Tokyo.
    """
    when = pd.Timestamp(stamp).tz_convert(ZoneInfo(ZONES[exchange]))
    shift = pd.Timedelta(hours=0 if exchange == "OSE.JPN" else 12)
    return (when + shift).tz_localize(None).normalize()


def read_contract(path: Path) -> pd.Series:
    record = json.loads(path.read_text())
    dates = [trading_date(t, record["exchange"]) for t in record["time"]]
    close = pd.Series(record["close"], index=pd.DatetimeIndex(dates), dtype=float)
    if close.index.duplicated().any() or not close.index.is_monotonic_increasing:
        raise ValueError(f"Dates out of order in {path}")
    if (close.index.day_of_week >= 5).any():
        raise ValueError(f"Weekend bar in {path}")
    return close


def copy_flags() -> pd.DataFrame:
    """Bars the copy check flags for comparison with a second request.

    A bar is flagged if its daily change, or the daily change in its spread to
    an adjacent contract on the same days, exceeds eight times that series'
    median absolute daily change.
    """

    def flagged(series: pd.Series) -> set:
        change = series.diff().dropna()
        return set(change.index[change.abs() > 8 * change.abs().median()])

    rows = []
    for folder in sorted(p for p in RAW.iterdir() if p.is_dir()):
        paths = sorted(folder.glob("*.json"))
        closes = [read_contract(p) for p in paths]
        for i, path in enumerate(paths):
            days = flagged(closes[i])
            for j in (i - 1, i + 1):
                if 0 <= j < len(paths):
                    common = closes[i].index.intersection(closes[j].index)
                    if len(common) >= 3:
                        days |= flagged(closes[i][common] - closes[j][common])
            rows += [
                {"market": folder.name, "contract": int(path.stem), "date": d}
                for d in sorted(days)
            ]
    return pd.DataFrame(rows)


def verify_inputs() -> None:
    paths = sorted(RAW.rglob("*.json")) + [RAW / "boe_fx.csv"]
    digests = {
        str(p.relative_to(RAW)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in paths
    }
    if DIGESTS.exists():
        if json.loads(DIGESTS.read_text()) != digests:
            raise ValueError("IBKR inputs differ from the recorded digests")
    else:
        DIGESTS.write_text(json.dumps(digests, indent=1, sort_keys=True) + "\n")


def fetch_fx() -> None:
    path = RAW / "boe_fx.csv"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        request = urllib.request.Request(FX_URL, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=120) as response:
            path.write_bytes(response.read())


def extended_fx() -> dict[str, pd.Series]:
    """US dollars per unit, pysystemtrade to March 2024 then Bank of England."""
    boe = pd.read_csv(RAW / "boe_fx.csv")
    boe.index = pd.to_datetime(boe.pop("DATE"), format="%d %b %Y")
    usd_per_gbp = boe.XUDLUSS
    later = {
        "GBP": usd_per_gbp,
        "EUR": usd_per_gbp / boe.XUDLERS,
        "JPY": usd_per_gbp / boe.XUDLJYS,
        "CAD": usd_per_gbp / boe.XUDLCDS,
    }
    out = {}
    for code, series in later.items():
        early = ct.daily_last(
            pd.read_csv(ct.RAW / f"fx/{code}USD.csv", parse_dates=["DATETIME"])
        ).PRICE
        out[code] = pd.concat([early, series[series.index > early.index[-1]]])
    return out


# Continuous prices.


def market_segment(market: str) -> pd.DataFrame:
    """Back-adjusted price, held contract and annualised roll from IBKR closes."""
    folder = RAW / market
    closes = {int(p.stem) * 100: read_contract(p) for p in folder.glob("*.json")}
    plan = fetch_plan(MISSING).query("market == @market")
    missing = set(plan.contract) - set(closes)
    if missing:
        raise ValueError(f"{market} lacks contracts {sorted(missing)}")
    days = pd.DatetimeIndex(sorted(set().union(*[c.index for c in closes.values()])))
    days = days[(days >= segment_start(market)) & (days <= END)]
    roles = schedule(market, days, MISSING.get(market, ()))
    price = pd.Series(
        [closes[h].get(d, np.nan) for d, h in zip(days, roles.held)], index=days
    )
    carry = pd.Series(
        [closes[c].get(d, np.nan) for d, c in zip(days, roles.carry)], index=days
    )
    # Each day's change is earned by the contract held at the previous close.
    change = pd.Series(np.nan, index=days)
    previous = None
    for d, h in zip(days, roles.held):
        if previous is not None:
            p_day, p_held = previous
            old = closes[p_held]
            if d in old.index and p_day in old.index:
                change[d] = old[d] - old[p_day]
        if not np.isnan(price[d]):
            previous = (d, h)
    keep = price.notna()
    adjusted = change.fillna(0)[keep].cumsum()
    years = (ct.months(roles.carry) - ct.months(roles.held)) / 12
    annual_roll = (price - carry) / np.where(years != 0, years, np.nan)
    return pd.DataFrame(
        {
            "price": adjusted,
            "contract": roles.held[keep],
            "annual_roll": annual_roll[keep].ffill(limit=5),
        }
    )


def spliced(market: str) -> pd.DataFrame:
    """Frozen history, then the IBKR segment shifted to make the gap a zero change."""
    early = ct.load_market(market)
    later = market_segment(market)
    later["price"] += early.price.iloc[-1] - later.price.iloc[0]
    return pd.concat([early, later])


# Amendment 2: contracts whose daily request failed on two attempts.
MISSING: dict[str, tuple] = {
    market: (20260300, 20260600)
    for market in ("SHATZ", "BOBL", "BUND", "BUXL", "OAT", "BTP", "GILT")
}
MISSING["JGB"] = (20260300, 20260600, 20260900)


# Scoring.


def build(markets) -> tuple:
    """The frozen build, on spliced prices for the given markets."""
    costs = ct.contract_costs()
    data = {m: spliced(m) for m in markets}
    raw = {m: ct.raw_forecasts(data[m]) for m in markets}
    scalars = ct.yearly_scalars(raw)
    rules = {m: ct.scaled(raw[m], scalars) for m in markets}
    calendar = pd.DatetimeIndex(sorted(set().union(*[d.index for d in data.values()])))
    calendar = calendar[calendar.day_of_week < 5]
    portfolios, fdms = {}, {}
    for name, weights in ct.WEIGHTS.items():
        fdms[name] = ct.yearly_fdm(rules, weights)
        forecasts = {}
        for m in markets:
            f = ct.combine(rules[m], weights, fdms[name])
            f.attrs["vol"] = raw[m].vol
            forecasts[m] = f
        portfolios[name] = forecasts
    long_only = {}
    for m in markets:
        f = pd.Series(10.0, index=raw[m].index).where(raw[m].vol.notna())
        f.iloc[: ct.MIN_HISTORY] = np.nan
        f.attrs["vol"] = raw[m].vol
        long_only[m] = f
    portfolios["always_long"] = long_only
    return data, costs, calendar, portfolios, scalars, fdms


def simulate_all(markets) -> tuple[dict, pd.DataFrame]:
    data, costs, calendar, portfolios, scalars, fdms = build(markets)
    runs = {
        name: ct.simulate(data, f, costs, calendar) for name, f in portfolios.items()
    }
    runs["combined_double_spread"] = ct.simulate(
        data, portfolios["combined"], costs, calendar, spread_multiple=2
    )
    diagnostics = scalars.add_prefix("scalar_").join(
        pd.DataFrame(fdms).add_prefix("fdm_")
    )
    diagnostics = diagnostics.join(runs["combined"]["idm"]).rename_axis("year")
    return runs, diagnostics


def consistency(r: pd.Series) -> dict:
    """One-sided test that the true Sharpe ratio is below the backtest's."""
    from scipy.stats import norm

    x = r.to_numpy()
    mean, se = ct.newey_west(x)
    null = BACKTEST_SHARPE * x.std(ddof=1) / ct.ANNUAL
    t = (mean - null) / se
    return {"consistency_t": t, "consistency_p": float(norm.cdf(t))}


def tests(summary: pd.DataFrame, test: str) -> dict:
    row = summary.query("test == @test and portfolio == 'combined'").iloc[0]
    double = summary.query(
        "test == @test and portfolio == 'combined_double_spread'"
    ).iloc[0]
    out = {
        "test": test,
        "positive": bool(row.total_return > 0 and double.total_return > 0),
        "consistent": bool(row.consistency_p >= 0.05),
        "significant": bool(row.nw_p < 0.05),
    }
    if out["positive"] and out["consistent"]:
        out["verdict"] = "held up out of sample"
    elif not out["consistent"]:
        out["verdict"] = "broke down"
    else:
        out["verdict"] = "inconclusive"
    return out


def check_original() -> None:
    """The frozen study's outputs must reproduce byte for byte."""
    paths = sorted(ct.OUT.glob("*.csv"))
    before = {p.name: p.read_bytes() for p in paths}
    ct.run()
    after = {p.name: p.read_bytes() for p in sorted(ct.OUT.glob("*.csv"))}
    if before != after:
        raise ValueError("The frozen carry and trend outputs did not reproduce")


def run() -> dict[str, pd.DataFrame]:
    check_original()
    verify_inputs()
    ct._FX.clear()
    ct._FX.update(extended_fx())
    six, six_diagnostics = simulate_all(PRIMARY_MARKETS)
    every, every_diagnostics = simulate_all(ct.MARKETS)
    tests_and_windows = {
        "primary_six_markets": (six, SCORE_START),
        "secondary_sixteen_markets": (every, LATE_SCORE_START),
        "six_markets_secondary_window": (six, LATE_SCORE_START),
        "six_markets_backtest_2013_2024": (six, ct.PRIMARY[0]),
        "sixteen_markets_backtest_2013_2024": (every, ct.PRIMARY[0]),
    }
    summary, annual, markets = [], [], []
    for test, (runs, start) in tests_and_windows.items():
        end = ct.PRIMARY[1] if test.endswith("2013_2024") else END
        bench = runs["always_long"]["pnl"].sum(axis=1).loc[start:end]
        for name, result in runs.items():
            r = result["pnl"].sum(axis=1).loc[start:end]
            row = {"test": test, "portfolio": name, **ct.stats(r, inference=False)}
            row["costs"] = float(result["costs"].sum(axis=1).loc[start:end].sum())
            row.update(consistency(r))
            if name != "always_long":
                row.update(ct.alpha_regression(r.to_numpy(), bench.to_numpy()))
            summary.append(row)
            if test.endswith("2013_2024"):
                continue
            for year, value in r.groupby(r.index.year).sum().items():
                annual.append(
                    {"test": test, "portfolio": name, "year": year, "return": value}
                )
            part = result["pnl"].loc[start:end]
            for m in part:
                sd = part[m].std()
                markets.append(
                    {
                        "test": test,
                        "portfolio": name,
                        "market": m,
                        "return_contribution": part[m].sum(),
                        "cost": result["costs"][m].loc[start:end].sum(),
                        "sharpe": part[m].mean() / sd * ct.ANNUAL if sd > 0 else np.nan,
                    }
                )
    summary = pd.DataFrame(summary)
    frozen = pd.read_csv(ct.OUT / "summary.csv").query(
        "portfolio == 'combined' and window == 'primary_2013_2024'"
    )
    replayed = summary.query(
        "test == 'sixteen_markets_backtest_2013_2024' and portfolio == 'combined'"
    )
    if not np.isclose(frozen.sharpe.iloc[0], replayed.sharpe.iloc[0], atol=1e-9):
        raise ValueError("Spliced prices change the 2013-2024 backtest")
    verdict = pd.DataFrame(
        [
            tests(summary, "primary_six_markets"),
            tests(summary, "secondary_sixteen_markets"),
            tests(summary, "six_markets_secondary_window"),
        ]
    )
    diagnostics = pd.concat(
        [
            six_diagnostics.assign(test="six_markets"),
            every_diagnostics.assign(test="sixteen_markets"),
        ]
    )
    coverage = pd.DataFrame(
        [
            {
                "market": m,
                "first_ibkr_day": (s := market_segment(m)).index[0].date(),
                "last_ibkr_day": s.index[-1].date(),
                "days": len(s),
                "rolls": int((s.contract != s.contract.shift()).sum() - 1),
                "days_without_carry_price": int(s.annual_roll.isna().sum()),
            }
            for m in ct.MARKETS
        ]
    )
    tables = {
        "summary": summary,
        "annual": pd.DataFrame(annual),
        "markets": pd.DataFrame(markets),
        "diagnostics": diagnostics.reset_index(),
        "coverage": coverage,
        "verdict": verdict,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        table.to_csv(OUT / f"{name}.csv", index=False)
    return tables


if __name__ == "__main__":
    run()
