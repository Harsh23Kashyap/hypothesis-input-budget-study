"""Released-sweep check of hyperlink's test_hostnames_idn against its failures on unmutated hyperlink (run-8).

Usage: environment/.venv/bin/python -B scripts/check_released_idn_a5.py --out results/amendment-5-released-check.json
Authored diagnostic, post hoc, written before AMENDMENT-5 was sealed. Reads the released sweep, run-8 sessions
and results/amendment-5-mutant-locations.json; runs no session.
(1) the test's kill rate over hyperlink's 75 released ids against its unmutated failure rate in run-8;
(2) the found-index distribution of its released finds against run-8's failure times (two-sample KS);
(3) where the mutants it finds sit: the strategy module the test draws from, code that runs at import,
or a function body outside the strategy module that hostnames() never calls.
"""
import argparse
import ast
import csv
import json
import math
import os
import sys

import numpy as np
from scipy import stats

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.path.abspath(os.path.join(PKG, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "toolkit"))
from prt import integrity  # noqa: E402

SWEEP = os.path.join(ROOT, "cache", "src", "ucsd-salad__python-pbt-eval", "mutation-testing", "data", "param_sweep_times_df.csv")
TREE = os.path.join(ROOT, "cache", "src", "python-hyper__hyperlink@ec7d1726")
IDN = "src/hyperlink/test/test_hypothesis.py::TestHypothesisStrategies::test_hostnames_idn"
STRATEGY_FILE = "src/hyperlink/hypothesis.py"


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(100 * (c - h), 2), round(100 * (c + h), 2)]


def newcombe_unpaired(k1, n1, k2, n2):
    """Newcombe (1998) method 10 interval for p1 - p2, in points."""
    p1, p2 = k1 / n1, k2 / n2
    l1, u1 = (x / 100 for x in wilson(k1, n1))
    l2, u2 = (x / 100 for x in wilson(k2, n2))
    d = p1 - p2
    lo = d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2)
    hi = d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)
    return round(100 * d, 2), [round(100 * lo, 2), round(100 * hi, 2)]


def found(v):
    return v not in ("", "None", "nan")


def kind_of_line(rel, line):
    """'function' if the line sits inside a def body, else 'import-time' (module or class body)."""
    with open(os.path.join(TREE, rel)) as f:
        tree = ast.parse(f.read())
    inside = False
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.lineno <= line <= node.end_lineno:
            body_start = node.body[0].lineno
            if line >= body_start:
                inside = True
    return "function" if inside else "import-time"


def rate_block(ids, finds, base_k, base_n):
    k = sum(1 for i in ids if i in finds)
    n = len(ids)
    out = {"n": n, "found": k, "rate_pct": round(100 * k / n, 2) if n else None, "wilson95": wilson(k, n)}
    if n:
        d, ci = newcombe_unpaired(k, n, base_k, base_n)
        out["minus_unmutated_pp"] = d
        out["minus_unmutated_ci95"] = ci
        out["fisher_p_two_sided"] = float(stats.fisher_exact([[k, n - k], [base_k, base_n - base_k]])[1])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    locs_path = os.path.join(PKG, "results", "amendment-5-mutant-locations.json")
    run8_path = os.path.join(PKG, "results", "run-8", "sessions.jsonl")
    with open(locs_path) as f:
        locs = {m["mutation"]: m for m in json.load(f)["mutants"]}
    with open(SWEEP, newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["filename"] == "hyperlink"]
    by_id = {}
    for r in rows:
        by_id.setdefault(int(r["mutation"]), {})[r["test"]] = r
    ids = sorted(by_id)
    assert len(ids) == 75 and set(ids) == set(locs), "hyperlink ids differ between sweep and locations"

    finds = {}
    for i in ids:
        r = by_id[i].get(IDN)
        if r is not None and r["status"] == "Killed" and found(r["foundidx"]):
            finds[i] = int(float(r["foundidx"])) + 1
    killed_without_index = [i for i in ids if by_id[i].get(IDN) and by_id[i][IDN]["status"] == "Killed" and i not in finds]

    def earliest(i, skip=None):
        hits = [int(float(r["foundidx"])) + 1 for t, r in by_id[i].items()
                if t != skip and r["status"] == "Killed" and found(r["foundidx"])]
        return min(hits) if hits else None

    late = [i for i in ids if earliest(i) is not None and 100 < earliest(i) <= 500]
    late_only_idn = [i for i in late if earliest(i, skip=IDN) is None]
    late_idn_earliest = [i for i in late if i in finds and finds[i] == earliest(i)]

    with open(run8_path) as f:
        run8 = [json.loads(line) for line in f]
    ok = [r for r in run8 if r.get("rc") in (0, 1) and not r.get("missing") and "error" not in r]
    base_times = sorted(r["found_at"] for r in ok if r["found_at"] is not None)
    base_k, base_n = len(base_times), len(ok)

    rel_times = sorted(finds.values())
    ks = stats.ks_2samp(rel_times, base_times, alternative="two-sided", method="exact")
    late_only_times = sorted(finds[i] for i in late_only_idn)
    ks_late = stats.ks_2samp(late_only_times, [t for t in base_times if t > 100], alternative="two-sided", method="exact")

    groups = {"strategy module (hypothesis.py)": [], "import-time code outside it": [], "function bodies outside it": []}
    for i in ids:
        m = locs[i]
        if m["file"] == STRATEGY_FILE:
            groups["strategy module (hypothesis.py)"].append(i)
        elif kind_of_line(m["file"], m["line"]) == "import-time":
            groups["import-time code outside it"].append(i)
        else:
            groups["function bodies outside it"].append(i)

    per_find = [{"mutation": i, "found_at": finds[i], "file": locs[i]["file"], "line": locs[i]["line"],
                 "function": locs[i]["function"],
                 "group": next(g for g, v in groups.items() if i in v),
                 "late_only_via_idn": i in late_only_idn} for i in sorted(finds)]
    late_only_groups = {g: sum(1 for i in late_only_idn if i in v) for g, v in groups.items()}

    out = {
        "label": "authored diagnostic, post hoc, released-output replay plus run-8 sessions; written before AMENDMENT-5 was sealed",
        "inputs": {"sweep": integrity.sha256_file(SWEEP), "run-8 sessions": integrity.sha256_file(run8_path),
                   "mutant locations": integrity.sha256_file(locs_path)},
        "find_rule": "status == Killed and foundidx recorded; found_at = foundidx + 1 (the notebook rule)",
        "kill_rate": {"released": rate_block(ids, finds, base_k, base_n),
                      "killed_status_without_index": killed_without_index,
                      "unmutated_run8": {"n": base_n, "failed": base_k, "rate_pct": round(100 * base_k / base_n, 2),
                                         "wilson95": wilson(base_k, base_n)}},
        "found_at": {
            "released_finds": rel_times, "released_median": float(np.median(rel_times)),
            "released_after_100": sum(t > 100 for t in rel_times), "released_n": len(rel_times),
            "unmutated_median": float(np.median(base_times)), "unmutated_after_100": sum(t > 100 for t in base_times),
            "unmutated_n": len(base_times),
            "ks_all": {"statistic": round(float(ks.statistic), 4), "p": round(float(ks.pvalue), 4),
                       "samples": [len(rel_times), len(base_times)]},
            "ks_late_only_vs_unmutated_after_100": {"statistic": round(float(ks_late.statistic), 4), "p": round(float(ks_late.pvalue), 4),
                                                    "samples": [len(late_only_times), sum(t > 100 for t in base_times)]},
        },
        "late_finds": {"hyperlink_late": len(late), "idn_earliest": len(late_idn_earliest), "only_idn": len(late_only_idn),
                       "only_idn_ids": late_only_idn},
        "location": {"groups": {g: rate_block(v, finds, base_k, base_n) for g, v in groups.items()},
                     "late_only_idn_by_group": late_only_groups,
                     "rule": "strategy module = src/hyperlink/hypothesis.py, which holds hostnames() and every function it calls; "
                             "import-time = a module-level or class-body line elsewhere; function bodies = a line inside a def elsewhere. "
                             "hostnames(), hostname_labels(), idna_text() and idna_characters() call no hyperlink function outside "
                             "hypothesis.py (read from the source at ec7d1726), so a function-body mutant elsewhere is not on the test's call path."},
        "finds": per_find,
    }
    with integrity.open_new(os.path.join(PKG, args.out)) as f:
        json.dump(out, f, indent=1)
    print(json.dumps({k: out[k] for k in ("kill_rate", "late_finds")}, indent=1))
    print(json.dumps(out["found_at"]["ks_all"]), json.dumps(out["found_at"]["ks_late_only_vs_unmutated_after_100"]))
    print(json.dumps({g: {k: v[k] for k in ("n", "found", "rate_pct", "wilson95")} for g, v in out["location"]["groups"].items()}))
    print(json.dumps(late_only_groups))


if __name__ == "__main__":
    main()
