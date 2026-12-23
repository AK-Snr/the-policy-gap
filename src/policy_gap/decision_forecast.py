"""Cut, hold or rise at eight central banks. See DECISION_PROTOCOL.md."""

from __future__ import annotations

import sys
from itertools import product

import numpy as np
import pandas as pd
from scipy.special import log_softmax, softmax

from policy_gap import decision_data as dd
from policy_gap import world_trend as wt

OUT = dd.ROOT / "outputs/decisions"
STATES = ("cut", "hold", "rise")
SIGNED = np.array([-1.0, 0.0, 1.0])
LEADS = {"one_week": 7, "four_weeks": 28}
DAY = pd.Timedelta(days=1)
ECONOMY = {
    "US": ["USA"],
    "EA": ["DEU", "FRA", "ITA", "ESP"],
    "CA": ["CAN"],
    "AU": ["AUS"],
    "SE": ["SWE"],
    "NO": ["NOR"],
    "CZ": ["CZE"],
    "UK": ["GBR"],
}
FEATURES = {
    "market": (),
    "own": ("own",),
    "own_world": ("own", "world"),
    "own_economy": ("own", "economy"),
    "all": ("own", "world", "economy"),
}
WINDOWS = (183, 365)
POOLING = ("shared", "by_bank")
PENALTY = 2.0
BANK_PENALTY = 8.0
FIRST = pd.Timestamp("2001-01-01")
DEVELOPMENT = (pd.Timestamp("2004-01-01"), pd.Timestamp("2012-12-31"))
TEST = (pd.Timestamp("2013-01-01"), pd.Timestamp("2026-12-23"))
TICKET_COST = 0.01
KELLY = 0.25


# Inputs known on the issue day.


def usual_gaps(rates: pd.DataFrame, window: int) -> dict[str, pd.Series]:
    """Median gap between a rate and the policy rate that followed over its term."""
    out = {}
    for name, m in (("one", 30), ("three", 91)):
        # Mean policy rate over the m days after each day, known m days later.
        ahead = rates.policy.rolling(m).mean().shift(-m)
        gap = (rates[name] - ahead).shift(m)
        out[name] = gap.rolling(window, min_periods=15).median()
    return out


def market_step(rates, gaps, name, term, level, issue, target, delay) -> float:
    """Priced change at the target meeting in units of 25 bp."""
    known = rates[name].loc[: issue - DAY].dropna()
    if known.empty or (issue - known.index[-1]).days > 14:
        return np.nan
    day = known.index[-1]
    left = term - (target - day).days - delay
    gap = gaps[name].loc[day]
    if left < 5 or not np.isfinite(gap):
        return np.nan
    return float(np.clip((known.iloc[-1] - level - gap) * term / left * 4, -2, 2))


def economy_scores() -> dict[str, pd.Series]:
    """Positive means inflation and growth have been rising."""
    scores = {b: [-wt.economic(c) for c in cs] for b, cs in ECONOMY.items()}
    return {b: pd.concat(s, axis=1).mean(axis=1) for b, s in scores.items()}


def issue_day(target, previous, lead: str):
    issue = target - LEADS[lead] * DAY
    return issue if lead == "one_week" else max(issue, previous + 2 * DAY)


def known_inputs(bank, target, issue, calendar, rates, gaps, economy, start) -> dict:
    past = calendar[(calendar.date < issue) & calendar.change_bp.notna()]
    own = past[past.bank == bank]
    level = start[bank] + own.change_bp.sum() / 100
    delay = dd.EFFECTIVE[bank]
    steps = {
        f"step_{name}": market_step(
            rates[bank], gaps[bank], name, term, level, issue, target, delay
        )
        for name, term in (("one", 30), ("three", 91))
    }
    if bank == "NO":
        steps["step_one"] = steps["step_three"]
    others = past[(past.bank != bank) & (past.date >= issue - 100 * DAY)]
    latest = np.sign(others.groupby("bank").change_bp.last())
    month = economy[bank].get(issue.to_period("M"), np.nan)
    return {
        **steps,
        "own": float(np.sign(own.change_bp.iloc[-1])) if len(own) else 0.0,
        "world": float(latest.mean()) if len(latest) else 0.0,
        "economy": float(np.clip(month, -2, 2)) if np.isfinite(month) else 0.0,
    }


def starting_levels(calendar, rates) -> dict[str, float]:
    """Policy rate just before each bank's first listed change."""
    out = {}
    for bank, rows in calendar[calendar.change_bp.notna()].groupby("bank"):
        out[bank] = float(rates[bank].policy.asof(rows.date.iloc[0] - DAY))
    return out


def build_table(calendar, rates, economy, window, until=TEST[1]) -> pd.DataFrame:
    """One row for each scheduled decision and each forecast of it."""
    gaps = {b: usual_gaps(r, window) for b, r in rates.items()}
    start = starting_levels(calendar, rates)
    rows = []
    for bank, own in calendar[calendar.change_bp.notna()].groupby("bank"):
        dates = own.date.to_numpy()
        for i, row in enumerate(own.itertuples()):
            if i == 0 or not row.scheduled or not FIRST <= row.date <= until:
                continue
            for lead in LEADS:
                issue = issue_day(row.date, pd.Timestamp(dates[i - 1]), lead)
                rows.append(
                    {
                        "bank": bank,
                        "target": row.date,
                        "lead": lead,
                        "issue": issue,
                        "actual": int(np.sign(row.change_bp)) + 1,
                        **known_inputs(
                            bank,
                            row.date,
                            issue,
                            calendar,
                            rates,
                            gaps,
                            economy,
                            start,
                        ),
                    }
                )
    return pd.DataFrame(rows).sort_values(["target", "bank"], ignore_index=True)


# Model.


def design(table, lead, features, pooling) -> np.ndarray:
    """Rows by outcomes by inputs. Cuts and rises share parameters."""
    names = ["step_one"] * (lead == "one_week") + ["step_three", *features]
    values = table[names].to_numpy(float)
    moves = np.abs(SIGNED)
    parts = [np.broadcast_to(moves, (len(table), 3))[:, :, None]]
    parts.append(moves[None, :, None] * np.abs(values)[:, None, :])
    parts.append(SIGNED[None, :, None] * values[:, None, :])
    x = np.concatenate(parts, axis=2)
    if pooling == "shared":
        return x
    member = (table.bank.to_numpy()[:, None] == np.array(dd.BANKS)).astype(float)
    own = x[:, :, None, :] * member[:, None, :, None]
    # Scaling the inputs is the same as a larger penalty on their coefficients.
    own = own.reshape(len(table), 3, -1) * np.sqrt(PENALTY / BANK_PENALTY)
    return np.concatenate([x, own], axis=2)


def fit(x: np.ndarray, actual: np.ndarray, beta=None) -> np.ndarray:
    """Penalised maximum likelihood by Newton's method."""
    beta = np.zeros(x.shape[2]) if beta is None else beta.copy()
    y = np.eye(3)[actual]

    def value(b):
        log_p = log_softmax(x @ b, axis=1)
        return -(log_p * y).sum() + PENALTY * (b @ b)

    current = value(beta)
    for _ in range(50):
        p = softmax(x @ beta, axis=1)
        gradient = np.einsum("ij,ijk->k", p - y, x) + 2 * PENALTY * beta
        if np.abs(gradient).max() < 1e-7:
            return beta
        weighted = (np.sqrt(p)[:, :, None] * x).reshape(-1, x.shape[2])
        mean = np.einsum("ij,ijk->ik", p, x)
        hessian = weighted.T @ weighted - mean.T @ mean
        hessian[np.diag_indices_from(hessian)] += 2 * PENALTY
        step = np.linalg.solve(hessian, gradient)
        size = 1.0
        while value(beta - size * step) > current + 1e-10 and size > 1e-6:
            size /= 2
        beta = beta - size * step
        current = value(beta)
    raise ValueError("Decision model did not converge")


def usable(table, lead) -> pd.DataFrame:
    """Drop decisions without a market rate. Both models see the same rows."""
    part = table[table.lead == lead]
    needed = ["step_three", *(["step_one"] if lead == "one_week" else [])]
    return part.dropna(subset=needed).reset_index(drop=True)


def walk_forward(table, lead, features, pooling, first, last) -> pd.DataFrame:
    """Refit monthly on decisions announced before the month of issue began."""
    rows = usable(table, lead)
    x = design(rows, lead, features, pooling)
    target, actual = rows.target.to_numpy(), rows.actual.to_numpy()
    month = rows.issue.dt.to_period("M").dt.to_timestamp().to_numpy()
    wanted = rows.target.between(first, last).to_numpy()
    probabilities = np.full((len(rows), 3), np.nan)
    beta = None
    for start in np.unique(month[wanted]):
        known = target < start
        beta = fit(x[known], actual[known], beta)
        now = wanted & (month == start)
        probabilities[now] = softmax(x[now] @ beta, axis=1)
    out = rows.loc[wanted, ["bank", "target", "lead", "issue", "actual"]].copy()
    out[list(STATES)] = probabilities[wanted]
    return out.reset_index(drop=True)


def log_loss(forecasts) -> np.ndarray:
    p = forecasts[list(STATES)].to_numpy()
    return -np.log(p[np.arange(len(p)), forecasts.actual.to_numpy()])


def load() -> tuple:
    dd.verify()
    return dd.load_calendar(), dd.load_rates(), economy_scores()


# Development.


def choose(table: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """The market benchmark, then the best other version, simpler if close."""
    market = table[table.features == "market"]
    benchmark = market.loc[market.score.idxmin()]
    rest = table[table.features != "market"]
    close = rest[rest.score <= rest.score.min() + 0.005].copy()
    close["inputs"] = close.features.map(lambda f: len(FEATURES[f]))
    close["pool"] = close.pooling.map(POOLING.index)
    order = ["inputs", "pool", "window", "score"]
    return benchmark, close.sort_values(order).iloc[0].drop(["inputs", "pool"])


def develop() -> pd.DataFrame:
    calendar, rates, economy = load()
    calendar = calendar[calendar.date <= DEVELOPMENT[1]]
    rates = {b: r.loc[: DEVELOPMENT[1]] for b, r in rates.items()}
    rows = []
    for window in WINDOWS:
        table = build_table(calendar, rates, economy, window, DEVELOPMENT[1])
        for pooling, name in product(POOLING, FEATURES):
            item = {"features": name, "pooling": pooling, "window": window}
            for lead in LEADS:
                f = walk_forward(table, lead, FEATURES[name], pooling, *DEVELOPMENT)
                calls = f[list(STATES)].to_numpy().argmax(axis=1)
                item[f"{lead}_decisions"] = len(f)
                item[f"{lead}_log_loss"] = log_loss(f).mean()
                item[f"{lead}_accuracy"] = (calls == f.actual).mean()
                item[f"{lead}_hold"] = (f.actual == 1).mean()
            item["score"] = np.mean([item[f"{lead}_log_loss"] for lead in LEADS])
            rows.append(item)
    out = pd.DataFrame(rows)
    benchmark, model = choose(out)
    out["role"] = ""
    out.loc[benchmark.name, "role"] = "benchmark"
    out.loc[model.name, "role"] = "model"
    OUT.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT / "development.csv", index=False, float_format="%.10g")
    return out


if __name__ == "__main__":
    if sys.argv[1:] == ["develop"]:
        develop()
    else:
        raise SystemExit("Use: python -m policy_gap.decision_forecast develop")
