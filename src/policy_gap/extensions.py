"""Run registered development extensions and publish computed evidence."""

from __future__ import annotations

import hashlib
import io
import json
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

from policy_gap.analytics import forward
from policy_gap.behaviour import (
    CLASSES,
    FEATURES,
    PolicyLogit,
    decision_dataset,
    interval_path_mean,
    macro_features,
    paired_bootstrap,
    policy_validation,
    project_paths,
)
from policy_gap.relative_value import run_simulation
from policy_gap.transmission import local_projections


def verified_bank_rate(root: Path) -> pd.DataFrame:
    bank = pd.read_csv(root / "data/raw/bank_rate.csv").rename(
        columns={"IUDBEDR": "rate"}
    )
    bank["date"] = pd.to_datetime(bank.DATE, format="%d %b %Y")
    candidates = pd.read_html(
        io.StringIO((root / "data/raw/official_rate_history.html").read_text())
    )
    official = next(f for f in candidates if "Date Changed" in f.columns)
    dates = pd.to_datetime(official["Date Changed"], format="%d %b %y", errors="coerce")
    # The study starts in 1997, safely within the unambiguous century of this page.
    matches = 0
    for stamp, value in zip(dates, official.Rate):
        selected = bank[bank.date == stamp]
        if selected.empty:
            continue
        if not np.isclose(selected.rate.iloc[0], float(value), atol=0.006):
            raise ValueError(
                f"Official change table disagrees with daily series on {stamp}"
            )
        matches += 1
    if matches < 30:
        raise ValueError("Too few independently matched official rate changes")
    (root / "data/metadata/bank_rate_validation.json").write_text(
        json.dumps(
            {
                "matched_official_changes": matches,
                "source": "BoE official change history vs IUDBEDR",
            },
            indent=2,
        )
    )
    return bank


def execute(
    root: Path,
    obs: pd.DataFrame,
    current: pd.DataFrame,
    curves: pd.DataFrame,
    events: pd.DataFrame,
    config: dict,
) -> dict:
    out = root / "outputs/tables"
    bank = verified_bank_rate(root)
    decisions = decision_dataset(events, bank, obs)
    decisions.to_csv(out / "mpc_decisions.csv", index=False)
    forecasts, scores, reliability = policy_validation(
        decisions, config["holdout_start"]
    )
    for name, frame in [
        ("mpc_development_forecasts", forecasts),
        ("mpc_scores", scores),
        ("mpc_reliability", reliability),
        ("mpc_score_uncertainty", paired_bootstrap(forecasts, config["seed"])),
    ]:
        frame.to_csv(out / f"{name}.csv", index=False)
    # Honest current fit can use now-known outcomes; they are not evaluated as holdout.
    now = pd.Timestamp(config["as_of"])
    train = decisions[pd.to_datetime(decisions.event, utc=True) < now]
    rate = float(bank[bank.date < now.tz_localize(None)].rate.iloc[-1])
    f = macro_features(obs, config["as_of"], rate)
    features = np.array([f[k] for k in FEATURES])
    model = PolicyLogit().fit(train[FEATURES].to_numpy(), train.outcome.to_numpy())
    p = model.predict(features)[0]
    pd.DataFrame({"decision": CLASSES, "probability": p}).to_csv(
        out / "current_mpc_probabilities.csv", index=False
    )
    # Align path information to the market curve date, not the later retrieval date.
    comparison_stamp = curves.date.max().tz_localize("UTC") + pd.Timedelta(hours=17)
    comparison_train = decisions[
        pd.to_datetime(decisions.event, utc=True) < comparison_stamp
    ]
    comparison_rate = float(
        bank[bank.date <= comparison_stamp.tz_localize(None)].rate.iloc[-1]
    )
    comparison_features = macro_features(
        obs, comparison_stamp.isoformat(), comparison_rate
    )
    comparison_model = PolicyLogit().fit(
        comparison_train[FEATURES].to_numpy(), comparison_train.outcome.to_numpy()
    )
    paths = project_paths(
        comparison_model,
        np.array([comparison_features[k] for k in FEATURES]),
        comparison_train,
        config["seed"],
    )
    latest = (
        curves[curves.date == curves.date.max()]
        .set_index("maturity")
        .spot_pct_cc.sort_index()
    )
    a = latest.index.to_numpy()
    z = latest.to_numpy() / 100
    rows = []
    normative = pd.read_csv(out / "normative_sensitivity.csv")
    normative_cc = 100 * 365 * np.log1p(normative.normative_rate_pct.to_numpy() / 36500)
    for start, end in [(0, 0.25), (0.25, 0.5), (0.5, 0.75), (0.75, 1)]:
        # Discount(0)=1; z(0)*0=0, no short-end rate extrapolation.
        z1 = 0 if start == 0 else np.interp(start, a, z)
        z2 = np.interp(end, a, z)
        market = 100 * forward(z1, start, z2, end)
        for basis in (-10, 0, 10):
            simulated = interval_path_mean(paths, start, end, basis)
            descriptive = float(simulated.mean())
            norm = float(np.median(normative_cc))
            rows.append(
                {
                    "start_year": start,
                    "end_year": end,
                    "basis_bp": basis,
                    "descriptive_pct_cc": descriptive,
                    "descriptive_p05": np.quantile(simulated, 0.05),
                    "descriptive_p95": np.quantile(simulated, 0.95),
                    "normative_pct_cc": norm,
                    "normative_scenario_min": normative_cc.min(),
                    "normative_scenario_max": normative_cc.max(),
                    "market_pct_cc": market,
                    "policy_gap_bp": 100 * (descriptive - norm),
                    "market_gap_bp": 100 * (descriptive - market),
                    "normative_market_gap_bp": 100 * (norm - market),
                    "projection": "FIXED_MACRO_CONDITIONAL_8_OPPORTUNITIES_PER_YEAR",
                    "rate_convention": "annual percent continuous; SONIA basis scenario",
                    "market_curve_date": str(curves.date.max().date()),
                    "comparison_information_cutoff": comparison_stamp.isoformat(),
                }
            )
    pd.DataFrame(rows).to_csv(out / "three_path_comparison.csv", index=False)
    local_projections(current, events, config["holdout_start"]).to_csv(
        out / "transmission_local_projections.csv", index=False
    )
    if config.get("development_simulation", False):
        trades, metrics = run_simulation(curves, decisions, obs, bank, config)
        trades.to_csv(out / "rv_trades.csv", index=False)
        metrics.to_csv(out / "rv_metrics.csv", index=False)
    fingerprint = hashlib.sha256(
        (root / "research/EXTENSION_PROTOCOL.md").read_bytes()
        + (root / "configs/research.json").read_bytes()
    ).hexdigest()
    record = {
        "generated_at": datetime.now(UTC).isoformat(),
        "data_cutoff": config["as_of"],
        "protocol_config_sha256": fingerprint,
        "model": "ridge_multinomial_logit",
        "probabilities": dict(zip(CLASSES, p.tolist())),
        "interpretation": "Conditional next opportunity, not calendar-specific forecast",
        "training_last_event": train.event.iloc[-1],
    }
    ledger = root / "research/forecast_ledger.jsonl"
    existing = (
        [json.loads(line) for line in ledger.read_text().splitlines()]
        if ledger.exists()
        else []
    )
    if not any(
        r.get("protocol_config_sha256") == fingerprint
        and r.get("data_cutoff") == config["as_of"]
        for r in existing
    ):
        with ledger.open("a") as file:
            file.write(json.dumps(record) + "\n")
    return {
        "mpc_macro_complete_decisions": len(decisions),
        "mpc_evaluation_events": int(scores.n.iloc[0]),
        "policy_paths": "CONDITIONAL_COMPARISON_NOT_OPTIMAL_POLICY_OR_PURE_EXPECTATIONS",
        "causal_transmission": "WITHHELD_CONDITIONAL_LP_ONLY",
        "investment_performance": "DEVELOPMENT_CURVE_SIMULATION_NOT_EXECUTABLE_RETURNS",
    }
