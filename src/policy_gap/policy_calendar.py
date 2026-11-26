"""Official meeting dates, verified realised meetings and calendar-aware scenarios."""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd
from lxml import html

from policy_gap.behaviour import PolicyLogit, macro_features
from policy_gap.data import as_of
from policy_gap.macro_completion import latest_growth_information, model_feature_names


def official_calendar(path: Path) -> pd.DataFrame:
    tree = html.fromstring(path.read_bytes())
    rows = []
    for table in tree.xpath("//table"):
        previous = table.xpath("preceding::h2[1]")
        heading = " ".join(previous[0].text_content().split()) if previous else ""
        match = re.search(r"20\d{2}", heading)
        if match is None or "confirmed" not in heading.lower():
            continue
        year = int(match[0])
        for row in table.xpath(".//tr[td]"):
            text = " ".join(row.xpath("./td[1]")[0].text_content().split())
            day = pd.to_datetime(f"{text} {year}", format="%A %d %B %Y", errors="raise")
            stamp = pd.Timestamp(day.date()).tz_localize(
                "Europe/London"
            ) + pd.Timedelta(hours=12)
            rows.append(
                {
                    "date": str(day.date()),
                    "announcement_utc": stamp.tz_convert("UTC").isoformat(),
                    "status": "SOURCE_CONFIRMED_SCHEDULE",
                    "source": "https://www.bankofengland.co.uk/monetary-policy/upcoming-mpc-dates",
                }
            )
    f = pd.DataFrame(rows)
    if f.empty or f.date.duplicated().any():
        raise ValueError("Invalid official MPC calendar")
    return f.sort_values("date")


def realised_additions(
    calendar: pd.DataFrame, last_event: str, cutoff: str, raw_dir: Path
) -> pd.DataFrame:
    rows = []
    for row in calendar.itertuples():
        stamp = pd.Timestamp(row.announcement_utc)
        if not pd.Timestamp(last_event) < stamp < pd.Timestamp(cutoff):
            continue
        month = pd.Timestamp(row.date).strftime("%B").lower()
        year = pd.Timestamp(row.date).year
        path = raw_dir / f"mpc_{year}_{month}.html"
        if not path.exists():
            raise ValueError(f"Official realised MPC minutes missing: {path.name}")
        tree = html.fromstring(path.read_bytes())
        text = " ".join(tree.text_content().split())
        published = re.search(r"Published on\s+(\d{1,2}\s+[A-Za-z]+\s+20\d{2})", text)
        if (
            published is None
            or pd.to_datetime(published[1], format="%d %B %Y").date()
            != pd.Timestamp(row.date).date()
        ):
            raise ValueError(
                "Scheduled meeting is not verified by an actual publication date"
            )
        title = " ".join(tree.xpath("//h1")[0].text_content().split())
        if "Bank Rate" not in title and "Bank rate" not in title:
            raise ValueError("Unexpected MPC publication title")
        rows.append(
            {
                "Datetime": row.announcement_utc,
                "isMPC": True,
                "verification_title": title,
                "source": f"https://www.bankofengland.co.uk/monetary-policy-summary-and-minutes/{year}/{month}-{year}",
            }
        )
    return pd.DataFrame(rows)


def current_calendar_paths(
    decisions: pd.DataFrame,
    observations: pd.DataFrame,
    bank: pd.DataFrame,
    calendar: pd.DataFrame,
    origin: str,
    selected: str,
    seed: int,
    bootstrap_models: int = 60,
    draws_per_model: int = 100,
    gdp_vintages: pd.DataFrame | None = None,
) -> tuple[np.ndarray, np.ndarray, dict]:
    stamp = pd.Timestamp(origin)
    end = stamp + pd.Timedelta(days=365.25)
    meetings = calendar[
        (pd.to_datetime(calendar.announcement_utc, utc=True) > stamp)
        & (pd.to_datetime(calendar.announcement_utc, utc=True) < end)
    ]
    if len(meetings) < 6:
        raise ValueError("Insufficient confirmed MPC calendar coverage")
    offsets = (
        pd.to_datetime(meetings.announcement_utc, utc=True) - stamp
    ).dt.total_seconds().to_numpy() / (365.25 * 86400)
    training = decisions[pd.to_datetime(decisions.event, utc=True) < stamp]
    rate = float(bank[bank.date <= stamp.tz_localize(None)].rate.iloc[-1])
    features = macro_features(observations, origin, rate)
    available = as_of(observations, origin)
    for series, key, offset in [
        ("core", "core_gap", 2),
        ("services", "services_gap", 2),
        ("unemployment", "unemployment", 0),
        ("regular_pay", "regular_pay_growth", 0),
    ]:
        f = available[available.series == series].sort_values("period")
        features[key] = float(f.value.iloc[-1] - offset)
    features["high_inflation"] = float(features["inflation_gap"] > 1)
    features["weak_growth"] = float(features["growth"] < 0)
    features.update(latest_growth_information(observations, gdp_vintages, origin))
    names = model_feature_names(selected)
    empirical = (np.bincount(training.outcome, minlength=3) + 0.5) / (
        len(training) + 1.5
    )
    cuts = training.loc[training.change < 0, "change"].to_numpy()
    hikes = training.loc[training.change > 0, "change"].to_numpy()
    if len(cuts) == 0 or len(hikes) == 0:
        raise ValueError("Policy move-size history missing a direction")
    rng = np.random.default_rng(seed)
    paths = []
    n = len(training)
    for _ in range(bootstrap_models):
        starts = rng.integers(0, n, size=(n + 4) // 5)
        indices = ((starts[:, None] + np.arange(5)) % n).ravel()[:n]
        sample = training.iloc[indices]
        model = PolicyLogit().fit(sample[names].to_numpy(), sample.outcome.to_numpy())
        empirical = (np.bincount(sample.outcome, minlength=3) + 0.5) / (
            len(sample) + 1.5
        )
        x = np.repeat(
            np.array([features[k] for k in names])[None, :], draws_per_model, axis=0
        )
        rates = [x[:, 0].copy()]
        for __ in offsets:
            p = model.predict(x)
            if selected.endswith("empirical_50_50"):
                p = 0.5 * (p + empirical)
            u = rng.random(draws_per_model)
            changes = np.where(
                u < p[:, 0],
                rng.choice(cuts, draws_per_model),
                np.where(
                    u < p[:, 0] + p[:, 1], 0.0, rng.choice(hikes, draws_per_model)
                ),
            )
            x[:, 0] += changes
            rates.append(x[:, 0].copy())
        paths.append(np.column_stack(rates))
    metadata = {
        "origin": origin,
        "next_confirmed_meeting": meetings.date.iloc[0],
        "meeting_count": len(meetings),
        "selected_model": selected,
        "parameter_bootstrap_models": bootstrap_models,
        "policy_paths": bootstrap_models * draws_per_model,
        "macro_assumption": "Features fixed at information-date values; no full macro uncertainty model",
        "uncertainty_grade": "Policy draws plus block-bootstrap parameter variation; not calibrated physical coverage",
    }
    return np.concatenate(paths), offsets, metadata


def average_calendar_interval(
    paths: np.ndarray,
    offsets: np.ndarray,
    start: float,
    end: float,
    basis_bp: float = 0,
) -> np.ndarray:
    if not 0 <= start < end <= 1 or paths.shape[1] != len(offsets) + 1:
        raise ValueError("Invalid calendar path interval")
    boundaries = np.r_[0, offsets, 1]
    if (np.diff(boundaries) <= 0).any():
        raise ValueError("Meeting calendar must be strictly inside the horizon")
    weights = np.maximum(
        0, np.minimum(boundaries[1:], end) - np.maximum(boundaries[:-1], start)
    )
    cc = 36500 * np.log1p((paths + basis_bp / 100) / 36500)
    return cc @ weights / (end - start)
