"""AMENDMENT-11 analysis (sealed after run-13 was seen): corrected E2 label, identity counts, independent-seed reference.

Usage: python3 -B scripts/analyze_amendment11.py run-13
Standard library only. Reads results/<run>/sessions.jsonl, results/<run>/analysis.json (AMENDMENT-10's sealed output,
unchanged) and results/run-12/sessions.jsonl. Writes results/<run>-a11/analysis.json (refuses to overwrite).
"""
import collections
import json
import math
import os
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
Z = 1.959963984540054
N_MUTANTS = 75
RELEASED_KILLS = 30
RELEASED_IDN_FINDS = 26


def wilson(k, n, z=Z):
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [max(0.0, mid - half), min(1.0, mid + half)]


def binom_pmf(k, n, p):
    return math.comb(n, k) * p ** k * (1 - p) ** (n - k)


def binom_tail(k, n, p):
    """P(X >= k) for X ~ Binomial(n, p)."""
    return sum(binom_pmf(i, n, p) for i in range(k, n + 1))


def binom_central(n, p):
    """Central 95% interval of Binomial(n, p): smallest lo with P(X <= lo) >= 0.025, smallest hi with P(X <= hi) >= 0.975."""
    cdf, lo, hi = 0.0, None, None
    for i in range(n + 1):
        cdf += binom_pmf(i, n, p)
        if lo is None and cdf >= 0.025:
            lo = i
        if hi is None and cdf >= 0.975:
            hi = i
    return [lo, hi]


def key(r):
    t = r.get("test")
    return r.get("rc"), None if t is None else (t["totalcalls"], t["validcount"], t["foundidx"])


def read_jsonl(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def main():
    run = sys.argv[1]
    out_path = os.path.join(PKG, "results", f"{run}-a11", "analysis.json")
    if os.path.exists(out_path):
        sys.exit(f"refusing to overwrite {out_path}")
    rows = [r for r in read_jsonl(os.path.join(PKG, "results", run, "sessions.jsonl")) if r["arm"] != "suite"]
    a10 = json.load(open(os.path.join(PKG, "results", run, "analysis.json")))
    e2 = a10["E2"]
    lo, _ = e2["delta_interval"]
    inside = e2["expected_kills_default_interval"][0] <= RELEASED_KILLS <= e2["expected_kills_default_interval"][1]
    if lo > 0 and inside:
        label = "defaults close the gap"
    elif lo > 0:
        label = "defaults close part of the gap"
    else:
        label = "defaults do not close the gap"
    res = {"amendment": 11, "run": run,
           "E2_corrected": {"sealed_label": e2["label"], "label": label, "delta": e2["delta"],
                            "delta_interval": e2["delta_interval"],
                            "released_kills_inside_override_interval": e2["expected_kills_override_interval"][0]
                            <= RELEASED_KILLS <= e2["expected_kills_override_interval"][1]}}

    unm = {(r["arm"], r["j"]): r for r in rows if r["target"] == 0}
    ident = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        if r["target"]:
            c = ident[(r["arm"], r["target"])]
            c[0] += key(r) == key(unm[(r["arm"], r["j"])])
            c[1] += 1
    by_arm = {}
    for arm in ("default", "override"):
        per = {m: v for (a, m), v in ident.items() if a == arm}
        by_arm[arm] = {"mutants_all_identical": sum(1 for v in per.values() if v[0] == v[1]),
                       "mutants": len(per), "sessions_identical": sum(v[0] for v in per.values()),
                       "sessions": sum(v[1] for v in per.values()),
                       "mutants_not_all_identical": {str(m): v for m, v in sorted(per.items()) if v[0] != v[1]}}
    d = {(r["target"], r["j"]): r for r in rows if r["arm"] == "default"}
    o = {(r["target"], r["j"]): r for r in rows if r["arm"] == "override"}
    by_arm["default_vs_override_identical"] = [sum(key(d[k]) == key(o[k]) for k in d), len(d)]
    res["identity"] = by_arm

    r12 = [r for r in read_jsonl(os.path.join(PKG, "results", "run-12", "sessions.jsonl")) if r["arm"] == "default"]
    k = sum(1 for r in r12 if r.get("rc") == 1)
    n = len(r12)
    p = k / n
    w = wilson(k, n)
    res["independent_seed_reference"] = {
        "source": "run-12 default arm, unmutated hyperlink under the fork's defaults",
        "failures": k, "sessions": n, "p": p, "p_wilson": w,
        "expected_kills": N_MUTANTS * p, "expected_kills_wilson": [N_MUTANTS * w[0], N_MUTANTS * w[1]],
        "binomial_central_95_at_p": binom_central(N_MUTANTS, p),
        "tail_at_least_26_at_p": binom_tail(RELEASED_IDN_FINDS, N_MUTANTS, p),
        "tail_at_least_26_at_wilson_upper": binom_tail(RELEASED_IDN_FINDS, N_MUTANTS, w[1]),
        "tail_at_least_30_at_p": binom_tail(RELEASED_KILLS, N_MUTANTS, p),
        "tail_at_least_30_at_wilson_upper": binom_tail(RELEASED_KILLS, N_MUTANTS, w[1]),
        "released_idn_finds_inside_central": None, "released_kills_inside_central": None}
    c = res["independent_seed_reference"]["binomial_central_95_at_p"]
    res["independent_seed_reference"]["released_idn_finds_inside_central"] = c[0] <= RELEASED_IDN_FINDS <= c[1]
    res["independent_seed_reference"]["released_kills_inside_central"] = c[0] <= RELEASED_KILLS <= c[1]
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "x") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
