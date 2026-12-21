"""AMENDMENT-7 analysis of one run (sealed with AMENDMENT-7.md).

Usage: python -B scripts/analyze_amendment7.py --run run-11
Reads results/<run>/sessions.jsonl, run-meta.json and repro-direct.json, results/run-8/sessions.jsonl,
results/run-10/sessions.jsonl, results/amendment-5-mutant-locations.json and results/amendment-6-prior-evidence.json,
and the unmutated project trees (static call graph, scripts/a7_static.py); writes results/<run>/analysis.json
(refuses to overwrite).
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


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(PKG, "scripts", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


an6 = _load("analyze_amendment6")
st = _load("a7_static")
an5 = an6.an5

IDN = an6.IDN
DECODED = "src/hyperlink/test/test_hypothesis.py::TestHypothesisStrategies::test_decoded_urls"
ORDERING = "test/test_hpack.py::TestDictToIterable::test_ordering_applies_to_encoding"
LATE_ONLY_21 = an6.LATE_ONLY_21
TREES = {"hyperlink": os.path.join(ROOT, "cache", "src", "python-hyper__hyperlink@ec7d1726"),
         "hpack": os.path.join(ROOT, "cache", "src", "python-hyper__hpack@02afcab2")}
SRC_PKG = {"hyperlink": "src/hyperlink", "hpack": "src/hpack"}
valid, stat, fails, pct, wilson_pct = an6.valid, an6.stat, an6.fails, an6.pct, an6.wilson_pct


def late_targets(meta, locs):
    """The 46 released late finds: (group, project, test, mutation, file, line)."""
    out = []
    hl = {m["mutation"]: m for m in locs["mutants"]}
    for m in LATE_ONLY_21:
        out.append({"group": "idn_21", "project": "hyperlink", "test": IDN, "mutation": m, "file": hl[m]["file"], "line": hl[m]["line"]})
    for m in sorted(meta["late_by_test"][DECODED]):
        out.append({"group": "decoded_3", "project": "hyperlink", "test": DECODED, "mutation": m, "file": hl[m]["file"], "line": hl[m]["line"]})
    for m in sorted(meta["late_by_test"][ORDERING]):
        h = meta["hpack_mutants"][str(m)]
        out.append({"group": "hpack_22", "project": "hpack", "test": ORDERING, "mutation": m, "file": h["file"], "line": h["line"]})
    return out


def reach_block(rows, targets):
    by_test = {}
    for r in rows:
        if r["phase"] == "reach":
            by_test.setdefault(r["tests_run"][0], []).append(r)
    coverage = {}
    for t, rs in sorted(by_test.items()):
        ok = sorted((r for r in rs if valid(r) and r.get("cover") and r["cover"]["tests_called"] == 1), key=lambda r: r["pair"])
        seen_first, seen_all = set(), set()
        for r in ok:
            lines = {(f, ln) for f, ls in r["cover"]["test"].items() for ln in ls}
            if r["pair"] <= len(ok) // 2:
                seen_first |= lines
            seen_all |= lines
        coverage[t] = {"sessions": len(rs), "valid_with_cover": len(ok),
                       "unmutated_failures": sum(fails(r, t) for r in ok), "failure_wilson_pct": wilson_pct(sum(fails(r, t) for r in ok), len(ok)),
                       "test_lines_covered": len(seen_all), "test_lines_first_seen_in_second_half": len(seen_all - seen_first),
                       "_rows": ok}
    per = []
    for tg in targets:
        ok = coverage[tg["test"]]["_rows"]
        th = sum(tg["line"] in r["cover"]["test"].get(tg["file"], []) for r in ok)
        ih = sum(tg["line"] in r["cover"]["import"].get(tg["file"], []) for r in ok)
        per.append(dict(tg, sessions=len(ok), test_sessions=th, import_sessions=ih,
                        dynamic="test" if th else ("import" if ih else "never")))
    for c in coverage.values():
        del c["_rows"]
    return coverage, per


def static_block(targets):
    rows, summaries = {}, {}
    for t in sorted({tg["test"] for tg in targets}):
        tgs = [tg for tg in targets if tg["test"] == t]
        project = tgs[0]["project"]
        res, summary = st.classify(TREES[project], SRC_PKG[project], t, [{"mutation": g["mutation"], "file": g["file"], "line": g["line"]} for g in tgs])
        summaries[t] = summary
        for r in res:
            rows[r["mutation"]] = r
    return rows, summaries


def tally(per, group):
    g = [p for p in per if p["group"] == group]
    return {"n": len(g),
            "dynamic": {k: sum(p["dynamic"] == k for p in g) for k in ("test", "import", "never")},
            "static_reachable": sum(p["static"]["static_reachable"] for p in g),
            "static_unreachable": sum(not p["static"]["static_reachable"] for p in g),
            "cannot_run_in_test_both": sum(p["dynamic"] != "test" and not p["static"]["static_reachable"] for p in g),
            "never_dynamic_but_static_reachable": sorted(p["mutation"] for p in g if p["dynamic"] != "test" and p["static"]["static_reachable"]),
            "runs_in_test": sorted(p["mutation"] for p in g if p["dynamic"] == "test")}


def control_block(rows, run10):
    ctl = sorted((r for r in rows if r["phase"] == "control"), key=lambda r: r["pair"])
    ref = {r["pair"]: r for r in run10 if r.get("phase") == "control" and r.get("arm") == "mutant"}
    out = []
    for r in ctl:
        tr = r.get("trace") or {}
        out.append({"pair": r["pair"], "valid": valid(r), "hits_test": tr.get("hits_test"), "hits_import": tr.get("hits_import"),
                    "fails": fails(r, IDN), "same_as_run10_mutant_arm": r["pair"] in ref and stat(r, IDN) == stat(ref[r["pair"]], IDN)})
    n_hit = sum(1 for o in out if o["valid"] and (o["hits_test"] or 0) > 0)
    return {"sessions": len(out), "valid": sum(o["valid"] for o in out), "hits_test_positive": n_hit,
            "hits_test_min": min((o["hits_test"] or 0) for o in out) if out else None,
            "fails": sum(o["fails"] for o in out), "same_as_run10": sum(o["same_as_run10_mutant_arm"] for o in out),
            "passes": len(out) == 20 and n_hit == 20, "rows": out}


def repro_block(rows, meta, direct, run8):
    ref = next(r for r in run8 if r["name"] == meta["repro"]["run8_session"])
    reruns = sorted((r for r in rows if r["phase"] == "repro"), key=lambda r: r["pair"])
    ref_stat = (ref["test"]["totalcalls"], ref["test"]["validcount"], ref["test"]["foundidx"])
    out = [{"rerun": r["pair"], "valid": valid(r), "stat": stat(r, IDN), "same_stat": stat(r, IDN) == ref_stat,
            "same_hostname": r.get("falsifying_hostname") == meta["repro"]["hostname"]} for r in reruns]
    res = (direct or {}).get("result") or {}
    return {"run8_session": ref["name"], "seed": meta["repro"]["seed"], "run8_stat": list(ref_stat),
            "hostname": meta["repro"]["hostname"], "hostname_escaped": meta["repro"]["hostname"].encode("unicode_escape").decode("ascii"),
            "reruns": out, "deterministic": len(out) == 3 and all(o["valid"] and o["same_stat"] and o["same_hostname"] for o in out),
            "direct": res, "direct_fails_like_test": bool(res) and res.get("encode", {}).get("ok") is False
            and res["encode"].get("is_unicode_error") is True}


def paired_block(rows, ids):
    pr = [r for r in rows if r["phase"] == "paired"]
    table = an6.pairs_table(pr, ORDERING)
    summ = an6.paired_summary(table)
    traced = {}
    for r in pr:
        if r["arm"] == "mutant" and valid(r):
            t = traced.setdefault(str(r["mutation"]), {"sessions": 0, "line_ran_in_test": 0})
            tr = r.get("trace") or {}
            t["sessions"] += 1
            t["line_ran_in_test"] += (tr.get("hits_test") or 0) > 0
    for m, s in summ.items():
        s["trace"] = traced.get(m)
    wt = [r for r in pr if r["arm"] == "wt" and valid(r)]
    k = sum(fails(r, ORDERING) for r in wt)
    att = sorted(int(m) for m, s in summ.items() if s.get("attributable"))
    return {"ids": len(summ), "valid_pairs": sum(s.get("valid_pairs", 0) for s in summ.values()),
            "unmutated_arm": {"sessions": len(wt), "failures": k, "wilson_pct": wilson_pct(k, len(wt))},
            "attributable": len(att), "attributable_ids": att,
            "not_attributable_ids": sorted(int(m) for m, s in summ.items() if not s.get("attributable")),
            "line_ran_in_test_ids": sum(1 for s in summ.values() if s.get("trace") and s["trace"]["line_ran_in_test"] > 0),
            "per_id": summ}


def analyse(rows, meta, direct, run8, run10, locs):
    targets = late_targets(meta, locs)
    coverage, per = reach_block(rows, targets)
    static, summaries = static_block(targets)
    for p in per:
        p["static"] = static[p["mutation"]]
    total = len(rows)
    bad = [r["name"] for r in rows if not valid(r)]
    return {"run": meta["run"], "sessions": total, "not_valid": len(bad), "not_valid_names": bad[:50],
            "not_valid_share_pct": pct(len(bad) / total) if total else None,
            "R_primary": {"definition": "of the 21 test_hostnames_idn late-only ids, the number whose mutated line ran during the test "
                                        "in none of the 100 unmutated reach sessions and is not reached by the static name graph",
                          "value": tally(per, "idn_21")["cannot_run_in_test_both"], "of": 21},
            "reach": {"coverage": coverage, "groups": {g: tally(per, g) for g in ("idn_21", "decoded_3", "hpack_22")}, "per_mutant": per},
            "static_summary": summaries,
            "control": control_block(rows, run10),
            "repro": repro_block(rows, meta, direct, run8),
            "paired": paired_block(rows, sorted(meta["late_by_test"][ORDERING]))}


def load_jsonl(path):
    with open(path) as f:
        return [json.loads(x) for x in f if x.strip()]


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
    direct = json.load(open(os.path.join(run_dir, "repro-direct.json")))
    run8 = load_jsonl(os.path.join(PKG, "results", "run-8", "sessions.jsonl"))
    run10 = load_jsonl(os.path.join(PKG, "results", "run-10", "sessions.jsonl"))
    locs = json.load(open(os.path.join(PKG, "results", "amendment-5-mutant-locations.json")))
    res = analyse(rows, meta, direct, run8, run10, locs)
    with integrity.open_new(out) as f:
        json.dump(res, f, indent=1, sort_keys=True)
    print(json.dumps({"R": res["R_primary"]["value"], "groups": {g: {k: v for k, v in t.items() if k in ("dynamic", "static_unreachable", "cannot_run_in_test_both")}
                                                            for g, t in res["reach"]["groups"].items()},
                      "control_passes": res["control"]["passes"], "repro_deterministic": res["repro"]["deterministic"],
                      "paired_attributable": res["paired"]["attributable"], "not_valid": res["not_valid"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
