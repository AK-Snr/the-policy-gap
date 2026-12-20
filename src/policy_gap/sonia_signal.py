"""A rates-only model of repricing in sterling overnight forwards."""

from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from policy_gap.forecast_log import (
    CURVE_FILES,
    ROOT,
    parse_curves,
    read_bank_rate,
    sha256,
)
from policy_gap.sterling_model import rates
from policy_gap.strengthening_market import third_wednesday
from policy_gap.term_models import HORIZON, Curves, quarterly_start

REFERENCE = ROOT / "data/raw/sterling/2026-12-20"
RAW = ROOT / "data/raw/sonia_signal"
SPEC = ROOT / "research/strengthening/sonia_signal_inputs.json"
OUT = ROOT / "outputs/sonia_signal"
PROTOCOL = SPEC.with_name("SONIA_SIGNAL_PROTOCOL.md")
DELAY = 2


def validate():
    for name, expected in json.loads(SPEC.read_text())["files"].items():
        if sha256((ROOT / name).read_bytes()) != expected:
            raise ValueError(f"SONIA source mismatch: {name}")


def gilt_series(path: Path, kind: str, tenor: float):
    chunks = []
    with zipfile.ZipFile(path) as archive:
        for member in archive.namelist():
            if kind not in member or not any(
                y in member for y in ("2005", "2016", "2025", "current month")
            ):
                continue
            sheet = pd.read_excel(
                io.BytesIO(archive.read(member)),
                sheet_name="4. spot curve",
                header=None,
            )
            pos = np.flatnonzero(np.isclose(sheet.iloc[3, 1:].astype(float), tenor))
            if len(pos) != 1:
                raise ValueError(f"Ambiguous {tenor}Y column in {member}")
            dates = pd.to_datetime(sheet.iloc[5:, 0], errors="coerce")
            values = pd.to_numeric(sheet.iloc[5:, pos[0] + 1], errors="coerce")
            series = pd.Series(values.to_numpy(), index=dates)
            chunks.append(series.loc[series.index.notna()].dropna())
    panel = pd.concat(chunks).sort_index()
    if not panel.index.is_unique:
        raise ValueError(f"Duplicate {kind} observations")
    return panel


def treasury(paths):
    parts = []
    for path in paths:
        rows = pd.read_csv(path, usecols=["Date", "2 Yr"])
        dates = pd.to_datetime(rows.Date, format="%m/%d/%Y")
        if not (dates.dt.year == int(path.stem.split("_")[1])).all():
            raise ValueError("Wrong Treasury calendar year")
        parts.append(pd.Series(rows["2 Yr"].to_numpy(), index=dates))
    series = pd.concat(parts).dropna().sort_index()
    if not series.index.is_unique or not np.isfinite(series).all():
        raise ValueError("Invalid US yield observations")
    return series


def inputs():
    validate()
    curves = Curves(parse_curves([REFERENCE / name for name in CURVE_FILES]))
    bank = read_bank_rate(REFERENCE / "bank_rate.csv")
    series = {"us": treasury(sorted(RAW.glob("us_*.csv")))}
    for name, kind, tenor in (("uk", "Nominal", 2.0), ("inflation", "Inflation", 5.0)):
        series[name] = pd.concat(
            [
                gilt_series(path, kind, tenor)
                for path in (
                    RAW / f"glc{kind.lower()}.zip",
                    REFERENCE / "latest_curves.zip",
                )
            ]
        )
    return curves, bank, align(series, curves.dates)


def align(series, dates):
    panel = pd.DataFrame(index=dates)
    for name, value in series.items():
        if not value.index.is_unique or not value.index.is_monotonic_increasing:
            raise ValueError("Invalid series chronology")
        panel[name] = value.reindex(
            dates, method="ffill", tolerance=pd.Timedelta(days=7)
        )
    if not np.isfinite(panel).all().all():
        raise ValueError(f"Stale yield signals: {panel.isna().sum().to_dict()}")
    return panel


def nearest(dates):
    months = pd.date_range(
        dates.min() - pd.Timedelta(days=120),
        dates.max() + pd.Timedelta(days=220),
        freq="QS-MAR",
    )
    quarters = pd.DatetimeIndex([third_wednesday(d.strftime("%Y%m")) for d in months])
    return quarters.take(
        quarters.get_indexer(dates + pd.Timedelta(days=91), method="nearest")
    )


def dated_panel(curves):
    """Dated ACT/365 forwards in percent, including a separate future label."""
    rows = []
    starts = nearest(curves.dates)
    for i, start in enumerate(starts):
        maturity = quarterly_start(start)
        level = curves.forward(i, start, maturity)
        change = (
            np.nan if i == 0 else 100 * (curves.forward(i - 1, start, maturity) - level)
        )
        entry = i + DELAY
        exit_day = entry + HORIZON
        target = np.nan
        if exit_day < len(starts):
            target = 100 * (
                curves.forward(entry, start, maturity)
                - curves.forward(exit_day, start, maturity)
            )
        rows.append((start, maturity, level, change, target))
    return pd.DataFrame(
        rows,
        index=curves.dates,
        columns=["start", "end", "quarter_pct", "rise_price_bp", "realised"],
    )


def pressure(series):
    """Positive means falling yields. All tenors use their own past volatility."""
    daily = series.diff()
    risk = daily.ewm(halflife=35, min_periods=63).std().clip(lower=0.001)
    return sum(np.tanh(-series.diff(h) / (risk * np.sqrt(h))) for h in (10, 21, 63)) / 3


def adaptive(x, y, prior, lag):
    """Predict from matured innovations. One full window has one unit of weight."""
    if lag < HORIZON or len(y) != len(x) or len(prior) != len(x):
        raise ValueError("Bad forecast dimensions")
    output = np.full(len(y), np.nan)
    decay = np.exp2(-1 / np.array([126.0, 504.0]))
    p = x.shape[1]
    gram = np.zeros((2, p, p))
    rhs = np.zeros((2, p))
    count = 0
    ready = np.isfinite(x).all(axis=1) & np.isfinite(prior)
    penalty = 12 * np.eye(p)
    for i in range(len(y)):
        j = i - lag
        gram *= decay[:, None, None]
        rhs *= decay[:, None]
        if j >= 0 and ready[j] and np.isfinite(y[j]):
            residual = np.clip(y[j] - prior[j], -2.5, 2.5)
            gram += np.outer(x[j], x[j]) / HORIZON
            rhs += x[j] * residual / HORIZON
            count += 1
        if count >= 252 and ready[i]:
            beta = np.linalg.solve(gram + penalty, rhs[..., None])[:, :, 0].mean(axis=0)
            output[i] = np.clip(prior[i] + x[i] @ beta, -0.5, 0.5)
    return output


def forecasts(curves, bank, external):
    idx = curves.dates
    if not idx.equals(external.index):
        raise ValueError("Signal dates are not aligned")
    old = rates(curves, bank)
    q = dated_panel(curves)
    out = q[["start", "end", "quarter_pct"]].copy()
    out["previous"] = old.sonia_fall
    out["policy"] = bank.loc[idx]
    out["regime"] = np.sign(
        out.policy
        - bank.reindex(idx - pd.Timedelta(days=91), method="ffill").to_numpy()
    )
    out["forward_bp"] = old.forward_bp
    local = pressure(old.forward_bp / 100)
    cycle = (out.policy.diff(63) / 0.5).clip(-1, 1)
    gap = np.tanh((old.forward_bp - 100 * out.policy) / 50)
    slope = np.tanh((old.forward_bp - old.bank_bp - old.ois_change) / 15)
    uk, us, inf = (pressure(external[key]) for key in ("uk", "us", "inflation"))
    world = (uk + us + inf) / 3
    for label, actual, lag in (
        ("original", old.sonia_actual, HORIZON),
        ("matched", q.realised, HORIZON + DELAY),
    ):
        if label == "original":
            daily = np.array(
                [np.nan]
                + [
                    old.forward_bp.iloc[i - 1]
                    - 100
                    * curves.forward(
                        i, d + pd.Timedelta(days=91), d + pd.Timedelta(days=182)
                    )
                    for i, d in enumerate(idx[:-1], start=1)
                ]
            )
            daily = pd.Series(daily, index=idx)
        else:
            daily = q.rise_price_bp
        risk = daily.ewm(halflife=35, min_periods=63).std().clip(lower=0.5) * np.sqrt(
            HORIZON
        )
        out[f"{label}_actual"] = actual
        out[f"{label}_risk"] = risk
        recent = np.tanh(daily.rolling(21).sum() / risk)
        internal = [
            np.ones(len(idx)),
            local,
            recent,
            cycle,
            gap,
            slope,
            gap * abs(local),
            cycle * abs(gap),
        ]
        extra = [uk, us, inf, world * abs(local), gap * abs(world)]
        for name, terms, prior in (
            ("local", internal, 0.10 * local + 0.05 * recent),
            (
                "model",
                internal + extra,
                0.10 * local + 0.05 * recent + 0.08 * uk + 0.07 * us + 0.05 * inf,
            ),
        ):
            pred = adaptive(
                np.column_stack(terms),
                (actual / risk).to_numpy(),
                prior.to_numpy(),
                lag,
            )
            out[f"{label}_{name}"] = pred * risk
        point = out[f"{label}_model"]
        known = ((actual - point) / risk).shift(lag).rolling(756, min_periods=252)
        for suffix, quantile in (("low", 0.1), ("high", 0.9)):
            out[f"{label}_{suffix}"] = point + known.quantile(quantile) * risk
    return out
