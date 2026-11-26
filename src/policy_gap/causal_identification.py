"""Assumption-conditional monetary/information separation and weak-IV-robust LPs.

Adaptation of rate/equity sign restrictions, not a replication or proof of exclusion.
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
from scipy.stats import t as student_t


def sign_restricted_shocks(
    events: pd.DataFrame, rotations: int = 4096
) -> tuple[pd.DataFrame, pd.DataFrame]:
    sample = events.loc[events.isMPC, ["Datetime", "Target", ".FTSE"]].dropna().copy()
    if len(sample) < 30:
        raise ValueError("Insufficient rate/equity event pairs")
    data = sample[["Target", ".FTSE"]].to_numpy(dtype=float, copy=True)
    data -= data.mean(axis=0)
    root = np.linalg.cholesky(np.cov(data, rowvar=False, ddof=1))
    candidates = []
    seen = set()
    for theta in np.linspace(0, 2 * np.pi, rotations, endpoint=False):
        q = np.array([[np.cos(theta), -np.sin(theta)], [np.sin(theta), np.cos(theta)]])
        impact = root @ q
        impact *= np.where(impact[0] >= 0, 1.0, -1.0)
        if (
            impact[0, 0] > 1e-10
            and impact[1, 0] < -1e-10
            and impact[0, 1] > 1e-10
            and impact[1, 1] > 1e-10
        ):
            key = tuple(impact.round(10).ravel())
            if key not in seen:
                candidates.append((theta, impact))
                seen.add(key)
    if not candidates:
        raise ValueError("No admissible sign-restriction rotation")
    chosen = np.unique(np.round(np.linspace(0, len(candidates) - 1, 21)).astype(int))
    shock_frames = []
    diagnostics = []
    for number, index in enumerate(chosen):
        theta, impact = candidates[index]
        structural = np.linalg.solve(impact, data.T).T
        pure = structural[:, 0] * impact[0, 0]
        information = structural[:, 1] * impact[0, 1]
        if not np.allclose(pure + information, data[:, 0], atol=1e-10):
            raise ValueError(
                "Shock decomposition does not reconstruct the rate surprise"
            )
        frame = pd.DataFrame(
            {
                "Datetime": sample.Datetime.to_numpy(),
                "rotation": number,
                "monetary": pure,
                "information": information,
                "raw_target": data[:, 0],
                "equity": data[:, 1],
                "representative": number == len(chosen) // 2,
            }
        )
        shock_frames.append(frame)
        diagnostics.append(
            {
                "rotation": number,
                "theta_radians": theta,
                "monetary_rate_loading": impact[0, 0],
                "monetary_equity_loading": impact[1, 0],
                "information_rate_loading": impact[0, 1],
                "information_equity_loading": impact[1, 1],
                "n_events": len(sample),
                "admissible_unique_rotations": len(candidates),
                "interpretation": "IDENTIFIED_UNDER_MAINTAINED_TWO_SHOCK_SIGN_RESTRICTIONS",
            }
        )
    return pd.concat(shock_frames, ignore_index=True), pd.DataFrame(diagnostics)


def hac_cross(a: np.ndarray, b: np.ndarray, lags: int) -> float:
    result = float(a @ b)
    for lag in range(1, min(lags, len(a) - 1) + 1):
        result += (1 - lag / (lags + 1)) * float(
            a[lag:] @ b[:-lag] + b[lag:] @ a[:-lag]
        )
    return result


def iv_estimate(
    y: np.ndarray,
    d: np.ndarray,
    z: np.ndarray,
    w: np.ndarray,
    lags: int,
    grid: np.ndarray,
) -> dict:
    """Residualised just-identified 2SLS, HAC first stage and AR grid inversion.

    y is cumulative log change times 100; d is policy-rate change in percentage
    points. Coefficient units are outcome percent per 100bp policy change.
    """
    y, d, z = [np.asarray(a, dtype=float) for a in (y, d, z)]
    w = np.asarray(w, dtype=float)
    n = len(y)
    if n <= w.shape[1] + 8 or np.linalg.matrix_rank(w) < w.shape[1]:
        raise ValueError("Insufficient or singular IV controls")
    if not all(np.isfinite(a).all() for a in (y, d, z, w)):
        raise ValueError("Nonfinite IV input")
    residual = lambda a: a - w @ np.linalg.lstsq(w, a, rcond=None)[0]
    yr, dr, zr = map(residual, (y, d, z))
    zz = float(zr @ zr)
    zd = float(zr @ dr)
    zy = float(zr @ yr)
    if zz < 1e-14:
        raise ValueError("Instrument has no residual variation")
    df = n - w.shape[1] - 1
    adjust = n / df
    critical = student_t.ppf(0.975, df)
    first = zd / zz
    v = dr - first * zr
    first_var = max(hac_cross(zr * v, zr * v, lags) * adjust / (zz * zz), 0)
    first_f = first * first / first_var if first_var > 1e-25 else float("inf")
    if abs(zd) < 1e-12:
        beta, se = float("nan"), float("nan")
    else:
        beta = zy / zd
        u = yr - beta * dr
        se = np.sqrt(max(hac_cross(zr * u, zr * u, lags) * adjust / (zd * zd), 0))
    # Invert the reduced-form test at every grid value; valid under weak
    # relevance subject to HAC asymptotics and the maintained exclusion.
    ay = zr * (yr - zr * zy / zz)
    ad = zr * (dr - zr * zd / zz)
    variance = (
        (
            hac_cross(ay, ay, lags)
            - 2 * grid * hac_cross(ay, ad, lags)
            + grid**2 * hac_cross(ad, ad, lags)
        )
        * adjust
        / (zz * zz)
    )
    coefficient = (zy - grid * zd) / zz
    stat = np.divide(
        coefficient**2, variance, out=np.full_like(grid, np.inf), where=variance > 1e-25
    )
    stat[(np.abs(coefficient) < 1e-12) & (variance <= 1e-25)] = 0
    accepted = stat <= critical**2
    segments = []
    start = None
    for i, accept in enumerate(accepted):
        if accept and start is None:
            start = i
        if start is not None and (not accept or i == len(grid) - 1):
            end = i if accept else i - 1
            segments.append(
                {
                    "lower": float(grid[start]),
                    "upper": float(grid[end]),
                    "left_grid_boundary": start == 0,
                    "right_grid_boundary": end == len(grid) - 1,
                }
            )
            start = None
    reduced_form = zy / zz
    reduced_u = yr - reduced_form * zr
    reduced_se = np.sqrt(
        max(hac_cross(zr * reduced_u, zr * reduced_u, lags) * adjust / (zz * zz), 0)
    )
    return {
        "structural_lp_per_25bp": 0.25 * reduced_form,
        "structural_lp_25bp_lower95": 0.25 * (reduced_form - critical * reduced_se),
        "structural_lp_25bp_upper95": 0.25 * (reduced_form + critical * reduced_se),
        "coefficient": beta,
        "hac_se": se,
        "lower95": beta - critical * se,
        "upper95": beta + critical * se,
        "first_stage_coefficient": first,
        "first_stage_robust_f": first_f,
        "reduced_form": zy / zz,
        "n": n,
        "hac_lags": lags,
        "ar95_segments": json.dumps(segments),
        "ar_grid_boundary_touched": bool(accepted[0] or accepted[-1]),
        "ar_grid_accepted_points": int(accepted.sum()),
        "weak_iv_flag": bool(first_f < 10),
        "identification": "CAUSAL_ONLY_UNDER_STATED_EXOGENEITY_EXCLUSION_AND_SIGN_ASSUMPTIONS",
    }


def estimate_transmission(
    levels: pd.DataFrame, bank: pd.DataFrame, shocks: pd.DataFrame, config: dict
) -> tuple[pd.DataFrame, pd.DataFrame]:
    values = {}
    for key in ("cpi_index", "gdp_level"):
        f = levels[levels.series == key].sort_values("period")
        frequency = "M" if key == "cpi_index" else "Q"
        series = pd.Series(
            f.value.to_numpy(), index=pd.PeriodIndex(f.period, freq=frequency)
        )
        if key == "cpi_index":
            grouped = series.groupby(series.index.asfreq("Q"))
            series = grouped.mean().where(grouped.count() == 3).dropna()
        values[key] = 100 * np.log(series)
    b = bank.copy()
    b.index = pd.DatetimeIndex(b.date).to_period("Q")
    rate = b.groupby(level=0).rate.mean().rename("policy_rate")
    base = pd.concat(
        [
            values["gdp_level"].rename("log_gdp"),
            values["cpi_index"].rename("log_cpi"),
            rate,
        ],
        axis=1,
    ).sort_index()
    base = base.reindex(pd.period_range(base.index.min(), base.index.max(), freq="Q"))
    base["policy_change"] = base.policy_rate.diff()
    base["growth_lag1"] = base.log_gdp.diff().shift(1)
    base["growth_lag2"] = base.log_gdp.diff().shift(2)
    base["inflation_lag1"] = base.log_cpi.diff().shift(1)
    base["inflation_lag2"] = base.log_cpi.diff().shift(2)
    base["rate_lag"] = base.policy_rate.shift(1)
    grid = np.arange(
        config["ar_grid_min"],
        config["ar_grid_max"] + config["ar_grid_step"] / 2,
        config["ar_grid_step"],
    )
    results = []
    placebos = []
    for rotation, g in shocks.groupby("rotation"):
        g = g.copy()
        g.index = (
            pd.to_datetime(g.Datetime, utc=True).dt.tz_localize(None).dt.to_period("Q")
        )
        aggregate = g.groupby(level=0)[["monetary", "information"]].sum()
        span = pd.period_range(
            aggregate.index.min() + 1, aggregate.index.max() - 1, freq="Q"
        )
        aggregate = aggregate.loc[span.min() : span.max()]
        aggregate = aggregate.reindex(span, fill_value=0)
        merged = base.join(aggregate, how="inner")
        controls = [
            "growth_lag1",
            "growth_lag2",
            "inflation_lag1",
            "inflation_lag2",
            "rate_lag",
            "information",
        ]
        for outcome, column in [
            ("real_gdp", "log_gdp"),
            ("consumer_prices", "log_cpi"),
        ]:
            for horizon in range(config["causal_horizons_quarters"] + 1):
                merged["outcome"] = base[column].shift(-horizon) - base[column].shift(1)
                sample = merged[
                    ["outcome", "policy_change", "monetary", *controls]
                ].dropna()
                season = pd.get_dummies(
                    sample.index.quarter, drop_first=True, dtype=float
                ).to_numpy()
                w = np.column_stack(
                    [np.ones(len(sample)), sample[controls].to_numpy(), season]
                )
                estimate = iv_estimate(
                    sample.outcome.to_numpy(),
                    sample.policy_change.to_numpy(),
                    sample.monetary.to_numpy(),
                    w,
                    horizon + 1,
                    grid,
                )
                results.append(
                    {
                        "rotation": rotation,
                        "representative": bool(g.representative.iloc[0]),
                        "outcome": outcome,
                        "horizon_quarters": horizon,
                        **estimate,
                    }
                )
            if bool(g.representative.iloc[0]):
                # Non-overlapping lead outcome: not mechanically equal to one
                # of the included lag-1/lag-2 macro control columns.
                merged["outcome"] = base[column].shift(3) - base[column].shift(4)
                sample = merged[
                    ["outcome", "policy_change", "monetary", *controls]
                ].dropna()
                season = pd.get_dummies(
                    sample.index.quarter, drop_first=True, dtype=float
                ).to_numpy()
                w = np.column_stack(
                    [np.ones(len(sample)), sample[controls].to_numpy(), season]
                )
                placebos.append(
                    {
                        "outcome": outcome,
                        "lead_quarters": 3,
                        **iv_estimate(
                            sample.outcome.to_numpy(),
                            sample.policy_change.to_numpy(),
                            sample.monetary.to_numpy(),
                            w,
                            2,
                            grid,
                        ),
                    }
                )
    return pd.DataFrame(results), pd.DataFrame(placebos)
