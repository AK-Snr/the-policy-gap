"""Trend in monthly 10-year rates: develop on used countries, test on unseen ones.

See WORLD_TREND_PROTOCOL.md. Yields and economic releases come from the OECD,
stay in data/raw and are verified against world_trend_inputs.json.
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
from itertools import product

import numpy as np
import pandas as pd
from scipy.stats import norm

from policy_gap import carry_trend as ct
from policy_gap import economic_trend as et
from policy_gap.term_models import deflated_sharpe

RAW = ct.ROOT / "data/raw"
DIGESTS = ct.ROOT / "research/strengthening/world_trend_inputs.json"
OUT = ct.ROOT / "outputs/world_trend"
DEVELOPMENT = ["USA", "DEU", "FRA", "GBR", "ITA", "JPN", "CAN", "ESP", "CHE", "KOR"]
TEST = [
    "AUS",
    "NZL",
    "SWE",
    "NOR",
    "CHL",
    "COL",
    "CZE",
    "HUN",
    "ISR",
    "MEX",
    "POL",
    "ROU",
    "ZAF",
]
LOW_COST = {*DEVELOPMENT, "AUS", "NZL", "SWE", "NOR"}
START = pd.Period("1990-01", "M")
SECOND_HALF = pd.Period("2007-01", "M")
DEVELOPMENT_END = pd.Period("2024-03", "M")
SINCE_FAILED_TEST = pd.Period("2013-01", "M")
HORIZONS = (3, 6, 12)
SPAN = 24
VOL_FLOOR = 0.5
TARGET = 0.10
SIGNAL_SETS = {
    "trend": ("trend",),
    "trend_carry": ("trend", "carry"),
    "trend_economic": ("trend", "economic"),
    "trend_large_economic": ("trend", "large_economic"),
    "all_three": ("trend", "carry", "economic"),
}
SIZINGS = ("separate", "risk_controlled", "joint_kelly")


# Inputs.


def input_files() -> list[str]:
    countries = [c for c in [*DEVELOPMENT, *TEST] if c != "ROU"]
    return [
        "world_rates/long_monthly.csv",
        *(f"economic_trend/{c}.csv" for c in sorted(countries)),
    ]


def verify() -> None:
    known = json.loads(DIGESTS.read_text())
    for name in input_files():
        digest = hashlib.sha256((RAW / name).read_bytes()).hexdigest()
        if known.get(name) != digest:
            raise ValueError(f"Checksum mismatch for {name}")


def load_yields(countries, end=None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """10-year and 3-month yields. Short gaps carry the last value forward."""
    frame = pd.read_csv(RAW / "world_rates/long_monthly.csv")
    frame["month"] = pd.PeriodIndex(frame.TIME_PERIOD, freq="M")
    wide = frame.pivot(
        index="month", columns=["MEASURE", "REF_AREA"], values="OBS_VALUE"
    ).sort_index()
    long, short = (
        wide[m].reindex(columns=list(countries)).loc[:end] for m in ("IRLT", "IR3TIB")
    )
    known = long.notna()[::-1].cummax()[::-1] & short.notna()[::-1].cummax()[::-1]
    return long.ffill(limit=6).where(known), short.ffill(limit=6).where(known)


def economic(country: str) -> pd.Series:
    """The earlier study's score by the month in which it can be used."""
    parts = {}
    for (measure, freq), rows in et.load_releases(country).groupby(["MEASURE", "FREQ"]):
        values = et.measure_trend(rows, measure, freq)
        parts[measure] = (
            parts[measure].combine_first(values) if measure in parts else values
        )
    parts = pd.DataFrame(parts).reindex(columns=["CP", "PRVM", "UNEMP"])
    growth = parts[["PRVM", "UNEMP"]].mean(axis=1)
    score = -pd.DataFrame({"inflation": parts.CP, "growth": growth}).mean(axis=1)
    score.index = pd.PeriodIndex(score.index, freq="M") + 1
    return score.sort_index()


# Returns and signals. Tables have months as rows and countries as columns.


def duration(yields):
    y = yields / 100
    flat = y.abs() < 1e-6
    safe = y.where(~flat, 1e-6)
    return (1 - (1 + safe) ** -10) / safe


def bond_returns(long: pd.DataFrame, short: pd.DataFrame) -> pd.DataFrame:
    """Financed monthly return of a 10-year par bond, in points of price."""
    before = long.shift()
    new = long / 100
    price = duration(long) * before / 100 + (1 + new) ** -10 - 1
    return 100 * price + (before - short.shift()) / 12


def volatility(returns: pd.DataFrame) -> pd.DataFrame:
    squares = (returns**2).ewm(span=SPAN, min_periods=SPAN).mean()
    return np.sqrt(squares).where(returns.notna()).clip(lower=VOL_FLOOR)


def signals(long, short, returns, vol, scores) -> dict[str, pd.DataFrame]:
    parts = [
        (returns.rolling(k).sum() / (vol * math.sqrt(k))).clip(-2, 2) for k in HORIZONS
    ]
    trend = sum(parts) / len(parts)
    carry = ((long - short) / (vol * math.sqrt(12)) / 0.5).clip(-2, 2)
    score = pd.DataFrame(scores).reindex(index=long.index, columns=long.columns)
    score = score.clip(-2, 2)
    return {
        "trend": trend,
        "carry": carry.where(trend.notna()),
        "economic": score.where(trend.notna()),
        "large_economic": score.where((score.abs() >= 1) | score.isna(), 0.0).where(
            trend.notna()
        ),
    }


def combine(parts: dict[str, pd.DataFrame], names) -> pd.DataFrame:
    """Equal-weight mean of the signals a country has. Trend is required."""
    total = sum(parts[n].fillna(0) for n in names)
    count = sum(parts[n].notna().astype(int) for n in names)
    return (total / count.where(count > 0)).where(parts["trend"].notna())


# Positions and accounting.


def average_correlation(returns: pd.DataFrame) -> pd.Series:
    """Mean pairwise correlation over the past 60 months."""
    out = {}
    for i, month in enumerate(returns.index):
        window = returns.iloc[max(0, i - 59) : i + 1]
        matrix = window.corr(min_periods=SPAN).to_numpy()
        pairs = matrix[np.triu_indices(len(matrix), 1)]
        pairs = pairs[np.isfinite(pairs)]
        out[month] = float(np.clip(pairs.mean(), 0, 0.95)) if len(pairs) else 0.5
    return pd.Series(out)


def risk_weights(forecast: np.ndarray, rho: float, sizing: str) -> np.ndarray:
    """Annual risk by country as a share of capital."""
    f = np.nan_to_num(forecast)
    n = int(np.isfinite(forecast).sum())
    if n == 0 or not f.any():
        return np.zeros(len(f))
    if sizing == "separate":
        return f * TARGET / n / math.sqrt(rho + (1 - rho) / n)
    if sizing == "joint_kelly":
        common = rho * f.sum() / (1 + (n - 1) * rho)
        f = np.where(np.isfinite(forecast), (f - common) / (1 - rho), 0.0)
    risk = math.sqrt((1 - rho) * (f @ f) + rho * f.sum() ** 2)
    return f * TARGET / risk if risk > 1e-12 else np.zeros(len(f))


def costs_bp(countries) -> pd.Series:
    return pd.Series({c: 1.0 if c in LOW_COST else 3.0 for c in countries})


def simulate(forecast, returns, vol, rho, yields, sizing, cost_multiple=1.0) -> dict:
    """A signal from month t earns month t+2, after trading through month t+1."""
    risk = np.array(
        [
            risk_weights(row, rho[month], sizing)
            for month, row in zip(forecast.index, forecast.to_numpy(), strict=True)
        ]
    )
    risk = pd.DataFrame(risk, index=forecast.index, columns=forecast.columns)
    position = (risk / (vol * math.sqrt(12) / 100)).fillna(0)
    traded = position.diff().abs().fillna(position.abs())
    spread = duration(yields).ffill() * costs_bp(forecast.columns) / 10_000
    paid = (traded * spread * cost_multiple).fillna(0).shift(2)
    earned = position.shift(2) * returns / 100
    return {"pnl": earned.fillna(0) - paid.fillna(0), "costs": paid, "risk": risk}


def panel(forecast, returns, vol) -> pd.DataFrame:
    """Forecasts beside the returns they predict, dated by the return month."""
    change = returns.shift(-2)
    table = pd.DataFrame(
        {
            "forecast": 10 * forecast.stack(),
            "change": change.stack(),
            "z": (change / vol).stack(),
        }
    ).dropna()
    table.index.names = ["month", "country"]
    table = table.reset_index()
    table["date"] = (table.month + 2).dt.to_timestamp()
    return table.assign(sessions=21)


# Statistics.


def stats(r: pd.Series) -> dict:
    x = r.to_numpy()
    mean, error = ct.newey_west(x, 3)
    years = r.groupby(r.index.year).sum()
    wealth = np.r_[0, x.cumsum()]
    out = {
        "start": str(r.index[0]),
        "end": str(r.index[-1]),
        "months": len(r),
        "annual_return": 12 * mean,
        "annual_volatility": x.std(ddof=1) * math.sqrt(12),
        "sharpe": mean / x.std(ddof=1) * math.sqrt(12),
        "max_drawdown": float((np.maximum.accumulate(wealth) - wealth).max()),
        "nw_p": float(1 - norm.cdf(mean / error)),
        "total_return": x.sum(),
        "best_year": int(years.idxmax()),
        "best_year_share": years.max() / x.sum() if x.sum() > 0 else np.nan,
        "ex_best_year": x.sum() - years.max(),
        "worst_year": int(years.idxmin()),
        "worst_year_return": years.min(),
    }
    for trials in (10, 100):
        out[f"deflated_sharpe_{trials}"] = deflated_sharpe(x, trials)["deflated_sharpe"]
    return out


def sharpe(r: pd.Series) -> float:
    return float(r.mean() / r.std() * math.sqrt(12))


def prepare(countries, end=None) -> dict:
    long, short = load_yields(countries, end)
    returns = bond_returns(long, short)
    vol = volatility(returns)
    scores = {c: economic(c) for c in countries if c != "ROU"}
    return {
        "yields": long,
        "returns": returns,
        "vol": vol,
        "rho": average_correlation(returns),
        "signals": signals(long, short, returns, vol, scores),
    }


def trade(data, forecast, sizing, cost_multiple=1.0) -> dict:
    return simulate(
        forecast,
        data["returns"],
        data["vol"],
        data["rho"],
        data["yields"],
        sizing,
        cost_multiple,
    )


# Development.


def choose(table: pd.DataFrame) -> pd.Series:
    """Best worse-half Sharpe, preferring simpler versions within 0.05."""
    close = table[table.worse_half >= table.worse_half.max() - 0.05].copy()
    close["order"] = close.sizing.map(SIZINGS.index)
    return close.sort_values(
        ["signal_count", "order", "worse_half"], ascending=[True, True, False]
    ).iloc[0]


def develop() -> pd.DataFrame:
    verify()
    data = prepare(DEVELOPMENT, DEVELOPMENT_END)
    rows = []
    for name, sizing in product(SIGNAL_SETS, SIZINGS):
        forecast = combine(data["signals"], SIGNAL_SETS[name])
        r = trade(data, forecast, sizing)["pnl"].sum(axis=1).loc[START:]
        first = sharpe(r[r.index < SECOND_HALF])
        second = sharpe(r[r.index >= SECOND_HALF])
        calls = panel(forecast, data["returns"], data["vol"])
        calls = calls[calls.month + 2 >= START]
        accuracy = et.accuracy(calls, "forecast")
        rows.append(
            {
                "signals": name,
                "sizing": sizing,
                "signal_count": len(SIGNAL_SETS[name]),
                "first_half": first,
                "second_half": second,
                "worse_half": min(first, second),
                **stats(r),
                "accuracy": accuracy["accuracy"],
                "accuracy_large_moves": accuracy["accuracy_large_moves"],
            }
        )
    table = pd.DataFrame(rows)
    chosen = choose(table)
    table["chosen"] = table.index == chosen.name
    OUT.mkdir(parents=True, exist_ok=True)
    table.to_csv(OUT / "development.csv", index=False, float_format="%.10g")
    return table


if __name__ == "__main__":
    if sys.argv[1:] == ["develop"]:
        develop()
    else:
        raise SystemExit("Use: python -m policy_gap.world_trend develop")
