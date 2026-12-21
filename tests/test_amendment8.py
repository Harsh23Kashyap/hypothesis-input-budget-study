"""AMENDMENT-8 checks on synthetic inputs and on the seed rules."""
import importlib.util
import os
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(PKG, "toolkit"))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(PKG, "scripts", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_wilson_and_newcombe():
    an = load("analyze_amendment8")
    lo, hi = an.wilson(97, 400)
    assert abs(lo - 0.2030) < 5e-4 and abs(hi - 0.2873) < 5e-4
    d, lo, hi = an.newcombe_paired(10, 0, 0, 10)
    assert d == 0 and lo < 0 < hi


def test_chain_summary():
    an = load("analyze_amendment8")
    rows = [{"chain": 1, "position": 1, "rc": 0, "found_at": None, "causes": []},
            {"chain": 1, "position": 2, "rc": 1, "found_at": 300, "causes": ["Domain too long"]},
            {"chain": 1, "position": 3, "rc": 1, "found_at": None, "missing": True, "causes": ["Domain too long"]}]
    (s,) = an.chain_summary(rows)
    assert (s["kills"], s["kills_with_index"], s["kills_without_index"], s["first_kill_position"]) == (2, 1, 1, 2)
    assert (s["kills_after_first"], s["without_index_after_first"]) == (1, 1)


def test_seed_rules():
    rn = load("run_amendment8")
    assert rn.default_seed(2) == 38571920305601
    seeds = {rn.chain_seed(c, m) for c in range(1, 11) for m in range(1, 76)}
    assert len(seeds) == 750
    cmd = rn.command(5)
    assert "a8_profile" in cmd and cmd[-1].endswith("test_hostnames_idn") and "--hypothesis-seed=5" in cmd
    assert not any(c.startswith("--hypothesis-seed") for c in rn.command())
