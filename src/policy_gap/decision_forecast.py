"""Cut, hold or rise at eight central banks. See DECISION_PROTOCOL.md."""

from __future__ import annotations

import sys
from itertools import pairwise, product
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import log_softmax, softmax

from policy_gap import decision_data as dd
from policy_gap import world_trend as wt
from policy_gap.daily_futures import bootstrap
from policy_gap.forecast_log import append, ledger_records, sha256, verify_chain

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
LOCKED = {"features": "own_world", "pooling": "by_bank", "window": 183}
BENCHMARK = {"features": "market", "pooling": "by_bank"}
RECENT = pd.Timestamp("2024-04-01")
LEDGER = dd.ROOT / "research/strengthening/decision_ledger.jsonl"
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


def check_levels(calendar, rates) -> None:
    """The policy rate rebuilt from the calendar must equal the official one."""
    for bank, start in starting_levels(calendar, rates).items():
        own = calendar[(calendar.bank == bank) & calendar.change_bp.notna()]
        rebuilt = start + own.set_index("date").change_bp.cumsum() / 100
        # Read each level a day before the next announcement.
        days = own.date.iloc[1:] - DAY
        official = rates[bank].policy.asof(days).to_numpy()
        if not np.allclose(rebuilt.to_numpy()[:-1], official, atol=0.011):
            raise ValueError(f"Calendar and policy rate disagree for {bank}")


def load() -> tuple:
    dd.verify()
    calendar, rates = dd.load_calendar(), dd.load_rates()
    check_levels(calendar, rates)
    return calendar, rates, economy_scores()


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


# The test.


def past_frequencies(table, forecasts) -> np.ndarray:
    """Share of cuts, holds and rises among the bank's own earlier decisions."""
    once = table.drop_duplicates(["bank", "target"])
    out = []
    for row in forecasts.itertuples():
        seen = once[(once.bank == row.bank) & (once.target < row.issue)].actual
        out.append((1 + np.bincount(seen, minlength=3)) / (3 + len(seen)))
    return np.array(out)


def kelly_tickets(p: np.ndarray, price: np.ndarray) -> np.ndarray:
    """Wealth shares that maximise expected log growth across exclusive tickets."""
    order = np.argsort(-p / price)
    reserve, chosen = 1.0, []
    for k in order:
        if p[k] / price[k] <= reserve:
            break
        chosen.append(k)
        reserve = (1 - p[chosen].sum()) / (1 - price[chosen].sum())
    stake = np.zeros(3)
    stake[chosen] = p[chosen] - reserve * price[chosen]
    return stake


def growth(p: np.ndarray, q: np.ndarray, actual: np.ndarray) -> np.ndarray:
    """Log growth of quarter-Kelly paper bets against the benchmark's odds."""
    out = []
    for a, b, k in zip(p, q, actual, strict=True):
        price = b + TICKET_COST
        stake = KELLY * kelly_tickets(a, price)
        out.append(np.log(1 - stake.sum() + stake[k] / price[k]))
    return np.array(out)


def chance(values: np.ndarray, dates: pd.Series) -> float:
    """Largest block-bootstrap p-value for a positive total, doubled for two leads."""
    monthly = pd.Series(values, pd.PeriodIndex(dates, freq="M")).groupby(level=0).sum()
    monthly = monthly.reindex(
        pd.period_range(monthly.index.min(), monthly.index.max(), freq="M"),
        fill_value=0.0,
    )
    frame = monthly.to_frame("x")
    worst = max(bootstrap(frame, b).adjusted_p.iloc[0] for b in (3, 6, 12))
    return float(min(1, 2 * worst))


def without_best_year(values, dates) -> float:
    years = pd.Series(np.asarray(values)).groupby(dates.dt.year.to_numpy()).sum()
    return float(years.sum() - years.max())


def compare(table, lead, first, last) -> pd.DataFrame:
    """Model, market benchmark and past frequencies on the same decisions."""
    model, market = (
        walk_forward(table, lead, FEATURES[v["features"]], v["pooling"], first, last)
        for v in (LOCKED, BENCHMARK)
    )
    rows = model.rename(columns={s: f"model_{s}" for s in STATES})
    rows[[f"market_{s}" for s in STATES]] = market[list(STATES)]
    rows[[f"frequency_{s}" for s in STATES]] = past_frequencies(table, model)
    keys = ["bank", "target", "lead"]
    step = "step_one" if lead == "one_week" else "step_three"
    rows = rows.merge(table[[*keys, step]], on=keys, validate="one_to_one")
    rows["priced_bp"] = 25 * rows.pop(step)
    p, q = (rows[[f"{n}_{s}" for s in STATES]].to_numpy() for n in ("model", "market"))
    rows["growth"] = growth(p, q, rows.actual.to_numpy())
    return rows


def outcome_losses(rows, name) -> np.ndarray:
    p = rows[[f"{name}_{s}" for s in STATES]].to_numpy()
    return -np.log(p[np.arange(len(p)), rows.actual.to_numpy()])


def measure(rows) -> dict:
    actual = rows.actual.to_numpy()
    moved = actual != 1
    out = {"decisions": len(rows), "moves": int(moved.sum())}
    out["hold_accuracy"] = float((~moved).mean())
    for name in ("model", "market", "frequency"):
        p = rows[[f"{name}_{s}" for s in STATES]].to_numpy()
        calls = p.argmax(axis=1)
        out[f"{name}_correct"] = int((calls == actual).sum())
        out[f"{name}_accuracy"] = float((calls == actual).mean())
        out[f"{name}_moves_called"] = int((calls == actual)[moved].sum())
        out[f"{name}_false_moves"] = int(((calls != 1) & (calls != actual)).sum())
        out[f"{name}_log_loss"] = float(outcome_losses(rows, name).mean())
        out[f"{name}_brier"] = float(((p - np.eye(3)[actual]) ** 2).sum(1).mean())
    live = rows.priced_bp.abs() >= 5
    out["priced_decisions"] = int(live.sum())
    for name in ("model", "market"):
        calls = rows[[f"{name}_{s}" for s in STATES]].to_numpy().argmax(axis=1)
        out[f"{name}_accuracy_when_priced"] = float((calls == actual)[live].mean())
    out["growth"] = float(rows.growth.sum())
    return out


def verdict(rows) -> dict:
    m = measure(rows)
    gain = outcome_losses(rows, "market") - outcome_losses(rows, "model")
    over_past = outcome_losses(rows, "frequency") - outcome_losses(rows, "model")
    by_bank = pd.Series(gain).groupby(rows.bank.to_numpy()).sum()
    numbers = {
        "p_past": chance(over_past, rows.target),
        "p_market": chance(gain, rows.target),
        "gain_without_best_year": without_best_year(gain, rows.target),
        "banks_better": int((by_bank > 0).sum()),
        "p_growth": chance(rows.growth.to_numpy(), rows.target),
        "growth_without_best_year": without_best_year(rows.growth, rows.target),
    }
    predicts = {
        "beats_always_hold": m["model_accuracy"] > m["hold_accuracy"],
        "calls_half_of_moves": m["model_moves_called"] >= m["moves"] / 2,
        "beats_past": over_past.mean() > 0 and numbers["p_past"] < 0.05,
    }
    market = {
        "beats_market": gain.mean() > 0 and numbers["p_market"] < 0.05,
        "beats_market_without_best_year": numbers["gain_without_best_year"] > 0,
        "beats_market_at_four_banks": numbers["banks_better"] >= 4,
    }
    bets = {
        "growth_positive": m["growth"] > 0 and numbers["p_growth"] < 0.05,
        "growth_without_best_year_positive": numbers["growth_without_best_year"] > 0,
    }
    groups = {
        "predicts_decisions": predicts,
        "beats_the_market": market,
        "worth_betting_on": bets,
    }
    out = dict(numbers)
    for name, checks in groups.items():
        out |= {k: bool(v) for k, v in checks.items()} | {name: all(checks.values())}
    return out


def calibration(rows) -> pd.DataFrame:
    """Stated probabilities beside how often those outcomes happened."""
    out = []
    edges = [0, 0.05, 0.2, 0.4, 0.6, 0.8, 0.95, 1.0001]
    happened = np.eye(3)[rows.actual.to_numpy()].ravel()
    for name in ("model", "market"):
        p = rows[[f"{name}_{s}" for s in STATES]].to_numpy().ravel()
        for low, high in pairwise(edges):
            inside = (p >= low) & (p < high)
            out.append(
                {
                    "forecast": name,
                    "from": low,
                    "to": min(high, 1),
                    "outcomes": int(inside.sum()),
                    "mean_probability": p[inside].mean() if inside.any() else np.nan,
                    "share_happened": happened[inside].mean()
                    if inside.any()
                    else np.nan,
                }
            )
    return pd.DataFrame(out)


def score(calendar, rates, economy) -> dict[str, pd.DataFrame]:
    table = build_table(calendar, rates, economy, LOCKED["window"])
    forecasts = pd.concat(
        [compare(table, lead, *TEST) for lead in LEADS], ignore_index=True
    )
    results, verdicts, calibrations = [], [], []
    for lead, rows in forecasts.groupby("lead", sort=False):
        unseen = rows[rows.bank.isin(dd.UNSEEN)].reset_index(drop=True)
        groups = {"unseen": unseen, "unseen_recent": unseen[unseen.target >= RECENT]}
        groups |= {b: rows[rows.bank == b] for b in dd.BANKS}
        groups |= {str(y): g for y, g in unseen.groupby(unseen.target.dt.year)}
        results += [{"lead": lead, "group": n} | measure(g) for n, g in groups.items()]
        verdicts.append({"lead": lead} | verdict(unseen))
        calibrations.append(calibration(unseen).assign(lead=lead))
    return {
        "forecasts": forecasts.assign(actual=[STATES[a] for a in forecasts.actual]),
        "results": pd.DataFrame(results),
        "verdict": pd.DataFrame(verdicts),
        "calibration": pd.concat(calibrations, ignore_index=True),
    }


def test() -> dict[str, pd.DataFrame]:
    tables = score(*load())
    OUT.mkdir(parents=True, exist_ok=True)
    for name, frame in tables.items():
        frame.to_csv(OUT / f"{name}.csv", index=False, float_format="%.10g")
    return tables


# Forecasts of coming decisions.


def next_forecasts(calendar, rates, economy, today) -> list[dict]:
    """The locked model and benchmark for every bank's next scheduled decision."""
    table = build_table(calendar, rates, economy, LOCKED["window"], today)
    gaps = {b: usual_gaps(r, LOCKED["window"]) for b, r in rates.items()}
    start = starting_levels(calendar, rates)
    out = []
    for bank in dd.BANKS:
        own = calendar[calendar.bank == bank]
        coming = own[(own.date > today) & (own.scheduled == 1)]
        if own[own.date < today].change_bp.isna().any() or coming.empty:
            print(f"{bank}: update the calendar or wait for the last decision's rate")
            continue
        target = coming.date.iloc[0]
        lead = "one_week" if (target - today).days <= 14 else "four_weeks"
        inputs = known_inputs(
            bank, target, today, calendar, rates, gaps, economy, start
        )
        step = "step_one" if lead == "one_week" else "step_three"
        if not np.isfinite([inputs[step], inputs["step_three"]]).all():
            print(f"{bank}: no recent market rate")
            continue
        # Some sites publish a week late, so say how old the price is.
        term = "one" if lead == "one_week" and bank != "NO" else "three"
        priced = rates[bank][term].loc[: today - DAY].dropna().index[-1]
        row = pd.DataFrame([{"bank": bank, **inputs}])
        past = usable(table, lead)
        past = past[past.target < today.to_period("M").to_timestamp()]
        record = {
            "bank": bank,
            "target": target.date().isoformat(),
            "days_ahead": (target - today).days,
            "model": lead,
            "counts": (target - today).days in LEADS.values(),
            "priced_bp": round(25 * inputs[step], 2),
            "priced_on": priced.date().isoformat(),
            "last_decision": int(inputs["own"]),
            "other_banks": round(inputs["world"], 3),
        }
        for name, v in (("forecast", LOCKED), ("market", BENCHMARK)):
            features = FEATURES[v["features"]]
            beta = fit(
                design(past, lead, features, v["pooling"]), past.actual.to_numpy()
            )
            p = softmax(design(row, lead, features, v["pooling"])[0] @ beta)
            record[name] = {s: round(float(x), 4) for s, x in zip(STATES, p)}
        record["call"] = max(record["forecast"], key=record["forecast"].get)
        out.append(record)
    return out


def record_forecasts(now: pd.Timestamp | None = None, write=True) -> bool:
    """Add one entry per bank to the ledger. True when every rate is today's.

    A bank whose download failed waits for the next try. From 22:00 UTC its last
    good copy is used, which the entry says.
    """
    now = now or pd.Timestamp.now(tz="UTC")
    today = now.tz_convert("UTC").tz_localize(None).normalize()
    signal = today.date().isoformat()
    if LEDGER.exists():
        verify_chain(LEDGER)
    done = {(r["signal"], r["bank"]) for r in ledger_records(LEDGER)}
    rates, view, failed = dd.live_rates(today)
    calendar = dd.complete_calendar(dd.load_calendar(), rates, today)
    digests = {
        n: sha256((view / n).read_bytes())
        for n in dd.live_sources(today)
        if (view / n).exists()
    }
    code = sha256(Path(__file__).read_bytes() + Path(dd.__file__).read_bytes())
    # The locked model does not use the economy score.
    economy = {b: pd.Series(dtype=float) for b in dd.BANKS}
    for item in next_forecasts(calendar, rates, economy, today):
        older = sorted(n for n in failed if dd.bank_of(n) == item["bank"])
        print(item["bank"], item["target"], item["call"], item["forecast"])
        if not write or (signal, item["bank"]) in done:
            continue
        if older and now.hour < 22:
            print(f"{item['bank']}: waiting for {', '.join(older)}")
            continue
        entry = {"signal": signal, "recorded_at": now.isoformat(), **item}
        entry |= {"older_files": older, "code_sha256": code, "inputs_sha256": digests}
        append(entry, LEDGER)
    if write:
        entries = ledger_records(LEDGER)
        live = live_score(entries, calendar)
        OUT.mkdir(parents=True, exist_ok=True)
        live.to_csv(OUT / "live.csv", index=False)
        print(
            f"{len(entries)} entries, {sum(e['counts'] for e in entries)} that count, "
            f"{len(live)} decided, {int(live.correct.sum())} right"
        )
        dd.prune(today, {e["signal"] for e in entries if e["counts"]})
    return not failed


def live_score(entries, calendar) -> pd.DataFrame:
    """Forecasts that count and whose decision is known."""
    decided = calendar[calendar.change_bp.notna()].set_index(["bank", "date"])
    rows = []
    for e in entries:
        key = (e["bank"], pd.Timestamp(e["target"]))
        if not e["counts"] or key not in decided.index:
            continue
        if e["recorded_at"][:10] != e["signal"] or e["signal"] >= e["target"]:
            raise ValueError("A forecast was not recorded on its own day")
        actual = STATES[int(np.sign(decided.loc[key, "change_bp"])) + 1]
        rows.append(
            {
                "bank": e["bank"],
                "target": e["target"],
                "model": e["model"],
                "call": e["call"],
                "actual": actual,
                "correct": e["call"] == actual,
                "log_loss": -np.log(max(e["forecast"][actual], 1e-4)),
                "market_log_loss": -np.log(max(e["market"][actual], 1e-4)),
            }
        )
    columns = ["bank", "target", "model", "call", "actual", "correct"]
    return pd.DataFrame(rows, columns=[*columns, "log_loss", "market_log_loss"])


if __name__ == "__main__":
    actions = {
        "develop": develop,
        "test": test,
        "record": record_forecasts,
        "check": lambda: record_forecasts(write=False),
    }
    if len(sys.argv) != 2 or sys.argv[1] not in actions:
        raise SystemExit(
            "Use: python -m policy_gap.decision_forecast " + "|".join(actions)
        )
    if actions[sys.argv[1]]() is False:
        raise SystemExit("Some rates are not available yet")
