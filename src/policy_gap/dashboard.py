"""Read-only interactive research terminal over actual cached outputs."""

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
st.set_page_config(page_title="The Policy Gap", page_icon="◈", layout="wide")
st.title("THE POLICY GAP")
st.caption("Monetary policy · Market expectations · Fixed income research")
if not (ROOT / "outputs/summary.json").exists():
    st.info("Run make ingest and make research to generate verified outputs.")
    st.stop()
summary = json.loads((ROOT / "outputs/summary.json").read_text())
st.warning(
    "Development release · Personal research · Tier 1 incomplete · No investment performance or trade recommendation"
)
st.caption(
    f"As of {summary['as_of']} | OIS curve {summary['ois_date']} | AI contribution disclosed"
)
page = st.sidebar.radio(
    "Research workspace",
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


def table(name):
    return pd.read_csv(ROOT / "outputs/tables" / f"{name}.csv")


if page == "Overview":
    f = table("current_forecasts").drop_duplicates("series")
    cols = st.columns(len(f))
    for col, row in zip(cols, f.itertuples()):
        col.metric(f"{row.series.upper()} | {row.period}", f"{row.latest:.1f}%")
    st.subheader("Research status")
    st.write(
        "The research question remains open. Archived-source development benchmarks and OIS forwards are available. Confirmatory holdout and investment evaluation have not been run."
    )
    st.json(summary)
elif page == "Macro intelligence":
    f = table("available_observations")
    series = st.selectbox("Indicator", sorted(f.series.unique()))
    f = f[f.series == series].sort_values("period")
    st.plotly_chart(
        px.line(
            f,
            x="period",
            y="value",
            labels={"value": "Percent", "period": "Observation period"},
        ),
        width="stretch",
    )
    st.dataframe(f.tail(24), hide_index=True)
elif page == "Forecast laboratory":
    st.caption(
        "One observation ahead. Pre-2023 archived development targets; not final holdout evidence."
    )
    st.dataframe(table("development_metrics"), hide_index=True)
    st.subheader("Current point forecasts — uncertainty not yet calibrated")
    st.dataframe(table("current_forecasts"), hide_index=True)
    f = table("archived_development_forecasts")
    series = st.selectbox("Series", sorted(f.series.unique()))
    st.plotly_chart(
        px.line(f[f.series == series], x="period", y="forecast", color="model"),
        width="stretch",
    )
elif page == "Policy engine":
    st.caption(
        "Conditional normative sensitivity only. Scenario ranges are not confidence intervals."
    )
    f = table("normative_sensitivity")
    st.plotly_chart(
        px.line(
            f,
            x="assumed_output_gap_pct",
            y="normative_rate_pct",
            color="real_neutral_pct",
            markers=True,
        ),
        width="stretch",
    )
    st.dataframe(f, hide_index=True)
    st.info(
        "Descriptive MPC probabilities and common-horizon three-path comparisons are pending. GDP growth is not used as an output gap."
    )
elif page == "Yield curves":
    f = pd.read_parquet(ROOT / "data/metadata/ois.parquet")
    dates = sorted(f.date.dt.strftime("%Y-%m-%d").unique(), reverse=True)
    date = st.selectbox("Curve date", dates)
    f = f[f.date.dt.strftime("%Y-%m-%d") == date]
    st.plotly_chart(
        px.line(
            f,
            x="maturity",
            y="spot_pct_cc",
            labels={
                "maturity": "Years",
                "spot_pct_cc": "Annual percent, continuously compounded",
            },
        ),
        width="stretch",
    )
    st.dataframe(table("ois_interval_forwards"), hide_index=True)
    st.caption(
        "Latest-vintage fitted SONIA curves; not a pure Bank Rate expectation or executable quotation."
    )
elif page == "Monetary surprises":
    st.caption(
        "Source: Braun, Miranda-Agrippino and Saha, UKMPD. Correlations are descriptive; factors share underlying market prices."
    )
    st.dataframe(table("event_associations"), hide_index=True)
    f = table("ukmpd_events")
    kind = st.selectbox("Event type", ["MPC announcement", "Press conference"])
    f = f[f.isMPC == (kind == "MPC announcement")]
    st.plotly_chart(
        px.line(f, x="Datetime", y=["Target", "Path", "QE"]), width="stretch"
    )
elif page == "Relative value":
    st.info(
        "No RV backtest has been executed. Tradable returns, financing, spread estimates and common-horizon policy signals must be validated first."
    )
elif page == "Portfolio and risk":
    from policy_gap.analytics import bond_risk, dv01_neutral

    st.caption(
        "Educational regular coupon-date bond calculator. Inputs below are user scenarios, not downloaded market quotes."
    )
    y = st.number_input("Annual yield (%)", min_value=-99.0, value=4.0) / 100
    coupon = st.number_input("Annual coupon (%)", min_value=0.0, value=4.0) / 100
    a, b = bond_risk(y, coupon, 2), bond_risk(y, coupon, 10)
    st.json(
        {
            "2y": a,
            "10y": b,
            "10y_units_per_one_2y_unit": dv01_neutral(a["dv01"], b["dv01"], 1),
        }
    )
    st.caption(
        "Excludes accrued interest, gilt ex-dividend conventions and irregular schedules."
    )
elif page == "Validation":
    p = ROOT / "VALIDATION_REPORT.md"
    st.markdown(p.read_text() if p.exists() else "Validation report pending.")
else:
    records = json.loads((ROOT / "data/metadata/manifest.json").read_text())
    st.dataframe(pd.DataFrame(records), hide_index=True)
    st.download_button(
        "Download source manifest",
        json.dumps(records, indent=2),
        "manifest.json",
        "application/json",
    )
    st.caption(
        "Source hashes identify payloads; third-party redistribution rights remain with source owners."
    )
