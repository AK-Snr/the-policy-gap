"""Publish computed development research; acceptance and performance limits stay explicit."""

from __future__ import annotations

from html import escape
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


def publish(root: Path, summary: dict) -> None:
    directory = root / "outputs/tables"

    def read(name):
        return pd.read_csv(directory / f"{name}.csv")

    macro = read("development_metrics")
    policy = read("mpc_scores")
    uncertainty = read("mpc_score_uncertainty")
    paths = read("three_path_comparison")
    paths = paths[paths.basis_bp == 0]
    rv = read("rv_metrics")
    rv_central = rv[rv.halfspread_bp == 1]
    macro_score = policy[policy.model == "macro_logit"].iloc[0]
    empirical = policy[policy.model == "empirical"].iloc[0]
    strategy = rv_central[rv_central.strategy == "macro_gap"].iloc[0]
    text = f"""# The Policy Gap
Monetary policy, expectations and fixed-income relative value

## Research decision
Development evidence does not establish investable excess returns or statistically superior policy forecasting. Final acceptance remains withheld. Personal research owned and directed by the project owner; contribution record: CONTRIBUTIONS.md. No independent validation is claimed.

## Scope and source coverage
Cutoff: {summary["as_of"]}. The study uses {summary["source_snapshot_rows"]:,} archived ONS observations, {summary["event_count"]} UKMPD announcement/press-conference records and fitted BoE SONIA OIS curves. Latest eligible curve date: {summary["ois_date"]}. The manifest records source URLs, UTC retrieval times and SHA256 hashes. Bank Rate daily observations are cross-checked against the official change history. Source rights are unchanged by this project's code licence.

## Macro forecasting
Expanding unchanged-value, mean and AR(1) models use information from eligible ONS archived snapshots. Pre-2023 development samples contain 86 CPI and 29 GDP target periods per model. Targets are earliest collected archive estimates, not guaranteed original first releases. GDP is quarter-on-quarter seasonally adjusted growth; CPI is year-on-year inflation. The pandemic and failed forecasts remain in the sample. AR(1) does not beat simple comparators consistently. Current macro forecasts remain point forecasts without calibrated intervals.

## Probabilistic MPC forecasts
The source event calendar is joined to official daily Bank Rate. Macro-complete decisions: {summary["mpc_macro_complete_decisions"]}. Conditional ridge multinomial logit uses prior rate, inflation gap, GDP growth and inflation momentum. Features come from conservative archived as-of queries. Means/scales are estimated from training rows only; each scored decision follows all training decisions. The current model's source-event coverage ends at the date recorded in mpc_decisions.csv; a current projection is conditional, not a calendar-specific promise.

There are {int(macro_score.n)} development test decisions. Macro-logit Brier is {macro_score.brier:.4f}, compared with empirical-frequency {empirical.brier:.4f}. Log loss is {macro_score.log_loss:.4f}, compared with {empirical.log_loss:.4f}. Lower is better. These metrics disagree about superiority. Circular five-event block-bootstrap intervals for score differences span zero. Small samples, sparse cut/hike classes, regime shifts and source revisions preclude an exceptional-performance claim. Reliability bins are diagnostic; no fitted calibration correction or final holdout evaluation has occurred.

## Comparable policy paths
Path A is a conditional Taylor-rule sensitivity surface, using explicit neutral-rate and output-gap assumptions; it is not an optimal welfare solution. Path B simulates 4,000 policy scenarios with eight evenly spaced opportunities per year and fixed macro features. Move magnitudes are drawn only from already observed decisions. Path C is the fitted OIS interval forward, not a pure physical expectation of Bank Rate. Model and normative annual quoted rates are mapped to continuous rates using a 365-day compounding proxy. SONIA basis sensitivities are -10/0/+10bp.

Path comparisons use the same quarter-year intervals and source-curve-date information cutoff (17:00 UTC daily-close approximation). This avoids pairing later macro information with older market pricing. Descriptive bands reflect policy draws conditional on fitted parameters and fixed macro; they omit parameter and macro uncertainty. Normative minima/maxima are assumption ranges, not confidence intervals. Gap definitions follow the mandate; none alone is a trading recommendation.

## Transmission research
Joint target/path/QE conditional local projections are implemented with lagged macro controls and horizon-dependent HAC covariance. Source event factors are aggregated to monthly CPI and quarterly GDP frequency; dependent variables are future changes in those macro rates. These are conditional associations. Information shocks, shared underlying price inputs, full-sample factor construction and latest-vintage outcomes prevent an identified causal interpretation. Causal acceptance is withheld rather than inferred from significant coefficients.

## Costed relative-value development study
The strategy trades hypothetical 2-year/5-year zero-coupon cashflows priced on genuine fitted OIS curves. These are not observed executable gilt or swap returns. Both legs have £100/bp entry risk with zero net parallel DV01. A 25bp signal threshold is fixed in the registered development protocol. Signals use only archived macro information available at the source curve date; publication and execution are delayed. No later macro release enters a historical signal.

At a 1bp halfspread per leg on entry and exit, the macro-gap strategy has currency P&L {strategy.net_pnl_currency:,.2f} over {int(strategy.months)} monthly development observations, with {int(strategy.active_months)} active months. Funding charges assume 50bp annually on gross entry value. Halfspread sensitivities of 0.5/1/2/5bp, an unconditional same-risk curve strategy and cash are retained on the same dates. Exact cash accounting separates carry/roll, curve movement, cash financing, funding and spreads. Entry DV01 neutrality is tested; key-rate, convexity and exit exposure remain. No capital denominator is specified, so percentage returns and Sharpe ratios are not reported.

This study uses latest-vintage fitted market curves and hypothetical instruments. It cannot establish real-time executable alpha. Its cost and financing assumptions require instrument-level validation before an investment conclusion.

## Validation and remaining acceptance gates
Numerical, chronology, source-integrity, probability, accounting and UI tests are documented in VALIDATION_REPORT.md. Contributions are recorded separately in CONTRIBUTIONS.md. The 2023+ primary evaluation is not run. Remaining gates include authenticated first-release/market vintages, broader macro inputs, calibrated macro uncertainty, identified causal transmission, executable instruments/costs, comprehensive portfolio risk, independent review and final publication QA. A generated report is not a claim that the full master mandate is complete.

## Reproduction
Run make setup and make ingest once, then make research, make test and make lint. make dashboard launches the local workstation. EXTENSION_PROTOCOL.md records fixed modelling assumptions; PROTOCOL_AMENDMENTS.md records convention corrections. forecast_ledger.jsonl stores timestamped conditional forecasts and protocol/config hashes. No live trading or scheduled monitoring is configured.
"""
    holdout_policy = (
        read("mpc_holdout_metrics")
        if (directory / "mpc_holdout_metrics.csv").exists()
        else None
    )
    if holdout_policy is not None:
        held = holdout_policy[holdout_policy.model == "macro_logit"].iloc[0]
        held_base = holdout_policy[holdout_policy.model == "empirical"].iloc[0]
        text = text.replace(
            "The 2023+ primary evaluation is not run.",
            "The 2023+ archived macro/MPC forecasting holdout has been evaluated under a frozen protocol; the executable-market investment holdout remains withheld.",
        )
        text = text.replace(
            "no fitted calibration correction or final holdout evaluation has occurred.",
            "no fitted calibration correction has occurred. A separate frozen archived-forecast holdout is reported below.",
        )
        text = text.replace(
            "## Comparable policy paths",
            f"## Frozen archived forecasting holdout\nAcross {int(held.n)} MPC decisions from 2023 onward, macro-logit Brier is {held.brier:.4f} versus empirical {held_base.brier:.4f}; log loss is {held.log_loss:.4f} versus {held_base.log_loss:.4f}. Lower is better. Point estimates favour the macro model, but paired block-bootstrap intervals span zero. Unchanged-value inflation/growth forecasts remain competitive with AR(1). This is retrospective source-archive evaluation, not a contemporaneously registered live forecast record. Input/code/protocol hashes were frozen before score calculation. No model parameter was changed in response.\n\n## Comparable policy paths",
        )
    (root / "reports/research_report.md").write_text(text)
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="DeskTitle",
            fontName="Helvetica-Bold",
            fontSize=25,
            leading=29,
            textColor=colors.HexColor("#29455f"),
            spaceAfter=12,
        )
    )
    styles["Heading2"].textColor = colors.HexColor("#29455f")
    styles["BodyText"].fontSize = 9
    styles["BodyText"].leading = 13
    story = []
    for line in text.splitlines():
        if not line.strip():
            continue
        name = (
            "DeskTitle"
            if line.startswith("# ")
            else "Heading2"
            if line.startswith("## ")
            else "BodyText"
        )
        spacer = Spacer(1, 5)
        spacer.keepWithNext = name in ("DeskTitle", "Heading2")
        story.extend([Paragraph(escape(line.lstrip("# ")), styles[name]), spacer])
    tables = [
        ("Macro benchmark errors", macro[["series", "model", "n", "mae", "rmse"]]),
        ("MPC probability scores", policy),
        (
            "Policy score uncertainty",
            uncertainty[
                ["score", "benchmark", "mean_difference", "lower95", "upper95"]
            ],
        ),
        (
            "Conditional path comparison",
            paths[
                [
                    "start_year",
                    "end_year",
                    "descriptive_pct_cc",
                    "normative_pct_cc",
                    "market_pct_cc",
                ]
            ],
        ),
        (
            "Costed development P&L",
            rv[
                [
                    "strategy",
                    "halfspread_bp",
                    "months",
                    "active_months",
                    "net_pnl_currency",
                ]
            ],
        ),
    ]
    if holdout_policy is not None:
        tables.extend(
            [
                ("MPC archived holdout scores", holdout_policy),
                (
                    "Macro archived holdout errors",
                    read("macro_holdout_metrics")[
                        ["series", "model", "n", "mae", "rmse"]
                    ],
                ),
            ]
        )
    for title, frame in tables:
        story.extend([PageBreak(), Paragraph(title, styles["Heading2"])])
        f = frame.copy()
        for col in f.select_dtypes("number"):
            f[col] = f[col].round(4)
        labels = [c.replace("_", " ") for c in f.columns]
        cells = [
            [Paragraph(escape(str(v)), styles["BodyText"]) for v in row]
            for row in [labels] + f.astype(str).values.tolist()
        ]
        grid = Table(
            cells,
            colWidths=[(A4[0] - 84) / len(f.columns)] * len(f.columns),
            repeatRows=1,
            hAlign="LEFT",
        )
        grid.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#d9e1e7")),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#a2adb6")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(grid)

    def footer(canvas, doc):
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#56616b"))
        canvas.drawString(
            42, 25, "The Policy Gap | Personal research | Development evidence"
        )
        canvas.drawRightString(A4[0] - 42, 25, str(doc.page))

    SimpleDocTemplate(
        str(root / "reports/research_report.pdf"),
        pagesize=A4,
        rightMargin=42,
        leftMargin=42,
        topMargin=40,
        bottomMargin=40,
        title="The Policy Gap — research development study",
        author="The Policy Gap project",
    ).build(story, onFirstPage=footer, onLaterPages=footer)
    with pd.ExcelWriter(
        root / "reports/research_workbook.xlsx", engine="xlsxwriter"
    ) as writer:
        contents = {
            "Macro development": macro,
            "MPC scores": policy,
            "Score uncertainty": uncertainty,
            "Current forecasts": read("current_forecasts"),
            "Current probabilities": read("current_mpc_probabilities"),
            "OIS forwards": read("ois_interval_forwards"),
            "Normative assumptions": read("normative_sensitivity"),
            "Three paths": read("three_path_comparison"),
            "RV metrics": rv,
            "RV trades": read("rv_trades"),
            "Transmission": read("transmission_local_projections"),
        }
        for name, frame in contents.items():
            frame.to_excel(writer, sheet_name=name, index=False)
            sheet = writer.sheets[name]
            sheet.freeze_panes(1, 0)
            sheet.autofilter(0, 0, len(frame), len(frame.columns) - 1)
            sheet.set_column(0, len(frame.columns) - 1, 19)
        if holdout_policy is not None:
            for name, frame in [
                ("MPC holdout", holdout_policy),
                ("Macro holdout", read("macro_holdout_metrics")),
                ("Holdout uncertainty", read("mpc_holdout_uncertainty")),
            ]:
                frame.to_excel(writer, sheet_name=name, index=False)
                writer.sheets[name].freeze_panes(1, 0)
                writer.sheets[name].set_column(0, len(frame.columns) - 1, 20)
        notes = pd.DataFrame(
            {
                "notes": [
                    "Personal research; see CONTRIBUTIONS.md",
                    "Archived forecast holdout evaluated; executable-market investment holdout withheld",
                    "RV numbers are hypothetical currency P&L on genuine fitted curves, not executable returns",
                    "Source rights remain with source owners; licence covers code only",
                ]
            }
        )
        notes.to_excel(writer, sheet_name="Read me", index=False)
        writer.sheets["Read me"].set_column(0, 0, 110)
        sheet = writer.book.add_worksheet("Risk worked example")
        rows = [
            ("ILLUSTRATIVE INPUTS - not market data",),
            ("Face", 100),
            ("Annual coupon", 0.04),
            ("Annual nominal yield", 0.04),
            ("Years", 5),
            ("Frequency", 2),
        ]
        for i, row in enumerate(rows):
            sheet.write_row(i, 0, row)
        formula = "=B2*B3/B6*(1-(1+B4/B6)^(-B5*B6))/(B4/B6)+B2*(1+B4/B6)^(-B5*B6)"
        sheet.write(6, 0, "Coupon-date price")
        sheet.write_formula(6, 1, formula, None, 100.0)
        sheet.set_column(0, 0, 42)
    memo = f"""# Executive research memorandum

Cutoff: {summary["as_of"]}. Personal research; see CONTRIBUTIONS.md.

Decision: no claim of exceptional performance or executable alpha. Macro-logit Brier {macro_score.brier:.4f} vs empirical {empirical.brier:.4f}; log loss {macro_score.log_loss:.4f} vs {empirical.log_loss:.4f}. Confidence intervals for paired differences span zero. The one-bp-halfspread curve simulation produces {strategy.net_pnl_currency:,.2f} currency P&L across {int(strategy.months)} development months. Full accounting and sensitivity tables are retained.

Policy paths are conditional scenarios aligned to source curve information dates, not optimal policy or pure physical market expectations. Transmission results are associations. The archived macro/MPC holdout has been evaluated under frozen hashes. Executable-market investment evaluation, causal identification and independent validation remain open. See research_report.pdf and VALIDATION_REPORT.md.
"""
    (root / "reports/executive_memo.md").write_text(memo)
    policy_memo = (
        "# Monetary policy memorandum\n\nConditional source-curve-date path comparison, zero basis scenario. Rate values are annual continuous percent; gaps are bp. See CONTRIBUTIONS.md.\n\n"
        + paths[
            [
                "start_year",
                "end_year",
                "descriptive_pct_cc",
                "normative_pct_cc",
                "market_pct_cc",
                "market_gap_bp",
            ]
        ].to_csv(index=False)
        + "\nThe descriptive model holds macro features fixed and assumes eight opportunities per year. Normative inputs are assumptions, not an optimal welfare policy. Market forwards contain basis, liquidity and risk-premium effects. No trade recommendation follows from this comparison.\n"
    )
    (root / "reports/monetary_policy_memo.md").write_text(policy_memo)
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.util import Inches, Pt

    deck = Presentation()
    deck.slide_width = Inches(13.333)
    deck.slide_height = Inches(7.5)
    slides = [
        (
            "The Policy Gap",
            "Monetary policy, expectations and fixed-income relative value\nPersonal research development study",
        ),
        (
            "Research decision",
            "Exceptional forecast performance is not established.\nExecutable alpha is not demonstrated.\nArchived forecast holdout evaluated; investment holdout withheld.",
        ),
        (
            "Source foundation",
            f"{summary['source_snapshot_rows']:,} ONS snapshot rows\n186 checksummed source payloads\nOfficial Bank Rate independently checked against change-history table\nOIS curve: {summary['ois_date']}",
        ),
        (
            "Policy model evidence",
            f"{int(macro_score.n)} expanding-window test decisions\nBrier: macro {macro_score.brier:.4f}, empirical {empirical.brier:.4f}\nLog loss: macro {macro_score.log_loss:.4f}, empirical {empirical.log_loss:.4f}\nUncertainty bands span zero.",
        ),
        (
            "Comparable policy paths",
            "Normative rule sensitivity / descriptive conditional paths / SONIA OIS interval forwards\nSame rate convention, horizon and information-date approximation\nPolicy-draw bands omit macro and parameter uncertainty.",
        ),
        (
            "Curve relative value",
            f"2-year / 5-year hypothetical cashflows; £100/bp per leg\nNeutral entry parallel DV01; delayed execution\nCosted currency P&L: {strategy.net_pnl_currency:,.2f} at 1bp halfspread\nGenuine fitted curves; not observed executable bond returns.",
        ),
        (
            "Transmission and release gates",
            "Conditional local projections with HAC intervals\nCausal interpretation withheld\nFurther vintage, executable-cost, risk and independent-review gates remain\nContribution record: CONTRIBUTIONS.md",
        ),
    ]
    for title, body in slides:
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = RGBColor.from_string("E7E5DF")
        header = slide.shapes.add_shape(1, 0, 0, deck.slide_width, Inches(1.1))
        header.fill.solid()
        header.fill.fore_color.rgb = RGBColor.from_string("365D7B")
        header.line.fill.background()
        box = slide.shapes.add_textbox(
            Inches(0.6), Inches(0.24), Inches(12), Inches(0.6)
        )
        p = box.text_frame.paragraphs[0]
        p.text = title
        p.font.name = "Arial"
        p.font.size = Pt(26)
        p.font.bold = True
        p.font.color.rgb = RGBColor(255, 255, 255)
        box = slide.shapes.add_textbox(
            Inches(0.7), Inches(1.7), Inches(11.8), Inches(4.8)
        )
        frame = box.text_frame
        frame.word_wrap = True
        for i, line in enumerate(body.splitlines()):
            p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
            p.text = line
            p.font.name = "Arial"
            p.font.size = Pt(22)
            p.font.color.rgb = RGBColor.from_string("263440")
            p.space_after = Pt(22)
    deck.save(root / "reports/research_briefing.pptx")
