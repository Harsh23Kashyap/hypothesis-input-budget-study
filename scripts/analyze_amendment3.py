"""AMENDMENT-3 analysis (A1 to A4) of results/<run>/sessions.jsonl, sealed before any session output is read.

Usage: environment/.venv/bin/python -B scripts/analyze_amendment3.py --run run-7 [--sessions PATH] [--out PATH]
Writes results/<run>/analysis.json (refuses to overwrite). A4 refits the sealed models with the AMENDMENT-1 fits.
"""
import argparse
import json
import math
import os
import statistics
import sys

import numpy as np
import pandas as pd

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.path.abspath(os.path.join(PKG, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "toolkit"))
sys.path.insert(0, os.path.join(PKG, "src"))
from prt import integrity  # noqa: E402
import pbt_budget_a1 as a1  # noqa: E402

pb = a1.install()
PROJECTS = ("hpack", "hyperlink")
SWEEP = os.path.join(ROOT, "cache", "src", "ucsd-salad__python-pbt-eval", "mutation-testing", "data", "param_sweep_times_df.csv")
SEALS = ["results/freeze.json", "results/freeze-amendment-1.json", "results/freeze-amendment-2.json",
         "results/freeze-amendment-3.json", "results/freeze-amendment-3-analysis.json"]
MODELS = ["sbg", "goel_okumoto", "musa_okumoto", "none"]


def ok(r):
    return "error" not in r and not r.get("timed_out") and r.get("rc") in (0, 1)


def describe(values):
    return {"n": len(values), "mean": statistics.fmean(values) if values else None,
            "sd": statistics.stdev(values) if len(values) > 1 else None,
            "min": min(values) if values else None, "max": max(values) if values else None,
            "median": statistics.median(values) if values else None, "values": values}


def late(found_at, lo=100, hi=500):
    return found_at is not None and lo < found_at <= hi


def released_tables(df):
    """Released per-mutation first-find input K and per-pair foundidx for the two projects."""
    units = pb.mutation_table(df)
    out = {}
    for p in PROJECTS:
        u = units[units["filename"] == p]
        out[p] = {"ids": sorted(int(m) for m in u["mutation"]),
                  "K": {int(m): (None if math.isinf(k) else int(k)) for m, k in zip(u["mutation"], u["K"])}}
    return out


def replicate_df(released, run_rows, failed_as_missing=True):
    """The released sweep with the two projects' rows replaced by one run's sessions (released pairs only)."""
    keep = released[~released["filename"].isin(PROJECTS)]
    pairs = released[released["filename"].isin(PROJECTS)][["filename", "mutation", "test"]]
    by = {(r["project"], int(r["mutation"])): r for r in run_rows}  # released ids carry a trailing space
    rows = []
    for p, m, t in pairs.itertuples(index=False):
        r = by.get((p, int(m)))
        if r is None or (not ok(r) and not failed_as_missing):
            continue
        v = (r.get("tests") or {}).get(t) if ok(r) else None
        hit = r.get("found_at") is not None if ok(r) else False
        rows.append({"filename": p, "mutation": m, "test": t, "status": "Killed" if hit else "Survived",
                     "totalcalls": str(v["totalcalls"]) if v else "0", "validcount": str(v["validcount"]) if v else "0",
                     "foundidx": str(v["foundidx"]) if v and v["foundidx"] is not None else "None",
                     "time": str(v["time"]) if v else "0"})
    cols = ["filename", "mutation", "status", "test", "totalcalls", "validcount", "foundidx", "time"]
    raw = pd.DataFrame(keep[cols].to_dict("records") + rows, columns=cols)
    raw["found"] = raw["foundidx"] != "None"
    raw["k"] = np.where(raw["found"], pd.to_numeric(raw["foundidx"].where(raw["found"], "0")) + 1, np.inf)
    raw["validcount"] = pd.to_numeric(raw["validcount"])
    raw["time"] = pd.to_numeric(raw["time"])
    return raw


def refit(df):
    e = pb.endpoint(pb.mutation_table(df), models=MODELS)
    m = e["models"]
    return {"observed_additions": e["observed_additions"], "observed_share": e["observed_share"],
            "D": abs(m["goel_okumoto"]["error_pp"]) - abs(m["sbg"]["error_pp"]),
            "D_musa_okumoto": abs(m["musa_okumoto"]["error_pp"]) - abs(m["sbg"]["error_pp"]),
            **{f"{k}_error_pp": m[k]["error_pp"] for k in MODELS},
            **{f"{k}_predicted_additions": m[k]["predicted_additions"] for k in MODELS}}


def analyze(rows, released, ident):
    rel = released_tables(released)
    reps = [r for r in rows if r["phase"] == "replicate"]
    base = [r for r in rows if r["phase"] == "baseline"]
    runs = sorted({r["run"] for r in reps})
    ok_keys = {(r["run"], r["project"], r["mutation"]) for r in reps if ok(r)}
    complete = [k for k in runs if all((k, p, i) in ok_keys for p in PROJECTS for i in rel[p]["ids"])]
    failed = [r for r in reps if not ok(r)]
    fail_share = len(failed) / len(reps) if reps else 0.0
    by_run = {k: [r for r in reps if r["run"] == k] for k in runs}

    # A1: late finds per run
    a1_out = {"released": {p: sum(late(rel[p]["K"][i]) for i in rel[p]["ids"]) for p in PROJECTS}}
    a1_out["released"]["total"] = sum(a1_out["released"][p] for p in PROJECTS)
    per_run = {}
    for k in complete:
        fa = {(r["project"], r["mutation"]): r["found_at"] for r in by_run[k] if ok(r)}
        d = {p: {"n100": sum(1 for i in rel[p]["ids"] if fa[(p, i)] is not None and fa[(p, i)] <= 100),
                 "n500": sum(1 for i in rel[p]["ids"] if fa[(p, i)] is not None and fa[(p, i)] <= 500)} for p in PROJECTS}
        for p in PROJECTS:
            d[p]["late"] = d[p]["n500"] - d[p]["n100"]
        d["total_late"] = sum(d[p]["late"] for p in PROJECTS)
        per_run[k] = d
    totals = [per_run[k]["total_late"] for k in complete]
    a1_out.update({"complete_runs": complete, "per_run": per_run,
                   "late": {p: describe([per_run[k][p]["late"] for k in complete]) for p in PROJECTS},
                   "total_late": describe(totals)})
    r46 = a1_out["released"]["total"]
    a1_out["released_position"] = {"runs_below": sum(t < r46 for t in totals), "runs_equal": sum(t == r46 for t in totals),
                                   "runs_above": sum(t > r46 for t in totals),
                                   "label": ("typical" if totals and min(totals) <= r46 <= max(totals) else "atypical")}

    # A2: per-id detection shares
    a2_out = {}
    for p in PROJECTS:
        ids = {}
        for i in rel[p]["ids"]:
            s = [r for r in reps if r["project"] == p and r["mutation"] == i and ok(r)]
            n = len(s)
            f100 = sum(1 for r in s if r["found_at"] is not None and r["found_at"] <= 100)
            f500 = sum(1 for r in s if r["found_at"] is not None and r["found_at"] <= 500)
            ids[str(i)] = {"sessions": n, "found_100": f100, "found_500": f500, "released_K": rel[p]["K"][i]}
        a2_out[p] = {"ids": ids, "always": sum(1 for v in ids.values() if v["sessions"] and v["found_500"] == v["sessions"]),
                     "never": sum(1 for v in ids.values() if v["sessions"] and v["found_500"] == 0),
                     "some": sum(1 for v in ids.values() if 0 < v["found_500"] < v["sessions"])}

    # A3: released foundidx 0 pairs, and baseline failures per test
    z = released[released["filename"].isin(PROJECTS) & (released["foundidx"] == "0")]
    pairs = []
    for p, m, t in z[["filename", "mutation", "test"]].itertuples(index=False):
        s = [r for r in reps if r["project"] == p and r["mutation"] == int(m) and ok(r) and (r.get("tests") or {}).get(t)]
        at0 = sum(1 for r in s if r["tests"][t]["foundidx"] == 0)
        pairs.append({"project": p, "mutation": int(m), "test": t, "sessions": len(s), "found_at_first_input": at0,
                      "class": "all" if s and at0 == len(s) else ("none" if at0 == 0 else "some")})
    base_tests = {}
    for r in base:
        for t, v in (r.get("tests") or {}).items():
            b = base_tests.setdefault(t, {"sessions": 0, "finds": 0, "missing": 0})
            b["sessions"] += 1
            b["missing"] += v is None
            b["finds"] += bool(v and v["foundidx"] is not None)
    a3_out = {"released_pairs_foundidx0": len(pairs), "pairs": pairs,
              "counts": {c: sum(1 for x in pairs if x["class"] == c) for c in ("all", "none", "some")},
              "baseline": {"sessions": len(base), "sessions_ok": sum(ok(r) for r in base), "per_test": base_tests}}

    # A4: refit per complete run
    fits = {k: refit(replicate_df(released, by_run[k])) for k in complete}
    need = math.ceil(0.95 * len(complete)) if complete else None
    a4_out = {"released_refit": refit(released), "per_run": fits,
              "summary": {key: describe([fits[k][key] for k in complete]) for key in
                          ["D", "D_musa_okumoto", "sbg_error_pp", "goel_okumoto_error_pp", "musa_okumoto_error_pp",
                           "none_error_pp", "observed_additions", "sbg_predicted_additions"]},
              "runs_D_positive": sum(fits[k]["D"] > 0 for k in complete),
              "runs_sbg_within_3": sum(abs(fits[k]["sbg_error_pp"]) <= 3 for k in complete),
              "runs_mo_closer_than_sbg": sum(abs(fits[k]["musa_okumoto_error_pp"]) < abs(fits[k]["sbg_error_pp"]) for k in complete),
              "runs_needed_for_stable": need}
    a4_out["labels"] = {"sign_of_D": "stable across runs" if complete and a4_out["runs_D_positive"] >= need else "not stable",
                        "sbg_3_point_target": "met across runs" if complete and a4_out["runs_sbg_within_3"] >= need else "not met across runs"}
    if fail_share > 0.05:
        fits_x = {k: refit(replicate_df(released, by_run[k], failed_as_missing=False)) for k in complete}
        a4_out["excluding_failed_sessions"] = {"per_run": fits_x, "runs_D_positive": sum(v["D"] > 0 for v in fits_x.values())}

    return {"amendment": 3, "runs_seen": runs, "complete_runs": len(complete),
            "sessions": {"replicate": len(reps), "replicate_failed": len(failed), "replicate_failed_share": fail_share,
                         "baseline": len(base), "identity": sum(r["phase"] == "identity" for r in rows)},
            "identity": ident, "A1_late_finds": a1_out, "A2_per_id": a2_out, "A3_first_input": a3_out, "A4_refit": a4_out}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--sessions")
    ap.add_argument("--identity")
    ap.add_argument("--out")
    ap.add_argument("--no-seal-check", action="store_true", help="tests only")
    a = ap.parse_args()
    run_dir = os.path.join(PKG, "results", a.run)
    out = a.out or os.path.join(run_dir, "analysis.json")
    if os.path.exists(out):
        sys.exit(f"refusing to overwrite {out}")
    if not a.no_seal_check:
        for seal in SEALS:
            changed = integrity.check_seal(PKG, seal) if os.path.exists(os.path.join(PKG, seal)) else [f"missing seal {seal}"]
            if changed:
                sys.exit(f"seal check failed for {seal}: {changed}")
    with open(a.sessions or os.path.join(run_dir, "sessions.jsonl")) as f:
        rows = [json.loads(line) for line in f if line.strip()]
    ident_path = a.identity or os.path.join(run_dir, "identity.json")
    ident = json.load(open(ident_path))["choice"] if os.path.exists(ident_path) else None
    result = analyze(rows, pb.load_sweep(SWEEP), ident)
    result["inputs"] = {"sweep_sha256": integrity.sha256_file(SWEEP),
                        "sessions_sha256": integrity.sha256_file(a.sessions or os.path.join(run_dir, "sessions.jsonl"))}
    with integrity.open_new(out) as f:
        json.dump(result, f, indent=1, default=float)
    print(json.dumps({"complete_runs": result["complete_runs"], "out": out}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
