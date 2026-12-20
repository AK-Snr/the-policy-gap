"""Sterling study inputs. Raw observations are kept outside version control."""

from __future__ import annotations

import html
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from policy_gap.forecast_log import (
    BANK_RATE,
    CURVE_FILES,
    ROOT,
    parse_curves,
    read_bank_rate,
    sha256,
)
from policy_gap.term_models import Curves

PRODUCTS = {"IGLT": 251806, "INXG": 251717, "SLXX": 251839}
BONDS = tuple(PRODUCTS)
ASSETS = (*BONDS, "SWDA", "SGLN")
RAW = ROOT / "data/raw/sterling"
FROZEN = ROOT / "research/strengthening/sterling_inputs.json"
DAY = "2026-12-20"


@dataclass
class Market:
    curves: Curves
    bank: pd.Series
    returns: pd.DataFrame
    cash: pd.Series
    checks: pd.DataFrame


def urls(day: str) -> dict[str, str]:
    stamp = pd.Timestamp(day, tz="UTC")
    sources = dict(
        CURVE_FILES,
        **{"bank_rate.csv": BANK_RATE.format(to=stamp.strftime("%d/%b/%Y"))},
    )
    # End exclusive. Only use completed days, including after the London close.
    end = stamp if day == DAY else stamp + pd.Timedelta(days=1)
    for ticker in ASSETS:
        sources[f"{ticker}.json"] = (
            f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}.L?"
            f"interval=1d&period1=1230768000&period2={int(end.timestamp())}&events=div%2Csplits"
        )
    for ticker, product in PRODUCTS.items():
        sources[f"{ticker}.html"] = (
            f"https://www.ishares.com/uk/individual/en/products/{product}/{ticker}"
        )
    return sources


def manifest(folder: Path) -> dict:
    return {
        "date": folder.name,
        "files": {
            name: {"source": url, "sha256": sha256((folder / name).read_bytes())}
            for name, url in urls(folder.name).items()
        },
    }


def fetch(folder: Path) -> None:
    """Do not replace an earlier capture or attach its date to a new request."""
    folder.mkdir(exist_ok=True, parents=True)
    for name, url in urls(folder.name).items():
        path = folder / name
        if path.exists():
            continue
        response = requests.get(
            url, headers={"User-Agent": "Mozilla/5.0 (PolicyGap research)"}, timeout=75
        )
        response.raise_for_status()
        payload = response.content
        if not payload.startswith(
            {".csv": b"DATE,", ".zip": b"PK", ".json": b"{"}.get(path.suffix, b"")
        ):
            raise ValueError(f"Unexpected data from {name}")
        if name.endswith(".html"):
            issuer(payload)
        temporary = path.with_suffix(".part")
        temporary.write_bytes(payload)
        temporary.replace(path)


def issuer(payload: bytes) -> tuple[pd.Series, pd.Series]:
    page = html.unescape(payload.decode(errors="replace")).replace(r"\"", '"')

    def field(name):
        marker = f'"{name}":'
        start = page.index(marker + "{") + len(marker)
        obj = json.JSONDecoder().raw_decode(page, start)[0]
        if not obj["fullName"].startswith("performance.") or obj["name"] != name:
            raise ValueError(f"Unexpected source field {name}")
        return obj

    def series(dates, values):
        index = pd.to_datetime(dates, format="%Y%m%d")
        result = pd.Series(values, index=index, dtype=float).sort_index()
        if not index.is_unique or not np.isfinite(result).all() or (result < 0).any():
            raise ValueError("Invalid issuer data")
        return result

    payout = series(field("exDate")["value"], field("totalDistribution")["value"])
    nav = field("performanceData")
    return payout, series(nav["asOfDate"], nav["value"])


def close_prices(payload: bytes, ticker: str) -> pd.Series:
    data = json.loads(payload)["chart"]["result"][0]
    meta = data["meta"]
    currency = "GBP" if ticker in BONDS else "GBp"
    if (meta["symbol"], meta["currency"], meta["dataGranularity"]) != (
        ticker + ".L",
        currency,
        "1d",
    ):
        raise ValueError(f"Unexpected instrument, currency or frequency for {ticker}")
    if data.get("events", {}).get("splits"):
        raise ValueError(f"Review split treatment for {ticker}")
    index = pd.to_datetime(data["timestamp"], unit="s", utc=True).tz_convert(
        "Europe/London"
    )
    quotes = pd.DataFrame(
        data["indicators"]["quote"][0], index=index.tz_localize(None).normalize()
    )
    if not quotes.index.is_unique or not quotes.index.is_monotonic_increasing:
        raise ValueError(f"Ambiguous dates for {ticker}")
    series = quotes.close.where((quotes.volume > 0) & (quotes.close > 0))
    return series.loc["2014":] / (100 if currency == "GBp" else 1)


def total_returns(prices: pd.Series, dividends: pd.Series) -> pd.Series:
    # A distribution over an excluded session still belongs to the incumbent holder.
    accrued = dividends.cumsum().reindex(prices.index, method="ffill").fillna(0)
    return (prices.diff() + accrued.diff()) / prices.shift()


def markets(folder: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    quotes = pd.DataFrame(
        {
            ticker: close_prices((folder / f"{ticker}.json").read_bytes(), ticker)
            for ticker in ASSETS
        }
    )
    prices = quotes.dropna()
    if (
        len(prices) < 1200
        or prices.index[0] > pd.Timestamp("2014-01-10")
        or prices.index.to_series().diff().max().days > 8
        or not np.isfinite(prices).all().all()
    ):
        raise ValueError("Incomplete price history")
    checks, returns = [], {}
    for ticker in ASSETS:
        item = {
            "asset": ticker,
            "unusable_quotes": int(quotes[ticker].isna().sum()),
            "sessions": len(prices),
            "last": str(prices.index[-1].date()),
        }
        if ticker in BONDS:
            dividends, nav = issuer((folder / f"{ticker}.html").read_bytes())
            if (prices.index[-1] - nav.index[-1]).days > 7:
                raise ValueError(f"Stale issuer data for {ticker}")
            series = total_returns(prices[ticker], dividends)
            # Compare accumulated relative wealth, allowing for close/NAV differences.
            common = prices.index.intersection(nav.index)
            if len(common) < len(prices) * 0.95:
                raise ValueError(f"Insufficient NAV coverage for {ticker}")
            ratio = (1 + series.fillna(0)).cumprod().loc[common] / nav.loc[common]
            deviation = (ratio / ratio.iloc[0] - 1).abs()
            item.update(
                distributions=int(
                    dividends.loc[prices.index[0] : prices.index[-1]].size
                ),
                nav_median_gap=float(deviation.median()),
                nav_max_gap=float(deviation.max()),
            )
            if deviation.median() > 0.03 or deviation.max() > 0.15:
                raise ValueError(f"Investigate income or units for {ticker}: {item}")
        else:
            series = prices[ticker].pct_change()
        returns[ticker] = series
        checks.append(item)
    frame = pd.DataFrame(returns).iloc[1:]
    if not np.isfinite(frame).all().all() or frame.abs().max().max() > 0.25:
        raise ValueError("Extreme or missing return requires review")
    return frame, pd.DataFrame(checks)


def cash_returns(bank: pd.Series, dates: pd.DatetimeIndex) -> pd.Series:
    """Accrue each calendar day using the then-effective rate, in percent."""
    if bank.index.min() > dates.min() or (dates.max() - bank.index.max()).days > 7:
        raise ValueError("Insufficient cash history")
    days = pd.date_range(dates.min(), dates.max(), freq="D")
    daily = (bank.reindex(days, method="ffill") - 0.25) / 36500
    return (1 + daily).cumprod().shift(fill_value=1).loc[dates].pct_change().fillna(0)


def load(folder: Path, expected: dict) -> Market:
    if manifest(folder) != expected:
        raise ValueError("Sterling input manifest mismatch")
    returns, checks = markets(folder)
    frame = parse_curves([folder / name for name in CURVE_FILES])
    bank = read_bank_rate(folder / "bank_rate.csv")
    if not bank.index.is_unique or not np.isfinite(bank).all():
        raise ValueError("Invalid Bank Rate series")
    # Discard unmatched trailing observations, never fill an internal gap.
    last = min(bank.index.max(), frame.date.max(), pd.Timestamp(folder.name))
    curves = Curves(frame.loc[frame.date <= last])
    reference = bank.loc[curves.dates.min() : last]
    if (
        not curves.dates.equals(reference.index)
        or curves.dates[0] != pd.Timestamp("2009-01-02")
        or curves.dates.to_series().diff().max().days > 7
    ):
        raise ValueError("Mismatched OIS and Bank Rate calendars")
    if (
        returns.index.max() > pd.Timestamp(folder.name)
        or abs((returns.index.max() - last).days) > 7
    ):
        raise ValueError("Mismatched market vintage")
    return Market(curves, bank, returns, cash_returns(bank, returns.index), checks)
