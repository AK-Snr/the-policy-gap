"""Industrial workstation views for the computed public-data completion study."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from policy_gap.completion_publish import INDICATORS, MODEL_NAMES


def render(page: str, root: Path, chart, note) -> bool:
    base = root / "outputs/completion"
    summary_path = base / "study_summary.json"
    if not summary_path.exists():
        return False
    summary = json.loads(summary_path.read_text())

    def table(name):
        return pd.read_csv(base / "tables" / f"{name}.csv")

    def old(name):
        return pd.read_csv(root / "outputs/tables" / f"{name}.csv")

    def grid(frame):
        columns = {}
        for name in frame.columns:
            label = name.replace("_", " ")
            if pd.api.types.is_float_dtype(frame[name]):
                columns[name] = st.column_config.NumberColumn(label, format="%.4f")
            elif pd.api.types.is_integer_dtype(frame[name]):
                columns[name] = st.column_config.NumberColumn(label, format="%d")
            else:
                columns[name] = st.column_config.Column(label)
        st.dataframe(frame, hide_index=True, width="stretch", column_config=columns)

    def path_chart(f):
        f = f.copy()
        f["interval"] = (
            (12 * f.start_year).astype(int).astype(str)
            + "–"
            + (12 * f.end_year).astype(int).astype(str)
            + " months"
        )
        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=f.interval,
                y=f.descriptive_upper95,
                line={"width": 0},
                showlegend=False,
                hoverinfo="skip",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=f.interval,
                y=f.descriptive_lower95,
                fill="tonexty",
                fillcolor="rgba(54,93,123,.13)",
                line={"width": 0},
                name="Conditional 95% band",
            )
        )
        for field, label, colour in [
            ("descriptive_pct_cc", "Descriptive", "#365d7b"),
            ("normative_pct_cc", "Normative scenario median", "#7c7560"),
            ("market_pct_cc", "SONIA OIS", "#934f46"),
        ]:
            fig.add_trace(
                go.Scatter(
                    x=f.interval,
                    y=f[field],
                    name=label,
                    mode="lines+markers",
                    line={"color": colour},
                )
            )
        fig.update_yaxes(title="Annual continuous rate (%)")
        chart(fig, 370)

    if page == "Overview":
        st.header("Research overview")
        current = table("macro_current").set_index("series")
        columns = st.columns(4)
        for col, key in zip(columns, ["cpi", "core", "services", "gdp"]):
            r = current.loc[key]
            col.metric(
                INDICATORS[key],
                f"{r.value:.1f}%",
                help=f"Observation {r.period}; published {r.publication_timestamp}",
            )
        note(
            "Study decision: no trade supported by current evidence. Policy forecast point-score gains do not establish net executable alpha. Weak identification and market-price grades are shown with the results."
        )
        left, right = st.columns([1.6, 1])
        with left:
            st.markdown("**Calendar-aligned policy intervals**")
            f = table("calendar_three_paths")
            path_chart(f[f.basis_bp == 0])
            st.caption(
                "Official confirmed meetings; policy and parameter variation. Macro features are held fixed. Normative assumptions are not optimal-policy estimates."
            )
        with right:
            st.markdown(
                "**Next confirmed MPC decision: "
                + summary["projection"]["next_confirmed_meeting"]
                + "**"
            )
            p = table("current_expanded_probabilities")
            grid(
                p[["class", "probability"]].assign(
                    probability=p.probability.map(lambda x: f"{x:.1%}")
                )
            )
            st.caption(
                "Conditional model probabilities. Current challenger selected using pre-2023 development only; the later sample is secondary validation."
            )
            st.markdown("**Information set**")
            grid(
                current.loc[
                    ["unemployment", "regular_pay", "total_pay"],
                    ["period", "value", "unit"],
                ].reset_index()
            )
            st.caption(
                f"{summary['expanded_decisions']} macro-complete MPC decisions; latest verified decision {summary['latest_decision'][:10]}."
            )
            pdf = root / "reports/completion/research_paper.pdf"
            if pdf.exists():
                st.download_button(
                    "Download research paper",
                    pdf.read_bytes(),
                    "The-Policy-Gap.pdf",
                    "application/pdf",
                )
    elif page == "Macro intelligence":
        st.header("Macroeconomic information sets")
        from policy_gap.completion_run import database_asof

        database = root / "data/processed/completion/research.sqlite"
        if not database.is_file():
            st.info(
                "Showing the saved cutoff snapshot. Restore the source archive and run make research and make study for historical vintages."
            )
            grid(table("macro_current"))
            return True
        cutoff = pd.Timestamp(summary["as_of"])
        day = st.date_input(
            "Information date",
            value=cutoff.date(),
            min_value=pd.Timestamp("2015-01-01").date(),
            max_value=cutoff.date(),
        )
        f = database_asof(
            database,
            pd.Timestamp(day, tz="UTC").isoformat(),
        )
        if f.empty:
            st.info(
                "No eligible source snapshot at this date. Missing series are not treated as zero."
            )
            return True
        keys = sorted(f.series.unique())
        series = st.selectbox(
            "Indicator", keys, format_func=lambda x: INDICATORS.get(x, x)
        )
        g = f[f.series == series].sort_values("period")
        chart(
            px.line(
                g,
                x="period",
                y="value",
                labels={
                    "period": "Observation period",
                    "value": INDICATORS.get(series, series),
                },
            ),
            390,
        )
        grid(
            g[
                ["period", "value", "unit", "publication_timestamp", "available_at"]
            ].tail(24)
        )
        st.caption(
            "The database selects the latest eligible vintage, rather than drawing the latest revised history at a past date. Current-only level series appear only when their stored snapshot was available."
        )
        with st.expander("Source coverage and GDP vintage audit"):
            grid(table("data_coverage"))
            grid(table("gdp_quarantined_vintages"))
            st.caption(
                "The official GDP workbook supplies 743 recognised vintage months. Quarantined labels are not repaired by guessing historical dates."
            )
    elif page == "Forecast laboratory":
        st.header("Forecast validation")
        policy, macro = st.tabs(["MPC probabilities", "Macro forecasts and intervals"])
        with policy:
            sample = st.selectbox(
                "Evaluation sample",
                [
                    "Development (before 2023)",
                    "Archived holdout (2023 onward)",
                    "Expanded study: before 2023",
                    "Expanded study: 2023 onward",
                ],
                index=3,
            )
            if sample.startswith("Development"):
                scores = old("mpc_scores")
                uncertainty = old("mpc_score_uncertainty")
            elif sample.startswith("Archived"):
                scores = old("mpc_holdout_metrics")
                uncertainty = old("mpc_holdout_uncertainty")
            else:
                group = (
                    "pre_2023_development"
                    if sample.endswith("before 2023")
                    else "secondary_2023_plus"
                )
                scores = table("expanded_scores")
                scores = scores[scores["sample"] == group]
                uncertainty = table("expanded_score_uncertainty")
                uncertainty = uncertainty[uncertainty["sample"] == group]
            grid(scores)
            st.caption(
                "Lower Brier/log loss is better. Expanded-study candidates use matched decision dates. Its 2023+ sample is secondary after v1 results were seen, not a fresh independent holdout."
            )
            st.markdown("**Paired block-bootstrap score differences**")
            grid(uncertainty.drop(columns="interpretation", errors="ignore"))
            r = table("expanded_reliability")
            model = st.selectbox(
                "Reliability model",
                sorted(r.model.unique()),
                format_func=lambda x: MODEL_NAMES.get(x, x),
            )
            group = st.selectbox(
                "Reliability period", ["secondary_2023_plus", "pre_2023_development"]
            )
            r = r[(r.model == model) & (r["sample"] == group)]
            fig = px.scatter(
                r,
                x="mean_predicted",
                y="observed",
                color="class",
                size="n",
                error_y=r.wilson_upper95 - r.observed,
                error_y_minus=r.observed - r.wilson_lower95,
                range_x=[0, 1],
                range_y=[0, 1],
                labels={
                    "mean_predicted": "Mean forecast probability",
                    "observed": "Observed frequency",
                },
            )
            fig.add_shape(
                type="line",
                x0=0,
                y0=0,
                x1=1,
                y1=1,
                line={"color": "#888", "dash": "dot"},
            )
            chart(fig)
            st.caption(
                "Five probability bins, with Wilson intervals. Sparse-bin frequencies do not certify calibration."
            )
        with macro:
            lab = table("macro_lab_scores")
            st.markdown("**Six-target forecast comparison**")
            series_name = st.selectbox(
                "Forecast target",
                sorted(lab.series.unique()),
                format_func=lambda x: INDICATORS[x],
            )
            horizons = sorted(lab[lab.series == series_name].horizon_months.unique())
            horizon = st.selectbox("Target horizon from origin (months)", horizons)
            lab_sample = st.selectbox(
                "Macro comparison period",
                ["secondary_2023_plus", "pre_2023_development"],
            )
            chosen_scores = lab[
                (lab.series == series_name)
                & (lab.horizon_months == horizon)
                & (lab["sample"] == lab_sample)
            ]
            grid(chosen_scores.drop(columns=["series", "horizon_months", "sample"]))
            st.caption(
                "All eleven candidates use matched origins. Horizon zero is an unpublished current-period nowcast. Repeated GDP targets are counted separately from forecast origins. Later comparisons are exploratory."
            )
            current_macro = table("macro_lab_current")
            st.markdown("**Current forecasts and residual bands**")
            grid(
                current_macro[
                    (current_macro.series == series_name)
                    & (current_macro.horizon_months == horizon)
                ][
                    [
                        "model",
                        "period",
                        "forecast",
                        "lower80",
                        "upper80",
                        "lower95",
                        "upper95",
                        "calibration_n",
                        "selected_from_development",
                    ]
                ]
            )
            st.caption(
                "Development requires both the forecast and its published outcome before 2023. Bands use earlier published errors; coverage is measured, not guaranteed."
            )
            with st.expander("Forecast uncertainty and paired loss tests"):
                coverage_lab = table("macro_lab_coverage")
                grid(
                    coverage_lab[
                        (coverage_lab.series == series_name)
                        & (coverage_lab.horizon_months == horizon)
                        & (coverage_lab["sample"] == lab_sample)
                    ]
                )
                comparisons = table("macro_lab_loss_comparisons")
                grid(
                    comparisons[
                        (comparisons.series == series_name)
                        & (comparisons.horizon_months == horizon)
                        & (comparisons["sample"] == lab_sample)
                    ]
                )
                st.caption(
                    "Normal HAC approximations are exploratory and unadjusted for multiple comparisons. Sparse tests are withheld."
                )
            st.markdown("**Original frozen macro experiment**")
            grid(
                old("macro_holdout_metrics").drop(
                    columns="classification", errors="ignore"
                )
            )
            coverage = table("interval_coverage")
            grid(coverage)
            note(
                "Coverage must be read with interval width. Pandemic errors leave some GDP bands extremely wide; high hit rates alone do not make them economically useful."
            )
            f = table("macro_prediction_intervals")
            series = st.selectbox("Interval series", sorted(f.series.unique()))
            model = st.selectbox("Macro model", ["unchanged", "mean", "ar1"])
            g = f[
                (f.series == series) & (f.model == model) & (f.coverage_nominal == 0.95)
            ]
            fig = go.Figure()
            fig.add_trace(
                go.Scatter(x=g.period, y=g.upper, line={"width": 0}, showlegend=False)
            )
            fig.add_trace(
                go.Scatter(
                    x=g.period,
                    y=g.lower,
                    fill="tonexty",
                    fillcolor="rgba(54,93,123,.15)",
                    line={"width": 0},
                    name="95% residual band",
                )
            )
            fig.add_trace(
                go.Scatter(
                    x=g.period,
                    y=g.actual,
                    name="Earliest collected target",
                    mode="lines",
                )
            )
            fig.add_trace(
                go.Scatter(x=g.period, y=g.forecast, name="Forecast", mode="lines")
            )
            chart(fig, 400)
            st.caption(
                "Each interval uses only earlier errors whose targets were already available. Source-archive and month-resolution GDP exercises have different target/vintage definitions."
            )
    elif page == "Policy engine":
        st.header("Comparable policy paths and decision screen")
        basis = st.selectbox(
            "SONIA less Bank Rate basis scenario (bp)", [-10, 0, 10], index=1
        )
        f = table("calendar_three_paths")
        f = f[f.basis_bp == basis]
        path_chart(f)
        grid(
            f[
                [
                    "start_year",
                    "end_year",
                    "policy_gap_bp",
                    "market_gap_bp",
                    "normative_market_gap_bp",
                ]
            ]
        )
        note(
            "Confirmed meetings replace uniform spacing. Bands combine policy draws and selected parameter variation with fixed macro features; they are not full physical coverage guarantees. Normative ranges are assumptions, not confidence intervals."
        )
        premium = st.selectbox(
            "Risk-premium sensitivity allowance (bp)", [0, 25, 50, 100], index=2
        )
        d = table("decision_thresholds")
        grid(
            d[(d.basis_bp == basis) & (d.premium_sensitivity_bp == premium)].drop(
                columns=["basis_bp", "reason"]
            )
        )
        st.caption(
            "A gap outside a conditional band is only a research candidate. It does not establish a validated net-return forecast, executable price or risk-premium mispricing."
        )
        st.markdown("**Illustrative policy-loss sensitivity**")
        loss = table("normative_loss_sensitivity")
        scenario = st.selectbox(
            "Calibrated macro scenario", sorted(loss.scenario.unique())
        )
        neutral = st.selectbox(
            "Assumed neutral real rate (%)", [0.0, 1.0, 2.0], index=1
        )
        lag = st.selectbox("Transmission lag (quarters)", [0, 1, 2], index=1)
        persistence = st.selectbox("Assumed shock persistence", [0.5, 0.85])
        weights = st.selectbox(
            "Output / smoothing loss weights",
            ["0.25 / 0.1", "1.0 / 0.5", "2.0 / 2.0"],
            index=1,
        )
        lx, gamma = map(float, weights.split(" / "))
        subset = loss[
            (loss.scenario == scenario)
            & (loss.rstar == neutral)
            & (loss.transmission_lag_quarters == lag)
            & (loss.shock_persistence == persistence)
            & (loss.lambda_output == lx)
            & (loss.gamma_smoothing == gamma)
        ]
        grid(
            subset[
                [
                    "rule",
                    "first_rate_pct",
                    "rate_4q_pct",
                    "loss_12_quarters",
                    "loss_excess_over_conditional_minimum",
                ]
            ]
        )
        paths = table("normative_loss_paths")
        paths = paths[paths.scenario_id.isin(subset.scenario_id)]
        chart(
            px.line(
                paths,
                x="quarter",
                y="policy_rate_pct",
                color="rule",
                labels={"policy_rate_pct": "Conditional policy rate (%)"},
            )
        )
        st.caption(
            "A calibrated backward-looking scenario model, with a finite 12-quarter loss and assumed output gap. The numerical minimum is conditional on these assumptions and bounds; it is not an identified welfare optimum or a solved New Keynesian equilibrium."
        )
        with st.expander("Timestamped communication indicators"):
            grid(table("communication_indicators"))
            st.caption(
                "Four official 2026 summary pages; transparent dictionary counts, without manually validated sentiment. Post-decision text never predicts its own decision."
            )
    elif page == "Monetary surprises":
        st.header("Identification and monetary transmission")
        events, structural, instruments = st.tabs(
            ["Observed events", "Sign-restricted structural LP", "Weak-IV diagnostics"]
        )
        with events:
            f = table("identified_shocks")
            g = f[f.representative]
            chart(
                px.line(
                    g,
                    x="Datetime",
                    y=["monetary", "information"],
                    labels={"value": "Rate-surprise contribution (pp)"},
                )
            )
            grid(table("rotation_identification"))
            st.caption(
                "Rate/equity sign restrictions are maintained assumptions. The contributions reconstruct the observed rate surprise. All admissible orientations remain part of the sensitivity analysis."
            )
        with structural:
            outcome = st.selectbox(
                "Transmission outcome", ["real_gdp", "consumer_prices"]
            )
            f = table("iv_results")
            f = f[f.representative & (f.outcome == outcome)]
            r = table("rotation_sensitivity")
            r = r[r.outcome == outcome]
            fig = go.Figure()
            fig.add_trace(
                go.Scatter(
                    x=r.horizon_quarters,
                    y=r.rotation_effect_max,
                    line={"width": 0},
                    showlegend=False,
                )
            )
            fig.add_trace(
                go.Scatter(
                    x=r.horizon_quarters,
                    y=r.rotation_effect_min,
                    fill="tonexty",
                    fillcolor="rgba(145,128,91,.16)",
                    line={"width": 0},
                    name="Rotation range (not a CI)",
                )
            )
            fig.add_trace(
                go.Scatter(
                    x=f.horizon_quarters,
                    y=f.structural_lp_per_25bp,
                    mode="lines+markers",
                    name="Representative rotation",
                    error_y={
                        "type": "data",
                        "array": f.structural_lp_25bp_upper95
                        - f.structural_lp_per_25bp,
                        "arrayminus": f.structural_lp_per_25bp
                        - f.structural_lp_25bp_lower95,
                    },
                )
            )
            fig.update_xaxes(title="Horizon (quarters)")
            fig.update_yaxes(title="Percent response per 25bp rate surprise")
            chart(fig, 400)
            note(
                "Interpretation is conditional on exogeneity, exclusion and two-shock sign restrictions. HAC intervals condition on the estimated shock transformation; generated-shock and structural uncertainty are not fully covered."
            )
        with instruments:
            note(
                "The primary Bank Rate IV is weak. Effects are not pinned down precisely; a completed regression is not a causal certificate. F=10 is a heuristic, not proof of validity."
            )
            f = table("iv_results")
            f = f[f.representative]
            grid(
                f[
                    [
                        "outcome",
                        "horizon_quarters",
                        "first_stage_robust_f",
                        "weak_iv_flag",
                        "coefficient",
                        "lower95",
                        "upper95",
                        "ar95_segments",
                        "ar_grid_boundary_touched",
                    ]
                ]
            )
            st.caption(
                "Anderson–Rubin sets may be disjoint or touch the finite search grid. Boundary contact is not silently converted to a finite bound or proven infinity."
            )
            with st.expander("Lead-placebo diagnostics"):
                grid(table("iv_lead_placebos"))
    elif page == "Relative value":
        st.header("Fixed-income relative-value evidence")
        mode = st.selectbox(
            "Study",
            [
                "Daily SONIA futures",
                "MPC meeting sensitivity",
                "Named-gilt reference benchmarks",
                "Macro-gap fitted-curve prototype (v1)",
            ],
        )
        folder = root / "outputs/strengthening/tables"
        if mode == "Daily SONIA futures":
            if not (folder / "daily_metrics.csv").exists():
                st.info(
                    "Run make strengthen with the registered market archive to build this study."
                )
                return True
            metrics = pd.read_csv(folder / "daily_metrics.csv")
            curves = pd.read_csv(folder / "daily_curves.csv")
            left, right = st.columns(2)
            period = left.selectbox("Sample", ["evaluation", "development"])
            ticks = right.selectbox("Round-trip spread (ticks)", [1, 2, 4])
            data = metrics[metrics["sample"] == period].copy()
            fixed = metrics.loc[metrics.locked, "strategy"].item()
            selected = st.selectbox(
                "Strategy",
                data.strategy.tolist(),
                format_func=lambda x: x.replace("_", " ").title(),
            )
            row = data.set_index("strategy").loc[selected]
            data["scenario_gbp"] = data[
                {1: "net_gbp", 2: "double_gbp", 4: "four_ticks_gbp"}[ticks]
            ]
            cols = st.columns(3)
            cols[0].metric(
                "Net simulated P&L",
                f"£{data.set_index('strategy').loc[selected, 'scenario_gbp']:,.2f}",
            )
            cols[1].metric("Round trips", int(row.round_trips))
            cols[2].metric("Days exposed", f"{int(row.exposed)} / {int(row.sessions)}")
            note(
                f"Development selected {fixed.replace('_', ' ')}. The 2026 screen passed {int(metrics.passes_screen.sum())} strategies. Each simulation uses up to one contract, next-session marks and £2 round-trip fees."
            )
            view = curves[
                (curves["sample"] == period)
                & curves.strategy.isin([selected, "committee", "cash"])
            ].copy()
            view["pnl"] = (
                view.cumulative_gbp - (ticks - 1) * 6.25 * view.cumulative_sides
            )
            view["strategy"] = view.strategy.str.replace("_", " ").str.title()
            chart(
                px.line(
                    view,
                    x="date",
                    y="pnl",
                    color="strategy",
                    markers=True,
                    labels={
                        "date": "Last observed session of month",
                        "pnl": "Cumulative net P&L (£)",
                        "strategy": "Rule",
                    },
                )
            )
            st.caption(
                "All risk and uncertainty columns below use one tick. Adjusted p compares the rule with cash across the full candidate family. Historical settlement marks can differ from fills."
            )
            grid(
                data[
                    [
                        "strategy",
                        "scenario_gbp",
                        "drawdown_gbp",
                        "ex_best_month_gbp",
                        "lower95",
                        "upper95",
                        "adjusted_p",
                    ]
                ]
            )
            with st.expander("Selection history and information dates"):
                grid(pd.read_csv(folder / "daily_selection.csv"))
            return True
        if mode == "MPC meeting sensitivity":
            if not (folder / "event_influence.csv").exists():
                st.info("Run make strengthen to build meeting sensitivity.")
                return True
            events = pd.read_csv(folder / "event_influence.csv")
            ticks = st.selectbox("Round-trip spread (ticks)", [0, 1, 2, 4], index=1)
            grid(
                events[
                    (events.information_set == "signal_time_refit")
                    & (events.spread_ticks == ticks)
                ].drop(columns=["information_set", "spread_ticks"])
            )
            st.caption(
                "Each deletion omits one meeting. A sign change indicates sensitivity to a single event."
            )
            return True
        spread = st.selectbox(
            "Halfspread per leg, entry and exit (bp)", [0.5, 1.0, 2.0, 5.0], index=1
        )
        if mode.startswith("Named"):
            note(
                "Named-instrument reference mids, not executable quotes. Choices and quantities use lagged source membership/DV01. Monthly excess returns use fixed £1m committed capital; financing, borrow and spread charges are assumptions."
            )
            f = table("gilt_metrics")
            grid(f[f.halfspread_bp == spread])
            t = table("gilt_trades")
            t = t[t.halfspread_bp == spread].copy()
            t["cumulative_pnl"] = t.groupby("strategy").net_pnl_currency.cumsum()
            chart(
                px.line(
                    t,
                    x="exit_date",
                    y="cumulative_pnl",
                    color="strategy",
                    labels={
                        "cumulative_pnl": "Cumulative excess P&L (£)",
                        "exit_date": "Exit date",
                    },
                ),
                390,
            )
            st.caption(
                "The 2015–17 quote overlap does not provide a 24-macro-decision training history for the v1 signal. No instrument-level macro strategy history is invented. These unconditional benchmarks validate cashflow mechanics and cost sensitivity."
            )
            with st.expander("Instrument choices and cashflow audit"):
                grid(table("gilt_selection"))
                grid(t)
            st.markdown("**Declared 2s10s, butterfly and front-end benchmarks**")
            primary = table("primary_strategy_metrics")
            grid(primary[primary.halfspread_bp == spread])
            primary_trades = table("primary_strategy_trades")
            primary_trades = primary_trades[
                primary_trades.halfspread_bp == spread
            ].copy()
            primary_trades["benchmark"] = (
                primary_trades.strategy.str.replace("_", " ")
                + " / direction "
                + primary_trades.direction.astype(str)
            )
            primary_trades["cumulative_pnl"] = primary_trades.groupby(
                "benchmark"
            ).net_pnl_currency.cumsum()
            chart(
                px.line(
                    primary_trades,
                    x="exit_date",
                    y="cumulative_pnl",
                    color="benchmark",
                    labels={"cumulative_pnl": "Cumulative excess P&L (£)"},
                )
            )
            st.caption(
                "Both directions and all declared cost cases remain. Front-end duration carries directional rate risk; the curve and butterfly target parallel neutrality on the lagged sizing date. Retrospective benchmark ranking is not a policy signal."
            )
            with st.expander("Primary benchmark instruments and key-rate exposure"):
                grid(table("primary_strategy_selection"))
                grid(primary_trades)
        else:
            f = old("rv_metrics")
            grid(f[f.halfspread_bp == spread])
            t = old("rv_trades")
            t = t[t.halfspread_bp == spread].copy()
            t["cumulative_pnl"] = t.groupby("strategy").net_pnl.cumsum()
            chart(
                px.line(
                    t,
                    x="exit_date",
                    y="cumulative_pnl",
                    color="strategy",
                    labels={"cumulative_pnl": "Cumulative currency P&L (£)"},
                )
            )
            st.caption(
                "Hypothetical zero-coupon cashflows on genuine latest-vintage fitted curves, pre-2023 development only. No executable or capital-based return claim."
            )
    elif page == "Portfolio and risk":
        st.header("Portfolio accounting and risk")
        account, stress, calculator = st.tabs(
            [
                "Historical benchmark accounting",
                "Full-revaluation scenarios",
                "Coupon-date calculator",
            ]
        )
        with account:
            f = table("gilt_trades")
            f = f[(f.strategy == "long_short_curve") & (f.halfspread_bp == 1)]
            grid(
                f[
                    [
                        "entry_date",
                        "exit_date",
                        "mark_to_market",
                        "coupon_cash_value_at_exit",
                        "coupon_receivable_at_exit",
                        "cash_financing",
                        "funding_charge",
                        "borrow_charge",
                        "spread_cost",
                        "net_pnl_currency",
                    ]
                ]
            )
            chart(
                px.line(
                    f,
                    x="exit_date",
                    y=["entry_net_dv01", "exit_net_dv01"],
                    labels={"value": "Net parallel DV01 (£/bp)"},
                )
            )
            st.caption(
                "Neutrality is targeted at the lagged sizing date; realised entry/exit drift is shown. This is a historical reference book, not live holdings."
            )
        with stress:
            f = table("gilt_stress")
            chart(
                px.bar(
                    f,
                    x="scenario",
                    y="capital_fraction",
                    labels={"capital_fraction": "Full-revaluation P&L / fixed capital"},
                )
            )
            grid(f)
            st.caption(
                "Last historical reference entry, instantaneous yield scenarios. No probabilities are assigned. Neutral parallel DV01 leaves twist, convexity, basis and funding risks."
            )
        with calculator:
            from policy_gap.analytics import bond_risk, dv01_neutral

            y = st.number_input("Annual yield (%)", min_value=-99.0, value=4.0) / 100
            coupon = (
                st.number_input("Annual coupon (%)", min_value=0.0, value=4.0) / 100
            )
            a, b = bond_risk(y, coupon, 2), bond_risk(y, coupon, 10)
            grid(pd.DataFrame([{"tenor": "2 year", **a}, {"tenor": "10 year", **b}]))
            st.write(
                f"One 2-year unit hedges with {dv01_neutral(a['dv01'], b['dv01'], 1):.6f} 10-year units."
            )
            st.caption(
                "User scenarios on regular coupon dates, not market quotes or a full calendar-aware gilt valuation."
            )
    elif page == "Validation":
        st.header("Validation and acceptance record")
        p = root / "reports/completion/validation_record.md"
        if p.exists():
            st.markdown(p.read_text())
        else:
            note(
                "The analysis is computed; final release validation is in progress. No false completion status is inferred from rendered charts."
            )
            grid(
                pd.DataFrame(
                    [
                        {
                            "check": "Independent as-of SQL comparison",
                            "result": summary["sql_asof_matches_pandas"],
                        },
                        {
                            "check": "Seasoned price checks within one penny",
                            "result": f"{100 * summary['seasoned_price_match_within_1p']:.2f}%",
                        },
                        {
                            "check": "Primary IV weak fraction",
                            "result": f"{100 * summary['iv_weak_fraction']:.0f}%",
                        },
                    ]
                )
            )
        with st.expander("Quote audit and exceptions"):
            grid(table("gilt_quote_audit"))
            grid(table("gilt_price_validation").query("not pricing_within_1p_per_100"))
    elif page == "Audit trail":
        st.header("Sources, experiments and reproducibility")
        records = json.loads(
            (root / "data/metadata/manifest.json").read_text()
        ) + json.loads((root / "data/metadata/completion/manifest.json").read_text())
        grid(pd.DataFrame(records))
        st.download_button(
            "Download complete source manifest",
            json.dumps(records, indent=2),
            "Policy-Gap-sources.json",
            "application/json",
        )
        with st.expander("Contribution record"):
            st.markdown((root / "CONTRIBUTIONS.md").read_text())
        with st.expander("Data exceptions and experiment status"):
            grid(table("gdp_quarantined_vintages"))
            st.write(
                "V1 frozen hashes remain unchanged. Expanded 2023+ evidence is secondary; all declared candidate and adverse results are retained."
            )
        st.caption(
            "Source data retain original rights. No raw-source redistribution or institutional affiliation is implied."
        )
    else:
        return False
    return True
