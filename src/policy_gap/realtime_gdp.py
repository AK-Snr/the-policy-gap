"""ONS real-time GDP levels with explicit month-resolution availability."""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

MONTHS = {
    name: i + 1
    for i, name in enumerate(
        [
            "Jan",
            "Feb",
            "Mar",
            "Apr",
            "May",
            "Jun",
            "Jul",
            "Aug",
            "Sep",
            "Oct",
            "Nov",
            "Dec",
        ]
    )
}


def vintage_month(label: str) -> pd.Period | None:
    match = re.search(
        r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[-\s]+(\d{4}|\d{2})(?!\d)",
        str(label),
    )
    if not match:
        return None
    year = int(match[2])
    year = year + (1900 if year >= 50 else 2000) if year < 100 else year
    return pd.Period(year=year, month=MONTHS[match[1].title()], freq="M")


def read_gdp_vintages(path: Path) -> pd.DataFrame:
    book = pd.ExcelFile(path)
    frames = []
    quarantine = []
    for sheet in ["1961 - 1982", "1983 - 2003", "2004 - 2017", "2018 - "]:
        raw = pd.read_excel(book, sheet, header=None)
        periods = []
        indices = []
        for i, label in enumerate(raw.iloc[:, 0]):
            match = re.fullmatch(r"Q([1-4])\s+(\d{4})", str(label).strip())
            if match:
                periods.append(
                    pd.Period(year=int(match[2]), quarter=int(match[1]), freq="Q")
                )
                indices.append(i)
        for j, label in enumerate(raw.iloc[3, 1:], start=1):
            vintage = vintage_month(str(label))
            if vintage is None:
                numeric = pd.to_numeric(raw.iloc[indices, j], errors="coerce")
                if numeric.notna().any():
                    quarantine.append(
                        {
                            "sheet": sheet,
                            "source_vintage_label": str(label),
                            "reason": "Unparseable source vintage month; numeric column quarantined",
                        }
                    )
                continue
            values = pd.to_numeric(raw.iloc[indices, j], errors="coerce").to_numpy(
                dtype=float
            )
            f = pd.DataFrame({"period": [str(p) for p in periods], "level": values})
            f = f[np.isfinite(f.level) & (f.level > 0)].sort_values("period")
            if f.empty:
                continue
            future = [
                p
                for p in f.period
                if pd.Period(p, freq="Q").end_time.date() > vintage.end_time.date()
            ]
            if future:
                quarantine.append(
                    {
                        "sheet": sheet,
                        "source_vintage_label": str(label),
                        "vintage_month": str(vintage),
                        "reason": "Future observations contradict the header vintage date; entire column quarantined",
                        "future_observation_count": len(future),
                        "latest_contradicting_quarter": max(future),
                    }
                )
                continue
            f["growth_pct"] = f.level.pct_change(fill_method=None) * 100
            f["vintage_month"] = str(vintage)
            f["available_at"] = (vintage + 1).start_time.tz_localize("UTC").isoformat()
            f["source_vintage_label"] = str(label)
            f["source_sheet"] = sheet
            f["availability_grade"] = (
                "SOURCE_PUBLISHED_VINTAGE_MONTH_CONSERVATIVE_NEXT_MONTH_START"
            )
            frames.append(f.dropna(subset=["growth_pct"]))
    result = pd.concat(frames, ignore_index=True)
    duplicate = result.duplicated(["vintage_month", "period"], keep=False)
    if duplicate.any():
        groups = result[duplicate].groupby(["vintage_month", "period"]).growth_pct
        differences = (groups.max() - groups.min()).abs()
        ambiguous = sorted(
            {index[0] for index, value in differences.items() if value > 1e-8}
        )
        for month in ambiguous:
            labels = (
                result.loc[result.vintage_month == month, "source_vintage_label"]
                .unique()
                .tolist()
            )
            quarantine.append(
                {
                    "vintage_month": month,
                    "source_labels": labels,
                    "reason": "Multiple conflicting snapshots in a month; exact within-month ordering unavailable. Entire vintage month quarantined.",
                }
            )
        result = result[~result.vintage_month.isin(ambiguous)].drop_duplicates(
            ["vintage_month", "period"]
        )
    result.attrs["quarantined_vintage_columns"] = quarantine
    return result


def cross_check_growth(vintages: pd.DataFrame, archived: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for month, g in vintages[vintages.vintage_month >= "2015-01"].groupby(
        "vintage_month"
    ):
        stamp = (pd.Period(month, freq="M") + 1).start_time.tz_localize("UTC")
        eligible = archived[
            (archived.series == "gdp")
            & (pd.to_datetime(archived.available_at, utc=True) <= stamp)
        ]
        eligible = eligible.sort_values("vintage").drop_duplicates(
            "period", keep="last"
        )
        merged = g.merge(
            eligible[["period", "value"]], on="period", validate="one_to_one"
        )
        if merged.empty:
            continue
        # Compare the latest overlapping observation from two official representations.
        latest = merged.sort_values("period").iloc[-1]
        rows.append(
            {
                "vintage_month": month,
                "period": latest.period,
                "growth_from_realtime_levels": latest.growth_pct,
                "growth_from_ons_release_archive": latest.value,
                "difference_pct_points": latest.growth_pct - latest.value,
                "within_source_rounding_0_06pp": abs(latest.growth_pct - latest.value)
                <= 0.06,
            }
        )
    return pd.DataFrame(rows)


def forecast_gdp_database(vintages: pd.DataFrame, cutoff: str) -> pd.DataFrame:
    from policy_gap.analytics import forecast

    available = vintages[
        pd.to_datetime(vintages.available_at, utc=True) <= pd.Timestamp(cutoff)
    ]
    target = (
        available.sort_values("available_at")
        .drop_duplicates("period")
        .set_index("period")
    )
    rows = []
    for month, g in available.groupby("vintage_month"):
        origin = pd.Timestamp(g.available_at.iloc[0])
        g = g.sort_values("period")
        if origin < pd.Timestamp("1997-01-01T00:00Z") or len(g) < 40:
            continue
        next_period = str(pd.Period(g.period.iloc[-1], freq="Q") + 1)
        if next_period not in target.index:
            continue
        realisation = target.loc[next_period]
        if pd.Timestamp(realisation.available_at) <= origin:
            continue
        values = g.growth_pct.to_numpy()
        for model in ("unchanged", "mean", "ar1"):
            prediction = forecast(values, model)
            rows.append(
                {
                    "series": "gdp_realtime_database",
                    "model": model,
                    "origin": origin.isoformat(),
                    "period": next_period,
                    "forecast": prediction,
                    "actual": realisation.growth_pct,
                    "error": realisation.growth_pct - prediction,
                    "target_available_at": realisation.available_at,
                    "vintage_month": month,
                    "classification": "MONTH_RESOLUTION_OFFICIAL_REALTIME_GDP_ARCHIVE",
                }
            )
    return (
        pd.DataFrame(rows)
        .sort_values("origin")
        .drop_duplicates(["model", "period"], keep="last")
    )
