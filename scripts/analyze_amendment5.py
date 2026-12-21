"""AMENDMENT-5 analysis (P1, P2, S1 to S4), sealed before any run-9 session ran.

Usage: environment/.venv/bin/python -B scripts/analyze_amendment5.py --run run-9 [--out PATH]
Reads results/<run>/sessions.jsonl, results/run-8/sessions.jsonl, the released sweep and
results/amendment-5-released-check.json (for the 21 ids and the location groups). Writes results/<run>/analysis.json
(refuses to overwrite).
"""
import argparse
import csv
import json
import math
import os
import sys

import numpy as np

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.path.abspath(os.path.join(PKG, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "toolkit"))
from prt import integrity  # noqa: E402

SWEEP = os.path.join(ROOT, "cache", "src", "ucsd-salad__python-pbt-eval", "mutation-testing", "data", "param_sweep_times_df.csv")
CHECK = os.path.join(PKG, "results", "amendment-5-released-check.json")
RUN8 = os.path.join(PKG, "results", "run-8", "sessions.jsonl")
IDN = "src/hyperlink/test/test_hypothesis.py::TestHypothesisStrategies::test_hostnames_idn"
SEALS = ["results/freeze.json", "results/freeze-amendment-1.json", "results/freeze-amendment-2.json",
         "results/freeze-amendment-3.json", "results/freeze-amendment-3-analysis.json",
         "results/freeze-amendment-4.json", "results/freeze-amendment-5.json"]
Z = 1.959963984540054
B = 10000
FEW, MOST = 5, 16


def wilson(k, n, z=Z):
    if n == 0:
        return None
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, mid - half), min(1.0, mid + half)


def newcombe_paired(a, b, c, d, z=Z):
    """Newcombe (1998) method 10 interval for p_mutant - p_wt from a 2x2 of pairs.
    a: both fail, b: mutant only, c: unmutated only, d: neither. Returns (delta, lo, hi) as proportions."""
    n = a + b + c + d
    p1, p2 = (a + b) / n, (a + c) / n
    l1, u1 = wilson(a + b, n, z)
    l2, u2 = wilson(a + c, n, z)
    margins = (a + b) * (c + d) * (a + c) * (b + d)
    if margins == 0:
        phi = 0.0
    else:
        num = a * d - b * c
        num = max(num - n / 2, 0.0) if num > 0 else num
        phi = num / math.sqrt(margins)
    delta = p1 - p2
    lo = delta - math.sqrt(max(0.0, (p1 - l1) ** 2 - 2 * phi * (p1 - l1) * (u2 - p2) + (u2 - p2) ** 2))
    hi = delta + math.sqrt(max(0.0, (p2 - l2) ** 2 - 2 * phi * (p2 - l2) * (u1 - p1) + (u1 - p1) ** 2))
    return delta, max(-1.0, lo), min(1.0, hi)


def newcombe_unpaired(k1, n1, k2, n2, z=Z):
    p1, p2 = k1 / n1, k2 / n2
    l1, u1 = wilson(k1, n1, z)
    l2, u2 = wilson(k2, n2, z)
    d = p1 - p2
    return d, d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)


def ok(r):
    return "error" not in r and not r.get("timed_out") and r.get("rc") in (0, 1) and not r.get("missing")


def outcome(r):
    t = r["test"]
    return (t["totalcalls"], t["validcount"], t["foundidx"])


def pp(x):
    return round(100 * x, 2)


def pairs_of(rows):
    """{(mutation, j): {'wt': row, 'mutant': row}}; raises on a duplicate or a seed mismatch inside a pair."""
    out = {}
    for r in rows:
        key = (r["mutation"], r["pair"])
        slot = out.setdefault(key, {})
        if r["arm"] in slot:
            raise ValueError(f"duplicate {r['arm']} session for {key}")
        slot[r["arm"]] = r
    for key, slot in out.items():
        if set(slot) == {"wt", "mutant"} and slot["wt"]["seed"] != slot["mutant"]["seed"]:
            raise ValueError(f"seed differs inside pair {key}")
    return out


def per_mutant(pairs, ids):
    res = {}
    for m in ids:
        keys = sorted(k for k in pairs if k[0] == m)
        a = b = c = d = identical = 0
        a100 = b100 = c100 = d100 = 0
        bad_wt = bad_mut = 0
        for k in keys:
            wt, mu = pairs[k].get("wt"), pairs[k].get("mutant")
            if wt is None or not ok(wt):
                bad_wt += 1
            if mu is None or not ok(mu):
                bad_mut += 1
            if wt is None or mu is None or not ok(wt) or not ok(mu):
                continue
            fw, fm = wt["found_at"] is not None, mu["found_at"] is not None
            a, b, c, d = a + (fw and fm), b + (fm and not fw), c + (fw and not fm), d + (not fw and not fm)
            identical += outcome(wt) == outcome(mu)
            ew = fw and wt["found_at"] <= 100
            em = fm and mu["found_at"] <= 100
            a100, b100, c100, d100 = a100 + (ew and em), b100 + (em and not ew), c100 + (ew and not em), d100 + (not ew and not em)
        n = a + b + c + d
        row = {"pairs_planned": len(keys), "pairs_valid": n, "wt_not_ok": bad_wt, "mutant_not_ok": bad_mut,
               "a_both": a, "b_mutant_only": b, "c_wt_only": c, "d_neither": d, "identical_pairs": identical}
        if n:
            delta, lo, hi = newcombe_paired(a, b, c, d)
            row.update({"mutant_rate_pct": pp((a + b) / n), "wt_rate_pct": pp((a + c) / n),
                        "excess_pp": pp(delta), "excess_ci95": [pp(lo), pp(hi)], "attributable": lo > 0,
                        "reached": identical < n})
            d1, l1, h1 = newcombe_paired(a100, b100, c100, d100)
            row.update({"excess_within_100_pp": pp(d1), "excess_within_100_ci95": [pp(l1), pp(h1)]})
        else:
            row.update({"excess_pp": None, "excess_ci95": None, "attributable": None, "reached": None})
        res[m] = row
    return res


def pooled(res, ids, seed=0, b=B):
    vals = np.array([res[m]["excess_pp"] for m in ids if res[m]["excess_pp"] is not None], dtype=float)
    if vals.size == 0:
        return None
    rng = np.random.default_rng(seed)
    boots = vals[rng.integers(0, vals.size, size=(b, vals.size))].mean(axis=1)
    return {"ids": int(vals.size), "mean_excess_pp": round(float(vals.mean()), 2),
            "ci95": [round(float(np.percentile(boots, 2.5)), 2), round(float(np.percentile(boots, 97.5)), 2)],
            "B": b, "resampling_stream": seed}


def label_21(k):
    if k <= FEW:
        return "mostly not mutant-attributable"
    if k >= MOST:
        return "mostly mutant-attributable"
    return "mixed"


def analyse(rows, run8, check):
    ids = sorted({r["mutation"] for r in rows})
    pairs = pairs_of(rows)
    res = per_mutant(pairs, ids)
    late21 = check["late_finds"]["only_idn_ids"]
    groups = {}
    for f in check["finds"]:
        groups.setdefault(f["group"], set()).add(f["mutation"])
    wt_ok = [r for r in rows if r["arm"] == "wt" and ok(r)]
    wt_fail = sum(r["found_at"] is not None for r in wt_ok)
    r8_ok = [r for r in run8 if ok(r)]
    r8_fail = sum(r["found_at"] is not None for r in r8_ok)
    d, lo, hi = newcombe_unpaired(wt_fail, len(wt_ok), r8_fail, len(r8_ok))
    k21 = sum(1 for m in late21 if res[m]["attributable"])
    not_ok_sessions = sum(1 for r in rows if not ok(r))
    w = wilson(wt_fail, len(wt_ok))
    out = {
        "P1_late21": {"ids": late21, "attributable": [m for m in late21 if res[m]["attributable"]], "k": k21, "n": len(late21),
                      "label": label_21(k21), "pooled_excess": pooled(res, late21),
                      "reached": sum(1 for m in late21 if res[m]["reached"]),
                      "identical_pairs": sum(res[m]["identical_pairs"] for m in late21),
                      "valid_pairs": sum(res[m]["pairs_valid"] for m in late21)},
        "P2_all75": {"attributable": [m for m in ids if res[m]["attributable"]],
                     "k": sum(1 for m in ids if res[m]["attributable"]), "n": len(ids), "pooled_excess": pooled(res, ids),
                     "reached": sum(1 for m in ids if res[m]["reached"]),
                     "no_valid_pair": [m for m in ids if res[m]["pairs_valid"] == 0],
                     "identical_pairs": sum(res[m]["identical_pairs"] for m in ids),
                     "valid_pairs": sum(res[m]["pairs_valid"] for m in ids)},
        "S1_wt_rate": {"failed": wt_fail, "n": len(wt_ok), "rate_pct": pp(wt_fail / len(wt_ok)) if wt_ok else None,
                       "wilson95": [pp(w[0]), pp(w[1])] if w else None,
                       "run8": {"failed": r8_fail, "n": len(r8_ok)},
                       "minus_run8_pp": pp(d), "minus_run8_ci95": [pp(lo), pp(hi)]},
        "S2_released_groups": {g: {"ids": sorted(v), "attributable": sum(1 for m in v if res[m]["attributable"]),
                                   "pooled_excess": pooled(res, sorted(v))} for g, v in sorted(groups.items())},
        "failure_handling": {"sessions": len(rows), "not_ok_sessions": not_ok_sessions,
                                "not_ok_share_pct": pp(not_ok_sessions / len(rows)) if rows else None,
                                "over_5pct": bool(rows) and not_ok_sessions / len(rows) > 0.05},
        "per_mutant": {str(m): res[m] for m in ids},
        "rules": {"attributable": "Newcombe (1998) method 10 paired 95% lower bound of p_mutant - p_wt above 0",
                  "label_21": f"k <= {FEW}: mostly not mutant-attributable; k >= {MOST}: mostly mutant-attributable; else mixed",
                  "pooled": f"mean of per-id excess, percentile interval over ids resampled with replacement, B = {B}, stream 0",
                  "identical": "same (totalcalls, validcount, foundidx) in both arms of a pair"},
    }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--out")
    args = ap.parse_args()
    for seal in SEALS:
        changed = integrity.check_seal(PKG, seal)
        if changed:
            sys.exit(f"seal check failed for {seal}: {changed}")
    run_dir = os.path.join(PKG, "results", args.run)
    out_path = args.out or os.path.join(run_dir, "analysis.json")
    with open(os.path.join(run_dir, "sessions.jsonl")) as f:
        rows = [json.loads(line) for line in f]
    with open(RUN8) as f:
        run8 = [json.loads(line) for line in f]
    with open(CHECK) as f:
        check = json.load(f)
    with open(SWEEP, newline="") as f:
        released_ids = sorted({int(r["mutation"]) for r in csv.DictReader(f) if r["filename"] == "hyperlink"})
    if sorted({r["mutation"] for r in rows}) != released_ids:
        sys.exit("run ids differ from the released hyperlink ids")
    out = analyse(rows, run8, check)
    out["inputs"] = {"sessions": integrity.sha256_file(os.path.join(run_dir, "sessions.jsonl")),
                     "run-8 sessions": integrity.sha256_file(RUN8), "released check": integrity.sha256_file(CHECK),
                     "sweep": integrity.sha256_file(SWEEP)}
    with integrity.open_new(out_path) as f:
        json.dump(out, f, indent=1)
    print(json.dumps({k: out[k] for k in ("P1_late21", "S1_wt_rate", "failure_handling")}, indent=1))
    print(json.dumps({k: v for k, v in out["P2_all75"].items() if k != "attributable"}))


if __name__ == "__main__":
    main()
