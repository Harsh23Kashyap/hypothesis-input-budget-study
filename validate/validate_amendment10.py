"""Second implementation for AMENDMENT-10 and AMENDMENT-11 (run-13). Imports nothing from src/ or scripts/.

Inputs: the 6,105 run-13 session receipts (own parse of the pytest stdout: statistics blocks, causes, failed test
ids, seed flag, plugin, node ids, hashed input files), results/run-13/sessions.jsonl, run-meta.json, run-end.json,
analysis.json, results/run-13-a11/analysis.json, run-12's default sessions, run-8's sessions, the released sweep
CSV and raw sweep logs, the mutmut fork's source, results/amendment-5-mutant-locations.json and the definitions in
AMENDMENT-10.md and AMENDMENT-11.md.

Recomputes E0 (own reading of the CSV and raw logs), E1 (own cause detection, Wilson, Newcombe method 10 at the
Bonferroni z, one-sided Clopper-Pearson), E2 (the seed bootstrap's exact distribution by convolution, plus an own
Monte Carlo stream), E3, E4 and AMENDMENT-11's corrected label, identity counts and independent-seed reference
(exact binomial). Checks seals, the seed rule, the design counts and the mutant hashes (regenerated with
validate/a3_mutant_driver.py in the pinned venv), then plants corruptions in copies of the inputs and checks that
each is rejected.

Usage: environment/.venv/bin/python -B validate/validate_amendment10.py --out results/amendment-10-validation.json
"""
import argparse
import ast
import copy
import csv
import glob
import gzip
import hashlib
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.path.abspath(os.path.join(PKG, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "toolkit"))
from prt import integrity  # noqa: E402

RES = os.path.join(PKG, "results")
RUN13, RUN13A11 = os.path.join(RES, "run-13"), os.path.join(RES, "run-13-a11")
CACHE = os.path.join(ROOT, "cache", "src")
DATA = os.path.join(CACHE, "ucsd-salad__python-pbt-eval", "mutation-testing", "data")
SWEEP = os.path.join(DATA, "param_sweep_times_df.csv")
RAW = os.path.join(DATA, "raw_data", "param_sweep")
FORK_INIT = os.path.join(CACHE, "saviravi__mutmut", "mutmut", "__init__.py")
TREE = os.path.join(CACHE, "python-hyper__hyperlink@ec7d1726")
A3_PY = os.path.join(PKG, "environment", "a3", ".venv", "bin", "python")
IDN = "src/hyperlink/test/test_hypothesis.py::TestHypothesisStrategies::test_hostnames_idn"
TEST_FILE = IDN.split("::")[0]
SEALS = ["results/freeze.json", "results/freeze-amendment-1.json", "results/freeze-amendment-2.json",
         "results/freeze-amendment-3.json", "results/freeze-amendment-3-analysis.json", "results/freeze-amendment-4.json",
         "results/freeze-amendment-5.json", "results/freeze-amendment-6.json", "results/freeze-amendment-7.json",
         "results/freeze-amendment-8.json", "results/freeze-amendment-9.json", "results/freeze-amendment-10.json",
         "results/freeze-amendment-11.json"]
INDEXLESS = [109, 146, 508, 605]
N_PAIRS, N_IDS, N_SUITE = 40, 75, 5
Z95 = 1.959963984540054
TOL_CI = 1e-6           # proportions, Wilson, Newcombe, Clopper-Pearson, binomial tails (closed forms)
TOL_KILLS = 0.3         # AMENDMENT-10 Validation scope: bootstrap intervals within 0.3 kills
B_MC, MC_STREAM = 10000, 20261213
BLOCK = re.compile(r"^\|{8}$")
CAUSE_RE = {"Domain too long": re.compile(r"Domain too long"),
            "FailedHealthCheck": re.compile(r"\bFailedHealthCheck\b"),
            "DeadlineExceeded": re.compile(r"\bDeadlineExceeded\b"),
            "Flaky": re.compile(r"\bFlaky\b"),
            "Unsatisfiable": re.compile(r"\bUnsatisfiable\b")}
SIGNATURE = ("FailedHealthCheck", "DeadlineExceeded", "Flaky")
SIG_E_LINE = re.compile(r"^E\s+.*\b(FailedHealthCheck|DeadlineExceeded|Flaky)\b", re.M)
FAILED_RE = re.compile(r"^(?:FAILED|ERROR) (\S+)", re.M)


# own statistics

def z_bonf(m):
    """Two-sided normal quantile at alpha 0.05 / m, by bisection on erfc."""
    target = 0.05 / m
    lo, hi = 0.0, 10.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if math.erfc(mid / math.sqrt(2)) > target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def wilson(k, n, z=Z95):
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, mid - half), min(1.0, mid + half)


def newcombe_paired(a, b, c, d, z=Z95):
    """Newcombe (1998) method 10 for p1 - p2 (proportions); a both, b first only, c second only, d neither."""
    n = a + b + c + d
    p1, p2 = (a + b) / n, (a + c) / n
    l1, u1 = wilson(a + b, n, z)
    l2, u2 = wilson(a + c, n, z)
    den = (a + b) * (c + d) * (a + c) * (b + d)
    num = a * d - b * c
    if num > 0:
        num = max(num - n / 2, 0)
    phi = num / math.sqrt(den) if den else 0.0
    th = p1 - p2
    lo = th - math.sqrt(max((p1 - l1) ** 2 - 2 * phi * (p1 - l1) * (u2 - p2) + (u2 - p2) ** 2, 0))
    hi = th + math.sqrt(max((p2 - l2) ** 2 - 2 * phi * (p2 - l2) * (u1 - p1) + (u1 - p1) ** 2, 0))
    return th, lo, hi


def cp_upper_zero(n, alpha=0.05):
    """One-sided Clopper-Pearson upper bound for 0 events in n: 1 - alpha ** (1 / n)."""
    return 1 - alpha ** (1 / n)


def binom_pmf(n, p):
    return [math.comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(n + 1)]


def binom_central(n, p):
    pmf, cdf, lo, hi = binom_pmf(n, p), 0.0, None, None
    for k, x in enumerate(pmf):
        cdf += x
        if lo is None and cdf >= 0.025:
            lo = k
        if hi is None and cdf >= 0.975:
            hi = k
    return lo, hi


def binom_tail(n, p, k):
    return sum(binom_pmf(n, p)[k:])


def exact_boot_quantiles(values, scale):
    """Exact distribution of mean(values[J_1..J_n]) * scale... here: sum over n iid uniform draws from `values`
    (integers) divided by n; returns the 2.5% and 97.5% quantiles (smallest x with CDF >= q)."""
    n = len(values)
    lo_v, hi_v = min(values), max(values)
    width = hi_v - lo_v
    pmf1 = [0.0] * (width + 1)
    for v in values:
        pmf1[v - lo_v] += 1 / n
    dist = [1.0]
    for _ in range(n):
        new = [0.0] * (len(dist) + width)
        for i, x in enumerate(dist):
            if x:
                for j, y in enumerate(pmf1):
                    if y:
                        new[i + j] += x * y
        dist = new
    out, cdf = {}, 0.0
    for s, x in enumerate(dist):
        cdf += x
        for q in (0.025, 0.975):
            if q not in out and cdf >= q - 1e-12:
                out[q] = (s + n * lo_v) / n * scale
    return out[0.025], out[0.975]


def mc_boot(per_j_a, per_j_b, gap_base):
    """Own Monte Carlo seed bootstrap (random.Random(MC_STREAM), nearest-rank quantiles) for K_a, delta, gap fraction."""
    rng = random.Random(MC_STREAM)
    n = len(per_j_a)
    ka, de, gf = [], [], []
    for _ in range(B_MC):
        idx = [rng.randrange(n) for _ in range(n)]
        a = sum(per_j_a[i] for i in idx) / n
        b = sum(per_j_b[i] for i in idx) / n
        ka.append(a)
        de.append(a - b)
        gf.append((a - b) / (gap_base - b) if gap_base != b else 0.0)
    q = lambda xs: (sorted(xs)[math.ceil(0.025 * B_MC) - 1], sorted(xs)[math.ceil(0.975 * B_MC) - 1])  # noqa: E731
    return q(ka), q(de), q(gf)


# loading

def jsonl(path):
    with open(path) as f:
        return [json.loads(x) for x in f if x.strip()]


def parse_stats(stdout):
    out, cur = {}, None
    for line in stdout.splitlines():
        s = line.strip()
        if BLOCK.match(s):
            if cur and "node" in cur and "bbbtotalex" in cur["vals"]:
                out[cur["node"]] = (cur["vals"].get("bbbtotalex"), cur["vals"].get("bbbtotalvalid"), cur["vals"].get("bbbfirstbug"))
            cur = {"vals": {}}
            continue
        if cur is None:
            continue
        if "node" not in cur:
            if s:
                cur["node"] = s
            continue
        key, sep, val = s.partition(":")
        if sep and key in ("bbbtotalex", "bbbtotalvalid", "bbbfirstbug"):
            cur["vals"][key] = None if val == "None" else int(val)
    return out


def load_receipt(path):
    with gzip.open(os.path.join(PKG, path)) as f:
        rc = json.load(f)
    files = {}
    for p, digest in rc["input_sha256"].items():
        m = re.search(r"/hyperlink/(src/.*)$", p)
        files[m.group(1) if m else p] = digest
    cmd, out = rc["cmd"], rc["stdout"]
    stats = parse_stats(out)
    return {"stats": stats.get(IDN), "all_stats": stats, "rc": rc["returncode"], "timed_out": rc["timed_out"],
            "seconds": rc["seconds"],
            "causes": sorted(k for k, r in CAUSE_RE.items() if r.search(out)),
            "signature_e_line": bool(SIG_E_LINE.search(out)),
            "failed": sorted(set(FAILED_RE.findall(out))),
            "seed": next((int(a.split("=", 1)[1]) for a in cmd if a.startswith("--hypothesis-seed=")), None),
            "nodes": [a for a in cmd if "::" in a], "suite_dir": "src/hyperlink/test" in cmd,
            "profile_a10": "a10_profile" in cmd, "no_cache": "no:cacheprovider" in cmd, "files": files}


def load_raw():
    recs = {}
    for fn in sorted(glob.glob(os.path.join(RAW, "*.txt"))):
        proj = os.path.basename(fn)[:-4]
        with open(fn) as f:
            for line in f:
                if not line.strip():
                    continue
                mid, _, rest = line.partition(":")
                items = ast.literal_eval(rest.strip())
                m = re.match(r"^(ok_killed|ok_suspicious|bad_survived|bad_timeout)", items[0] if items else "")
                tests = []
                for k, it in enumerate(items):
                    body = it.split("--", 1)[1] if k == 0 and "--" in it else it
                    parts = body.rsplit("-", 4)
                    if len(parts) == 5 and "::" in parts[0]:
                        tests.append({"test": parts[0], "totalcalls": int(parts[1]), "validcount": int(parts[2]),
                                      "foundidx": None if parts[3] == "None" else int(parts[3]), "time": float(parts[4])})
                recs[(proj, int(mid.strip()))] = {"status": m.group(1) if m else None, "tests": tests}
    return recs


def load_csv():
    rows = []
    with open(SWEEP, newline="") as f:
        for r in csv.DictReader(f):
            fi = r["foundidx"].strip()
            rows.append({"project": r["filename"].strip(), "mutation": int(r["mutation"].strip()), "status": r["status"].strip(),
                         "test": r["test"].strip(), "foundidx": None if fi in ("None", "", "nan") else int(float(fi))})
    return rows


def regenerate_mutants(locs):
    out = {}
    tmp = tempfile.mkdtemp(prefix="a10-val-")
    try:
        for m in locs:
            d = os.path.join(tmp, str(m["mutation"]))
            os.makedirs(os.path.join(d, os.path.dirname(m["file"])))
            shutil.copyfile(os.path.join(TREE, m["file"]), os.path.join(d, m["file"]))
            p = subprocess.run([A3_PY, "-B", os.path.join(PKG, "validate", "a3_mutant_driver.py"), d, m["file"], str(m["local"])],
                               capture_output=True, text=True, env={"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"})
            out[m["mutation"]] = json.loads(p.stdout)["sha256"] if p.returncode == 0 else None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return out


def load_state():
    st = {"rows": jsonl(os.path.join(RUN13, "sessions.jsonl")),
          "meta": json.load(open(os.path.join(RUN13, "run-meta.json"))),
          "end": json.load(open(os.path.join(RUN13, "run-end.json"))),
          "an": json.load(open(os.path.join(RUN13, "analysis.json"))),
          "an11": json.load(open(os.path.join(RUN13A11, "analysis.json"))),
          "run12": [r for r in jsonl(os.path.join(RES, "run-12", "sessions.jsonl")) if r["arm"] == "default"],
          "run8": jsonl(os.path.join(RES, "run-8", "sessions.jsonl")),
          "record": json.load(open(os.path.join(RES, "amendment-10-run.json"))),
          "csv": load_csv(), "raw": load_raw(),
          "locs": json.load(open(os.path.join(RES, "amendment-5-mutant-locations.json")))}
    with open(FORK_INIT) as f:
        st["fork_src"] = f.read()
    st["fork_sha"] = integrity.sha256_file(FORK_INIT)
    st["receipts"] = {r["name"]: load_receipt(r["receipt"]) for r in st["rows"]}
    st["receipt_files"] = sorted(os.listdir(os.path.join(RES, "receipts", "run-13")))
    st["tree_test_sha"] = integrity.sha256_file(os.path.join(TREE, TEST_FILE))
    an_rc = {}
    for name in ("run-13-analysis", "run-13-a11-analysis"):
        with gzip.open(os.path.join(RES, "receipts", name + ".json.gz")) as f:
            an_rc[name] = json.load(f)
    st["an_receipts"] = an_rc
    st["sha"] = {}
    for p in ("results/run-13/sessions.jsonl", "results/run-13/run-meta.json", "results/run-13/run-end.json",
              "results/run-13/analysis.json", "results/run-13-a11/analysis.json", "results/run-12/sessions.jsonl",
              "results/run-8/sessions.jsonl", "results/amendment-10-run.json", "results/amendment-5-mutant-locations.json",
              "results/freeze-amendment-10.json", "results/freeze-amendment-11.json"):
        st["sha"][p] = integrity.sha256_file(os.path.join(PKG, p))
    st["sha"][os.path.relpath(SWEEP, ROOT)] = integrity.sha256_file(SWEEP)
    st["sha"][os.path.relpath(FORK_INIT, ROOT)] = st["fork_sha"]
    st["regen"] = regenerate_mutants(st["locs"]["mutants"])
    return st


# recomputation

def valid(r):
    return "error" not in r and not r.get("timed_out") and r.get("rc") in (0, 1)


def stat3(t):
    return None if t is None else (t.get("totalcalls"), t.get("validcount"), t.get("foundidx"))


def seed_rule(j):
    return int(hashlib.sha256(f"amendment-4:hyperlink:idn-baseline:{j}".encode()).hexdigest()[:12], 16)


def released(st):
    csvr, raw = st["csv"], st["raw"]
    status = {}
    for r in csvr:
        status.setdefault((r["project"], r["mutation"]), set()).add(r["status"])
    mixed = sum(len(v) > 1 for v in status.values())
    raw_counts = {}
    for v in raw.values():
        raw_counts[v["status"]] = raw_counts.get(v["status"], 0) + 1
    cross, absent = {}, {}
    for key, v in raw.items():
        if key in status:
            k = f"{v['status']} -> {sorted(status[key])[0]}"
            cross[k] = cross.get(k, 0) + 1
        else:
            absent[v["status"]] = absent.get(v["status"], 0) + 1
    t_in_csv = sum(1 for key, v in raw.items() if v["status"] == "bad_timeout" and key in status)
    label = ("timed-out mutants are absent from the released CSV" if t_in_csv == 0 and raw_counts.get("bad_timeout", 0) > 0
             else "timed-out mutants appear in the released CSV")
    hl = {m: s for (p, m), s in status.items() if p == "hyperlink"}
    killed = sorted(m for m, s in hl.items() if "Killed" in s)
    idn_find = {r["mutation"] for r in csvr if r["project"] == "hyperlink" and r["test"] == IDN
                and r["status"] == "Killed" and r["foundidx"] is not None}
    without = sorted(m for m in killed if m not in idn_find)
    hl_raw = {m: v for (p, m), v in raw.items() if p == "hyperlink" and m in hl}
    hraw = {}
    for v in hl_raw.values():
        hraw[v["status"]] = hraw.get(v["status"], 0) + 1
    all_tests = sorted({t["test"].split("::")[-1] for v in hl_raw.values() for t in v["tests"]})
    four = {}
    for m in without:
        v = hl_raw[m]
        idn = next((t for t in v["tests"] if t["test"] == IDN), None)
        have = {t["test"].split("::")[-1] for t in v["tests"]}
        four[m] = {"raw_status": v["status"], "csv_status": sorted(hl[m])[0], "pbt_records": len(v["tests"]),
                   "idn_record": None if idn is None else {"test": "test_hostnames_idn", "totalcalls": idn["totalcalls"],
                                                           "validcount": idn["validcount"], "foundidx": idn["foundidx"],
                                                           "time": idn["time"]},
                   "other_tests_with_index": [{"test": t["test"].split("::")[-1], "found_at": t["foundidx"] + 1}
                                              for t in v["tests"] if t["test"] != IDN and t["foundidx"] is not None],
                   "pbts_without_record": sorted(set(all_tests) - have)}
    src = st["fork_src"]
    fork = {"timeout_returns_bad_timeout": bool(re.search(r"except TimeoutError:\s*\n\s*return BAD_TIMEOUT", src)),
            "slow_kill_returns_ok_suspicious": bool(re.search(r"return OK_SUSPICIOUS", src)),
            "timeout_is_ten_times_baseline": bool(re.search(r"baseline_time_elapsed \* 10", src))}
    return {"csv_mutants": len(status), "csv_mutants_with_mixed_status": mixed, "raw_records": len(raw),
            "raw_status_counts": raw_counts, "crosswalk_raw_to_csv_per_mutant": cross, "raw_mutants_absent_from_csv": absent,
            "timeouts_in_csv": t_in_csv, "timeout_label": label,
            "hyperlink": {"mutants": len(hl), "killed": len(killed), "idn_finds": len(idn_find & set(killed)),
                          "killed_without_idn_find": without, "raw_status_counts": hraw},
            "indexless_four": four, "mutmut_fork": {"sha256": st["fork_sha"], **fork}}


def kill_matrix(rows, arm, targets):
    mat = {t: {} for t in targets}
    for r in rows:
        if r["arm"] == arm and r["target"] in mat and valid(r):
            mat[r["target"]][r["j"]] = int(r["rc"] == 1)
    return mat


def pair_counts(x, y):
    a = b = c = d = 0
    for j in sorted(set(x) & set(y)):
        if x[j] and y[j]:
            a += 1
        elif x[j]:
            b += 1
        elif y[j]:
            c += 1
        else:
            d += 1
    return a, b, c, d


def recompute(st):
    rows, meta = st["rows"], st["meta"]
    ids = sorted(meta["mutations"])
    zb = z_bonf(N_IDS)
    out = {"z_bonferroni": zb, "E0": released(st)}
    mats = {arm: kill_matrix(rows, arm, [0] + ids) for arm in ("default", "override")}
    per = {}
    for m in ids:
        e = {}
        for arm in ("default", "override"):
            ks = list(mats[arm][m].values())
            a, b, c, d = pair_counts(mats[arm][m], mats[arm][0])
            th, lo, hi = newcombe_paired(a, b, c, d, zb)
            e[arm] = {"valid": len(ks), "kills": sum(ks), "pairs": (a, b, c, d), "excess_bonf": (th, lo, hi),
                      "excess_95": newcombe_paired(a, b, c, d), "detected": lo > 0}
        a, b, c, d = pair_counts(mats["default"][m], mats["override"][m])
        e["dmo"] = {"pairs": (a, b, c, d), "bonf": newcombe_paired(a, b, c, d, zb)}
        per[m] = e
    out["per_mutant"] = per
    out["unmutated"] = {arm: {"valid": len(mats[arm][0]), "failures": sum(mats[arm][0].values()),
                              "wilson": wilson(sum(mats[arm][0].values()), len(mats[arm][0]))} for arm in mats}
    # E1
    e1 = {}
    for m in INDEXLESS:
        rs = [r for r in rows if r["arm"] == "default" and r["target"] == m and valid(r)]
        sig = [r for r in rs if any(c in r["causes"] for c in SIGNATURE)]
        sig_e = [r for r in rs if st["receipts"][r["name"]]["signature_e_line"]]
        k = sum(r["rc"] == 1 for r in rs)
        e1[m] = {"valid": len(rs), "kills": k, "kill_wilson": wilson(k, len(rs)), "signature_sessions": len(sig),
                 "signature_sessions_e_lines": len(sig_e), "signature_upper": cp_upper_zero(len(rs)) if not sig else None,
                 "excess_bonf": per[m]["default"]["excess_bonf"],
                 "label": "deadline or health-check signature" if sig else f"no signature in {len(rs)} sessions",
                 "suite": [{"j": r["j"], "rc": r["rc"], "failed": r["failed"], "causes": r["causes"]}
                           for r in sorted((r for r in rows if r["arm"] == "suite" and r["target"] == m), key=lambda r: r["j"])]}
    n_sig = sum(v["signature_sessions"] > 0 for v in e1.values())
    out["E1"] = {"per_id": e1, "ids_with_signature": n_sig,
                 "label": ("all 4 carry a deadline or health-check signature" if n_sig == 4 else
                           "none of the 4 carries one" if n_sig == 0 else f"{n_sig} of 4 carry one")}
    # E2
    per_j = {arm: [sum(mats[arm][m].get(j, 0) for m in ids) for j in range(1, N_PAIRS + 1)] for arm in mats}
    k_arm = {arm: sum(sum(mats[arm][m].values()) / len(mats[arm][m]) for m in ids) for arm in mats}
    delta = k_arm["default"] - k_arm["override"]
    rel_k = out["E0"]["hyperlink"]["killed"]
    rel_idn = out["E0"]["hyperlink"]["idn_finds"]
    gap = delta / (rel_k - k_arm["override"]) if rel_k != k_arm["override"] else None
    ex = {arm: exact_boot_quantiles(per_j[arm], 1.0) for arm in mats}
    dj = [a - b for a, b in zip(per_j["default"], per_j["override"])]
    ex_delta = exact_boot_quantiles(dj, 1.0) if any(dj) else (0.0, 0.0)
    mc_k, mc_d, mc_g = mc_boot(per_j["default"], per_j["override"], rel_k)
    mc_ko, _, _ = mc_boot(per_j["override"], per_j["override"], rel_k)
    inside = lambda x, iv: iv[0] <= x <= iv[1]  # noqa: E731
    sealed_rule = ("defaults close the gap" if inside(rel_k, ex["default"]) else
                   "defaults close part of the gap" if ex_delta[0] > 0 else "defaults do not close the gap")
    a11_rule = ("defaults close the gap" if ex_delta[0] > 0 and inside(rel_k, ex["default"]) else
                "defaults close part of the gap" if ex_delta[0] > 0 else "defaults do not close the gap")
    out["E2"] = {"K_default": k_arm["default"], "K_override": k_arm["override"], "delta": delta, "gap_fraction": gap,
                 "exact_K_default": ex["default"], "exact_K_override": ex["override"], "exact_delta": ex_delta,
                 "mc_K_default": mc_k, "mc_K_override": mc_ko, "mc_delta": mc_d, "mc_gap_fraction": mc_g,
                 "released_kills": rel_k, "released_idn_finds": rel_idn,
                 "released_kills_inside_default": inside(rel_k, ex["default"]),
                 "released_kills_inside_override": inside(rel_k, ex["override"]),
                 "released_idn_inside_default": inside(rel_idn, ex["default"]),
                 "released_idn_inside_override": inside(rel_idn, ex["override"]),
                 "sealed_rule_label": sealed_rule, "a11_rule_label": a11_rule, "per_j": per_j}
    # E3
    e3 = {arm: {"detected": sum(per[m][arm]["detected"] for m in ids), "any_kill": sum(per[m][arm]["kills"] > 0 for m in ids)}
          for arm in mats}
    e3["dvo"] = {"mutants_discordant": sum(per[m]["dmo"]["pairs"][1] + per[m]["dmo"]["pairs"][2] > 0 for m in ids),
                 "discordant_pairs": sum(per[m]["dmo"]["pairs"][1] + per[m]["dmo"]["pairs"][2] for m in ids),
                 "excludes_zero": sum(per[m]["dmo"]["bonf"][1] > 0 or per[m]["dmo"]["bonf"][2] < 0 for m in ids)}
    out["E3"] = e3
    # E4
    r12 = {r["index"]: r for r in st["run12"]}
    r8 = {r["index"]: r for r in st["run8"] if r.get("phase") == "idn-baseline"}
    same = lambda r, s: r["rc"] == s["rc"] and stat3(r.get("test")) == stat3(s.get("test"))  # noqa: E731
    um = {arm: {r["j"]: r for r in rows if r["arm"] == arm and r["target"] == 0} for arm in mats}
    causes = {}
    for r in rows:
        for c in r.get("causes", []):
            causes.setdefault(r["arm"], {}).setdefault(c, 0)
            causes[r["arm"]][c] += 1
    secs = {m: (min(r["seconds"] for r in rows if r["arm"] == "default" and r["target"] == m),
                max(r["seconds"] for r in rows if r["arm"] == "default" and r["target"] == m)) for m in INDEXLESS}
    out["E4"] = {"unmutated_default_equal_run12": sum(1 for j, r in um["default"].items() if j in r12 and same(r, r12[j])),
                 "unmutated_override_equal_run8": sum(1 for j, r in um["override"].items() if j in r8 and same(r, r8[j])),
                 "causes_by_arm": causes, "sessions": len(rows), "valid": sum(valid(r) for r in rows),
                 "timed_out": sum(bool(r.get("timed_out")) for r in rows), "errors": sum("error" in r for r in rows),
                 "seconds_indexless_default": secs}
    # AMENDMENT-11
    by = {(r["arm"], r["target"], r["j"]): r for r in rows if r["arm"] != "suite"}
    ident = {}
    for arm in mats:
        not_all, n_same = {}, 0
        for m in ids:
            eq = sum(1 for j in range(1, N_PAIRS + 1) if (arm, m, j) in by and (arm, 0, j) in by and same(by[(arm, m, j)], by[(arm, 0, j)]))
            n_same += eq
            if eq != N_PAIRS:
                not_all[m] = (eq, N_PAIRS)
        ident[arm] = {"mutants_all_identical": N_IDS - len(not_all), "sessions_identical": n_same, "sessions": N_IDS * N_PAIRS,
                      "not_all": not_all}
    dvo = sum(1 for t in [0] + ids for j in range(1, N_PAIRS + 1)
              if ("default", t, j) in by and ("override", t, j) in by and same(by[("default", t, j)], by[("override", t, j)]))
    fails = sum(r["rc"] == 1 for r in st["run12"] if valid(r))
    nv = sum(valid(r) for r in st["run12"])
    p = fails / nv
    pw = wilson(fails, nv)
    cen = binom_central(N_IDS, p)
    out["A11"] = {"identity": ident, "default_vs_override_identical": (dvo, (N_IDS + 1) * N_PAIRS),
                  "ref": {"failures": fails, "sessions": nv, "p": p, "p_wilson": pw, "expected": N_IDS * p,
                          "expected_wilson": (N_IDS * pw[0], N_IDS * pw[1]), "central": cen,
                          "t26_p": binom_tail(N_IDS, p, 26), "t26_u": binom_tail(N_IDS, pw[1], 26),
                          "t30_p": binom_tail(N_IDS, p, 30), "t30_u": binom_tail(N_IDS, pw[1], 30),
                          "idn_inside": cen[0] <= rel_idn <= cen[1], "kills_inside": cen[0] <= rel_k <= cen[1]}}
    return out


def close(a, b, tol):
    return a is not None and b is not None and abs(a - b) <= tol


def check_all(st, seals_ok=True):
    checks = []

    def ck(name, ok, detail=None):
        c = {"check": name, "passed": bool(ok)}
        if detail is not None and not ok:
            c["detail"] = detail
        checks.append(c)

    rows, meta, end, an, a11 = st["rows"], st["meta"], st["end"], st["an"], st["an11"]
    rcp = st["receipts"]
    ids = sorted(meta["mutations"])
    ck("seals: all thirteen seals intact", seals_ok)
    # design
    pair = [r for r in rows if r["arm"] in ("default", "override")]
    suite = [r for r in rows if r["arm"] == "suite"]
    keys = [(r["arm"], r["target"], r["j"]) for r in pair]
    want_keys = {(a, t, j) for a in ("default", "override") for t in [0] + ids for j in range(1, N_PAIRS + 1)}
    ck("design: 6,080 pair sessions, one per (arm, target, j)", len(keys) == len(set(keys)) == len(want_keys) and set(keys) == want_keys,
       {"rows": len(keys), "unique": len(set(keys))})
    skeys = [(r["target"], r["j"]) for r in suite]
    ck("design: 25 suite sessions on 0 and the 4 ids, j 1 to 5",
       sorted(skeys) == sorted((t, j) for t in [0] + INDEXLESS for j in range(1, N_SUITE + 1)))
    ck("design: 75 mutation ids, equal to the released hyperlink ids",
       len(ids) == N_IDS and set(ids) == {r["mutation"] for r in st["csv"] if r["project"] == "hyperlink"})
    ck("design: names follow <arm>-t<target>-s<j>", all(r["name"] == f"{r['arm']}-t{r['target']:05d}-s{r['j']:02d}" for r in rows))
    ck("seeds: every session's seed is run-8's seed j", all(r["seed"] == seed_rule(r["j"]) for r in rows))
    ck("seeds: run-8 sessions 1 to 40 carry the same seeds",
       all(r["seed"] == seed_rule(r["index"]) for r in st["run8"] if r.get("phase") == "idn-baseline" and r["index"] <= N_PAIRS))
    # receipts
    ck("receipts: one per session, names equal", st["receipt_files"] == sorted(r["name"] + ".json.gz" for r in rows))
    bad = [r["name"] for r in rows if rcp[r["name"]]["rc"] != r["rc"] or bool(rcp[r["name"]]["timed_out"]) != bool(r["timed_out"])]
    ck("receipts: exit code and timeout equal", not bad, bad[:5])
    bad = [r["name"] for r in rows if rcp[r["name"]]["seed"] != r["seed"]]
    ck("receipts: --hypothesis-seed equals the row seed", not bad, bad[:5])
    bad = [r["name"] for r in pair if rcp[r["name"]]["stats"] != stat3(r.get("test"))]
    ck("receipts: test_hostnames_idn statistics equal (own parse)", not bad, bad[:5])
    bad = [r["name"] for r in pair if r.get("found_at") != (None if r.get("test") is None or r["test"]["foundidx"] is None
                                                           else r["test"]["foundidx"] + 1)]
    ck("rows: found_at = foundidx + 1", not bad, bad[:5])
    bad = [r["name"] for r in pair if bool(r.get("missing")) != (rcp[r["name"]]["stats"] is None)]
    ck("rows: missing flag equals the absence of statistics", not bad, bad[:5])
    bad = [r["name"] for r in rows if rcp[r["name"]]["causes"] != sorted(r["causes"])]
    ck("receipts: causes equal (own detection)", not bad, bad[:5])
    bad = [r["name"] for r in suite if rcp[r["name"]]["failed"] != r["failed"]
           or {k: v for k, v in rcp[r["name"]]["all_stats"].items()} != {k: stat3(v) for k, v in r["stats"].items()}]
    ck("receipts: suite failed tests and every test's statistics equal", not bad, bad[:5])
    ck("receipts: pair sessions run test_hostnames_idn only, suite sessions the suite directory",
       all(rcp[r["name"]]["nodes"] == [IDN] for r in pair) and all(rcp[r["name"]]["suite_dir"] and not rcp[r["name"]]["nodes"] for r in suite))
    ck("receipts: a10_profile and no cache provider in every command", all(v["profile_a10"] and v["no_cache"] for v in rcp.values()))
    ck("receipts: test file hash equals the pinned tree", all(v["files"].get(TEST_FILE) == st["tree_test_sha"] for v in rcp.values()))
    msha = meta["mutant_source_sha256"]
    bad = [r["name"] for r in rows if r["target"] and rcp[r["name"]]["files"].get(r["file"]) != msha[str(r["target"])]]
    ck("receipts: mutated file hash equals run-meta's mutant hash", not bad, bad[:5])
    bad = [r["name"] for r in rows if not r["target"] and len(rcp[r["name"]]["files"]) != 1]
    ck("receipts: unmutated sessions hash only the test file", not bad, bad[:5])
    locs = {m["mutation"]: m for m in st["locs"]["mutants"]}
    ck("mutants: regenerated sources equal run-meta's hashes (75 of 75)",
       all(st["regen"].get(m) == msha[str(m)] for m in ids) and set(map(int, msha)) == set(ids))
    ck("mutants: row file equals the AMENDMENT-5 location", all(r["file"] == locs[r["target"]]["file"] for r in rows if r["target"]))
    # run-end and record
    rcc = {}
    for r in rows:
        k = f"{r['arm']}:{r['rc']}"
        rcc[k] = rcc.get(k, 0) + 1
    ck("run-end: session, error, timeout and exit-code counts equal", end["sessions"] == len(rows) and end["errors"] == sum("error" in r for r in rows)
       and end["timed_out"] == sum(bool(r["timed_out"]) for r in rows) and end["rc_counts"] == rcc, {"rc": rcc})
    ck("run-end: missing statistics per arm equal",
       end["missing_stats"] == {a: sum(r.get("missing", False) for r in pair if r["arm"] == a) for a in ("default", "override")})
    rec = st["record"]
    ck("run record: ran, exit 0, receipts listed", rec.get("ran") is True and rec.get("exit_code") == 0)
    # analysis receipts
    for name, path in (("run-13-analysis", "results/run-13/sessions.jsonl"), ("run-13-a11-analysis", "results/run-13/sessions.jsonl")):
        ins = st["an_receipts"][name]["input_sha256"]
        hit = [v for k, v in ins.items() if k.endswith(path)]
        ck(f"analysis receipt {name}: exit 0 and sessions.jsonl hash equal",
           st["an_receipts"][name]["returncode"] == 0 and hit and all(h == st["sha"][path] for h in hit))

    rc = recompute(st)
    st["_rc"] = rc
    # E0
    e0, ae0 = rc["E0"], an["E0"]
    for k in ("csv_mutants", "csv_mutants_with_mixed_status", "raw_records", "raw_status_counts", "crosswalk_raw_to_csv_per_mutant",
              "raw_mutants_absent_from_csv", "timeouts_in_csv", "timeout_label", "hyperlink"):
        ck(f"E0 {k} equal", e0[k] == ae0[k], {"own": e0[k], "sealed": ae0[k]})
    ck("E0 indexless four: raw status, records, idn record, other finds, missing PBTs equal",
       {str(k): v for k, v in e0["indexless_four"].items()} == ae0["indexless_four"],
       {"own": e0["indexless_four"]})
    ck("E0 mutmut fork: hash and the three source facts equal",
       ae0["mutmut_fork"]["sha256"] == e0["mutmut_fork"]["sha256"] and all(
           ae0["mutmut_fork"][k] == e0["mutmut_fork"][k] is True for k in
           ("timeout_returns_bad_timeout", "slow_kill_returns_ok_suspicious", "timeout_is_ten_times_baseline")))
    ck("z Bonferroni equal (75 tests)", close(rc["z_bonferroni"], an["z_bonferroni"], 1e-9))
    # per mutant
    bad = []
    for m in ids:
        s, o = an["per_mutant"][str(m)], rc["per_mutant"][m]
        for arm in ("default", "override"):
            sa, oa = s[arm], o[arm]
            if not (sa["valid"] == oa["valid"] and sa["kills"] == oa["kills"] and tuple(sa["pairs_vs_unmutated"]) == oa["pairs"]
                    and all(close(x, y, TOL_CI) for x, y in zip(sa["excess_bonferroni"], oa["excess_bonf"]))
                    and all(close(x, y, TOL_CI) for x, y in zip(sa["excess_95"], oa["excess_95"]))
                    and sa["detected_beyond_unmutated"] == oa["detected"]):
                bad.append((m, arm))
        if tuple(s["default_minus_override"]["pairs"]) != o["dmo"]["pairs"] or not all(
                close(x, y, TOL_CI) for x, y in zip(s["default_minus_override"]["bonferroni"], o["dmo"]["bonf"])):
            bad.append((m, "dmo"))
    ck("per mutant: valid, kills, pair tables, Newcombe 95% and Bonferroni intervals, detection equal (75 x 3)", not bad, bad[:5])
    ck("unmutated: failures and Wilson equal", all(
        an["unmutated"][a]["valid"] == rc["unmutated"][a]["valid"] and an["unmutated"][a]["failures"] == rc["unmutated"][a]["failures"]
        and all(close(x, y, TOL_CI) for x, y in zip(an["unmutated"][a]["wilson"], rc["unmutated"][a]["wilson"])) for a in ("default", "override")))
    # E1
    bad = []
    for m in INDEXLESS:
        s, o = an["E1"]["per_id"][str(m)], rc["E1"]["per_id"][m]
        if not (s["valid"] == o["valid"] and s["kills"] == o["kills"] and s["signature_sessions"] == o["signature_sessions"]
                and s["label"] == o["label"] and close(s["signature_upper_one_sided_95"], o["signature_upper"], TOL_CI)
                and all(close(x, y, TOL_CI) for x, y in zip(s["kill_wilson"], o["kill_wilson"]))
                and all(close(x, y, TOL_CI) for x, y in zip(s["excess_bonferroni"], o["excess_bonf"]))
                and [{k: x[k] for k in ("j", "rc", "failed", "causes")} for x in s["suite"]] == o["suite"]):
            bad.append(m)
    ck("E1 per id: sessions, kills, Wilson, signature count, Clopper-Pearson bound, Bonferroni excess, label, suite equal", not bad, bad)
    ck("E1 signature also absent on pytest E lines (second detector)",
       all(rc["E1"]["per_id"][m]["signature_sessions_e_lines"] == rc["E1"]["per_id"][m]["signature_sessions"] for m in INDEXLESS))
    ck("E1 primary label equal", an["E1"]["label"] == rc["E1"]["label"] and an["E1"]["ids_with_signature"] == rc["E1"]["ids_with_signature"],
       {"own": rc["E1"]["label"], "sealed": an["E1"]["label"]})
    ck("E1 suite on unmutated hyperlink equal", [{k: x[k] for k in ("j", "rc", "failed", "causes")} for x in an["E1"]["suite_unmutated"]]
       == [{"j": r["j"], "rc": r["rc"], "failed": r["failed"], "causes": r["causes"]}
           for r in sorted((r for r in rows if r["arm"] == "suite" and r["target"] == 0), key=lambda r: r["j"])])
    # E2
    e2, a2 = rc["E2"], an["E2"]
    ck("E2 point values equal (K default, K override, delta, gap fraction)",
       close(e2["K_default"], a2["expected_kills_default"], 1e-9) and close(e2["K_override"], a2["expected_kills_override"], 1e-9)
       and close(e2["delta"], a2["delta"], 1e-9) and close(e2["gap_fraction"], a2["gap_fraction_closed"], 1e-9),
       {"own": [e2["K_default"], e2["K_override"], e2["delta"], e2["gap_fraction"]]})
    ck("E2 intervals within 0.3 kills of the exact bootstrap distribution (K default, K override, delta)",
       all(close(x, y, TOL_KILLS) for x, y in zip(a2["expected_kills_default_interval"], e2["exact_K_default"]))
       and all(close(x, y, TOL_KILLS) for x, y in zip(a2["expected_kills_override_interval"], e2["exact_K_override"]))
       and all(close(x, y, TOL_KILLS) for x, y in zip(a2["delta_interval"], e2["exact_delta"])),
       {"own_exact": [e2["exact_K_default"], e2["exact_K_override"], e2["exact_delta"]]})
    ck("E2 gap-fraction interval equal to the own Monte Carlo stream within 0.02",
       all(close(x, y, 0.02) for x, y in zip(a2["gap_fraction_interval"], e2["mc_gap_fraction"])))
    ck("E2 released counts and inside flags equal", a2["released_kills"] == e2["released_kills"] and a2["released_idn_finds"] == e2["released_idn_finds"]
       and a2["released_kills_inside_default"] == e2["released_kills_inside_default"]
       and a2["released_idn_finds_inside_default"] == e2["released_idn_inside_default"]
       and a2["released_idn_finds_inside_override"] == e2["released_idn_inside_override"])
    ck("E2 sealed label equal under the sealed rule", a2["label"] == e2["sealed_rule_label"], {"own": e2["sealed_rule_label"]})
    # E3
    a3 = an["E3"]
    ck("E3 equal", a3["default"] == {"detected_beyond_unmutated_bonferroni": rc["E3"]["default"]["detected"], "mutants_with_any_kill": rc["E3"]["default"]["any_kill"]}
       and a3["override"] == {"detected_beyond_unmutated_bonferroni": rc["E3"]["override"]["detected"], "mutants_with_any_kill": rc["E3"]["override"]["any_kill"]}
       and a3["default_vs_override"] == {"mutants_with_discordant_pairs": rc["E3"]["dvo"]["mutants_discordant"],
                                         "discordant_session_pairs": rc["E3"]["dvo"]["discordant_pairs"],
                                         "mutants_interval_excludes_zero": rc["E3"]["dvo"]["excludes_zero"]}, rc["E3"])
    # E4
    a4, e4 = an["E4"], rc["E4"]
    ck("E4 counts equal", all(a4[k] == e4[k] for k in ("unmutated_default_equal_run12", "unmutated_override_equal_run8", "causes_by_arm",
                                                     "sessions", "valid", "timed_out", "errors")), {k: e4[k] for k in e4 if k != "seconds_indexless_default"})
    ck("E4 shortest and longest session time per indexless id equal",
       all(tuple(a4["seconds_indexless_default"][str(m)]) == e4["seconds_indexless_default"][m] for m in INDEXLESS))
    # AMENDMENT-11
    i11, o11 = a11["identity"], rc["A11"]["identity"]
    ck("A11 identity per arm equal", all(i11[a]["mutants_all_identical"] == o11[a]["mutants_all_identical"]
                                         and i11[a]["sessions_identical"] == o11[a]["sessions_identical"] and i11[a]["sessions"] == o11[a]["sessions"]
                                         and {int(k): tuple(v) for k, v in i11[a]["mutants_not_all_identical"].items()} == o11[a]["not_all"]
                                         for a in ("default", "override")), o11)
    ck("A11 default against override identical pairs equal", tuple(a11["identity"]["default_vs_override_identical"]) == rc["A11"]["default_vs_override_identical"])
    ck("A11 corrected label equal", a11["E2_corrected"]["label"] == e2["a11_rule_label"] and a11["E2_corrected"]["sealed_label"] == a2["label"]
       and a11["E2_corrected"]["released_kills_inside_override_interval"] == e2["released_kills_inside_override"], {"own": e2["a11_rule_label"]})
    rf, sr = rc["A11"]["ref"], a11["independent_seed_reference"]
    ck("A11 reference: failures, p, Wilson, expected kills, central interval, tails, inside flags equal",
       sr["failures"] == rf["failures"] and sr["sessions"] == rf["sessions"] and close(sr["p"], rf["p"], 1e-12)
       and all(close(x, y, TOL_CI) for x, y in zip(sr["p_wilson"], rf["p_wilson"]))
       and close(sr["expected_kills"], rf["expected"], 1e-9)
       and all(close(x, y, 1e-6) for x, y in zip(sr["expected_kills_wilson"], rf["expected_wilson"]))
       and tuple(sr["binomial_central_95_at_p"]) == tuple(rf["central"])
       and close(sr["tail_at_least_26_at_p"], rf["t26_p"], TOL_CI) and close(sr["tail_at_least_26_at_wilson_upper"], rf["t26_u"], TOL_CI)
       and close(sr["tail_at_least_30_at_p"], rf["t30_p"], TOL_CI) and close(sr["tail_at_least_30_at_wilson_upper"], rf["t30_u"], TOL_CI)
       and sr["released_idn_finds_inside_central"] == rf["idn_inside"] and sr["released_kills_inside_central"] == rf["kills_inside"], rf)
    ck("A11 reference: run-12 default sessions are the fork's defaults on unmutated code (400, seeds by index)",
       len(st["run12"]) == 400 and all(r["seed"] == seed_rule(r["index"]) for r in st["run12"])
       and sorted(r["index"] for r in st["run12"]) == list(range(1, 401)))
    return checks


def corruptions(st):
    base = {k: v for k, v in st.items() if k not in ("receipts", "regen", "_rc", "raw", "csv", "fork_src")}
    base = copy.deepcopy(base)

    def first(rows, **kw):
        return next(i for i, r in enumerate(rows) if all(r.get(k) == v for k, v in kw.items()))

    def mk(fn):
        def run():
            s = copy.deepcopy(base)
            s["receipts"], s["regen"], s["fork_src"] = st["receipts"], st["regen"], st["fork_src"]
            s["raw"], s["csv"] = st["raw"], copy.deepcopy(st["csv"])
            fn(s)
            return s
        return run

    def swap_j(s):  # reorder: two sessions of mutant 109 exchange their seed index
        i = first(s["rows"], arm="default", target=109, j=3)
        k = first(s["rows"], arm="default", target=109, j=4)
        s["rows"][i]["j"], s["rows"][k]["j"] = 4, 3

    def swap_outcome(s):  # reorder: two sessions exchange outcomes
        i = first(s["rows"], arm="override", target=10, j=1)
        k = first(s["rows"], arm="override", target=10, j=2)
        for f in ("rc", "test", "causes", "found_at"):
            s["rows"][i][f], s["rows"][k][f] = s["rows"][k][f], s["rows"][i][f]

    def swap_targets(s):  # reorder: two mutants' rows exchange targets
        for r in s["rows"]:
            if r["arm"] == "default" and r["target"] in (10, 18):
                r["target"] = 18 if r["target"] == 10 else 10

    def score_up(s):
        i = first(s["rows"], arm="default", target=0, j=1)
        s["rows"][i]["test"]["totalcalls"] += 1

    def found_shift(s):
        i = next(i for i, r in enumerate(s["rows"]) if r["arm"] == "default" and r.get("found_at"))
        s["rows"][i]["found_at"] += 1

    def an_kills(s):
        s["an"]["per_mutant"]["109"]["default"]["kills"] += 1

    def an_k(s):
        s["an"]["E2"]["expected_kills_default"] += 0.5

    def an_interval(s):
        s["an"]["E2"]["expected_kills_default_interval"][1] += 1.0

    def a11_tail(s):
        s["an11"]["independent_seed_reference"]["tail_at_least_30_at_p"] *= 2

    def a11_p(s):
        s["an11"]["independent_seed_reference"]["failures"] += 1

    def drop_row(s):
        del s["rows"][first(s["rows"], arm="override", target=605, j=7)]

    def dup_row(s):
        s["rows"].append(copy.deepcopy(s["rows"][first(s["rows"], arm="default", target=146, j=9)]))

    def move_target(s):
        s["rows"][first(s["rows"], arm="default", target=508, j=12)]["target"] = 605

    def seed_up(s):
        s["rows"][first(s["rows"], arm="override", target=0, j=5)]["seed"] += 1

    def mutant_hash(s):
        s["meta"]["mutant_source_sha256"]["117"] = "0" * 64

    def drop_mut(s):
        s["meta"]["mutations"] = s["meta"]["mutations"][:-1]

    def file_hash(s):
        s["sha"]["results/run-13/sessions.jsonl"] = "0" * 64

    def suite_drop_failed(s):
        i = first(s["rows"], arm="suite", target=109, j=1)
        s["rows"][i]["failed"] = s["rows"][i]["failed"][1:]

    def csv_member(s):
        r = next(r for r in s["csv"] if r["project"] == "hyperlink" and r["mutation"] == 10)
        r["mutation"] = 11

    def rc_flip(s):
        i = first(s["rows"], arm="default", target=0, j=next(r["j"] for r in s["rows"] if r["arm"] == "default" and r["target"] == 0 and r["rc"] == 0))
        s["rows"][i]["rc"] = 1
        s["rows"][i]["causes"] = ["Domain too long"]

    def add_signature(s):
        i = first(s["rows"], arm="default", target=146, j=1)
        s["rows"][i]["causes"] = sorted(s["rows"][i]["causes"] + ["FailedHealthCheck"])

    def e1_label(s):
        s["an"]["E1"]["label"] = "1 of 4 carry one"

    def e2_label(s):
        s["an"]["E2"]["label"] = "defaults close part of the gap"

    def a11_label(s):
        s["an11"]["E2_corrected"]["label"] = "defaults close the gap"

    def e0_label(s):
        s["an"]["E0"]["timeout_label"] = "timed-out mutants appear in the released CSV"

    def csv_label(s):
        r = next(r for r in s["csv"] if r["project"] == "hyperlink" and r["status"] == "Survived" and r["test"] == IDN)
        for x in s["csv"]:
            if x["project"] == "hyperlink" and x["mutation"] == r["mutation"]:
                x["status"] = "Killed"
        r["foundidx"] = 0

    def missing_flip(s):
        s["rows"][first(s["rows"], arm="default", target=0, j=2)]["missing"] = True

    plan = [
        ("reorder: two sessions of mutant 109 swap seed index j", "reorder", swap_j),
        ("reorder: two override sessions of mutant 10 swap outcomes", "reorder", swap_outcome),
        ("reorder: mutants 10 and 18 swap their default rows", "reorder", swap_targets),
        ("score change: totalcalls + 1 on an unmutated default session", "score change", score_up),
        ("score change: found_at + 1 on a default kill with an index", "score change", found_shift),
        ("score change: sealed kills of 109 under defaults + 1", "score change", an_kills),
        ("score change: K_default + 0.5", "score change", an_k),
        ("score change: K_default interval upper end + 1", "score change", an_interval),
        ("score change: A11 tail P(X >= 30) doubled", "score change", a11_tail),
        ("score change: A11 run-12 failures + 1", "score change", a11_p),
        ("membership change: drop an override session of 605", "membership change", drop_row),
        ("membership change: duplicate a default session of 146", "membership change", dup_row),
        ("membership change: a 508 session relabelled as 605", "membership change", move_target),
        ("membership change: seed of an unmutated override session + 1", "membership change", seed_up),
        ("membership change: mutant 117's source hash in run-meta", "membership change", mutant_hash),
        ("membership change: one id dropped from run-meta's mutations", "membership change", drop_mut),
        ("membership change: sessions.jsonl hash differs from the analysis receipts", "membership change", file_hash),
        ("membership change: a suite session loses one failed test", "membership change", suite_drop_failed),
        ("membership change: a released hyperlink row moved to another mutation id", "membership change", csv_member),
        ("label flip: an unmutated default pass to failure", "label flip", rc_flip),
        ("label flip: a FailedHealthCheck cause added to a 146 session", "label flip", add_signature),
        ("label flip: missing statistics true on a session with statistics", "label flip", missing_flip),
        ("label flip: E1 'none of the 4' to '1 of 4'", "label flip", e1_label),
        ("label flip: E2 sealed label to 'part of the gap'", "label flip", e2_label),
        ("label flip: A11 corrected label to 'close the gap'", "label flip", a11_label),
        ("label flip: E0 timeout label", "label flip", e0_label),
        ("label flip: a released Survived hyperlink mutant to Killed with an idn find", "label flip", csv_label),
    ]
    res = []
    for name, kind, fn in plan:
        s = mk(fn)()
        try:
            failed = [c["check"] for c in check_all(s) if not c["passed"]]
        except Exception as e:  # a corruption that breaks a lookup is rejected too
            failed = [f"exception: {type(e).__name__}: {e}"]
        res.append({"corruption": name, "kind": kind, "rejected": bool(failed), "caught_by": failed[:3]})
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    if os.path.exists(args.out):
        sys.exit(f"refusing to overwrite {args.out}")
    t0 = time.time()
    started = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    seal_problems = {s: integrity.check_seal(PKG, s) for s in SEALS}
    st = load_state()
    checks = check_all(st, seals_ok=not any(seal_problems.values()))
    rc = st["_rc"]
    corr = corruptions(st)
    passed = all(c["passed"] for c in checks) and all(c["rejected"] for c in corr)
    e1, e2, r11 = rc["E1"], rc["E2"], rc["A11"]
    rnd = lambda xs, k=4: [round(x, k) for x in xs]  # noqa: E731
    rec = {
        "validator": "validate/validate_amendment10.py",
        "label": "second implementation", "amendment": "AMENDMENT-10.md and AMENDMENT-11.md",
        "validated": "results/run-13 (6,105 sessions), results/run-13/analysis.json, results/run-13-a11/analysis.json",
        "started": started, "seconds": round(time.time() - t0, 1),
        "command": "environment/.venv/bin/python -B validate/validate_amendment10.py --out " + os.path.relpath(args.out, PKG),
        "imports": "the standard library and toolkit prt.integrity (hashing, seal check); nothing from src/ or scripts/; "
                   "mutant sources regenerated by validate/a3_mutant_driver.py in environment/a3/.venv",
        "inputs": {**st["sha"], "receipts parsed": len(st["receipts"]) + 2},
        "tolerances": {"counts, pair tables, identity counts, labels, ids, seeds, hashes, central interval": "exact",
                       "Wilson, Newcombe, Clopper-Pearson, binomial tails": f"{TOL_CI} (proportions)",
                       "seed bootstrap intervals for K and delta": f"{TOL_KILLS} kills (AMENDMENT-10 Validation scope), against the "
                       "exact bootstrap distribution computed by 40-fold convolution of the per-seed kill counts",
                       "gap-fraction interval": "0.02, against an own Monte Carlo stream"},
        "recomputed": {
            "primary_endpoint": {
                "E1_label": e1["label"],
                "E1_per_id": {m: {"kills": v["kills"], "valid": v["valid"], "kill_wilson": rnd(v["kill_wilson"]),
                                  "signature_sessions": v["signature_sessions"],
                                  "signature_upper_one_sided_95": round(v["signature_upper"], 4) if v["signature_upper"] is not None else None,
                                  "excess_bonferroni": rnd(v["excess_bonf"]), "label": v["label"]} for m, v in e1["per_id"].items()},
                "E2_K_default": e2["K_default"], "E2_K_override": e2["K_override"], "E2_delta": e2["delta"],
                "E2_exact_bootstrap_K_default": list(e2["exact_K_default"]), "E2_exact_bootstrap_K_override": list(e2["exact_K_override"]),
                "E2_exact_bootstrap_delta": list(e2["exact_delta"]),
                "E2_own_mc_K_default": list(e2["mc_K_default"]), "E2_own_mc_delta": list(e2["mc_delta"]),
                "E2_sealed_rule_label": e2["sealed_rule_label"], "E2_corrected_label_AMENDMENT_11": e2["a11_rule_label"]},
            "E0": {k: v for k, v in rc["E0"].items() if k != "indexless_four"},
            "E0_indexless_four": rc["E0"]["indexless_four"],
            "E3": rc["E3"],
            "E4": {k: v for k, v in rc["E4"].items()},
            "A11_identity": {a: {k: v for k, v in x.items()} for a, x in r11["identity"].items()},
            "A11_default_vs_override_identical": list(r11["default_vs_override_identical"]),
            "A11_reference": {k: (list(v) if isinstance(v, tuple) else v) for k, v in r11["ref"].items()},
            "per_seed_kills_over_75_mutants": e2["per_j"],
        },
        "seal_problems": {k: v for k, v in seal_problems.items() if v},
        "checks": [{"name": c["check"], "ok": c["passed"], **({"detail": c["detail"]} if "detail" in c else {})} for c in checks],
        "checks_passed": sum(c["passed"] for c in checks), "checks_total": len(checks),
        "corruption_tests": [{"name": c["corruption"], "kind": c["kind"], "rejected": c["rejected"], "caught_by": c["caught_by"]}
                             for c in corr],
        "corruptions_rejected": sum(c["rejected"] for c in corr), "corruptions_total": len(corr),
        "not_independently_checked": [
            "The arm of a pair session (A10_ARM) is in the session environment, which the receipts do not store; it is read from "
            "the row and checked indirectly (the receipt names and the a10_profile flag). Default and override sessions are "
            "identical in all 3,040 (target, j) pairs, so the receipts cannot tell the arms apart either.",
            "Which test killed 109 in the authors' run: the raw record lacks test_hostnames_ascii and test_hostnames_ascii_nolead, "
            "so this implementation, like the sealed one, can only list the missing records.",
            "mutmut kill semantics are read from the fork's source (three string checks and its hash), not executed.",
        ],
        "notes": [
            "The protocol names a seed bootstrap with B = 10,000 (resampling stream 0). This implementation computes the "
            "bootstrap's exact distribution instead (the sum of 40 draws from the 40 per-seed kill counts, by convolution) and "
            "takes the smallest value whose CDF reaches 2.5% and 97.5%; the sealed Monte Carlo interval must lie within 0.3 "
            "kills of it. An own Monte Carlo stream (random.Random(20261213), nearest-rank quantiles) is reported beside it.",
            "Causes are detected with word-boundary regexes over the whole stdout; the signature count is repeated on pytest's "
            "E lines only, as a second detector.",
            "Row corruptions keep the original receipts, as if an editor had rewritten sessions.jsonl; they must be caught by "
            "the receipts, the design checks or the recomputation.",
        ],
        "passed": passed,
    }
    with integrity.open_new(args.out) as f:
        json.dump(rec, f, indent=1, default=list)
        f.write("\n")
    print(json.dumps({"passed": passed, "checks": f"{rec['checks_passed']}/{rec['checks_total']}",
                      "corruptions": f"{rec['corruptions_rejected']}/{rec['corruptions_total']}", "seconds": rec["seconds"],
                      "failed": [{"c": c["check"], "d": c.get("detail")} for c in checks if not c["passed"]],
                      "not_rejected": [c["corruption"] for c in corr if not c["rejected"]],
                      "E2": {k: e2[k] for k in ("exact_K_default", "exact_delta", "mc_K_default")}}, indent=1, default=str))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
