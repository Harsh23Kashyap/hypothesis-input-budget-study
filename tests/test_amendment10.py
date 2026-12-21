"""AMENDMENT-10 checks on synthetic inputs and on the seed and command rules."""
import importlib.util
import os
import random

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(PKG, "scripts", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_intervals():
    an = load("analyze_amendment10")
    lo, hi = an.wilson(97, 400)
    assert abs(lo - 0.2030) < 5e-4 and abs(hi - 0.2873) < 5e-4
    assert abs(an.Z_BONF - 3.4029) < 1e-3
    d, lo, hi = an.newcombe_paired(10, 0, 0, 30, an.Z_BONF)
    assert d == 0 and lo < 0 < hi
    d, lo, hi = an.newcombe_paired(0, 40, 0, 0, an.Z_BONF)
    assert d == 1 and lo > 0
    assert abs(an.cp_upper_one_sided(40) - 0.0722) < 1e-3


def test_expected_kills_and_pairs():
    an = load("analyze_amendment10")
    mat = {0: [0, 1, 0, 0], 1: [1, 1, 0, 0], 2: [1, 1, 1, None]}
    assert abs(an.expected_kills(mat, [1, 2], [1.0] * 4) - 1.5) < 1e-12
    assert an.paired_counts(mat[1], mat[0]) == (1, 1, 0, 2)
    assert an.paired_counts(mat[2], mat[0]) == (1, 2, 0, 0)


def test_same_ignores_time():
    an = load("analyze_amendment10")
    r = {"rc": 1, "test": {"totalcalls": 5, "validcount": 4, "foundidx": 3, "time": 1.0}}
    s = {"rc": 1, "test": {"totalcalls": 5, "validcount": 4, "foundidx": 3, "time": 2.0}}
    assert an.same(r, s)
    assert not an.same(r, dict(s, rc=0))


def test_quantiles_rule():
    an = load("analyze_amendment10")
    v = list(range(10000))
    random.Random(1).shuffle(v)
    assert an.quantiles(v) == [250, 9749]


def test_seed_and_command():
    rn = load("run_amendment10")
    assert rn.seed(2) == 38571920305601
    assert len({rn.seed(j) for j in range(1, 41)}) == 40
    cmd = rn.command(5)
    assert "a10_profile" in cmd and cmd[-1].endswith("test_hostnames_idn") and "--hypothesis-seed=5" in cmd
    suite = rn.command(5, suite=True)
    assert suite[-1] == "src/hyperlink/test" and "-rfE" in suite
    assert rn.N_PAIRS == 40 and rn.INDEXLESS == (109, 146, 508, 605)
