"""Named contracts, audited price observations and a delayed-entry event study."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

SONIA_POINT_VALUE = 2_500
SONIA_STANDARD_TICK = 0.005
EVENT_START = pd.Timestamp("2024-11-27")
EVENT_END = pd.Timestamp("2026-11-24")


def event_sessions(
    event: str, sessions: pd.DatetimeIndex
) -> tuple[pd.Timestamp, pd.Timestamp, pd.Timestamp] | None:
    event_day = (
        pd.Timestamp(event).tz_convert("Europe/London").tz_localize(None).normalize()
    )
    before = sessions[sessions < event_day]
    return (
        (before[-2], before[-1], event_day)
        if event_day in sessions and len(before) >= 2
        else None
    )


def third_wednesday(month: str) -> pd.Timestamp:
    first = pd.to_datetime(str(month), format="%Y%m")
    return first + pd.Timedelta(days=(2 - first.day_of_week) % 7 + 14)


def audited_bars(payload: dict, contract_id: int) -> pd.DataFrame:
    numeric = ["open", "high", "low", "close", "volume"]
    f = pd.DataFrame({key: payload[key] for key in ["time", *numeric]})
    f[numeric] = f[numeric].apply(pd.to_numeric, errors="coerce")
    dates = pd.to_datetime(f.time, utc=True, errors="coerce", format="mixed")
    f["session_date"] = dates.dt.tz_convert("Europe/London").dt.strftime("%Y-%m-%d")
    good_prices = np.isfinite(f[numeric]).all(axis=1) & (f[numeric[:4]] > 0).all(axis=1)
    tolerance = 1e-8
    ordered = (f.high + tolerance >= f[["open", "close", "low"]].max(axis=1)) & (
        f.low - tolerance <= f[["open", "close", "high"]].min(axis=1)
    )
    f["exception"] = np.select(
        [
            dates.isna(),
            f.session_date.duplicated(keep=False),
            ~good_prices,
            ~ordered,
            f.volume <= 0,
        ],
        [
            "invalid_timestamp",
            "duplicate_session",
            "invalid_fields",
            "ohlc_inconsistent",
            "nonpositive_reported_volume",
        ],
        default="",
    )
    f["eligible_bar"] = f.exception.eq("")
    f["contract_id"] = contract_id
    f["source"] = payload.get("source")
    f["delay_seconds"] = payload.get("delayed")
    return f


def broker_evidence(raw: Path) -> dict[str, pd.DataFrame]:
    quotes = json.loads((raw / "broker_quotes.json").read_text())
    contracts = []
    for family, filename, multiplier in (
        ("long_gilt", "long_gilt_contracts.json", 1000),
        ("sonia_3m", "sonia_contracts.json", SONIA_POINT_VALUE),
    ):
        for contract in json.loads((raw / filename).read_text())["contracts"]:
            contracts.append(
                {**contract, "family": family, "gbp_per_price_point": multiplier}
            )
    registry = pd.DataFrame(contracts).drop(columns="symbol")
    if registry.contract_id_ex.duplicated().any() or set(quotes) - set(
        registry.contract_id_ex
    ):
        raise ValueError("Broker snapshot could not be attributed to named contracts")
    rows = []
    for c in registry.itertuples():
        if c.contract_id_ex not in quotes:
            continue
        quote = quotes[c.contract_id_ex]
        sides = quote.get("bid-ask") or {}
        bid, ask = sides.get("bid"), sides.get("ask")
        quote_status = (quote.get("top-status") or {}).get("status", "UNKNOWN")
        valid = (
            bid is not None
            and ask is not None
            and np.isfinite([bid, ask]).all()
            and 0 < bid <= ask
        )
        spread = round(float(ask - bid), 10) if valid else np.nan
        rows.append(
            {
                "contract_id": c.contract_id,
                "exchange": c.exchange,
                "family": c.family,
                "contract_month": c.contract_month,
                "last_trading_date": c.last_trading_date,
                "bid": bid,
                "ask": ask,
                "bid_size": sides.get("bid_size"),
                "ask_size": sides.get("ask_size"),
                "spread_price_points": spread,
                "spread_gbp_one_contract": spread * c.gbp_per_price_point,
                "status": quote_status,
                "valid_non_crossed": valid,
                "bid_ask_timestamp": None,
                "last_trade_timestamp": (quote.get("last") or {}).get("ts"),
                "executable_quote_certified": False,
                "reason": "quote_timestamp_and_fills_unverified",
            }
        )
    histories = []
    for path in sorted(raw.glob("history_*.json")):
        contract_id = int(path.stem.removeprefix("history_"))
        if contract_id not in set(registry.contract_id):
            raise ValueError(
                f"Contract history without verified identity: {contract_id}"
            )
        histories.append(audited_bars(json.loads(path.read_text()), contract_id))
    if not histories or not rows:
        raise ValueError("Broker research cache is missing")
    bars = pd.concat(histories, ignore_index=True)
    coverage = (
        bars.groupby("contract_id")
        .agg(
            bars=("time", "size"),
            eligible_bars=("eligible_bar", "sum"),
            first_session=("session_date", "min"),
            last_session=("session_date", "max"),
        )
        .reset_index()
        .merge(
            registry[["contract_id", "family", "contract_month", "exchange"]],
            on="contract_id",
        )
    )
    coverage["ineligible_bars"] = coverage.bars - coverage.eligible_bars
    return {
        "broker_quote_audit": pd.DataFrame(rows),
        "broker_contract_registry": registry,
        "broker_historical_bars": bars,
        "broker_coverage": coverage,
        "broker_bar_exceptions": bars[~bars.eligible_bar].copy(),
    }


def sonia_event_study(
    bars: pd.DataFrame,
    contracts: pd.DataFrame,
    decisions: pd.DataFrame,
    predictions: pd.DataFrame,
    sessions: pd.DatetimeIndex,
    bank: pd.DataFrame,
    *,
    information_set: str = "archived_decision_forecast",
) -> dict[str, pd.DataFrame]:
    """Use T−2 information, T−1 historical close and meeting-day close."""
    # The calendar and fixed expiry rule determine the contract. Price coverage
    # cannot cause a switch to a different expiry.
    curve = contracts[contracts.family == "sonia_3m"].copy()
    curve["accrual_start"] = curve.contract_month.map(third_wednesday)
    curve = curve.sort_values("accrual_start")
    sessions = pd.DatetimeIndex(sessions).normalize().sort_values().unique()
    prices = bars[bars.eligible_bar].set_index(["contract_id", "session_date"]).close
    rate = bank.assign(date=pd.to_datetime(bank.DATE, format="%d %b %Y")).sort_values(
        "date"
    )
    forecasts = predictions.set_index("event")
    if not forecasts.index.is_unique:
        raise ValueError("Expected one model forecast for each event")
    audit, trades = [], []
    for decision in decisions.sort_values("event").itertuples():
        event = pd.Timestamp(decision.event)
        event_day = event.tz_convert("Europe/London").tz_localize(None).normalize()
        if not EVENT_START <= event_day <= EVENT_END:
            continue
        row = {
            "event": decision.event,
            "session_date": event_day.date().isoformat(),
            "information_set": information_set,
        }
        window = event_sessions(decision.event, sessions)
        if window is None:
            audit.append({**row, "reason": "session_calendar_unavailable"})
            continue
        signal_day, entry_day, _ = window
        signal_cutoff = signal_day.tz_localize("UTC")
        row.update(
            {
                "signal_date": signal_day.date().isoformat(),
                "entry_date": entry_day.date().isoformat(),
            }
        )
        chosen = curve[curve.accrual_start > event_day].head(1)
        if chosen.empty:
            audit.append({**row, "reason": "no_deferred_contract"})
            continue
        contract_id = int(chosen.contract_id.iloc[0])
        row.update(
            {
                "contract_id": contract_id,
                "contract_month": chosen.contract_month.iloc[0],
            }
        )
        if decision.event not in forecasts.index:
            audit.append({**row, "reason": "archived_model_prediction_unavailable"})
            continue
        pred = forecasts.loc[decision.event]
        available = pd.to_datetime(
            [
                decision.feature_available_at,
                decision.latest_extra_feature_available_at,
                decision.growth_latest_available_at,
                pred.training_last_event,
            ],
            utc=True,
            format="mixed",
        )
        previous_rate = rate.loc[rate.date < signal_day, "IUDBEDR"]
        if (
            available.isna().any()
            or available.max() > signal_cutoff
            or previous_rate.empty
            or not np.isclose(previous_rate.iloc[-1], decision.prior_rate)
        ):
            audit.append(
                {**row, "reason": "features_labels_or_prior_rate_unavailable_at_signal"}
            )
            continue
        keys = [
            (contract_id, date)
            for date in (row["signal_date"], row["entry_date"], row["session_date"])
        ]
        missing = [key[1] for key in keys if key not in prices.index]
        if missing:
            audit.append(
                {
                    **row,
                    "reason": "missing_or_rejected_same_contract_bar",
                    "missing_sessions": ",".join(missing),
                }
            )
            continue
        mark, entry, exit_ = (float(prices.loc[key]) for key in keys)
        expected_move = 0.25 * (float(pred.hike) - float(pred.cut))
        implied = 100 - mark
        no_change_rate = decision.prior_rate - 0.05
        gap = no_change_rate + expected_move - implied
        baseline_gap = no_change_rate - implied
        direction = lambda g: -int(np.sign(g)) if abs(g) >= 0.05 - 1e-12 else 0
        model_direction = direction(gap)
        usable = {
            **row,
            "reason": "covered",
            "latest_prediction_input": available.max().isoformat(),
            "fair_value_rate_gap_bp": 100 * gap,
            "expected_bank_rate_move_bp": 100 * expected_move,
            "signal_close": mark,
            "entry_close": entry,
            "exit_close": exit_,
        }
        audit.append(usable)
        compare = {
            "policy_gap": model_direction,
            "no_change_gap": direction(baseline_gap),
            "expected_decision_sign": -int(np.sign(expected_move))
            if model_direction
            else 0,
            "matched_long": int(model_direction != 0),
            "matched_short": -int(model_direction != 0),
            "cash": 0,
        }
        for strategy, side in compare.items():
            gross = side * (exit_ - entry) * SONIA_POINT_VALUE
            for spread_ticks in (0, 1, 2, 4):
                costs = (
                    (2 + spread_ticks * SONIA_STANDARD_TICK * SONIA_POINT_VALUE)
                    if side
                    else 0
                )
                trades.append(
                    {
                        **usable,
                        "strategy": strategy,
                        "direction": side,
                        "spread_ticks": spread_ticks,
                        "gross_pnl_gbp": gross,
                        "cost_gbp": costs,
                        "net_pnl_gbp": gross - costs,
                        "grade": "EXCHANGE_CONTRACT_DAILY_MARKS_ASSUMED_EXECUTION_COSTS",
                    }
                )
    trades = pd.DataFrame(trades)
    if trades.empty:
        raise ValueError(
            "No named-contract announcement windows pass the declared coverage checks"
        )
    metrics = (
        trades.assign(active=trades.direction.ne(0))
        .groupby(["information_set", "strategy", "spread_ticks"])
        .agg(
            covered_events=("event", "size"),
            active_events=("active", "sum"),
            gross_pnl_gbp=("gross_pnl_gbp", "sum"),
            net_pnl_gbp=("net_pnl_gbp", "sum"),
            costs_gbp=("cost_gbp", "sum"),
        )
        .reset_index()
    )
    return {
        "futures_event_coverage": pd.DataFrame(audit),
        "futures_event_trades": trades,
        "futures_event_metrics": metrics,
    }
