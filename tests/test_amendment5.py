"""AMENDMENT-5 unit tests on synthetic inputs only (no run-9 output)."""
import hashlib
import importlib.util
import os
import sys

import pytest

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(PKG, "src"))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(PKG, "scripts", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


an5 = load("analyze_amendment5")


def test_newcombe_paired_no_discordance_contains_zero():
    d, lo, hi = an5.newcombe_paired(5, 0, 0, 15)
    assert d == 0 and lo < 0 < hi


def test_newcombe_paired_swap_mirrors():
    d1, lo1, hi1 = an5.newcombe_paired(4, 7, 1, 8)
    d2, lo2, hi2 = an5.newcombe_paired(4, 1, 7, 8)
    assert d1 == pytest.approx(-d2) and lo1 == pytest.approx(-hi2) and hi1 == pytest.approx(-lo2)


def test_newcombe_paired_deterministic_kill_is_attributable():
    d, lo, hi = an5.newcombe_paired(5, 15, 0, 0)
    assert d == pytest.approx(0.75) and lo > 0.4


def test_newcombe_paired_monotone_in_mutant_only_pairs():
    lows = [an5.newcombe_paired(5, b, 0, 15 - b)[1] for b in range(0, 16)]
    assert all(x < y for x, y in zip(lows, lows[1:]))


def test_smallest_attributable_b_with_a5_c0():
    smallest = next(b for b in range(0, 16) if an5.newcombe_paired(5, b, 0, 15 - b)[1] > 0)
    assert 2 <= smallest <= 5


def test_newcombe_unpaired_contains_difference():
    d, lo, hi = an5.newcombe_unpaired(30, 100, 20, 100)
    assert lo < d < hi and d == pytest.approx(0.1)


def test_seed_rule_distinct_and_shared_by_both_arms():
    run5 = load("run_amendment5")
    jobs = run5.build_jobs([18, 117, 258], 20)
    assert len(jobs) == 3 * 20 * 2
    by_pair = {}
    for j in jobs:
        by_pair.setdefault((j["mutation"], j["pair"]), set()).add(j["seed"])
    assert all(len(s) == 1 for s in by_pair.values())
    seeds = {next(iter(s)) for s in by_pair.values()}
    assert len(seeds) == 60
    old4 = {int(hashlib.sha256(f"amendment-4:hyperlink:idn-baseline:{i}".encode()).hexdigest()[:12], 16) for i in range(1, 401)}
    import pbt_a3 as a3
    old3 = {a3.session_seed("hyperlink", m, r) for m in (18, 117, 258) for r in range(1, 21)}
    assert not seeds & old4 and not seeds & old3


def test_jobs_seed_major_and_wt_first():
    run5 = load("run_amendment5")
    jobs = run5.build_jobs([1, 2], 3)
    assert [(j["pair"], j["mutation"], j["arm"]) for j in jobs[:4]] == [(1, 1, "wt"), (1, 1, "mutant"), (1, 2, "wt"), (1, 2, "mutant")]


def row(arm, m, j, found_at, rc=None, calls=500, valid=500):
    fi = None if found_at is None else found_at - 1
    return {"arm": arm, "mutation": m, "pair": j, "seed": 1000 * m + j, "rc": (1 if found_at else 0) if rc is None else rc,
            "timed_out": False, "missing": False, "found_at": found_at,
            "test": {"totalcalls": calls, "validcount": valid, "foundidx": fi, "time": 1.0}}


def test_per_mutant_counts_and_identity():
    rows = []
    for j in range(1, 21):
        wt = 250 if j <= 5 else None
        rows += [row("wt", 7, j, wt), row("mutant", 7, j, wt)]
        rows += [row("wt", 8, j, wt), row("mutant", 8, j, 50)]
    res = an5.per_mutant(an5.pairs_of(rows), [7, 8])
    assert res[7]["identical_pairs"] == 20 and not res[7]["reached"] and not res[7]["attributable"]
    assert res[7]["excess_pp"] == 0
    assert res[8]["a_both"] == 5 and res[8]["b_mutant_only"] == 15 and res[8]["attributable"]
    assert res[8]["excess_within_100_pp"] == 100.0


def test_mutant_session_error_drops_pair():
    rows = [row("wt", 9, 1, None), dict(row("mutant", 9, 1, None), rc=2, missing=True, test=None)]
    res = an5.per_mutant(an5.pairs_of(rows), [9])
    assert res[9]["pairs_valid"] == 0 and res[9]["mutant_not_ok"] == 1 and res[9]["attributable"] is None


def test_pairs_reject_seed_mismatch_and_duplicates():
    a, b = row("wt", 3, 1, None), row("mutant", 3, 1, None)
    b["seed"] += 1
    with pytest.raises(ValueError):
        an5.pairs_of([a, b])
    with pytest.raises(ValueError):
        an5.pairs_of([row("wt", 3, 1, None), row("wt", 3, 1, None)])


def test_label_thresholds():
    assert an5.label_21(5) == "mostly not mutant-attributable"
    assert an5.label_21(6) == "mixed" and an5.label_21(15) == "mixed"
    assert an5.label_21(16) == "mostly mutant-attributable"


def test_pooled_interval_brackets_mean():
    res = {m: {"excess_pp": float(m)} for m in range(10)}
    p = an5.pooled(res, list(range(10)), b=2000)
    assert p["ci95"][0] <= p["mean_excess_pp"] <= p["ci95"][1]
