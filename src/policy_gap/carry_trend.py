"""Multi-market carry and trend in rates futures. See CARRY_TREND_PROTOCOL.md."""

from __future__ import annotations

import hashlib
import json
import math
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
REV = "bbf5cf823e16be1cca27493a94099eb8cf33f6e7"
SOURCE = f"https://raw.githubusercontent.com/pst-group/pysystemtrade/{REV}/data/futures"
RAW = ROOT / "data/raw/carry_trend"
DIGESTS = ROOT / "research/strengthening/carry_trend_inputs.json"
OUT = ROOT / "outputs/carry_trend"
BONDS = ["SHATZ", "BOBL", "BUND", "BUXL", "OAT", "BTP", "GILT", "JGB", "CAD10"]
BONDS += ["US2", "US5", "US10", "US20"]
SHORT_RATES = ["SOFR", "EURIBOR", "SONIA3"]
MARKETS = BONDS + SHORT_RATES
CURRENCIES = ["EUR", "GBP", "JPY", "CAD"]
TREND_SPANS = (8, 16, 32, 64)
TREND_RULES = [f"trend_{f}_{4 * f}" for f in TREND_SPANS]
RULES = [*TREND_RULES, "carry"]
WEIGHTS = {
    "combined": {**{r: 0.125 for r in TREND_RULES}, "carry": 0.5},
    "trend": {r: 0.25 for r in TREND_RULES},
    "carry": {"carry": 1.0},
}
VOL_SPAN = 35
CARRY_SPAN = 90
RISK_TARGET = 0.20
CAP = 20.0
MAX_MULTIPLIER = 2.5
BUFFER = 0.10
MIN_HISTORY = 256
DEFAULT_COMMISSION = 2.0
PRIMARY = (pd.Timestamp("2013-01-02"), pd.Timestamp("2024-03-28"))
ANNUAL = math.sqrt(252)


# Inputs.


def files() -> dict[str, str]:
    paths = {
        "csvconfig/instrumentconfig.csv": "instrumentconfig.csv",
        "csvconfig/spreadcosts.csv": "spreadcosts.csv",
    }
    for market in MARKETS:
        paths[f"adjusted_prices_csv/{market}.csv"] = f"adjusted/{market}.csv"
        paths[f"multiple_prices_csv/{market}.csv"] = f"multiple/{market}.csv"
    for currency in CURRENCIES:
        paths[f"fx_prices_csv/{currency}USD.csv"] = f"fx/{currency}USD.csv"
    return paths


def fetch() -> None:
    """Download once, then verify every file against the committed digests."""
    known = json.loads(DIGESTS.read_text()) if DIGESTS.exists() else {}
    digests = {}
    for remote, local in files().items():
        path = RAW / local
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            request = urllib.request.Request(
                f"{SOURCE}/{remote}", headers={"User-Agent": "PolicyGap research"}
            )
            with urllib.request.urlopen(request, timeout=120) as response:
                path.write_bytes(response.read())
        digests[local] = hashlib.sha256(path.read_bytes()).hexdigest()
        if known and known.get(local) != digests[local]:
            raise ValueError(f"Checksum mismatch for {local}")
    if not known:
        DIGESTS.write_text(json.dumps(digests, indent=1, sort_keys=True) + "\n")


def daily_last(frame: pd.DataFrame) -> pd.DataFrame:
    frame = frame.sort_values("DATETIME", kind="stable")
    frame["date"] = frame.DATETIME.dt.normalize()
    return frame.groupby("date").tail(1).set_index("date")


def months(contract) -> np.ndarray:
    c = np.asarray(contract, dtype="int64") // 100
    return (c // 100) * 12 + c % 100


def load_market(market: str) -> pd.DataFrame:
    adjusted = daily_last(
        pd.read_csv(RAW / f"adjusted/{market}.csv", parse_dates=["DATETIME"])
    ).price
    multiple = pd.read_csv(RAW / f"multiple/{market}.csv", parse_dates=["DATETIME"])
    multiple["date"] = multiple.DATETIME.dt.normalize()
    last = daily_last(multiple.copy())
    # Carry price: last valid quote that day for the day's final carry contract.
    valid = multiple.dropna(subset=["CARRY"])
    valid = valid.merge(
        last[["CARRY_CONTRACT"]].rename(columns={"CARRY_CONTRACT": "final"}),
        left_on="date",
        right_index=True,
    )
    valid = valid[valid.CARRY_CONTRACT == valid.final]
    carry_price = valid.groupby("date").CARRY.last().reindex(last.index)
    years = (months(last.CARRY_CONTRACT) - months(last.PRICE_CONTRACT)) / 12
    annual_roll = (last.PRICE - carry_price) / np.where(years != 0, years, np.nan)
    frame = pd.DataFrame(
        {
            "price": adjusted,
            "contract": last.PRICE_CONTRACT,
            "annual_roll": annual_roll.ffill(limit=5),
        }
    ).dropna(subset=["price"])
    return frame


_FX: dict[str, pd.Series] = {}


def fx_to_gbp(currency: str, dates: pd.DatetimeIndex) -> pd.Series:
    """Pounds per unit of currency, last known rate on each date."""

    def usd(code):
        if code == "USD":
            return pd.Series(1.0, index=dates)
        if code not in _FX:
            _FX[code] = daily_last(
                pd.read_csv(RAW / f"fx/{code}USD.csv", parse_dates=["DATETIME"])
            ).PRICE
        x = _FX[code]
        return x.reindex(dates.union(x.index)).ffill().reindex(dates)

    return usd(currency) / usd("GBP")


def contract_costs() -> pd.DataFrame:
    config = pd.read_csv(RAW / "instrumentconfig.csv").set_index("Instrument")
    spreads = pd.read_csv(RAW / "spreadcosts.csv").set_index("Instrument").SpreadCost
    out = config.loc[MARKETS, ["Pointsize", "Currency", "PerBlock"]].copy()
    out["spread"] = spreads.reindex(MARKETS)
    if out.spread.isna().any():
        raise ValueError("Missing spread cost")
    out["commission"] = out.PerBlock.where(out.PerBlock > 0, DEFAULT_COMMISSION)
    return out


# Forecasts.


def raw_forecasts(frame: pd.DataFrame) -> pd.DataFrame:
    price = frame.price
    vol = price.diff().ewm(span=VOL_SPAN, min_periods=10).std()
    vol = vol.where(vol > 0)
    out = {"vol": vol}
    for fast in TREND_SPANS:
        gap = price.ewm(span=fast).mean() - price.ewm(span=4 * fast).mean()
        out[f"trend_{fast}_{4 * fast}"] = gap / vol
    out["carry"] = (frame.annual_roll / (16 * vol)).ewm(span=CARRY_SPAN).mean()
    result = pd.DataFrame(out, index=frame.index)
    result.iloc[:MIN_HISTORY] = np.nan
    return result


def last_year(pooled: pd.DataFrame) -> int:
    """Estimate through 2024, or later when the data run past it."""
    return max(PRIMARY[1].year, int(pooled.index.year.max()))


def yearly_scalars(raw: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Scalar for year Y from pooled forecasts up to the end of Y-1."""
    pooled = pd.concat([f[RULES] for f in raw.values()])
    years = range(pooled.index.year.min(), last_year(pooled) + 1)
    rows = {}
    for year in years:
        history = pooled[pooled.index.year < year]
        if history.dropna(how="all").empty:
            first = pooled.dropna(how="all").index.year.min()
            history = pooled[pooled.index.year == first]
        rows[year] = 10 / history.abs().median()
    return pd.DataFrame(rows).T


def scaled(raw: pd.DataFrame, scalars: pd.DataFrame) -> pd.DataFrame:
    factor = scalars.reindex(raw.index.year).set_axis(raw.index)
    return (raw[RULES] * factor[RULES]).clip(-CAP, CAP)


def multiplier(correlation: np.ndarray, weights: np.ndarray) -> float:
    c = np.clip(np.nan_to_num(correlation, nan=0.0), 0, 1)
    np.fill_diagonal(c, 1)
    return float(min(MAX_MULTIPLIER, 1 / math.sqrt(weights @ c @ weights)))


def yearly_fdm(forecasts: dict[str, pd.DataFrame], weights: dict) -> pd.Series:
    rules = list(weights)
    w = np.array([weights[r] for r in rules])
    pooled = pd.concat([f[rules] for f in forecasts.values()]).dropna()
    out = {}
    for year in range(pooled.index.year.min(), last_year(pooled) + 1):
        history = pooled[pooled.index.year < year]
        if len(history) < 2 * 256 or len(rules) == 1:
            out[year] = 1.0
        else:
            out[year] = multiplier(history.corr().to_numpy(), w)
    return pd.Series(out)


def combine(forecasts: pd.DataFrame, weights: dict, fdm: pd.Series) -> pd.Series:
    rules = list(weights)
    total = sum(forecasts[r] * weights[r] for r in rules)
    factor = fdm.reindex(forecasts.index.year).to_numpy()
    return (total * factor).clip(-CAP, CAP)


# Positions and accounting.


def position_path(target, base, tradable, rounding=False):
    """Trade only outside a buffer of 10% of the forecast-10 position."""
    held = np.zeros(len(target))
    current = 0.0
    for t in range(len(target)):
        goal, band = target[t], BUFFER * abs(base[t])
        if tradable[t] and np.isfinite(goal):
            if current < goal - band:
                current = goal - band
            elif current > goal + band:
                current = goal + band
            if rounding:
                current = float(np.round(current))
        elif not np.isfinite(goal) and tradable[t]:
            current = 0.0
        held[t] = current
    return held


def simulate(
    data: dict[str, pd.DataFrame],
    forecasts: dict[str, pd.Series],
    costs: pd.DataFrame,
    calendar: pd.DatetimeIndex,
    capital: float = 1.0,
    rounding: bool = False,
    spread_multiple: float = 1.0,
) -> dict[str, pd.DataFrame]:
    """Daily P&L by market as a fraction of fixed capital, with IDM set yearly.

    A market is active once it has a forecast and a finite cash volatility, which
    needs an exchange rate to pounds.
    """
    markets = list(forecasts)
    prepared, active = {}, {}
    for m in markets:
        frame = data[m].reindex(calendar)
        own = frame.price.notna()
        fx = fx_to_gbp(costs.loc[m, "Currency"], calendar)
        price = frame.price.ffill()
        vol = forecasts[m].attrs["vol"].reindex(calendar).ffill()
        cash_vol = 16 * vol * costs.loc[m, "Pointsize"] * fx
        change = price.diff().shift(-1).fillna(0) * costs.loc[m, "Pointsize"]
        change *= fx.shift(-1).fillna(fx)
        f = forecasts[m].reindex(calendar).ffill()
        active[m] = f.notna() & np.isfinite(cash_vol) & (cash_vol > 0)
        prepared[m] = (frame, own, fx, cash_vol, change, f)
    active = pd.DataFrame(active, index=calendar)
    count = active.sum(axis=1).replace(0, np.nan)
    unit = {}
    for m in markets:
        _, _, _, cash_vol, change, f = prepared[m]
        # Subsystem: full risk target in this market alone, no costs.
        unit[m] = (f / 10 * RISK_TARGET / cash_vol * change).where(active[m])
    weekly = pd.DataFrame(unit).resample("W-FRI").sum(min_count=1)
    first = active.any(axis=1).idxmax()
    idm = {}
    for year in sorted(set(calendar.year)):
        start = pd.Timestamp(year, 1, 1)
        opening = active.loc[active.index >= start].iloc[0]
        names = [m for m in markets if opening[m]]
        history = weekly[(weekly.index < start)][names]
        if (start - first).days < 730 or len(names) < 2:
            idm[year] = 1.0
        else:
            w = np.full(len(names), 1 / len(names))
            idm[year] = multiplier(history.corr().to_numpy(), w)
    idm = pd.Series(idm)
    factor = idm.reindex(calendar.year).to_numpy()
    pnl, cost, positions = {}, {}, {}
    for m in markets:
        frame, own, fx, cash_vol, change, f = prepared[m]
        weight = active[m] / count
        base = capital * RISK_TARGET * weight * factor / cash_vol
        target = (f / 10 * base).where(active[m])
        held = position_path(
            target.to_numpy(),
            base.fillna(0).to_numpy(),
            own.to_numpy(),
            rounding=rounding,
        )
        held = pd.Series(held, index=calendar)
        traded = held.diff().abs().fillna(held.abs())
        contract = frame.contract.ffill()
        rolled = own & contract.ne(contract.shift()) & contract.shift().notna()
        traded += 2 * held.shift().abs().fillna(0) * rolled
        per_contract = (
            spread_multiple * costs.loc[m, "spread"] * costs.loc[m, "Pointsize"]
            + costs.loc[m, "commission"]
        ) * fx
        cost[m] = traded * per_contract / capital
        pnl[m] = held * change / capital - cost[m]
        positions[m] = held
    return {
        "pnl": pd.DataFrame(pnl),
        "costs": pd.DataFrame(cost),
        "positions": pd.DataFrame(positions),
        "idm": idm.rename("idm").to_frame(),
    }


# Statistics.


def newey_west(x: np.ndarray, lags: int = 10) -> tuple[float, float]:
    x = np.asarray(x, float)
    n = len(x)
    e = x - x.mean()
    s = e @ e / n
    for k in range(1, lags + 1):
        s += 2 * (1 - k / (lags + 1)) * (e[k:] @ e[:-k]) / n
    return x.mean(), math.sqrt(max(s, 1e-30) / n)


def alpha_regression(y: np.ndarray, x: np.ndarray, lags: int = 10) -> dict:
    X = np.column_stack([np.ones_like(x), x])
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ beta
    n = len(y)
    u = X * e[:, None]
    s = u.T @ u / n
    for k in range(1, lags + 1):
        g = u[k:].T @ u[:-k] / n
        s += (1 - k / (lags + 1)) * (g + g.T)
    inv = np.linalg.inv(X.T @ X / n)
    cov = inv @ s @ inv / n
    t = beta[0] / math.sqrt(cov[0, 0])
    from scipy.stats import norm

    return {
        "alpha_annual": beta[0] * 252,
        "beta": beta[1],
        "alpha_t": t,
        "alpha_p": float(1 - norm.cdf(t)),
        "correlation": float(np.corrcoef(y, x)[0, 1]),
    }


def stats(r: pd.Series, inference: bool = True) -> dict:
    from scipy.stats import norm, skew

    from policy_gap.daily_futures import bootstrap
    from policy_gap.term_models import deflated_sharpe

    x = r.to_numpy()
    mean, se = newey_west(x)
    wealth = r.cumsum()
    years = r.groupby(r.index.year).sum()
    out = {
        "start": r.index[0].date().isoformat(),
        "end": r.index[-1].date().isoformat(),
        "days": len(r),
        "annual_return": mean * 252,
        "annual_volatility": x.std(ddof=1) * ANNUAL,
        "sharpe": mean / x.std(ddof=1) * ANNUAL,
        "max_drawdown": float((wealth.cummax() - wealth).max()),
        "skewness": float(skew(x)),
        "nw_t": mean / se,
        "nw_p": float(1 - norm.cdf(mean / se)),
        "total_return": float(x.sum()),
        "best_year": int(years.idxmax()),
        "ex_best_year": float(x.sum() - years.max()),
        "worst_year": int(years.idxmin()),
        "worst_year_return": float(years.min()),
    }
    if not inference:
        return out
    for block in (5, 10, 20):
        out[f"bootstrap_p_{block}"] = float(
            bootstrap(r.to_frame("s"), block).adjusted_p.iloc[0]
        )
    for trials in (10, 100):
        out[f"deflated_sharpe_{trials}"] = deflated_sharpe(x, trials)["deflated_sharpe"]
    return out


# Driver.


def build():
    fetch()
    costs = contract_costs()
    data = {m: load_market(m) for m in MARKETS}
    raw = {m: raw_forecasts(data[m]) for m in MARKETS}
    scalars = yearly_scalars(raw)
    rules = {m: scaled(raw[m], scalars) for m in MARKETS}
    calendar = pd.DatetimeIndex(sorted(set().union(*[d.index for d in data.values()])))
    calendar = calendar[calendar.day_of_week < 5]
    portfolios, fdms = {}, {}
    for name, weights in WEIGHTS.items():
        fdms[name] = yearly_fdm(rules, weights)
        forecasts = {}
        for m in MARKETS:
            f = combine(rules[m], weights, fdms[name])
            f.attrs["vol"] = raw[m].vol
            forecasts[m] = f
        portfolios[name] = forecasts
    long_only = {}
    for m in MARKETS:
        f = pd.Series(10.0, index=raw[m].index).where(raw[m].vol.notna())
        f.iloc[:MIN_HISTORY] = np.nan
        f.attrs["vol"] = raw[m].vol
        long_only[m] = f
    portfolios["always_long"] = long_only
    return data, costs, calendar, portfolios, scalars, fdms


def run():
    data, costs, calendar, portfolios, scalars, fdms = build()
    runs = {name: simulate(data, f, costs, calendar) for name, f in portfolios.items()}
    stressed = simulate(
        data, portfolios["combined"], costs, calendar, spread_multiple=2
    )
    summary, annual, markets = [], [], []
    bench = runs["always_long"]["pnl"].sum(axis=1)
    for name, result in [*runs.items(), ("combined_double_spread", stressed)]:
        total = result["pnl"].sum(axis=1)
        for window, (a, b) in {
            "primary_2013_2024": PRIMARY,
            "full_history": (total.ne(0).idxmax(), PRIMARY[1]),
        }.items():
            r = total.loc[a:b]
            primary = window.startswith("primary")
            row = {"portfolio": name, "window": window, **stats(r, primary)}
            row["costs"] = float(result["costs"].sum(axis=1).loc[a:b].sum())
            if name != "always_long":
                row.update(alpha_regression(r.to_numpy(), bench.loc[a:b].to_numpy()))
            summary.append(row)
        for year, value in total.groupby(total.index.year).sum().items():
            annual.append({"portfolio": name, "year": year, "return": value})
        if name in WEIGHTS:
            part = result["pnl"].loc[PRIMARY[0] : PRIMARY[1]]
            for m in MARKETS:
                x = part[m]
                sd = x.std()
                markets.append(
                    {
                        "portfolio": name,
                        "market": m,
                        "return_contribution": x.sum(),
                        "cost": result["costs"][m].loc[PRIMARY[0] : PRIMARY[1]].sum(),
                        "sharpe": x.mean() / sd * ANNUAL if sd > 0 else np.nan,
                    }
                )
    rounding = []
    for capital in (1_000_000, 10_000_000):
        result = simulate(
            data, portfolios["combined"], costs, calendar, capital, rounding=True
        )
        r = result["pnl"].sum(axis=1).loc[PRIMARY[0] : PRIMARY[1]]
        rounding.append(
            {
                "capital_gbp": capital,
                "annual_return": r.mean() * 252,
                "sharpe": r.mean() / r.std() * ANNUAL,
                "share_of_days_flat": float(
                    (result["positions"].loc[r.index].abs().sum(axis=1) == 0).mean()
                ),
            }
        )
    summary = pd.DataFrame(summary)
    primary = summary[
        (summary.portfolio == "combined") & (summary.window == "primary_2013_2024")
    ].iloc[0]
    double = summary[
        (summary.portfolio == "combined_double_spread")
        & (summary.window == "primary_2013_2024")
    ].iloc[0]
    checks = {
        "sharpe_positive": bool(primary.sharpe > 0),
        "newey_west": bool(primary.nw_p < 0.05),
        "bootstrap": bool(all(primary[f"bootstrap_p_{b}"] < 0.05 for b in (5, 10, 20))),
        "deflated_sharpe_10": bool(primary.deflated_sharpe_10 >= 0.95),
        "double_spread_positive": bool(double.total_return > 0),
        "positive_without_best_year": bool(primary.ex_best_year > 0),
    }
    checks["profitable"] = all(checks.values())
    checks["alpha"] = bool(primary.alpha_p < 0.05 and primary.alpha_annual > 0)
    diagnostics = scalars.add_prefix("scalar_").join(
        pd.DataFrame(fdms).add_prefix("fdm_")
    )
    diagnostics = diagnostics.join(runs["combined"]["idm"]).rename_axis("year")
    tables = {
        "summary": summary,
        "annual": pd.DataFrame(annual),
        "markets": pd.DataFrame(markets),
        "rounding": pd.DataFrame(rounding),
        "diagnostics": diagnostics.reset_index(),
        "verdict": pd.DataFrame([checks]),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        table.to_csv(OUT / f"{name}.csv", index=False)
    return tables


if __name__ == "__main__":
    run()
