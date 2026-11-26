"""Illustrative calibrated policy loss; conditional scenarios, not estimated welfare."""

from __future__ import annotations

from itertools import product

import numpy as np
import pandas as pd
from scipy.optimize import minimize


def simulate_policy(
    rates: np.ndarray, inflation: float, gap: float, previous: float, assumptions: dict
) -> tuple:
    """Backward-looking reduced-form IS/Phillips scenario recursion.

    Rates, inflation and gaps are percentage units, periods are quarters. This is
    a deliberately transparent conditional model, not a solved rational-
    expectations New Keynesian model or an identified empirical transmission.
    """
    pi, x, old = float(inflation), float(gap), float(previous)
    rows, loss = [], 0.0
    for k, rate in enumerate(np.asarray(rates, float)):
        lag = assumptions["transmission_lag_quarters"]
        effective = rates[k - lag] if k >= lag else previous
        demand = assumptions["demand_shock"] * assumptions["shock_persistence"] ** k
        supply = assumptions["supply_shock"] * assumptions["shock_persistence"] ** k
        next_x = (
            assumptions["rho_x"] * x
            - assumptions["sigma"] * (effective - pi - assumptions["rstar"])
            + demand
        )
        next_pi = (
            2 + assumptions["rho_pi"] * (pi - 2) + assumptions["kappa"] * x + supply
        )
        component = (
            (next_pi - 2) ** 2
            + assumptions["lambda_output"] * next_x**2
            + assumptions["gamma_smoothing"] * (rate - old) ** 2
        )
        loss += assumptions["beta"] ** k * component
        rows.append(
            {
                "quarter": k + 1,
                "policy_rate_pct": float(rate),
                "inflation_pct": float(next_pi),
                "assumed_output_gap_pct": float(next_x),
                "discounted_loss": assumptions["beta"] ** k * component,
            }
        )
        pi, x, old = float(next_pi), float(next_x), float(rate)
    return float(loss), rows


def optimise_policy(
    inflation: float, gap: float, previous: float, assumptions: dict, horizon: int = 12
) -> tuple:
    # Fixed bounds and horizon. Tail steps are retained; do not report a unique
    # unconstrained infinite-horizon optimum from this finite calibrated problem.
    objective = lambda z: simulate_policy(z, inflation, gap, previous, assumptions)[0]
    fit = minimize(
        objective,
        np.full(horizon, previous),
        method="L-BFGS-B",
        bounds=[(0, 15)] * horizon,
        options={"ftol": 1e-11, "maxiter": 1000},
    )
    if not fit.success or not np.isfinite(fit.fun):
        raise ValueError(f"Illustrative policy optimisation failed: {fit.message}")
    return fit.x, float(fit.fun)


def feedback_rule(
    inflation: float, gap: float, previous: float, assumptions: dict, name: str
) -> np.ndarray:
    rates: list[float] = []
    pi, x, last = inflation, gap, previous
    for _ in range(12):
        if name == "forward_taylor":
            _, preview = simulate_policy(
                np.array([*rates, last]), inflation, gap, previous, assumptions
            )
            pi_used, x_used = (
                preview[-1]["inflation_pct"],
                preview[-1]["assumed_output_gap_pct"],
            )
        else:
            pi_used, x_used = pi, x
        target = assumptions["rstar"] + pi_used + 0.5 * (pi_used - 2) + 0.5 * x_used
        rate = 0.8 * last + 0.2 * target if name == "smoothed_taylor" else target
        rates.append(float(np.clip(rate, 0, 15)))
        _, trajectory = simulate_policy(
            np.array(rates), inflation, gap, previous, assumptions
        )
        pi, x, last = (
            trajectory[-1]["inflation_pct"],
            trajectory[-1]["assumed_output_gap_pct"],
            rates[-1],
        )
    return np.array(rates)


def policy_loss_study(
    current: pd.DataFrame, bank_rate: float
) -> dict[str, pd.DataFrame]:
    inflation = float(current.set_index("series").loc["cpi", "value"])
    output, summaries = [], []
    scenarios = {
        "base": (0.0, 0.0, 0.0),
        "supply_inflation": (0.0, 0.6, -1.0),
        "demand_downturn": (-0.6, -0.15, -1.0),
        "financial_stress": (-1.0, 0.0, -2.0),
    }
    for (scenario, (demand, supply, gap)), rstar, weights, lag, persistence in product(
        scenarios.items(),
        (0.0, 1.0, 2.0),
        ((0.25, 0.1), (1.0, 0.5), (2.0, 2.0)),
        (0, 1, 2),
        (0.5, 0.85),
    ):
        a = {
            "rstar": rstar,
            "lambda_output": weights[0],
            "gamma_smoothing": weights[1],
            "transmission_lag_quarters": lag,
            "shock_persistence": persistence,
            "demand_shock": demand,
            "supply_shock": supply,
            "rho_x": 0.7,
            "rho_pi": 0.7,
            "sigma": 0.2,
            "kappa": 0.15,
            "beta": 0.99,
        }
        rates, optimum = optimise_policy(inflation, gap, bank_rate, a)
        alternatives = {
            "conditional_loss_minimiser": rates,
            "unchanged": np.full(12, bank_rate),
            **{
                name: feedback_rule(inflation, gap, bank_rate, a, name)
                for name in ("conventional_taylor", "smoothed_taylor", "forward_taylor")
            },
        }
        scenario_id = len(summaries) // len(alternatives)
        for name, path in alternatives.items():
            loss, trajectory = simulate_policy(path, inflation, gap, bank_rate, a)
            summaries.append(
                {
                    "scenario_id": scenario_id,
                    "scenario": scenario,
                    "rule": name,
                    **a,
                    "initial_inflation_pct": inflation,
                    "initial_gap_assumed": gap,
                    "initial_bank_rate_pct": bank_rate,
                    "loss_12_quarters": loss,
                    "first_rate_pct": path[0],
                    "rate_4q_pct": path[3],
                    "minimiser_loss": optimum,
                    "loss_excess_over_conditional_minimum": loss - optimum,
                    "interpretation": "CALIBRATED_SCENARIO_NOT_ESTIMATED_CAUSAL_WELFARE",
                }
            )
            for row in trajectory:
                output.append(
                    {
                        "scenario_id": scenario_id,
                        "scenario": scenario,
                        "rule": name,
                        **row,
                    }
                )
    return {
        "normative_loss_sensitivity": pd.DataFrame(summaries),
        "normative_loss_paths": pd.DataFrame(output),
    }
