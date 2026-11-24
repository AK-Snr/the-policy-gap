"""Synthetic software fixtures; empirical results always use cached public sources."""

import numpy as np
import pandas as pd
import pytest

from policy_gap.behaviour import PolicyLogit, interval_path_mean, project_paths
from policy_gap.relative_value import cashflow_trade, zero_price
from policy_gap.transmission import hac_ols


def test_policy_probabilities_and_training_standardisation():
    x = np.arange(120, dtype=float).reshape(30, 4) / 10
    y = np.array([0, 1, 2] * 10)
    model = PolicyLogit().fit(x, y)
    original_mean = model.mean.copy()
    p = model.predict(np.array([[100, 20, 30, 40]]))
    assert np.isfinite(p).all() and (p > 0).all()
    assert p.sum() == pytest.approx(1)
    np.testing.assert_array_equal(original_mean, model.mean)
    with pytest.raises(ValueError):
        model.predict([[float("nan")] * 4])


def test_absent_class_is_finite():
    x = np.zeros((30, 4))
    model = PolicyLogit().fit(x, np.ones(30, dtype=int))
    p = model.predict(x[:1])[0]
    assert p[1] > 0.8 and p.sum() == pytest.approx(1)


def test_policy_interval_matched_conversion_and_basis():
    paths = np.full((5, 9), 4.0)
    expected = 100 * 365 * np.log1p(0.04 / 365)
    assert interval_path_mean(paths, 0.25, 0.5).mean() == pytest.approx(expected)
    assert interval_path_mean(paths, 0.25, 0.5, 10).mean() > expected
    with pytest.raises(ValueError):
        interval_path_mean(paths, 0.5, 0.25)
    stepped = paths.copy()
    stepped[:, 2:] = 5
    assert interval_path_mean(stepped, 0.25, 0.5).mean() == pytest.approx(
        100 * 365 * np.log1p(0.05 / 365)
    )


def test_paths_deterministic_seed():
    model = PolicyLogit().fit(np.arange(120.0).reshape(30, 4), np.array([0, 1, 2] * 10))
    history = pd.DataFrame({"change": [-0.25, 0, 0.25]})
    a = project_paths(model, np.array([4, 1, 0, 0]), history, 123, 100)
    b = project_paths(model, np.array([4, 1, 0, 0]), history, 123, 100)
    np.testing.assert_array_equal(a, b)


def flat_curve(rate=4):
    return pd.Series([rate] * 5, index=[1 / 12, 0.25, 1.0, 2.0, 5.0])


def test_zero_cashflow_financing_and_carry_cancel_on_flat_unchanged_curve():
    curve = flat_curve()
    r = cashflow_trade(curve, curve, 1 / 12, 1, 0, 0)
    assert r["net_pnl"] == pytest.approx(0, abs=1e-8)
    assert r["entry_net_dv01"] == pytest.approx(0, abs=1e-10)
    assert r["carry_roll"] + r["cash_financing"] == pytest.approx(0, abs=1e-8)
    assert r["curve_move"] == 0


def test_cost_monotonicity_and_no_trade():
    curve = flat_curve()
    up = flat_curve(5)
    a = cashflow_trade(curve, up, 1 / 12, 1, 0.5)
    b = cashflow_trade(curve, up, 1 / 12, 1, 2)
    assert a["net_pnl"] > b["net_pnl"]
    assert a["net_pnl"] == pytest.approx(
        a["carry_roll"]
        + a["curve_move"]
        + a["cash_financing"]
        - a["funding_charge"]
        - a["spread_cost"]
    )
    no = cashflow_trade(curve, up, 1 / 12, 0, 1)
    assert no["net_pnl"] == no["spread_cost"] == no["funding_charge"] == 0
    with pytest.raises(ValueError):
        zero_price(curve, 0.01)


def test_hac_closed_form_and_positive_standard_error():
    rng = np.random.default_rng(1)
    z = rng.normal(size=100)
    x = np.column_stack([np.ones(100), z])
    y = 1 + 2 * z + rng.normal(size=100) * 0.1
    beta, se = hac_ols(x, y, 2)
    assert beta[1] == pytest.approx(2, abs=0.03)
    assert np.isfinite(se).all() and (se > 0).all()


def test_empirical_extension_chronology_and_accounting():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    tables = root / "outputs/tables"
    if not (tables / "mpc_development_forecasts.csv").exists():
        pytest.skip("Run research first")
    f = pd.read_csv(tables / "mpc_development_forecasts.csv")
    assert (
        pd.to_datetime(f.training_last_event, utc=True)
        < pd.to_datetime(f.event, utc=True)
    ).all()
    np.testing.assert_allclose(f[["cut", "hold", "hike"]].sum(axis=1), 1, atol=1e-12)
    assert (pd.to_datetime(f.event, utc=True) < pd.Timestamp("2023-01-01T00:00Z")).all()
    d = pd.read_csv(tables / "mpc_decisions.csv")
    assert (
        pd.to_datetime(d.feature_available_at, utc=True)
        < pd.to_datetime(d.event, utc=True)
    ).all()
    r = pd.read_csv(tables / "rv_trades.csv")
    reconstructed = (
        r.carry_roll
        + r.curve_move
        + r.cash_financing
        - r.funding_charge
        - r.spread_cost
    )
    np.testing.assert_allclose(reconstructed, r.net_pnl, atol=1e-7)
    assert r.entry_net_dv01.abs().max() < 1e-8
    assert (
        pd.to_datetime(r.training_last_event, utc=True)
        < pd.to_datetime(r.signal_date, utc=True)
    ).all()
    assert (
        pd.to_datetime(r.signal_date, utc=True)
        <= pd.to_datetime(r.entry_date, utc=True)
    ).all()
    assert (pd.to_datetime(r.entry_date) < pd.to_datetime(r.exit_date)).all()
    assert (pd.to_datetime(r.exit_date) < pd.Timestamp("2023-01-01")).all()
    for _, g in r.groupby(["strategy", "entry_date"]):
        ordered = g.sort_values("halfspread_bp")
        assert (np.diff(ordered.net_pnl) <= 1e-8).all()


def test_three_path_identities():
    from pathlib import Path

    p = Path(__file__).resolve().parents[1] / "outputs/tables/three_path_comparison.csv"
    if not p.exists():
        pytest.skip("Run research first")
    f = pd.read_csv(p)
    np.testing.assert_allclose(
        f.policy_gap_bp, 100 * (f.descriptive_pct_cc - f.normative_pct_cc), atol=1e-9
    )
    np.testing.assert_allclose(
        f.market_gap_bp, 100 * (f.descriptive_pct_cc - f.market_pct_cc), atol=1e-9
    )
    np.testing.assert_allclose(
        f.normative_market_gap_bp, f.market_gap_bp - f.policy_gap_bp, atol=1e-9
    )
    assert (f.start_year < f.end_year).all()
    assert f.groupby(["start_year", "end_year"]).basis_bp.count().eq(3).all()


def test_frozen_forecast_holdout_sources_and_chronology():
    import hashlib
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    p = root / "research/holdout_freeze.json"
    if not p.exists():
        pytest.skip("Run registered holdout evaluation first")
    freeze = json.loads(p.read_text())
    for name, digest in freeze["hashes"].items():
        assert hashlib.sha256((root / name).read_bytes()).hexdigest() == digest
    f = pd.read_csv(root / "outputs/tables/mpc_holdout_forecasts.csv")
    assert (
        pd.to_datetime(f.training_last_event, utc=True)
        < pd.to_datetime(f.event, utc=True)
    ).all()
    assert (
        pd.to_datetime(f.event, utc=True) >= pd.Timestamp("2023-01-01T00:00Z")
    ).all()
    np.testing.assert_allclose(f[["cut", "hold", "hike"]].sum(axis=1), 1, atol=1e-12)
    m = pd.read_csv(root / "outputs/tables/macro_holdout_forecasts.csv")
    assert (
        pd.to_datetime(m.origin, utc=True) >= pd.Timestamp("2023-01-01T00:00Z")
    ).all()
    assert (
        pd.to_datetime(m.origin, utc=True)
        < pd.to_datetime(m.target_available_at, utc=True)
    ).all()


def test_publication_tables_and_cached_worked_formula():
    from pathlib import Path

    from openpyxl import load_workbook

    root = Path(__file__).resolve().parents[1]
    book = root / "reports/research_workbook.xlsx"
    if not book.exists():
        pytest.skip("Generate publications first")
    for sheet, file in [
        ("MPC scores", "mpc_scores"),
        ("Three paths", "three_path_comparison"),
        ("RV metrics", "rv_metrics"),
        ("MPC holdout", "mpc_holdout_metrics"),
    ]:
        a = pd.read_csv(root / "outputs/tables" / f"{file}.csv")
        b = pd.read_excel(book, sheet_name=sheet)
        pd.testing.assert_frame_equal(a, b, check_dtype=False, rtol=1e-12, atol=1e-12)
    formula_book = load_workbook(book, data_only=False)
    values = load_workbook(book, data_only=True)
    assert formula_book["Risk worked example"]["B7"].value.startswith("=")
    assert values["Risk worked example"]["B7"].value == pytest.approx(100)
