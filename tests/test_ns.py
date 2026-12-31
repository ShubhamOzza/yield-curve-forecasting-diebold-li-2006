import numpy as np
import pandas as pd

from yc import ns
from yc.config import load_targets


def test_loadings_limits():
    L = ns.loadings([1e-6, 1e8], 0.0609)
    assert np.allclose(L[0], [1, 1, 0], atol=1e-5)
    assert np.allclose(L[1], [1, 0, 0], atol=1e-5)


def test_identities_match_paper():
    tg = load_targets()
    L = ns.loadings([3, 24, 120], tg["lambda"]["value"])
    assert abs((L[2, 1] - L[0, 1]) - tg["slope_identity"]["b2"]) < 0.01
    assert abs((2 * L[1, 2] - L[0, 2] - L[2, 2]) - tg["curvature_identity"]["b3"]) < 0.01


def test_peak_inverse():
    assert abs(ns.curvature_peak(ns.lambda_for_peak(30.0)) - 30.0) < 1e-4


def test_fit_recovers_betas():
    mats = [3, 6, 12, 24, 36, 60, 120]
    true = np.array([[6.0, -2.0, 1.0], [4.0, 1.0, -0.5]])
    Y = pd.DataFrame(true @ ns.loadings(mats, 0.0609).T, columns=mats)
    B, resid = ns.fit(Y, 0.0609)
    assert np.allclose(B.to_numpy(), true)
    assert np.abs(resid.to_numpy()).max() < 1e-10
