"""Synthetic numerical fixtures and source-data regressions for the completion study."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import QuantLib as ql

from policy_gap.causal_identification import iv_estimate, sign_restricted_shocks
from policy_gap.completion_data import verify_title
from policy_gap.gilts import (
    DAYCOUNT,
    coupon_from_name,
    coupon_value_between,
    instrument,
    qdate,
    settlement,
)
from policy_gap.realtime_gdp import vintage_month
from policy_gap.uncertainty import prequential_intervals, residual_quantile

ROOT = Path(__file__).resolve().parents[1]


def test_sign_restriction_set_reconstructs_observations():
    rng = np.random.default_rng(42)
    structural = rng.normal(size=(400, 2))
    impact = np.array([[0.03, 0.02], [-0.4, 0.3]])
    raw = structural @ impact.T
    f = pd.DataFrame(
        {
            "Datetime": pd.date_range("2000-01-01", periods=400, freq="D", tz="UTC"),
            "Target": raw[:, 0],
            ".FTSE": raw[:, 1],
            "isMPC": True,
        }
    )
    s, d = sign_restricted_shocks(f, 1024)
    assert (d.monetary_rate_loading > 0).all() and (d.monetary_equity_loading < 0).all()
    assert (d.information_rate_loading > 0).all() and (
        d.information_equity_loading > 0
    ).all()
    assert len(d) > 5
    for _, g in s.groupby("rotation"):
        np.testing.assert_allclose(g.monetary + g.information, g.raw_target, atol=1e-12)


def test_iv_recovers_structural_coefficient_with_endogeneity():
    rng = np.random.default_rng(93)
    n = 6000
    z = rng.normal(size=n)
    u = rng.normal(size=n)
    d = z + 0.8 * u + rng.normal(size=n) * 0.2
    y = 2 * d + u
    result = iv_estimate(y, d, z, np.ones((n, 1)), 2, np.linspace(-5, 5, 1001))
    assert result["coefficient"] == pytest.approx(2, abs=0.05)
    assert result["first_stage_robust_f"] > 10
    assert not result["ar_grid_boundary_touched"]
    assert result["ar_grid_accepted_points"] > 0
    assert np.linalg.lstsq(np.column_stack([np.ones(n), d]), y, rcond=None)[0][1] > 2.3


def test_weak_iv_is_flagged_and_confidence_not_forced_narrow():
    rng = np.random.default_rng(27)
    n = 250
    z = rng.normal(size=n)
    d = rng.normal(size=n)
    y = d + rng.normal(size=n)
    result = iv_estimate(y, d, z, np.ones((n, 1)), 2, np.linspace(-20, 20, 801))
    assert result["weak_iv_flag"]
    assert result["ar_grid_boundary_touched"]


def test_conformal_quantile_finite_sample_and_bad_inputs():
    assert residual_quantile(np.arange(1, 25), 0.95) == 24
    assert np.isinf(residual_quantile(np.arange(1, 5), 0.95))
    with pytest.raises(ValueError):
        residual_quantile(np.array([np.nan]), 0.8)


def test_uncertainty_excludes_later_target_errors():
    rows = []
    for i in range(35):
        origin = pd.Timestamp("2018-01-01T00:00Z") + pd.Timedelta(days=35 * i)
        rows.append(
            {
                "series": "cpi",
                "model": "unchanged",
                "origin": origin.isoformat(),
                "period": str(i),
                "forecast": 0.0,
                "actual": 1.0,
                "error": 1.0,
                "target_available_at": (origin + pd.Timedelta(days=20)).isoformat(),
            }
        )
    f = pd.DataFrame(rows)
    a, _ = prequential_intervals(f, 36, 24)
    f.loc[34, ["actual", "error"]] = 1000
    b, _ = prequential_intervals(f, 36, 24)
    np.testing.assert_allclose(a.lower, b.lower)
    np.testing.assert_allclose(a.upper, b.upper)
    assert (
        pd.to_datetime(a.latest_calibration_target_available_at, utc=True)
        <= pd.to_datetime(a.origin, utc=True)
    ).all()


def test_source_identifier_and_historical_alias_are_both_checked():
    spec = {
        "path": "a/kai9/lms",
        "title_contains": "Year on Year Three Month Average Growth",
        "title_aliases": [
            "LMSB SA AWE regular pay WE growth yr on yr 3 months average"
        ],
    }
    payload = {"description": {"title": spec["title_aliases"][0], "cdid": "KAI9"}}
    verify_title(payload, spec)
    payload["description"]["cdid"] = "K54F"
    with pytest.raises(ValueError):
        verify_title(payload, spec)


def test_legacy_coupon_names_and_vintage_century():
    assert coupon_from_name("1¼% Treasury Gilt 2024") == 0.0125
    assert coupon_from_name("2 3/4 Treasury 2024") == 0.0275
    assert str(vintage_month("Sep-61 [1954 prices]")) == "1961-09"
    assert str(vintage_month("Nov-26 QNA")) == "2026-11"


def test_gilt_t_plus_one_and_record_date_boundary_matches_dmo():
    b = instrument("2018-03-07", 0.05)
    date = "2015-02-25"
    settle = settlement(date)
    assert settle == pd.Timestamp("2015-02-26")
    # DMO formula: settlement ON the record/ex-dividend date remains cum-dividend.
    assert b.accruedAmount(qdate(settle)) > 2
    assert b.accruedAmount(qdate("2015-02-27")) < 0
    paid, receivable = coupon_value_between(b, "2015-02-26", "2015-03-03", 0.005)
    assert paid == 0 and receivable > 2.4
    assert coupon_value_between(b, "2015-02-27", "2015-03-10", 0.005) == (0.0, 0.0)


def test_dmo_conventional_price_example_independent_oracle():
    b = instrument("2017-09-07", 0.01)
    dirty = b.dirtyPrice(
        0.00655367, DAYCOUNT, ql.Compounded, ql.Semiannual, qdate("2015-01-05")
    )
    assert dirty == pytest.approx(101.241492, abs=0.00003)
    assert b.accruedAmount(qdate("2015-01-05")) == pytest.approx(0.331492, abs=0.000001)


def test_real_archive_schema_and_gilt_validation():
    p = ROOT / "outputs/completion/tables/gilt_price_validation.csv"
    if not p.exists():
        pytest.skip("Run completion data analysis")
    f = pd.read_csv(p)
    seasoned = f[f.seasoned_regular_schedule]
    assert len(seasoned) > 500
    assert seasoned.pricing_within_1p_per_100.mean() > 0.99
    assert seasoned.accrual_within_1p_per_100.mean() > 0.999


def test_full_month_headers_and_invalid_source_label():
    assert str(vintage_month("May- 2026 1st")) == "2026-05"
    assert str(vintage_month("June-26 QNA")) == "2026-06"
    assert vintage_month("Feb-772") is None


def test_official_calendar_not_uniform_or_invented():
    from policy_gap.policy_calendar import (
        average_calendar_interval,
        official_calendar,
        realised_additions,
    )

    if not (ROOT / "data/raw/completion").exists():
        pytest.skip("Restore the completion source archive for the official calendar")
    calendar = official_calendar(ROOT / "data/raw/completion/mpc_calendar.html")
    assert len(calendar) == 16
    future = calendar[calendar.date > "2026-11-24"]
    assert future.date.iloc[0] == "2026-12-17"
    additions = realised_additions(
        calendar,
        "2026-04-30T11:00:00Z",
        "2026-11-24T00:00Z",
        ROOT / "data/raw/completion",
    )
    assert len(additions) == 4
    offsets = np.array([0.1, 0.3, 0.8])
    paths = np.full((10, 4), 4.0)
    assert average_calendar_interval(paths, offsets, 0.25, 0.5).mean() == pytest.approx(
        36500 * np.log1p(4 / 36500)
    )
    with pytest.raises(ValueError):
        average_calendar_interval(paths, np.array([0.3, 0.1, 0.8]), 0.25, 0.5)


def test_completion_sql_point_in_time_matches_snapshot_selection():
    from policy_gap.completion_run import database_asof

    p = ROOT / "data/processed/completion/research.sqlite"
    if not p.exists():
        pytest.skip("Build the completion research database")
    f = database_asof(p, "2016-01-01T00:00Z")
    assert not f.duplicated(["series", "period"]).any()
    assert (
        pd.to_datetime(f.available_at, utc=True) <= pd.Timestamp("2016-01-01T00:00Z")
    ).all()
    assert len(f) > 200


def test_observed_reference_simulation_lagged_universe_and_cash_accounting():
    p = ROOT / "outputs/completion/tables/gilt_trades.csv"
    if not p.exists():
        pytest.skip("Run the completion study")
    f = pd.read_csv(p)
    reconstructed = (
        f.mark_to_market
        + f.coupon_cash_value_at_exit
        + f.coupon_receivable_at_exit
        + f.cash_financing
        - f.funding_charge
        - f.borrow_charge
        - f.spread_cost
    )
    np.testing.assert_allclose(reconstructed, f.net_pnl_currency, atol=1e-7)
    assert f.sizing_net_dv01.abs().max() < 1e-8
    assert f.gross_leverage.max() <= 2
    assert (f.margin_used <= f.capital_gbp).all()
    for _, g in f.groupby(["strategy", "entry_date"]):
        assert (np.diff(g.sort_values("halfspread_bp").net_pnl_currency) <= 1e-8).all()
    assert (
        pd.to_datetime(f.entry_settlement) < pd.to_datetime(f.exit_settlement)
    ).all()


def test_new_decisions_do_not_leak_later_release_features():
    p = ROOT / "outputs/completion/tables/expanded_decisions.csv"
    if not p.exists():
        pytest.skip("Run expanded models")
    d = pd.read_csv(p)
    assert d.event.iloc[-1].startswith("2026-11-05")
    assert (
        pd.to_datetime(d.latest_extra_feature_available_at, utc=True)
        < pd.to_datetime(d.event, utc=True)
    ).all()
    if "growth_latest_available_at" in d:
        assert (
            pd.to_datetime(d.growth_latest_available_at, utc=True)
            < pd.to_datetime(d.event, utc=True)
        ).all()
