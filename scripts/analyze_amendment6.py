"""AMENDMENT-6 analysis of one run (sealed with AMENDMENT-6.md).

Usage: python -B scripts/analyze_amendment6.py --run run-10
Reads results/<run>/sessions.jsonl, results/run-9/sessions.jsonl and run-meta.json, results/amendment-6-prior-evidence.json
and results/amendment-5-released-check.json (location group of each released find); writes results/<run>/analysis.json (refuses to overwrite).
"""
import argparse
import importlib.util
import json
import os
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.path.abspath(os.path.join(PKG, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "toolkit"))
from prt import integrity  # noqa: E402

_spec = importlib.util.spec_from_file_location("analyze_amendment5", os.path.join(PKG, "scripts", "analyze_amendment5.py"))
an5 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(an5)

IDN = "src/hyperlink/test/test_hypothesis.py::TestHypothesisStrategies::test_hostnames_idn"
LATE_ONLY_21 = [18, 117, 258, 308, 324, 375, 388, 401, 415, 460, 471, 496, 597, 618, 625, 639, 834, 898, 948, 1008, 1083]


def pct(x):
    return None if x is None else round(100 * x, 2)


def wilson_pct(k, n):
    if n == 0:
        return [None, None]
    lo, hi = an5.wilson(k, n)
    return [pct(lo), pct(hi)]


def valid(r):
    return "error" not in r and not r.get("timed_out") and r.get("rc") in (0, 1) and not r.get("missing")


def stat(r, t):
    s = (r.get("tests") or {}).get(t)
    return None if s is None else (s["totalcalls"], s["validcount"], s["foundidx"])


def fails(r, t):
    s = (r.get("tests") or {}).get(t)
    return bool(s) and s.get("foundidx") is not None


def trace_block(rows, run9, meta9, groups):
    """Per mutant: did the mutated line run (import or test phase), was the mutated file the one loaded, and does the
    traced session repeat the run-9 mutant arm with the same seed."""
    r9 = {(r["mutation"], r["pair"]): r for r in run9 if r["arm"] == "mutant"}
    per = {}
    for r in rows:
        tr = r.get("trace") or {}
        p = per.setdefault(r["mutation"], {"sessions": 0, "valid": 0, "import_hit": 0, "test_hit": 0, "test_hits_total": 0,
                                           "file_is_mutant": 0, "module_loaded": 0, "same_as_run9": 0, "group": groups.get(r["mutation"])})
        p["sessions"] += 1
        if not valid(r) or not tr:
            continue
        p["valid"] += 1
        p["import_hit"] += tr["hits_import"] > 0
        p["test_hit"] += tr["hits_test"] > 0
        p["test_hits_total"] += tr["hits_test"]
        p["file_is_mutant"] += tr["file_sha256"] == meta9["mutant_source_sha256"][str(r["mutation"])]
        p["module_loaded"] += bool(tr["modules_from_path"])
        other = r9.get((r["mutation"], r["pair"]))
        p["same_as_run9"] += other is not None and other.get("test") is not None and \
            stat(r, IDN) == (other["test"]["totalcalls"], other["test"]["validcount"], other["test"]["foundidx"])
    by_group = {}
    for m, p in per.items():
        g = by_group.setdefault(p["group"], {"ids": 0, "line_ran_at_import": 0, "line_ran_in_test": 0, "line_never_ran": 0})
        g["ids"] += 1
        g["line_ran_at_import"] += p["import_hit"] > 0
        g["line_ran_in_test"] += p["test_hit"] > 0
        g["line_never_ran"] += p["import_hit"] == 0 and p["test_hit"] == 0
    late = {m: per[m] for m in LATE_ONLY_21 if m in per}
    return {"per_id": {str(m): v for m, v in sorted(per.items())}, "by_group": by_group,
            "sessions": len(rows), "valid": sum(p["valid"] for p in per.values()),
            "file_is_mutant": sum(p["file_is_mutant"] for p in per.values()),
            "module_loaded": sum(p["module_loaded"] for p in per.values()),
            "same_as_run9": sum(p["same_as_run9"] for p in per.values()),
            "late_only_21": {"ids": len(late), "line_ran_in_test_any": sum(p["test_hit"] > 0 for p in late.values()),
                             "line_ran_at_import_any": sum(p["import_hit"] > 0 for p in late.values()),
                             "line_never_ran": sum(p["import_hit"] == 0 and p["test_hit"] == 0 for p in late.values())},
            "id_117": per.get(117)}


def pairs_table(rows, test):
    arms = {}
    for r in rows:
        arms.setdefault((r["mutation"], r["pair"]), {})[r["arm"]] = r
    out = {}
    for (m, j), a in sorted(arms.items()):
        if "wt" not in a or "mutant" not in a or not (valid(a["wt"]) and valid(a["mutant"])):
            out.setdefault(m, []).append(None)
            continue
        out.setdefault(m, []).append({"wt": fails(a["wt"], test), "mutant": fails(a["mutant"], test),
                                      "identical": stat(a["wt"], test) == stat(a["mutant"], test),
                                      "mutant_found_at": None if not fails(a["mutant"], test) else a["mutant"]["tests"][test]["foundidx"] + 1})
    return out


def paired_summary(table):
    res = {}
    for m, ps in table.items():
        v = [p for p in ps if p]
        a = sum(p["wt"] and p["mutant"] for p in v)
        b = sum(p["mutant"] and not p["wt"] for p in v)
        c = sum(p["wt"] and not p["mutant"] for p in v)
        d = sum(not p["wt"] and not p["mutant"] for p in v)
        if not v:
            res[str(m)] = {"valid_pairs": 0}
            continue
        e, lo, hi = an5.newcombe_paired(a, b, c, d)
        res[str(m)] = {"valid_pairs": len(v), "a_both": a, "b_mutant_only": b, "c_wt_only": c, "d_neither": d,
                       "identical": sum(p["identical"] for p in v), "excess_pct": pct(e), "ci95_pct": [pct(lo), pct(hi)],
                       "attributable": lo > 0}
    return res


def control_block(rows):
    table = pairs_table(rows, IDN)
    s = paired_summary(table)[str(rows[0]["mutation"])] if rows else {}
    first = [p["mutant_found_at"] for ps in table.values() for p in ps if p and p["mutant"]]
    s["mutant_fails"] = sum(1 for ps in table.values() for p in ps if p and p["mutant"])
    s["mutant_found_at_values"] = sorted(set(first))
    s["passes"] = bool(s.get("valid_pairs") == 20 and s["mutant_fails"] == 20 and s.get("attributable"))
    return s


def audit_block(rows, tests):
    out = {}
    for project, ts in tests.items():
        prow = [r for r in rows if r["project"] == project]
        ok = [r for r in prow if valid(r)]
        per = {}
        for t in ts:
            k = sum(fails(r, t) for r in ok)
            within = sum(1 for r in ok if fails(r, t) and r["tests"][t]["foundidx"] + 1 <= 100)
            per[t] = {"failures": k, "sessions": len(ok), "rate_pct": pct(k / len(ok)) if ok else None,
                      "wilson_95_pct": wilson_pct(k, len(ok)), "failures_within_100": within,
                      "fails_on_unmutated": k > 0}
        out[project] = {"sessions": len(prow), "valid": len(ok), "tests": per}
    return out


def endpoint(audit, late_by_test):
    """E: of the 25 released late finds left without test_hostnames_idn, how many sit on a PBT that failed at least once
    on unmutated code in the audit. A PBT that was not audited (no valid session) leaves its finds 'unrun'."""
    rows, e, unrun = [], 0, 0
    for t, ids in sorted(late_by_test.items()):
        project = "hpack" if t.startswith("test/") else "hyperlink"
        a = audit.get(project, {}).get("tests", {}).get(t)
        status = "unrun" if not a or a["sessions"] == 0 else ("fails" if a["fails_on_unmutated"] else "no failure")
        e += len(ids) if status == "fails" else 0
        unrun += len(ids) if status == "unrun" else 0
        rows.append({"test": t, "late_finds": len(ids), "status": status, **({k: a[k] for k in ("failures", "sessions", "wilson_95_pct")} if a else {})})
    return {"E": e, "of": sum(len(v) for v in late_by_test.values()), "unrun": unrun, "per_test": rows}


def analyse(rows, run9, meta9, prior, check, meta):
    groups = {f["mutation"]: f["group"] for f in check["finds"]}
    trace = [r for r in rows if r["phase"] == "trace"]
    control = [r for r in rows if r["phase"] == "control"]
    audit_rows = [r for r in rows if r["phase"] == "audit"]
    paired = [r for r in rows if r["phase"] == "paired"]
    audit = audit_block(audit_rows, meta["audited_tests"])
    late_by_test = prior["late_without_idn"]["by_test"]
    paired_res = {}
    for t in sorted({r["tests_run"][0] for r in paired}):
        paired_res[t] = paired_summary(pairs_table([r for r in paired if r["tests_run"][0] == t], t))
        v = paired_res[t]
        paired_res[t + "#summary"] = {"ids": len(v), "attributable": sum(1 for x in v.values() if x.get("attributable"))}
    bad = [r for r in rows if not valid(r)]
    return {"amendment": 6, "run": meta["run"],
            "T1_trace": trace_block(trace, run9, meta9, groups),
            "T2_control": control_block(control),
            "A_audit": audit,
            "E_endpoint": endpoint(audit, late_by_test),
            "C_paired": paired_res,
            "failure_handling": {"sessions": len(rows), "not_valid": len(bad), "not_valid_share_pct": pct(len(bad) / len(rows)) if rows else None,
                                 "over_5pct": bool(rows) and len(bad) / len(rows) > 0.05,
                                 "by_phase": {p: sum(1 for r in bad if r["phase"] == p) for p in ("trace", "control", "audit", "paired")}}}


def load_jsonl(path):
    with open(path) as f:
        return [json.loads(line) for line in f]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    args = ap.parse_args()
    run_dir = os.path.join(PKG, "results", args.run)
    out = os.path.join(run_dir, "analysis.json")
    if os.path.exists(out):
        sys.exit(f"refusing to overwrite {out}")
    rows = load_jsonl(os.path.join(run_dir, "sessions.jsonl"))
    meta = json.load(open(os.path.join(run_dir, "run-meta.json")))
    run9 = load_jsonl(os.path.join(PKG, "results", "run-9", "sessions.jsonl"))
    meta9 = json.load(open(os.path.join(PKG, "results", "run-9", "run-meta.json")))
    prior = json.load(open(os.path.join(PKG, "results", "amendment-6-prior-evidence.json")))
    check = json.load(open(os.path.join(PKG, "results", "amendment-5-released-check.json")))
    res = analyse(rows, run9, meta9, prior, check, meta)
    res["inputs_sha256"] = {"sessions": integrity.sha256_file(os.path.join(run_dir, "sessions.jsonl")),
                            "run9_sessions": integrity.sha256_file(os.path.join(PKG, "results", "run-9", "sessions.jsonl"))}
    with integrity.open_new(out) as f:
        json.dump(res, f, indent=1)
        f.write("\n")
    print(json.dumps({"E": res["E_endpoint"], "control_passes": res["T2_control"].get("passes"),
                      "not_valid": res["failure_handling"]["not_valid"]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
