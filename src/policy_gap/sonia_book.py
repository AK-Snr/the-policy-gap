"""Predeclared tests of the SONIA-only forecast and one-contract P&L."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from policy_gap.daily_futures import FEE, TICK, account
from policy_gap.sonia_signal import DELAY, HORIZON, OUT, ROOT, forecasts, inputs
from policy_gap.sterling import save
from policy_gap.sterling_evaluation import p_value
from policy_gap.strengthening_market import (
    SONIA_POINT_VALUE,
    audited_bars,
    third_wednesday,
)
from policy_gap.term_models import deflated_sharpe

HURDLE = (2 * TICK + FEE) / (SONIA_POINT_VALUE / 100)
SAMPLES = {
    "proxy": ("2019-01-01", "2024-12-31"),
    "ice25": ("2025-01-01", "2025-12-31"),
    "ice26": ("2026-01-01", "2026-11-04"),
}
REFERENCES = ("cash", "long", "short", "previous")


def broker():
    raw = ROOT / "data/raw/strengthening"
    info = json.loads((raw / "sonia_contracts.json").read_text())["contracts"]
    prices = {}
    for contract in info:
        if not "202503" <= contract["contract_month"] <= "202612":
            continue
        code = contract["contract_id"]
        data = json.loads((raw / f"history_{code}.json").read_text())
        bars = audited_bars(data, code)
        valid = bars[bars.eligible_bar].set_index("session_date").close
        valid.index = pd.to_datetime(valid.index)
        if not valid.index.is_unique or not valid.index.is_monotonic_increasing:
            raise ValueError("Invalid ICE dates")
        prices[third_wednesday(contract["contract_month"])] = valid
    return pd.DataFrame(prices)


def execution(curves, frame, marks, sample, lag=DELAY):
    """Choose delivery at origin. Every change uses a single contract."""
    if not frame.index.equals(curves.dates) or lag < DELAY:
        raise ValueError("Unaligned or premature execution")
    dates = curves.dates
    start, last = map(pd.Timestamp, SAMPLES[sample])

    def price(i, row):
        if sample == "proxy":
            return 100 - curves.forward(i, row.start, row.end)
        level = marks.loc[dates[i], row.start]
        if not np.isfinite(level):
            raise ValueError(f"Missing {row.start.date()} mark on {dates[i].date()}")
        return level

    rows = []
    for i in range(
        max(lag, dates.searchsorted(start)),
        min(len(dates) - 1, dates.searchsorted(last, side="right") - 1),
    ):
        origin = frame.iloc[i - lag]
        entry = price(i, origin)
        horizon = i + HORIZON
        observed = (
            100 * (price(horizon, origin) - entry)
            if horizon < len(dates) and dates[horizon] <= last
            else np.nan
        )
        rows.append(
            {
                "entry": dates[i],
                "exit": dates[i + 1],
                "origin": origin.name,
                "signal": dates[i - lag + 1],
                "contract_id": origin.start,
                "entry_mark": entry,
                "exit_mark": price(i + 1, origin),
                "model": origin.matched_model,
                "local": origin.matched_local,
                "previous": origin.previous,
                "regime": int(origin.regime),
                "horizon": observed,
            }
        )
    return pd.DataFrame(rows).set_index("entry")


def side_path(signal, delivery):
    if not np.isfinite(signal).all():
        raise ValueError("Missing forecast")
    held = 0
    prior = None
    result = []
    for prediction, month in zip(signal, delivery, strict=True):
        if month != prior or held * prediction <= 0:
            held = 0
        if abs(prediction) > HURDLE:
            held = int(np.sign(prediction))
        result.append(held)
        prior = month
    return result


def simulate(panel):
    positions = pd.DataFrame(
        {
            key: side_path(panel[key], panel.contract_id)
            for key in ("model", "local", "previous")
        },
        index=panel.index,
    )
    positions = positions.assign(cash=0, long=1, short=-1)
    gross, turnover = account(panel, positions)
    return positions, gross, turnover


def net(gross, turnover, ticks):
    return gross - turnover * (ticks * TICK + FEE) / 2


def comparisons(daily):
    """Re-use each circular sample across all controls. No active-day filtering."""
    rng = np.random.default_rng(261220)
    gap = daily[list(REFERENCES)].rsub(daily.model, axis=0)
    n = len(daily)
    means = gap.mean().to_numpy()
    residuals = gap.to_numpy() - means
    records = []
    for block in (5, 10, 20):
        length = (n + block - 1) // block
        # Vectorised repeated block sums, accounting for the final partial block.
        cumulative = np.vstack(
            [np.zeros(len(means)), np.tile(residuals, (2, 1)).cumsum(axis=0)]
        )
        starts = rng.integers(n, size=(4000, length))
        ends = starts + block
        ends[:, -1] -= length * block - n
        boot = (cumulative[ends] - cumulative[starts]).sum(axis=1) / n
        adjusted = np.minimum(1, 12 * (1 + (boot >= means).sum(axis=0)) / 4001)
        for j, key in enumerate(REFERENCES):
            records.append(
                {
                    "reference": key,
                    "block": block,
                    "gain_gbp": means[j] * n,
                    "adjusted_p": adjusted[j],
                }
            )
    return pd.DataFrame(records)


def summarise(panel, positions, gross, turnover):
    pnl = net(gross, turnover, 1)
    months = pnl.groupby(pnl.index.to_period("M")).sum()
    cumulative = pnl.cumsum()
    switches = panel.contract_id.ne(panel.contract_id.shift())
    days = positions.abs()
    stats = pd.DataFrame(
        {
            "active": days.sum(),
            "sides": turnover.sum(),
            "rolls": ((days * days.shift(fill_value=0)).loc[switches]).sum(),
            "gross": gross.sum(),
            "costs": (gross - pnl).sum(),
            "net": pnl.sum(),
            "double": net(gross, turnover, 2).sum(),
            "four": net(gross, turnover, 4).sum(),
            "without_day": pnl.sum() - pnl.max(),
            "without_month": pnl.sum() - months.max(),
            "drawdown": (cumulative - cumulative.cummax().clip(lower=0)).min(),
            "break_even_ticks": (
                2 * gross.sum() / turnover.sum().replace(0, np.nan) - FEE
            )
            / TICK,
        }
    )
    return stats.rename_axis("rule").reset_index()


def score(name, obs, model, old, local):
    data = pd.DataFrame(
        {"actual": obs, "model": model, "previous": old, "local": local}
    ).dropna(subset="actual")
    if data.empty or not np.isfinite(data).all().all():
        raise ValueError("Incomplete matched evaluation")
    data["unchanged"] = 0.0
    loss = (data.model - data.actual) ** 2
    rows = []
    for key in ("unchanged", "previous", "local"):
        base = (data[key] - data.actual) ** 2
        adjusted = p_value(base - loss, 42, 4) if key != "local" else np.nan
        rows.append(
            {
                "target": name,
                "reference": key,
                "count": len(loss),
                "rmse": np.sqrt(loss.mean()),
                "reference_rmse": np.sqrt(base.mean()),
                "skill": 1 - loss.mean() / base.mean() if base.mean() else np.nan,
                "direction": (np.sign(data.model) == np.sign(data.actual)).mean(),
                "adjusted_p": adjusted,
            }
        )
    return rows


def evaluate(curves, frame, marks):
    forecasts_out = []
    bands = []
    for label in ("original", "matched"):
        part = frame.loc["2019":].dropna(subset=[label + "_actual"])
        actual = part[label + "_actual"]
        forecasts_out.extend(
            score(
                label,
                actual,
                part[label + "_model"],
                part.previous,
                part[label + "_local"],
            )
        )
        low, high = part[label + "_low"], part[label + "_high"]
        bands.append(
            {
                "target": label,
                "coverage": actual.between(low, high).mean(),
                "mean_width": (high - low).mean(),
            }
        )
    summary, years, tests, regimes, checks = [], [], [], [], []
    actual_ice = []
    for sample in SAMPLES:
        panel = execution(curves, frame, marks, sample)
        if sample != "proxy":
            actual_ice.append(panel)
        positions, gross, turnover = simulate(panel)
        stats = summarise(panel, positions, gross, turnover)
        late = net(*simulate(execution(curves, frame, marks, sample, lag=3))[1:], 1)
        stats["extra_delay"] = stats.rule.map(late.sum())
        summary.append(stats.assign(sample=sample, sessions=len(panel)))
        pnl = net(gross, turnover, 1)
        stressed = net(gross, turnover, 2)
        inference = comparisons(pnl)
        tests.append(inference.assign(sample=sample))
        for year, subset in pnl.groupby(pnl.index.year):
            years.append(
                {
                    "sample": sample,
                    "year": year,
                    "active": positions.model.loc[subset.index].abs().sum(),
                    "double": stressed.model.loc[subset.index].sum(),
                    **subset.sum().to_dict(),
                }
            )
        for value, regime in ((-1, "easing"), (0, "flat"), (1, "tightening")):
            chosen = panel.regime == value
            regimes.append(
                {
                    "sample": sample,
                    "regime": regime,
                    "sessions": int(chosen.sum()),
                    "active": positions.model.loc[chosen].abs().sum(),
                    "double": stressed.model.loc[chosen].sum(),
                }
            )
        model = stats.loc[stats.rule == "model"].iloc[0]
        dsr = (
            deflated_sharpe(pnl.model, 100)["deflated_sharpe"]
            if pnl.model.std() > 0
            else 0.0
        )
        checks.append(
            {
                "sample": sample,
                "worst_adjusted_p": inference.adjusted_p.max(),
                "dsr100": dsr,
                "cost_pass": min(
                    model.net, model.double, model.without_day, model.without_month
                )
                > 0,
                "edge_pass": inference.gain_gbp.min() > 0
                and inference.adjusted_p.max() < 0.05
                and dsr >= 0.95,
            }
        )
        audit = panel.assign(
            position=positions.model,
            sides=turnover.model,
            gross=gross.model,
            net=pnl.model,
            double=stressed.model,
        )
        save(audit.reset_index(), OUT / f"private/{sample}.csv")
    ice = pd.concat(actual_ice)
    forecasts_out += score("ice", ice.horizon, ice.model, ice.previous, ice.local)
    scores = pd.DataFrame(forecasts_out)
    diagnostic = scores.loc[(scores.target != "ice") & (scores.reference != "local")]
    regime_table = pd.DataFrame(regimes)
    pooled = (
        regime_table.assign(
            group=np.where(regime_table["sample"].eq("proxy"), "proxy", "ice")
        )
        .groupby(["group", "regime"])[["active", "double"]]
        .sum()
    )
    gates = pd.DataFrame(checks)
    gates["regime_pass"] = [
        ((pooled.loc[g].active >= 20) & (pooled.loc[g].double > 0)).all()
        for g in ("proxy", "ice", "ice")
    ]
    gates["forecast_pass"] = (
        (diagnostic.skill > 0) & (diagnostic.adjusted_p < 0.05)
    ).all()
    gates["passed"] = gates[
        ["cost_pass", "edge_pass", "regime_pass", "forecast_pass"]
    ].all(axis=1)
    return {
        "summary": pd.concat(summary),
        "forecast": scores,
        "bands": pd.DataFrame(bands),
        "annual": pd.DataFrame(years),
        "inference": pd.concat(tests),
        "regimes": regime_table,
        "verdict": gates,
    }


def main():
    curves, bank, external = inputs()
    frame = forecasts(curves, bank, external)
    tables = evaluate(curves, frame, broker())
    for key, table in tables.items():
        save(table, OUT / f"{key}.csv")
    print(tables["summary"].query("rule == 'model'").round(3).to_string(index=False))
    print(tables["verdict"].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
