"""Frozen SONIA repricing and turnover comparison."""

from __future__ import annotations

import numpy as np
import pandas as pd

from policy_gap.daily_futures import account
from policy_gap.sonia_book import (
    HURDLE,
    broker,
    comparisons,
    execution,
    net,
    score,
    side_path,
    summarise,
)
from policy_gap.sonia_signal import DELAY, HORIZON, ROOT, forecasts, inputs
from policy_gap.sterling import save

OUT = ROOT / "outputs/sonia_cost"


def forecast(curves, frame):
    dates = curves.dates
    short_basis = (
        pd.Series(
            [
                100 * (curves.forward(i, day, day + pd.Timedelta(days=30)) - policy)
                for i, (day, policy) in enumerate(frame.policy.items())
            ],
            index=dates,
        )
        .rolling(63)
        .median()
    )
    gap = 100 * (frame.quarter_pct - frame.policy) - short_basis
    recent = [np.nan] * 5 + [
        100 * (curves.forward(i - 5, q.start, q.end) - q.quarter_pct)
        for i, q in enumerate(frame.itertuples())
        if i >= 5
    ]
    risk = frame.matched_risk
    x = np.column_stack(
        [np.ones(len(frame)), gap / risk, recent / (risk * np.sqrt(5 / HORIZON))]
    ).clip(-3, 3)
    y = (frame.matched_actual / risk).to_numpy().clip(-2.5, 2.5)
    lag = HORIZON + DELAY + 1
    result = np.full(len(x), np.nan)
    ready = np.isfinite(x).all(axis=1)
    gram = 12 * np.eye(x.shape[1])
    response = np.zeros(x.shape[1])
    matured = 0
    for i, features in enumerate(x):
        j = i - lag
        if j >= 0 and ready[j] and np.isfinite(y[j]):
            gram += np.outer(x[j], x[j]) / HORIZON
            response += x[j] * y[j] / HORIZON
            matured += 1
        if matured >= 252 and ready[i]:
            result[i] = (features @ np.linalg.solve(gram, response)).clip(-0.5, 0.5)
    return result * risk


def weekly_path(panel, forecasts_bp):
    if not np.isfinite(forecasts_bp).all():
        raise ValueError("Missing weekly forecasts")
    weeks = panel.index.to_period("W-SUN")
    review = np.r_[True, weeks[1:] != weeks[:-1]]
    held = 0
    previous = None
    result = []
    for check, delivery, prediction in zip(
        review, panel.contract_id, forecasts_bp, strict=True
    ):
        if delivery != previous:
            held = 0
        if check:
            if held * prediction <= 0:
                held = 0
            if abs(prediction) > HURDLE:
                held = int(np.sign(prediction))
        result.append(held)
        previous = delivery
    return result


def evaluate(panel, sample):
    positions = pd.DataFrame(
        {
            "revised_daily": side_path(panel.revised, panel.contract_id),
            "revised_weekly": weekly_path(panel, panel.revised),
            "simple_daily": side_path(panel.model, panel.contract_id),
            "simple_weekly": weekly_path(panel, panel.model),
            "long": 1,
            "short": -1,
            "cash": 0,
        },
        index=panel.index,
    )
    gross, turnover = account(panel, positions)
    net_base = net(gross, turnover, 1)
    stress = net(gross, turnover, 2)
    stats = summarise(panel, positions, gross, turnover).assign(sample=sample)
    stats["fee_only"] = stats.rule.map(net(gross, turnover, 0).sum())
    trial = net_base.rename(
        columns={"simple_weekly": "model", "revised_daily": "previous"}
    )
    inference = comparisons(trial).assign(sample=sample)
    regimes = []
    for value, name in ((-1, "easing"), (0, "flat"), (1, "tightening")):
        mask = panel.regime.eq(value)
        for rule in ("simple_weekly", "revised_daily"):
            regimes.append(
                {
                    "sample": sample,
                    "regime": name,
                    "rule": rule,
                    "sessions": int(mask.sum()),
                    "active": int(positions.loc[mask, rule].abs().sum()),
                    "double": stress.loc[mask, rule].sum(),
                }
            )
    return stats, inference, pd.DataFrame(regimes)


def main():
    curves, bank, ext = inputs()
    frame = forecasts(curves, bank, ext)
    simple = forecast(curves, frame)
    candidate = frame.assign(matched_model=simple, previous=frame.matched_model)
    marks = broker()
    panels = {
        key: execution(curves, candidate, marks, key).rename(
            columns={"previous": "revised"}
        )
        for key in ("proxy", "ice25", "ice26")
    }
    evidence = []
    base = candidate.loc["2019":]
    evidence.extend(
        score(
            "ois",
            base.matched_actual,
            base.matched_model,
            base.previous,
            base.matched_local,
        )
    )
    ice = pd.concat([panels["ice25"], panels["ice26"]])
    evidence.extend(score("ice", ice.horizon, ice.model, ice.revised, ice.local))
    save(pd.DataFrame(evidence), OUT / "forecast.csv")
    reports = [evaluate(panel, sample) for sample, panel in panels.items()]
    for name, result in zip(
        ("summary", "inference", "regimes"), zip(*reports), strict=True
    ):
        save(pd.concat(result, ignore_index=True), OUT / f"{name}.csv")


if __name__ == "__main__":
    main()
