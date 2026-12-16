"""Reproducible technical documentation and evidence-linked acceptance matrix."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


def supporting_documents(root: Path, summary: dict) -> None:
    destination = root / "reports/completion"

    def table(name):
        return pd.read_csv(root / "outputs/completion/tables" / (name + ".csv"))

    technical = """# Quantitative technical documentation

Version 2. Personal UK research; cutoff 24 November 2026. Internal computational validation only. Code and source hashes, not the document date, define a reproducible experiment.

## Units and data dictionary

`series` identifies a verified ONS CDID. `period` is a calendar month or quarter; `period_end` is its end date. `value` retains source units. Inflation, GDP growth, unemployment and earnings growth are percentage units; GDP is QoQ seasonally adjusted, inflation is YoY not seasonally adjusted, and regular pay is whole-economy three-month annual growth. The unemployment label is the source observation period for a rolling estimate, not a monthly employment count. `publication_timestamp` is the source release field; `available_at` is the conservative usable time; `vintage` is the source snapshot, `retrieved_at` is actual retrieval time. None is interchangeable. URL, source, licence, transformation, revision and quality fields accompany the observations.

The SQL observation table has one row per snapshot/period and nanosecond UTC ordering columns. A window query ranks eligible vintages separately for each series/period. Readonly SQL results reconcile against pandas `as_of`. GDP real-time workbook columns retain their source labels and conservative next-month availability; four conflicting/mistyped columns/months are quarantined. Current price/GDP levels are retrospective causal outcomes, not historical predictor substitutes. Download counts and revision rows are not independent observations.

## Forecast specification

The original unchanged, expanding-mean and AR(1) CPI/GDP archive experiment is immutable. The expanded laboratory covers headline/core/services CPI, regular-pay growth, GDP growth and unemployment. Monthly origins use information eligible at month end; the current origin uses the configured cutoff. Calendar target horizons are 0/1/3/6/12 months for monthly data and 0/3/6/12 for quarterly GDP; horizon zero means an unobserved current-period nowcast. No monthly GDP number is invented. Actual lead from the last observation is also recorded.

Both origin and publication must precede 1 January 2023 for development. Crossing cases are marked boundary_embargo and excluded from scoring. Secondary origins start in 2023. Each training feature vector is materialised from its historical as-of snapshot. Labels are the earliest collected eligible archive estimates, not guaranteed first releases, and must be available by fitting time. Direct-horizon models start after 36 eligible training examples. Feature histories require 24 consecutive observations. Seasonal naive selects the latest observed same-season value; moving average uses three observations. AR(1) is intercept OLS recursively forecast; ARIMA(0,1,0) with drift has forecast last plus horizon times mean difference. No SARIMA search is implied.

Ridge AR uses 12 own lags with fixed penalty .1 on average squared loss. Elastic Net uses .1 total penalty and equal L1/L2 mixing, coordinate descent, at most 100 iterations and 1e-7 convergence tolerance. Bridge regression uses four own lags and the six latest eligible macro values with their age in months. This handles ragged releases by explicitly carrying source values and ages; it is a simple bridge, not a fitted MIDAS lag polynomial. The factor bridge projects the same training-standardised matrix onto its first two singular vectors, then applies ridge. It is a static principal-component bridge, not a full dynamic-factor likelihood. The local-level Kalman filter fixes Q/R=.25 and initial P/R=100; no estimated stochastic-volatility model is claimed. Scaling, principal components and coefficients use training data only. Fixed choices are exploratory, not tuned against 2023+ outcomes.

Current macro candidates are selected separately by target/horizon using pre-2023 MAE only. All candidates remain in later-period comparisons. Report MAE, RMSE, forecast-minus-actual bias, direction accuracy and seasonal MASE using the origin's known seasonal-difference scale. Paired absolute-loss comparisons use Bartlett HAC with lag at least the calendar horizon and report a normal approximation only with n>=30. These are exploratory, unadjusted multiple comparisons. Multiple monthly origins may forecast the same quarterly GDP target; unique target counts prevent treating each origin as an independent quarter. Selection is not independent replication.

Prediction bands use at most 36 earlier realised errors whose targets were available at the origin; at least 24 are required. For nominal coverage c, q is sorted absolute error at rank ceil((n+1)c), and the band is forecast +/- q. If the rank exceeds n the band is infinite. Early forecasts without enough eligible errors have no calibrated band and must not be interpreted as interval forecasts. Coverage, width and mean endpoint quantile loss are reported by target/model/horizon. Exchangeability is not assured. Pandemic GDP bands demonstrate why coverage without sharpness can be uninformative. CRPS is not reported for an unspecified full predictive distribution.

## Committee probabilities and path construction

Ridge multinomial likelihood models cut/hold/hike. Training-only centring/scaling, explicit absent-class regularisation and fixed shrinkage preserve valid probabilities. Original inputs are prior Bank Rate, inflation gap, GDP growth and CPI momentum. Expanded inputs add services/core, wages and unemployment. Timely-GDP variants use the latest known observation period across PN2 and the real-time workbook. Regimes are known-date rules, not smoothed latent states. The code/config define the exact penalty and class priors. Empirical frequencies, 90% hold and 50:50 mixtures remain benchmarks. Brier=sum over classes of (p-onehot)^2; log loss=-log(p of realised class). Reliability uses five bins and Wilson intervals. Paired uncertainty resamples five-decision circular blocks; its finite-sample limitations remain.

The selected current challenger minimises pre-2023 log loss only. Sixty five-decision-block parameter fits each produce 100 policy draws at confirmed official meeting dates. Macro features and the historical move-size pool stay fixed. Integrating the resulting step functions over identical quarter-year intervals yields descriptive averages; these are converted using a daily-compounding continuous proxy. OIS interval forward f(a,b)=(z(b)b-z(a)a)/(b-a) and discount D(t)=exp(-z(t)t). Source-date 17:00 UTC is an approximation, not a documented intraday executable quote. Basis and premium sensitivities are assumptions. Path bands are not calibrated complete physical coverage.

## Normative loss exercise

The Taylor sensitivity rule is i*=r*+pi+.5(pi-2)+.5*x. Neither r* nor x is observed. An additional calibrated reduced-form scenario model uses x_next=.7*x-.2*(lagged_i-pi-r*)+demand_shock and pi_next=2+.7*(pi-2)+.15*x+supply_shock. Shocks decay geometrically. It is backward-looking, not a solved forward-looking New Keynesian equilibrium or identified causal model.

For 12 quarters, minimise sum .99^k*((pi_next-2)^2+lambda*x_next^2+gamma*(i-i_previous)^2) with 0<=i<=15. L-BFGS-B solves the bounded smooth objective. All scenarios retain unchanged, conventional Taylor and smoothed-Taylor comparators under identical assumptions. The grid varies neutral real rate 0/1/2, three output/smoothing weight pairs, lag 0/1/2 quarters, persistence .5/.85 and base/supply/downturn/financial-stress shocks. These calibrated financial-stress shocks are not measured stress indices. Finite-horizon policy, terminal effects and bound dependence limit interpretation. A conditional numerical minimum is not a uniquely appropriate statutory recommendation.

## Communications

Four verified 2026 official policy-summary pages form a small timestamped corpus. Main/article text excludes navigation/scripts. Transparent whole-word phrase counts cover inflation, growth, labour, tightening/easing, stability and uncertainty; both raw and per-1,000-word counts plus review excerpts are saved. Conservative availability is one day after publication. Counts do not resolve negation, quotations or speaker attribution. No human-labelled sentiment validation, complete historical speech/vote corpus or incremental forecasting evidence is claimed. These post-decision pages are not fed into the same decision's forecast.

## Identification and inference

The paired UKMPD Target/FTSE event vector is demeaned and whitened. A deterministic 4,096-angle grid retains rotations with monetary (rate positive, equity negative) and information (both positive) loadings, with 21 representatives spanning the admissible set. Contributions sum back to the observed target surprise. Two-shock sufficiency, signs, exclusion and uncontaminated windows are maintained assumptions.

Fully covered quarterly shocks instrument quarterly mean Bank Rate changes in cumulative log GDP/CPI local projections, with lagged macro/rate and contemporaneous information controls. HAC lag is horizon+1. First-stage robust t squared diagnoses relevance; F=10 is a heuristic. Just-identified 2SLS is instrument-outcome covariance divided by instrument-policy covariance after controls. Anderson-Rubin tests invert the robust instrument coefficient in outcome-beta*policy; the -20..20 grid step .05 retains disjoint sets and flags boundary truncation. Weak results remain. Direct structural surprise LP/HAC and rotation ranges are separate conditional sensitivities; ordinary bands condition on estimated shocks and omit generated-instrument uncertainty. Lead tests cannot establish exclusion.

## Instrument valuation and returns

QuantLib independently checks DMO yield/accrual/dirty-price calculations, T+1, actual/actual semiannual coupons and the inclusive DMO record date. One-year source seasoning avoids unverified first stubs; excluded names and residual mismatches remain audited. Per-100-pound quantities are q_i=direction*risk_weight_i*100GBP_per_bp/source_DV01_i, proportionally scaled to at most 2x lagged gross capital. The original 2s5s uses weights (1,-1); 2s10s (1,-1), butterfly (.5,-1,.5), front-end (1,0). Tenors are nearest available conventional issues, with actual maturities reported. Quantities/membership use lagged source data; missing future marks fail instead of survivor replacement.

P&L=q*(exit_dirty-entry_dirty)+earned_paid_coupons+earned_receivables+cash_interest-funding-borrow-spreads. Initial cash=-q*entry_dirty; paid coupons accumulate to exit. Ex-dividend sales may retain receivables; purchases already ex-dividend do not earn the next coupon. Funding/borrow are assumed 50bp, cash uses fixed entry Bank Rate, and halfspreads .5/1/2/5bp multiply entry+exit absolute DV01. Returns are monthly excess P&L/fixed £1m capital. Sharpe uses sqrt(12)*mean/stdev, not compounded NAV. Benchmark 2-leg risk is £100/bp each; butterfly total long and short DV01 are each £100/bp. Front-end duration is directional and is not a duration-neutral comparator. Both directions are reported. Break-even spread holds every other assumption fixed and can be negative. No rank by retrospective profitability is a trading signal.

Numerical DV01=[P(y-1bp)-P(y+1bp)]/2; convexity is the central second difference. Full revaluation under parallel/twist shocks is compared with first/second-order approximations in the risk outputs. A neutral sizing-date parallel DV01 does not remove entry drift, curvature, basis, borrow, liquidity or collateral risk. Source mids/fitted curves and assumed costs cannot certify executable returns or capacity.

## Reproduction and troubleshooting

Run make setup once. Use make restore ARCHIVE="/path/to/original-project" to verify and import the registered sources, including the private broker capture. Public-only ingest and extra-data use exact SHA-256 checks and preserve the original manifests. Changed public files require the archived bytes. Run make research, make holdout, make study, make publish, make test and make lint. Publication requires a LibreOffice executable (POLICY_GAP_SOFFICE or soffice on PATH; the bundled macOS runtime is supported). Original frozen files must never be edited to make a check pass. New sources/configs belong to the separate completion study. Run make verify-release to check frozen/source hashes, workbook reconciliation, evidence invariants and deterministic repeated tables. The study takes longer than UI tests because it refits every chronological origin.

HTTP 429: stop network requests, preserve caches and resume later; do not loop or evade rate limits. Missing raw source: run the ingest target, inspect metadata download_errors.json, and retain the source URL/error. GDP header conflict: quarantine it rather than guessing. QuantLib mismatch: inspect schedule/seasoning/record date and keep the row. A weak first stage is an economic limitation, not a solver error to suppress. A missing executable market dataset cannot be fixed with inferred bid/ask fills. Repeated ledger generation is deduplicated by experiment fingerprints, never backdated.
"""
    (destination / "technical_documentation.md").write_text(technical)

    cards = [
        "# Model cards — version 2\n\nAll cards: personal educational use; internal computational review. 2023+ comparisons are secondary after v1 scores were seen. No independent reviewer approval or live-trading authorisation is implied. All models fail closed on invalid sources or probability/accounting invariants.\n"
    ]
    specifications = {
        "unchanged": "Last eligible observation; no estimated parameters.",
        "historical_mean": "Expanding mean of known contiguous history.",
        "seasonal_naive": "Last known same calendar season, recursively for longer leads.",
        "moving_average_3": "Mean of last three known observations.",
        "ar1": "OLS intercept and one lag; recursively forecast without full-sample scaling.",
        "arima_0_1_0_drift": "ARIMA(0,1,0) with estimated mean first difference; no seasonal search.",
        "ridge_ar12": "12 own lags, training-only z scores, fixed mean-loss ridge .1.",
        "elastic_net_ar12": "12 own lags, penalty .1, L1 ratio .5, coordinate descent <=100 iterations.",
        "ridge_bridge": "Four own lags plus six source values/ages; fixed ridge .1.",
        "factor_bridge": "Training-standardised bridge matrix, two static principal components, ridge .1.",
        "local_level_kalman": "Local-level filter; Q/R=.25, initial P/R=100, parameters calibrated.",
    }
    scores = table("macro_lab_scores")
    forecasts = table("macro_lab_forecasts")
    for model, spec in specifications.items():
        f = forecasts[forecasts.model == model]
        result = scores[
            (scores.model == model)
            & (scores.horizon_months == 0)
            & (scores["sample"] == "secondary_2023_plus")
        ]
        cards.append(
            f"## Macro: {model}\n\nPurpose/targets: nowcast/forecast headline, core and services inflation, regular pay, GDP and unemployment. Inputs and estimator: {spec} Training: expanding eligible origin vectors, minimum 36 published labels. Origins {f.origin.min()[:10]}–{f.origin.max()[:10]}; development before 2023, secondary later evaluation. Current candidate selection: pre-2023 MAE by target/horizon. Benchmark: unchanged on matched origins.\n\n"
            + result[["series", "n", "unique_target_periods", "mae", "rmse"]].to_csv(
                index=False
            )
            + "\nUncertainty: prequential 24–36 eligible residuals, 80/95% bands; missing early calibration is explicit. Failure/limits: source archives are not authenticated first releases; small samples, repeated target periods, revision/staleness, changing inflation regimes and pandemic tails; no nominal-coverage guarantee. Approved use: compare conditional research forecasts, not assert exceptional skill.\n"
        )
    policy = table("expanded_scores")
    for model in policy.model.unique():
        s = policy[policy.model == model]
        cards.append(
            f"## MPC: {model}\n\nVersion 2 cut/hold/hike probability model. Target: actual next decision class. Inputs/estimator and exact fixed penalties: macro_completion.py plus technical documentation; empirical/hold variants deliberately omit macro fitting. Expanding training on earlier decisions, development before 2023, later secondary sample. Current challenger selected from development log loss only. Benchmark: empirical and hold90 on common dates.\n\n"
            + s[["sample", "n", "brier", "log_loss"]].to_csv(index=False)
            + "\nUncertainty/review: paired five-decision block bootstrap and sparse-bin Wilson intervals, internal only. Failure: scarce cuts/hikes, stale GDP family, structural breaks, unmodelled communication/financial conditions, fixed future macro assumptions. Probabilities are conditional model estimates, not market-implied odds or recommendations.\n"
        )
    extra = [
        (
            "Rule-based regimes",
            "Known-date inflation>3% and GDP<0 labels; not smoothed latent states. Target: conditional state classification. No fitted transition truth; transition counts and regression ablation show limited sample. Failure: thresholds and publication staleness.",
        ),
        (
            "Official-calendar MPC paths",
            "Descriptive future Bank Rate conditional on the development-selected model. 60 block-resampled parameter fits x100 policy draws; confirmed meetings only, macro fixed. Benchmark: common-interval OIS, normative scenarios. No independent physical coverage calibration; missing future calendar or probabilities fails. Risk: move-size and macro uncertainty omitted.",
        ),
        (
            "Normative rule and loss minimisation",
            f"Calibrated percentage-unit scenario model, 12-quarter loss, bounds0–15, {summary['illustrative_policy_loss_cases']} assumption cases. Targets: illustrative conditional paths, not observed statutory optimum. Inputs: cutoff CPI/Bank Rate and assumed gap/neutral/weights/lags/persistence. Compare unchanged/Taylor/smoothed rules. No estimated transmission or identified welfare weights. Numerical objective comparisons are internal validation; parameter uncertainty dominates.",
        ),
        (
            "Communications dictionary",
            "Four actual 2026 summary pages; whole-word dictionary counts and review excerpts. No trained sentiment labels, causal or incremental forecast result. Availability delayed beyond publication; same-decision prediction forbidden. Failure: negation, context, source layout and tiny corpus. Manual economic-label validation remains unavailable.",
        ),
        (
            "Sign-restricted shocks and local projections",
            f"304 paired MPC events, covariance whitening, 4,096 angles and 21 representative rotations. Target: monetary/information rate contributions and conditional GDP/CPI responses. Retrospective outcomes, lagged controls and h+1 HAC. Primary Bank Rate IV weak in {100 * summary['iv_weak_fraction']:.0f}% of cases; AR grid boundary flagged. Benchmark: raw/opposite-sign shocks and lead diagnostics. All economic exclusion/two-shock assumptions remain; generated-shock uncertainty is not fully covered. No precise causal policy certification.",
        ),
        (
            "SONIA OIS interval analytics",
            "Zero rates and exp(-zt) discounting; annual continuous interval forwards. Fitted latest-vintage curve, not executable quote archive. Daily-compounding conversion and 17:00 UTC source-date approximation. Tests: analytic discount-forward identity. Basis/premia sensitivities are not estimated physical expectations.",
        ),
        (
            "Named-gilt price and cashflow engine",
            f"DMO named regular conventional bonds2015–17, seasoning2014. QuantLib actual/actual semiannual/T+1 with inclusive record date. {summary['seasoned_validation_quotes']} seasoned quote checks; {100 * summary['seasoned_price_match_within_1p']:.2f}% within£.01. First stubs/mismatches retained. Target: price, accrual, coupon rights, DV01, convexity, fixed-capital accounting. Independent numerical oracle is not independent research endorsement. No executable-fill validation.",
        ),
        (
            "Reference-mark RV benchmarks",
            "Original2s5s, declared2s10s/butterfly/front-end, both directions/all costs. Lagged universe and sizing, delayed entry,30 months, fixed£1m capital. Inputs: revised reference dirty marks, coupon entitlement, entry Bank Rate proxy, assumed funding/borrow/spreads. Benchmarks: cash/opposite direction; front-end is directional, not equal-neutral risk. No training or alpha claim for insufficient macro overlap. Failure: unavailable future marks, invented repo/borrow, missing collateral/capacity. Gross/net and adverse outcomes remain.",
        ),
    ]
    cards += ["## " + name + "\n\n" + body + "\n" for name, body in extra]
    (destination / "model_cards.md").write_text("\n".join(cards))

    package = [
        (
            "Research code repository",
            "MET",
            "src/policy_gap; tests; pinned completion dependencies",
        ),
        (
            "Reproducible data pipeline",
            "MET_WITH_SOURCE_ACCESS_LIMITS",
            "completion_data; immutable URL/hash caches; download audit",
        ),
        (
            "Data source manifest",
            "MET",
            "545 payloads across original/completion manifests",
        ),
        (
            "Documented datasets",
            "MET_WITH_LICENCE_LIMITS",
            "SQLite, CSV calculation tables, technical dictionary; raw data private",
        ),
        (
            "Macroeconomic forecasting",
            "MET_WITH_LIMITED_SKILL",
            "six targets,11 models, chronological horizons, scores and uncertainty",
        ),
        (
            "Economic regimes",
            "MET_ILLUSTRATIVE",
            "known-date rules and transition/model ablations",
        ),
        (
            "Transmission research",
            "MET_WITH_WEAK_IDENTIFICATION",
            "sign restrictions, structural LP, IV/HAC, AR sets and placebos",
        ),
        (
            "Normative policy",
            "MET_ILLUSTRATIVE",
            "Taylor sensitivity and calibrated loss minimisation; no unique optimum",
        ),
        (
            "Behavioural policy",
            "MET",
            "90 decisions,35 development/31 secondary matched targets; calibration",
        ),
        (
            "Market expectations",
            "MET_WITH_REFERENCE_GRADE",
            "official-calendar common-interval OIS gaps, basis/premium cases",
        ),
        (
            "Yield-curve analytics",
            "MET_WITH_FITTED_CURVE_LIMITS",
            "discount/forward/slope/cashflow/DV01/convexity; no new curve-model superiority",
        ),
        (
            "Monetary surprise analysis",
            "MET_CONDITIONAL",
            "304 paired events,21 sign-restriction representatives",
        ),
        (
            "Policy-gap signals",
            "MET_NO_TRADE_RESULT",
            "explicit three gaps and threshold screen; not validated alpha",
        ),
        (
            "RV backtesting",
            "MET_REFERENCE_MARKS_ONLY",
            "2s5s/2s10s/butterfly/front-end, both directions, costs; executable holdout unavailable",
        ),
        (
            "Portfolio and risk",
            "MET_ILLUSTRATIVE",
            "fixed capital, exposures, cash/coupon attribution, limits and full repricing",
        ),
        (
            "Functional dashboard",
            "MET_SUBJECT_TO_RELEASE_CHECKS",
            "ten workspaces, selectors, SQL as-of, published outputs",
        ),
        (
            "Flagship PDF paper",
            "MET_SUBJECT_TO_RENDER_CHECKS",
            "research_paper.pdf, code-generated figures/tables and references",
        ),
        (
            "Executive memorandum",
            "MET",
            "executive_memorandum.md/pdf; no-trade thesis and invalidation",
        ),
        (
            "Monetary-policy memorandum",
            "MET",
            "monetary_policy_memorandum.md/pdf; current conditions, alternatives and limits",
        ),
        (
            "Research presentation",
            "MET_SUBJECT_TO_RENDER_CHECKS",
            "15-slide research_briefing.pptx/pdf with actual figures",
        ),
        (
            "Performance/risk workbook",
            "MET_SUBJECT_TO_RECALCULATION",
            "research_workbook.xlsx; source-table/formula reconciliation",
        ),
        (
            "Technical documentation",
            "MET",
            "technical_documentation.md; specifications, dictionary, reproduction, troubleshooting",
        ),
        (
            "Model cards",
            "MET",
            "model_cards.md; each material model and evidence grade",
        ),
        (
            "Forecast ledger",
            "MET_PROSPECTIVE_FROM_GENERATION",
            "actual timestamp, source/config/code fingerprints and probabilities/nowcasts",
        ),
        (
            "Validation report",
            "MET_INTERNAL",
            "release_validation.json plus validation_record.md; independent review not claimed",
        ),
        (
            "Red-team review",
            "MET_INTERNAL",
            "red_team_review.md; assumption/source/chronology/accounting challenges",
        ),
        (
            "Automated tests",
            "MET_SUBJECT_TO_RELEASE_RUN",
            "pytest, Ruff, source/freeze and numerical invariants",
        ),
        (
            "Reproduction instructions",
            "MET",
            "README, technical documentation, Makefile",
        ),
        (
            "Learning guide",
            "MET",
            "learning_guide.md/pdf; equations, worked examples and defence questions",
        ),
        (
            "Contributions and limitations",
            "MET",
            "CONTRIBUTIONS.md and KNOWN_LIMITATIONS.md; owner-directed personal research",
        ),
    ]
    acceptance = pd.DataFrame(
        [
            {
                "mandate_package_item": i,
                "deliverable": name,
                "status": status,
                "evidence": evidence,
            }
            for i, (name, status, evidence) in enumerate(package, 1)
        ]
    )
    acceptance.to_csv(destination / "acceptance_matrix.csv", index=False)
    (destination / "acceptance_matrix.md").write_text(
        "# Evidence-linked acceptance matrix\n\nThis records the 30 final-package items in master-mandate section87. MET means the stated educational deliverable, with its explicit grade. It does not certify institutional execution, economic causality or exceptional skill. Release-run/render qualifiers are resolved in validation_record.md; evidence limitations remain.\n\n"
        + "| Item | Deliverable | Status | Evidence |\n|---|---|---|---|\n"
        + "\n".join(
            f"| {r.mandate_package_item} | {r.deliverable} | {r.status} | {r.evidence} |"
            for r in acceptance.itertuples()
        )
        + "\n\nOptional/scoped exclusions: a larger DSGE/TANK/deep-learning model is not justified; international extensions are optional. A complete historical speech/voting corpus, separately estimated output gap/neutral rate, granular credit/fiscal/energy composites, full dynamic-factor/MIDAS/seasonal-ARIMA searches, estimated term-premium decomposition, authenticated first-release capture, historical executable quotes/borrow/repo, collateral/liquidity/capacity certification and independent human validation are not claimed. The supplied UK core and transparent alternatives answer the tested question; these exclusions prevent unrestricted institutional acceptance. Adding methods or assuming fills solely to claim completion would violate the mandate.\n"
    )
    redteam = """# Internal sceptical model review

Review type: implementation and research-design challenge by the same assistant workflow. This is not an independent human review, legal/source-licence certification or investment approval.

| Challenge | Finding and disposition |
|---|---|
| 2023+ was already seen | New models remain secondary; v1 frozen hashes preserved. No fresh-holdout claim. |
| More rows look like more information | Vintage/forecast-origin/unique-target counts separated. Quarterly targets repeated across monthly origins are not independent quarters. |
| GDP source-family mismatch | Timely-GDP variants and PN2-only ablations retained; mistyped/conflicting workbook columns quarantined. |
| Historical wages mislabeled | Wrong sector/level CDIDs rejected; explicit known title aliases require KAI9 identity. |
| Strong models chosen after outcomes | Current selections use only pre-2023 development loss; all later candidates/failures stay visible. Later inference remains exploratory. |
| Training labels not known | Feature snapshots and training-label publication times are separately checked. Current-vintage outcomes never replace historical predictors. |
| Good coverage hides poor bands | Interval width and quantile loss shown; pandemic GDP bands remain wide. Early calibration missingness is explicit. |
| Dictionary counts imply sentiment | Four-document corpus grade; transparent terms/excerpts, no human validation or decision-prediction claim. |
| Normative model implies truth | Calibrations, lag/neutral/weight/shock grid and alternative rules are explicit; reduced form is not a solved NK model or identified welfare optimum. |
| Sign restrictions prove causal validity | Two-shock/exclusion/window assumptions retained; rotation range separate from confidence interval. |
| Weak first stage hidden by structural LP | Primary IV/robust F and AR sets remain; structural LP separately assumption-conditional with generated-shock limit. |
| Ex-dividend accounting gains a coupon | DMO inclusive record date checked at boundary and with independent numerical oracle; coupon receivables separated from payment. |
| Future survivors selected | Universe and DV01 quantities fixed using lagged source date. Missing future mark fails; no replacement. |
| Duration-neutral means riskless | Actual entry drift/key-rate/convexity/twist losses reported; front-end strategy marked directional. |
| Gross profits called alpha | All directions and cost cases retained; fixed-capital return denominator explicit. Negative original benchmarks remain. |
| Reference mid treated as fill | Grade prohibits executable performance; DMO published source warns its prices were not traded/executable prices. |
| A spreadsheet cache called validation | LibreOffice independently recalculates formulas; every table reconciles with source CSV. |
| Generated reports prove independent review | Software/internal review and unsupported institutional claims separated; accurate contribution record retained. |

Research judgement: the public data support an auditable educational study and a no-trade conclusion. They do not establish robust exceptional forecasting, precisely identified policy effects, executable alpha, borrow availability or institutional capacity. Genuine next evidence would be a licensed contemporaneous instrument bid/ask/financing/borrow archive with documented tradability, an independent econometric/model reviewer and prospective outcomes recorded after the ledger generation date. A bigger SQL server is not a substitute.
"""
    (destination / "red_team_review.md").write_text(redteam)
    (destination / "documentation_index.json").write_text(
        json.dumps(
            {
                "technical_documentation": "technical_documentation.md",
                "model_cards": "model_cards.md",
                "acceptance_matrix": "acceptance_matrix.csv",
                "red_team_review": "red_team_review.md",
            },
            indent=2,
        )
    )
