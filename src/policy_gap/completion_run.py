"""End-to-end public-data study; original frozen experiments remain immutable."""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

from policy_gap.analytics import forward
from policy_gap.behaviour import decision_dataset
from policy_gap.causal_identification import (
    estimate_transmission,
    sign_restricted_shocks,
)
from policy_gap.communications import communication_corpus
from policy_gap.completion_data import observations as additional_observations
from policy_gap.data import as_of
from policy_gap.gilts import instrument_study, read_dmo, stress_book, validate_prices
from policy_gap.macro_completion import (
    compare_models,
    current_probabilities,
    expanded_decisions,
    score_uncertainty,
)
from policy_gap.macro_lab import forecast_lab
from policy_gap.normative_lab import policy_loss_study
from policy_gap.policy_calendar import (
    average_calendar_interval,
    current_calendar_paths,
    official_calendar,
    realised_additions,
)
from policy_gap.realtime_gdp import (
    cross_check_growth,
    forecast_gdp_database,
    read_gdp_vintages,
)
from policy_gap.strategy_lab import primary_strategy_study
from policy_gap.uncertainty import prequential_intervals

ROOT = Path(__file__).resolve().parents[2]


def assert_original_freeze() -> None:
    record = json.loads((ROOT / "research/holdout_freeze.json").read_text())
    changed = [
        name
        for name, digest in record["hashes"].items()
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest
    ]
    if changed:
        raise ValueError(f"Original experiment was changed: {changed}")


def verify_sources(records: list[dict]) -> None:
    for record in records:
        if (
            hashlib.sha256((ROOT / record["path"]).read_bytes()).hexdigest()
            != record["sha256"]
        ):
            raise ValueError(f"Source integrity failure: {record['path']}")


def write_database(
    obs: pd.DataFrame, records: list[dict], tables: dict[str, pd.DataFrame], path: Path
) -> None:
    with sqlite3.connect(path) as connection:
        f = obs.copy()
        f["available_at_utc_ns"] = (
            pd.DatetimeIndex(pd.to_datetime(f.available_at, utc=True))
            .as_unit("ns")
            .asi8
        )
        f["vintage_utc_ns"] = (
            pd.DatetimeIndex(pd.to_datetime(f.vintage, utc=True)).as_unit("ns").asi8
        )
        f.to_sql("observations", connection, if_exists="replace", index=False)
        pd.DataFrame(records).to_sql(
            "source_registry", connection, if_exists="replace", index=False
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS observations_asof ON observations(series, period, available_at_utc_ns, vintage_utc_ns)"
        )
        for name in [
            "expanded_predictions",
            "gilt_trades",
            "iv_results",
            "macro_prediction_intervals",
        ]:
            tables[name].to_sql(name, connection, if_exists="replace", index=False)


def database_asof(path: Path, cutoff: str) -> pd.DataFrame:
    sql = """SELECT * FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY series,period ORDER BY vintage_utc_ns DESC) AS vintage_order
           FROM observations WHERE available_at_utc_ns <= ?) WHERE vintage_order=1"""
    with sqlite3.connect(f"file:{path}?mode=ro", uri=True) as connection:
        return pd.read_sql_query(sql, connection, params=[pd.Timestamp(cutoff).value])


def run() -> None:
    assert_original_freeze()
    config = json.loads((ROOT / "configs/completion.json").read_text())
    out = ROOT / "outputs/completion"
    out.mkdir(exist_ok=True)
    table_dir = out / "tables"
    table_dir.mkdir(exist_ok=True)
    records = json.loads(
        (ROOT / "data/metadata/manifest.json").read_text()
    ) + json.loads((ROOT / "data/metadata/completion/manifest.json").read_text())
    verify_sources(records)
    old = pd.read_parquet(ROOT / "data/metadata/observations.parquet")
    extra = additional_observations()
    obs = pd.concat([old, extra], ignore_index=True)
    current = as_of(obs, config["as_of"])
    tables = {}
    tables["macro_current"] = (
        current.sort_values("period")
        .groupby("series")
        .tail(1)[
            [
                "series",
                "period",
                "value",
                "unit",
                "publication_timestamp",
                "available_at",
                "source_url",
            ]
        ]
    )
    tables["data_coverage"] = (
        obs.groupby("series")
        .agg(
            snapshot_rows=("value", "size"),
            observation_periods=("period", "nunique"),
            vintages=("vintage", "nunique"),
            first_period=("period", "min"),
            last_period=("period", "max"),
        )
        .reset_index()
    )
    bank = pd.read_csv(ROOT / "data/raw/bank_rate.csv").rename(
        columns={"IUDBEDR": "rate"}
    )
    bank["date"] = pd.to_datetime(bank.DATE, format="%d %b %Y")
    events = pd.read_csv(ROOT / "outputs/tables/ukmpd_events.csv")
    calendar = official_calendar(ROOT / "data/raw/completion/mpc_calendar.html")
    tables["official_calendar"] = calendar
    additions = realised_additions(
        calendar,
        events.loc[events.isMPC, "Datetime"].max(),
        config["as_of"],
        ROOT / "data/raw/completion",
    )
    tables["verified_new_decisions"] = additions
    tables.update(
        communication_corpus(
            ROOT / "data/raw/completion", additions, config["reference_sources"]
        )
    )
    tables.update(forecast_lab(obs, config["as_of"]))
    print(
        f"Six-target forecast laboratory: {len(tables['macro_lab_forecasts'])} chronological predictions",
        flush=True,
    )
    tables.update(policy_loss_study(tables["macro_current"], float(bank.rate.iloc[-1])))
    decision_events = pd.concat([events, additions], ignore_index=True)
    full_decisions = decision_dataset(decision_events, bank, old)
    if not additions.empty:
        full_decisions.loc[
            full_decisions.event.isin(additions.Datetime), "label_source"
        ] = "Official BoE published minutes plus daily Bank Rate"
    vintages = read_gdp_vintages(ROOT / "data/raw/completion/gdp_realtime.xlsx")
    d, feature_audit = expanded_decisions(full_decisions, obs, vintages)
    f, scores, reliability, transitions = compare_models(d)
    tables.update(
        {
            "expanded_decisions": d,
            "expanded_feature_audit": feature_audit,
            "expanded_predictions": f,
            "expanded_scores": scores,
            "expanded_reliability": reliability,
            "regime_transitions": transitions,
            "expanded_score_uncertainty": score_uncertainty(f, config["seed"]),
        }
    )
    tables["current_expanded_probabilities"] = current_probabilities(
        d, obs, bank, config["as_of"], scores, vintages
    )
    print(
        f"Expanded policy decisions: {len(d)}; new officially verified meetings: {len(additions)}",
        flush=True,
    )
    tables["gdp_quarantined_vintages"] = pd.DataFrame(
        vintages.attrs["quarantined_vintage_columns"]
    )
    tables["gdp_source_comparison"] = cross_check_growth(vintages, old)
    tables["gdp_realtime_forecasts"] = forecast_gdp_database(vintages, config["as_of"])
    original_forecasts = pd.concat(
        [
            pd.read_csv(ROOT / "outputs/tables/archived_development_forecasts.csv"),
            pd.read_csv(ROOT / "outputs/tables/macro_holdout_forecasts.csv"),
        ],
        ignore_index=True,
    )
    interval_input = pd.concat(
        [original_forecasts, tables["gdp_realtime_forecasts"]], ignore_index=True
    )
    intervals, coverage = prequential_intervals(
        interval_input, config["conformal_window"], config["conformal_minimum"]
    )
    tables["macro_prediction_intervals"] = intervals
    tables["interval_coverage"] = coverage
    print(
        f"Real-time GDP: {vintages.vintage_month.nunique()} vintage months; interval forecasts: {len(intervals)}",
        flush=True,
    )
    shocks, rotations = sign_restricted_shocks(events, config["causal_rotations"])
    iv, placebos = estimate_transmission(current, bank, shocks, config)
    tables.update(
        {
            "identified_shocks": shocks,
            "rotation_identification": rotations,
            "iv_results": iv,
            "iv_lead_placebos": placebos,
        }
    )
    envelope = (
        iv.groupby(["outcome", "horizon_quarters"])
        .agg(
            rotation_effect_min=("structural_lp_per_25bp", "min"),
            rotation_effect_max=("structural_lp_per_25bp", "max"),
            iv_first_stage_f_min=("first_stage_robust_f", "min"),
            iv_first_stage_f_max=("first_stage_robust_f", "max"),
        )
        .reset_index()
    )
    tables["rotation_sensitivity"] = envelope
    print(
        f"Causal sensitivity: {len(rotations)} rotations, {rotations.n_events.iloc[0]} paired events",
        flush=True,
    )
    quotes, quote_audit = read_dmo(
        ROOT, [config["seasoning_reference_year"], *config["gilt_years"]]
    )
    quotes = quotes[quotes.source_year.isin(config["gilt_years"])]
    validation = validate_prices(quotes)
    tables.update(primary_strategy_study(quotes, bank, config))
    trades, metrics, selections = instrument_study(quotes, bank, config)
    tables.update(
        {
            "gilt_quote_audit": quote_audit,
            "gilt_price_validation": validation,
            "gilt_trades": trades,
            "gilt_metrics": metrics,
            "gilt_selection": selections,
            "gilt_stress": stress_book(quotes, selections, config),
        }
    )
    print(
        f"Observed-reference gilt rows: {len(quotes)}; tested quote sample: {len(validation)}",
        flush=True,
    )
    curves = pd.read_parquet(ROOT / "data/metadata/ois.parquet")
    curve_date = curves.date.max()
    origin = (curve_date.tz_localize("UTC") + pd.Timedelta(hours=17)).isoformat()
    selected = tables["current_expanded_probabilities"].selected_from_development.iloc[
        0
    ]
    paths, offsets, projection = current_calendar_paths(
        d, obs, bank, calendar, origin, selected, config["seed"], gdp_vintages=vintages
    )
    curve = (
        curves[curves.date == curve_date].set_index("maturity").spot_pct_cc.sort_index()
    )
    normative = pd.read_csv(ROOT / "outputs/tables/normative_sensitivity.csv")
    normcc = 36500 * np.log1p(normative.normative_rate_pct.to_numpy() / 36500)
    path_rows = []
    decisions = []
    for start, end in [(0, 0.25), (0.25, 0.5), (0.5, 0.75), (0.75, 1)]:
        z1 = 0 if start == 0 else np.interp(start, curve.index, curve.to_numpy()) / 100
        z2 = np.interp(end, curve.index, curve.to_numpy()) / 100
        market = 100 * forward(z1, start, z2, end)
        for basis in (-10, 0, 10):
            means = average_calendar_interval(paths, offsets, start, end, basis)
            low, high = np.quantile(means, [0.025, 0.975])
            mean = float(means.mean())
            path_rows.append(
                {
                    "start_year": start,
                    "end_year": end,
                    "basis_bp": basis,
                    "descriptive_pct_cc": mean,
                    "descriptive_lower95": low,
                    "descriptive_upper95": high,
                    "normative_pct_cc": float(np.median(normcc)),
                    "normative_scenario_min": float(normcc.min()),
                    "normative_scenario_max": float(normcc.max()),
                    "market_pct_cc": market,
                    "policy_gap_bp": 100 * (mean - np.median(normcc)),
                    "market_gap_bp": 100 * (mean - market),
                    "normative_market_gap_bp": 100 * (np.median(normcc) - market),
                    "comparison_information_cutoff": origin,
                    "calendar": "OFFICIAL_CONFIRMED_2026_2027",
                    "uncertainty": "Conditional policy plus parameter bootstrap; fixed macro",
                }
            )
            for premium_bp in (0, 25, 50, 100):
                distance = max(low - market, market - high, 0) * 100
                edge = distance - premium_bp
                decisions.append(
                    {
                        "start_year": start,
                        "end_year": end,
                        "basis_bp": basis,
                        "premium_sensitivity_bp": premium_bp,
                        "distance_outside_conditional95_band_bp": distance,
                        "edge_after_premium_sensitivity_bp": edge,
                        "statistical_rate_candidate": edge > 0,
                        "investment_decision": "NO_EXECUTABLE_ALPHA_CLAIM",
                        "reason": "Rate gap is not a validated net-return forecast; reference prices are not executable quotes",
                    }
                )
    tables["calendar_three_paths"] = pd.DataFrame(path_rows)
    tables["decision_thresholds"] = pd.DataFrame(decisions)
    database = ROOT / "data/processed/completion/research.sqlite"
    write_database(obs, records, tables, database)
    sql_current = database_asof(database, config["as_of"])
    expected = current.sort_values(["series", "period"])[
        ["series", "period", "value"]
    ].reset_index(drop=True)
    actual = sql_current.sort_values(["series", "period"])[
        ["series", "period", "value"]
    ].reset_index(drop=True)
    pd.testing.assert_frame_equal(expected, actual, check_dtype=False)
    for name, frame in tables.items():
        frame.to_csv(table_dir / (name + ".csv"), index=False)
    seasoned = validation[validation.seasoned_regular_schedule]
    summary = {
        "macro_boundary_embargo_rows": int(tables["macro_lab_forecasts"]["sample"].eq("boundary_embargo").sum()),
        "as_of": config["as_of"],
        "source_payloads": len(records),
        "additional_source_payloads": len(records) - 186,
        "snapshot_rows": len(obs),
        "gdp_realtime_rows": len(vintages),
        "gdp_realtime_vintage_months": int(vintages.vintage_month.nunique()),
        "gdp_quarantines": len(vintages.attrs["quarantined_vintage_columns"]),
        "macro_series": int(obs.series.nunique()),
        "expanded_decisions": len(d),
        "new_verified_decisions": len(additions),
        "macro_lab_targets": int(tables["macro_lab_scores"].series.nunique()),
        "macro_lab_models": int(tables["macro_lab_scores"].model.nunique()),
        "macro_lab_predictions": len(tables["macro_lab_forecasts"]),
        "illustrative_policy_loss_cases": int(
            tables["normative_loss_sensitivity"].scenario_id.nunique()
        ),
        "communication_documents": len(tables["communication_indicators"]),
        "primary_strategy_definitions": int(
            tables["primary_strategy_metrics"].strategy.nunique()
        ),
        "latest_decision": d.event.iloc[-1],
        "causal_event_pairs": int(rotations.n_events.iloc[0]),
        "causal_rotations": len(rotations),
        "iv_weak_fraction": float(iv.weak_iv_flag.mean()),
        "iv_boundary_confidence_set_fraction": float(
            iv.ar_grid_boundary_touched.mean()
        ),
        "gilt_reference_rows": len(quotes),
        "gilt_validation_sample": len(validation),
        "seasoned_validation_quotes": len(seasoned),
        "seasoned_price_match_within_1p": float(
            seasoned.pricing_within_1p_per_100.mean()
        ),
        "seasoned_accrual_match_within_1p": float(
            seasoned.accrual_within_1p_per_100.mean()
        ),
        "instrument_simulation_months": int(metrics.months.max()),
        "sql_asof_matches_pandas": True,
        "projection": projection,
        "research_decision": "NO_TRADE_SUPPORTED_BY_CURRENT_EVIDENCE",
        "source_market_grade": "NAMED_INSTRUMENT_REFERENCE_MIDS_AND_FITTED_CURVES_NOT_EXECUTABLE_QUOTES",
        "causal_grade": "ANALYSIS_COMPLETE_UNDER_EXPLICIT_ASSUMPTIONS_WEAK_IV_LIMITS_EFFECT_IDENTIFICATION",
        "v1_frozen_experiment": "UNCHANGED",
        "full_mandate_acceptance": "LIMITED_BY_REFERENCE_MARKET_DATA_IDENTIFICATION_AND_INDEPENDENT_REVIEW",
    }
    (out / "study_summary.json").write_text(json.dumps(summary, indent=2))
    ledger = ROOT / "research/completion/forecast_ledger.jsonl"
    forecast_modules = [
        "completion_run",
        "macro_completion",
        "macro_lab",
        "normative_lab",
        "policy_calendar",
        "realtime_gdp",
        "uncertainty",
    ]
    forecast_hashes = {
        name: hashlib.sha256(
            (ROOT / "src/policy_gap" / (name + ".py")).read_bytes()
        ).hexdigest()
        for name in forecast_modules
    }
    fingerprint = hashlib.sha256(
        (ROOT / "configs/completion.json").read_bytes()
        + (ROOT / "research/completion/PROTOCOL.md").read_bytes()
        + json.dumps(forecast_hashes, sort_keys=True).encode()
        + (ROOT / "data/metadata/completion/manifest.json").read_bytes()
    ).hexdigest()
    record = {
        "generated_at": datetime.now(UTC).isoformat(),
        "data_cutoff": config["as_of"],
        "comparison_information_cutoff": origin,
        "next_confirmed_mpc_date": projection["next_confirmed_meeting"],
        "config_protocol_sha256": fingerprint,
        "source_manifest_sha256": hashlib.sha256(
            (ROOT / "data/metadata/completion/manifest.json").read_bytes()
        ).hexdigest(),
        "model_code_sha256": hashlib.sha256(
            (ROOT / "src/policy_gap/macro_completion.py").read_bytes()
        ).hexdigest(),
        "forecast_module_sha256": forecast_hashes,
        "selected_macro_forecasts": tables["macro_lab_current"]
        .loc[
            lambda f: f.selected_from_development,
            [
                "series",
                "horizon_months",
                "period",
                "model",
                "forecast",
                "lower80",
                "upper80",
                "lower95",
                "upper95",
            ],
        ]
        .to_dict("records"),
        "probabilities": tables["current_expanded_probabilities"][
            ["class", "probability"]
        ].to_dict("records"),
        "decision": summary["research_decision"],
        "prospective_status": "Generated now, not backdated to information cutoff",
    }
    existing = (
        [json.loads(line) for line in ledger.read_text().splitlines()]
        if ledger.exists()
        else []
    )
    if not any(r["config_protocol_sha256"] == fingerprint for r in existing):
        with ledger.open("a") as file:
            file.write(json.dumps(record) + "\n")
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["research"])
    parser.parse_args()
    run()
