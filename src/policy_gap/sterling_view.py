"""Generate the offline, self-contained sterling results view from saved scores."""

from __future__ import annotations

import json

import pandas as pd
from jinja2 import Environment

from policy_gap.forecast_log import ROOT
from policy_gap.mpc_forecast import DIR, meeting_ledger
from policy_gap.mpc_forecast import OUT as MPC
from policy_gap.sterling import OUT, read_ledger

REPORT = ROOT / "reports/strengthening/sterling.html"


def forward_results():
    paper = OUT / "monitor/paper.csv"
    accuracy = OUT / "monitor/accuracy.csv"
    meetings = MPC / "monitor/matured.csv"
    values = pd.read_csv(paper) if paper.exists() else pd.DataFrame()
    scores = (
        pd.read_csv(accuracy).set_index("target")
        if accuracy.exists()
        else pd.DataFrame()
    )
    weekly = pd.read_csv(meetings) if meetings.exists() else pd.DataFrame()
    if not weekly.empty:
        weekly = weekly.loc[weekly.one_week]
    return {
        "paper": values.iloc[-1].to_dict() if not values.empty else None,
        "meetings": len(weekly),
        "hits": int(weekly.correct.sum()) if len(weekly) else 0,
        "scored": scores.matured.to_dict() if not scores.empty else {},
        "skill": scores.skill.dropna().to_dict() if not scores.empty else {},
    }


def render():
    bank = read_ledger()[-1]
    current = meeting_ledger()[-1]
    history = pd.read_csv(OUT / "wealth.csv", parse_dates=["date"]).set_index("date")
    monthly = history.groupby(history.index.to_period("M")).tail(1).round(2)
    books = pd.read_csv(OUT / "portfolios.csv")
    data = {
        "decisions": pd.read_csv(MPC / "meetings.csv"),
        "scores": pd.read_csv(MPC / "scores.csv"),
        "books": books.loc[books.period == "all"],
        "wealth": monthly.reset_index(),
        "attribution": pd.read_csv(OUT / "attribution.csv"),
    }
    template = Environment(autoescape=True).from_string(
        (DIR / "sterling.html.j2").read_text()
    )
    output = template.render(
        tables={
            k: json.loads(
                v.to_json(orient="records", date_format="iso", double_precision=6)
            )
            for k, v in data.items()
        },
        forward=forward_results(),
        current=current,
        bank=bank,
        curve=pd.Timestamp(current["curve"]).strftime("%-d %B %Y"),
        target=pd.Timestamp(current["target"]).strftime("%-d %B %Y"),
        issue=pd.Timestamp(current["recorded"]).strftime("%-d %B %Y"),
        rate_target=pd.Timestamp(bank["bank_target"]).strftime("%-d %B %Y"),
    )
    temporary = REPORT.with_suffix(".tmp")
    temporary.write_text(output)
    temporary.replace(REPORT)


if __name__ == "__main__":
    render()
