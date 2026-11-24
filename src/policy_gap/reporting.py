"""Generate publications and workbook from computed outputs, with explicit limits."""

from __future__ import annotations

import json
from html import escape
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def publish(root: Path, summary: dict) -> None:
    tables = root / "outputs/tables"
    metrics = pd.read_csv(tables / "development_metrics.csv")
    forecasts = pd.read_csv(tables / "current_forecasts.csv")
    forwards = pd.read_csv(tables / "ois_interval_forwards.csv")
    normative = pd.read_csv(tables / "normative_sensitivity.csv")
    text = f"""# THE POLICY GAP — Development research report

As-of: {summary["as_of"]}. Personal educational research. AI-generated implementation and analysis; no independent human validation. Incomplete Tier 1 research, not an investment recommendation.

## Question and research status
Can real-time macro information identify differences between conditional normative policy, expected MPC behaviour and OIS pricing that predict fixed-income relative value? The present release establishes a data foundation and development benchmarks. No alpha, causality or statistically confirmed hypothesis is reported. Final holdout remains unexamined by evaluation code.

## Source coverage
{summary["source_snapshot_rows"]} rows across ONS release snapshots; {summary["eligible_observations"]} observations eligible at the chosen date. Latest usable BoE OIS curve: {summary["ois_date"]}. UKMPD contains {summary["event_count"]} eligible announcement/press-conference records; these are separate events, not all MPC meetings. Source payloads and hashes are in data/metadata/manifest.json.

## Forecast evidence
Pre-2023 archival development evaluation predicts the next observation from the most recent eligible source snapshot. Scores use the earliest archived target estimate available in our collection. These are not necessarily the original first releases. CPI is year-on-year percent; GDP is quarter-on-quarter seasonally adjusted percent. Forecasts are one observation ahead, not arbitrary maturity-aligned policy paths. The sample includes the pandemic and is not winsorised. AR(1) and expanding-mean forecasts are compared with unchanged-value forecasts. No statistical superiority is inferred from point error metrics. Sparse quarterly vintages, archive incompleteness and calendar alignment remain limitations. Missing source values are omitted, not imputed.

## Three-path architecture
Path A is a conditional Taylor sensitivity grid using the latest CPI, assumed neutral real rates and assumed output gaps. Its range is a scenario range, not a statistical confidence interval. It is not an optimal monetary policy calculation. Path B is not yet estimated: no independently validated MPC decision history has been ingested. Path C is fitted SONIA OIS interval forwards computed from continuously compounded annual spot rates. These contain risk premia, SONIA/Bank Rate basis and liquidity effects. No normative, descriptive or market gaps are published until all three paths share horizons and rate conventions. A nonzero gap alone does not support a trade.

## Event-study evidence
UKMPD source factors and yield surprises are joined by GMT announcement timestamp and isMPC flag. Reported correlations are descriptive. Factors share underlying market prices; full-sample construction and information shocks prevent a causal or real-time signal interpretation. LIBOR/SONIA transitions, outliers and event-window identification need further review. No new high-frequency identification is claimed.

## Investment and risk
There is no backtested portfolio or investment return claim. Regular coupon-date bond pricing, finite-difference DV01, convexity, DV01-neutral sizing and basic cash P&L accounting are software-tested. The pricer excludes gilt ex-dividend calendars, accrued interest and stubs. Tradable instrument histories, financing, bid/ask spreads, carry/roll and timestamp-aligned signals remain required before a defensible curve strategy can be evaluated. Fitted zero curves alone do not establish executable P&L.

## Falsification and release decision
H0–H5 remain untested. Final acceptance is WITHHELD. The source manifest, conservative as-of controls and tests support engineering reproducibility, not institutional validation. The literature map is preliminary. Probabilistic MPC estimation/calibration, causal transmission, economic regimes, uncertainty intervals, matched policy paths, costed RV tests, portfolio validation and external review remain incomplete.

## Reproduction
Run make test, make research, and make dashboard after make setup and make ingest. make research is cached/offline. make ingest downloads any missing source payloads and verifies cached hashes. No scheduled monitoring is configured. See README.md for the precise environment and commands.
"""
    (root / "reports/research_report.md").write_text(text)
    styles = getSampleStyleSheet()
    story = []
    for line in text.splitlines():
        if not line.strip():
            continue
        style = (
            "Title"
            if line.startswith("# ")
            else "Heading2"
            if line.startswith("## ")
            else "BodyText"
        )
        story.append(Paragraph(escape(line.lstrip("# ")), styles[style]))
        story.append(Spacer(1, 7))
    for title, frame in [
        ("Development benchmark scores", metrics),
        (
            "Current macro forecasts",
            forecasts[["series", "forecast_period", "model", "forecast"]],
        ),
        ("SONIA OIS interval forwards", forwards.iloc[:, :4]),
    ]:
        story.append(Paragraph(title, styles["Heading2"]))
        frame = frame.copy()
        for col in frame.select_dtypes("number"):
            frame[col] = frame[col].round(4)
        # Keep PDF tables narrow; full precision remains in CSV/workbook.
        frame = frame.iloc[:, :6]
        table = Table(
            [frame.columns.tolist()] + frame.astype(str).values.tolist(), repeatRows=1
        )
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#162d46")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTSIZE", (0, 0), (-1, -1), 7),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(table)
        story.append(Spacer(1, 14))
    SimpleDocTemplate(str(root / "reports/research_report.pdf"), pagesize=A4).build(
        story
    )
    for name in ["executive_memo", "monetary_policy_memo"]:
        (root / "reports" / f"{name}.md").write_text(
            "# "
            + name.replace("_", " ").title()
            + "\n\n"
            + f"As of {summary['as_of']}. Research development release; no trade recommendation.\n\n"
            + "Three-path comparison is withheld pending validated descriptive MPC probabilities and common-horizon rate conversion. "
            "Normative assumptions and OIS forwards are available in outputs/tables. "
            "Pre-2023 benchmark scores are development evidence only. No simulated investment performance is available.\n"
        )
    with pd.ExcelWriter(
        root / "reports/research_workbook.xlsx", engine="openpyxl"
    ) as writer:
        for name, frame in [
            ("Development", metrics),
            ("Forecasts", forecasts),
            ("OIS forwards", forwards),
            ("Normative assumptions", normative),
        ]:
            frame.to_excel(writer, sheet_name=name, index=False)
        pd.DataFrame(
            [
                {"disclosure": v}
                for v in [
                    "AI generated; personal educational research",
                    "No investment performance; final acceptance withheld",
                    "Data remain under source licences",
                ]
            ]
        ).to_excel(writer, sheet_name="Read me", index=False)
        sheet = writer.book.create_sheet("Risk worked example")
        for row in [
            ("ILLUSTRATIVE INPUTS - not market data",),
            ("Face", 100),
            ("Coupon annual decimal", 0.04),
            ("Yield annual decimal", 0.04),
            ("Years", 5),
            ("Payments per year", 2),
            (
                "Coupon-date price",
                "=B2*B3/B6*(1-(1+B4/B6)^(-B5*B6))/(B4/B6)+B2*(1+B4/B6)^(-B5*B6)",
            ),
        ]:
            sheet.append(row)
    from pptx import Presentation

    deck = Presentation()
    for title, body in [
        (
            "THE POLICY GAP",
            "UK monetary-policy research | personal educational development release",
        ),
        (
            "Research question",
            "Can macro information improve policy and fixed-income forecasts after risk, carry and costs?",
        ),
        ("Data foundation", json.dumps(summary, indent=2)),
        (
            "Three paths",
            "A: conditional Taylor sensitivity. B: MPC model pending. C: SONIA OIS interval forwards. No matched gaps published.",
        ),
        (
            "Evidence and limitations",
            "Pre-2023 development benchmarks only. Holdout not evaluated. No alpha or causal claim. Archive completeness needs review.",
        ),
        (
            "Release decision",
            "Incomplete Tier 1. Final acceptance withheld. See research report and source manifest.",
        ),
    ]:
        slide = deck.slides.add_slide(deck.slide_layouts[1])
        slide.shapes.title.text = title
        slide.placeholders[1].text = body
    deck.save(root / "reports/research_briefing.pptx")
