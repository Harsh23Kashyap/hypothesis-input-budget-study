"""AMENDMENT-8 analysis (sealed): run-12 sessions against run-8 and the released sweep.

Usage: python3 -B scripts/analyze_amendment8.py run-12
Standard library only. Writes results/<run>/analysis.json (refuses to overwrite).
"""
import csv
import json
import math
import os
import random
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(PKG, "src"))
import pbt_a3 as a3  # noqa: E402

IDN = "src/hyperlink/test/test_hypothesis.py::TestHypothesisStrategies::test_hostnames_idn"
Z = 1.959963984540054
B = 10000
CHAIN_ARMS = ("seeded_nodb", "shareddb", "shareddb_reuse")


def wilson(k, n, z=Z):
    if n == 0:
        return None
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [max(0.0, mid - half), min(1.0, mid + half)]


def newcombe_paired(a, b, c, d, z=Z):
    """Newcombe (1998) method 10 for p_new - p_old; a both, b new only, c old only, d neither."""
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
    return [delta, max(-1.0, lo), min(1.0, hi)]


def valid(r):
    return "error" not in r and not r.get("timed_out") and r.get("rc") in (0, 1)


def read_jsonl(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def released():
    with open(a3.SWEEP_CSV, newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["filename"] == "hyperlink" and r["test"] == IDN]
    killed = [r for r in rows if r["status"] == "Killed"]
    idx = [int(float(r["foundidx"])) + 1 for r in killed if r["foundidx"] not in ("", "None", "nan")]
    return {"mutants": len(rows), "kills": len(killed), "kills_with_index": len(idx),
            "kills_without_index": len(killed) - len(idx), "found_at_1": sum(1 for x in idx if x == 1),
            "kills_wilson": wilson(len(killed), len(rows)),
            "without_index_share_wilson": wilson(len(killed) - len(idx), len(killed)),
            "found_at_min": min(idx), "found_at_sorted": sorted(idx)}


def same(r, s):
    return r.get("rc") == s.get("rc") and r.get("test") == s.get("test")


def chain_summary(rows):
    chains = {}
    for r in rows:
        chains.setdefault(r["chain"], []).append(r)
    per = []
    for c in sorted(chains):
        rs = sorted(chains[c], key=lambda r: r["position"])
        kills = [r for r in rs if valid(r) and r["rc"] == 1]
        with_idx = [r for r in kills if r.get("found_at") is not None]
        first = min((r["position"] for r in kills), default=None)
        per.append({"chain": c, "sessions": len(rs), "valid": sum(valid(r) for r in rs), "kills": len(kills),
                    "kills_with_index": len(with_idx), "kills_without_index": len(kills) - len(with_idx),
                    "found_at_1": sum(1 for r in with_idx if r["found_at"] == 1), "first_kill_position": first,
                    "kills_after_first": sum(1 for r in kills if r["position"] > (first or 0)),
                    "without_index_after_first": sum(1 for r in kills if r["position"] > (first or 0)
                                                     and r.get("found_at") is None),
                    "domain_too_long_kills": sum(1 for r in kills if "Domain too long" in r.get("causes", []))})
    return per


def boot(per, rng):
    """Chain-resampling 95% percentile intervals: mean kills per chain and the pooled share of kills without index."""
    means, shares = [], []
    n = len(per)
    for _ in range(B):
        s = [per[rng.randrange(n)] for _ in range(n)]
        k = sum(x["kills"] for x in s)
        means.append(k / n)
        shares.append(sum(x["kills_without_index"] for x in s) / k if k else 0.0)
    means.sort()
    shares.sort()
    q = lambda v: [v[int(0.025 * B)], v[int(0.975 * B) - 1]]  # noqa: E731
    return q(means), q(shares)


def main():
    run = sys.argv[1]
    out_path = os.path.join(PKG, "results", run, "analysis.json")
    if os.path.exists(out_path):
        sys.exit(f"refusing to overwrite {out_path}")
    rows = read_jsonl(os.path.join(PKG, "results", run, "sessions.jsonl"))
    run8 = {r["index"]: r for r in read_jsonl(os.path.join(PKG, "results", "run-8", "sessions.jsonl"))}
    rel = released()
    res = {"amendment": 8, "run": run, "released": rel}

    d = sorted((r for r in rows if r["arm"] == "default"), key=lambda r: r["index"])
    dv = [r for r in d if valid(r)]
    flake = [r for r in dv if r["rc"] == 1 and "Domain too long" in r.get("causes", [])]
    cats = {"pass": sum(1 for r in dv if r["rc"] == 0), "domain_too_long": len(flake),
            "health_check_no_domain": sum(1 for r in dv if r["rc"] == 1 and "Domain too long" not in r.get("causes", [])
                                          and "FailedHealthCheck" in r.get("causes", [])),
            "deadline_or_flaky_no_domain": sum(1 for r in dv if r["rc"] == 1 and "Domain too long" not in r.get("causes", [])
                                               and "FailedHealthCheck" not in r.get("causes", [])
                                               and ("DeadlineExceeded" in r.get("causes", []) or "Flaky" in r.get("causes", [])))}
    cats["other_failure"] = sum(1 for r in dv if r["rc"] == 1) - cats["domain_too_long"] - cats["health_check_no_domain"] \
        - cats["deadline_or_flaky_no_domain"]
    w = wilson(len(flake), len(dv))
    fa = sorted(r["found_at"] for r in flake if r.get("found_at") is not None)
    res["A1"] = {"sessions": len(d), "valid": len(dv), "not_valid": len(d) - len(dv), "flake_failures": len(flake),
                 "rate": len(flake) / len(dv), "wilson": w,
                 "label": "survives the study's overrides" if w[0] >= 0.05 else "does not survive",
                 "flake_found_at": fa, "flake_within_100": sum(1 for x in fa if x <= 100),
                 "flake_without_index": len(flake) - len(fa), "missing_stats": sum(1 for r in dv if r.get("missing"))}
    res["A2"] = cats
    a = b = c = dd = 0
    identical = 0
    for r in dv:
        o = run8[r["index"]]
        assert o["seed"] == r["seed"]
        new, old = r in flake, o.get("found_at") is not None
        a += new and old
        b += new and not old
        c += old and not new
        dd += not new and not old
        identical += same(r, o)
    res["A3"] = {"pairs": len(dv), "both": a, "default_only": b, "run8_only": c, "neither": dd,
                 "identical_rc_and_statistics": identical, "run8_failures": a + c,
                 "difference_newcombe": newcombe_paired(a, b, c, dd)}

    rng = random.Random(0)
    res["chains"] = {}
    for arm in CHAIN_ARMS:
        per = chain_summary([r for r in rows if r["arm"] == arm])
        k = sum(x["kills"] for x in per)
        mi, si = boot(per, rng)
        res["chains"][arm] = {"per_chain": per, "chains": len(per),
                              "valid": sum(x["valid"] for x in per), "sessions": sum(x["sessions"] for x in per),
                              "kills": k, "mean_kills": k / len(per), "mean_kills_interval": mi,
                              "kills_without_index": sum(x["kills_without_index"] for x in per),
                              "without_index_share": (sum(x["kills_without_index"] for x in per) / k) if k else None,
                              "without_index_share_interval": si,
                              "found_at_1": sum(x["found_at_1"] for x in per),
                              "kills_after_first": sum(x["kills_after_first"] for x in per),
                              "without_index_after_first": sum(x["without_index_after_first"] for x in per)}
    nodb = {(r["chain"], r["mutation"]): r for r in rows if r["arm"] == "seeded_nodb"}
    sdb = [r for r in rows if r["arm"] == "shareddb"]
    pairs = [(r, nodb[(r["chain"], r["mutation"])]) for r in sdb if (r["chain"], r["mutation"]) in nodb]
    both_valid = [(r, s) for r, s in pairs if valid(r) and valid(s)]
    ident = sum(same(r, s) for r, s in both_valid)
    res["B1"] = {"pairs": len(pairs), "both_valid": len(both_valid), "identical": ident,
                 "label": "database inert under the fork's default phases" if both_valid and ident == len(both_valid)
                 else "database changes outcomes"}
    re_ = res["chains"]["shareddb_reuse"]
    share_rel = rel["kills_without_index"] / rel["kills"]
    kills_in = re_["mean_kills_interval"][0] <= rel["kills"] <= re_["mean_kills_interval"][1]
    share_in = re_["without_index_share_interval"][0] <= share_rel <= re_["without_index_share_interval"][1]
    res["B2"] = {"released_kills": rel["kills"], "released_without_index_share": share_rel,
                 "reuse_mean_kills": re_["mean_kills"], "reuse_mean_kills_interval": re_["mean_kills_interval"],
                 "reuse_without_index_share": re_["without_index_share"],
                 "reuse_without_index_share_interval": re_["without_index_share_interval"],
                 "released_kills_inside": kills_in, "released_share_inside": share_in,
                 "label": "yes" if kills_in and share_in else ("no" if not kills_in and not share_in else "partly")}
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "x") as f:
        json.dump(res, f, indent=1)
    print(json.dumps({"A1": {k: res["A1"][k] for k in ("flake_failures", "valid", "wilson", "label")},
                      "A2": cats, "A3": {k: v for k, v in res["A3"].items()},
                      "B1": res["B1"], "B2": res["B2"]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
