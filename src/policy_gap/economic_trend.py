"""Price trend, carry and economic trend in rate futures.

See ECONOMIC_TREND_PROTOCOL.md. Prices come from the pinned pysystemtrade
commit and economic data from the OECD revisions archive. Both stay in data/raw
and are verified against economic_trend_inputs.json. The OECD archive gains an
edition every month, so a later download will not match the recorded digests.
"""

from __future__ import annotations

import hashlib
import json
import math
import urllib.request

import numpy as np
import pandas as pd
from scipy.stats import norm

from policy_gap import carry_trend as ct

RAW = ct.ROOT / "data/raw"
DIGESTS = ct.ROOT / "research/strengthening/economic_trend_inputs.json"
OUT = ct.ROOT / "outputs/economic_trend"
OECD = (
    "https://sdmx.oecd.org/public/rest/data/OECD.SDD.STES,"
    "DSD_STES_REVISIONS@DF_STES_REVISIONS,4.0/{}..CP+UNEMP+PRVM....."
    "?startPeriod=1993-01&dimensionAtObservation=AllDimensions"
)
NEW = {
    "BONO": "ESP",
    "BTP3": "ITA",
    "CAD2": "CAN",
    "CAD5": "CAN",
    "CH10": "CHE",
    "FED": "USA",
    "KR3": "KOR",
    "KR10": "KOR",
    "US3": "USA",
    "US10U": "USA",
    "US30": "USA",
}
EARLIER = {
    **dict.fromkeys(("SHATZ", "BOBL", "BUND", "BUXL", "EURIBOR"), "DEU"),
    **dict.fromkeys(("US2", "US5", "US10", "US20", "SOFR"), "USA"),
    **dict.fromkeys(("GILT", "SONIA3"), "GBR"),
    "OAT": "FRA",
    "BTP": "ITA",
    "JGB": "JPN",
    "CAD10": "CAN",
}
COUNTRY = {**NEW, **EARLIER}
UNIVERSES = {
    "new_markets": tuple(NEW),
    "new_countries": ("BONO", "CH10", "KR3", "KR10"),
    "earlier_markets": tuple(EARLIER),
    "all_markets": tuple(COUNTRY),
}
SHORT_RATES = ("FED", "SOFR", "EURIBOR", "SONIA3")
VOL_FLOOR = 0.01
SIGNALS = {
    "three_signals": {
        **dict.fromkeys(ct.TREND_RULES, 1 / 12),
        "carry": 1 / 3,
        "economic": 1 / 3,
    },
    "trend_and_carry": {**dict.fromkeys(ct.TREND_RULES, 1 / 8), "carry": 1 / 2},
    "trend": dict.fromkeys(ct.TREND_RULES, 1 / 4),
    "carry": {"carry": 1.0},
    "economic": {"economic": 1.0},
}
RULES = [*ct.RULES, "economic"]
RISK_TARGET = 0.10
MAX_COST = 0.01
MARKET_SHARPE = 0.2
START, END = ct.PRIMARY


# Inputs.


def sources() -> dict[str, str]:
    paths = {}
    for market in NEW:
        for kind in ("adjusted", "multiple"):
            remote = f"{ct.SOURCE}/{kind}_prices_csv/{market}.csv"
            paths[f"carry_trend/{kind}/{market}.csv"] = remote
    for currency in ("KRW", "CHF"):
        remote = f"{ct.SOURCE}/fx_prices_csv/{currency}USD.csv"
        paths[f"carry_trend/fx/{currency}USD.csv"] = remote
    for country in sorted(set(COUNTRY.values())):
        paths[f"economic_trend/{country}.csv"] = OECD.format(country)
    return paths


def fetch() -> None:
    """Download anything missing, then verify every file against its digest."""
    ct.fetch()
    known = json.loads(DIGESTS.read_text())
    paths = sources()
    if set(known) != set(paths):
        raise ValueError("Recorded inputs do not match the study's inputs")
    for local, url in paths.items():
        path = RAW / local
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            headers = {"User-Agent": "research-client/1.0"}
            if "oecd" in url:
                headers["Accept"] = "application/vnd.sdmx.data+csv"
            request = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(request, timeout=300) as response:
                path.write_bytes(response.read())
        if hashlib.sha256(path.read_bytes()).hexdigest() != known[local]:
            raise ValueError(f"Checksum mismatch for {local}")


def load_market(market: str) -> pd.DataFrame:
    frame = ct.load_market(market).loc[:END]
    return frame[frame.index.day_of_week < 5]


def contract_costs(markets) -> pd.DataFrame:
    config = pd.read_csv(ct.RAW / "instrumentconfig.csv").set_index("Instrument")
    spreads = pd.read_csv(ct.RAW / "spreadcosts.csv").set_index("Instrument")
    out = config.loc[list(markets), ["Pointsize", "Currency", "PerBlock"]].copy()
    out["spread"] = spreads.SpreadCost.reindex(out.index)
    if out.spread.isna().any():
        raise ValueError("Missing spread cost")
    out["commission"] = out.PerBlock.where(out.PerBlock > 0, ct.DEFAULT_COMMISSION)
    return out


# Economic trend.


def load_releases(country: str) -> pd.DataFrame:
    columns = ["FREQ", "MEASURE", "ACTIVITY", "EDITION", "TIME_PERIOD", "OBS_VALUE"]
    frame = pd.read_csv(
        RAW / f"economic_trend/{country}.csv",
        usecols=columns,
        dtype={c: str for c in columns[:-1]},
    )
    return frame[(frame.MEASURE != "PRVM") | (frame.ACTIVITY == "BTE")]


def measure_trend(rows: pd.DataFrame, measure: str, freq: str) -> pd.Series:
    """Standardised 12-month change of one measure, by edition."""
    table = rows.pivot(index="TIME_PERIOD", columns="EDITION", values="OBS_VALUE")
    table.index = pd.PeriodIndex(table.index, freq=freq)
    full = pd.period_range(table.index.min(), table.index.max(), freq=freq)
    table = table.reindex(full).sort_index(axis=1)
    year, window, fewest, oldest = (
        (12, 120, 36, 184) if freq == "M" else (4, 40, 12, 275)
    )
    average = 3 if freq == "M" and measure != "CP" else 1
    if measure == "UNEMP":
        level = table.rolling(average).mean()
        change = level.shift(year) - level
    else:
        growth = 100 * (table / table.shift(year) - 1)
        growth = growth.rolling(average).mean()
        change = growth - growth.shift(year)
    out = {}
    for edition in table:
        latest = table[edition].last_valid_index()
        closes = pd.Period(edition, freq="M").end_time.normalize()
        out[edition] = np.nan
        if latest is None or (closes - latest.end_time.normalize()).days > oldest:
            continue
        history = change[edition].loc[:latest].iloc[-window:]
        rms = math.sqrt((history**2).mean()) if history.count() >= fewest else 0.0
        if rms > 0:
            out[edition] = history.iloc[-1] / rms
    return pd.Series(out).clip(-3, 3)


def economic_score(releases: pd.DataFrame) -> pd.Series:
    """Minus the average of inflation and growth trends, dated when usable."""
    parts = {}
    for (measure, freq), rows in releases.groupby(["MEASURE", "FREQ"]):
        parts[measure] = measure_trend(rows, measure, freq)
    parts = pd.DataFrame(parts).sort_index()
    themes = pd.DataFrame(
        {"inflation": parts.CP, "growth": parts[["PRVM", "UNEMP"]].mean(axis=1)}
    )
    score = -themes.mean(axis=1)
    editions = pd.PeriodIndex(score.index, freq="M")
    score.index = (editions + 1).to_timestamp()
    return score


# Forecasts.


def raw_forecasts(frame, score, floor: float = 0.0) -> pd.DataFrame:
    price = frame.price
    vol = price.diff().ewm(span=ct.VOL_SPAN, min_periods=10).std().clip(lower=floor)
    vol = vol.where(vol > 0)
    out = {"vol": vol}
    for fast in ct.TREND_SPANS:
        gap = price.ewm(span=fast).mean() - price.ewm(span=4 * fast).mean()
        out[f"trend_{fast}_{4 * fast}"] = gap / vol
    carry = frame.annual_roll / (16 * vol)
    out["carry"] = carry.ewm(span=ct.CARRY_SPAN).mean()
    out["economic"] = score.reindex(score.index.union(price.index)).ffill()
    result = pd.DataFrame(out).reindex(price.index)
    result.iloc[: ct.MIN_HISTORY] = np.nan
    return result


def yearly_scalars(raw: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Scale each rule to 10 with earlier years, or its own first year."""
    pooled = pd.concat([f[RULES] for f in raw.values()]).abs()
    years = pooled.index.year
    first = {r: pooled[r].dropna().index.year.min() for r in RULES}
    start = {r: pooled[r][years == first[r]].median() for r in RULES}
    rows = {}
    for year in range(years.min(), ct.last_year(pooled) + 1):
        rows[year] = 10 / pooled[years < year].median().fillna(pd.Series(start))
    return pd.DataFrame(rows).T


def forecasts(raw: dict[str, pd.DataFrame]) -> tuple[dict, pd.DataFrame]:
    """Combined forecasts by signal set and market, and the yearly settings."""
    scalars = yearly_scalars(raw)
    rules = {}
    for market, frame in raw.items():
        factor = scalars.reindex(frame.index.year).set_axis(frame.index)
        rules[market] = (frame[RULES] * factor[RULES]).clip(-ct.CAP, ct.CAP)
    settings = scalars.add_prefix("scalar_")
    out = {}
    for name, weights in SIGNALS.items():
        fdm = ct.yearly_fdm(rules, weights)
        settings[f"fdm_{name}"] = fdm
        out[name] = {m: ct.combine(f, weights, fdm) for m, f in rules.items()}
    main = out["three_signals"]
    out = {
        name: {m: f.where(main[m].notna()) for m, f in by_market.items()}
        for name, by_market in out.items()
    }
    out["fixed_bets"] = {m: 10 * np.sign(f) for m, f in main.items()}
    out["always_long"] = {m: f.where(f.isna(), 10.0) for m, f in main.items()}
    return out, settings.rename_axis("year")


# Positions and accounting.


def affordable(forecast, vol, cost) -> pd.Series:
    """By year, whether one trade costs at most 1% of annual volatility."""
    per_trade = cost.spread * cost.Pointsize + cost.commission
    ratio = per_trade / (16 * vol * cost.Pointsize)
    first = forecast.first_valid_index()
    out = {}
    if first is None:
        return pd.Series(out, dtype=bool)
    for year in range(first.year, forecast.index[-1].year + 1):
        opening = pd.Timestamp(year, 1, 1)
        known = ratio.loc[first : opening - pd.Timedelta(days=1)]
        out[year] = bool((known.iloc[-1] if len(known) else ratio[first]) <= MAX_COST)
    return pd.Series(out)


def simulate(
    data,
    forecast,
    vols,
    costs,
    calendar,
    spread_multiple: float = 1.0,
    delay: int = 1,
    filter_costs: bool = True,
) -> dict:
    """Daily returns on fixed capital. Positions use inputs `delay` closes old."""
    markets = list(forecast)
    parts, active = {}, {}
    for m in markets:
        cost = costs.loc[m]
        frame = data[m].reindex(calendar)
        fx = ct.fx_to_gbp(cost.Currency, calendar)
        vol = vols[m].shift(delay).reindex(calendar).ffill()
        cash_vol = 16 * vol * cost.Pointsize * fx.shift(delay)
        change = frame.price.ffill().diff().shift(-1).fillna(0) * cost.Pointsize
        change *= fx.shift(-1).fillna(fx)
        f = forecast[m].shift(delay).reindex(calendar).ffill()
        active[m] = f.notna() & np.isfinite(cash_vol) & (cash_vol > 0)
        if filter_costs:
            allowed = affordable(forecast[m], vols[m], cost)
            active[m] &= allowed.reindex(calendar.year, fill_value=False).to_numpy()
        parts[m] = (frame, fx, cash_vol, change, f)
    active = pd.DataFrame(active, index=calendar)
    count = active.sum(axis=1).replace(0, np.nan)
    unit = {
        m: (f / 10 * RISK_TARGET / cash_vol * change).where(active[m])
        for m, (_, _, cash_vol, change, f) in parts.items()
    }
    weekly = pd.DataFrame(unit).resample("W-FRI").sum(min_count=1)
    first = active.any(axis=1).idxmax()
    idm = {}
    for year in sorted(set(calendar.year)):
        start = pd.Timestamp(year, 1, 1)
        opening = active.loc[active.index >= start].iloc[0]
        names = [m for m in markets if opening[m]]
        idm[year] = 1.0
        if (start - first).days >= 730 and len(names) > 1:
            history = weekly.loc[weekly.index < start, names]
            weights = np.full(len(names), 1 / len(names))
            idm[year] = ct.multiplier(history.corr().to_numpy(), weights)
    idm = pd.Series(idm, name="idm")
    factor = idm.reindex(calendar.year).to_numpy()
    pnl, paid, positions = {}, {}, {}
    for m, (frame, fx, cash_vol, change, f) in parts.items():
        base = RISK_TARGET * active[m] / count * factor / cash_vol
        target = (f / 10 * base).where(active[m])
        own = frame.price.notna()
        held = ct.position_path(
            target.to_numpy(), base.fillna(0).to_numpy(), own.to_numpy()
        )
        held = pd.Series(held, index=calendar)
        contract = frame.contract.ffill()
        rolled = own & contract.ne(contract.shift()) & contract.shift().notna()
        traded = held.diff().abs().fillna(held.abs())
        traded += 2 * held.shift().abs().fillna(0) * rolled
        cost = costs.loc[m]
        spread = spread_multiple * cost.spread * cost.Pointsize
        paid[m] = traded * (spread + cost.commission) * fx.fillna(0)
        pnl[m] = held * change.fillna(0) - paid[m]
        positions[m] = held
    return {
        "pnl": pd.DataFrame(pnl),
        "costs": pd.DataFrame(paid),
        "positions": pd.DataFrame(positions),
        "active": active,
        "idm": idm,
    }


# Rate prediction.


def outcomes(frame, vol, signals: dict[str, pd.Series]) -> pd.DataFrame:
    """Month-end forecasts and the following month's price change."""
    dates = pd.Series(frame.index, index=frame.index.to_period("M"))
    last, first = dates.groupby(level=0).last(), dates.groupby(level=0).first()
    rows = []
    for month, date in last.items():
        if month + 1 not in first.index or month + 2 not in first.index:
            continue
        entry, leave = first[month + 1], first[month + 2]
        sessions = frame.index.get_loc(leave) - frame.index.get_loc(entry)
        if sessions < 10:
            continue
        change = frame.price[leave] - frame.price[entry]
        row = {"date": date, "entry": entry, "sessions": sessions, "change": change}
        row["z"] = change / (vol[date] * math.sqrt(sessions))
        rows.append(row | {name: f[date] for name, f in signals.items()})
    return pd.DataFrame(rows)


def one_sided(monthly: pd.Series) -> tuple[float, float]:
    mean, error = ct.newey_west(monthly.to_numpy(), 3)
    return mean / error, float(1 - norm.cdf(mean / error))


def accuracy(panel: pd.DataFrame, signal: str) -> dict:
    """Direction and size of the forecast against the market's own pricing."""
    p = panel.dropna(subset=[signal, "z"])
    predicted = p[signal] / 10 * MARKET_SHARPE * np.sqrt(p.sessions / 252)
    called = p[(p.change != 0) & (p[signal] != 0)]
    right = np.sign(called.change) == np.sign(called[signal])
    large = called.z.abs() >= called.z.abs().quantile(0.75)
    month = p.date.dt.to_period("M")
    out = {"signal": signal, "forecasts": len(p), "scored": len(called)}
    out["months"] = month.nunique()
    out["accuracy"] = right.mean()
    _, out["accuracy_p"] = one_sided(
        (right - 0.5).groupby(called.date.dt.to_period("M")).mean()
    )
    out["accuracy_large_moves"] = right[large].mean()
    out["accuracy_strong"] = right[called[signal].abs() >= 10].mean()
    out["accuracy_weak"] = right[called[signal].abs() < 10].mean()
    out["share_strong"] = (called[signal].abs() >= 10).mean()
    out["always_lower"] = (called.change > 0).mean()
    out["always_lower_large_moves"] = (called.change[large] > 0).mean()
    out["r2"] = 1 - ((p.z - predicted) ** 2).sum() / (p.z**2).sum()
    out["clark_west_t"], out["clark_west_p"] = one_sided(
        (2 * p.z * predicted).groupby(month).mean()
    )
    return out


# Driver.


def study(data, raw, costs) -> dict:
    """Portfolios and rate forecasts for one set of markets."""
    vols = {m: f.vol for m, f in raw.items()}
    signals, settings = forecasts(raw)
    calendar = pd.DatetimeIndex(sorted(set().union(*[d.index for d in data.values()])))
    runs = {
        name: simulate(data, f, vols, costs, calendar) for name, f in signals.items()
    }
    runs["double_spread"] = simulate(
        data, signals["three_signals"], vols, costs, calendar, spread_multiple=2
    )
    panel = pd.concat(
        [
            outcomes(data[m], vols[m], {n: f[m] for n, f in signals.items()}).assign(
                market=m
            )
            for m in data
        ],
        ignore_index=True,
    )
    settings = settings.join(runs["three_signals"]["idm"])
    return {"runs": runs, "panel": panel, "settings": settings}


def verdict(rates: pd.Series, profit: pd.Series, double: float, added_p: float) -> dict:
    checks = {
        "accuracy_above_half": bool(rates.accuracy > 0.5 and rates.accuracy_p < 0.05),
        "beats_market_error": bool(rates.r2 > 0 and rates.clark_west_p < 0.05),
        "beats_always_lower": bool(rates.accuracy > rates.always_lower),
        "large_moves_above_half": bool(rates.accuracy_large_moves > 0.5),
    }
    checks["predicts_rates"] = all(checks.values())
    money = {
        "sharpe_positive": bool(profit.sharpe > 0),
        "newey_west": bool(profit.nw_p < 0.05),
        "bootstrap": bool(all(profit[f"bootstrap_p_{b}"] < 0.05 for b in (5, 10, 20))),
        "deflated_sharpe_10": bool(profit.deflated_sharpe_10 >= 0.95),
        "double_spread_positive": bool(double > 0),
        "positive_without_best_year": bool(profit.ex_best_year > 0),
    }
    checks |= money
    checks["profitable"] = all(money.values())
    checks["alpha"] = bool(profit.alpha_annual > 0 and profit.alpha_p < 0.05)
    checks["third_signal_adds"] = bool(added_p < 0.05)
    checks["passes"] = checks["predicts_rates"] and checks["profitable"]
    return checks


def run() -> dict[str, pd.DataFrame]:
    fetch()
    costs = contract_costs(COUNTRY)
    data = {m: load_market(m) for m in COUNTRY}
    scores = {c: economic_score(load_releases(c)) for c in set(COUNTRY.values())}
    raw = {
        m: raw_forecasts(
            data[m], scores[COUNTRY[m]], VOL_FLOOR if m in SHORT_RATES else 0.0
        )
        for m in COUNTRY
    }
    summary, prediction, annual, markets, years = [], [], [], [], []
    added, settings = {}, None
    for universe, names in UNIVERSES.items():
        result = study({m: data[m] for m in names}, {m: raw[m] for m in names}, costs)
        total = {n: r["pnl"].sum(axis=1) for n, r in result["runs"].items()}
        windows = {"primary": START}
        if universe == "new_markets":
            settings = result["settings"].reset_index()
            windows["full_history"] = total["three_signals"].ne(0).idxmax()
        for window, start in windows.items():
            bench = total["always_long"].loc[start:END]
            for name, series in total.items():
                r = series.loc[start:END]
                row = {"universe": universe, "portfolio": name, "window": window}
                row |= ct.stats(r, window == "primary")
                costs_paid = result["runs"][name]["costs"].sum(axis=1).loc[start:END]
                row["costs"] = costs_paid.sum()
                if name != "always_long":
                    row |= ct.alpha_regression(r.to_numpy(), bench.to_numpy())
                summary.append(row)
        gap = (total["three_signals"] - total["trend_and_carry"]).loc[START:END]
        mean, error = ct.newey_west(gap.to_numpy())
        added[universe] = (mean * 252, float(1 - norm.cdf(mean / error)))
        panel = result["panel"]
        panel = panel[panel.entry >= START]
        for signal in [*SIGNALS, "always_long"]:
            prediction.append({"universe": universe, **accuracy(panel, signal)})
        if universe != "new_markets":
            continue
        main = result["runs"]["three_signals"]
        for name, series in total.items():
            for year, value in (
                series.loc[START:END].groupby(lambda d: d.year).sum().items()
            ):
                annual.append({"portfolio": name, "year": year, "return": value})
        for m in names:
            x = main["pnl"][m].loc[START:END]
            markets.append(
                {
                    "market": m,
                    "return_contribution": x.sum(),
                    "cost": main["costs"][m].loc[START:END].sum(),
                    "share_of_days_traded": main["active"][m].loc[START:END].mean(),
                    **accuracy(panel[panel.market == m], "three_signals"),
                }
            )
        for year, rows in panel.groupby(panel.date.dt.year):
            years.append({"year": year, **accuracy(rows, "three_signals")})
    summary, prediction = pd.DataFrame(summary), pd.DataFrame(prediction)
    primary = summary[
        (summary.universe == "new_markets") & (summary.window == "primary")
    ].set_index("portfolio")
    rates = prediction[prediction.universe == "new_markets"].set_index("signal")
    checks = verdict(
        rates.loc["three_signals"],
        primary.loc["three_signals"],
        primary.loc["double_spread", "total_return"],
        added["new_markets"][1],
    )
    tables = {
        "summary": summary,
        "prediction": prediction,
        "prediction_by_year": pd.DataFrame(years),
        "markets": pd.DataFrame(markets),
        "annual": pd.DataFrame(annual),
        "added_value": pd.DataFrame(
            [(u, a, p) for u, (a, p) in added.items()],
            columns=["universe", "annual_gain", "p"],
        ),
        "settings": settings,
        "verdict": pd.DataFrame([checks]),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        table.to_csv(OUT / f"{name}.csv", index=False, float_format="%.10g")
    return tables


if __name__ == "__main__":
    run()
