"""AMENDMENT-10 analysis (sealed): run-13 sessions against unmutated hyperlink, run-8, run-12 and the released sweep.

Usage: python3 -B scripts/analyze_amendment10.py run-13
Standard library only. Writes results/<run>/analysis.json (refuses to overwrite).
"""
import collections
import csv
import glob
import hashlib
import json
import math
import os
import random
import re
import statistics
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(PKG, "src"))
import pbt_a3 as a3  # noqa: E402

IDN = "src/hyperlink/test/test_hypothesis.py::TestHypothesisStrategies::test_hostnames_idn"
INDEXLESS = (109, 146, 508, 605)
SIGNATURE = ("FailedHealthCheck", "DeadlineExceeded", "Flaky")
Z = 1.959963984540054
N_TESTS = 75
Z_BONF = statistics.NormalDist().inv_cdf(1 - 0.05 / (2 * N_TESTS))
B = 10000
RELEASED_KILLS = 30
MUTMUT_INIT = os.path.join(a3.ROOT, "cache", "src", "saviravi__mutmut", "mutmut", "__init__.py")
RAW_DIR = os.path.dirname(a3.RAW_LOG)
RAW_HEAD = re.compile(r"^(\d+) :\s+\['([a-z_]+)")
RAW_ITEM = re.compile(r"::(\w+)-(\d+)-(\d+)-(None|\d+)-([\d.]+)'")


def wilson(k, n, z=Z):
    if n == 0:
        return None
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [max(0.0, mid - half), min(1.0, mid + half)]


def newcombe_paired(a, b, c, d, z=Z):
    """Newcombe (1998) method 10 for p_1 - p_2; a both, b first only, c second only, d neither."""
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


def cp_upper_one_sided(n, alpha=0.05):
    """Clopper-Pearson one-sided upper bound for 0 events in n trials."""
    return 1 - alpha ** (1 / n) if n else None


def valid(r):
    return "error" not in r and not r.get("timed_out") and r.get("rc") in (0, 1)


def same(r, s):
    """Equal exit code and equal (totalcalls, validcount, foundidx), as AMENDMENT-9 fixed it."""
    key = lambda x: None if x.get("test") is None else (x["test"]["totalcalls"], x["test"]["validcount"],  # noqa: E731
                                                        x["test"]["foundidx"])
    return r.get("rc") == s.get("rc") and key(r) == key(s)


def read_jsonl(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def quantiles(v):
    v = sorted(v)
    return [v[int(0.025 * len(v))], v[int(0.975 * len(v)) - 1]]


def released_reading():
    """E0: what a released 'Killed' means, read from the sweep CSV, the raw mutmut logs and the fork's source."""
    with open(a3.SWEEP_CSV, newline="") as f:
        rows = list(csv.DictReader(f))
    status = collections.defaultdict(set)
    for r in rows:
        status[(r["filename"], int(r["mutation"]))].add(r["status"])
    raw, raw_items = {}, {}
    for fn in sorted(glob.glob(os.path.join(RAW_DIR, "*.txt"))):
        project = os.path.basename(fn)[:-4]
        with open(fn) as f:
            for line in f:
                m = RAW_HEAD.match(line)
                if m:
                    raw[(project, int(m.group(1)))] = m.group(2)
                    raw_items[(project, int(m.group(1)))] = [
                        {"test": t, "totalcalls": int(a), "validcount": int(b),
                         "foundidx": None if fi == "None" else int(fi), "time": float(s)}
                        for t, a, b, fi, s in RAW_ITEM.findall(line)]
    cross = collections.Counter(f"{raw.get(k)} -> {min(v)}" for k, v in status.items())
    absent = collections.Counter(v for k, v in raw.items() if k not in status)
    hyper = [r for r in rows if r["filename"] == "hyperlink" and r["test"] == IDN]
    idn_found = {int(r["mutation"]) for r in hyper if r["foundidx"] not in ("", "None", "nan")}
    killed = {int(r["mutation"]) for r in hyper if r["status"] == "Killed"}
    four = {}
    for m in INDEXLESS:
        items = raw_items[("hyperlink", m)]
        own = [x for x in items if x["test"] == "test_hostnames_idn"]
        four[str(m)] = {"raw_status": raw[("hyperlink", m)], "csv_status": min(status[("hyperlink", m)]),
                        "pbt_records": len(items), "idn_record": own[0] if own else None,
                        "other_tests_with_index": [{"test": x["test"], "found_at": x["foundidx"] + 1}
                                                   for x in items if x["foundidx"] is not None],
                        "pbts_without_record": sorted({r["test"].split("::")[-1] for r in rows
                                                       if r["filename"] == "hyperlink"}
                                                      - {x["test"] for x in items})}
    with open(MUTMUT_INIT) as f:
        src = f.read()
    fork = {"file": os.path.relpath(MUTMUT_INIT, a3.ROOT), "sha256": hashlib.sha256(src.encode()).hexdigest(),
            "timeout_returns_bad_timeout": "except TimeoutError:\n            return BAD_TIMEOUT" in src,
            "slow_kill_returns_ok_suspicious": "return OK_SUSPICIOUS, \"K--\" + pytest_output" in src,
            "timeout_is_ten_times_baseline": "timeout=config.baseline_time_elapsed * 10" in src}
    timeouts_in_csv = sum(1 for k in status if raw.get(k) == "bad_timeout")
    return {"csv_mutants": len(status), "csv_mutants_with_mixed_status": sum(len(v) > 1 for v in status.values()),
            "raw_records": len(raw), "raw_status_counts": dict(collections.Counter(raw.values())),
            "crosswalk_raw_to_csv_per_mutant": dict(cross), "raw_mutants_absent_from_csv": dict(absent),
            "timeouts_in_csv": timeouts_in_csv,
            "timeout_label": ("timed-out mutants are absent from the released CSV"
                              if timeouts_in_csv == 0 and absent.get("bad_timeout", 0) > 0
                              else "timed-out mutants appear in the released CSV"),
            "hyperlink": {"mutants": len(hyper), "killed": len(killed), "idn_finds": len(idn_found),
                          "killed_without_idn_find": sorted(killed - idn_found),
                          "raw_status_counts": dict(collections.Counter(raw[("hyperlink", int(r["mutation"]))]
                                                                       for r in hyper))},
            "indexless_four": four, "mutmut_fork": fork}


def matrix(rows, arm, targets, n):
    """kill[target][j] in {0, 1} for valid sessions, None otherwise."""
    out = {t: [None] * n for t in targets}
    for r in rows:
        if r["arm"] == arm and r["target"] in out:
            out[r["target"]][r["j"] - 1] = (1 if r["rc"] == 1 else 0) if valid(r) else None
    return out


def expected_kills(mat, ids, weights):
    total = 0.0
    for m in ids:
        num = sum(w * k for w, k in zip(weights, mat[m]) if k is not None)
        den = sum(w for w, k in zip(weights, mat[m]) if k is not None)
        total += num / den if den else 0.0
    return total


def paired_counts(x, y):
    a = b = c = d = 0
    for u, v in zip(x, y):
        if u is None or v is None:
            continue
        a += u and v
        b += u and not v
        c += v and not u
        d += not u and not v
    return a, b, c, d


def main():
    run = sys.argv[1]
    out_path = os.path.join(PKG, "results", run, "analysis.json")
    if os.path.exists(out_path):
        sys.exit(f"refusing to overwrite {out_path}")
    meta = json.load(open(os.path.join(PKG, "results", run, "run-meta.json")))
    rows = read_jsonl(os.path.join(PKG, "results", run, "sessions.jsonl"))
    n = meta["pairs_per_target"]
    ids = meta["mutations"]
    res = {"amendment": 10, "run": run, "pairs_per_target": n, "z_bonferroni": Z_BONF, "E0": released_reading()}

    mats = {arm: matrix(rows, arm, [0, *ids], n) for arm in ("default", "override")}
    per = {}
    for m in ids:
        e = {}
        for arm in ("default", "override"):
            ks = [k for k in mats[arm][m] if k is not None]
            a, b, c, d = paired_counts(mats[arm][m], mats[arm][0])
            e[arm] = {"valid": len(ks), "kills": sum(ks), "rate": sum(ks) / len(ks) if ks else None,
                      "pairs_vs_unmutated": [a, b, c, d], "excess_bonferroni": newcombe_paired(a, b, c, d, Z_BONF),
                      "excess_95": newcombe_paired(a, b, c, d)}
            e[arm]["detected_beyond_unmutated"] = e[arm]["excess_bonferroni"][1] > 0
        a, b, c, d = paired_counts(mats["default"][m], mats["override"][m])
        e["default_minus_override"] = {"pairs": [a, b, c, d], "bonferroni": newcombe_paired(a, b, c, d, Z_BONF),
                                       "discordant": b + c}
        rs = [r for r in rows if r["target"] == m and r["arm"] == "default"]
        e["default_causes"] = dict(collections.Counter(c for r in rs for c in r.get("causes", [])))
        e["default_signature_sessions"] = sum(1 for r in rs if valid(r) and r["rc"] == 1
                                              and any(s in r.get("causes", []) for s in SIGNATURE))
        per[str(m)] = e
    res["per_mutant"] = per

    unm = {}
    for arm in ("default", "override"):
        ks = [k for k in mats[arm][0] if k is not None]
        unm[arm] = {"valid": len(ks), "failures": sum(ks), "wilson": wilson(sum(ks), len(ks))}
    res["unmutated"] = unm

    e1 = {}
    for m in INDEXLESS:
        p = per[str(m)]["default"]
        sig = per[str(m)]["default_signature_sessions"]
        suite = sorted((r for r in rows if r["arm"] == "suite" and r["target"] == m), key=lambda r: r["j"])
        e1[str(m)] = {"valid": p["valid"], "kills": p["kills"], "kill_wilson": wilson(p["kills"], p["valid"]),
                      "signature_sessions": sig,
                      "signature_upper_one_sided_95": cp_upper_one_sided(p["valid"]) if sig == 0 else None,
                      "excess_bonferroni": p["excess_bonferroni"],
                      "label": "deadline or health-check signature" if sig > 0 else f"no signature in {p['valid']} sessions",
                      "suite": [{"j": r["j"], "rc": r.get("rc"), "failed": r.get("failed"), "causes": r.get("causes"),
                                 "idn_stats": (r.get("stats") or {}).get(IDN)} for r in suite]}
    carried = sum(1 for v in e1.values() if v["signature_sessions"] > 0)
    suite0 = sorted((r for r in rows if r["arm"] == "suite" and r["target"] == 0), key=lambda r: r["j"])
    res["E1"] = {"per_id": e1, "ids_with_signature": carried,
                 "label": {4: "all 4 carry a deadline or health-check signature", 0: "none of the 4 carries one"}.get(
                     carried, f"{carried} of 4 carry one"),
                 "suite_unmutated": [{"j": r["j"], "rc": r.get("rc"), "failed": r.get("failed"),
                                      "causes": r.get("causes")} for r in suite0]}

    ones = [1.0] * n
    k_def, k_ovr = expected_kills(mats["default"], ids, ones), expected_kills(mats["override"], ids, ones)
    rng = random.Random(0)
    bd, bo, bdelta, bfrac = [], [], [], []
    for _ in range(B):
        w = [0.0] * n
        for _ in range(n):
            w[rng.randrange(n)] += 1.0
        x, y = expected_kills(mats["default"], ids, w), expected_kills(mats["override"], ids, w)
        bd.append(x)
        bo.append(y)
        bdelta.append(x - y)
        bfrac.append((x - y) / (RELEASED_KILLS - y) if RELEASED_KILLS != y else float("nan"))
    ci_d, ci_o, ci_delta, ci_frac = quantiles(bd), quantiles(bo), quantiles(bdelta), quantiles(bfrac)
    if ci_d[0] <= RELEASED_KILLS <= ci_d[1]:
        label = "defaults close the gap"
    elif ci_delta[0] > 0:
        label = "defaults close part of the gap"
    else:
        label = "defaults do not close the gap"
    run12 = json.load(open(os.path.join(PKG, "results", "run-12", "analysis.json")))
    idn_finds = res["E0"]["hyperlink"]["idn_finds"]
    res["E2"] = {"expected_kills_default": k_def, "expected_kills_default_interval": ci_d,
                 "expected_kills_override": k_ovr, "expected_kills_override_interval": ci_o,
                 "delta": k_def - k_ovr, "delta_interval": ci_delta,
                 "gap_fraction_closed": (k_def - k_ovr) / (RELEASED_KILLS - k_ovr), "gap_fraction_interval": ci_frac,
                 "released_kills": RELEASED_KILLS, "released_idn_finds": idn_finds,
                 "released_kills_inside_default": ci_d[0] <= RELEASED_KILLS <= ci_d[1],
                 "released_idn_finds_inside_default": ci_d[0] <= idn_finds <= ci_d[1],
                 "released_idn_finds_inside_override": ci_o[0] <= idn_finds <= ci_o[1],
                 "run12_seeded_nodb_mean_kills": run12["chains"]["seeded_nodb"]["mean_kills"],
                 "run12_seeded_nodb_interval": run12["chains"]["seeded_nodb"]["mean_kills_interval"],
                 "bootstrap": "resample the 40 seed indices j with replacement, the same draw for both arms and all "
                              "75 mutants; B = 10,000, resampling stream 0, percentile interval",
                 "label": label}

    res["E3"] = {arm: {"detected_beyond_unmutated_bonferroni": sum(per[str(m)][arm]["detected_beyond_unmutated"]
                                                                   for m in ids),
                       "mutants_with_any_kill": sum(1 for m in ids if per[str(m)][arm]["kills"] > 0)}
                 for arm in ("default", "override")}
    res["E3"]["default_vs_override"] = {
        "mutants_with_discordant_pairs": sum(1 for m in ids if per[str(m)]["default_minus_override"]["discordant"]),
        "discordant_session_pairs": sum(per[str(m)]["default_minus_override"]["discordant"] for m in ids),
        "mutants_interval_excludes_zero": sum(1 for m in ids if per[str(m)]["default_minus_override"]["bonferroni"][1] > 0
                                              or per[str(m)]["default_minus_override"]["bonferroni"][2] < 0)}

    run8 = {r["index"]: r for r in read_jsonl(os.path.join(PKG, "results", "run-8", "sessions.jsonl"))}
    r12 = {r["index"]: r for r in read_jsonl(os.path.join(PKG, "results", "run-12", "sessions.jsonl"))
           if r["arm"] == "default"}
    d0 = {r["j"]: r for r in rows if r["arm"] == "default" and r["target"] == 0}
    o0 = {r["j"]: r for r in rows if r["arm"] == "override" and r["target"] == 0}
    res["E4"] = {
        "unmutated_default_equal_run12": sum(1 for j, r in d0.items() if r12[j]["seed"] == r["seed"] and same(r, r12[j])),
        "unmutated_override_equal_run8": sum(1 for j, r in o0.items() if run8[j]["seed"] == r["seed"] and same(r, run8[j])),
        "causes_by_arm": {arm: dict(collections.Counter(c for r in rows if r["arm"] == arm for c in r.get("causes", [])))
                          for arm in ("default", "override", "suite")},
        "sessions": len(rows), "valid": sum(valid(r) for r in rows),
        "timed_out": sum(bool(r.get("timed_out")) for r in rows), "errors": sum("error" in r for r in rows),
        "seconds_indexless_default": {str(m): [min(r["seconds"] for r in rows if r["arm"] == "default" and r["target"] == m),
                                               max(r["seconds"] for r in rows if r["arm"] == "default" and r["target"] == m)]
                                      for m in INDEXLESS}}
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "x") as f:
        json.dump(res, f, indent=1)
    print(json.dumps({"E0": {k: res["E0"][k] for k in ("csv_mutants_with_mixed_status", "timeouts_in_csv", "timeout_label",
                                                       "hyperlink")},
                      "E1": {k: res["E1"][k] for k in ("ids_with_signature", "label")},
                      "E2": {k: v for k, v in res["E2"].items() if k != "bootstrap"}, "E3": res["E3"],
                      "E4": {k: res["E4"][k] for k in ("unmutated_default_equal_run12", "unmutated_override_equal_run8",
                                                       "causes_by_arm", "timed_out", "errors")}}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
