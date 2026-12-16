"""Render the evidence addendum from the completed experiment's tables."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from policy_gap.strengthening import OUT, ROOT

DESTINATION = ROOT / "reports/strengthening"
INSTRUMENTS = {
    "raw_target": "UKMPD Target",
    "monetary": "UKMPD monetary",
    "ctv_hf": "CTV high-frequency",
    "ctv_narrative": "CTV narrative extension",
}
SAMPLES = {
    "full": "Full",
    "pre_2020": "Pre-2020",
    "ctv_matched": "CTV overlap",
    "narrative_matched": "Narrative overlap",
}
COMBINATIONS = {
    "persistence": "Persistence",
    "v2_development_choice": "V2 development choice",
    "equal_mean": "Equal mean",
    "median": "Median",
    "trimmed_mean": "Trimmed mean",
    "robust_stack": "Robust stack",
    "guarded_stack": "Guarded stack",
}


def table(name: str) -> pd.DataFrame:
    return pd.read_csv(OUT / "tables" / (name + ".csv"))


def interval(raw: str) -> str:
    segments = []
    for lo, hi in json.loads(raw):
        left = "(−∞" if lo is None else f"[{lo:+.2f}"
        right = "+∞)" if hi is None else f"{hi:+.2f}]"
        segments.append(f"{left}, {right}")
    return " ∪ ".join(segments) or "Empty"


def pounds(amount: float) -> str:
    return f"{'−' if amount < 0 else ''}£{abs(amount):,.2f}"


def identification_figure(iv: pd.DataFrame, out: Path) -> None:
    colors = {
        "raw_target": "#365d7b",
        "monetary": "#8e5149",
        "ctv_hf": "#777d69",
        "ctv_narrative": "#655b78",
    }
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 9,
            "axes.spines.right": False,
            "axes.spines.top": False,
            "axes.spines.left": False,
            "text.color": "#263440",
        }
    )
    fig, (left, right) = plt.subplots(1, 2, figsize=(11.4, 4.0), layout="constrained")
    impact = iv[(iv.outcome == "log_monthly_gva") & (iv.horizon_months == 0)]
    x = np.arange(len(SAMPLES))
    for i, (key, label) in enumerate(INSTRUMENTS.items()):
        frame = (
            impact[impact.instrument == key]
            .groupby("sample")
            .first_stage_robust_f.agg(["min", "max"])
        )
        positions = [
            x[n] + (i - 1.5) * 0.15
            for n, sample in enumerate(SAMPLES)
            if sample in frame.index
        ]
        frame = frame.reindex([sample for sample in SAMPLES if sample in frame.index])
        left.vlines(positions, frame["min"], frame["max"], colors=colors[key], lw=2.2)
        left.scatter(
            positions,
            (frame["min"] + frame["max"]) / 2,
            color=colors[key],
            s=20,
            label=label,
        )
    left.axhline(10, color="#697478", lw=1, linestyle="--")
    left.set_xticks(x, list(SAMPLES.values()), rotation=13, ha="right")
    left.set_ylabel("HAC first-stage t²")
    left.set_title("Monthly Bank Rate relevance", loc="left", weight="bold")
    left.legend(frameon=False, fontsize=8, loc="upper left", ncol=2)
    left.set_ylim(0, 58)
    left.grid(axis="y", color="#dadfe2", alpha=0.65)
    fit = iv[
        (iv["sample"] == "full")
        & (iv.lags_months == 12)
        & (iv.outcome == "log_monthly_gva")
    ]
    for key, offset in (("raw_target", -0.12), ("monetary", 0.12)):
        f = fit[fit.instrument == key].sort_values("horizon_months")
        for i, row in enumerate(f.itertuples()):
            ((lo, hi),) = json.loads(row.ar95_exact_segments)
            y = i + offset
            right.hlines(y, lo, hi, color=colors[key], lw=1.5)
            right.scatter(
                row.coefficient,
                y,
                color=colors[key],
                s=21,
                label=INSTRUMENTS[key] if i == 0 else None,
            )
    right.axvline(0, color="#697478", lw=1, linestyle="--")
    right.set_yticks(
        np.arange(7), [str(h) for h in sorted(fit.horizon_months.unique())]
    )
    right.invert_yaxis()
    right.set_ylabel("Horizon (months)")
    right.set_xlabel("GVA level response (%) per 100 bp tightening")
    right.set_title("Full-sample pointwise 95% AR sets", loc="left", weight="bold")
    right.grid(axis="x", color="#dadfe2", alpha=0.65)
    right.legend(frameon=False, fontsize=8, loc="lower right")
    fig.savefig(out, dpi=180, facecolor="white")
    plt.close(fig)


def render() -> None:
    DESTINATION.mkdir(parents=True, exist_ok=True)
    summary = json.loads((OUT / "summary.json").read_text())
    iv = table("monthly_iv")
    identification_figure(iv, DESTINATION / "monthly_identification.png")
    impact = iv[(iv.outcome == "log_monthly_gva") & (iv.horizon_months == 0)]
    positive = sum(
        bool(segments := json.loads(raw))
        and all(lo is not None and lo > 0 for lo, _ in segments)
        for raw in impact.ar95_exact_segments
    )
    post = table("post_impact_gva")
    first_rows = []
    for (sample, name), f in impact.groupby(["sample", "instrument"], sort=False):
        first_rows.append(
            f"| {SAMPLES[sample]} | {INSTRUMENTS[name]} | {f.n.min()}–{f.n.max()} | {f.first_stage_robust_f.min():.2f}–{f.first_stage_robust_f.max():.2f} |"
        )
    gva = iv[(iv.outcome == "log_monthly_gva") & (iv.horizon_months >= 12)]
    twelve = gva[
        (gva["sample"] == "full") & (gva.lags_months == 12) & (gva.horizon_months == 12)
    ]
    full_ci = ", ".join(
        f"{INSTRUMENTS[r.instrument]} {interval(r.ar95_exact_segments)}"
        for r in twelve.itertuples()
    )
    influence = table("monthly_year_influence")
    influence = (
        influence[influence["sample"] == "full"]
        .groupby("instrument")
        .first_stage_robust_f.min()
    )
    leads = table("monthly_lead_placebos")
    combined = table("combined_scores")
    later = combined[combined["sample"] == "secondary_2023_plus"]
    forecast_rows = []
    for model, label in COMBINATIONS.items():
        f = later[later.model == model]
        forecast_rows.append(
            f"| {label} | {(f.skill_vs_persistence > 0).sum()}/{len(f)} | {(f.delta_persistence_upper95 < 0).sum()} | {f.skill_vs_persistence.median():+.1%} | {f.skill_vs_persistence.min():+.1%} |"
        )
    long_gdp = later[(later.series == "gdp") & (later.horizon_months == 12)].set_index(
        "model"
    )
    live = table("prospective_forecasts")
    replayed = table("futures_event_metrics")
    replayed = replayed[
        (replayed.information_set == "signal_time_refit") & (replayed.spread_ticks == 1)
    ].set_index("strategy")
    market_rows = []
    for strategy, label in {
        "policy_gap": "Policy gap",
        "no_change_gap": "No-change gap",
        "expected_decision_sign": "Expected decision sign",
        "matched_long": "Matched always long",
        "matched_short": "Matched always short",
        "cash": "Cash",
    }.items():
        row = replayed.loc[strategy]
        market_rows.append(
            f"| {label} | {int(row.active_events)} | {pounds(row.gross_pnl_gbp)} | {pounds(row.net_pnl_gbp)} |"
        )
    counts = summary["futures_event_coverage"]
    stress = table("event_influence")
    stress = stress[
        (stress.information_set == "signal_time_refit") & (stress.spread_ticks == 1)
    ].set_index("strategy")
    daily = table("daily_metrics")
    evaluation = daily[daily["sample"] == "evaluation"].set_index("strategy")
    development = daily[daily["sample"] == "development"].set_index("strategy")
    leader = evaluation.net_gbp.idxmax()
    best = evaluation.loc[leader]
    history = table("historical_ois_challenge")
    earlier = history[history.strategy == "anchor"]
    daily_rows = []
    for name, row in evaluation.iterrows():
        daily_rows.append(
            f"| {name.replace('_', ' ').title()} | {pounds(development.loc[name, 'net_gbp'])} | {pounds(row.net_gbp)} | {pounds(row.double_gbp)} | {pounds(row.four_ticks_gbp)} | {pounds(row.drawdown_gbp)} | {row.adjusted_p:.3f} |"
        )
    text = (
        f"""# The Policy Gap · Evidence addendum

16 December 2026 revision · Personal research. Macro information cutoff 24 November. The market snapshot has its own capture date. The [protocol](../../research/strengthening/PROTOCOL.md) documents the comparisons, including refinements prompted by observed failures. The evaluation periods have already been examined.

The monthly Bank Rate first stage is materially stronger than in the earlier quarterly specification. Longer-run output effects remain imprecise. Named futures prices now support a delayed-entry simulation across {counts["covered"]} meetings. The candidate's net simulated P&L was {pounds(replayed.loc["policy_gap", "net_pnl_gbp"])} with the central cost assumptions. Forecast combinations improve some targets, while the development evidence favours persistence for most prospective selections.

## Daily SONIA futures

The [daily protocol](../../research/strengthening/DAILY_PROTOCOL.md) fixes the candidate rules, costs and evaluation criteria. The development selector chose **{summary["daily_locked_choice"]}**. The monthly committee refits on completed outcomes and earned **{pounds(evaluation.loc["committee", "net_gbp"])}** over {int(best.sessions)} evaluation sessions. The committee lost {pounds(abs(development.loc["committee", "net_gbp"]))} in development. Previously examined history makes this an exploratory comparison.

The anchor trades convergence of the implied rate toward the previous Bank Rate less 5 bp. Extrapolation takes the opposite side. Trend and reversal compare the same expiry over 5, 20 or 60 sessions. Signals use the preceding close. Each row shows one-contract historical mark P&L after fees and spreads. The standard case uses one tick plus £2 per round trip. Double and four-tick cases increase the spread. The evaluation runs from January through 20 November 2026.

| Rule | 2025 net | 2026 net | Double | Four ticks | Max drawdown | Adjusted p |
|---|---:|---:|---:|---:|---:|---:|
"""
        + "\n".join(daily_rows)
        + f"""

The highest 2026 net was **{leader.replace("_", " ")}**. Its development result was {pounds(development.loc[leader, "net_gbp"])}. Removing its best evaluation month leaves {pounds(best.ex_best_month_gbp)}. Its pointwise 95% block interval is {pounds(best.lower95)} to {pounds(best.upper95)}. The adjusted p uses the largest standardised centred profit across competing rules in each of 4,000 paired ten-session block draws. This resamples realised strategy returns with the fitted choices held fixed. **{summary["daily_screen_passes"]} rules passed** the joint cost, concentration and statistical screen. Funding, collateral and fill quality remain unmeasured. [Daily results](../../outputs/strengthening/tables/daily_metrics.csv) · [Selection dates](../../outputs/strengthening/tables/daily_selection.csv)

### Earlier market regimes

After observing the daily results, I checked the anchor against {len(earlier)} monthly windows from {earlier.entry.min()} to {earlier.exit.max()}. On this disjoint fitted-curve proxy, the rule earned {pounds(earlier.gross_gbp.sum())} gross and **{pounds(earlier.net_gbp.sum())} net**, with {pounds(earlier.double_gbp.sum())} under double spreads. Each window reprices a fixed 91-day forward starting 91 days after entry. The proxy uses a constant £25 per basis point and monthly turnover. These results challenge the stability of the 2026 gain across regimes. [Earlier OIS challenge](../../outputs/strengthening/tables/historical_ois_challenge.csv)

## Monetary policy identification

The monthly design pairs MPC announcement shocks with end-month changes in Bank Rate. It uses the ONS monthly chain-volume GVA index and CPI and unemployment series for retrospective outcomes and controls. A source month with an incomplete event record stays missing. Monthly regressions include 3, 6 or 12 lags of GVA, CPI, unemployment and Bank Rate. The matched samples use only months observed for every instrument being compared. The sign-separated UKMPD variant also controls for the corresponding information component. Outcome units are percent of level for GVA and CPI, and percentage points for unemployment, per 100 bp initial Bank Rate change.

The author workbook adds the high-frequency instrument of Cesa-Bianchi, Thwaites and Vicondoa (CTV) and their extension of the Cloyne–Hürtgen narrative instrument. These designs use different measurements and exclusion assumptions. [ONS monthly output](https://www.ons.gov.uk/economy/grossdomesticproductgdp/timeseries/ecy2/mgdp) · [BoE UKMPD](https://www.bankofengland.co.uk/working-paper/2023/measuring-monetary-policy-in-the-uk-ukmpd) · [CTV paper and data](https://ambrogiocesabianchi.com/publications.html) · [IMF monthly LP-IV application](https://www.imf.org/-/media/files/publications/selected-issues-papers/2024/english/sipea2024028.pdf)

| Sample | Instrument | Impact months | First-stage t² range over lag choices |
|---|---|---:|---:|
"""
        + "\n".join(first_rows)
        + f"""

The full-sample 12-lag impact first stage remains above 10 when leaving out any single calendar year. The minima are {influence["raw_target"]:.2f} for Target and {influence["monetary"]:.2f} for the information-separated instrument. Ten is a heuristic for relevance. Neither that statistic nor the fact that all {len(leads)} lead-placebo sets include zero verifies exclusion. The monthly outcome series come from revised vintages, and the UKMPD decomposition is treated as given.

The same-month response is a warning for causal interpretation. **{positive} of {len(impact)}** output sets lie wholly above zero following a tightening. Monthly GVA includes activity before the announcement. Common news and central-bank information may also explain a positive association. A timing sensitivity measures cumulative growth from the meeting month to horizon h, removing the impact month's change. **{int(post.ar95_includes_zero.sum())} of {len(post)}** such sets include zero at 12–36 months. This change of outcome also removes any genuine immediate effect. [Timing sensitivity](../../outputs/strengthening/tables/post_impact_gva.csv)

The exact inversion of the pointwise HAC Anderson–Rubin test includes zero in **{int(gva.ar95_includes_zero.sum())} of {len(gva)}** output specifications at 12–36 months. The lone exclusion is positive. At 12 months in the full sample with 12 lags, the sets are {full_ci}. These results support a more reliable first stage and give a direct measure of how much uncertainty remains about output.

![Monthly first stage and output response](monthly_identification.png)

## Forecast comparisons

Development requires both the forecast origin and publication of its outcome before 1 January 2023. The correction excludes {summary["macro_boundary_embargo_rows"]:,} crossing prediction rows from both score samples. They become available for expanding-window estimation only after release. The archived ledger retains the earlier selections. The revision is a retrospective recalculation at the November data cutoff.

Each later comparison uses the same model origins and realised releases. Repeated forecasts of a GDP quarter count together, with equal weight on each unique target. Block intervals use 2,000 paired draws. The intervals are pointwise and the searches cover multiple horizons and models.

| Model | Lower target MAE vs persistence | Pointwise interval favours model | Median skill | Worst skill |
|---|---:|---:|---:|---:|
"""
        + "\n".join(forecast_rows)
        + f"""

Two autoregressions made extreme 12-month GDP predictions. The guarded stack limits their contribution using dispersion among forecasts known at the origin. At 12 months, its target MAE is **{long_gdp.loc["guarded_stack", "target_weighted_mae"]:.3f} percentage points**, versus **{long_gdp.loc["robust_stack", "target_weighted_mae"]:.3f}** for the unguarded stack and **{long_gdp.loc["persistence", "target_weighted_mae"]:.3f}** for persistence, over {int(long_gdp.loc["persistence", "n_targets"])} unique quarters. The guard is a diagnosis and sensitivity added after observing those errors.

The prospective selection keeps persistence for {int(live.model.eq("persistence").sum())} of {len(live)} target and horizon pairs. It uses pre-2023 scores and published labels only. {int(live.lower95.notna().sum())} forecasts have 95% residual bands. The ledger records the actual forecast generation time. Prospective skill will be measurable as targets publish.

## Exchange-traded futures

The broker export contains {summary["broker_bars"]:,} daily bars across named contract expiries and {summary["broker_quotes"]} delayed bid/ask snapshots. {summary["excluded_broker_bars"]} bars failed volume or price checks. One-contract quoted spreads are {", ".join(pounds(x) for x in summary["broker_quotes_gbp_spreads"])}. The broker supplies a last-trade timestamp on some snapshots and omits an exchange timestamp for the bid and ask. Daily futures closes may reflect settlement. [ICE Long Gilt](https://www.ice.com/products/37650336/LONG-GILT-FUTURE) · [ICE Three Month SONIA](https://www.ice.com/api/productguide/spec/68361266/pdf) · [IBKR historical bar conventions](https://interactivebrokers.github.io/tws-api/historical_bars.html)

Use the first subsequent quarterly SONIA accrual period and the rate signal two sessions before each meeting. Take the following session's closing mark as entry and the meeting day's mark as exit. The signal uses a fixed 25 bp move size, −5 bp SONIA basis, 5 bp threshold and an unchanged rate through the futures accrual period after the forecast decision. That last assumption can be materially wrong. Refit the pre-2023-selected committee model at the signal date to cover all {counts["covered"]} meetings. The first pass using only eligible archived forecasts covered {summary["futures_archived_forecast_windows"]} meetings and is retained.

| Strategy | Active meetings | Gross mark P&L | Net with one standard tick and £2 fee |
|---|---:|---:|---:|
"""
        + "\n".join(market_rows)
        + f"""

Removing the worst meeting changes the policy-gap net to {pounds(stress.loc["policy_gap", "without_worst_gbp"])}. Removing the best changes the matched short to {pounds(stress.loc["matched_short", "without_best_gbp"])}. Both signs depend on individual meetings. [Meeting influence](../../outputs/strengthening/tables/event_influence.csv)

The sign of the policy-gap result is negative even before trading costs. The sample is short and the always-short comparator has directional rate exposure. This simulation uses historic daily marks and scenario costs. Executable validation requires contemporaneous side quotes at the entry and exit times, depth for the assumed size, verified fees and funding, and preferably actual execution records. Read-only market access leaves those items unverified.

The [calculation tables](../../outputs/strengthening/tables), [source hashes](../../data/metadata/strengthening/manifest.json) and [forecast ledger](../../research/strengthening/forecast_ledger.jsonl) provide the audit trail. Raw broker exports, quote details and trade-level marks stay in the private local cache. See [the contribution record](../../CONTRIBUTIONS.md).
"""
    )
    (DESTINATION / "research_addendum.md").write_text(text)


if __name__ == "__main__":
    render()
