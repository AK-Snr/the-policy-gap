"""Monthly identification, honest forecast combinations and observed broker costs."""

from __future__ import annotations

import argparse
import hashlib
import json
import tempfile
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

from policy_gap.behaviour import macro_features
from policy_gap.causal_identification import iv_estimate
from policy_gap.completion_data import observations as completion_observations
from policy_gap.completion_run import (
    assert_original_freeze,
    database_asof,
    verify_sources,
)
from policy_gap.daily_futures import daily_study, historical_challenge
from policy_gap.data import as_of, fetch
from policy_gap.macro_completion import current_probabilities, latest_growth_information
from policy_gap.realtime_gdp import read_gdp_vintages
from policy_gap.strengthening_forecasts import (
    combine_forecasts,
    forecast_scores,
    prospective_forecasts,
)
from policy_gap.strengthening_market import (
    EVENT_END,
    EVENT_START,
    broker_evidence,
    event_sessions,
    sonia_event_study,
)

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/raw/strengthening"
OUT = ROOT / "outputs/strengthening"
PUBLIC_SOURCES = {
    "monthly_gva.json": "https://www.ons.gov.uk/economy/grossdomesticproductgdp/timeseries/ecy2/mgdp/data",
    "ctv_2020.xls": "https://ambrogiocesabianchi.com/files/CTV_MonPolTransmission.xls",
    "ice_long_gilt.pdf": "https://www.ice.com/api/productguide/spec/37650336/pdf",
    "ice_sonia.pdf": "https://www.ice.com/api/productguide/spec/68361266/pdf",
}


def replication_instruments(path: Path) -> pd.DataFrame:
    frame = pd.read_excel(path, sheet_name="DATA", skiprows=6)
    if list(frame.columns[1:]) != [
        "High frequency surprises",
        "Extension of Cloyne and Hurtgen (2016)",
    ]:
        raise ValueError("Unexpected Cesa-Bianchi et al. workbook schema")
    frame.columns = ["month", "ctv_hf", "ctv_narrative"]
    dates = frame.pop("month").str.extract(r"^(\d{4})m(\d{1,2})$")
    if dates.isna().any().any():
        raise ValueError("Invalid replication month label")
    frame.index = pd.PeriodIndex(dates[0] + "-" + dates[1].str.zfill(2), freq="M")
    if not frame.index.equals(
        pd.period_range(frame.index.min(), frame.index.max(), freq="M")
    ):
        raise ValueError("Replication workbook dates must be consecutive and ordered")
    return frame.apply(pd.to_numeric, errors="raise")


def monthly_event_sum(
    values: pd.Series, scheduled: pd.Series, span: pd.PeriodIndex
) -> pd.Series:
    available = values.groupby(level=0).count().reindex(span, fill_value=0)
    totals = values.groupby(level=0).sum(min_count=1).reindex(span)
    expected = scheduled.reindex(span, fill_value=0)
    return totals.where(available == expected).mask(expected == 0, 0.0)


def monthly_identification() -> dict[str, pd.DataFrame]:
    payload = json.loads((RAW / "monthly_gva.json").read_text())
    if (
        payload["description"]["cdid"] != "ECY2"
        or "Gross Value Added" not in payload["description"]["title"]
    ):
        raise ValueError("Monthly output series identity mismatch")
    release = pd.Timestamp(payload["description"]["releaseDate"])
    if release > pd.Timestamp("2026-11-24T00:00Z"):
        raise ValueError(
            "Later monthly GVA vintage would move the fixed evidence cutoff"
        )
    m = pd.DataFrame(payload["months"])
    output = pd.Series(
        pd.to_numeric(m.value).to_numpy(),
        index=pd.to_datetime(m.date, format="%Y %b").dt.to_period("M"),
    )
    current = database_asof(
        ROOT / "data/processed/completion/research.sqlite", "2026-11-24T00:00Z"
    )
    variables = {"log_monthly_gva": 100 * np.log(output)}
    for name in ("cpi_index", "unemployment"):
        f = current[current.series == name].sort_values("period")
        values = pd.Series(f.value.to_numpy(), index=pd.PeriodIndex(f.period, freq="M"))
        variables["log_cpi" if name == "cpi_index" else name] = (
            100 * np.log(values) if name == "cpi_index" else values
        )
    bank = pd.read_csv(ROOT / "data/raw/bank_rate.csv")
    bank["date"] = pd.to_datetime(bank.DATE, format="%d %b %Y")
    bank = bank.sort_values("date")
    bank.index = bank.date.dt.to_period("M")
    variables["rate"] = bank.IUDBEDR.groupby(level=0).last()
    base = pd.DataFrame(variables).sort_index()
    base = base.reindex(pd.period_range(base.index.min(), base.index.max(), freq="M"))
    base["policy_change"] = base.rate.diff()
    events = pd.read_csv(ROOT / "outputs/tables/ukmpd_events.csv")
    events = events[events.isMPC].copy()
    events.index = (
        pd.to_datetime(events.Datetime, utc=True).dt.tz_localize(None).dt.to_period("M")
    )
    scheduled = events.groupby(level=0).size()
    span = pd.period_range(
        scheduled.index.min() + 1, scheduled.index.max() - 1, freq="M"
    )
    base["raw_target"] = monthly_event_sum(events.Target, scheduled, span)
    shocks = pd.read_csv(ROOT / "outputs/completion/tables/identified_shocks.csv")
    shocks = shocks[shocks.representative].copy()
    shocks.index = (
        pd.to_datetime(shocks.Datetime, utc=True).dt.tz_localize(None).dt.to_period("M")
    )
    for key in ("monetary", "information"):
        base[key] = monthly_event_sum(shocks[key], scheduled, span)
    replication = replication_instruments(RAW / "ctv_2020.xls")
    base = base.join(replication)
    result, placebos, influence, post_impact = [], [], [], []
    macro = ["log_monthly_gva", "log_cpi", "unemployment", "rate"]
    for lags in (3, 6, 12):
        controls = pd.concat(
            [
                base[macro].shift(k).add_suffix("_lag" + str(k))
                for k in range(1, lags + 1)
            ],
            axis=1,
        )
        event_instruments = ("raw_target", "monetary")
        descriptions = (
            ("full", span.max(), event_instruments),
            ("pre_2020", pd.Period("2019-12", freq="M"), event_instruments),
            (
                "ctv_matched",
                replication.ctv_hf.last_valid_index(),
                (*event_instruments, "ctv_hf"),
            ),
            (
                "narrative_matched",
                replication.ctv_narrative.last_valid_index(),
                (*event_instruments, "ctv_hf", "ctv_narrative"),
            ),
        )
        for sample_name, endpoint, instruments in descriptions:
            panel = base.loc[:endpoint].copy()
            if sample_name.endswith("_matched"):
                matched = panel[list(instruments)].notna().all(axis=1)
                panel.loc[~matched, list(instruments)] = np.nan
            for instrument in instruments:
                extra = (
                    panel[["information"]]
                    if instrument == "monetary"
                    else pd.DataFrame(index=panel.index)
                )
                wframe = pd.concat([controls.loc[:endpoint], extra], axis=1)
                for outcome in ("log_monthly_gva", "log_cpi", "unemployment"):
                    for horizon in (0, 3, 6, 12, 18, 24, 36):
                        y = (
                            panel[outcome].shift(-horizon) - panel[outcome].shift(1)
                        ).rename("outcome")
                        s = pd.concat(
                            [y, panel[["policy_change", instrument]], wframe], axis=1
                        ).dropna()
                        w = np.column_stack(
                            [np.ones(len(s)), s[wframe.columns].to_numpy()]
                        )
                        estimate = iv_estimate(
                            s.outcome.to_numpy(),
                            s.policy_change.to_numpy(),
                            s[instrument].to_numpy(),
                            w,
                            horizon + 1,
                            np.linspace(-20, 20, 801),
                            periods=s.index.asi8,
                        )
                        metadata = {
                            "sample": sample_name,
                            "lags_months": lags,
                            "instrument": instrument,
                            "outcome": outcome,
                            "horizon_months": horizon,
                            "first_origin": str(s.index.min()),
                            "last_origin": str(s.index.max()),
                            "outcome_grade": "LATEST_VINTAGE_RETROSPECTIVE_NOT_FORECAST_FEATURE",
                            "design": "EXPLORATORY_MONTHLY_LP_IV_NOT_INDEPENDENT_REPLICATION",
                        }
                        result.append({**metadata, **estimate})
                        if outcome == "log_monthly_gva" and horizon >= 12:
                            # Timing sensitivity: remove the entire meeting month.
                            after = panel[outcome].shift(-horizon) - panel[outcome]
                            aligned = s.loc[after.reindex(s.index).notna()]
                            controls_after = np.column_stack(
                                [
                                    np.ones(len(aligned)),
                                    aligned[wframe.columns].to_numpy(),
                                ]
                            )
                            sensitivity = iv_estimate(
                                after.loc[aligned.index].to_numpy(),
                                aligned.policy_change.to_numpy(),
                                aligned[instrument].to_numpy(),
                                controls_after,
                                horizon + 1,
                                np.linspace(-20, 20, 801),
                                periods=aligned.index.asi8,
                            )
                            post_impact.append(
                                {
                                    **metadata,
                                    "first_origin": str(aligned.index.min()),
                                    "last_origin": str(aligned.index.max()),
                                    "outcome_window": "month_t_to_t_plus_h",
                                    **sensitivity,
                                }
                            )
                        if (
                            outcome == "log_monthly_gva"
                            and horizon == 0
                            and lags == 12
                            and sample_name in ("full", "pre_2020")
                        ):
                            for year in sorted(s.index.year.unique()):
                                keep = s.index.year != year
                                r = iv_estimate(
                                    s.outcome.to_numpy()[keep],
                                    s.policy_change.to_numpy()[keep],
                                    s[instrument].to_numpy()[keep],
                                    w[keep],
                                    1,
                                    np.linspace(-20, 20, 801),
                                    periods=s.index.asi8[keep],
                                )
                                influence.append(
                                    {**metadata, "excluded_year": int(year), **r}
                                )
                    # Outside even the longest12-lag control window.
                    y = (panel[outcome].shift(18) - panel[outcome].shift(19)).rename(
                        "outcome"
                    )
                    s = pd.concat(
                        [y, panel[["policy_change", instrument]], wframe], axis=1
                    ).dropna()
                    w = np.column_stack([np.ones(len(s)), s[wframe.columns].to_numpy()])
                    estimate = iv_estimate(
                        s.outcome.to_numpy(),
                        s.policy_change.to_numpy(),
                        s[instrument].to_numpy(),
                        w,
                        2,
                        np.linspace(-20, 20, 801),
                        periods=s.index.asi8,
                    )
                    placebos.append(
                        {
                            "sample": sample_name,
                            "lags_months": lags,
                            "instrument": instrument,
                            "outcome": outcome,
                            "lead_months": 18,
                            **estimate,
                        }
                    )
    return {
        "monthly_iv": pd.DataFrame(result),
        "post_impact_gva": pd.DataFrame(post_impact),
        "monthly_lead_placebos": pd.DataFrame(placebos),
        "monthly_year_influence": pd.DataFrame(influence),
        "monthly_panel": base.reset_index().rename(columns={"index": "month"}),
    }


def source_manifest() -> list[dict]:
    destination = ROOT / "data/metadata/strengthening/manifest.json"
    if destination.exists():
        expected = json.loads(destination.read_text())
        verify_sources(expected)
        discovered_broker = {
            str(p.relative_to(ROOT)) for p in RAW.glob("history_*.json")
        }
        known_broker = {
            record["path"]
            for record in expected
            if Path(record["path"]).name.startswith("history_")
        }
        if discovered_broker != known_broker:
            raise ValueError("Source history set differs from the registered capture")
        return expected
    records = []
    for name, url in PUBLIC_SOURCES.items():
        record = fetch(url, RAW / name)
        records.append(
            {
                **record,
                "path": str((RAW / name).relative_to(ROOT)),
                "data_grade": "official_or_author_replication",
            }
        )
    names = ["broker_quotes.json", "long_gilt_contracts.json", "sonia_contracts.json"]
    paths = [RAW / name for name in names] + sorted(RAW.glob("history_*.json"))
    for path in paths:
        stat = path.stat()
        records.append(
            {
                "path": str(path.relative_to(ROOT)),
                "source": "Interactive Brokers market data connector",
                "cache_saved_at": datetime.fromtimestamp(
                    getattr(stat, "st_birthtime", stat.st_mtime), UTC
                ).isoformat(),
                "data_grade": "private_market_data_cache",
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "bytes": stat.st_size,
            }
        )
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(records, indent=2) + "\n")
    return records


def verify_prior_evidence() -> None:
    assert_original_freeze()
    verification = json.loads(
        (ROOT / "reports/completion/release_validation.json").read_text()
    )
    for name, digest in verification["table_sha256"].items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Earlier release calculation changed: {name}")
    records = json.loads((ROOT / "data/metadata/manifest.json").read_text())
    verify_sources(
        [record for record in records if Path(record["path"]).name == "bank_rate.csv"]
    )


def replay_at_signal_time(
    decisions: pd.DataFrame,
    scores: pd.DataFrame,
    bank: pd.DataFrame,
    sessions: pd.DatetimeIndex,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    observations = pd.concat(
        [
            pd.read_parquet(ROOT / "data/metadata/observations.parquet"),
            completion_observations(),
        ],
        ignore_index=True,
    )
    gdp_vintages = read_gdp_vintages(ROOT / "data/raw/completion/gdp_realtime.xlsx")
    rates = (
        bank.rename(columns={"IUDBEDR": "rate"})
        .assign(date=pd.to_datetime(bank.DATE, format="%d %b %Y"))
        .sort_values("date")
    )
    timestamps = pd.to_datetime(decisions.event, utc=True, format="mixed")
    signals, inputs = [], []
    for event in decisions.event:
        window = event_sessions(event, sessions)
        if window is None or not EVENT_START <= window[2] <= EVENT_END:
            continue
        signal_day, _, _ = window
        cutoff = signal_day.tz_localize("UTC")
        origin = cutoff.isoformat()
        previous = float(rates[rates.date < signal_day].rate.iloc[-1])
        base = macro_features(observations, origin, previous)
        if base is None:
            raise ValueError("Signal-time macro release history is incomplete")
        latest = (
            as_of(observations, origin)
            .sort_values("period")
            .groupby("series")
            .tail(1)
            .set_index("series")
        )
        growth = latest_growth_information(observations, gdp_vintages, origin)
        training = decisions[timestamps < cutoff]
        result = current_probabilities(
            training, observations, rates, origin, scores, gdp_vintages
        )
        probs = result.set_index("class").probability.to_dict()
        extra_times = latest.loc[
            ["core", "services", "unemployment", "regular_pay"], "available_at"
        ]
        extra = pd.to_datetime(extra_times, utc=True, format="mixed").max().isoformat()
        inputs.append(
            {
                "event": event,
                "prior_rate": previous,
                "feature_available_at": base["feature_available_at"],
                "latest_extra_feature_available_at": extra,
                "growth_latest_available_at": growth["growth_latest_available_at"],
            }
        )
        signals.append(
            {
                "event": event,
                "signal_cutoff": origin,
                "training_last_event": training.event.iloc[-1],
                "n_training": len(training),
                "model": result.selected_from_development.iloc[0],
                **probs,
            }
        )
    return pd.DataFrame(inputs), pd.DataFrame(signals)


def run(out: Path = OUT, *, save_forecasts: bool = True) -> None:
    verify_prior_evidence()
    sources = source_manifest()
    tables = monthly_identification()
    print("Monthly identification estimated", flush=True)
    prior = ROOT / "outputs/completion/tables"
    forecasts = pd.read_csv(prior / "macro_lab_forecasts.csv")
    forecasts_boundary = forecasts["sample"].eq("boundary_embargo").sum()
    current = pd.read_csv(prior / "macro_lab_current.csv")
    combinations, audit, live = combine_forecasts(forecasts, current)
    scores = forecast_scores(combinations)
    prospective = prospective_forecasts(live, scores, combinations)
    tables.update(
        {
            "combined_forecasts": combinations,
            "combined_scores": scores,
            "combination_weight_audit": audit,
            "prospective_forecasts": prospective,
        }
    )
    print("Forecast combinations scored", flush=True)
    broker = broker_evidence(RAW)
    model = (
        pd.read_csv(prior / "current_expanded_probabilities.csv")
        .selected_from_development.unique()
        .item()
    )
    forecast_archive = pd.read_csv(prior / "expanded_predictions.csv")
    forecasts = forecast_archive[forecast_archive.model == model]
    decisions = pd.read_csv(prior / "expanded_decisions.csv")
    curves = pd.read_parquet(ROOT / "data/metadata/ois.parquet")
    sessions = pd.DatetimeIndex(curves.date.unique()).sort_values()
    bank = pd.read_csv(ROOT / "data/raw/bank_rate.csv")
    tables["historical_ois_challenge"] = historical_challenge(curves, bank)
    archive_market = sonia_event_study(
        broker["broker_historical_bars"],
        broker["broker_contract_registry"],
        decisions,
        forecasts,
        sessions,
        bank,
    )
    aligned_inputs, aligned_forecasts = replay_at_signal_time(
        decisions, pd.read_csv(prior / "expanded_scores.csv"), bank, sessions
    )
    replay_market = sonia_event_study(
        broker["broker_historical_bars"],
        broker["broker_contract_registry"],
        aligned_inputs,
        aligned_forecasts,
        sessions,
        bank,
        information_set="signal_time_refit",
    )
    market = {
        name: pd.concat([frame, replay_market[name]], ignore_index=True)
        for name, frame in archive_market.items()
    }
    tables["signal_time_mpc_predictions"] = aligned_forecasts.merge(
        aligned_inputs, on="event", validate="one_to_one"
    )
    daily, daily_audit = daily_study(broker, sessions, bank)
    tables.update(daily)
    market["daily_audit"] = daily_audit
    trades = market["futures_event_trades"]
    stress = []
    for keys, group in trades.groupby(["information_set", "strategy", "spread_ticks"]):
        pnl = group.net_pnl_gbp
        stress.append(
            {
                "information_set": keys[0],
                "strategy": keys[1],
                "spread_ticks": keys[2],
                "net_gbp": pnl.sum(),
                "without_best_gbp": pnl.sum() - pnl.max(),
                "without_worst_gbp": pnl.sum() - pnl.min(),
                "positive_windows": int((pnl > 0).sum()),
                "negative_windows": int((pnl < 0).sum()),
            }
        )
    tables["event_influence"] = pd.DataFrame(stress)
    private = out / "private"
    private.mkdir(parents=True, exist_ok=True)
    table_dir = out / "tables"
    table_dir.mkdir(exist_ok=True)
    tables["futures_event_metrics"] = market.pop("futures_event_metrics")
    for name, frame in tables.items():
        frame.to_csv(table_dir / (name + ".csv"), index=False)
    for name, frame in (broker | market).items():
        frame.to_csv(private / (name + ".csv"), index=False)
    iv = tables["monthly_iv"]
    first = iv[(iv.horizon_months == 0) & (iv.outcome == "log_monthly_gva")]
    named = market["futures_event_coverage"]
    replayed = named[named.information_set == "signal_time_refit"]
    quotes = broker["broker_quote_audit"]
    summary = {
        "information_cutoff": "2026-11-24T00:00:00Z",
        "experiment_grade": "secondary_exploratory_extension",
        "monthly_first_stage_cases": first[
            [
                "sample",
                "lags_months",
                "instrument",
                "n",
                "first_stage_robust_f",
                "ar95_set_type",
            ]
        ].to_dict("records"),
        "monthly_iv_specifications": len(iv),
        "macro_boundary_embargo_rows": int(forecasts_boundary),
        "daily_locked_choice": daily["daily_metrics"]
        .loc[lambda f: f.locked, "strategy"]
        .item(),
        "daily_screen_passes": int(daily["daily_metrics"].passes_screen.sum()),
        "daily_protocol_sha256": hashlib.sha256(
            (ROOT / "research/strengthening/DAILY_PROTOCOL.md").read_bytes()
        ).hexdigest(),
        "broker_quotes": len(quotes),
        "broker_quotes_gbp_spreads": sorted(
            quotes.spread_gbp_one_contract.dropna().unique().tolist()
        ),
        "broker_bars": len(broker["broker_historical_bars"]),
        "excluded_broker_bars": len(broker["broker_bar_exceptions"]),
        "quote_grade": "delayed_bid_ask_without_exchange_quote_timestamp",
        "futures_event_coverage": {
            str(key): int(value)
            for key, value in replayed.reason.value_counts().items()
        },
        "futures_archived_forecast_windows": len(
            named[
                (named.information_set == "archived_decision_forecast")
                & named.reason.eq("covered")
            ]
        ),
        "source_payloads": len(sources),
        "prospective_forecast_count": len(prospective),
    }
    (out / "summary.json").write_text(
        json.dumps(summary, indent=2, allow_nan=False) + "\n"
    )
    print(
        f"{len(iv)} monthly LP-IV results, {len(prospective)} prospective forecasts, {int(replayed.reason.eq('covered').sum())} replayed futures windows",
        flush=True,
    )
    if save_forecasts:
        record_forecasts(prospective)


def record_forecasts(prospective: pd.DataFrame) -> None:
    ledger = ROOT / "research/strengthening/forecast_ledger.jsonl"
    inputs = [
        ROOT / "research/strengthening/PROTOCOL.md",
        ROOT / "data/metadata/strengthening/manifest.json",
        ROOT / "src/policy_gap/strengthening_forecasts.py",
        ROOT / "src/policy_gap/macro_lab.py",
        OUT / "tables/prospective_forecasts.csv",
    ]
    digests = {
        str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in inputs
    }
    key = hashlib.sha256(json.dumps(digests, sort_keys=True).encode()).hexdigest()
    if ledger.exists() and any(
        json.loads(line)["record_key"] == key
        for line in ledger.read_text().splitlines()
        if line.strip()
    ):
        return
    record = {
        "record_key": key,
        "recorded_at": datetime.now(UTC).isoformat(),
        "input_sha256": digests,
        "data_cutoff": prospective.origin.unique().item(),
        "forecasts": json.loads(
            prospective.to_json(orient="records", double_precision=15)
        ),
    }
    with ledger.open("a") as stream:
        stream.write(json.dumps(record, allow_nan=False) + "\n")


def verify_reproduction() -> None:
    def digests(folder):
        paths = [*folder.rglob("*.csv"), folder / "summary.json"]
        return {
            str(path.relative_to(folder)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in paths
        }

    expected = digests(OUT)
    with tempfile.TemporaryDirectory(prefix="policy-gap-strengthening-") as temp:
        root = Path(temp)
        run(root, save_forecasts=False)
        actual = digests(root)
    differences = sorted(
        key
        for key in expected.keys() | actual.keys()
        if expected.get(key) != actual.get(key)
    )
    if differences:
        raise ValueError(f"Changed evidence on reproduction: {differences}")
    print(
        f"Exact reproduction verified for {len(expected)} files, including private audit tables"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Compare a fresh run with the saved evidence",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=OUT,
        help="Alternative output directory for verification",
    )
    args = parser.parse_args()
    if args.verify:
        verify_reproduction()
    else:
        run(args.output, save_forecasts=args.output.resolve() == OUT.resolve())
