"""AMENDMENT-11 checks on the binomial helpers and the corrected label inputs."""
import importlib.util
import math
import os

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(PKG, "scripts", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_binomial_helpers():
    an = load("analyze_amendment11")
    assert abs(sum(an.binom_pmf(k, 75, 0.3) for k in range(76)) - 1) < 1e-12
    assert abs(an.binom_tail(0, 75, 0.3) - 1) < 1e-12
    assert abs(an.binom_tail(75, 75, 0.5) - 0.5 ** 75) < 1e-30
    lo, hi = an.binom_central(100, 0.5)
    assert (lo, hi) == (40, 60)


def test_key_ignores_time():
    an = load("analyze_amendment11")
    r = {"rc": 0, "test": {"totalcalls": 1, "validcount": 1, "foundidx": None, "time": 0.1}}
    s = {"rc": 0, "test": {"totalcalls": 1, "validcount": 1, "foundidx": None, "time": 9.0}}
    assert an.key(r) == an.key(s)
    assert math.isclose(an.wilson(97, 400)[0], 0.2031, abs_tol=5e-4)
