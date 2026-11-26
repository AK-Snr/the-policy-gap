"""Source-backed paper, figures, workbooks and briefing for the public-data study."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from html import escape
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from PIL import Image as PILImage

from policy_gap.completion_documentation import supporting_documents

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib import font_manager
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[2]
MODEL_NAMES = {
    "base_common_sample": "Base / PN2 GDP",
    "base_timely_gdp": "Base / timely GDP",
    "empirical": "Empirical frequencies",
    "hold90": "90% hold benchmark",
    "expanded": "Expanded / PN2 GDP",
    "expanded_empirical_50_50": "Expanded + empirical blend",
    "expanded_regime": "Expanded + regimes",
    "expanded_timely_gdp": "Expanded / timely GDP",
    "expanded_timely_gdp_empirical_50_50": "Timely GDP + empirical blend",
}
INDICATORS = {
    "cpi": "Headline CPI, YoY (%)",
    "gdp": "GDP, QoQ SA (%)",
    "services": "Services CPI, YoY (%)",
    "core": "Core CPI, YoY (%)",
    "regular_pay": "Regular pay, 3m annual growth (%)",
    "total_pay": "Total pay, 3m annual growth (%)",
    "unemployment": "Unemployment, 16+ SA (%)",
    "cpi_index": "CPI index, 2015=100",
    "gdp_level": "Real GDP, £m CVM SA",
}


def data(name: str) -> pd.DataFrame:
    return pd.read_csv(ROOT / "outputs/completion/tables" / f"{name}.csv")


def figures(destination: Path, summary: dict) -> dict:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 9,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.edgecolor": "#8f9aa3",
            "axes.labelcolor": "#263440",
            "text.color": "#263440",
            "axes.grid": True,
            "grid.color": "#d9dfe2",
            "grid.linewidth": 0.5,
            "figure.facecolor": "white",
        }
    )
    paths = {}

    def save(fig, name):
        fig.tight_layout()
        path = destination / (name + ".png")
        fig.savefig(path, dpi=180, bbox_inches="tight")
        plt.close(fig)
        paths[name] = path

    scores = data("expanded_scores")
    fig, axes = plt.subplots(1, 2, figsize=(10, 5), sharey=True)
    order = list(MODEL_NAMES)
    for ax, sample, title in zip(
        axes,
        ["pre_2023_development", "secondary_2023_plus"],
        ["Development: before 2023", "Secondary validation: 2023 onward"],
    ):
        f = scores[scores["sample"] == sample].set_index("model").reindex(order)
        ax.barh(
            np.arange(len(f)),
            f.log_loss,
            color=[
                "#365d7b" if i not in ("empirical", "hold90") else "#9a8e7d"
                for i in f.index
            ],
        )
        ax.set_yticks(np.arange(len(f)), [MODEL_NAMES[x] for x in f.index])
        ax.set_xlabel("Mean log loss (lower is better)")
        ax.set_title(title + f"\nn={int(f.n.iloc[0])} common decisions")
        ax.invert_yaxis()
    save(fig, "policy_model_comparison")
    f = data("calendar_three_paths")
    f = f[f.basis_bp == 0].copy()
    x = np.arange(4)
    fig, ax = plt.subplots(figsize=(8, 3.6))
    ax.fill_between(
        x,
        f.descriptive_lower95,
        f.descriptive_upper95,
        color="#d8e3eb",
        label="Conditional policy/parameter 95% band",
    )
    for col, label, colr, marker in [
        ("descriptive_pct_cc", "Descriptive", "#365d7b", "o"),
        ("normative_pct_cc", "Normative scenario median", "#7c7560", "s"),
        ("market_pct_cc", "SONIA OIS forward", "#934f46", "^"),
    ]:
        ax.plot(x, f[col], marker=marker, color=colr, label=label)
    ax.set_xticks(x, ["0–3m", "3–6m", "6–9m", "9–12m"])
    ax.set_ylabel("Annual continuous rate (%)")
    ax.set_title("Same horizons, official meeting calendar, zero-basis case")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2, frameon=False)
    save(fig, "calendar_paths")
    iv = data("iv_results")
    rep = iv[iv.representative]
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.6), sharex=True)
    for ax, (outcome, label) in zip(
        axes, [("real_gdp", "Real GDP"), ("consumer_prices", "Consumer prices")]
    ):
        f = rep[rep.outcome == outcome]
        envelope = data("rotation_sensitivity")
        g = envelope[envelope.outcome == outcome]
        ax.fill_between(
            g.horizon_quarters,
            g.rotation_effect_min,
            g.rotation_effect_max,
            color="#e8e4db",
            label="Rotation range (not a confidence band)",
        )
        ax.errorbar(
            f.horizon_quarters,
            f.structural_lp_per_25bp,
            yerr=[
                f.structural_lp_per_25bp - f.structural_lp_25bp_lower95,
                f.structural_lp_25bp_upper95 - f.structural_lp_per_25bp,
            ],
            fmt="o-",
            color="#365d7b",
            capsize=2,
            label="Representative rotation; conditional HAC 95%",
        )
        ax.axhline(0, color="#777", linewidth=0.7)
        ax.set_title(label)
        ax.set_xlabel("Horizon (quarters)")
        ax.set_ylabel("Percent response per 25bp rate surprise")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.02),
        ncol=1,
        frameon=False,
    )
    save(fig, "structural_transmission")
    fig, ax = plt.subplots(figsize=(7.6, 3.2))
    envelope = data("rotation_sensitivity")
    g = envelope[envelope.outcome == "real_gdp"]
    ax.fill_between(
        g.horizon_quarters,
        g.iv_first_stage_f_min,
        g.iv_first_stage_f_max,
        color="#d8e3eb",
        label="Admissible-rotation range",
    )
    f = rep[rep.outcome == "real_gdp"]
    ax.plot(
        f.horizon_quarters,
        f.first_stage_robust_f,
        "o-",
        color="#365d7b",
        label="Representative rotation",
    )
    ax.axhline(
        10,
        color="#934f46",
        linestyle="--",
        label="F=10 heuristic, not a validity proof",
    )
    ax.set_xlabel("LP horizon (quarters)")
    ax.set_ylabel("HAC first-stage t²")
    ax.set_title("Weak relevance is retained as an identification result")
    ax.legend(fontsize=8)
    save(fig, "weak_instrument_diagnostics")
    f = data("gilt_trades")
    f = f[f.halfspread_bp == 1].copy()
    fig, ax = plt.subplots(figsize=(8, 3.4))
    for strategy, label, color in [
        ("long_short_curve", "Long 2y / short 5y", "#365d7b"),
        ("short_long_curve", "Short 2y / long 5y", "#934f46"),
        ("cash", "Cash excess benchmark", "#777d69"),
    ]:
        g = f[f.strategy == strategy]
        ax.plot(
            pd.to_datetime(g.exit_date),
            g.net_pnl_currency.cumsum(),
            label=label,
            color=color,
        )
    ax.set_ylabel("Cumulative excess P&L (£)")
    ax.set_title("Named-gilt reference-mark simulation, 1bp halfspread")
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.legend(fontsize=8)
    save(fig, "reference_gilt_performance")
    stress = data("gilt_stress")
    fig, ax = plt.subplots(figsize=(8, 3.6))
    ax.barh(
        stress.scenario.str.replace("_", " "),
        stress.capital_fraction * 100,
        color=["#934f46" if x < 0 else "#365d7b" for x in stress.capital_fraction],
    )
    ax.axvline(0, color="#555", linewidth=0.6)
    ax.set_xlabel("Instantaneous full-revaluation P&L / £1m capital (%)")
    ax.set_title("Scenario stresses: probabilities are not assigned")
    save(fig, "gilt_scenarios")
    coverage = data("interval_coverage")
    f = coverage[(coverage.model == "unchanged") & (coverage.coverage_nominal == 0.95)]
    fig, ax = plt.subplots(figsize=(8, 3.5))
    labels = f.series + " / " + f["sample"]
    ax.barh(labels, f.empirical_coverage * 100, color="#365d7b")
    ax.axvline(95, color="#934f46", linestyle="--")
    ax.set_xlim(0, 100)
    ax.set_xlabel("Realised coverage (%)")
    ax.set_title("Rolling 95% residual bands: width must also be considered")
    save(fig, "prediction_interval_coverage")
    return paths


def pdf_document(
    path: Path,
    title: str,
    sections: list[tuple[str, str]],
    figs: dict | None = None,
    tables: list[tuple[str, pd.DataFrame]] | None = None,
) -> None:
    for label, weight in [("ResearchSans", "normal"), ("ResearchSansBold", "bold")]:
        if label not in pdfmetrics.getRegisteredFontNames():
            font = font_manager.findfont(
                font_manager.FontProperties(family="DejaVu Sans", weight=weight)
            )
            pdfmetrics.registerFont(TTFont(label, font))
    styles = getSampleStyleSheet()
    styles["BodyText"].fontName = "ResearchSans"
    styles["BodyText"].fontSize = 9
    styles["BodyText"].leading = 13
    styles["Heading1"].fontSize = 16
    styles["Heading1"].leading = 20
    styles["Heading1"].textColor = colors.HexColor("#29455f")
    styles["Heading2"].fontSize = 12
    styles["Heading2"].leading = 15
    styles["Heading2"].textColor = colors.HexColor("#29455f")
    styles["Heading2"].fontName = "ResearchSansBold"
    styles.add(
        ParagraphStyle(
            name="DocumentTitle",
            fontName="ResearchSansBold",
            fontSize=25,
            leading=30,
            textColor=colors.HexColor("#29455f"),
            spaceAfter=12,
        )
    )
    styles.add(
        ParagraphStyle(name="SmallCell", fontName="ResearchSans", fontSize=7, leading=9)
    )
    story = [
        Paragraph(escape(title), styles["DocumentTitle"]),
        Paragraph(
            "Personal research | Evidence cutoff 24 November 2026", styles["BodyText"]
        ),
        Spacer(1, 16),
    ]
    for heading, body in sections:
        story.append(Paragraph(escape(heading), styles["Heading2"]))
        for paragraph in body.split("\n\n"):
            if not paragraph.strip():
                continue
            story.append(
                Paragraph(escape(paragraph).replace("\n", "<br/>"), styles["BodyText"])
            )
            story.append(Spacer(1, 7))
        if figs and heading in figs:
            items = (
                figs[heading] if isinstance(figs[heading], list) else [figs[heading]]
            )
            for image in items:
                with PILImage.open(image) as im:
                    w, h = im.size
                width = A4[0] - 84
                height = width * h / w
                if height > 370:
                    width *= 370 / height
                    height = 370
                story.extend(
                    [Image(str(image), width=width, height=height), Spacer(1, 12)]
                )
    if tables:
        for name, frame in tables:
            story.extend([PageBreak(), Paragraph(escape(name), styles["Heading2"])])
            f = frame.copy()
            for col in f.select_dtypes("number"):
                f[col] = f[col].round(4)
            data_rows = [f.columns.str.replace("_", " ").tolist()] + f.astype(
                str
            ).values.tolist()
            rows = [
                [Paragraph(escape(str(item)), styles["SmallCell"]) for item in row]
                for row in data_rows
            ]
            table = Table(
                rows,
                colWidths=[(A4[0] - 84) / len(f.columns)] * len(f.columns),
                repeatRows=1,
                hAlign="LEFT",
            )
            table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#d9e1e7")),
                        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#adb5bb")),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("TOPPADDING", (0, 0), (-1, -1), 5),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ]
                )
            )
            story.append(table)

    def footer(canvas, doc):
        canvas.setFont("ResearchSans", 8)
        canvas.setFillColor(colors.HexColor("#5d6871"))
        canvas.drawString(
            42, 24, "The Policy Gap | Source-bounded educational research"
        )
        canvas.drawRightString(A4[0] - 42, 24, str(doc.page))

    SimpleDocTemplate(
        str(path),
        pagesize=A4,
        leftMargin=42,
        rightMargin=42,
        topMargin=42,
        bottomMargin=42,
        title=title,
        author="The Policy Gap project",
    ).build(story, onFirstPage=footer, onLaterPages=footer)


def paper_sections(summary: dict) -> list[tuple[str, str]]:
    scores = data("expanded_scores")
    selected = summary["projection"]["selected_model"]
    test = scores[scores["sample"] == "secondary_2023_plus"]
    chosen = test[test.model == selected].iloc[0]
    base = test[test.model == "base_common_sample"].iloc[0]
    emp = test[test.model == "empirical"].iloc[0]
    gilt = data("gilt_metrics")
    central = gilt[(gilt.halfspread_bp == 1) & (gilt.strategy != "cash")]
    pnl_text = "; ".join(
        f"{r.strategy.replace('_', ' ')}: £{r.net_pnl_currency:,.0f}"
        for r in central.itertuples()
    )
    return [
        (
            "1. Abstract and research decision",
            f"""This study tests whether public macroeconomic information can distinguish conditional normative policy, likely MPC behaviour and SONIA OIS pricing, and whether the resulting differences support a defensible fixed-income relative-value opportunity. The answer from the tested evidence is no trade. Better probabilistic point scores do not establish exceptional forecast skill, and none of the tested costed curve prototypes establishes executable alpha.

The completed analysis uses {summary["macro_series"]} macro series, {summary["expanded_decisions"]} macro-complete decisions, source-published historical vintages, sign-restricted event shocks, weak-instrument diagnostics, an independently checked gilt pricer, delayed reference-mark simulations and capital-based risk scenarios. Download counts are provenance measures, not independent sample sizes: effective later-period MPC evaluation contains {int(chosen.n)} decisions. This is an original synthesis and implementation of established methods, not a claim of a new economic theorem or independent replication of every cited paper.

The project is owned and directed by the project owner. Contribution details are documented in CONTRIBUTIONS.md. No institution endorses the project. All positions are simulated; no live accounts are connected.""",
        ),
        (
            "2. Question, hypotheses and falsification",
            """The central question is whether differences among appropriate policy under stated assumptions, anticipated central-bank behaviour and market-implied rates predict subsequent relative-value returns after carry, risk and costs. H0 is no incremental predictive content. H1 concerns forecast improvement; H2 regime dependence; H3 distinct surprise factors; H4 market-gap information beyond carry/risk; H5 improved net simulated risk-adjusted performance.

A favourable model is allowed to fail. Economic prescriptions are not forecasts of the committee, OIS rates are not pure physical expectations, and a nonzero gap is not an investment recommendation. Forecast comparisons are chronological and matched by target/date. Negative outcomes, all declared cost cases and ablations remain visible. No parameter was selected to produce desired profits.

The first forecasting experiment was frozen before its 2023-onward score calculation. Version 2 was developed after those scores had been seen. Its later-period evidence is therefore secondary retrospective validation, not a new untouched confirmatory holdout. Candidate selection for current scenarios uses pre-2023 development log loss only. Prior results and the PN2-only preliminary expansion are retained, rather than rewritten as if they had never occurred.""",
        ),
        (
            "3. Data, chronology and source fitness",
            f"""The primary sources are ONS macro release snapshots and its GDP real-time workbook; BoE Bank Rate, fitted OIS curves, UKMPD and published minutes/calendar; and DMO named-gilt reference files. There are {summary["source_payloads"]} checksummed source payloads and {summary["snapshot_rows"]:,} macro snapshot rows. The real-time GDP workbook contributes {summary["gdp_realtime_vintage_months"]} recognised vintage months and {summary["gdp_realtime_rows"]:,} level/growth entries. Each raw payload has a URL, retrieval timestamp, byte count and SHA256 record.

The observation schema distinguishes series, observation period, units, seasonal adjustment, publication timestamp, conservative availability, vintage, retrieval time, source URL and quality grade. As-of queries select the latest eligible vintage per series/period. An indexed local SQLite store independently reconciles these selections with the Python pipeline. A new database subscription is not required for this sample.

Source-published archives retrieved today are not locally captured contemporaneous records. Date-only releases are delayed conservatively; month-only GDP vintage labels become available at the next month start. Earliest collected targets may differ from original first releases. These are material evidence grades, not hidden qualifications. Current-only price/GDP levels are used for retrospective transmission outcomes, never substituted into historical decision features.

The GDP workbook contains mistyped and conflicting vintage labels. Entire affected columns/months are quarantined; no date is guessed. Historical earnings-title aliases are allowed only with the verified KAI9 identifier, while wrong sector/level candidates were rejected. Quarterly-national-account vintage growth need not match a PN2 first/second-estimate archive with different revision timing. Timely-GDP variants explicitly combine the most recent available observation period from both sources; the old variants remain as ablations.""",
        ),
        (
            "4. Literature and economic framework",
            """Taylor motivates transparent rule sensitivity, while Sims, Hamilton and Jorda explain reaction-function, regime and transmission questions. Nelson–Siegel and Diebold–Li motivate yield-curve factor interpretation; no untested advanced curve model is claimed to outperform the supplied fitted curve. Diebold–Mariano and weak-instrument/HAC literature discipline forecast and causal inference. Jarocinski–Karadi motivates rate/equity separation of information shocks; UKMPD supplies the UK event evidence. Carry, term-premium and backtest-overfitting research cautions against interpreting yield changes or attractive gross returns as alpha.

The bibliography verifies actual publications, authors, dates and DOI metadata. The study adapts selected methods, discusses others and reports its own implementation. It does not claim that metadata verification is independent empirical replication. Mixed-frequency factor models, DSGE/TANK extensions and international spillovers are deliberately not added without demonstrated contribution beyond the UK core.""",
        ),
        (
            "5. Macroeconomic forecasts and uncertainty",
            """The benchmark forecasts are unchanged value, expanding mean and AR(1) with intercept. Training uses only earlier eligible data. GDP/CPI targets in the original archive exercise are earliest collected release estimates; a separate longer GDP database exercise uses official month-resolution vintages. Candidate populations, horizon units and data grades are kept separate.

Uncertainty is estimated prequentially: at each forecast origin, only earlier errors whose targets have already become available may enter the residual window. At most 36 eligible residuals and at least 24 are used. The absolute-error order statistic is ceil((n+1) times coverage), with an infinite band when the finite-sample rank exceeds n. Realised coverage and width are both reported. Exchangeability is not assured in macro time series, so nominal bands are not unconditional guarantees.

Pandemic errors make GDP bands extremely wide. A high hit rate is not necessarily useful uncertainty quantification: the 95% GDP persistence band can remain around 70 percentage points wide while a large shock remains in the residual window. Those wide bands and poor AR(1) results are retained. There is no winsorisation, retrospective smoothing or use of an unobserved target error to narrow a prior forecast. This outcome favours caution over an artificial precision claim.""",
        ),
        (
            "6. Probabilistic MPC models and regime checks",
            f"""Official daily Bank Rate is cross-checked against 72 change-history entries. UKMPD announcement dates supply the historical calendar; four post-April-2026 meetings are added only after their actual BoE minutes/publication dates are verified. Training now reaches {summary["latest_decision"][:10]}; future scheduled dates have no invented outcomes.

The base ridge multinomial logit uses prior Bank Rate, inflation gap, GDP growth and CPI momentum. Expanded variants add archived core/services inflation, unemployment and regular-pay growth. Timely-GDP variants repair the available-information gap without rewriting v1. A fixed 50:50 empirical-frequency mixture and ex-ante high-inflation/negative-growth rules are explicit challengers. Standardisation and coefficients are estimated on earlier training decisions only; absent classes are regularised rather than assigned zero probability.

The pre-2023-selected current challenger is {MODEL_NAMES.get(selected, selected)}. Its secondary later-period Brier is {chosen.brier:.4f} and log loss {chosen.log_loss:.4f}, compared with empirical {emp.brier:.4f}/{emp.log_loss:.4f}. The simpler common-sample base scores {base.brier:.4f}/{base.log_loss:.4f}. More features therefore do not reliably dominate the simpler model. Paired five-decision block-bootstrap intervals span no improvement, and regime dummies do not establish stable incremental value. Reliability bins include Wilson intervals to expose sparse outcomes. No exceptional-performance or independently confirmed superiority claim is warranted.""",
        ),
        (
            "7. Three policy paths on comparable conventions",
            f"""Normative policy follows i* = r* + inflation + 0.5(inflation minus 2) + 0.5(output gap). Neutral real rates 0/1/2% and output gaps -2/0/+2% are explicit scenarios, not observed facts or welfare-optimal estimates. GDP growth is never used as an output gap. The normative range is an assumption range, not a confidence interval.

Descriptive paths use the confirmed official MPC calendar, including the next meeting on {summary["projection"]["next_confirmed_meeting"]}. Sixty five-decision-block parameter resamples with 100 policy draws each produce 6,000 paths. Current macro features and the historical move-size pool remain fixed; no hard zero lower bound is imposed. The bands cover selected policy/parameter variation, not all macro, structural or generated-data uncertainty, and their physical coverage has not been independently calibrated.

Market paths are interval forwards from annual continuously compounded SONIA OIS zero rates. D(t)=exp(-z(t)t), and f(a,b)=[z(b)b-z(a)a]/(b-a). Annual quoted overnight-rate scenarios are mapped with a daily-compounding proxy 365 log(1+r/365). Both sides use the same quarter-year intervals, a source-curve-date 17:00 UTC information approximation and -10/0/+10bp basis sensitivities. Risk premia, liquidity, SONIA/Bank Rate basis and curve estimation remain distinct from physical expectations.

Policy gap is descriptive minus normative; market gap is descriptive minus OIS; normative-market gap is normative minus OIS. The decision screen tests distance beyond conditional path bands under 0/25/50/100bp premium sensitivities. It never converts that rate distance directly into a validated bond-return forecast. The present investment decision is no executable-alpha claim.""",
        ),
        (
            "8. Identification, information shocks and weak IV",
            f"""There are {summary["causal_event_pairs"]} pairwise-complete announcement rate/equity events. The demeaned Target factor and FTSE100 event return are whitened, and 4,096 deterministic rotations are searched. A pure tightening must raise rates and lower equities; a positive information shock raises both. All admissible orientations are retained and 21 representative rotations span the set. Their contributions reconstruct the observed rate surprise exactly. This is an adaptation of established sign restrictions, conditional on two-shock sufficiency and exclusion—not proof that those assumptions hold.

Event contributions are aggregated to fully covered quarters; partial boundary quarters are excluded. Real GDP and CPI are modelled as cumulative log-level changes. Quarterly mean Bank Rate change is instrumented by the pure monetary component, controlling lagged macro changes, lagged rate, information shock and seasonal effects. HAC covariance uses horizon-dependent lags. The primary Bank Rate IV is weak across the reported cases: first-stage robust t-squared values are below the usual F=10 heuristic, which itself is not a validity proof.

Conventional 2SLS intervals are accompanied by Anderson–Rubin acceptance sets over a stated finite grid. Disjoint sets remain disjoint; boundary contact is labelled truncation rather than a falsely bounded interval or a proven infinity. The result is that policy effects are not pinned down precisely under this design. Lead-placebo results are diagnostics, not an exogeneity certificate.

Direct structural local-projection responses per 25bp rate-surprise contribution are reported separately. Their HAC bands condition on the estimated transformation and omit generated-shock uncertainty; rotation envelopes are identification sensitivity ranges, not 95% confidence bands. Information effects, announcement contamination, structural breaks and latest-vintage outcome revisions remain assumptions/limits. The causal analysis is implemented and tested; weak identification is an empirical conclusion, not a missing regression component.""",
        ),
        (
            "9. Named-gilt prices and independent calculation checks",
            f"""The DMO files supply named-instrument clean/dirty prices, accrued interest, yields and durations for 2015–2017, with 2014 used only for conservative seasoning. Non-conventional/irredeemable and unrecognised schedules are explicitly excluded with counts. Legacy fractional coupon names are parsed. A one-year source-history seasoning rule avoids asserting regular first-coupon terms from an unknown issue date.

QuantLib provides an independent pricing oracle, with UK T+1 settlement, actual/actual semiannual coupons and the DMO's inclusive record-date convention. The distinction matters: a blanket QuantLib seven-day exclusion removes a coupon one business day too soon at the boundary. The wrapper represents the first excluded day, and tests match the DMO's on-record-date cum-dividend rule.

Across {summary["gilt_validation_sample"]} sampled quotes, {summary["seasoned_validation_quotes"]} support the seasoned regular-schedule statistic: {100 * summary["seasoned_price_match_within_1p"]:.2f}% of dirty prices agree within one penny per £100, with {100 * summary["seasoned_accrual_match_within_1p"]:.2f}% accrual agreement. First-stub and residual source/calculation differences remain in the audit, not silently deleted. These tests validate price/cashflow arithmetic; they do not prove that a historical reference mid was executable.

The DMO explicitly says its reference prices were not prices at which a gilt could or had traded, and notes historical errors. Its direct series stops in July 2017; successor FTSE–Tradeweb reference data are offered for public non-commercial use through its account system. Neither an account nor reference mids alone would certify dealer bid/ask, borrow or actual fills. No account, licence restriction or terms have been bypassed.""",
        ),
        (
            "10. Costed instruments, attribution and risk",
            f"""The instrument-level study selects conventional issues near 2- and 5-year maturities using lagged source-date membership and DV01, never a future survivor universe. Missing future marks are not replaced with a better-looking survivor. Entry is delayed; source T+1 settlement is used. Neutrality is targeted on the sizing date, and realised entry/exit drift is reported rather than called exactly neutral.

Cash accounting includes dirty-price marks, coupons earned through ex-dividend entitlement, paid coupon cash accumulated to exit, earned-but-unpaid coupon receivables, cash financing, long funding, short borrow and entry/exit spread charges. Assumptions are £1m fixed capital, £100/bp target risk per leg, up to 2x gross leverage, a 10% assumed margin fraction, 50bp annual long funding spread, 50bp borrow and 0.5/1/2/5bp halfspreads. Fixed entry Bank Rate is an assumed cash-financing proxy, not observed repo. No source bid/ask, collateral haircut or stock-loan observation is invented.

There are {summary["instrument_simulation_months"]} monthly reference-mark observations. At 1bp halfspread the cumulative excess P&L is {pnl_text}. Return and Sharpe definitions use monthly excess P&L divided by fixed committed capital; these are not compounded NAV returns or executable performance. Both curve directions and cash remain in all cost tables. A separate v1 macro-gap prototype on fitted curves is also negative after its stated costs; the named-gilt overlap is too short for its 24-macro-decision training rule, so no fabricated instrument-level macro strategy history is supplied.

Full-revaluation ±100/300bp parallel and non-parallel twists expose risks that inception DV01 does not remove. Borrow, funding, convexity, key-rate, basis, liquidity and margin remain. Scenario shocks have no invented probabilities. The tested evidence supports no trade, rather than selecting the favourable gross direction and hiding costs.""",
        ),
        (
            "11. Robustness, prospective accountability and release judgement",
            """The audit preserves the old frozen experiment, preliminary expanded-model scores, source-definition ablations, regime challengers, cost sensitivities, lead tests, rotation sets, interval coverage/width and adverse outcomes. Source and calculation tables are traceable from payloads through scripts to reports. The prospective ledger stores actual generation time, cutoff, next confirmed meeting, probabilities and configuration/source/code hashes. Forecasts are never backdated to their information dates.

A release is complete as an auditable public-data educational study only when its calculation, interface, document and reproducibility checks pass. It is not automatically an institutional trading-system certificate. Exact executable quote/financing evidence, a precise welfare-optimal path, independently identified causal truth and guaranteed exceptional performance cannot be created by adding code. The acceptance matrix records where a limitation is a result, where an optional extension lacks demonstrated value, and where a source/validation gate genuinely remains unavailable.

Before investment use, the study would require properly licensed contemporaneous instrument/quote/cost vintages, capacity/collateral/borrow tests and independent model review. A generated document or a large dataset count does not replace those conditions. No live trading, external publication or automatic monitoring has been configured.""",
        ),
        (
            "12. Reproduction and source trail",
            """Run make setup, make ingest and make extra-data to obtain pinned dependencies and verified caches. Then make research, make holdout, make study, make test and make lint. The original frozen evaluation rejects changed hashes. New sources and analyses are separated under completion manifests, modules, tables and protocols. The dashboard reads computed outputs rather than rendering invented demonstrations.

Primary data: ONS time-series release APIs and GDP real-time workbook; BoE statistics/yield curves, Bank Rate, UKMPD and actual calendar/minutes; DMO historical prices and official gilt formulae. The full payload-level URLs/hashes are in data/metadata/manifest.json and data/metadata/completion/manifest.json. Code is MIT; source data retain their original terms, including underlying market-data rights. Raw datasets remain local and are excluded from Git.""",
        ),
    ]


def study_guide() -> str:
    return """# Research defence and learning guide

This guide explains the implemented study. It is for understanding, not scripted claims of independent authorship. See CONTRIBUTIONS.md.

## 1. The three different questions
Normative policy asks what rate follows from a stated economic objective/model. Descriptive policy asks what the MPC is likely to choose. Market pricing asks what a traded or fitted instrument implies under pricing conventions and risk compensation. None is interchangeable. A Taylor prescription above a model forecast can reflect disagreement over objectives or inputs rather than a profitable mistake.

## 2. Vintages and information sets
An observation period is not its publication time. A 2015Q1 GDP value can be published in May and revised later. Store period, release, availability, vintage and retrieval separately. A historical query must choose the most recent eligible version at its decision timestamp. Source-published archives retrieved today can themselves have corrections. Month-only vintages are conservatively delayed to the next month start; no exact time is guessed.

Worked example: an initial GDP estimate of 1 is available on 1 May and revised to 2 on 1 June. A 15 May query returns 1; a 15 June query returns 2. The first value cannot be overwritten with 2 in the earlier forecast. The SQLite row-number window and the Python as-of query independently test that rule.

## 3. Different publication families
A first/second-estimate archive can differ from a quarterly-national-account vintage. Same indicator and month do not imply identical information. Compare definitions and revision timing before calling a discrepancy an error. The timely-GDP challenger chooses the most recent available observation period across two official sources, with conservative within-period vintage ordering. All old-source variants remain visible.

## 4. Forecasts and baselines
Persistence predicts the last observation. The expanding mean predicts the training mean. AR(1) predicts a+b*y_last, estimated with an intercept using earlier observations only. A better in-sample fit can forecast worse because parameters are noisy or regimes change. Compare errors on identical target dates. Do not hide the pandemic or report only the best period.

MAE is mean absolute error. RMSE is the square root of mean squared error and penalises extreme misses more strongly. A GDP growth error is in percentage points, not a return on an investment.

## 5. Prediction bands
At an origin, collect only earlier forecast errors whose outcomes have already been published. Sort their absolute values. For desired coverage c and n errors, use rank ceil((n+1)*c). With n=24 and c=.95, rank=24, so the maximum error sets the radius. With n=4 and c=.95, rank=5 exceeds the sample; the mathematically honest bound is unbounded rather than a fabricated quantile.

Exchangeability makes usual conformal coverage statements possible; macro time series can violate it. Report realised coverage, width and interval score. A 95% band that is 70 GDP percentage points wide can cover nearly everything and still be economically useless. High coverage alone is not quality.

## 6. Probabilities and proper scoring
Three probabilities describe cuts, holds and hikes and must be nonnegative and sum to one. The multinomial model uses training-only standardisation and regularised coefficients. A zero probability for a class makes an observed event's log loss infinite; regularisation and smoothed empirical benchmarks avoid unearned certainty.

Multiclass Brier score is sum_k(p_k-indicator_k)^2. For (.2,.6,.2) and a hold, the score is .04+.16+.04=.24. Log loss is -log(probability assigned to the observed class). Lower is better. Brier and log loss can rank models differently because log loss punishes confident mistakes more heavily.

## 7. Calibration and small samples
A reliability bin compares mean predicted probability with observed frequency. A bin with two events is not a precise estimate. Wilson intervals expose this uncertainty. A current probability is conditional on model inputs, not a guaranteed meeting outcome. Later-period results after model development are not a fresh independent holdout just because a table uses a new filename.

## 8. Regimes
The study uses transparent information-date rules: inflation above target plus one point, and GDP growth below zero. The four combinations describe states; they are not hidden economic truths. Transition frequencies depend on the sample and meeting spacing. Retrospectively smoothed HMM states would leak future information if used as historical signals. Regime dummies must improve chronological forecasts before greater complexity is justified.

## 9. Normative policy
The illustrative rule is i*=r*+pi+.5(pi-2)+.5*x, in percent units. With pi=2, r*=1 and x=0, i*=3. With pi=3, the same assumptions give 4.5. The output gap is actual output relative to potential, not GDP growth. Unknown neutral rates, supply shocks, forward-looking policy and loss weights make the rule conditional. Its scenario range is not a confidence interval or a welfare optimum.

## 10. Discount factors and forwards
For continuously compounded annual decimal zero rate z(T), D(T)=exp(-z(T)*T). With a one-year rate .03 and two-year rate .04, the one-to-two-year forward is (2*.04-1*.03)/(2-1)=.05. Check D(2)=D(1)*exp(-.05). A fitted interval forward is different from an instantaneous point forward and from a physical forecast of Bank Rate. SONIA basis, liquidity and risk premia matter.

An annual quoted overnight rate r has a daily-compounding continuous proxy 365*log(1+r/365). This is not log(1+r), which treats r as an annual effective rate. Exact SONIA cash accrual also needs its calendar and fixing rules. Every conversion must declare its conventions.

## 11. Policy path simulation
Simulate policy decisions at actual confirmed meeting dates, draw move magnitudes from earlier history and update the prior rate in subsequent model evaluations. A calendar jump changes the time-weighted interval average. Holding macro inputs fixed is a conditional scenario, not a full macroeconomic forecast. Parameter block bootstrap widens uncertainty but does not certify all structural or macro risks.

## 12. Policy gaps and an investment threshold
Policy gap=descriptive minus normative. Market gap=descriptive minus market. Normative-market gap=normative minus market. Align dates, horizons and rate conventions first. A rate gap is not automatically expected bond P&L. Risk premia, carry, financing, exposures, uncertainty and executable prices are additional conditions. The decision screen may correctly abstain even when a visible gap is large.

## 13. Monetary and information shocks
A policy tightening can raise rates and lower equities. A positive central-bank information shock can raise both. Rate/equity sign restrictions separate these components only under maintained structural assumptions. The bivariate covariance is whitened and rotated; all admissible rotations matter. Both shocks can occur in one event. An opposite/same-sign split is a crude sensitivity, not proof of pure shocks.

The decomposition is retrospective causal research, not a real-time tradable feature. Full-sample factor estimation and shared underlying rate inputs must not be hidden. A range across rotations is an identification sensitivity range, not a 95% sampling interval.

## 14. Local projections and IV
A local projection estimates future cumulative change y(t+h)-y(t-1) as a function of a shock and controls. Including lagged variables does not by itself make a correlation causal. High-frequency identification needs no other relevant news in the window, valid shock separation and exclusion of alternative channels.

For a single instrument after partialling out controls, beta_IV=sum(z_res*y_res)/sum(z_res*d_res). The denominator is relevance. If it is near zero, the ratio can be enormous and unstable. The study reports robust first-stage t-squared, reduced form and weak-IV-robust Anderson–Rubin sets rather than trusting a narrow-looking conventional interval.

## 15. Weak-IV confidence sets
For each candidate beta, test whether the instrument predicts y-beta*d after controls. Invert the test. The accepted values can be wide, disjoint, empty within the searched grid or touch its boundaries. A finite grid that accepts its endpoint is not proof of a finite bound or exact infinity. Weak instruments can leave an effect unpinned even in a completed, correct implementation. Exclusion cannot be proven by a first-stage F statistic.

## 16. HAC and placebos
HAC covariance sums contemporaneous score products and lagged products with declining weights. It addresses serial dependence under asymptotic conditions, not every model misspecification. The horizon affects dependence. A lead placebo asks whether current shocks appear to explain earlier outcomes, but a failed rejection is not an exogeneity certificate. Avoid mechanically choosing a placebo outcome identical to an included lagged control.

## 17. Gilt price conventions
Clean price excludes accrued interest; dirty price is the settlement value including it. A conventional gilt normally has semiannual coupons and T+1 settlement. First stubs, holidays and ex-dividend entitlement matter. The DMO's record-date boundary is inclusive: a buyer settling on that date still receives the coupon; the first excluded day is later. Mapping that convention incorrectly can create a coupon-sized error.

The source example for a 1% gilt maturing 7 September 2017, settlement 5 January 2015 and yield .655367%, has dirty price about 101.241492 and accrued interest .331492 per £100. The independent QuantLib calculation reproduces it within the stated rounding tolerance. Reference price agreement does not prove an executable historical quote.

## 18. Coupon rights across a sale
If you own a bond across its ex-dividend boundary, you may retain the coupon even after selling before its payment date. The settlement dirty price and an earned coupon receivable must both be accounted for. Buying during an existing ex-dividend period does not earn the next coupon. Short positions owe the corresponding manufactured coupon. Count entitlement, payment and financing dates separately.

## 19. Duration, DV01 and convexity
Long conventional bond prices fall as yields rise. DV01 is the price sensitivity to one basis point; a symmetric numerical estimate is [P(y-1bp)-P(y+1bp)]/2. Source modified duration gives approximate DV01=dirty_price*duration*.0001 per £100. For two legs, q2=-q1*DV01_1/DV01_2 neutralises parallel first-order risk at the sizing date. Lagged sizing can drift at entry; report the drift. Convexity explains residual nonlinear P&L under large parallel moves, while twists expose key-rate risk.

## 20. Self-financing trade accounting
Initial cash equals minus the signed entry value of the positions. At exit, add signed dirty values, coupon cash/receivables and cash financing, then subtract funding, borrow and spread charges. The trade P&L must equal mark-to-market plus coupon terms plus cash interest minus charges. With two synthetic units bought at 100, sold at 101, coupon cash 1 per unit, financing .5 and costs .2, P&L=2*(101-100+1)-.5-.2=3.3. This is a worked example, not performance.

## 21. Carry, costs and economic interpretation
Carry and roll can generate gross gains without predictive skill. Compare matched dates and exposures against an unconditional strategy and cash. Report the opposite direction and cost sensitivities. Assumed halfspreads and repo/borrow charges are scenarios until actual evidence exists. A middle reference price is not a dealer commitment to trade. Costs can eliminate an apparent edge; negative results should remain in the paper.

## 22. Capital and risk statistics
A currency P&L is not a return without a denominator. This study uses fixed £1m committed capital for its named-gilt benchmark and reports excess P&L/capital. That differs from compounded NAV performance. Annualised Sharpe uses sqrt(12)*mean(monthly excess returns)/standard deviation under a conventional scaling assumption; it is unstable in short dependent samples. Cash has no finite Sharpe when excess variance is zero. Scenario losses have no invented probabilities.

## 23. Research governance
Keep primary and secondary experiments distinct. More data are not always more independent information: thousands of revision rows can describe one quarter. Retain failed candidates and inspect source definitions before merging. Never use revised values as if they were released earlier, invent bid/ask fills, bypass a licence or claim ownership/validation that has not occurred. Research can be complete with a no-trade finding and explicitly limited identification.

## Self-assessment
Explain why a Taylor gap need not forecast the MPC. Derive the discount/forward identity. Explain why the GDP revision source matters. Reconstruct one historical as-of information set. Compute Brier and log loss for a confident mistake. Show how a first-stage denominator near zero destabilises IV. Explain an AR set touching both grid boundaries. Distinguish a rotation envelope from a confidence band. Reconcile a coupon receivable after an ex-dividend sale. Show why neutral parallel DV01 leaves twist risk. Explain how positive gross carry can coexist with negative net results. State exactly what additional evidence would be needed before an executable-alpha claim.
"""


def workbook_tables() -> dict[str, str]:
    return {
        "Policy scores": "expanded_scores",
        "Policy uncertainty": "expanded_score_uncertainty",
        "Reliability": "expanded_reliability",
        "Macro intervals": "interval_coverage",
        "Six target scores": "macro_lab_scores",
        "Current forecasts": "macro_lab_current",
        "Six target interval coverage": "macro_lab_coverage",
        "Paired forecast losses": "macro_lab_loss_comparisons",
        "Policy loss sensitivities": "normative_loss_sensitivity",
        "Policy loss paths": "normative_loss_paths",
        "Communications": "communication_indicators",
        "Current macro": "macro_current",
        "Calendar": "official_calendar",
        "Three paths": "calendar_three_paths",
        "Decision screen": "decision_thresholds",
        "Gilt benchmarks": "gilt_metrics",
        "Primary benchmarks": "primary_strategy_metrics",
        "Primary benchmark trades": "primary_strategy_trades",
        "Gilt trades": "gilt_trades",
        "Gilt price checks": "gilt_price_validation",
        "Stress scenarios": "gilt_stress",
        "IV results": "iv_results",
        "Rotation sensitivity": "rotation_sensitivity",
        "Placebo tests": "iv_lead_placebos",
        "Data coverage": "data_coverage",
        "GDP source audit": "gdp_source_comparison",
    }


def workbook(destination: Path, summary: dict) -> Path:
    file = destination / "research_workbook.xlsx"
    with pd.ExcelWriter(file, engine="xlsxwriter") as writer:
        book = writer.book
        header = book.add_format(
            {
                "bold": True,
                "bg_color": "#365D7B",
                "font_color": "white",
                "border": 1,
                "text_wrap": True,
            }
        )
        number = book.add_format({"num_format": "0.0000"})
        for name, table in workbook_tables().items():
            f = data(table)
            f.to_excel(writer, sheet_name=name, index=False)
            sheet = writer.sheets[name]
            sheet.freeze_panes(1, 0)
            sheet.autofilter(0, 0, len(f), len(f.columns) - 1)
            sheet.set_column(0, len(f.columns) - 1, 20, number)
            for j, label in enumerate(f.columns):
                sheet.write(0, j, label.replace("_", " "), header)
            sheet.set_row(0, 32)
        readme = book.add_worksheet("Read me")
        notes = [
            ["The Policy Gap — public-data research workbook"],
            ["Data cutoff", summary["as_of"]],
            ["Decision", "No trade supported by tested evidence"],
            ["Return basis", "Named-gilt monthly excess P&L / fixed £1m capital"],
            [
                "Market grade",
                "Reference mid-prices and fitted curves; not executable quotes",
            ],
            ["Costs", "Assumed halfspreads/funding/borrow; sensitivities retained"],
            [
                "Causal grade",
                "Sign-restriction assumptions; primary Bank Rate IV is weak",
            ],
            ["Contribution record", "See CONTRIBUTIONS.md"],
            ["Sources", "See source manifests and report references"],
        ]
        for i, row in enumerate(notes):
            readme.write_row(i, 0, row)
        readme.set_column(0, 0, 24)
        readme.set_column(1, 1, 95)
        # A real calculation sheet with source-derived inputs, formulas and cached
        # results. LibreOffice subsequently recalculates it independently.
        calc = book.add_worksheet("Formula reconciliation")
        calc.set_column(0, 0, 40)
        calc.set_column(1, 1, 22)
        trade = (
            data("gilt_trades")
            .query("strategy=='long_short_curve' and halfspread_bp==1")
            .iloc[0]
        )
        inputs = [
            ("Mark to market", trade.mark_to_market),
            ("Paid coupon value at exit", trade.coupon_cash_value_at_exit),
            ("Coupon receivable at exit", trade.coupon_receivable_at_exit),
            ("Cash financing", trade.cash_financing),
            ("Funding charge", trade.funding_charge),
            ("Borrow charge", trade.borrow_charge),
            ("Spread cost", trade.spread_cost),
            ("Capital", trade.capital_gbp),
        ]
        calc.write_row(0, 0, ["Source-based trade calculation", "Value"], header)
        for i, row in enumerate(inputs, start=1):
            calc.write_row(i, 0, row)
        calc.write(10, 0, "Net P&L from cashflow formula")
        calc.write_formula(
            10, 1, "=SUM(B2:B5)-SUM(B6:B8)", number, float(trade.net_pnl_currency)
        )
        calc.write(11, 0, "Excess return / fixed capital")
        calc.write_formula(
            11, 1, "=B11/B9", number, float(trade.net_pnl_currency / trade.capital_gbp)
        )
        calc.write(13, 0, "Zero-coupon 1y rate, decimal")
        calc.write(13, 1, 0.03)
        calc.write(14, 0, "Zero-coupon 2y rate, decimal")
        calc.write(14, 1, 0.04)
        calc.write(15, 0, "1y discount factor")
        calc.write_formula(15, 1, "=EXP(-B14)", number, float(np.exp(-0.03)))
        calc.write(16, 0, "1y to 2y interval forward")
        calc.write_formula(16, 1, "=(2*B15-B14)/(2-1)", number, 0.05)
        calc.write(17, 0, "Discount/forward identity error")
        calc.write_formula(17, 1, "=EXP(-2*B15)-B16*EXP(-B17)", number, 0.0)
        calc.write(19, 0, "Illustrative inflation (%)")
        calc.write(19, 1, 2.0)
        calc.write(20, 0, "Illustrative neutral real rate (%)")
        calc.write(20, 1, 1.0)
        calc.write(21, 0, "Illustrative output gap (%)")
        calc.write(21, 1, 0.0)
        calc.write(22, 0, "Normative rule result (%)")
        calc.write_formula(22, 1, "=B21+B20+0.5*(B20-2)+0.5*B22", number, 3.0)
    return file


def recalculate_workbook(file: Path) -> dict:
    from openpyxl import load_workbook

    command = office_command()
    with tempfile.TemporaryDirectory(prefix="policy-gap-recalc-") as temporary:
        out = Path(temporary) / "out"
        out.mkdir()
        profile = Path(temporary) / "profile"
        result = subprocess.run(
            [
                command,
                "-env:UserInstallation=" + profile.as_uri(),
                "--headless",
                "--convert-to",
                "xlsx",
                "--outdir",
                str(out),
                str(file),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=60,
        )
        converted = out / file.name
        if result.returncode != 0 or not converted.exists():
            raise RuntimeError(
                "Independent spreadsheet recalculation failed: "
                + (result.stderr + result.stdout)[-700:]
            )
        book = load_workbook(converted, data_only=True)
        sheet = book["Formula reconciliation"]
        trade = (
            data("gilt_trades")
            .query("strategy=='long_short_curve' and halfspread_bp==1")
            .iloc[0]
        )
        expected = {
            "B11": float(trade.net_pnl_currency),
            "B12": float(trade.net_pnl_currency / trade.capital_gbp),
            "B16": float(np.exp(-0.03)),
            "B17": 0.05,
            "B18": 0.0,
            "B23": 3.0,
        }
        values = {cell: sheet[cell].value for cell in expected}
        if not all(
            isinstance(values[c], (int, float)) and np.isclose(values[c], v, atol=1e-9)
            for c, v in expected.items()
        ):
            raise ValueError(f"Recalculated workbook mismatch: {values}")
        file.write_bytes(converted.read_bytes())
    return {
        "engine": "Bundled LibreOffice headless, isolated profile",
        "formula_cells": values,
        "status": "PASS",
    }


def office_command() -> str:
    configured = os.environ.get("POLICY_GAP_SOFFICE") or shutil.which("soffice")
    bundled = (
        Path.home()
        / ".cache/codex-runtimes/codex-primary-runtime/dependencies/bin/override/soffice"
    )
    if configured:
        return configured
    if bundled.is_file():
        return str(bundled)
    raise RuntimeError(
        "LibreOffice is required for independent recalculation/rendering. Install it or set POLICY_GAP_SOFFICE."
    )


def render_briefing(file: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="policy-gap-slides-") as temporary:
        profile = Path(temporary) / "profile"
        result = subprocess.run(
            [
                office_command(),
                "-env:UserInstallation=" + profile.as_uri(),
                "--headless",
                "--convert-to",
                "pdf",
                "--outdir",
                str(file.parent),
                str(file),
            ],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        if result.returncode != 0 or not file.with_suffix(".pdf").is_file():
            raise RuntimeError(
                "Briefing PDF rendering failed: "
                + (result.stderr + result.stdout)[-700:]
            )


def briefing(destination: Path, summary: dict) -> Path:
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.util import Inches, Pt

    deck = Presentation()
    deck.slide_width = Inches(13.333)
    deck.slide_height = Inches(7.5)
    scores = data("expanded_scores")
    candidate = summary["projection"]["selected_model"]
    test = scores[
        (scores["sample"] == "secondary_2023_plus") & (scores.model == candidate)
    ].iloc[0]
    slides = [
        (
            "The Policy Gap",
            "Monetary policy, expectations and fixed-income relative value\nPublic-data research study | 24 November 2026",
        ),
        (
            "Research decision",
            "No trade supported by the tested evidence.\nUseful policy point forecasts do not imply investable alpha.\nNegative results and uncertainty remain visible.",
        ),
        (
            "Source foundation",
            f"{summary['macro_series']} macro series; {summary['expanded_decisions']} macro-complete decisions\nSource archives, real-time GDP workbook, official minutes/calendar\nNamed-gilt reference prices, independent price checks and source audit\nA local indexed database; no paid cloud database required.",
        ),
        (
            "Information chronology",
            "Observation, publication, availability, vintage and retrieval are separate.\nMonth-only GDP vintages are conservatively delayed.\nMistyped/conflicting vintage columns are quarantined.\nFrozen v1 remains intact; v2 later-period evidence is secondary.",
        ),
        (
            "Model evidence",
            f"Current candidate: {MODEL_NAMES.get(candidate, candidate)}\nLater-period n={int(test.n)}; Brier {test.brier:.4f}; log loss {test.log_loss:.4f}\nMore features do not consistently dominate the simpler base.\nBlock-bootstrap intervals span no improvement.",
        ),
        (
            "Forecast uncertainty",
            "Use earlier realised residuals only.\nCoverage and width are both reported.\nPandemic errors can make GDP bands economically uninformative.\nNominal coverage is not a guaranteed macro forecast.",
        ),
        (
            "Comparable policy paths",
            "Normative rule scenarios / descriptive conditional paths / OIS intervals\nConfirmed MPC dates replace uniform spacing.\n6,000 policy/parameter paths; fixed macro assumptions remain.\nBasis, risk premia and source-date conventions stay explicit.",
        ),
        (
            "Identification",
            f"{summary['causal_event_pairs']} paired rate/equity events; 21 representative rotations\nExplicit monetary/information sign restrictions\nPrimary Bank Rate IV is weak; Anderson–Rubin sets retained\nConditional structural LP is not an unconditional causal certificate.",
        ),
        (
            "Independent gilt checks",
            f"{summary['gilt_validation_sample']} sampled named-gilt quotes\nSeasoned dirty-price match within £0.01: {100 * summary['seasoned_price_match_within_1p']:.2f}%\nAccrual, settlement and record-date boundaries checked\nReference prices are not executable dealer quotes.",
        ),
        (
            "Costed instrument study",
            f"{summary['instrument_simulation_months']} monthly reference-mark observations\nLagged membership and sizing; no future survivor selection\nDirty marks, coupon rights/receivables, funding, borrow and spreads\nBoth tested curve directions are negative after stated costs.",
        ),
        (
            "Portfolio and scenarios",
            "Fixed £1m capital, target £100/bp per leg\nGross leverage/margin and realised DV01 drift reported\nParallel shocks and twists use full revaluation\nNo invented scenario probabilities or capacity certification.",
        ),
        (
            "Release and use",
            "Auditable public-data educational research, not a live trading system\nCode, calculation tables, formulas, documents and UI are tested\nExecutable quote/cost evidence and independent review remain use gates\nContribution record and source licences are retained.",
        ),
    ]
    for title, body in slides:
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = RGBColor.from_string("E7E5DF")
        bar = slide.shapes.add_shape(1, 0, 0, deck.slide_width, Inches(1.1))
        bar.fill.solid()
        bar.fill.fore_color.rgb = RGBColor.from_string("365D7B")
        bar.line.fill.background()
        box = slide.shapes.add_textbox(
            Inches(0.6), Inches(0.25), Inches(12), Inches(0.6)
        )
        p = box.text_frame.paragraphs[0]
        p.text = title
        p.font.name = "Arial"
        p.font.size = Pt(27)
        p.font.bold = True
        p.font.color.rgb = RGBColor(255, 255, 255)
        box = slide.shapes.add_textbox(
            Inches(0.7), Inches(1.65), Inches(11.8), Inches(5)
        )
        box.text_frame.word_wrap = True
        for i, line in enumerate(body.splitlines()):
            p = (
                box.text_frame.paragraphs[0]
                if i == 0
                else box.text_frame.add_paragraph()
            )
            p.text = line
            p.font.name = "Arial"
            p.font.size = Pt(22)
            p.font.color.rgb = RGBColor.from_string("263440")
            p.space_after = Pt(22)
    file = destination / "research_briefing.pptx"
    for title, filename in [
        ("Matched forecast evidence", "policy_model_comparison"),
        ("Policy paths on common horizons", "calendar_paths"),
        ("Costed reference-mark results", "reference_gilt_performance"),
    ]:
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = RGBColor.from_string("E7E5DF")
        box = slide.shapes.add_textbox(
            Inches(0.5), Inches(0.2), Inches(12.3), Inches(0.6)
        )
        p = box.text_frame.paragraphs[0]
        p.text = title
        p.font.name = "Arial"
        p.font.size = Pt(25)
        p.font.bold = True
        p.font.color.rgb = RGBColor.from_string("29455F")
        picture = ROOT / "outputs/completion/figures" / (filename + ".png")
        with PILImage.open(picture) as image:
            width, height = image.size
        scale = min(12.2 / width, 5.9 / height)
        pw, ph = width * scale, height * scale
        slide.shapes.add_picture(
            str(picture),
            Inches((13.333 - pw) / 2),
            Inches(1.1),
            width=Inches(pw),
            height=Inches(ph),
        )
    # python-pptx 1.0.2 has no public reorder method; keep each evidence chart
    # beside its argument, and leave the release judgement as the final slide.
    identifiers = list(deck.slides._sldIdLst)
    order = [0, 1, 2, 3, 4, 12, 5, 6, 13, 7, 8, 9, 14, 10, 11]
    for item in identifiers:
        deck.slides._sldIdLst.remove(item)
    for index in order:
        deck.slides._sldIdLst.append(identifiers[index])
    for index, slide in enumerate(deck.slides, 1):
        footer = slide.shapes.add_textbox(
            Inches(0.6), Inches(7.12), Inches(12.0), Inches(0.22)
        )
        p = footer.text_frame.paragraphs[0]
        p.text = f"THE POLICY GAP  |  24 NOVEMBER 2026  |  PERSONAL RESEARCH                                      {index:02d} / 15"
        p.font.name = "Arial"
        p.font.size = Pt(9)
        p.font.color.rgb = RGBColor.from_string("586875")
    deck.save(file)
    return file


def publish() -> None:
    summary = json.loads((ROOT / "outputs/completion/study_summary.json").read_text())
    destination = ROOT / "reports/completion"
    destination.mkdir(exist_ok=True)
    figure_dir = ROOT / "outputs/completion/figures"
    figure_dir.mkdir(exist_ok=True)
    fig = figures(figure_dir, summary)
    supporting_documents(ROOT, summary)
    sections = paper_sections(summary)
    sections.insert(
        5,
        (
            "5.1. Six-target, multi-horizon model comparison",
            (
                f"The expanded forecasting laboratory produces {summary['macro_lab_predictions']:,} chronological predictions across six targets and eleven fixed candidates. Calendar horizons are current period and 1/3/6/12 months for monthly series, or current quarter and 3/6/12 months for GDP. Persistence, mean, seasonal naive, moving average, AR(1), ARIMA random walk with drift, ridge/Elastic Net autoregressions, ridge/static-factor bridges and a calibrated local-level filter use historical as-of features and only already-published training labels. No advanced-model superiority is presumed.\n\n"
                "All candidates are compared on matched origins. MAE, RMSE, bias, directional accuracy, seasonal MASE, rolling interval coverage/width and endpoint quantile loss are retained. Pre-2023 MAE chooses the current model separately by target and horizon. The later sample is secondary; repeated GDP targets are counted separately from forecast origins, and overlapping-horizon HAC tests are exploratory without multiplicity adjustment. The static factor bridge is not a full dynamic-factor likelihood; the release-age bridge is not a fitted MIDAS polynomial. Technical documentation specifies every fixed penalty and filter assumption.\n\n"
                "Results vary by target and horizon. Some bridge models modestly improve core/services inflation point errors; simple benchmarks remain competitive elsewhere, and every failed challenger is preserved. Wide GDP intervals and sparse independent target periods limit claims of improvement. There is no single model demonstrated to perform exceptionally across the full mandate."
            ),
        ),
    )
    policy_index = next(
        i for i, section in enumerate(sections) if section[0].startswith("8.")
    )
    sections.insert(
        policy_index,
        (
            "7.1. Illustrative policy loss and communication evidence",
            (
                f"A calibrated backward-looking IS/Phillips recursion compares 12-quarter policy losses under {summary['illustrative_policy_loss_cases']} combinations of neutral rate, output/smoothing weights, demand/supply/stress shocks, persistence and transmission lag. The bounded numerical minimiser is compared against unchanged, conventional Taylor and smoothed Taylor paths under identical assumptions. Inflation stabilisation, output stabilisation and rate changes enter an explicit discounted quadratic loss.\n\n"
                "This is a transparent conditional scenario exercise. Its initial output gaps, transmission coefficients, shocks and welfare weights are assumed; it is not an estimated causal transmission system, a solved forward-looking New Keynesian model or a uniquely optimal Bank of England recommendation. Sensitivity to these choices is part of the result.\n\n"
                "Four verified official 2026 summary pages also form a timestamped communication corpus with transparent inflation/growth/labour/tightening/easing/stability/uncertainty dictionaries. Counts, denominators and review excerpts remain available. This small corpus is not a full historical minutes/speech/voting database; sentiment has not been manually validated, and post-decision pages never predict their own decision."
            ),
        ),
    )
    risk_index = next(
        i for i, section in enumerate(sections) if section[0].startswith("11.")
    )
    sections.insert(
        risk_index,
        (
            "10.1. Declared primary strategy benchmarks",
            (
                "The same named-gilt cashflow engine additionally evaluates 2s10s, a 2s5s10s butterfly and front-end duration, both directions at every declared cost level. Quantities and membership remain fixed from lagged source data. Two-leg and butterfly neutral-risk budgets are comparable; the front-end position is deliberately directional and is not presented as a neutral-risk alpha comparison. Actual selected maturities and key-rate exposures are recorded.\n\n"
                "These are unconditional reference-price benchmarks, with no fabricated policy-conditioned training history. All net results and transaction-cost break-even levels are retained; an attractive retrospective direction is not a forecast signal. Source mids, assumed borrow/funding and a 30-month sample cannot establish tradable alpha, capacity or liquidity. The original adverse 2s5s results remain alongside the larger declared universe."
            ),
        ),
    )
    bibliography = json.loads(
        (ROOT / "research/completion/bibliography.json").read_text()
    )
    references = []
    for item in bibliography:
        date = item.get("published") or [["year unverified"]]
        year = date[0][0]
        references.append(
            f"{', '.join(item['authors'])} ({year}). {item['title']}. {', '.join(item['journal'])}. {item['url']}"
        )
    references += [
        "Office for National Statistics: time-series releases and real-time GDP database. https://www.ons.gov.uk/economy/grossdomesticproductgdp/datasets/realtimedatabaseforukgdpabmi",
        "Bank of England: yield curves and conventions. https://www.bankofengland.co.uk/statistics/yield-curves",
        "Braun, Miranda-Agrippino and Saha: UK Monetary Policy Event-Study Database. https://www.bankofengland.co.uk/working-paper/2023/measuring-monetary-policy-in-the-uk-ukmpd",
        "Bank of England: confirmed MPC calendar. https://www.bankofengland.co.uk/monetary-policy/upcoming-mpc-dates",
        "UK Debt Management Office: historical prices and limits. https://www.dmo.gov.uk/data/gilt-market/historical-prices-and-yields/",
        "UK Debt Management Office: Formulae for Calculating Gilt Prices from Yields, 4th edition. https://www.dmo.gov.uk/media/334d05fo/yldeqns_v4.pdf",
    ]
    sections.append(
        (
            "References and verification scope",
            "\n\n".join(references)
            + "\n\nBibliographic metadata are verified through the DOI registry and official source pages. Method discussion is not independent replication. Full payload URLs/hashes and implementation/protocol records provide the empirical source trail.",
        )
    )
    technical = (destination / "technical_documentation.md").read_text()
    technical_sections = {}
    for block in technical.split("\n## ")[1:]:
        head, body = block.split("\n", 1)
        technical_sections[head] = body.strip()
    for letter, heading in zip(
        "ABCDE",
        [
            "Forecast specification",
            "Committee probabilities and path construction",
            "Normative loss exercise",
            "Identification and inference",
            "Instrument valuation and returns",
        ],
    ):
        sections.append(
            (
                "Technical appendix " + letter + " — " + heading,
                technical_sections[heading],
            )
        )
    text = (
        "# The Policy Gap — Monetary Policy, Expectations and Fixed Income Relative Value\n\n"
        + "\n\n".join("## " + h + "\n\n" + b for h, b in sections)
    )
    (destination / "research_paper.md").write_text(text)
    figure_mapping = {
        "5. Macroeconomic forecasts and uncertainty": fig[
            "prediction_interval_coverage"
        ],
        "6. Probabilistic MPC models and regime checks": fig["policy_model_comparison"],
        "7. Three policy paths on comparable conventions": fig["calendar_paths"],
        "8. Identification, information shocks and weak IV": [
            fig["weak_instrument_diagnostics"],
            fig["structural_transmission"],
        ],
        "10. Costed instruments, attribution and risk": fig[
            "reference_gilt_performance"
        ],
    }
    appendices = [
        (
            "Current verified indicators",
            data("macro_current")[["series", "period", "value", "unit"]],
        ),
        ("MPC scores on matched samples", data("expanded_scores")),
        (
            "Illustrative loss: r*=1, lag=1, persistence=.5, output weight=1, smoothing=.5",
            data("normative_loss_sensitivity").query(
                "rstar==1 and transmission_lag_quarters==1 and shock_persistence==.5 and lambda_output==1 and gamma_smoothing==.5"
            )[
                [
                    "scenario",
                    "rule",
                    "first_rate_pct",
                    "rate_4q_pct",
                    "loss_12_quarters",
                ]
            ],
        ),
        (
            "Six-target current-period validation",
            data("macro_lab_scores").query(
                "horizon_months==0 and sample=='secondary_2023_plus'"
            )[["series", "model", "n", "unique_target_periods", "mae", "rmse"]],
        ),
        (
            "Primary instrument benchmark sensitivities",
            data("primary_strategy_metrics")[
                [
                    "strategy",
                    "direction",
                    "halfspread_bp",
                    "months",
                    "net_pnl_currency",
                    "max_drawdown_currency",
                ]
            ],
        ),
        ("Prediction interval coverage and width", data("interval_coverage")),
        (
            "Calendar-aligned policy gaps",
            data("calendar_three_paths").query("basis_bp==0")[
                [
                    "start_year",
                    "end_year",
                    "policy_gap_bp",
                    "market_gap_bp",
                    "normative_market_gap_bp",
                ]
            ],
        ),
        (
            "Reference-gilt cost sensitivity",
            data("gilt_metrics")[
                [
                    "strategy",
                    "halfspread_bp",
                    "months",
                    "net_pnl_currency",
                    "max_drawdown_currency",
                ]
            ],
        ),
        (
            "Full-revaluation risk scenarios",
            data("gilt_stress")[
                [
                    "scenario",
                    "short_shock_bp",
                    "long_shock_bp",
                    "full_revaluation_pnl",
                    "capital_fraction",
                ]
            ],
        ),
    ]
    pdf_document(
        destination / "research_paper.pdf",
        "The Policy Gap",
        sections,
        figure_mapping,
        appendices,
    )
    guide = (
        study_guide()
        + """

## 24. Direct forecasting, shrinkage and factors
A direct-horizon regression predicts y(t+h) from the vector actually known at t. Training pairs are eligible only after their labels are published. Standardise using the training mean/scale, never the whole sample. Ridge solves beta=(X'X+n*lambda*I)^(-1)X'(y-ybar). If one centred predictor has X'X=100, X'y=50 and n*lambda=10, beta=50/110=.4545 rather than OLS .5. Elastic Net additionally soft-thresholds small coefficients. Neither guarantees better future forecasts. Principal components are fitted to the training matrix; rotating a full-sample matrix before backtesting leaks information.

## 25. Calendar horizons and ragged releases
A current-period nowcast targets an observation not yet published. A one-month horizon from November targets December, even if the latest known unemployment period is August. GDP is quarterly: current-quarter and 3/6/12-month targets do not create monthly GDP. A bridge carries each known value and its age; it does not invent a release. Seasonal naive uses the last observed same-season value. Several monthly origins can predict one GDP quarter, so45 forecast errors do not imply45 independent quarterly outcomes.

## 26. Conditional policy loss
The scenario recursion is x_next=.7*x-.2*(lagged_i-pi-r*)+d and pi_next=2+.7*(pi-2)+.15*x+s. With x=0, pi=4, r*=1, i=3 and no shock/lag, the next gap is+.4 and inflation 3.4. With output weight 1 and no policy change, one-period loss is(3.4-2)^2+.4^2=2.12. The optimiser chooses a bounded12-quarter path, with discounted inflation, output and smoothing losses. Conventional/smoothed/forward Taylor comparators update as the assumed states evolve; the forward rule uses the scenario's one-quarter prediction. Calibrated expectations are not observed future data or a solved rational-expectations equilibrium. Change weights, lag or neutral rate before interpreting the path.

## 27. Questions with numerical checks
Why can a publication-age bridge help yet fail in a new regime? What is leaked if current revised history replaces a past feature vector? Compute seasonal MASE with errors(.2,.4) and known seasonal scale.3: the answer is1. Explain why a.95 band with width 70pp may have little decision value. Derive the butterfly sizing q_i=100*w_i/DV01_i for w=(.5,-1,.5): signed sizing-date DV01 sums to zero while curvature risk remains. If net P&L before spread is-£1,000 and entry+exit spread sensitivity is£500/bp, break-even spread is-2bp; no positive spread rescues that case with other assumptions fixed. Explain why none of these calculations establishes a future profit.
"""
    )
    (destination / "learning_guide.md").write_text(guide)
    guide_sections = []
    for block in guide.split("\n## ")[1:]:
        head, body = block.split("\n", 1)
        guide_sections.append((head, body))
    pdf_document(
        destination / "learning_guide.pdf",
        "Research Defence and Learning Guide",
        guide_sections,
    )
    by_heading = dict(sections)
    executive_sections = [
        (h, by_heading[h])
        for h in [
            "1. Abstract and research decision",
            "6. Probabilistic MPC models and regime checks",
            "10. Costed instruments, attribution and risk",
            "11. Robustness, prospective accountability and release judgement",
        ]
    ]
    executive_sections.append(
        (
            "Thesis invalidation and alternatives",
            "The no-trade conclusion would be challenged by genuinely prospective, matched-risk policy-gap returns that exceed cash/carry benchmarks after observed executable spread, borrow, financing and collateral costs, with stable out-of-sample forecast gains. A positive reference-mark direction alone does not meet that test. Plausible alternatives include compensation for duration/curve risk, carry, risk premia, stale data and sample selection. Until that evidence exists, simulated research and continued prospective accountability are the defensible uses.",
        )
    )
    (destination / "executive_memorandum.md").write_text(
        "# Executive research memorandum\n\n"
        + "\n\n".join("## " + h + "\n\n" + b for h, b in executive_sections)
    )
    pdf_document(
        destination / "executive_memorandum.pdf",
        "Executive Research Memorandum",
        executive_sections,
    )
    (destination / "monetary_policy_memorandum.md").write_text(
        "# Monetary policy memorandum\n\n"
        + by_heading["7. Three policy paths on comparable conventions"]
        + "\n\nCurrent indicators\n\n"
        + data("macro_current")[["series", "period", "value", "unit"]].to_csv(
            index=False
        )
        + "\nCurrent policy probabilities\n\n"
        + data("current_expanded_probabilities").to_csv(index=False)
        + "\nNext confirmed decision: "
        + summary["projection"]["next_confirmed_meeting"]
        + "\n\nNo investment recommendation follows automatically from a policy gap."
    )
    policy_sections = [
        (
            "Economic conditions and uncertainty",
            "The latest available headline inflation is3.6% YoY, core2.8% and services3.7%; regular-pay three-month annual growth is3.5%, unemployment4.6% for its source observation period and GDP growth0.7% QoQ. These releases refer to different periods and are not simultaneous measurements of one state. Sticky services/pay pressures support an inflation-persistence scenario, while labour/revision uncertainty leaves room for weaker demand. Current Bank Rate and source dates are shown in the calculation tables.",
        ),
        (
            "Policy alternatives",
            by_heading["7. Three policy paths on comparable conventions"],
        ),
        (
            "Transmission and illustrative loss",
            by_heading["7.1. Illustrative policy loss and communication evidence"],
        ),
        (
            "Expected committee behaviour",
            by_heading["6. Probabilistic MPC models and regime checks"],
        ),
    ]
    pdf_document(
        destination / "monetary_policy_memorandum.pdf",
        "Monetary Policy Memorandum",
        policy_sections,
    )
    (destination / "monetary_policy_memorandum.md").write_text(
        "# Monetary policy memorandum\n\n"
        + "\n\n".join("## " + h + "\n\n" + b for h, b in policy_sections)
    )
    file = workbook(destination, summary)
    calculation = recalculate_workbook(file)
    (destination / "workbook_recalculation.json").write_text(
        json.dumps(calculation, indent=2)
    )
    render_briefing(briefing(destination, summary))
    supporting_documents(ROOT, summary)
    print(
        "Published paper, guide, memos, formula workbook and briefing; independent workbook recalculation PASS",
        flush=True,
    )


if __name__ == "__main__":
    publish()
