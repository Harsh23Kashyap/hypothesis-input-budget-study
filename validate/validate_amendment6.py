"""Second implementation for AMENDMENT-6 (run-10). Imports nothing from src/ or scripts/.

Inputs: the 1,234 run-10 receipts (own parse of the pytest stdout statistics blocks, the seed, the node ids and the
hashed input files), results/run-10/sessions.jsonl, run-meta.json, run-end.json and analysis.json, the run-9 and
run-7 sessions and run-9 run-meta, the released sweep CSV, results/amendment-5-released-check.json,
results/amendment-5-mutant-locations.json, results/amendment-6-prior-evidence.json and AMENDMENT-6.md's definitions.

Recomputes the 25 late finds left without test_hostnames_idn and their recording PBTs from the sweep, every audit
count (failures, failures within 100 inputs, Wilson 95% within 0.01 points), the endpoint E (exact), the paired
tables and Newcombe (1998) method 10 intervals of the paired phase and of the planted control (within 0.01 points),
the trace table T1 per id, per location group and for the 21 late-only ids (exact), failure handling, and the prior
evidence (run-7 baseline counts, the 0 of 420 Clopper-Pearson bound). Checks seals, seeds, design splits and hashes,
then plants corruptions in copies of the inputs and checks that each is rejected.

Usage: environment/.venv/bin/python -B validate/validate_amendment6.py --out results/amendment-6-validation.json
"""
import argparse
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

from scipy import stats

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.path.abspath(os.path.join(PKG, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "toolkit"))
from prt import integrity  # noqa: E402

RES = os.path.join(PKG, "results")
RUN10, RUN9, RUN7 = (os.path.join(RES, r) for r in ("run-10", "run-9", "run-7"))
SWEEP = os.path.join(ROOT, "cache", "src", "ucsd-salad__python-pbt-eval", "mutation-testing", "data", "param_sweep_times_df.csv")
IDN = "src/hyperlink/test/test_hypothesis.py::TestHypothesisStrategies::test_hostnames_idn"
SEALS = ["results/freeze.json", "results/freeze-amendment-1.json", "results/freeze-amendment-2.json",
         "results/freeze-amendment-3.json", "results/freeze-amendment-3-analysis.json", "results/freeze-amendment-4.json",
         "results/freeze-amendment-5.json", "results/freeze-amendment-6.json"]
A6_SEALED = ["AMENDMENT-6.md", "scripts/run_amendment6.py", "scripts/analyze_amendment6.py", "scripts/a6_trace.py",
             "tests/test_amendment6.py", "scripts/cheap_adds_a6.py", "results/amendment-6-prior-evidence.json"]
EARLY, N_AUDIT, N_PAIR = 100, 300, 20
TOL_CI = 0.01
Z = 1.959963984540054
BLOCK = re.compile(r"^\|{8}$")
CONTROL_SHA_FILE = "src/hyperlink/hypothesis.py"


# own statistics

def wilson(k, n):
    p = k / n
    den = 1 + Z * Z / n
    mid = (p + Z * Z / (2 * n)) / den
    half = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / den
    return mid - half, mid + half


def newcombe_paired(a, b, c, d):
    """Newcombe (1998) method 10 for p_mutant - p_wt; a both fail, b mutant only, c wt only, d neither.
    phi uses AD - BC - N/2 (floored at 0) when AD > BC, as in Newcombe's specification."""
    n = a + b + c + d
    p1, p2 = (a + b) / n, (a + c) / n
    l1, u1 = wilson(a + b, n)
    l2, u2 = wilson(a + c, n)
    den = (a + b) * (c + d) * (a + c) * (b + d)
    num = a * d - b * c
    if num > 0:
        num = max(num - n / 2, 0)
    phi = num / math.sqrt(den) if den else 0.0
    th = p1 - p2
    lo = th - math.sqrt(max((p1 - l1) ** 2 - 2 * phi * (p1 - l1) * (u2 - p2) + (u2 - p2) ** 2, 0))
    hi = th + math.sqrt(max((p2 - l2) ** 2 - 2 * phi * (p2 - l2) * (u1 - p1) + (u1 - p1) ** 2, 0))
    return 100 * lo, 100 * hi


def clopper_upper(k, n, alpha):
    return 100 * float(stats.beta.ppf(1 - alpha, k + 1, n - k)) if k < n else 100.0


def seed_of(text):
    return int(hashlib.sha256(text.encode()).hexdigest()[:12], 16)


# loading

def jsonl(path):
    with open(path) as f:
        return [json.loads(x) for x in f if x.strip()]


def parse_stats(stdout):
    """Statistics blocks of the forked Hypothesis: a |||||||| line, the node id, then key:value lines."""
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
            m = re.search(r"/(?:hyperlink|hpack)/((?:src|test)/.*)$", path)
            files[m.group(1) if m else path] = digest
        out[r["name"]] = {"stats": parse_stats(rc["stdout"]),
                          "seed": next((int(a.split("=", 1)[1]) for a in rc["cmd"] if a.startswith("--hypothesis-seed=")), None),
                          "nodes": [a for a in rc["cmd"] if "::" in a], "rc": rc["returncode"], "timed_out": rc["timed_out"],
                          "files": files, "trace_plugin": "a6_trace" in rc["cmd"], "profile": "a3_profile" in rc["cmd"],
                          "no_cache": "no:cacheprovider" in rc["cmd"]}
    return out


def load_sweep():
    rows = []
    with open(SWEEP, newline="") as f:
        for r in csv.DictReader(f):
            if r["filename"] in ("hpack", "hyperlink"):
                fi = r["foundidx"].strip()
                rows.append({"project": r["filename"], "mutation": int(r["mutation"].strip()), "status": r["status"].strip(),
                             "test": r["test"].strip(), "found_at": None if fi in ("None", "") else int(float(fi)) + 1})
    return rows


def load_state():
    rows = jsonl(os.path.join(RUN10, "sessions.jsonl"))
    st = {"rows": rows, "receipts": load_receipts(rows),
          "meta": json.load(open(os.path.join(RUN10, "run-meta.json"))),
          "end": json.load(open(os.path.join(RUN10, "run-end.json"))),
          "an": json.load(open(os.path.join(RUN10, "analysis.json"))),
          "run9": jsonl(os.path.join(RUN9, "sessions.jsonl")),
          "meta9": json.load(open(os.path.join(RUN9, "run-meta.json"))),
          "run7": jsonl(os.path.join(RUN7, "sessions.jsonl")),
          "released": json.load(open(os.path.join(RES, "amendment-5-released-check.json"))),
          "locs": {m["mutation"]: m for m in json.load(open(os.path.join(RES, "amendment-5-mutant-locations.json")))["mutants"]},
          "prior": json.load(open(os.path.join(RES, "amendment-6-prior-evidence.json"))),
          "sweep": load_sweep(),
          "late21": late21_from_protocol()}
    st["sha"] = {"sessions": integrity.sha256_file(os.path.join(RUN10, "sessions.jsonl")),
                 "run9_sessions": integrity.sha256_file(os.path.join(RUN9, "sessions.jsonl")),
                 "run7_sessions": integrity.sha256_file(os.path.join(RUN7, "sessions.jsonl")),
                 "sweep": integrity.sha256_file(SWEEP),
                 "analysis": integrity.sha256_file(os.path.join(RUN10, "analysis.json"))}
    return st


def late21_from_protocol():
    """The 21 late-only ids as AMENDMENT-5.md lists them."""
    text = open(os.path.join(PKG, "AMENDMENT-5.md")).read()
    m = re.search(r"only this test makes \(ids ([\d, ]+)\)", text)
    return [int(x) for x in m.group(1).split(",")]


# recomputation

def valid(r):
    return ("error" not in r and r.get("rc") in (0, 1) and not r.get("timed_out") and not r.get("missing")
            and r.get("tests") and all(r["tests"].get(t) for t in r["tests_run"]))


def failed(stat):
    return stat is not None and stat.get("foundidx") is not None


def late_finds(sweep):
    per = {}
    for r in sweep:
        if r["status"] == "Killed" and r["found_at"] is not None:
            per.setdefault((r["project"], r["mutation"]), []).append((r["found_at"], r["test"]))
    late = {k: v for k, v in per.items() if min(f for f, _ in v) > EARLY}
    only_idn = sorted(k[1] for k, v in late.items() if {t for _, t in v} == {IDN})
    rest = {k: sorted({t for _, t in v} - {IDN}) for k, v in late.items() if {t for _, t in v} != {IDN}}
    by_test = {}
    for (p, m), ts in rest.items():
        for t in ts:
            by_test.setdefault(t, []).append(m)
    return {"late": len(late), "only_idn": only_idn, "rest": len(rest), "by_test": {t: sorted(v) for t, v in by_test.items()},
            "rest_multi_pbt": sorted(k[1] for k, ts in rest.items() if len(ts) > 1)}


def audit_table(rows, project, tests):
    rs = [r for r in rows if r["phase"] == "audit" and r["project"] == project]
    ok = [r for r in rs if valid(r)]
    out = {}
    for t in tests:
        k = sum(1 for r in ok if failed(r["tests"].get(t)))
        early = sum(1 for r in ok if failed(r["tests"].get(t)) and r["tests"][t]["foundidx"] + 1 <= EARLY)
        lo, hi = wilson(k, len(ok)) if ok else (None, None)
        out[t] = {"failures": k, "sessions": len(ok), "within_100": early, "wilson": [100 * lo, 100 * hi] if ok else None}
    return {"sessions": len(rs), "valid": len(ok), "tests": out}


def pair_table(rows, test):
    """rows: one phase subset with arm wt/mutant and keys (mutation, pair)."""
    by = {}
    for r in rows:
        by.setdefault((r["mutation"], r["pair"]), {})[r["arm"]] = r
    a = b = c = d = ident = n = 0
    for v in by.values():
        if set(v) != {"wt", "mutant"} or not (valid(v["wt"]) and valid(v["mutant"])):
            continue
        n += 1
        fm, fw = failed(v["mutant"]["tests"][test]), failed(v["wt"]["tests"][test])
        a += fm and fw
        b += fm and not fw
        c += fw and not fm
        d += not fm and not fw
        ident += all(v["mutant"]["tests"][test][k] == v["wt"]["tests"][test][k] for k in ("totalcalls", "validcount", "foundidx"))
    lo, hi = newcombe_paired(a, b, c, d) if n else (None, None)
    return {"n": n, "a": a, "b": b, "c": c, "d": d, "identical": ident, "excess": 100 * (b - c) / n if n else None,
            "ci": [lo, hi], "attributable": bool(n) and lo > 0}


def trace_table(st):
    r9 = {(r["mutation"], r["pair"]): r for r in st["run9"] if r.get("arm") == "mutant"}
    sha9 = st["meta9"]["mutant_source_sha256"]
    groups = {f["mutation"]: f["group"] for f in st["released"]["finds"]}
    per = {}
    for r in st["rows"]:
        if r["phase"] != "trace":
            continue
        m = r["mutation"]
        e = per.setdefault(m, {"sessions": 0, "valid": 0, "import_hit": 0, "test_hit": 0, "test_hits_total": 0,
                               "file_is_mutant": 0, "module_loaded": 0, "same_as_run9": 0, "group": groups.get(m)})
        e["sessions"] += 1
        tr = r.get("trace") or {}
        if not valid(r) or not tr:
            continue
        e["valid"] += 1
        e["import_hit"] += tr.get("hits_import", 0) > 0
        e["test_hit"] += tr.get("hits_test", 0) > 0
        e["test_hits_total"] += tr.get("hits_test", 0)
        e["file_is_mutant"] += tr.get("file_sha256") == sha9.get(str(m))
        e["module_loaded"] += bool(tr.get("modules_from_path"))
        o = r9.get((m, r["pair"]))
        e["same_as_run9"] += bool(o and o.get("test")) and all(
            o["test"][k] == r["tests"][IDN][k] for k in ("totalcalls", "validcount", "foundidx"))
    by_group = {}
    for m, e in per.items():
        g = by_group.setdefault(str(e["group"]) if e["group"] else "null",
                                {"ids": 0, "line_ran_at_import": 0, "line_ran_in_test": 0, "line_never_ran": 0})
        g["ids"] += 1
        g["line_ran_in_test"] += e["test_hit"] > 0
        g["line_ran_at_import"] += e["import_hit"] > 0
        g["line_never_ran"] += e["test_hit"] == 0 and e["import_hit"] == 0
    l21 = {"ids": sum(1 for m in st["late21"] if m in per),
           "line_ran_in_test_any": sum(1 for m in st["late21"] if per.get(m, {}).get("test_hit", 0) > 0),
           "line_ran_at_import_any": sum(1 for m in st["late21"] if per.get(m, {}).get("import_hit", 0) > 0),
           "line_never_ran": sum(1 for m in st["late21"] if per.get(m) and per[m]["test_hit"] == 0 and per[m]["import_hit"] == 0)}
    return per, by_group, l21


def prior_recompute(st):
    base = [r for r in st["run7"] if r.get("phase") == "baseline"]
    out = {}
    for p in ("hpack", "hyperlink"):
        rs = [r for r in base if r["project"] == p]
        ts = sorted({t for r in rs for t in (r.get("tests") or {})})
        out[p] = {"sessions": len(rs), "fails": {t: sum(1 for r in rs if failed((r.get("tests") or {}).get(t))) for t in ts}}
    r9 = {}
    for r in st["run9"]:
        r9.setdefault((r["mutation"], r["pair"]), {})[r["arm"]] = r

    def disc(ids):
        n = k = 0
        for (m, j), v in r9.items():
            if m in ids and set(v) == {"wt", "mutant"} and v["wt"].get("test") and v["mutant"].get("test"):
                n += 1
                k += failed(v["wt"]["test"]) != failed(v["mutant"]["test"])
        return k, n
    k21, n21 = disc(set(st["late21"]))
    k_out, n_out = disc({m for m, _ in r9} - {109})
    return {"run7_baseline": out, "late21": (k21, n21, clopper_upper(k21, n21, 0.025), clopper_upper(k21, n21, 0.05)),
            "outside_109": (k_out, n_out, clopper_upper(k_out, n_out, 0.025))}


def close(a, b, tol):
    return a is not None and b is not None and abs(a - b) <= tol + 1e-9


def check_all(st, seals_ok=True):
    out = []

    def add(name, ok, detail=None):
        out.append({"check": name, "passed": bool(ok), **({"detail": detail} if detail is not None else {})})

    rows, rec, meta, an, end = st["rows"], st["receipts"], st["meta"], st["an"], st["end"]
    add("all nine seals verify (PROTOCOL.md and AMENDMENT-1 to AMENDMENT-6)", seals_ok)
    seal6 = json.load(open(os.path.join(RES, "freeze-amendment-6.json")))
    add("AMENDMENT-6 seal covers the design, runner, analysis, tracer, tests and prior evidence",
        all(f in seal6.get("files", {}) for f in A6_SEALED))
    add("analysis inputs hash equals sessions.jsonl and run-9 sessions on disk",
        an["inputs_sha256"] == {"sessions": st["sha"]["sessions"], "run9_sessions": st["sha"]["run9_sessions"]})
    add("sweep sha256 equals run-meta", st["sha"]["sweep"] == meta["sweep_sha256"])
    add("pinned versions in run-meta (idna 2.10, Hypothesis 6.123.4, Python 3.12.13)",
        meta["versions"] == {"idna": "2.10", "hypothesis": "6.123.4", "python": "3.12.13"})

    # receipts
    names = [r["name"] for r in rows]
    add("one receipt per row, names unique", len(set(names)) == len(rows) == len(rec))
    stat_bad = [r["name"] for r in rows if any(
        {k: (r["tests"].get(t) or {}).get(k) for k in ("totalcalls", "validcount", "foundidx")} != rec[r["name"]]["stats"].get(t)
        for t in r["tests_run"])]
    add("row statistics equal the own parse of every receipt's stdout", not stat_bad, stat_bad[:5])
    meta_bad = [r["name"] for r in rows if rec[r["name"]]["seed"] != r["seed"] or rec[r["name"]]["nodes"] != r["tests_run"]
                or rec[r["name"]]["rc"] != r["rc"] or rec[r["name"]]["timed_out"] != r["timed_out"]
                or not rec[r["name"]]["profile"] or not rec[r["name"]]["no_cache"]]
    add("receipt seed, node ids, exit code, timeout and plugins equal the row", not meta_bad, meta_bad[:5])
    tr_bad = [r["name"] for r in rows if rec[r["name"]]["trace_plugin"] != (r["phase"] == "trace")]
    add("the trace plugin is loaded in trace sessions only", not tr_bad, tr_bad[:5])

    # hashes of the mutated file
    sha10 = meta["mutant_source_sha256"]
    sha9 = st["meta9"]["mutant_source_sha256"]
    add("run-10 mutant source sha256 equals run-9's for all 75 hyperlink ids",
        all(sha10.get(f"hyperlink:{m}") == sha9[str(m)] for m in st["locs"]), len(st["locs"]))
    hash_bad = []
    for r in rows:
        files = rec[r["name"]]["files"]
        test_file = r["tests_run"][0].split("::")[0]
        extra = {k: v for k, v in files.items() if k != test_file}
        if r["arm"] == "wt":
            if extra:
                hash_bad.append(r["name"])
        elif r["phase"] == "control":
            if extra != {CONTROL_SHA_FILE: meta["control"]["sha256"]}:
                hash_bad.append(r["name"])
        else:
            want = sha10.get(f"{r['project']}:{r['mutation']}")
            if extra != {r.get("file"): want} or (r["project"] == "hyperlink" and r.get("file") != st["locs"][r["mutation"]]["file"]):
                hash_bad.append(r["name"])
    add("wt receipts hash only the test file; mutant receipts hash the mutated file at run-meta's sha256", not hash_bad, hash_bad[:5])
    tf = {}
    for r in rows:
        tf.setdefault(r["tests_run"][0].split("::")[0], set()).add(rec[r["name"]]["files"].get(r["tests_run"][0].split("::")[0]))
    add("one test-file sha256 per test file over all sessions", all(len(v) == 1 for v in tf.values()), {k: len(v) for k, v in tf.items()})

    # design and seeds
    ph = {}
    for r in rows:
        ph[r["phase"]] = ph.get(r["phase"], 0) + 1
    add("phase sizes trace 474, control 40, audit 600, paired 120",
        ph == {"trace": 474, "control": 40, "audit": 600, "paired": 120}, ph)
    l21 = set(st["late21"])
    want_trace = {(m, j) for m in st["locs"] for j in range(1, 21) if j == 1 or m in l21}
    got_trace = {(r["mutation"], r["pair"]) for r in rows if r["phase"] == "trace"}
    add("trace jobs: 75 ids with pair 1 and the 21 late-only ids with pairs 2 to 20", want_trace == got_trace and len(want_trace) == 474)
    s9 = {(r["mutation"], r["pair"]): r["seed"] for r in st["run9"] if r["arm"] == "mutant"}
    seed_bad = []
    for r in rows:
        if r["phase"] == "trace":
            w = s9.get((r["mutation"], r["pair"]))
        elif r["phase"] == "control":
            w = seed_of(f"amendment-6:hyperlink:control-pair:{r['pair']}")
        elif r["phase"] == "audit":
            w = seed_of(f"amendment-6:{r['project']}:audit:{r['pair']}")
        else:
            w = seed_of(f"amendment-6:{r['project']}:pair:{r['tests_run'][0].split('::')[-1]}:{r['mutation']}:{r['pair']}")
        if w != r["seed"]:
            seed_bad.append(r["name"])
    add("every seed follows its AMENDMENT-6 rule (trace seeds equal run-9's mutant arm)", not seed_bad, seed_bad[:5])
    ctl = {(r["pair"], r["arm"]) for r in rows if r["phase"] == "control"}
    add("control: pairs 1 to 20, both arms, one IDN node", ctl == {(j, a) for j in range(1, 21) for a in ("wt", "mutant")}
        and all(r["tests_run"] == [IDN] for r in rows if r["phase"] == "control"))
    sweep_tests = {p: sorted({r["test"] for r in st["sweep"] if r["project"] == p}) for p in ("hpack", "hyperlink")}
    want_tests = {"hpack": sweep_tests["hpack"], "hyperlink": [t for t in sweep_tests["hyperlink"] if t != IDN]}
    add("audited PBTs: the sweep's 9 hpack PBTs and 13 hyperlink PBTs other than test_hostnames_idn",
        {p: sorted(v) for p, v in meta["audited_tests"].items()} == want_tests
        and sum(len(v) for v in want_tests.values()) == 22, {p: len(v) for p, v in want_tests.items()})
    aud_bad = [p for p in ("hpack", "hyperlink") if
               sorted(r["pair"] for r in rows if r["phase"] == "audit" and r["project"] == p) != list(range(1, N_AUDIT + 1))
               or any(sorted(r["tests_run"]) != want_tests[p] or r["arm"] != "wt" or r["mutation"] is not None
                      for r in rows if r["phase"] == "audit" and r["project"] == p)]
    add("audit: k = 1 to 300 per project, unmutated, every PBT of the project", not aud_bad, aud_bad)

    # late finds and E
    lf = late_finds(st["sweep"])
    st["_lf"] = lf
    add("released late finds 46; 21 only by test_hostnames_idn equal AMENDMENT-5's list; 25 left",
        lf["late"] == 46 and lf["only_idn"] == sorted(st["late21"]) and lf["rest"] == 25, [lf["late"], len(lf["only_idn"]), lf["rest"]])
    add("the 25 sit on one PBT each besides test_hostnames_idn (22 hpack, 3 hyperlink), equal to run-meta and prior evidence",
        lf["by_test"] == {t: sorted(v) for t, v in meta["late_by_test"].items()} == {t: sorted(v) for t, v in st["prior"]["late_without_idn"]["by_test"].items()}
        and not lf["rest_multi_pbt"], {t: len(v) for t, v in lf["by_test"].items()})
    A = {p: audit_table(rows, p, want_tests[p]) for p in ("hpack", "hyperlink")}
    st["_A"] = A
    a_bad = []
    for p in A:
        aa = an["A_audit"][p]
        if (aa["sessions"], aa["valid"]) != (A[p]["sessions"], A[p]["valid"]) or set(aa["tests"]) != set(A[p]["tests"]):
            a_bad.append(p)
            continue
        for t, v in A[p]["tests"].items():
            w = aa["tests"][t]
            if (w["failures"], w["sessions"], w["failures_within_100"], w["fails_on_unmutated"]) != (v["failures"], v["sessions"], v["within_100"], v["failures"] > 0) \
                    or not (close(w["wilson_95_pct"][0], v["wilson"][0], TOL_CI) and close(w["wilson_95_pct"][1], v["wilson"][1], TOL_CI)) \
                    or not close(w["rate_pct"], 100 * v["failures"] / v["sessions"], 0.005):
                a_bad.append(t)
    add("A: failures, failures within 100 inputs and sessions exact; rate and Wilson 95% within 0.01 points for all 22 PBTs",
        not a_bad, a_bad[:5])
    fails_by = {t: v for p in A for t, v in A[p]["tests"].items()}
    E = sum(len(ids) for t, ids in lf["by_test"].items() if fails_by[t]["failures"] > 0)
    unrun = sum(len(ids) for t, ids in lf["by_test"].items() if fails_by[t]["sessions"] == 0)
    st["_E"] = (E, unrun)
    pe = {x["test"]: x for x in an["E_endpoint"]["per_test"]}
    add("E: 3 of 25 late finds sit on a PBT that fails on unmutated code; per-test rows exact",
        (an["E_endpoint"]["E"], an["E_endpoint"]["of"], an["E_endpoint"]["unrun"]) == (E, 25, unrun) and E == 3
        and set(pe) == set(lf["by_test"]) and all(
            pe[t]["late_finds"] == len(lf["by_test"][t]) and pe[t]["failures"] == fails_by[t]["failures"]
            and pe[t]["sessions"] == fails_by[t]["sessions"] and pe[t]["status"] == ("fails" if fails_by[t]["failures"] else "no failure")
            for t in pe), [E, unrun])
    trig = {t: sorted(ids) for t, ids in lf["by_test"].items() if fails_by[t]["failures"] > 0}
    run_trig = {}
    for phase in end["phases"]:
        if phase["phase"].startswith("paired-"):
            run_trig.update({t: sorted(v) for t, v in phase["triggered"].items()})
    add("paired phase triggered for exactly the failing PBTs that record late finds", trig == run_trig, trig)

    # C paired
    C = {}
    for t, ids in trig.items():
        for m in ids:
            C[m] = pair_table([r for r in rows if r["phase"] == "paired" and r["mutation"] == m and r["tests_run"] == [t]], t)
    st["_C"] = C
    c_bad = []
    for t, ids in trig.items():
        for m in ids:
            w, v = an["C_paired"].get(t, {}).get(str(m)), C[m]
            if w is None:
                c_bad.append(m)
                continue
            if (w["valid_pairs"], w["a_both"], w["b_mutant_only"], w["c_wt_only"], w["d_neither"], w["identical"], w["attributable"]) != \
                    (v["n"], v["a"], v["b"], v["c"], v["d"], v["identical"], v["attributable"]) or v["n"] != N_PAIR \
                    or not close(w["excess_pct"], v["excess"], 1e-9) or not all(close(x, y, TOL_CI) for x, y in zip(w["ci95_pct"], v["ci"])):
                c_bad.append(m)
        s = an["C_paired"].get(t + "#summary", {})
        if (s.get("ids"), s.get("attributable")) != (len(ids), sum(C[m]["attributable"] for m in ids)):
            c_bad.append(t)
    add("C: pair tables, identity counts and labels exact; Newcombe paired bounds within 0.01 points", not c_bad and C, c_bad)

    # T2 control
    T2 = pair_table([r for r in rows if r["phase"] == "control"], IDN)
    mfail = [r for r in rows if r["phase"] == "control" and r["arm"] == "mutant" and valid(r) and failed(r["tests"][IDN])]
    T2["mutant_fails"] = len(mfail)
    T2["found_at"] = sorted({r["tests"][IDN]["foundidx"] + 1 for r in mfail})
    T2["passes"] = T2["n"] == N_PAIR and T2["mutant_fails"] == N_PAIR and T2["attributable"]
    st["_T2"] = T2
    w = an["T2_control"]
    add("T2: planted control table, excess, Newcombe bounds and pass label",
        (w["valid_pairs"], w["a_both"], w["b_mutant_only"], w["c_wt_only"], w["d_neither"], w["identical"], w["mutant_fails"],
         w["mutant_found_at_values"], w["attributable"], w["passes"]) ==
        (T2["n"], T2["a"], T2["b"], T2["c"], T2["d"], T2["identical"], T2["mutant_fails"], T2["found_at"], T2["attributable"], T2["passes"])
        and close(w["excess_pct"], T2["excess"], 1e-9) and all(close(x, y, TOL_CI) for x, y in zip(w["ci95_pct"], T2["ci"])) and T2["passes"],
        {k: T2[k] for k in ("a", "b", "c", "d", "excess", "ci")})

    # T1 trace
    per, by_group, l21t = trace_table(st)
    st["_T1"] = (per, by_group, l21t)
    t1 = an["T1_trace"]
    pb = [m for m in per if t1["per_id"].get(str(m)) != per[m]]
    add("T1 per id: sessions, line hits at import and in the test, file sha256, module loaded, same as run-9, group (exact)",
        not pb and set(t1["per_id"]) == {str(m) for m in per}, pb[:5])
    add("T1 by location group and late-only 21 exact", t1["by_group"] == by_group and t1["late_only_21"] == l21t,
        {"by_group": by_group, "late_only_21": l21t})
    tot = {k: sum(e[k] for e in per.values()) for k in ("sessions", "valid", "file_is_mutant", "module_loaded", "same_as_run9")}
    add("T1 totals: 474 traced sessions, all valid, all load the mutant file and repeat run-9's mutant arm",
        tot == {k: 474 for k in tot} and all(t1[k] == tot[k] for k in tot), tot)
    add("T1 id 117: 20 sessions, line 245, never ran", t1["id_117"] == {**per[117]} and per[117]["test_hit"] == 0
        and per[117]["import_hit"] == 0 and st["locs"][117]["line"] == 245 and per[117]["sessions"] == 20)
    lines_bad = [r["name"] for r in rows if r["phase"] == "trace" and (r.get("trace") or {}).get("line") != st["locs"][r["mutation"]]["line"]]
    add("every trace counts the mutated line recorded in amendment-5-mutant-locations.json", not lines_bad, lines_bad[:5])

    # failure handling and run-end
    nv = [r["name"] for r in rows if not valid(r)]
    fh = an["failure_handling"]
    add("failure handling: 0 of 1,234 not valid, by phase exact",
        fh["sessions"] == len(rows) and fh["not_valid"] == len(nv) and fh["over_5pct"] == (len(nv) > 0.05 * len(rows))
        and fh["by_phase"] == {p: sum(1 for r in rows if r["phase"] == p and not valid(r)) for p in ("trace", "control", "audit", "paired")},
        len(nv))
    rcc = {}
    for r in rows:
        rcc[str(r["rc"])] = rcc.get(str(r["rc"]), 0) + 1
    add("run-end counts equal the rows (sessions, rc counts, errors, timeouts, missing statistics)",
        end["sessions"] == len(rows) and end["rc_counts"] == rcc and end["errors"] == sum("error" in r for r in rows)
        and end["timed_out"] == sum(bool(r["timed_out"]) for r in rows) and end["missing_stats"] == sum(bool(r["missing"]) for r in rows),
        rcc)

    # prior evidence
    pr = prior_recompute(st)
    st["_prior"] = pr
    p7 = st["prior"]["run7_baseline"]
    add("prior evidence: run-7 baseline per-PBT failures exact (22 PBTs 0 of 20, test_hostnames_idn 5 of 20)",
        all(p7[p]["sessions"] == pr["run7_baseline"][p]["sessions"] == 20 and
            {t: v["failures"] for t, v in p7[p]["tests"].items()} == pr["run7_baseline"][p]["fails"] for p in ("hpack", "hyperlink"))
        and pr["run7_baseline"]["hyperlink"]["fails"].get(IDN) == 5
        and sum(v for p in pr["run7_baseline"] for t, v in pr["run7_baseline"][p]["fails"].items() if t != IDN) == 0)
    k21, n21, cp2, cp1 = pr["late21"]
    ko, no, cpo = pr["outside_109"]
    b = st["prior"]["a5_discordance"]
    add("prior evidence: 0 of 420 and 0 of 1,480 discordant run-9 pairs; Clopper-Pearson bounds within 0.001 points",
        (k21, n21, ko, no) == (b["late_only_discordant"], b["late_only_pairs"], b["outside_109_discordant"], b["pairs_outside_109"]) == (0, 420, 0, 1480)
        and close(b["bound_late_only"]["clopper_pearson_two_sided_95_upper"], cp2, 0.001)
        and close(b["bound_late_only"]["one_sided_95_upper"], cp1, 0.001)
        and close(b["bound_outside_109"]["clopper_pearson_two_sided_95_upper"], cpo, 0.001),
        [round(cp2, 3), round(cp1, 3), round(cpo, 3)])
    return out


def corruptions(st):
    tests = []

    def t(kind, desc, fn):
        c = copy.deepcopy({k: v for k, v in st.items() if not k.startswith("_")})
        fn(c)
        try:
            bad = [x["check"] for x in check_all(c) if not x["passed"]]
        except Exception as e:  # a corruption that breaks the recomputation is a rejection, recorded as such
            bad = [f"exception in recomputation: {type(e).__name__}: {e}"[:200]]
        tests.append({"kind": kind, "corruption": desc, "rejected": bool(bad), "caught_by": bad[:4]})

    def row(c, name):
        return next(r for r in c["rows"] if r["name"] == name)

    def set_(path, val):
        def f(c):
            o = c
            for k in path[:-1]:
                o = o[k]
            o[path[-1]] = val
        return f

    dec = "src/hyperlink/test/test_hypothesis.py::TestHypothesisStrategies::test_decoded_urls"
    hp = "test/test_hpack.py::TestDictToIterable::test_ordering_applies_to_encoding"
    fail_audit = next(r["name"] for r in st["rows"] if r["phase"] == "audit" and failed(r["tests"].get(dec)))
    pass_hp = next(r["name"] for r in st["rows"] if r["phase"] == "audit" and r["project"] == "hpack")

    def reorder_rows(c):
        c["rows"].reverse()
        a = row(c, fail_audit)
        b = next(r for r in c["rows"] if r["phase"] == "audit" and r["project"] == "hyperlink" and not failed(r["tests"].get(dec)))
        a["tests"], b["tests"] = b["tests"], a["tests"]

    def swap_trace_rows(c):
        a, b = row(c, "trace-m00117-j03"), row(c, "trace-m00258-j03")
        a["trace"], b["trace"] = b["trace"], a["trace"]

    def swap_control_arms(c):
        a, b = row(c, "control-mutant-j05"), row(c, "control-wt-j05")
        a["arm"], b["arm"] = b["arm"], a["arm"]

    def reorder_receipts(c):
        names = [r["name"] for r in c["rows"] if r["phase"] == "audit" and r["project"] == "hyperlink"][:2]
        c["receipts"][names[0]], c["receipts"][names[1]] = c["receipts"][names[1]], c["receipts"][names[0]]

    def hide_audit_fail(c):
        r = row(c, fail_audit)
        r["tests"][dec]["foundidx"] = None
        c["receipts"][fail_audit]["stats"][dec]["foundidx"] = None

    def plant_hpack_fail(c):
        r = row(c, pass_hp)
        r["tests"][hp]["foundidx"] = 250
        c["receipts"][pass_hp]["stats"][hp]["foundidx"] = 250

    def shift_found(c):
        r = row(c, fail_audit)
        r["tests"][dec]["foundidx"] += 1

    def trace_hit(c):
        r = row(c, "trace-m00117-j07")
        r["trace"]["hits_test"] = 3

    def paired_mutant_fail(c):
        name = next(r["name"] for r in c["rows"] if r["phase"] == "paired" and r["arm"] == "mutant" and r["mutation"] == 718)
        r = row(c, name)
        r["tests"][dec]["foundidx"] = 300
        c["receipts"][name]["stats"][dec]["foundidx"] = 300

    def drop_audit(c):
        name = [r["name"] for r in c["rows"] if r["phase"] == "audit" and r["project"] == "hpack"][-1]
        c["rows"] = [r for r in c["rows"] if r["name"] != name]
        c["receipts"].pop(name)

    def dup_audit(c):
        r = copy.deepcopy(row(c, pass_hp))
        r["name"] = r["name"] + "-dup"
        c["rows"].append(r)
        c["receipts"][r["name"]] = c["receipts"][pass_hp]

    def drop_trace(c):
        c["rows"] = [r for r in c["rows"] if r["name"] != "trace-m00117-j20"]
        c["receipts"].pop("trace-m00117-j20")

    def move_late_find(c):
        c["meta"]["late_by_test"][hp] = c["meta"]["late_by_test"][hp][:-1]
        c["meta"]["late_by_test"][dec] = c["meta"]["late_by_test"][dec] + [10145]

    def drop_sweep_find(c):
        for r in c["sweep"]:
            if r["project"] == "hpack" and r["mutation"] == 1683 and r["test"] == hp:
                r["found_at"] = None

    def late21_edit(c):
        c["late21"] = [x for x in c["late21"] if x != 1083] + [307]

    def regroup(c):
        for f in c["released"]["finds"]:
            if f["mutation"] == 117:
                f["group"] = "function bodies outside it"

    def drop_audited_test(c):
        c["meta"]["audited_tests"]["hyperlink"] = c["meta"]["audited_tests"]["hyperlink"][1:]

    def ci_shift(c):
        c["an"]["C_paired"][dec]["146"]["ci95_pct"] = [-15.0, 17.05]

    def wilson_shift(c):
        c["an"]["A_audit"]["hpack"]["tests"][hp]["wilson_95_pct"] = [0.0, 0.9]

    def seed_change(c):
        name = "audit-hpack-k010"
        row(c, name)["seed"] += 1
        c["receipts"][name]["seed"] += 1

    def wrong_mutant_hash(c):
        name = "paired-hyperlink-test_decoded_urls-mutant-m00146-j03"
        f = row(c, name)["file"]
        c["receipts"][name]["files"][f] = "0" * 64

    def wt_extra_file(c):
        name = "control-wt-j03"
        c["receipts"][name]["files"][CONTROL_SHA_FILE] = c["meta"]["control"]["sha256"]

    def trace_wrong_file(c):
        row(c, "trace-m00415-j04")["trace"]["file_sha256"] = "f" * 64

    def run9_edit(c):
        r = next(r for r in c["run9"] if r["arm"] == "mutant" and r["mutation"] == 117 and r["pair"] == 5)
        r["test"]["validcount"] += 1

    def prior_bound(c):
        c["prior"]["a5_discordance"]["bound_late_only"]["clopper_pearson_two_sided_95_upper"] = 0.5

    spec = [
        ("reorder", "rows reversed and the statistics of a failing and a passing hyperlink audit session swapped", reorder_rows),
        ("reorder", "trace records of two late-only ids swapped (117 and 258, pair 3)", swap_trace_rows),
        ("reorder", "two hyperlink audit receipts swapped between rows", reorder_receipts),
        ("reorder", "control arms swapped in pair 5", swap_control_arms),
        ("score change", "one test_decoded_urls audit failure hidden in row and receipt", hide_audit_fail),
        ("score change", "an hpack audit failure planted for test_ordering_applies_to_encoding in row and receipt", plant_hpack_fail),
        ("score change", "one audit foundidx shifted by 1 in the row only", shift_found),
        ("score change", "id 117 trace given 3 test hits", trace_hit),
        ("score change", "a paired mutant session of id 718 made to fail in row and receipt", paired_mutant_fail),
        ("score change", "a run-9 mutant validcount changed (id 117, pair 5)", run9_edit),
        ("score change", "prior-evidence Clopper-Pearson bound edited to 0.5", prior_bound),
        ("membership change", "last hpack audit session dropped", drop_audit),
        ("membership change", "an hpack audit session duplicated", dup_audit),
        ("membership change", "trace session of id 117 pair 20 dropped", drop_trace),
        ("membership change", "a late find moved from hpack's PBT to test_decoded_urls in run-meta", move_late_find),
        ("membership change", "one hpack released find removed from the sweep (id 1683)", drop_sweep_find),
        ("membership change", "AMENDMENT-5 late list edited (1083 replaced by 307)", late21_edit),
        ("membership change", "one hyperlink PBT dropped from the audited list", drop_audited_test),
        ("label flip", "E changed to 0", set_(["an", "E_endpoint", "E"], 0)),
        ("label flip", "T2 control pass label flipped to false", set_(["an", "T2_control", "passes"], False)),
        ("label flip", "id 146 paired label flipped to attributable", set_(["an", "C_paired", dec, "146", "attributable"], True)),
        ("label flip", "test_decoded_urls fails_on_unmutated flipped", set_(["an", "A_audit", "hyperlink", "tests", dec, "fails_on_unmutated"], False)),
        ("label flip", "id 117 regrouped to function bodies", regroup),
        ("score change", "paired interval of id 146 moved", ci_shift),
        ("score change", "hpack Wilson upper bound edited to 0.9", wilson_shift),
        ("hash", "one audit seed changed in row and receipt", seed_change),
        ("hash", "a paired mutant receipt hashes a different mutated file", wrong_mutant_hash),
        ("hash", "a control wt receipt also hashes the planted file", wt_extra_file),
        ("hash", "a trace records a file sha256 that is not the mutant", trace_wrong_file),
        ("hash", "run-meta sweep sha256 edited", set_(["meta", "sweep_sha256"], "0" * 64)),
    ]
    for kind, desc, fn in spec:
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
    corr = corruptions(st)
    passed = all(c["passed"] for c in checks) and all(c["rejected"] for c in corr)
    A, C, T2, (E, unrun) = st["_A"], st["_C"], st["_T2"], st["_E"]
    per, by_group, l21t = st["_T1"]
    pr = st["_prior"]
    rec = {
        "validator": "validate/validate_amendment6.py",
        "label": "second implementation", "amendment": "AMENDMENT-6.md", "validated": "results/run-10 (1,234 sessions)",
        "started": started, "seconds": round(time.time() - t0, 1),
        "command": "environment/.venv/bin/python -B validate/validate_amendment6.py --out " + os.path.relpath(args.out, PKG),
        "imports": "scipy.stats, the standard library and toolkit prt.integrity (hashing); nothing from src/ or scripts/",
        "inputs": {**{k: v for k, v in st["sha"].items()}, "receipts parsed": len(st["receipts"])},
        "tolerances": {"counts, pair tables, trace table, endpoint, labels, ids, hashes, seeds": "exact",
                       "Wilson and Newcombe paired bounds": f"{TOL_CI} points", "Clopper-Pearson bounds": "0.001 points"},
        "recomputed": {
            "primary_endpoint": {"E": E, "of": 25, "unrun": unrun},
            "late_finds": {"released_late": st["_lf"]["late"], "only_idn": len(st["_lf"]["only_idn"]), "left": st["_lf"]["rest"],
                           "by_test": {t: len(v) for t, v in st["_lf"]["by_test"].items()}},
            "audit": {p: {"valid_sessions": A[p]["valid"],
                          "failing_pbts": {t: [v["failures"], v["within_100"], [round(x, 2) for x in v["wilson"]]]
                                           for t, v in A[p]["tests"].items() if v["failures"]},
                          "pbts_with_0_failures": sum(1 for v in A[p]["tests"].values() if v["failures"] == 0),
                          "wilson_0_of_300_pct": [round(x * 100, 2) for x in wilson(0, N_AUDIT)]} for p in A},
            "paired": {str(m): {"abcd": [v["a"], v["b"], v["c"], v["d"]], "identical": v["identical"], "excess_pp": v["excess"],
                                "ci95": [round(x, 2) for x in v["ci"]], "attributable": v["attributable"]} for m, v in C.items()},
            "control": {"abcd": [T2["a"], T2["b"], T2["c"], T2["d"]], "excess_pp": T2["excess"], "ci95": [round(x, 2) for x in T2["ci"]],
                        "mutant_fails": T2["mutant_fails"], "found_at": T2["found_at"], "passes": T2["passes"]},
            "trace": {"sessions": sum(e["sessions"] for e in per.values()), "same_as_run9": sum(e["same_as_run9"] for e in per.values()),
                      "file_is_mutant": sum(e["file_is_mutant"] for e in per.values()), "late_only_21": l21t, "by_group": by_group,
                      "id_117": per[117]},
            "prior": {"late21_discordant": list(pr["late21"][:2]), "late21_cp_two_sided_upper_pct": round(pr["late21"][2], 3),
                      "late21_one_sided_upper_pct": round(pr["late21"][3], 3), "outside_109_discordant": list(pr["outside_109"][:2]),
                      "outside_109_cp_upper_pct": round(pr["outside_109"][2], 3)},
        },
        "seal_problems": {k: v for k, v in seal_problems.items() if v},
        "checks": [{"name": c["check"], "ok": c["passed"], **({"detail": c["detail"]} if "detail" in c else {})} for c in checks],
        "checks_passed": sum(c["passed"] for c in checks), "checks_total": len(checks),
        "corruption_tests": [{"name": c["corruption"], "kind": c["kind"], "rejected": c["rejected"], "caught_by": c["caught_by"]} for c in corr],
        "corruptions_rejected": sum(c["rejected"] for c in corr), "corruptions_total": len(corr),
        "notes": [
            "A late find is a released (project, mutation) whose earliest found_at over its Killed rows with an index (foundidx + 1) "
            "is above 100. The 25 left are those whose finding tests are not only test_hostnames_idn; one of them (a test_decoded_urls "
            "id) is also found by test_hostnames_idn, and none is found by two PBTs other than test_hostnames_idn.",
            "A failure is a recorded foundidx; failures within 100 inputs are foundidx + 1 <= 100. Discordant run-9 pairs differ in "
            "whether the two arms fail.",
            "Row corruptions keep the original sessions.jsonl sha256, as if an editor had also rewritten the analysis inputs; they "
            "must be caught by the receipts, the design checks or the recomputation, not by the file hash.",
            "Trace hit counts exist only in sessions.jsonl (the plugin's JSON was folded into each row); the receipts carry the "
            "plugin flag, the seed and the hashed mutant file, which are checked against the rows.",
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
