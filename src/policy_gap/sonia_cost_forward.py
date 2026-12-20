"""Timestamp the new SONIA forecast and track future ICE settlements."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from policy_gap.sonia_book import HURDLE
from policy_gap.sonia_cost import forecast
from policy_gap.sonia_monitor import (
    MONITOR,
    REPORT,
    append,
    ledger,
    revision,
    sha256,
)
from policy_gap.sonia_settlements import marks
from policy_gap.sonia_signal import DELAY, HORIZON, ROOT
from policy_gap.sterling import digest, save

LEDGER = ROOT / "research/strengthening/sonia_cost_forward.jsonl"
PROTOCOL = ROOT / "research/strengthening/SONIA_COST_PROTOCOL.md"
PRICE_DIR = ROOT / "data/raw/sonia_ice_irm/forward"
STOP_UNTIL = PRICE_DIR / "retry_after"


def model_revision():
    return digest(
        {
            "source": sha256(Path(__file__).with_name("sonia_cost.py").read_bytes()),
            "protocol": sha256(PROTOCOL.read_bytes()),
            "base": revision(),
        }
    )


def get_marks(day, now):
    path = PRICE_DIR / f"{day.date()}-sim.zip"
    if path.exists():
        return marks(path, day)
    if STOP_UNTIL.exists() and now < pd.Timestamp(STOP_UNTIL.read_text().strip()):
        return {}
    url = (
        f"https://www.ice.com/publicdocs/irm_files/iceu/sim/{day:%Y/%m}/"
        f"LIF{day:%m%d}F_SIM.csv.zip"
    )
    try:
        response = requests.get(url, timeout=20)
    except requests.RequestException:
        return {}
    if response.status_code == 429:
        delay = response.headers.get("Retry-After", "3600")
        if delay.isdecimal():
            blocked = now + pd.Timedelta(seconds=int(delay))
        else:
            blocked = pd.to_datetime(delay, utc=True, errors="coerce")
        if pd.isna(blocked):
            blocked = now + pd.Timedelta(hours=1)
        PRICE_DIR.mkdir(parents=True, exist_ok=True)
        STOP_UNTIL.write_text(blocked.isoformat() + "\n")
        return {}
    if not response.ok:
        return {}
    if not response.content.startswith(b"PK"):
        raise ValueError(f"Invalid ICE response for {day.date()}")
    PRICE_DIR.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".part")
    temporary.write_bytes(response.content)
    prices = marks(temporary, day)
    temporary.replace(path)
    return prices


def outcomes(records, dates, now):
    due = []
    for record in records:
        recorded = pd.Timestamp(record["recorded"]).tz_convert("Europe/London")
        entry = dates.searchsorted(recorded.tz_localize(None).normalize(), side="right")
        exit_ = entry + HORIZON
        if exit_ < len(dates):
            due.append((record, dates[entry], dates[exit_]))
    settlements = {
        day: get_marks(day, now)
        for day in sorted({d for _, a, b in due for d in (a, b)})
    }
    result = []
    for r, a, b in due:
        contract = pd.Timestamp(r["start"])
        before = settlements[a].get(contract)
        after = settlements[b].get(contract)
        if before is not None and after is not None:
            result.append(
                (
                    r["recorded"],
                    a,
                    b,
                    contract,
                    100 * (after - before),
                    r["matched_model"],
                    r["previous_model_bp"],
                )
            )
    return pd.DataFrame(
        result,
        columns=[
            "recorded",
            "entry",
            "exit",
            "contract",
            "actual_bp",
            "forecast_bp",
            "revised_bp",
        ],
    ), len(due)


def update(curves, frame, hashes, now):
    model = forecast(curves, frame)
    lag = HORIZON + DELAY + 1
    risk = frame.matched_risk
    errors = (
        ((frame.matched_actual - model) / risk).shift(lag).rolling(756, min_periods=252)
    )
    data = frame.assign(
        matched_model=model,
        previous=frame.matched_model,
        matched_low=model + risk * errors.quantile(0.1),
        matched_high=model + risk * errors.quantile(0.9),
    )
    append(data, hashes, now, LEDGER, model_revision=model_revision())
    records = ledger(LEDGER)
    if not records:
        return
    scored, due = outcomes(records, curves.dates, now)
    save(scored, MONITOR / "exchange_scored.csv")
    r = records[-1]
    score_line = ""
    if len(scored):
        model_error = math.sqrt(np.mean((scored.forecast_bp - scored.actual_bp) ** 2))
        market_error = math.sqrt(np.mean(scored.actual_bp**2))
        score_line = (
            f" RMSE {model_error:.2f} bp, versus {market_error:.2f} bp for no change."
        )
    section = (
        "## Lower-turnover research candidate\n\n"
        f"Forecast for the quarter starting {r['start']} from curve dated {r['curve']}. "
        f"The model projects a {abs(r['matched_model']):.2f} bp rate "
        f"{'fall' if r['matched_model'] >= 0 else 'rise'}. "
        f"The weekly strategy uses a {HURDLE:.2f} bp entry threshold.\n\n"
        f"Distinct forecasts {len(records)}. Scored against exact-contract ICE "
        f"settlements {len(scored)} of {due} due.{score_line}\n"
    )
    temporary = REPORT.with_suffix(".cost-part")
    temporary.write_text(REPORT.read_text() + "\n" + section)
    temporary.replace(REPORT)
