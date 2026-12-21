"""Second implementation for AMENDMENT-5 (run-9). Imports nothing from src/ or scripts/.

Inputs: the 3,000 run-9 receipts (own parse of the pytest stdout statistics block, the seed and the hashed input
files), results/run-9/sessions.jsonl, run-meta.json, run-end.json, progress.jsonl and analysis.json, the run-8 and
run-7 sessions, the released sweep CSV, the hyperlink tree at ec7d1726, results/amendment-5-released-check.json and
results/amendment-5-mutant-locations.json, and AMENDMENT-5.md's definitions.

Recomputes the per-id pair tables, identity counts, rates and paired excess exactly, the Newcombe (1998) method 10
paired intervals and Wilson intervals within 0.01 points, the pooled id bootstrap with its own resampling stream
within 0.5 points, P1, P2, S1, S2, S3 and failure handling, the released-sweep check (kill rate, KS, Fisher, late
finds, location groups from its own AST pass over the source), and checks seals, seeds, splits and hashes. Then it
plants corruptions in copies of the inputs and checks that each is rejected.

Usage: environment/.venv/bin/python -B validate/validate_amendment5.py --out results/amendment-5-validation.json
"""
import argparse
import ast
import copy
import csv
import gzip
import hashlib
import json
import math
import os
import re
import sys
import time

import numpy as np
from scipy import stats

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.path.abspath(os.path.join(PKG, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "toolkit"))
from prt import integrity  # noqa: E402

RUN9 = os.path.join(PKG, "results", "run-9")
SWEEP = os.path.join(ROOT, "cache", "src", "ucsd-salad__python-pbt-eval", "mutation-testing", "data", "param_sweep_times_df.csv")
TREE = os.path.join(ROOT, "cache", "src", "python-hyper__hyperlink@ec7d1726")
TEST = "src/hyperlink/test/test_hypothesis.py::TestHypothesisStrategies::test_hostnames_idn"
TEST_FILE = "src/hyperlink/test/test_hypothesis.py"
STRATEGY = "src/hyperlink/hypothesis.py"
SEALS = ["results/freeze.json", "results/freeze-amendment-1.json", "results/freeze-amendment-2.json",
         "results/freeze-amendment-3.json", "results/freeze-amendment-3-analysis.json", "results/freeze-amendment-4.json",
         "results/freeze-amendment-5.json"]
A5_SEALED = ["AMENDMENT-5.md", "scripts/run_amendment5.py", "scripts/analyze_amendment5.py", "tests/test_amendment5.py",
             "scripts/check_released_idn_a5.py", "scripts/dump_hyperlink_mutants_a5.py",
             "results/amendment-5-released-check.json", "results/amendment-5-mutant-locations.json"]
R, H, EARLY = 20, 500, 100
TOL_CI, TOL_BOOT = 0.01, 0.5
Z = 1.959963984540054
BLOCK = re.compile(r"^\|{8}$")
G_STRAT, G_IMPORT, G_BODY = "strategy module (hypothesis.py)", "import-time code outside it", "function bodies outside it"


# own statistics

def wilson(k, n):
    p = k / n
    den = 1 + Z * Z / n
    mid = (p + Z * Z / (2 * n)) / den
    half = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / den
    return mid - half, mid + half


def newcombe_paired(a, b, c, d, corrected=True):
    """Newcombe (1998) method 10 for p1 - p2, p1 = (a+b)/n (mutant fails), p2 = (a+c)/n (wt fails).
    corrected: phi with Newcombe's AD - BC - N/2 adjustment when AD > BC (his specification); False gives plain phi."""
    n = a + b + c + d
    p1, p2 = (a + b) / n, (a + c) / n
    l1, u1 = wilson(a + b, n)
    l2, u2 = wilson(a + c, n)
    den = (a + b) * (c + d) * (a + c) * (b + d)
    num = a * d - b * c
    if corrected and num > 0:
        num = max(num - n / 2, 0)
    phi = num / math.sqrt(den) if den else 0.0
    th = p1 - p2
    lo = th - math.sqrt(max((p1 - l1) ** 2 - 2 * phi * (p1 - l1) * (u2 - p2) + (u2 - p2) ** 2, 0))
    hi = th + math.sqrt(max((p2 - l2) ** 2 - 2 * phi * (p2 - l2) * (u1 - p1) + (u1 - p1) ** 2, 0))
    return 100 * lo, 100 * hi


def newcombe_unpaired(k1, n1, k2, n2):
    p1, p2 = k1 / n1, k2 / n2
    l1, u1 = wilson(k1, n1)
    l2, u2 = wilson(k2, n2)
    d = p1 - p2
    return 100 * (d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2)), 100 * (d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2))


def boot_mean(vals, B=10000, seed=20261211):
    v = np.asarray(vals, float)
    rng = np.random.default_rng(seed)
    means = v[rng.integers(0, len(v), size=(B, len(v)))].mean(axis=1)
    return [float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))]


def sha_file(p):
    return integrity.sha256_file(p)


# loading

def parse_stats(stdout):
    out, cur = {}, None
    for line in stdout.splitlines():
        s = line.strip()
        if BLOCK.match(s):
            if cur and "node" in cur:
                out[cur["node"]] = cur["vals"]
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
    return {n: {"totalcalls": v.get("bbbtotalex"), "validcount": v.get("bbbtotalvalid"), "foundidx": v.get("bbbfirstbug")}
            for n, v in out.items() if "bbbtotalex" in v}


def load_receipts(rows):
    out = {}
    for r in rows:
        with gzip.open(os.path.join(PKG, r["receipt"])) as f:
            rc = json.load(f)
        files = {}
        for path, digest in rc["input_sha256"].items():
            m = re.search(r"/hyperlink/(src/hyperlink/.*)$", path)
            files[m.group(1) if m else path] = digest
        out[r["name"]] = {"stats": parse_stats(rc["stdout"]),
                          "seed": next((int(a.split("=", 1)[1]) for a in rc["cmd"] if a.startswith("--hypothesis-seed=")), None),
                          "nodes": [a for a in rc["cmd"] if "::" in a], "rc": rc["returncode"], "timed_out": rc["timed_out"],
                          "files": files, "profile": "a3_profile" in rc["cmd"], "no_cache": "no:cacheprovider" in rc["cmd"]}
    return out


def jsonl(path):
    with open(path) as f:
        return [json.loads(x) for x in f if x.strip()]


def late21_from_protocol():
    text = open(os.path.join(PKG, "AMENDMENT-5.md")).read()
    m = re.search(r"only this test makes \(ids ([\d, ]+)\)", text)
    return [int(x) for x in m.group(1).split(",")]


def load_sweep():
    rows = []
    with open(SWEEP, newline="") as f:
        for r in csv.DictReader(f):
            if r["filename"] == "hyperlink":
                fi = r["foundidx"].strip()
                rows.append({"mutation": int(r["mutation"].strip()), "status": r["status"].strip(), "test": r["test"].strip(),
                             "found_at": None if fi in ("None", "") else int(float(fi)) + 1})
    return rows


def _body_start(n):
    """First line of a function's body. The def line itself (defaults, decorators) runs at import time."""
    return n.body.lineno if isinstance(n, ast.Lambda) else n.body[0].lineno


def classify(locs):
    """Own AST pass: strategy module; a line inside any def body elsewhere; else import-time (module or class body,
    def signatures with their default values, decorators)."""
    groups, trees = {}, {}
    for m in locs:
        if m["file"] == STRATEGY:
            groups[m["mutation"]] = G_STRAT
            continue
        if m["file"] not in trees:
            trees[m["file"]] = ast.parse(open(os.path.join(TREE, m["file"])).read())
        inside = any(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)) and _body_start(n) <= m["line"] <= n.end_lineno
                     for n in ast.walk(trees[m["file"]]))
        groups[m["mutation"]] = G_BODY if inside else G_IMPORT
    return groups


def load_state():
    st = {"rows": jsonl(os.path.join(RUN9, "sessions.jsonl")),
          "sessions_sha": sha_file(os.path.join(RUN9, "sessions.jsonl")),
          "meta": json.load(open(os.path.join(RUN9, "run-meta.json"))),
          "end": json.load(open(os.path.join(RUN9, "run-end.json"))),
          "progress": jsonl(os.path.join(RUN9, "progress.jsonl")),
          "an": json.load(open(os.path.join(RUN9, "analysis.json"))),
          "run8": jsonl(os.path.join(PKG, "results", "run-8", "sessions.jsonl")),
          "run8_sha": sha_file(os.path.join(PKG, "results", "run-8", "sessions.jsonl")),
          "run7": jsonl(os.path.join(PKG, "results", "run-7", "sessions.jsonl")),
          "released": json.load(open(os.path.join(PKG, "results", "amendment-5-released-check.json"))),
          "released_sha": sha_file(os.path.join(PKG, "results", "amendment-5-released-check.json")),
          "locs": json.load(open(os.path.join(PKG, "results", "amendment-5-mutant-locations.json"))),
          "locs_sha": sha_file(os.path.join(PKG, "results", "amendment-5-mutant-locations.json")),
          "sweep": load_sweep(), "sweep_sha": sha_file(SWEEP),
          "freeze_txt_sha": sha_file(os.path.join(PKG, "environment", "a3", "freeze.txt")),
          "freeze_txt": open(os.path.join(PKG, "environment", "a3", "freeze.txt")).read().split(),
          "late21": late21_from_protocol()}
    st["receipts"] = load_receipts(st["rows"])
    st["groups"] = classify(st["locs"]["mutants"])
    return st


# recomputation

def seed_rule(m, j):
    return int(hashlib.sha256(f"amendment-5:hyperlink:idn-pair:{m}:{j}".encode()).hexdigest()[:12], 16)


def ok_row(r):
    return r["rc"] in (0, 1) and not r["timed_out"] and not r.get("missing") and r.get("test") is not None


def fails(r, limit=H):
    return r["test"]["foundidx"] is not None and r["test"]["foundidx"] + 1 <= limit


def per_id(rows, ids):
    by = {(r["mutation"], r["pair"], r["arm"]): r for r in rows}
    out = {}
    for m in ids:
        t = {"pairs_planned": R, "pairs_valid": 0, "wt_not_ok": 0, "mutant_not_ok": 0, "a": 0, "b": 0, "c": 0, "d": 0,
             "identical": 0, "a100": 0, "b100": 0, "c100": 0, "d100": 0}
        for j in range(1, R + 1):
            w, u = by.get((m, j, "wt")), by.get((m, j, "mutant"))
            wok, uok = w is not None and ok_row(w), u is not None and ok_row(u)
            t["wt_not_ok"] += not wok
            t["mutant_not_ok"] += not uok
            if not (wok and uok):
                continue
            t["pairs_valid"] += 1
            fu, fw = fails(u), fails(w)
            t["abcd"[0 if fu and fw else 1 if fu else 2 if fw else 3]] += 1
            fu, fw = fails(u, EARLY), fails(w, EARLY)
            t[("a100", "b100", "c100", "d100")[0 if fu and fw else 1 if fu else 2 if fw else 3]] += 1
            key = ("totalcalls", "validcount", "foundidx")
            t["identical"] += all(u["test"][k] == w["test"][k] for k in key)
        n = t["pairs_valid"]
        if n:
            t["mutant_rate_pct"] = round(100 * (t["a"] + t["b"]) / n, 2)
            t["wt_rate_pct"] = round(100 * (t["a"] + t["c"]) / n, 2)
            t["excess_pp"] = round(100 * (t["b"] - t["c"]) / n, 2)
            t["ci"] = newcombe_paired(t["a"], t["b"], t["c"], t["d"])
            t["ci_plain_phi"] = newcombe_paired(t["a"], t["b"], t["c"], t["d"], corrected=False)
            t["attributable"] = t["ci"][0] > 0
            t["attributable_plain_phi"] = t["ci_plain_phi"][0] > 0
            t["reached"] = t["identical"] < n
            t["excess100_pp"] = round(100 * (t["b100"] - t["c100"]) / n, 2)
            t["ci100"] = newcombe_paired(t["a100"], t["b100"], t["c100"], t["d100"])
        out[m] = t
    return out


def label21(k):
    return "mostly not mutant-attributable" if k <= 5 else "mostly mutant-attributable" if k >= 16 else "mixed"


def released_check(st):
    sw = st["sweep"]
    ids = sorted({r["mutation"] for r in sw})
    idn = {r["mutation"]: r for r in sw if r["test"] == TEST}
    finds = {m: r["found_at"] for m, r in idn.items() if r["status"] == "Killed" and r["found_at"] is not None}
    killed_no_idx = sorted(m for m, r in idn.items() if r["status"] == "Killed" and r["found_at"] is None)
    k8 = sum(1 for r in st["run8"] if r.get("test") and r["test"]["foundidx"] is not None)
    n8 = len(st["run8"])
    fa8 = sorted(r["test"]["foundidx"] + 1 for r in st["run8"] if r.get("test") and r["test"]["foundidx"] is not None)
    per_m = {}
    for r in sw:
        if r["status"] == "Killed" and r["found_at"] is not None:
            per_m.setdefault(r["mutation"], []).append((r["found_at"], r["test"]))
    late = {m: v for m, v in per_m.items() if min(f for f, _ in v) > EARLY}
    idn_earliest = [m for m, v in late.items() if any(t == TEST and f == min(x for x, _ in v) for f, t in v)]
    only_idn = sorted(m for m, v in late.items() if {t for _, t in v} == {TEST})
    fa = sorted(finds.values())
    late_fa = sorted(finds[m] for m in only_idn)
    ks_all = stats.ks_2samp(fa, fa8)
    ks_late = stats.ks_2samp(late_fa, [x for x in fa8 if x > EARLY])
    fisher = stats.fisher_exact([[len(finds), len(ids) - len(finds)], [k8, n8 - k8]])[1]
    groups = {}
    for g in (G_STRAT, G_IMPORT, G_BODY):
        gi = [m for m in ids if st["groups"].get(m) == g]
        gf = sum(1 for m in gi if m in finds)
        groups[g] = {"n": len(gi), "found": gf, "late_only": sum(1 for m in only_idn if st["groups"].get(m) == g),
                     "wilson95": [100 * x for x in wilson(gf, len(gi))] if gi else None}
    return {"ids": ids, "finds": finds, "found_at": fa, "killed_no_idx": killed_no_idx, "k8": k8, "n8": n8, "fa8": fa8,
            "wilson": [100 * x for x in wilson(len(finds), len(ids))],
            "diff_pp": 100 * (len(finds) / len(ids) - k8 / n8), "diff_ci": newcombe_unpaired(len(finds), len(ids), k8, n8),
            "fisher": fisher, "ks_all": (ks_all.statistic, ks_all.pvalue), "ks_late": (ks_late.statistic, ks_late.pvalue),
            "late": len(late), "idn_earliest": len(idn_earliest), "only_idn": only_idn, "groups": groups}


# checks

def close(a, b, tol):
    return a is not None and b is not None and abs(a - b) <= tol + 1e-9


def check_all(st, seals_ok=True):
    checks = []

    def add(name, ok, detail=None):
        checks.append({"check": name, "passed": bool(ok), **({"detail": detail} if detail is not None else {})})

    rows, meta, end, an, rec = st["rows"], st["meta"], st["end"], st["an"], st["receipts"]
    ids = list(meta["mutations"])
    # seals and hashes
    add("all seven seal records intact (eight sealed designs counting PROTOCOL.md's)", seals_ok)
    seal5 = json.load(open(os.path.join(PKG, "results", "freeze-amendment-5.json")))
    add("AMENDMENT-5 seal covers the eight files AMENDMENT-5.md lists", sorted(seal5["files"]) == sorted(A5_SEALED))
    add("AMENDMENT-5 sealed before run-9 started", seal5["sealed_at"] < meta["started"], [seal5["sealed_at"], meta["started"]])
    add("sessions.jsonl sha256 equals analysis inputs", st["sessions_sha"] == an["inputs"]["sessions"])
    add("run-8 sessions sha256 equals analysis inputs", st["run8_sha"] == an["inputs"]["run-8 sessions"])
    add("released-check sha256 equals analysis inputs", st["released_sha"] == an["inputs"]["released check"])
    add("sweep sha256 equals run-meta and analysis inputs", st["sweep_sha"] == meta["sweep_sha256"] == an["inputs"]["sweep"])
    add("released check names the mutant-locations file it read", st["released"]["inputs"]["mutant locations"] == st["locs_sha"])
    add("freeze.txt sha256 equals run-meta", st["freeze_txt_sha"] == meta["freeze_txt_sha256"])
    add("environment pinned: idna 2.10, Hypothesis 6.123.4, Python 3.12.13, idna==2.10 in freeze.txt",
        meta["versions"] == {"idna": "2.10", "hypothesis": "6.123.4", "python": "3.12.13"} and "idna==2.10" in st["freeze_txt"])
    add("tree commit ec7d1726 and locations tree equal run-meta", meta["tree"] == st["locs"]["tree"]
        and meta["tree"]["commit"].startswith("ec7d1726"))
    # design and split
    rc = released_check(st)
    add("75 ids: run-meta equals released hyperlink ids equals locations", sorted(ids) == rc["ids"] ==
        sorted(m["mutation"] for m in st["locs"]["mutants"]) and len(ids) == 75)
    names = [r["name"] for r in rows]
    add("3,000 rows, unique names", len(rows) == 3000 and len(set(names)) == 3000)
    keys = {(r["mutation"], r["pair"], r["arm"]) for r in rows}
    add("every id has pairs 1..20 with both arms", keys == {(m, j, a) for m in ids for j in range(1, R + 1) for a in ("wt", "mutant")})
    add("row names match their id, pair and arm", all(r["name"] == f"{r['arm']}-m{r['mutation']:05d}-j{r['pair']:02d}" for r in rows))
    add("seed rule recomputed for every row; both arms share it", all(r["seed"] == seed_rule(r["mutation"], r["pair"]) for r in rows))
    old = {r.get("seed") for r in st["run8"]} | {r.get("seed") for r in st["run7"]}
    add("run-9 seeds disjoint from run-7 and run-8 seeds", not ({r["seed"] for r in rows} & old))
    add("1,500 distinct pair seeds", len({r["seed"] for r in rows}) == 1500)
    # receipts
    bad = [r["name"] for r in rows if rec[r["name"]]["stats"].get(TEST) !=
           ({k: r["test"][k] for k in ("totalcalls", "validcount", "foundidx")} if r.get("test") else None)]
    add("receipt statistics equal sessions.jsonl totalcalls, validcount, foundidx (3,000 sessions, exact)", not bad, bad[:5])
    add("receipt exit code and timeout equal the row", all(rec[r["name"]]["rc"] == r["rc"] and rec[r["name"]]["timed_out"] == r["timed_out"] for r in rows))
    add("receipt seed equals the row seed", all(rec[r["name"]]["seed"] == r["seed"] for r in rows))
    add("every receipt runs only test_hostnames_idn with the a3 profile and pytest cache off",
        all(v["nodes"] == [TEST] and v["profile"] and v["no_cache"] for v in rec.values()))
    add("found_at equals foundidx + 1", all(r["found_at"] == (None if r["test"]["foundidx"] is None else r["test"]["foundidx"] + 1) for r in rows))
    tshas = {v["files"].get(TEST_FILE) for v in rec.values()}
    add("one test file sha256 across all 3,000 receipts", len(tshas) == 1 and None not in tshas)
    loc = {m["mutation"]: m for m in st["locs"]["mutants"]}
    add("mutant receipts hash the located file with run-meta's mutant sha256",
        all(r.get("file") == loc[r["mutation"]]["file"] and rec[r["name"]]["files"].get(loc[r["mutation"]]["file"]) ==
            meta["mutant_source_sha256"][str(r["mutation"])] for r in rows if r["arm"] == "mutant"))
    add("wt receipts hash only the test file", all(set(rec[r["name"]]["files"]) == {TEST_FILE} for r in rows if r["arm"] == "wt"))
    add("75 distinct mutant sha256 values", len(set(meta["mutant_source_sha256"].values())) == 75)
    # run-end and progress
    fl = {a: sum(1 for r in rows if r["arm"] == a and r.get("test") and r["test"]["foundidx"] is not None) for a in ("wt", "mutant")}
    rcs = {}
    for r in rows:
        rcs[str(r["rc"])] = rcs.get(str(r["rc"]), 0) + 1
    add("run-end counts recomputed", end["sessions"] == len(rows) and end["rc_counts"] == rcs and end["failures"] == fl and
        end["timed_out"] == sum(r["timed_out"] for r in rows) and end["missing_stats"] == sum(bool(r.get("missing")) for r in rows)
        and end["errors"] == 0, {"rc": rcs, "failures": fl})
    pr = st["progress"]
    add("progress has 3,000 records covering every session once", [p["done"] for p in pr] == list(range(1, 3001)) and
        sorted(p["last"] for p in pr) == sorted(names))
    pj = [int(p["last"][-2:]) for p in pr]
    add("seed-major order: no session of pair j+2 finishes before every session of pair j",
        all(max(pj[:i + 1]) - pj[i] <= 1 for i in range(len(pj))))
    # per-id table
    t = per_id(rows, ids)
    pm = an["per_mutant"]
    mism = []
    for m in ids:
        a, x = pm.get(str(m)), t[m]
        if a is None:
            mism.append((m, "missing"))
            continue
        exact = {"pairs_valid": x["pairs_valid"], "wt_not_ok": x["wt_not_ok"], "mutant_not_ok": x["mutant_not_ok"],
                 "a_both": x["a"], "b_mutant_only": x["b"], "c_wt_only": x["c"], "d_neither": x["d"],
                 "identical_pairs": x["identical"], "mutant_rate_pct": x["mutant_rate_pct"], "wt_rate_pct": x["wt_rate_pct"],
                 "excess_pp": x["excess_pp"], "attributable": x["attributable"], "reached": x["reached"],
                 "excess_within_100_pp": x["excess100_pp"], "pairs_planned": R}
        for k, v in exact.items():
            if a.get(k) != v:
                mism.append((m, k, a.get(k), v))
        for k, v in (("excess_ci95", x["ci"]), ("excess_within_100_ci95", x["ci100"])):
            if not (close(a[k][0], v[0], TOL_CI) and close(a[k][1], v[1], TOL_CI)):
                mism.append((m, k, a[k], [round(v[0], 3), round(v[1], 3)]))
    add("per-id tables exact and paired intervals within 0.01 points (75 ids)", not mism and set(pm) == {str(m) for m in ids}, mism[:6])
    # P1
    p1 = an["P1_late21"]
    l21 = st["late21"]
    att21 = [m for m in l21 if t[m]["attributable"]]
    add("P1 ids equal AMENDMENT-5's 21 and the released check's only_idn_ids and the own released replay",
        p1["ids"] == l21 == st["released"]["late_finds"]["only_idn_ids"] == rc["only_idn"])
    add("P1 attributable list and k exact", p1["attributable"] == att21 and p1["k"] == len(att21) and p1["n"] == 21)
    add("P1 label follows the sealed rule", p1["label"] == label21(len(att21)))
    add("P1 identical and valid pairs exact", p1["identical_pairs"] == sum(t[m]["identical"] for m in l21) and
        p1["valid_pairs"] == sum(t[m]["pairs_valid"] for m in l21))
    add("P1 reached exact", p1["reached"] == sum(t[m]["reached"] for m in l21))
    ex21 = [t[m]["excess_pp"] for m in l21]
    b21 = boot_mean(ex21)
    add("P1 pooled mean exact, interval within 0.5 points (own resampling stream)",
        p1["pooled_excess"]["mean_excess_pp"] == round(float(np.mean(ex21)), 2) and p1["pooled_excess"]["ids"] == 21 and
        close(p1["pooled_excess"]["ci95"][0], b21[0], TOL_BOOT) and close(p1["pooled_excess"]["ci95"][1], b21[1], TOL_BOOT), b21)
    add("P1 bound range: every late id's upper bound between 9.1 and 17.1 points",
        all(9.05 <= t[m]["ci"][1] <= 17.15 for m in l21), [round(min(t[m]["ci"][1] for m in l21), 2), round(max(t[m]["ci"][1] for m in l21), 2)])
    add("P1 attribution unchanged with the plain-phi variant of method 10", [m for m in l21 if t[m]["attributable_plain_phi"]] == att21)
    # P2
    p2 = an["P2_all75"]
    att75 = [m for m in ids if t[m]["attributable"]]
    ex75 = [t[m]["excess_pp"] for m in ids]
    b75 = boot_mean(ex75)
    add("P2 attributable, k, reached, no_valid_pair, identical and valid pairs exact",
        p2["attributable"] == att75 and p2["k"] == len(att75) and p2["n"] == 75 and
        p2["reached"] == sum(t[m]["reached"] for m in ids) and p2["no_valid_pair"] == [m for m in ids if t[m]["pairs_valid"] == 0]
        and p2["identical_pairs"] == sum(t[m]["identical"] for m in ids) and p2["valid_pairs"] == sum(t[m]["pairs_valid"] for m in ids))
    add("P2 pooled mean exact, interval within 0.5 points", p2["pooled_excess"]["mean_excess_pp"] == round(float(np.mean(ex75)), 2)
        and close(p2["pooled_excess"]["ci95"][0], b75[0], TOL_BOOT) and close(p2["pooled_excess"]["ci95"][1], b75[1], TOL_BOOT), b75)
    add("only id 109 changes any outcome; 20 of 20 of its pairs differ; id 117 identical in 20 of 20",
        [m for m in ids if t[m]["reached"]] == [109] and t[109]["identical"] == 0 and t[117]["identical"] == 20)
    # S1
    s1 = an["S1_wt_rate"]
    wt = [r for r in rows if r["arm"] == "wt" and ok_row(r)]
    kf = sum(fails(r) for r in wt)
    w = [100 * x for x in wilson(kf, len(wt))]
    d = newcombe_unpaired(kf, len(wt), rc["k8"], rc["n8"])
    add("S1 counts exact, Wilson and difference interval within 0.01 points",
        s1["failed"] == kf and s1["n"] == len(wt) and s1["rate_pct"] == round(100 * kf / len(wt), 2) and
        close(s1["wilson95"][0], w[0], TOL_CI) and close(s1["wilson95"][1], w[1], TOL_CI) and
        s1["run8"] == {"failed": rc["k8"], "n": rc["n8"]} and s1["minus_run8_pp"] == round(100 * (kf / len(wt) - rc["k8"] / rc["n8"]), 2)
        and close(s1["minus_run8_ci95"][0], d[0], TOL_CI) and close(s1["minus_run8_ci95"][1], d[1], TOL_CI), [kf, len(wt), w, d])
    # S2
    s2 = an["S2_released_groups"]
    s2ok = set(s2) == {G_STRAT, G_IMPORT, G_BODY}
    for g in (G_STRAT, G_IMPORT, G_BODY):
        gi = sorted(m for m in rc["finds"] if st["groups"][m] == g)
        e = [t[m]["excess_pp"] for m in gi]
        s2ok = s2ok and sorted(s2.get(g, {}).get("ids", [])) == gi and s2[g]["attributable"] == sum(t[m]["attributable"] for m in gi) \
            and s2[g]["pooled_excess"]["mean_excess_pp"] == round(float(np.mean(e)), 2)
    add("S2 group membership (own AST classification), attribution and pooled means exact", s2ok)
    # failure handling
    fh = an["failure_handling"]
    nok = sum(not ok_row(r) for r in rows)
    add("failure handling counts exact", fh == {"sessions": len(rows), "not_ok_sessions": nok, "not_ok_share_pct": round(100 * nok / len(rows), 2),
                                                "over_5pct": nok / len(rows) > 0.05})
    # released check (authored diagnostic, sealed with AMENDMENT-5)
    rel = st["released"]
    kr = rel["kill_rate"]
    add("released kill rate: 26 of 75, Wilson and difference within 0.01, Fisher p within 1e-6",
        kr["released"]["n"] == 75 and kr["released"]["found"] == len(rc["finds"]) == 26 and
        close(kr["released"]["wilson95"][0], rc["wilson"][0], TOL_CI) and close(kr["released"]["wilson95"][1], rc["wilson"][1], TOL_CI)
        and close(kr["released"]["minus_unmutated_pp"], rc["diff_pp"], TOL_CI) and close(kr["released"]["minus_unmutated_ci95"][0], rc["diff_ci"][0], TOL_CI)
        and close(kr["released"]["minus_unmutated_ci95"][1], rc["diff_ci"][1], TOL_CI) and abs(kr["released"]["fisher_p_two_sided"] - rc["fisher"]) < 1e-6,
        {"wilson": rc["wilson"], "diff": [rc["diff_pp"], rc["diff_ci"]], "fisher": rc["fisher"]})
    add("released Killed ids with no index exact", kr["killed_status_without_index"] == rc["killed_no_idx"])
    add("run-8 unmutated 97 of 400", kr["unmutated_run8"]["failed"] == rc["k8"] == 97 and kr["unmutated_run8"]["n"] == rc["n8"] == 400)
    fa = rel["found_at"]
    add("released find positions exact; KS all and late-only within 1e-4",
        fa["released_finds"] == rc["found_at"] and close(fa["ks_all"]["statistic"], rc["ks_all"][0], 1e-4) and
        close(fa["ks_all"]["p"], rc["ks_all"][1], 1e-4) and close(fa["ks_late_only_vs_unmutated_after_100"]["statistic"], rc["ks_late"][0], 1e-4)
        and close(fa["ks_late_only_vs_unmutated_after_100"]["p"], rc["ks_late"][1], 1e-4) and fa["unmutated_after_100"] == sum(x > EARLY for x in rc["fa8"])
        and fa["released_after_100"] == sum(x > EARLY for x in rc["found_at"]), {"ks_all": rc["ks_all"], "ks_late": rc["ks_late"]})
    lf = rel["late_finds"]
    add("released late finds 24, idn earliest 22, only idn 21", (lf["hyperlink_late"], lf["idn_earliest"], lf["only_idn"]) ==
        (rc["late"], rc["idn_earliest"], len(rc["only_idn"])), [rc["late"], rc["idn_earliest"], len(rc["only_idn"])])
    lg = rel["location"]["groups"]
    add("location groups n and found exact from the own AST pass (2/20/53; 1/9/16; late-only 1/8/12)",
        all(lg[g]["n"] == rc["groups"][g]["n"] and lg[g]["found"] == rc["groups"][g]["found"] and
            rel["location"]["late_only_idn_by_group"][g] == rc["groups"][g]["late_only"] for g in lg) and
        all(f["group"] == st["groups"][f["mutation"]] for f in rel["finds"]),
        {g: [v["n"], v["found"], v["late_only"]] for g, v in rc["groups"].items()})
    st["_recomputed"] = {"per_id": t, "released": rc, "b21": b21, "b75": b75, "s1": [kf, len(wt), w, d]}
    return checks


def corruptions(st):
    tests = []

    def t(kind, desc, fn):
        c = copy.deepcopy({k: v for k, v in st.items() if k != "_recomputed"})
        fn(c)
        failed = [x["check"] for x in check_all(c) if not x["passed"]]
        tests.append({"kind": kind, "corruption": desc, "rejected": bool(failed), "caught_by": failed[:4]})

    def row(c, name):
        return next(r for r in c["rows"] if r["name"] == name)

    def set_(path, val):
        def f(c):
            o = c
            for k in path[:-1]:
                o = o[k]
            o[path[-1]] = val
        return f

    def swap_mutant_rows(c):
        a, b = row(c, "mutant-m00109-j03"), row(c, "mutant-m00010-j03")
        for k in ("test", "found_at", "rc"):
            a[k], b[k] = b[k], a[k]

    def swap_arms(c):
        a, b = row(c, "wt-m00109-j01"), row(c, "mutant-m00109-j01")
        for k in ("test", "found_at", "rc", "receipt"):
            a[k], b[k] = b[k], a[k]

    def swap_pm(c):
        pm = c["an"]["per_mutant"]
        pm["109"], pm["10"] = pm["10"], pm["109"]

    def reversed_file(c):
        c["rows"] = c["rows"][::-1]
        c["sessions_sha"] = hashlib.sha256("".join(json.dumps(r) + "\n" for r in c["rows"]).encode()).hexdigest()

    def change_found(c):
        r = row(c, "mutant-m00018-j05")
        r["test"]["foundidx"] = 120 if r["test"]["foundidx"] is None else r["test"]["foundidx"] - 1
        r["found_at"] = r["test"]["foundidx"] + 1

    def fake_mutant_fail(c):
        for j in range(1, 7):
            r = row(c, f"mutant-m00117-j{j:02d}")
            if r["test"]["foundidx"] is None:
                r["test"]["foundidx"], r["found_at"], r["rc"] = 300, 301, 1
                c["receipts"][r["name"]]["stats"][TEST]["foundidx"] = 300
                c["receipts"][r["name"]]["rc"] = 1

    def drop_pair(c):
        c["rows"] = [r for r in c["rows"] if not (r["mutation"] == 375 and r["pair"] == 7)]

    def dup_row(c):
        c["rows"].append(copy.deepcopy(c["rows"][0]))

    def relabel_id(c):
        r = row(c, "mutant-m00010-j02")
        r["mutation"] = 18

    def flip_rc(c):
        r = row(c, "wt-m00022-j01")
        r["rc"] = 1 - r["rc"]

    def wt_extra_file(c):
        c["receipts"]["wt-m00010-j01"]["files"]["src/hyperlink/_socket.py"] = c["meta"]["mutant_source_sha256"]["10"]

    def p1_add_id(c):
        c["an"]["P1_late21"]["ids"] = c["an"]["P1_late21"]["ids"] + [10]

    def s2_move(c):
        g = c["an"]["S2_released_groups"]
        g[G_IMPORT]["ids"].remove(258)
        g[G_BODY]["ids"].append(258)

    def late21_edit(c):
        c["late21"] = [x for x in c["late21"] if x != 1083] + [307]

    def seed_change(c):
        r = row(c, "mutant-m00401-j09")
        r["seed"] += 1
        c["receipts"][r["name"]]["seed"] = r["seed"]

    def drop_sweep_find(c):
        for r in c["sweep"]:
            if r["mutation"] == 18 and r["test"] == TEST:
                r["status"] = "Survived"

    def regroup(c):
        c["groups"][18] = G_IMPORT

    def ci_shift(c):
        c["an"]["per_mutant"]["109"]["excess_ci95"] = [c["an"]["per_mutant"]["109"]["excess_ci95"][0] + 0.05, c["an"]["per_mutant"]["109"]["excess_ci95"][1]]

    tests_spec = [
        ("reorder", "mutant arms of ids 109 and 10 swapped at pair 3", swap_mutant_rows),
        ("reorder", "wt and mutant outcomes swapped within pair 1 of id 109", swap_arms),
        ("reorder", "per_mutant entries of ids 109 and 10 swapped", swap_pm),
        ("reorder", "sessions.jsonl rows reversed (file rewritten)", reversed_file),
        ("score change", "one mutant foundidx changed (id 18, pair 5)", change_found),
        ("score change", "6 non-failing mutant sessions of id 117 turned into failures, receipts edited to match", fake_mutant_fail),
        ("score change", "per-id excess of id 109 set to 0.0", set_(["an", "per_mutant", "109", "excess_pp"], 0.0)),
        ("score change", "paired lower bound of id 109 moved by 0.05 points", ci_shift),
        ("score change", "S1 failures 368 changed to 380", set_(["an", "S1_wt_rate", "failed"], 380)),
        ("score change", "P2 pooled interval upper bound moved to 1.0", set_(["an", "P2_all75", "pooled_excess", "ci95"], [-0.2, 1.0])),
        ("score change", "released KS statistic edited to 0.25", set_(["released", "found_at", "ks_all", "statistic"], 0.25)),
        ("score change", "released find of id 18 removed from the sweep", drop_sweep_find),
        ("membership change", "pair 7 of id 375 dropped (both arms)", drop_pair),
        ("membership change", "first session row duplicated", dup_row),
        ("membership change", "a mutant row of id 10 relabelled as id 18", relabel_id),
        ("membership change", "id 10 added to the P1 list", p1_add_id),
        ("membership change", "id 258 moved from import-time to function bodies in S2", s2_move),
        ("membership change", "protocol late list edited (1083 replaced by 307)", late21_edit),
        ("membership change", "id 18 regrouped as import-time", regroup),
        ("label flip", "id 10 marked attributable", set_(["an", "per_mutant", "10", "attributable"], True)),
        ("label flip", "P1 label flipped to mixed", set_(["an", "P1_late21", "label"], "mixed")),
        ("label flip", "id 109 marked not reached", set_(["an", "per_mutant", "109", "reached"], False)),
        ("label flip", "failure handling over_5pct flipped", set_(["an", "failure_handling", "over_5pct"], True)),
        ("label flip", "exit code of one wt session flipped", flip_rc),
        ("hash", "mutant sha256 of id 10 in run-meta changed", set_(["meta", "mutant_source_sha256", "10"], "0" * 64)),
        ("hash", "idna version in run-meta set to 3.4", set_(["meta", "versions", "idna"], "3.4")),
        ("hash", "a wt receipt also hashes a mutated file", wt_extra_file),
        ("hash", "one mutant seed changed in row and receipt", seed_change),
    ]
    for kind, desc, fn in tests_spec:
        t(kind, desc, fn)
    return tests


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    t0 = time.time()
    started = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    seal_problems = {s: integrity.check_seal(PKG, s) for s in SEALS}
    st = load_state()
    checks = check_all(st, seals_ok=not any(seal_problems.values()))
    rc = st["_recomputed"]
    corr = corruptions(st)
    t = rc["per_id"]
    l21 = st["late21"]
    passed = all(c["passed"] for c in checks) and all(c["rejected"] for c in corr)
    rec = {
        "label": "second implementation", "amendment": "AMENDMENT-5.md", "validated": "results/run-9 (3,000 sessions) and results/amendment-5-released-check.json",
        "started": started, "seconds": round(time.time() - t0, 1),
        "command": "environment/.venv/bin/python -B validate/validate_amendment5.py --out " + os.path.relpath(args.out, PKG),
        "imports": "numpy, scipy.stats, the standard library and toolkit prt.integrity (hashing); nothing from src/ or scripts/",
        "inputs": {"sessions": st["sessions_sha"], "run-8 sessions": st["run8_sha"], "released check": st["released_sha"],
                   "mutant locations": st["locs_sha"], "sweep": st["sweep_sha"], "receipts parsed": len(st["receipts"])},
        "tolerances": {"counts, pair tables, rates, excess, labels, ids, hashes, seeds": "exact",
                       "Newcombe paired, Newcombe unpaired and Wilson bounds": f"{TOL_CI} points",
                       "pooled id bootstrap": f"{TOL_BOOT} points (own resampling stream 20261211, B 10000)",
                       "KS statistic and p": "1e-4", "Fisher p": "1e-6"},
        "recomputed": {
            "P1": {"k": sum(t[m]["attributable"] for m in l21), "n": 21, "identical_pairs": sum(t[m]["identical"] for m in l21),
                   "valid_pairs": sum(t[m]["pairs_valid"] for m in l21),
                   "upper_bounds_range_pp": [round(min(t[m]["ci"][1] for m in l21), 2), round(max(t[m]["ci"][1] for m in l21), 2)],
                   "pooled_ci95_own_stream": [round(x, 3) for x in rc["b21"]]},
            "P2": {"k": sum(t[m]["attributable"] for m in t), "identical_pairs": sum(t[m]["identical"] for m in t),
                   "reached": [m for m in t if t[m]["reached"]], "id_109": {k: t[109][k] for k in ("a", "b", "c", "d", "excess_pp")} |
                   {"ci95": [round(x, 2) for x in t[109]["ci"]]}, "pooled_ci95_own_stream": [round(x, 3) for x in rc["b75"]]},
            "S1": {"failed": rc["s1"][0], "n": rc["s1"][1], "wilson95": [round(x, 2) for x in rc["s1"][2]],
                   "minus_run8_ci95": [round(x, 2) for x in rc["s1"][3]]},
            "released": {"found": len(rc["released"]["finds"]), "n": 75, "ks_all": [round(x, 4) for x in rc["released"]["ks_all"]],
                         "ks_late": [round(x, 4) for x in rc["released"]["ks_late"]], "fisher_p": round(rc["released"]["fisher"], 4),
                         "late": rc["released"]["late"], "idn_earliest": rc["released"]["idn_earliest"],
                         "only_idn": len(rc["released"]["only_idn"]),
                         "groups": {g: [v["n"], v["found"], v["late_only"]] for g, v in rc["released"]["groups"].items()}},
            "plain_phi_variant": {"P1_attributable": sum(t[m]["attributable_plain_phi"] for m in l21),
                                  "P2_attributable": sum(t[m]["attributable_plain_phi"] for m in t)},
        },
        "seal_problems": {k: v for k, v in seal_problems.items() if v},
        "checks": checks, "checks_passed": sum(c["passed"] for c in checks), "checks_total": len(checks),
        "corruption_tests": corr, "corruptions_rejected": sum(c["rejected"] for c in corr), "corruptions_total": len(corr),
        "notes": [
            "Newcombe method 10 is implemented as in Newcombe (1998), with phi adjusted to max(AD - BC - N/2, 0) when AD > BC; the "
            "producer's bounds match that version within 0.01 points. The plain-phi variant (narrower) gives the same attribution.",
            "Row corruptions keep the original sessions.jsonl sha256, as if an editor had also rewritten the analysis inputs; they "
            "must be caught by the receipts, the design checks or the recomputation, not by the file hash.",
            "Location groups come from this file's own AST pass over hyperlink at ec7d1726, using the changed line recorded in "
            "results/amendment-5-mutant-locations.json; the line itself is not rederived from mutmut here (the clean rerun "
            "rewrites the mutants and compares their sha256 with run-meta).",
        ],
        "passed": passed,
    }
    with integrity.open_new(args.out) as f:
        json.dump(rec, f, indent=1)
        f.write("\n")
    print(json.dumps({"passed": passed, "checks": f"{rec['checks_passed']}/{rec['checks_total']}",
                      "corruptions": f"{rec['corruptions_rejected']}/{rec['corruptions_total']}", "seconds": rec["seconds"],
                      "failed": [c["check"] for c in checks if not c["passed"]],
                      "not_rejected": [c["corruption"] for c in corr if not c["rejected"]]}, indent=1))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
