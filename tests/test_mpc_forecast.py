import numpy as np
import pandas as pd
import pytest
from test_term_models import synthetic_ois

from policy_gap.mpc_forecast import (
    block_test,
    design,
    implied_change,
    predict,
    scenario,
)
from policy_gap.term_models import Curves


def test_implied_step_respects_sonia_publication_lag():
    curves = Curves(synthetic_ois(100))
    dates = curves.dates
    bank = pd.Series(3.0, index=dates)
    sonia = bank - 0.05
    args = [curves, bank, sonia, dates[69], dates[75], dates[70]]
    priced = implied_change(*args)
    sonia.iloc[69:] += 1
    assert implied_change(*args) == priced
    sonia.iloc[48:69] += 0.1
    assert implied_change(*args) < priced - 10
    with pytest.raises(ValueError):
        implied_change(*args[:-1], dates[69])


def test_reflection_and_calibration():
    base, x = design(20, 0.25, 1)
    negative, reverse = design(-20, -0.25, -1)
    np.testing.assert_allclose(base[::-1], negative)
    np.testing.assert_allclose(x[::-1], reverse)
    assert min(base) > 0
    empty, freq = predict([], base, x)
    np.testing.assert_allclose(base, empty)
    np.testing.assert_allclose(freq, 1 / 3)
    fitted, freq = predict([(base, x, 1)] * 10, base, x)
    assert freq[1] == pytest.approx(11 / 13)
    assert fitted[1] > empty[1] and fitted.sum() == pytest.approx(1)


def test_future_votes_and_fixings_cannot_rewrite_prediction():
    curves = Curves(synthetic_ois(100))
    dates = curves.dates
    bank = pd.Series(2.0, index=dates)
    sonia = bank - 0.03
    votes = pd.DataFrame(
        {"dissent": [0.1, -0.1], "decision": [1, -1]}, index=dates[[40, 80]]
    )
    args = (curves, bank, sonia, votes, [], dates[69], dates[80], dates[70])
    row = scenario(*args)[0]
    votes.iloc[-1] = [0.4, 1]
    bank.iloc[71:] += 1
    sonia.iloc[71:] += 1
    assert row == scenario(*args)[0]


def test_block_test_retains_ties_and_penalises_multiple_tests():
    assert block_test(np.zeros(64)) == 1
    assert block_test(np.ones(64)) == pytest.approx(4 / 10001)
