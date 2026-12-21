"""AMENDMENT-4 unit tests on synthetic inputs only (no run-8 output, no refit of real data)."""
import importlib.util
import os
import sys

import pandas as pd

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(PKG, "scripts"))
sys.path.insert(0, os.path.join(PKG, "src"))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(PKG, "scripts", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


an4 = load("analyze_amendment4")


def test_wilson_known_values():
    w = an4.wilson(5, 20)
    assert abs(w["lo"] - 0.1119) < 1e-3 and abs(w["hi"] - 0.4687) < 1e-3
    w0 = an4.wilson(0, 200)
    assert abs(w0["lo"]) < 1e-12 and abs(w0["hi"] - 0.01884) < 1e-4


def test_seed_rule_distinct_from_amendment3():
    run4 = load("run_amendment4")
    import pbt_a3 as a3
    seeds = {run4.session_seed(i) for i in range(1, 401)}
    assert len(seeds) == 400
    old = {a3.session_seed("hyperlink", "baseline", r) for r in range(1, 21)}
    assert not seeds & old


def test_drop_idn_only_hyperlink_idn_rows():
    df = pd.DataFrame({"filename": ["hyperlink", "hyperlink", "hpack"], "test": [an4.IDN, "x", an4.IDN]})
    out = an4.drop_idn(df)
    assert list(out["test"]) == ["x", an4.IDN]


def test_e1_without_failures_reads_no_receipt():
    rows = [{"name": f"s{i}", "index": i, "rc": 0, "timed_out": False, "missing": False, "found_at": None,
             "test": {"validcount": 500, "foundidx": None}} for i in range(200)]
    e1, e2 = an4.e1_e2(rows)
    assert e1["failures"] == 0 and e1["rate"]["n"] == 200
    assert e1["labels"]["flaky_on_unmutated"] == "not confirmed" and e2["label"] == "no failure"


def test_exception_and_hostname_parse():
    text = ("E           idna.core.IDNAError: Domain too long\n"
            "E           AssertionError: Invalid IDN host name: 'x'\n"
            "E               hostname='éa.b',\n")
    assert an4.EXC.findall(text)[0] == ("idna.core.IDNAError", "Domain too long")
    assert an4.HOST.search(text).group(1).strip() == "'éa.b'"
    lens = an4.a_label_lengths("éa.b")
    assert lens["labels"] == 2 and lens["approx_ascii_bytes"] == len("xn--a-9fa.b")


def test_s1_synthetic():
    IDN = an4.IDN
    rows = []
    for m in range(10):
        for r in range(4):
            hit = (m + r) % 4 == 0
            rows.append({"phase": "replicate", "project": "hyperlink", "mutation": m, "run": r, "rc": 1 if hit else 0,
                         "tests": {IDN: {"foundidx": 200 if hit else None}, "other": {"foundidx": None}}})
    e1 = {"rate": an4.wilson(50, 200)}
    out = an4.s1(rows, e1, b=500)
    assert out["sessions"] == 40 and out["idn_failures"] == 10 and out["idn_failures_after_100"] == 10
    assert out["label"] == "consistent with the unmutated rate"
