import numpy as np
import pandas as pd
import statsmodels.api as sm

from yc import forecast as F


def test_direct_matches_statsmodels():
    rng = np.random.default_rng(0)
    x = np.cumsum(rng.normal(size=(200, 1)), axis=0)
    t, h = 150, 12
    ols = sm.OLS(x[h:t + 1, 0], sm.add_constant(x[:t + 1 - h, 0])).fit()
    assert abs(F._direct(x, x, t, h)[0] - ols.params @ [1, x[t, 0]]) < 1e-10


def test_direct_uses_nothing_after_origin():
    rng = np.random.default_rng(1)
    x = rng.normal(size=(100, 2))
    y = x.copy()
    y[61:] = 1e6
    assert np.allclose(F._direct(x, x, 60, 6), F._direct(y, y, 60, 6))


def test_forward_flat_curve():
    Y = pd.DataFrame({m: [5.0] for m in range(1, 241)})
    assert np.allclose(F.forward(Y, 12, 120), 5.0)


def test_forward_two_point():
    Y = pd.DataFrame({12: [4.0], 24: [5.0]})
    assert np.allclose(F.forward(Y, 12, 12), 6.0)


def test_dm_sign():
    rng = np.random.default_rng(2)
    e = rng.normal(size=500)
    assert F.diebold_mariano(0.5 * e, e, 0) < -5
    assert F.diebold_mariano(e, 0.5 * e, 11) > 5
