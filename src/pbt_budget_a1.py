"""Amendment 1 (AMENDMENT-1.md): a Goel-Okumoto fit that cannot stop at a = n, and full-id test keys.

The sealed fit_go bounded log a below at log n and ran L-BFGS-B on (log a, log b). At cutoff 50 it
stopped on that bound (a = 84 = n) short of the optimum. For fixed b the maximum-likelihood a is
n / (1 - exp(-b T)), which is always above n, so a is profiled out and only log b is searched.
install() swaps the fit into the sealed module; nothing else in pbt_budget changes.
"""
import math

import numpy as np
from scipy import optimize

import pbt_budget as pb

LOG_B_BOUNDS = (-15.0, 3.0)
LOG_B_GRID = np.linspace(LOG_B_BOUNDS[0], LOG_B_BOUNDS[1], 361)


def go_profile_nll(log_b, n, sum_j, horizon):
    """Negative log-likelihood of the NHPP mean a(1 - exp(-b t)) with a set to its maximiser for this b."""
    b = math.exp(log_b)
    a = n / -math.expm1(-b * horizon)
    return -(n * math.log(a) + n * log_b - b * sum_j) + n


def fit_go(t_found, cutoff):
    jt = t_found[t_found >= 2] - 1
    n = len(jt)
    if n == 0:
        # no detection after input 1: the likelihood is maximised as a -> 0, which predicts 0 additions
        return {"model": "goel_okumoto", "a": 0.0, "b": 1.0, "nll": 0.0, "profiled": True, "at_bound": False}
    horizon, sum_j = cutoff - 1, float(np.sum(jt))

    def f(x):
        return go_profile_nll(float(np.ravel(x)[0]), n, sum_j, horizon)

    x0 = LOG_B_GRID[int(np.argmin([f(x) for x in LOG_B_GRID]))]
    r = optimize.minimize(f, [x0], method="L-BFGS-B", bounds=[LOG_B_BOUNDS], options={"ftol": 1e-15, "gtol": 1e-12})
    log_b = float(r.x[0])
    b = math.exp(log_b)
    a = n / -math.expm1(-b * horizon)
    at_bound = bool(np.isclose(log_b, LOG_B_BOUNDS[0]) or np.isclose(log_b, LOG_B_BOUNDS[1]))
    return {"model": "goel_okumoto", "a": float(a), "b": float(b), "nll": float(r.fun), "profiled": True, "at_bound": at_bound}


def loto_key(project, test):
    """Leave-one-test-out key: the full pytest id, so same-named functions in different files stay apart."""
    return f"{project}::{test}"


def install():
    pb.fit_go = fit_go
    return pb
