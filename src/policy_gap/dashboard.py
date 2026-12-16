"""Compact industrial research workstation over computed, provenance-linked outputs."""

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
st.set_page_config(page_title="The Policy Gap | Research workstation", layout="wide")
st.markdown(
    """<style>
:root {color-scheme:light;}
html,body,[data-testid="stAppViewContainer"],.stApp {background:#d4d0c8;color:#202831;font-family:Tahoma,Arial,sans-serif;}
[data-testid="stHeader"] {background:#d4d0c8;height:2.6rem;border-bottom:1px solid #92979d;}
[data-testid="stMainBlockContainer"] {padding:3.4rem 1.5rem 1.5rem;max-width:1600px;}
[data-testid="stSidebar"] {background:#e3e1db;border-right:1px solid #8c939a;}
[data-testid="stSidebarContent"] {padding-top:1rem;}
h1,h2,h3,h4,p,div,label,input,button {font-family:Tahoma,Arial,sans-serif;}
h2 {font-size:1.12rem!important;font-weight:700;border-bottom:1px solid #9da4ac;padding-bottom:.4rem!important;}
h3 {font-size:.98rem!important;}
p,[data-testid="stMarkdownContainer"] {font-size:13px;line-height:1.5;}
.desk-title {background:linear-gradient(90deg,#29455f,#526f88);border:1px solid #233f58;color:white;padding:10px 13px;display:flex;align-items:baseline;justify-content:space-between;gap:18px;}
.desk-title strong {font-size:21px;letter-spacing:.2px;}.desk-title span {font-size:12px;}
.statusbar {padding:6px 9px;background:#ebeae6;border:1px solid #a4a5a0;border-top:0;font-size:11px;color:#343c45;}
.section-note {border-left:3px solid #8e7739;background:#f1eee4;padding:8px 10px;font-size:12px;line-height:1.5;margin:8px 0 16px;}
[data-testid="stMetric"] {background:#f7f7f4;border:1px solid #929aa2;border-top:3px solid #526d86;padding:10px 12px;}
[data-testid="stMetricLabel"] {font-size:12px;color:#454f59;}[data-testid="stMetricValue"] {font-size:26px;font-variant-numeric:tabular-nums;}
[data-testid="stDataFrame"] {border:1px solid #a0a6ac;border-radius:0;}
[data-testid="stPlotlyChart"] {border:1px solid #a0a6ac;background:#fafbf9;}
[data-baseweb="select"]>div,[data-baseweb="input"],[data-testid="stNumberInputContainer"] {border-radius:0!important;background:#fff!important;color:#202831!important;border-color:#8b939b!important;}
button {border-radius:0!important;}button:focus-visible,input:focus-visible,[role="radio"]:focus-visible {outline:3px solid #294f78!important;outline-offset:2px;}
[data-testid="stSidebar"] [data-testid="stRadio"] label {padding:5px 0;border-bottom:1px solid #c9c8c2;}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {font-size:12px;color:#454f59;}
[data-testid="stCaptionContainer"] {color:#46515c;}
@media(max-width:700px){[data-testid="stMainBlockContainer"]{padding-left:.7rem;padding-right:.7rem;}.desk-title{display:block;}.desk-title span{display:block;margin-top:4px;}}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important;scroll-behavior:auto!important;}}
</style>""",
    unsafe_allow_html=True,
)
st.markdown(
    '<div class="desk-title" role="heading" aria-level="1"><strong>The Policy Gap</strong><span>Monetary policy &amp; fixed income research</span></div>',
    unsafe_allow_html=True,
)
if not (ROOT / "outputs/summary.json").exists():
    st.info("Generate research outputs with make ingest and make research.")
    st.stop()
summary = json.loads((ROOT / "outputs/summary.json").read_text())
st.markdown(
    f'<div class="statusbar">Data cutoff: {summary["as_of"][:10]} &nbsp; | &nbsp; OIS: {summary["ois_date"]} &nbsp; | &nbsp; Personal research &nbsp; | &nbsp; Historical simulation</div>',
    unsafe_allow_html=True,
)
st.sidebar.markdown("**Research workstation**")
page = st.sidebar.radio(
    "Workspace",
    [
        "Overview",
        "Macro intelligence",
        "Forecast laboratory",
        "Policy engine",
        "Yield curves",
        "Monetary surprises",
        "Relative value",
        "Portfolio and risk",
        "Validation",
        "Audit trail",
    ],
)
st.sidebar.caption(
    "Sources: ONS, Bank of England, DMO and IBKR.\n\nAnalysis uses the cutoff shown above."
)


def table(name):
    return pd.read_csv(ROOT / "outputs/tables" / f"{name}.csv")


def note(text):
    st.markdown(f'<div class="section-note">{text}</div>', unsafe_allow_html=True)


def chart(fig, height=330):
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin={"t": 58, "b": 40, "l": 48, "r": 18},
        font={"family": "Tahoma, Arial", "size": 12, "color": "#263440"},
        paper_bgcolor="#fafbf9",
        plot_bgcolor="#fafbf9",
        colorway=["#365d7b", "#8e5149", "#777d69", "#667e8e"],
        legend={"orientation": "h", "y": 1.2, "title_text": "", "font": {"size": 11}},
        hovermode="x unified",
        xaxis={"gridcolor": "#d8dde0", "zerolinecolor": "#aeb8c0"},
        yaxis={"gridcolor": "#d8dde0", "zerolinecolor": "#aeb8c0"},
    )
    names = {
        "descriptive_pct_cc": "Descriptive",
        "normative_pct_cc": "Normative",
        "market_pct_cc": "OIS market",
        "macro_gap": "Macro signal",
        "unconditional_curve": "Unconditional curve",
        "cash": "Cash",
        "conditional_loss_minimiser": "Conditional loss minimum",
        "unchanged": "Unchanged",
        "conventional_taylor": "Taylor rule",
        "smoothed_taylor": "Smoothed Taylor rule",
        "forward_taylor": "Forward Taylor rule",
        "carry_roll": "Carry / roll",
        "curve_move": "Curve movement",
        "cash_financing": "Cash financing",
        "funding_charge": "Funding charge",
        "spread_cost": "Spread cost",
    }
    for trace in fig.data:
        if trace.name in names:
            old = trace.name
            trace.name = names[old]
            if trace.hovertemplate:
                trace.hovertemplate = trace.hovertemplate.replace(old, names[old])
    for trace in fig.data:
        if trace.type == "scatter":
            if trace.line.width == 0:
                trace.mode = "lines"
            else:
                trace.line.width = 1.8
    st.plotly_chart(fig, width="stretch", theme=None, config={"displaylogo": False})


from policy_gap.dashboard_completion import render as render_completion

if render_completion(page, ROOT, chart, note):
    st.stop()

if page == "Overview":
    st.subheader("Market and policy overview")
    f = table("current_forecasts").drop_duplicates("series")
    cols = st.columns(3)
    for col, row in zip(cols, f.itertuples()):
        col.metric(f"{row.series.upper()} · {row.period}", f"{row.latest:.1f}%")
    bank = pd.read_csv(ROOT / "data/raw/bank_rate.csv")
    # Current observed policy, independent of the descriptive model forecast.
    bank["date"] = pd.to_datetime(bank.DATE, format="%d %b %Y")
    observed = bank[bank.date < pd.Timestamp(summary["as_of"]).tz_localize(None)]
    cols[2].metric(
        "Bank Rate · latest eligible daily observation",
        f"{observed.IUDBEDR.iloc[-1]:.2f}%",
    )
    note(
        "Conditional policy scenarios and development forecasts. The model has not established investable excess returns; the executable-market holdout remains withheld."
    )
    col1, col2 = st.columns([1.65, 1])
    with col1:
        st.markdown("**Comparable policy intervals**")
        f = table("three_path_comparison")
        f = f[f.basis_bp == 0].copy()
        f["interval"] = (
            (f.start_year * 12).astype(int).astype(str)
            + "–"
            + (f.end_year * 12).astype(int).astype(str)
            + " months"
        )
        chart(
            px.line(
                f,
                x="interval",
                y=["descriptive_pct_cc", "normative_pct_cc", "market_pct_cc"],
                markers=True,
                labels={"value": "Annual rate, continuous (%)", "variable": "Path"},
            )
        )
        st.caption(
            "Normative: conditional rule. Descriptive: fixed-macro simulation. Market: fitted SONIA OIS intervals. Zero basis central scenario."
        )
    with col2:
        st.markdown("**Next decision opportunity**")
        f = table("current_mpc_probabilities")
        st.dataframe(
            f.assign(probability=f.probability.map(lambda x: f"{x:.1%}")),
            hide_index=True,
            width="stretch",
        )
        st.caption(
            "Conditional class probabilities; no official future meeting date is implied."
        )
        st.markdown("**Evidence**")
        scores = table("mpc_scores")[["model", "brier", "log_loss", "n"]]
        st.dataframe(scores, hide_index=True, width="stretch")
        st.caption(
            "Expanding-window development sample. Lower scores are better. See Forecast laboratory for uncertainty."
        )
elif page == "Macro intelligence":
    st.subheader("Macroeconomic history")
    f = table("available_observations")
    series = st.selectbox("Indicator", sorted(f.series.unique()))
    f = f[f.series == series].sort_values("period")
    chart(
        px.line(
            f,
            x="period",
            y="value",
            labels={"value": "Percent", "period": "Observation period"},
        ),
        390,
    )
    st.caption(
        "CPI: year-on-year rate. GDP: quarter-on-quarter seasonally adjusted growth. Latest eligible vintage at the displayed cutoff."
    )
    st.dataframe(
        f[["period", "value", "unit", "publication_timestamp", "available_at"]].tail(
            24
        ),
        hide_index=True,
        width="stretch",
    )
elif page == "Forecast laboratory":
    st.subheader("Chronological model validation")
    tab1, tab2 = st.tabs(["MPC decisions", "Inflation and growth"])
    with tab1:
        sample = st.selectbox(
            "Evaluation sample",
            ["Development (before 2023)", "Archived holdout (2023 onward)"],
        )
        prefix = "mpc_holdout" if sample.startswith("Archived") else "mpc"
        note(
            "Macro probabilities improve development Brier scores; uncertainty and log loss must also be considered. Scores below use only forecasts made from earlier decisions."
        )
        st.dataframe(
            table("mpc_holdout_metrics" if prefix == "mpc_holdout" else "mpc_scores"),
            hide_index=True,
            width="stretch",
        )
        st.markdown("**Paired block-bootstrap score differences**")
        st.dataframe(
            table(
                "mpc_holdout_uncertainty"
                if prefix == "mpc_holdout"
                else "mpc_score_uncertainty"
            ).drop(columns="interpretation"),
            hide_index=True,
            width="stretch",
        )
        r = table(
            "mpc_holdout_reliability" if prefix == "mpc_holdout" else "mpc_reliability"
        )
        model = st.selectbox("Reliability model", sorted(r.model.unique()))
        fig = px.scatter(
            r[r.model == model],
            x="predicted",
            y="observed",
            color="class",
            size="n",
            range_x=[0, 1],
            range_y=[0, 1],
        )
        fig.add_shape(
            type="line", x0=0, y0=0, x1=1, y1=1, line={"color": "#888", "dash": "dot"}
        )
        chart(fig)
        st.caption(
            "Five probability bins; sparse bins are unstable. This is a reliability diagnostic, not a fitted calibration correction."
        )
    with tab2:
        macro_sample = st.selectbox(
            "Macro evaluation sample",
            ["Development (before 2023)", "Archived holdout (2023 onward)"],
        )
        metric_name = (
            "macro_holdout_metrics"
            if macro_sample.startswith("Archived")
            else "development_metrics"
        )
        st.dataframe(
            table(metric_name).drop(
                columns=["mode", "classification"], errors="ignore"
            ),
            hide_index=True,
            width="stretch",
        )
        st.markdown("**Current one-observation-ahead point forecasts**")
        st.dataframe(table("current_forecasts"), hide_index=True, width="stretch")
        f = table("archived_development_forecasts")
        series = st.selectbox("Series", sorted(f.series.unique()))
        chart(px.line(f[f.series == series], x="period", y="forecast", color="model"))
        st.caption(
            "History plot uses pre-2023 development forecasts. Holdout scores use 2023-onward archived snapshots. Current macro forecast intervals are not yet calibrated."
        )
elif page == "Policy engine":
    st.subheader("Normative, descriptive and market paths")
    basis = st.selectbox(
        "SONIA less Bank Rate basis scenario (bp)", [-10, 0, 10], index=1
    )
    f = table("three_path_comparison")
    f = f[f.basis_bp == basis].copy()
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
            y=f.descriptive_p95,
            line={"width": 0},
            showlegend=False,
            hoverinfo="skip",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=f.interval,
            y=f.descriptive_p05,
            fill="tonexty",
            fillcolor="rgba(54,93,123,.12)",
            line={"width": 0},
            name="Conditional 5–95%",
        )
    )
    for col, label in [
        ("descriptive_pct_cc", "Descriptive"),
        ("normative_pct_cc", "Normative scenario median"),
        ("market_pct_cc", "OIS market"),
    ]:
        fig.add_trace(
            go.Scatter(x=f.interval, y=f[col], name=label, mode="lines+markers")
        )
    fig.update_yaxes(title="Annual rate, continuous (%)")
    chart(fig, 400)
    st.dataframe(
        f[["interval", "policy_gap_bp", "market_gap_bp", "normative_market_gap_bp"]],
        hide_index=True,
        width="stretch",
    )
    note(
        "Descriptive paths hold macro features fixed and assume eight evenly spaced decision opportunities per year. Bands cover policy draws only. Normative assumptions are static sensitivity cases, not optimal policy. Gaps alone do not support a trade."
    )
    with st.expander("Normative assumptions and full path data"):
        st.dataframe(table("normative_sensitivity"), hide_index=True)
        st.dataframe(f, hide_index=True)
elif page == "Yield curves":
    st.subheader("SONIA OIS term structure")
    curve_path = ROOT / "data/metadata/ois.parquet"
    if not curve_path.is_file():
        st.info("Showing the saved interval forwards. Restore the source archive and run make research to browse historical curves.")
        st.dataframe(table("ois_interval_forwards"), hide_index=True, width="stretch")
        st.stop()
    f = pd.read_parquet(curve_path)
    dates = sorted(f.date.dt.strftime("%Y-%m-%d").unique(), reverse=True)
    date = st.selectbox("Curve date", dates)
    selected = f[f.date.dt.strftime("%Y-%m-%d") == date]
    chart(
        px.line(
            selected,
            x="maturity",
            y="spot_pct_cc",
            labels={
                "maturity": "Maturity (years)",
                "spot_pct_cc": "Annual rate, continuous (%)",
            },
        ),
        400,
    )
    st.dataframe(table("ois_interval_forwards"), hide_index=True, width="stretch")
    st.caption(
        "Latest-vintage fitted curves, with conservative availability delays. OIS pricing includes basis, liquidity and risk-premium effects; these are not executable quotations."
    )
elif page == "Monetary surprises":
    st.subheader("Announcement surprises and transmission")
    tab1, tab2 = st.tabs(["Event factors", "Conditional local projections"])
    with tab1:
        f = table("ukmpd_events")
        kind = st.selectbox("Event type", ["MPC announcement", "Press conference"])
        f = f[f.isMPC == (kind == "MPC announcement")]
        chart(px.line(f, x="Datetime", y=["Target", "Path", "QE"]))
        st.dataframe(
            table("event_associations").drop(columns="interpretation"),
            hide_index=True,
            width="stretch",
        )
        st.caption(
            "UKMPD: Braun, Miranda-Agrippino and Saha. Factors and yield surprises share underlying market prices."
        )
    with tab2:
        note(
            "These are conditional associations, not identified causal effects. Information shocks, source factor construction and revised macro outcomes remain identification concerns."
        )
        f = table("transmission_local_projections")
        series = st.selectbox("Outcome", sorted(f.series.unique()))
        factor = st.selectbox("Surprise factor", ["Target", "Path", "QE"])
        f = f[(f.series == series) & (f.factor == factor)]
        fig = go.Figure()
        fig.add_trace(
            go.Scatter(x=f.horizon, y=f.upper95, showlegend=False, line={"width": 0})
        )
        fig.add_trace(
            go.Scatter(
                x=f.horizon,
                y=f.lower95,
                fill="tonexty",
                fillcolor="rgba(54,93,123,.15)",
                name="95% HAC interval",
                line={"width": 0},
            )
        )
        fig.add_trace(
            go.Scatter(
                x=f.horizon,
                y=f.coefficient,
                name="Conditional coefficient",
                mode="lines+markers",
            )
        )
        fig.update_xaxes(title=f"Horizon ({f.horizon_unit.iloc[0]}s)")
        fig.update_yaxes(title="Change in source macro rate per factor unit")
        chart(fig)
        st.dataframe(f.drop(columns="interpretation"), hide_index=True, width="stretch")
elif page == "Relative value":
    st.subheader("Curve relative-value simulation")
    note(
        "Hypothetical zero-coupon cashflows priced on genuine, latest-vintage OIS curves. Pre-2023 development only. These are currency P&L simulations, not executable bond returns or demonstrated alpha."
    )
    spread = st.selectbox(
        "Halfspread on each leg, entry and exit (bp)", [0.5, 1.0, 2.0, 5.0], index=1
    )
    metrics = table("rv_metrics")
    st.dataframe(
        metrics[metrics.halfspread_bp == spread].drop(columns="capital_based_returns"),
        hide_index=True,
        width="stretch",
    )
    trades = table("rv_trades")
    trades = trades[trades.halfspread_bp == spread].copy()
    trades["cumulative_pnl"] = trades.groupby("strategy").net_pnl.cumsum()
    chart(
        px.line(
            trades,
            x="exit_date",
            y="cumulative_pnl",
            color="strategy",
            labels={"cumulative_pnl": "Cumulative P&L (£)", "exit_date": "Exit date"},
        ),
        390,
    )
    st.caption(
        "£100/bp per leg, neutral parallel DV01 at entry. Annual gross-notional funding charge 50bp, plus cash financing and spread costs. No capital denominator: no Sharpe or percentage-return claim."
    )
    with st.expander("Trade accounting and exposures"):
        st.dataframe(trades, hide_index=True, width="stretch")
elif page == "Portfolio and risk":
    from policy_gap.analytics import bond_risk, dv01_neutral

    st.subheader("Instrument and risk controls")
    st.caption(
        "Regular coupon-date bond scenarios; these inputs are not market quotations."
    )
    col1, col2 = st.columns(2)
    with col1:
        y = st.number_input("Annual yield (%)", min_value=-99.0, value=4.0) / 100
    with col2:
        coupon = st.number_input("Annual coupon (%)", min_value=0.0, value=4.0) / 100
    a, b = bond_risk(y, coupon, 2), bond_risk(y, coupon, 10)
    st.dataframe(
        pd.DataFrame([{"tenor": "2 year", **a}, {"tenor": "10 year", **b}]),
        hide_index=True,
        width="stretch",
    )
    st.write(
        f"For one 2-year unit, hedge with {dv01_neutral(a['dv01'], b['dv01'], 1):.6f} 10-year units."
    )
    st.caption(
        "Excludes accrued interest, ex-dividend and irregular schedules. DV01 neutrality leaves curve, basis, convexity and funding risk."
    )
    f = table("rv_trades")
    f = f[(f.strategy == "macro_gap") & (f.halfspread_bp == 1.0)]
    chart(
        px.bar(
            f,
            x="exit_date",
            y=[
                "carry_roll",
                "curve_move",
                "cash_financing",
                "funding_charge",
                "spread_cost",
            ],
            labels={"value": "P&L component / charge (£)"},
        )
    )
    st.caption(
        "Funding and spread values above are positive charges, subtracted from net P&L. Full row-by-row reconciliation is tested."
    )
elif page == "Validation":
    st.subheader("Validation and release gates")
    st.markdown((ROOT / "VALIDATION_REPORT.md").read_text())
else:
    st.subheader("Source and method audit")
    records = json.loads((ROOT / "data/metadata/manifest.json").read_text())
    st.dataframe(pd.DataFrame(records), hide_index=True, width="stretch")
    st.download_button(
        "Download source manifest",
        json.dumps(records, indent=2),
        "manifest.json",
        "application/json",
    )
    with st.expander("Contribution record"):
        st.markdown((ROOT / "CONTRIBUTIONS.md").read_text())
    st.caption(
        "Source rights remain with data owners. Raw-source redistribution is not authorised by the code licence."
    )
