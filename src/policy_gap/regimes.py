"""Fixed regime stability challenge for the archived SONIA experiments."""

from pathlib import Path

import numpy as np
import pandas as pd

from policy_gap.daily_futures import (
    FEE,
    SPLIT,
    TICK,
    account,
    bootstrap,
    daily_panel,
    daily_study,
    historical_challenge,
    positions,
)
from policy_gap.strengthening import RAW, ROOT, source_manifest, verify_prior_evidence
from policy_gap.strengthening_market import SONIA_POINT_VALUE, broker_evidence

GBP_PER_BP = SONIA_POINT_VALUE / 100
CANDIDATES = ["continuation", "pooled_ridge"]
STATES = ["easing", "flat", "tightening"]


def policy_change(rates, signals):
    dates = pd.DatetimeIndex(signals)

    def prior(days):
        offsets = (
            rates.index.searchsorted(dates - pd.Timedelta(days=days), side="left") - 1
        )
        if (offsets < 0).any():
            raise ValueError("Insufficient policy history")
        return rates.to_numpy()[offsets]

    return np.round(100 * (prior(0) - prior(91)), 8)


def features(gap, move):
    level = np.clip(gap / 25, -4, 4)
    change = np.clip(move / 25, -4, 4)
    return np.column_stack([level, change, level * change])


def expanding_predictions(history, x, signals, predictors):
    """Monthly fitted curves become eligible two days after their source date."""
    available = pd.DatetimeIndex(history.exit) + pd.Timedelta(days=2)
    if not available.is_monotonic_increasing:
        raise ValueError("Outcomes must be ordered")
    counts = available.searchsorted(signals, side="right")
    prediction = np.full(len(signals), np.nan)
    for n in np.unique(counts[counts >= 60]):
        train = x[:n]
        weights = np.linalg.solve(
            train.T @ train + 24 * np.eye(3),
            train.T @ history.long_change_bp.to_numpy()[:n],
        )
        mask = counts == n
        prediction[mask] = predictors[mask] @ weights
    return prediction, counts


def signals_for(panel, rates, history, train):
    move = policy_change(rates, panel.signal)
    gap = panel.gap_bp.to_numpy()
    scores, counts = expanding_predictions(
        history, train, panel.signal, features(gap, move)
    )
    valid = counts >= 60
    frame = panel.assign(
        regime=np.select(
            [move < 0, move > 0], ["easing", "tightening"], default="flat"
        ),
        move_bp=move,
        training_months=counts,
        ridge_bp=scores,
        continuation=(gap - 0.5 * move) / 10,
        pooled_ridge=scores * GBP_PER_BP / (2 * TICK + FEE),
    )
    frame = frame.loc[valid].copy()
    return frame, positions(frame[CANDIDATES])


def evaluate(label, panel, net, stressed, sides):
    monthly = label == "ois_proxy"
    blocks = (3, 6, 12) if monthly else (5, 10, 20)
    if not net.index.equals(panel.index) or not np.isfinite(net).all().all():
        raise ValueError("Unmatched or missing returns")
    inference = {b: bootstrap(net, b) for b in blocks}
    summary, breakdown = [], []
    for name in net.columns:
        pnl = net[name]
        by_month = pnl.groupby(panel.exit.dt.to_period("M")).sum()
        ex_month = pnl.sum() - by_month.max()
        ex_day = pnl.sum() - pnl.max()
        tests = {
            f"p_block_{b}": f.loc[name, "adjusted_p"] for b, f in inference.items()
        }
        worst = max(tests.values())
        summary.append(
            {
                "sample": label,
                "strategy": name,
                "observations": len(net),
                "family_size": net.shape[1],
                "net_gbp": pnl.sum(),
                "double_gbp": stressed[name].sum(),
                "ex_best_month_gbp": ex_month,
                "ex_best_observation_gbp": ex_day,
                "worst_adjusted_p": worst,
                **tests,
                "passes_sample": worst < 0.05
                and stressed[name].sum() > 0
                and ex_month > 0
                and ex_day > 0,
            }
        )
        for state in STATES:
            mask = panel.regime.eq(state)
            breakdown.append(
                {
                    "market": "monthly" if monthly else "daily",
                    "sample": label,
                    "strategy": name,
                    "regime": state,
                    "observations": int(mask.sum()),
                    "active": int(sides.loc[mask, name].abs().sum()),
                    "net_gbp": pnl[mask].sum(),
                    "double_gbp": stressed.loc[mask, name].sum(),
                }
            )
    return summary, breakdown


def run(destination: Path):
    verify_prior_evidence()
    source_manifest()
    bank = pd.read_csv(ROOT / "data/raw/bank_rate.csv")
    rates = bank.set_index(
        pd.to_datetime(bank.DATE, format="%d %b %Y")
    ).IUDBEDR.sort_index()
    curves = pd.read_parquet(ROOT / "data/metadata/ois.parquet")
    earlier = historical_challenge(curves, bank)
    history = earlier[earlier.strategy == "anchor"].set_index("entry")
    x = features(history.gap_bp.to_numpy(), policy_change(rates, history.signal))
    sample, sides = signals_for(history, rates, history, x)
    old = earlier.pivot(index="entry", columns="strategy", values="net_gbp").loc[
        sample.index
    ]
    gross = sides.mul(sample.long_change_bp * GBP_PER_BP, axis=0)
    net = gross - sides.abs() * (TICK + FEE)
    old_stress = earlier.pivot(
        index="entry", columns="strategy", values="double_gbp"
    ).loc[sample.index]
    old_sides = earlier.pivot(index="entry", columns="strategy", values="side").loc[
        sample.index
    ]
    summary, breakdown = evaluate(
        "ois_proxy",
        sample,
        old.join(net),
        old_stress.join(net - sides.abs() * TICK),
        old_sides.join(sides),
    )
    broker = broker_evidence(RAW)
    daily = daily_panel(
        broker["broker_historical_bars"],
        broker["broker_contract_registry"],
        pd.DatetimeIndex(curves.date.unique()).sort_values(),
        bank,
    )
    daily["gap_bp"] = daily.anchor * 10
    daily, targets = signals_for(daily, rates, history, x)
    _, audit = daily_study(
        broker, pd.DatetimeIndex(curves.date.unique()).sort_values(), bank
    )
    prior = audit.pivot(index="entry", columns="strategy", values="net_gbp")
    old_sides = audit.pivot(index="entry", columns="strategy", values="side")
    old_turnover = audit.pivot(index="entry", columns="strategy", values="turnover")
    if not daily.index.equals(prior.index) or prior.shape[1] != 12:
        raise ValueError("Rebuild the full daily comparison first")
    for name, group in [
        ("daily_2025", daily[daily.index < SPLIT]),
        ("daily_2026", daily[daily.index >= SPLIT]),
    ]:
        book = old_sides.loc[group.index].join(targets.loc[group.index])
        gross, units = account(group, book)
        net = gross - units * (TICK + FEE) / 2
        if not np.allclose(net[prior.columns], prior.loc[group.index]) or not units[
            prior.columns
        ].equals(old_turnover.loc[group.index]):
            raise ValueError("Daily benchmark accounting mismatch")
        main, detail = evaluate(name, group, net, net - units * TICK / 2, book)
        summary.extend(main)
        breakdown.extend(detail)
    scores = pd.DataFrame(summary)
    detail = pd.DataFrame(breakdown)
    states = detail.groupby(["market", "strategy", "regime"], as_index=False)[
        ["observations", "active", "net_gbp", "double_gbp"]
    ].sum()
    states["covered"] = states.active >= np.where(states.market.eq("monthly"), 6, 20)
    states["passes_regime"] = states.covered & states.double_gbp.gt(0)
    passed = (
        scores.groupby("strategy").passes_sample.all()
        & states.groupby("strategy").passes_regime.all()
    )
    scores["candidate"] = scores.strategy.isin(CANDIDATES)
    scores["passes_all"] = scores.candidate & scores.strategy.map(passed)
    destination.mkdir(exist_ok=True, parents=True)
    for key, data in [("scores", scores), ("regimes", states), ("breakdown", detail)]:
        data.to_csv(destination / (key + ".csv"), index=False)
    print(
        scores[scores.candidate][
            [
                "strategy",
                "sample",
                "net_gbp",
                "double_gbp",
                "worst_adjusted_p",
                "passes_all",
            ]
        ]
        .round(4)
        .to_string(index=False)
    )
    print(states[states.strategy.isin(CANDIDATES)].round(2).to_string(index=False))


if __name__ == "__main__":
    run(ROOT / "outputs/regimes")
