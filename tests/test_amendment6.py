"""AMENDMENT-6 unit tests on synthetic inputs only (no run-10 output)."""
import importlib.util
import os
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(PKG, "src"))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(PKG, "scripts", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


an6 = load("analyze_amendment6")
r6 = load("run_amendment6")
T = "test/test_hpack.py::TestDictToIterable::test_ordering_applies_to_encoding"
U = "src/hyperlink/test/test_hypothesis.py::TestHypothesisStrategies::test_decoded_urls"


def row(phase, project, arm, m, j, tests, rc=0):
    return {"phase": phase, "project": project, "arm": arm, "mutation": m, "pair": j, "rc": rc, "timed_out": False,
            "missing": [], "tests_run": list(tests), "name": f"{phase}-{arm}-{m}-{j}",
            "tests": {t: {"totalcalls": 500, "validcount": 500, "foundidx": f} for t, f in tests.items()}}


def test_seed_rules_are_new_and_distinct():
    a5 = r6.a5
    seeds = {r6.audit_seed(p, k) for p in ("hpack", "hyperlink") for k in range(1, 301)}
    seeds |= {r6.control_seed(j) for j in range(1, 21)}
    old = {a5.pair_seed(m, j) for m in range(1, 1200) for j in range(1, 21)}
    assert len(seeds) == 620 and not seeds & old


def test_trace_jobs_count():
    ids = list(range(1, 76)) + []
    ids = sorted(set(ids) | set(r6.LATE_ONLY_21))
    jobs = r6.trace_jobs(ids)
    assert len(jobs) == len(ids) + 19 * 21


def test_triggered_needs_a_failure_and_a_late_find():
    audit = [row("audit", "hpack", "wt", None, 1, {T: None, "x": 3}), row("audit", "hpack", "wt", None, 2, {T: 40, "x": None})]
    assert r6.triggered(audit, "hpack", {T: [5, 3]}) == {T: [3, 5]}
    assert r6.triggered(audit[:1], "hpack", {T: [5]}) == {}


def test_endpoint_counts_finds_on_failing_tests_only():
    audit = {"hpack": {"tests": {T: {"failures": 2, "sessions": 300, "wilson_95_pct": [0.2, 2.4], "fails_on_unmutated": True}}},
             "hyperlink": {"tests": {U: {"failures": 0, "sessions": 300, "wilson_95_pct": [0.0, 1.3], "fails_on_unmutated": False}}}}
    e = an6.endpoint(audit, {T: list(range(22)), U: [1, 2, 3]})
    assert e["E"] == 22 and e["of"] == 25 and e["unrun"] == 0


def test_endpoint_marks_unaudited_test_unrun():
    e = an6.endpoint({"hpack": {"tests": {}}}, {U: [1, 2, 3]})
    assert e["E"] == 0 and e["unrun"] == 3


def test_paired_summary_deterministic_kill():
    rows = []
    for j in range(1, 21):
        rows += [row("control", "hyperlink", "wt", 0, j, {an6.IDN: None}), row("control", "hyperlink", "mutant", 0, j, {an6.IDN: 0})]
    c = an6.control_block(rows)
    assert c["mutant_fails"] == 20 and c["b_mutant_only"] == 20 and c["attributable"] and c["passes"]
    assert c["mutant_found_at_values"] == [1]


def test_paired_summary_identical_arms_not_attributable():
    rows = []
    for j in range(1, 21):
        f = 100 if j <= 5 else None
        rows += [row("paired", "hpack", "wt", 7, j, {T: f}), row("paired", "hpack", "mutant", 7, j, {T: f})]
    s = an6.paired_summary(an6.pairs_table(rows, T))["7"]
    assert s["identical"] == 20 and s["excess_pct"] == 0 and not s["attributable"]


def test_audit_block_wilson_zero():
    rows = [row("audit", "hpack", "wt", None, k, {T: None}) for k in range(1, 301)]
    a = an6.audit_block(rows, {"hpack": [T]})["hpack"]["tests"][T]
    assert a["failures"] == 0 and a["wilson_95_pct"][0] == 0 and 1.2 < a["wilson_95_pct"][1] < 1.3


def test_control_source_changes_one_line():
    tree = r6.a3.PROJECTS["hyperlink"]["tree"]
    with open(os.path.join(tree, r6.CONTROL_FILE)) as f:
        before = f.read()
    after = r6.control_source(tree)
    diff = [(x, y) for x, y in zip(before.splitlines(), after.splitlines()) if x != y]
    assert len(diff) == 1 and '".."' in diff[0][1]
