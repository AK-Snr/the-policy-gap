"""Frozen retrospective archived-forecast holdout; market-investment acceptance stays withheld."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

from policy_gap.behaviour import paired_bootstrap, policy_validation
from policy_gap.pipeline import archived_forecasts


def evaluate(root: Path) -> None:
    config = json.loads((root / "configs/research.json").read_text())
    files = [
        "configs/research.json",
        "research/EXTENSION_PROTOCOL.md",
        "research/HOLDOUT_PROTOCOL.md",
        "data/metadata/manifest.json",
        "src/policy_gap/behaviour.py",
        "src/policy_gap/analytics.py",
        "src/policy_gap/data.py",
        "src/policy_gap/pipeline.py",
        "src/policy_gap/holdout.py",
    ]
    hashes = {
        path: hashlib.sha256((root / path).read_bytes()).hexdigest() for path in files
    }
    frozen = root / "research/holdout_freeze.json"
    if frozen.exists():
        record = json.loads(frozen.read_text())
        if record["hashes"] != hashes:
            raise ValueError(
                "Frozen holdout inputs/code changed; do not silently re-evaluate a modified experiment"
            )
    else:
        frozen.write_text(
            json.dumps(
                {
                    "frozen_at": datetime.now(UTC).isoformat(),
                    "hashes": hashes,
                    "interpretation": "Retrospective source-archive holdout, not contemporaneous market vintage evaluation",
                },
                indent=2,
            )
        )
    obs = pd.read_parquet(root / "data/metadata/observations.parquet")
    # Helper estimates on all earlier snapshots. Scoring is restricted to held-out
    # origin AND target periods. No previously unavailable target is substituted.
    end = pd.Timestamp(config["as_of"]).date().isoformat()
    all_forecasts = archived_forecasts(obs, {**config, "holdout_start": end})
    origins = pd.to_datetime(all_forecasts.origin, utc=True)
    selected = all_forecasts[
        origins >= pd.Timestamp(config["holdout_start"], tz="UTC")
    ].copy()
    target_after = selected.apply(
        lambda row: (
            pd.Period(row.period, freq="M" if row.series == "cpi" else "Q").start_time
            >= pd.Timestamp(config["holdout_start"])
        ),
        axis=1,
    )
    selected = selected[target_after]
    selected = selected[
        pd.to_datetime(selected.target_available_at, utc=True)
        <= pd.Timestamp(config["as_of"])
    ]
    selected.to_csv(root / "outputs/tables/macro_holdout_forecasts.csv", index=False)
    rows = []
    for (series, method), g in selected.groupby(["series", "model"]):
        rows.append(
            {
                "series": series,
                "model": method,
                "n": len(g),
                "mae": g.error.abs().mean(),
                "rmse": np.sqrt(np.mean(g.error**2)),
                "classification": "RETROSPECTIVE_ARCHIVED_SNAPSHOT_HOLDOUT",
            }
        )
    pd.DataFrame(rows).to_csv(
        root / "outputs/tables/macro_holdout_metrics.csv", index=False
    )
    d = pd.read_csv(root / "outputs/tables/mpc_decisions.csv")
    forecasts, metrics, reliability = policy_validation(
        d, end, test_start=config["holdout_start"]
    )
    for name, f in [
        ("mpc_holdout_forecasts", forecasts),
        ("mpc_holdout_metrics", metrics),
        ("mpc_holdout_reliability", reliability),
        ("mpc_holdout_uncertainty", paired_bootstrap(forecasts, config["seed"])),
    ]:
        f.to_csv(root / "outputs/tables" / f"{name}.csv", index=False)
    result = {
        "evaluated_at": datetime.now(UTC).isoformat(),
        "forecast_holdout": "ARCHIVED_SNAPSHOT_HOLDOUT_EVALUATED",
        "investment_holdout": "WITHHELD_NO_CONTEMPORANEOUS_EXECUTABLE_MARKET_VINTAGES",
        "freeze_sha256": hashlib.sha256(frozen.read_bytes()).hexdigest(),
        "policy_events": int(metrics.n.iloc[0]),
        "macro_forecast_rows": len(selected),
        "no_parameter_tuning_from_results": True,
    }
    (root / "outputs/holdout_summary.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    evaluate(Path(__file__).resolve().parents[2])
