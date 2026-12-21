"""Second implementation for AMENDMENT-7 (run-11). Imports nothing from src/ or scripts/.

Inputs: the 1,203 run-11 session receipts and the repro-direct receipt (own parse of the pytest stdout statistics
blocks, the falsifying host name, the seed, the node ids, the plugins and the hashed input files),
results/run-11/sessions.jsonl, run-meta.json, run-end.json, repro-direct.json and analysis.json, the run-8 sessions
and receipts, the run-10 sessions and run-meta, the released sweep CSV, results/amendment-5-mutant-locations.json,
the hyperlink and hpack trees in the cache and AMENDMENT-7.md's definitions.

Recomputes the dynamic class per mutant from the coverage records (exact), the coverage summary per PBT, the primary
R and the Q2 tallies from the dynamic classes and the sealed static flags (exact), reads the static side itself where
it can (module-level imports of the test file that the name graph counts as roots; the hpack lines inside the
module-level HUFFMAN_TABLE assignment and the functions that read it), the traced positive control (exact), the
reproducer (exact, with an own idna check in the pinned venv), the paired tables and Newcombe (1998) method 10
intervals for the 22 hpack ids (within 0.01 points) and failure handling. Checks seals, seeds, design splits and
hashes, then plants corruptions in copies of the inputs and checks that each is rejected.

Usage: environment/.venv/bin/python -B validate/validate_amendment7.py --out results/amendment-7-validation.json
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
import subprocess
import sys
import time

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.path.abspath(os.path.join(PKG, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "toolkit"))
from prt import integrity  # noqa: E402

RES = os.path.join(PKG, "results")
RUN11, RUN10, RUN8 = (os.path.join(RES, r) for r in ("run-11", "run-10", "run-8"))
CACHE = os.path.join(ROOT, "cache", "src")
SWEEP = os.path.join(CACHE, "ucsd-salad__python-pbt-eval", "mutation-testing", "data", "param_sweep_times_df.csv")
TREES = {"hyperlink": os.path.join(CACHE, "python-hyper__hyperlink@ec7d1726"),
         "hpack": os.path.join(CACHE, "python-hyper__hpack@02afcab2")}
A3_PY = os.path.join(PKG, "environment", "a3", ".venv", "bin", "python")
IDN = "src/hyperlink/test/test_hypothesis.py::TestHypothesisStrategies::test_hostnames_idn"
DEC = "src/hyperlink/test/test_hypothesis.py::TestHypothesisStrategies::test_decoded_urls"
HP = "test/test_hpack.py::TestDictToIterable::test_ordering_applies_to_encoding"
REACH_TESTS = {IDN: "hyperlink", DEC: "hyperlink", HP: "hpack"}
SEALS = ["results/freeze.json", "results/freeze-amendment-1.json", "results/freeze-amendment-2.json",
         "results/freeze-amendment-3.json", "results/freeze-amendment-3-analysis.json", "results/freeze-amendment-4.json",
         "results/freeze-amendment-5.json", "results/freeze-amendment-6.json", "results/freeze-amendment-7.json"]
A7_SEALED = ["AMENDMENT-7.md", "scripts/run_amendment7.py", "scripts/analyze_amendment7.py", "scripts/a7_cover.py",
             "scripts/a7_static.py", "scripts/a7_repro_check.py", "tests/test_amendment7.py"]
EARLY, N_REACH, N_PAIR, N_CONTROL, N_REPRO = 100, 100, 20, 20, 3
TOL_CI = 0.01
Z = 1.959963984540054
BLOCK = re.compile(r"^\|{8}$")
HOST = re.compile(r"^E\s+AssertionError: Invalid IDN host name: (.+)$", re.M)


# own statistics

def wilson(k, n):
    p = k / n
    den = 1 + Z * Z / n
    mid = (p + Z * Z / (2 * n)) / den
    half = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / den
    return mid - half, mid + half


def newcombe_paired(a, b, c, d):
    """Newcombe (1998) method 10 for p_mutant - p_wt; a both fail, b mutant only, c wt only, d neither."""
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


def seed_of(text):
    return int(hashlib.sha256(text.encode()).hexdigest()[:12], 16)


# loading

def jsonl(path):
    with open(path) as f:
        return [json.loads(x) for x in f if x.strip()]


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


def host_of(stdout):
    m = HOST.search(stdout)
    return None if not m else ast.literal_eval(m.group(1))


def load_receipt(path):
    with gzip.open(os.path.join(PKG, path)) as f:
        rc = json.load(f)
    files = {}
    for p, digest in rc["input_sha256"].items():
        m = re.search(r"/(?:hyperlink|hpack)/((?:src|test)/.*)$", p)
        files[m.group(1) if m else p] = digest
    cmd = rc["cmd"]
    return {"stats": parse_stats(rc["stdout"]), "host": host_of(rc["stdout"]),
            "seed": next((int(a.split("=", 1)[1]) for a in cmd if a.startswith("--hypothesis-seed=")), None),
            "nodes": [a for a in cmd if "::" in a], "rc": rc["returncode"], "timed_out": rc["timed_out"], "files": files,
            "cover_plugin": "a7_cover" in cmd, "trace_plugin": "a6_trace" in cmd, "profile": "a3_profile" in cmd,
            "no_cache": "no:cacheprovider" in cmd}


def load_sweep():
    rows = []
    with open(SWEEP, newline="") as f:
        for r in csv.DictReader(f):
            if r["filename"] in ("hpack", "hyperlink"):
                fi = r["foundidx"].strip()
                rows.append({"project": r["filename"], "mutation": int(r["mutation"].strip()), "status": r["status"].strip(),
                             "test": r["test"].strip(), "found_at": None if fi in ("None", "") else int(float(fi)) + 1})
    return rows


def late21_from_protocol():
    text = open(os.path.join(PKG, "AMENDMENT-5.md")).read()
    m = re.search(r"only this test makes \(ids ([\d, ]+)\)", text)
    return [int(x) for x in m.group(1).split(",")]


def load_state():
    rows = jsonl(os.path.join(RUN11, "sessions.jsonl"))
    run8 = jsonl(os.path.join(RUN8, "sessions.jsonl"))
    direct = json.load(open(os.path.join(RUN11, "repro-direct.json")))
    with gzip.open(os.path.join(PKG, direct["receipt"])) as f:
        drc = json.load(f)
    st = {"rows": rows, "receipts": {r["name"]: load_receipt(r["receipt"]) for r in rows},
          "meta": json.load(open(os.path.join(RUN11, "run-meta.json"))),
          "end": json.load(open(os.path.join(RUN11, "run-end.json"))),
          "an": json.load(open(os.path.join(RUN11, "analysis.json"))),
          "direct": direct, "direct_receipt": {"stdout": drc["stdout"], "rc": drc["returncode"], "cmd": drc["cmd"]},
          "run8": run8, "run10": jsonl(os.path.join(RUN10, "sessions.jsonl")),
          "meta10": json.load(open(os.path.join(RUN10, "run-meta.json"))),
          "locs": {m["mutation"]: m for m in json.load(open(os.path.join(RES, "amendment-5-mutant-locations.json")))["mutants"]},
          "sweep": load_sweep(), "late21": late21_from_protocol()}
    first_fail = min((r for r in run8 if r.get("test") and r["test"].get("foundidx") is not None), key=lambda r: r["index"])
    st["run8_first"] = {"row": first_fail, "receipt": load_receipt(first_fail["receipt"])}
    st["sha"] = {"sessions": integrity.sha256_file(os.path.join(RUN11, "sessions.jsonl")),
                 "run_meta": integrity.sha256_file(os.path.join(RUN11, "run-meta.json")),
                 "analysis": integrity.sha256_file(os.path.join(RUN11, "analysis.json")),
                 "run8_sessions": integrity.sha256_file(os.path.join(RUN8, "sessions.jsonl")),
                 "run10_sessions": integrity.sha256_file(os.path.join(RUN10, "sessions.jsonl")),
                 "sweep": integrity.sha256_file(SWEEP),
                 "freeze_txt": integrity.sha256_file(os.path.join(PKG, "environment", "a3", "freeze.txt"))}
    return st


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
    by_test = {}
    for (p, m), v in late.items():
        ts = {t for _, t in v} - {IDN}
        for t in ts:
            by_test.setdefault(t, []).append(m)
    return {"late": len(late), "only_idn": only_idn, "by_test": {t: sorted(v) for t, v in by_test.items()}}


def mutants_46(st):
    """(project, mutation, recording PBT, group, file, line): hyperlink from the locations file, hpack from run-meta."""
    out = []
    for m in st["late21"]:
        if m in st["locs"]:
            out.append(("hyperlink", m, IDN, "idn_21", st["locs"][m]["file"], st["locs"][m]["line"]))
    for m in st["meta"]["late_by_test"][DEC]:
        if m in st["locs"]:
            out.append(("hyperlink", m, DEC, "decoded_3", st["locs"][m]["file"], st["locs"][m]["line"]))
    for m in st["meta"]["late_by_test"][HP]:
        if str(m) not in st["meta"]["hpack_mutants"]:
            continue
        hm = st["meta"]["hpack_mutants"][str(m)]
        out.append(("hpack", m, HP, "hpack_22", hm["file"], hm["line"]))
    return out


def reach_rows(rows, test):
    return sorted((r for r in rows if r["phase"] == "reach" and r["tests_run"] == [test]), key=lambda r: r["pair"])


def dynamic_classes(st):
    rows = st["rows"]
    per = {}
    for project, m, test, group, f, line in mutants_46(st):
        rs = [r for r in reach_rows(rows, test) if valid(r) and r.get("cover")]
        n_test = sum(1 for r in rs if line in r["cover"]["test"].get(f, []))
        n_imp = sum(1 for r in rs if line in r["cover"]["import"].get(f, []))
        per[m] = {"project": project, "test": test, "group": group, "file": f, "line": line, "sessions": len(rs),
                  "test_sessions": n_test, "import_sessions": n_imp,
                  "dynamic": "test" if n_test else ("import" if n_imp else "never")}
    return per


def coverage_summary(rows):
    out = {}
    for test in REACH_TESTS:
        rs = reach_rows(rows, test)
        ok = [r for r in rs if valid(r) and r.get("cover")]
        first = set()
        for r in ok[:50]:
            first |= {(f, x) for f, ls in r["cover"]["test"].items() for x in ls}
        allset = set(first)
        for r in ok[50:]:
            allset |= {(f, x) for f, ls in r["cover"]["test"].items() for x in ls}
        k = sum(1 for r in ok if failed(r["tests"][test]))
        lo, hi = wilson(k, len(ok))
        out[test] = {"sessions": len(rs), "valid_with_cover": len(ok), "test_lines_covered": len(allset),
                     "test_lines_first_seen_in_second_half": len(allset - first), "unmutated_failures": k,
                     "failure_wilson_pct": [100 * lo, 100 * hi]}
    return out


def static_own_read(st):
    """What this implementation can read from the source without a call graph."""
    test_src = open(os.path.join(TREES["hyperlink"], "src", "hyperlink", "test", "test_hypothesis.py")).read()
    mod_names = set()
    for node in ast.parse(test_src).body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            mod_names |= {(a.asname or a.name).split(".")[0] for a in node.names}
        if isinstance(node, ast.Try):
            for sub in ast.walk(node):
                if isinstance(sub, (ast.Import, ast.ImportFrom)):
                    mod_names |= {(a.asname or a.name).split(".")[0] for a in sub.names}
    hp_src = open(os.path.join(TREES["hpack"], "src", "hpack", "huffman_table.py")).read()
    span = None
    for node in ast.parse(hp_src).body:
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            tg = node.targets if isinstance(node, ast.Assign) else [node.target]
            if any(isinstance(t, ast.Name) and t.id == "HUFFMAN_TABLE" for t in tg):
                span = (node.lineno, node.end_lineno)
    readers = []
    for dp, _dn, fns in os.walk(os.path.join(TREES["hpack"], "src", "hpack")):
        for fn in fns:
            if fn.endswith(".py"):
                tree = ast.parse(open(os.path.join(dp, fn)).read())
                for node in ast.walk(tree):
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        if any(isinstance(x, ast.Name) and x.id == "HUFFMAN_TABLE" for x in ast.walk(node)):
                            readers.append(f"{fn}:{node.name}")
                    if isinstance(node, ast.Call) and any(isinstance(a, ast.Name) and a.id == "HUFFMAN_TABLE" for a in node.args):
                        readers.append(f"{fn}:call at line {node.lineno}")
    return {"test_module_import_names": sorted(mod_names), "huffman_table_span": span, "huffman_table_readers": sorted(set(readers))}


def pair_table(rows, test):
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


def own_idna(host):
    """idna check in the pinned venv, written here (not scripts/a7_repro_check.py)."""
    code = ("import idna, json, sys\n"
            "h = json.loads(sys.argv[1])\n"
            "out = {'idna': idna.__version__, 'chars': len(h), 'labels': []}\n"
            "for lab in h.split('.'):\n"
            "    e = {'chars': len(lab)}\n"
            "    try:\n"
            "        idna.check_label(lab); e['check_label'] = 'ok'\n"
            "    except Exception as x:\n"
            "        e['check_label'] = type(x).__name__\n"
            "    e['alabel_bytes'] = len(idna.alabel(lab))\n"
            "    out['labels'].append(e)\n"
            "try:\n"
            "    idna.encode(h); out['encode'] = 'ok'\n"
            "except Exception as x:\n"
            "    out['encode'] = [type(x).__name__, str(x), isinstance(x, UnicodeError)]\n"
            "print(json.dumps(out))\n")
    p = subprocess.run([A3_PY, "-B", "-c", code, json.dumps(host)], capture_output=True, text=True,
                       env={"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1", "LANG": "C.UTF-8"})
    return json.loads(p.stdout) if p.returncode == 0 else {"error": p.stderr[-500:]}


def close(a, b, tol):
    return a is not None and b is not None and abs(a - b) <= tol + 1e-9


def check_all(st, seals_ok=True, idna_res=None):
    out = []

    def add(name, ok, detail=None):
        out.append({"check": name, "passed": bool(ok), **({"detail": detail} if detail is not None else {})})

    rows, rec, meta, an, end = st["rows"], st["receipts"], st["meta"], st["an"], st["end"]
    add("all ten seals verify (PROTOCOL.md and AMENDMENT-1 to AMENDMENT-7)", seals_ok)
    seal7 = json.load(open(os.path.join(RES, "freeze-amendment-7.json")))
    add("AMENDMENT-7 seal covers the design, runner, analysis, coverage plugin, static index, repro check and tests",
        all(f in seal7.get("files", {}) for f in A7_SEALED))
    add("pinned versions in run-meta (idna 2.10, Hypothesis 6.123.4, Python 3.12.13); freeze.txt sha256 equals run-meta",
        meta["versions"] == {"idna": "2.10", "hypothesis": "6.123.4", "python": "3.12.13"}
        and meta["freeze_txt_sha256"] == st["sha"]["freeze_txt"])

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
    add("receipt seed, node ids, exit code, timeout, profile and cache-off flag equal the row", not meta_bad, meta_bad[:5])
    pl_bad = [r["name"] for r in rows if rec[r["name"]]["cover_plugin"] != (r["phase"] == "reach")
              or rec[r["name"]]["trace_plugin"] != (r["arm"] == "mutant")]
    add("coverage plugin in reach sessions only; line tracer in mutant arms only", not pl_bad, pl_bad[:5])
    host_bad = [r["name"] for r in rows if r["tests_run"] == [IDN] and r.get("falsifying_hostname") != rec[r["name"]]["host"]]
    add("falsifying host name of every test_hostnames_idn row equals the own parse of its receipt", not host_bad, host_bad[:5])

    # hashes
    hash_bad = []
    for r in rows:
        files = rec[r["name"]]["files"]
        test_file = r["tests_run"][0].split("::")[0]
        extra = {k: v for k, v in files.items() if k != test_file}
        if r["arm"] == "wt":
            ok = not extra
        elif r["phase"] == "control":
            ok = extra == {meta["control"]["file"]: meta["control"]["sha256"]} and r.get("file") == meta["control"]["file"] \
                and (r.get("trace") or {}).get("file_sha256") == meta["control"]["sha256"]
        else:
            hm = meta["hpack_mutants"][str(r["mutation"])]
            ok = extra == {hm["file"]: hm["sha256"]} and r.get("file") == hm["file"] and (r.get("trace") or {}).get("file_sha256") == hm["sha256"]
        if not ok:
            hash_bad.append(r["name"])
    add("wt receipts hash only the test file; mutant receipts and traces hash the mutated file at run-meta's sha256", not hash_bad, hash_bad[:5])
    tf = {}
    for r in rows:
        t = r["tests_run"][0].split("::")[0]
        tf.setdefault(t, set()).add(rec[r["name"]]["files"].get(t))
    add("one test-file sha256 per test file over all sessions", all(len(v) == 1 for v in tf.values()), {k: len(v) for k, v in tf.items()})
    add("control file sha256 equals run-10's planted control", meta["control"]["sha256"] == st["meta10"]["control"]["sha256"]
        and meta["control"]["file"] == st["meta10"]["control"]["file"])

    # design and seeds
    ph = {}
    for r in rows:
        ph[r["phase"]] = ph.get(r["phase"], 0) + 1
    add("phase sizes reach 300, control 20, repro 3, paired 880", ph == {"reach": 300, "control": 20, "repro": 3, "paired": 880}, ph)
    reach_bad = [t for t in REACH_TESTS if [r["pair"] for r in reach_rows(rows, t)] != list(range(1, N_REACH + 1))
                 or any(r["arm"] != "wt" or r["mutation"] is not None or r["project"] != REACH_TESTS[t] for r in reach_rows(rows, t))]
    add("reach: k = 1 to 100 for each of the 3 recording PBTs, alone, unmutated", not reach_bad
        and all(len(r["tests_run"]) == 1 for r in rows if r["phase"] == "reach"), reach_bad)
    lf = late_finds(st["sweep"])
    st["_lf"] = lf
    add("released late finds 46; 21 only by test_hostnames_idn equal AMENDMENT-5's list; run-meta late lists equal the sweep",
        lf["late"] == 46 and lf["only_idn"] == sorted(st["late21"])
        and {t: sorted(v) for t, v in meta["late_by_test"].items()} == lf["by_test"]
        and len(lf["by_test"].get(HP, [])) == 22 and len(lf["by_test"].get(DEC, [])) == 3,
        [lf["late"], len(lf["only_idn"]), {t.split("::")[-1]: len(v) for t, v in lf["by_test"].items()}])
    pids = sorted(meta["late_by_test"][HP])
    want_pairs = {(m, j, a) for m in pids for j in range(1, N_PAIR + 1) for a in ("wt", "mutant")}
    got_pairs = {(r["mutation"], r["pair"], r["arm"]) for r in rows if r["phase"] == "paired"}
    add("paired: 22 hpack ids x 20 pairs x 2 arms, test_ordering_applies_to_encoding alone",
        want_pairs == got_pairs and len(want_pairs) == 880 and all(r["tests_run"] == [HP] for r in rows if r["phase"] == "paired")
        and set(meta["hpack_mutants"]) == {str(m) for m in pids})
    add("control: pairs 1 to 20, mutant arm only, test_hostnames_idn alone, traced line 247",
        sorted(r["pair"] for r in rows if r["phase"] == "control") == list(range(1, N_CONTROL + 1))
        and all(r["arm"] == "mutant" and r["tests_run"] == [IDN] and r.get("line") == 247 and (r.get("trace") or {}).get("line") == 247
                for r in rows if r["phase"] == "control"))
    first = st["run8_first"]["row"]
    add("repro: the lowest-index failed run-8 session is the one in run-meta; 3 reruns with its seed",
        meta["repro"]["run8_session"] == first["name"] and meta["repro"]["seed"] == first["seed"] == st["run8_first"]["receipt"]["seed"]
        and meta["repro"]["index"] == first["index"]
        and sorted(r["pair"] for r in rows if r["phase"] == "repro") == [1, 2, 3]
        and all(r["seed"] == first["seed"] and r["tests_run"] == [IDN] and r["arm"] == "wt" for r in rows if r["phase"] == "repro"),
        [first["name"], first["index"]])
    c10 = {r["pair"]: r for r in st["run10"] if r["phase"] == "control" and r["arm"] == "mutant"}
    seed_bad = []
    for r in rows:
        if r["phase"] == "reach":
            w = seed_of(f"amendment-7:{r['project']}:reach:{r['tests_run'][0].split('::')[-1]}:{r['pair']}")
        elif r["phase"] == "paired":
            w = seed_of(f"amendment-7:hpack:pair:test_ordering_applies_to_encoding:{r['mutation']}:{r['pair']}")
        elif r["phase"] == "control":
            w = seed_of(f"amendment-6:hyperlink:control-pair:{r['pair']}")
            if c10.get(r["pair"], {}).get("seed") != w:
                w = None
        else:
            w = first["seed"]
        if w != r["seed"]:
            seed_bad.append(r["name"])
    add("every seed follows its AMENDMENT-7 rule (control seeds equal run-10's control seeds)", not seed_bad, seed_bad[:5])
    pair_seed_bad = [k for k in {(r["mutation"], r["pair"]) for r in rows if r["phase"] == "paired"}
                     if len({r["seed"] for r in rows if r["phase"] == "paired" and (r["mutation"], r["pair"]) == k}) != 1]
    add("both arms of every pair share one seed", not pair_seed_bad, pair_seed_bad[:5])
    line_bad = [r["name"] for r in rows if r["phase"] == "paired" and r["arm"] == "mutant"
                and not (r.get("line") == (r.get("trace") or {}).get("line") == meta["hpack_mutants"][str(r["mutation"])]["line"])]
    add("every paired mutant traces the changed line recorded in run-meta", not line_bad, line_bad[:5])

    # dynamic classes, coverage, R
    dyn = dynamic_classes(st)
    st["_dyn"] = dyn
    pm = {m["mutation"]: m for m in an["reach"]["per_mutant"]}
    d_bad = [m for m, v in dyn.items() if m not in pm or any(pm[m][k] != v[k] for k in v)]
    add("dynamic class per mutant: file, line, group, sessions, test-time and import-time session counts (exact, 46 ids)",
        not d_bad and len(pm) == 46 == len(dyn), d_bad[:5])
    cov = coverage_summary(rows)
    st["_cov"] = cov
    cv_bad = [t for t in cov if any(an["reach"]["coverage"][t][k] != cov[t][k] for k in cov[t] if k != "failure_wilson_pct")
              or not all(close(x, y, TOL_CI) for x, y in zip(an["reach"]["coverage"][t]["failure_wilson_pct"], cov[t]["failure_wilson_pct"]))]
    add("coverage summary per PBT: sessions, test-time lines, lines first seen in sessions 51 to 100, unmutated failures exact; Wilson within 0.01",
        not cv_bad, {t.split("::")[-1]: [cov[t]["test_lines_covered"], cov[t]["test_lines_first_seen_in_second_half"], cov[t]["unmutated_failures"]] for t in cov})
    static = {m: pm[m]["static"]["static_reachable"] for m in pm}
    R = sum(1 for m in st["late21"] if m in dyn and m in static and dyn[m]["dynamic"] != "test" and not static[m])
    st["_R"] = R
    add("R recomputed from the own dynamic classes and the sealed static flags: 0 of 21",
        an["R_primary"]["value"] == R == 0 and an["R_primary"]["of"] == 21, R)
    groups = {}
    for m, v in dyn.items():
        if m not in static:
            continue
        g = groups.setdefault(v["group"], {"n": 0, "dynamic": {"import": 0, "never": 0, "test": 0}, "static_reachable": 0,
                                           "static_unreachable": 0, "cannot_run_in_test_both": 0, "runs_in_test": [],
                                           "never_dynamic_but_static_reachable": []})
        g["n"] += 1
        g["dynamic"][v["dynamic"]] += 1
        g["static_reachable"] += static[m]
        g["static_unreachable"] += not static[m]
        g["cannot_run_in_test_both"] += v["dynamic"] != "test" and not static[m]
        if v["dynamic"] == "test":
            g["runs_in_test"].append(m)
        elif static[m]:
            g["never_dynamic_but_static_reachable"].append(m)
    for g in groups.values():
        g["runs_in_test"].sort()
        g["never_dynamic_but_static_reachable"].sort()
    st["_groups"] = groups
    add("group tallies exact (idn_21 9 import 12 never; decoded_3 1 test 1 import 1 never; hpack_22 22 import)",
        groups == an["reach"]["groups"] and groups["idn_21"]["dynamic"] == {"import": 9, "never": 12, "test": 0}
        and groups["hpack_22"]["dynamic"] == {"import": 22, "never": 0, "test": 0} and groups["decoded_3"]["runs_in_test"] == [605],
        {g: v["dynamic"] for g, v in groups.items()})
    add("no mutant has a test-time hit in the reach phase without a matching dynamic label",
        all((v["test_sessions"] > 0) == (v["dynamic"] == "test") for v in dyn.values()))

    # own static reading
    sr = st.get("_static_read") or static_own_read(st)
    st["_static_read"] = sr
    roots = set(an["static_summary"][IDN]["roots"])
    add("static: the sealed graph calls none of the 46 unreachable, so no unreachable line needs an own reading (vacuous)",
        not any(not v for v in static.values()), sum(1 for v in static.values() if not v))
    add("static: the test module imports DecodedURL and EncodedURL at module level and the sealed root set contains both",
        {"DecodedURL", "EncodedURL"} <= set(sr["test_module_import_names"]) and {"DecodedURL", "EncodedURL"} <= roots,
        sr["test_module_import_names"])
    span = sr["huffman_table_span"]
    add("static: every hpack mutated line lies inside the module-level HUFFMAN_TABLE assignment, which a function or call of hpack reads",
        span is not None and all(span[0] <= v["line"] <= span[1] and v["file"] == "src/hpack/huffman_table.py"
                                 for v in dyn.values() if v["project"] == "hpack") and bool(sr["huffman_table_readers"]),
        {"span": span, "readers": sr["huffman_table_readers"]})

    # control
    ctl = sorted((r for r in rows if r["phase"] == "control"), key=lambda r: r["pair"])
    cv = [r for r in ctl if valid(r)]
    hits = [r["trace"]["hits_test"] for r in cv if r.get("trace")]
    same = sum(1 for r in cv if c10.get(r["pair"]) and all(c10[r["pair"]]["tests"][IDN][k] == r["tests"][IDN][k]
                                                         for k in ("totalcalls", "validcount", "foundidx")))
    fails = sum(1 for r in cv if failed(r["tests"][IDN]))
    at1 = sum(1 for r in cv if failed(r["tests"][IDN]) and r["tests"][IDN]["foundidx"] == 0)
    T = {"sessions": len(ctl), "valid": len(cv), "hits_test_positive": sum(1 for h in hits if h > 0),
         "hits_test_min": min(hits) if hits else None, "fails": fails, "same_as_run10": same}
    T["passes"] = T["valid"] == N_CONTROL and T["hits_test_positive"] == N_CONTROL
    st["_T"] = dict(T, fails_at_input_1=at1)
    w = an["control"]
    add("control: 20 valid, test-time count above 0 in 20 of 20 (min 2), 20 fail, 20 repeat run-10's mutant arm, passes",
        all(w[k] == T[k] for k in T) and T == {"sessions": 20, "valid": 20, "hits_test_positive": 20, "hits_test_min": 2,
                                                "fails": 20, "same_as_run10": 20, "passes": True} and at1 == 20,
        dict(T, fails_at_input_1=at1))
    rows_ok = all(x == {"pair": r["pair"], "valid": valid(r), "hits_import": r["trace"]["hits_import"], "hits_test": r["trace"]["hits_test"],
                        "fails": failed(r["tests"][IDN]), "same_as_run10_mutant_arm": all(
                            c10[r["pair"]]["tests"][IDN][k] == r["tests"][IDN][k] for k in ("totalcalls", "validcount", "foundidx"))}
                  for x, r in zip(sorted(w["rows"], key=lambda x: x["pair"]), ctl))
    add("control rows per pair exact", rows_ok and len(w["rows"]) == 20)

    # repro
    host = meta["repro"]["hostname"]
    r8 = st["run8_first"]
    rp = sorted((r for r in rows if r["phase"] == "repro"), key=lambda r: r["pair"])
    stat8 = [r8["row"]["test"][k] for k in ("totalcalls", "validcount", "foundidx")]
    reruns = [{"rerun": r["pair"], "valid": valid(r), "stat": [r["tests"][IDN][k] for k in ("totalcalls", "validcount", "foundidx")],
               "same_stat": [r["tests"][IDN][k] for k in ("totalcalls", "validcount", "foundidx")] == stat8,
               "same_hostname": rec[r["name"]]["host"] == host} for r in rp]
    det = len(reruns) == N_REPRO and all(x["valid"] and x["same_stat"] and x["same_hostname"] for x in reruns)
    st["_repro"] = {"deterministic": det, "stat": stat8, "reruns": reruns}
    wr = an["repro"]
    add("repro: run-8 receipt host name equals run-meta's; 3 of 3 reruns valid with (577, 465, 465) and the same host name",
        r8["receipt"]["host"] == host == wr["hostname"] and stat8 == wr["run8_stat"] == [577, 465, 465] and det == wr["deterministic"] is True
        and sorted(wr["reruns"], key=lambda x: x["rerun"]) == reruns and wr["seed"] == r8["row"]["seed"] == 38571920305601, stat8)
    add("repro: escaped host name equals ascii() of the host name", wr["hostname_escaped"] == ascii(host)[1:-1])
    dres = st["direct"]["result"]
    add("repro-direct record equals its receipt stdout and analysis.json", st["direct_receipt"]["rc"] == 0
        and json.loads(st["direct_receipt"]["stdout"]) == dres == wr["direct"])
    if idna_res is not None:
        own = idna_res
        st["_idna"] = own
        dom = sum(x["alabel_bytes"] for x in own.get("labels", [])) + len(own.get("labels", [])) - 1
        st["_idna_domain_bytes"] = dom
        add("own idna check in the pinned venv: 100 characters, 5 labels pass check_label, A-labels 49, 57, 57, 54, 54 bytes, "
            "encode raises IDNAError 'Domain too long' (a UnicodeError); 275 bytes with dots, over the 253 limit",
            own.get("idna") == "2.10" and own.get("chars") == 100 == dres["hostname_chars"]
            and [x["alabel_bytes"] for x in own["labels"]] == [x["alabel_bytes"] for x in dres["labels"]] == [49, 57, 57, 54, 54]
            and all(x["check_label"] == "ok" for x in own["labels"]) and [x["chars"] for x in own["labels"]] == [x["chars"] for x in dres["labels"]]
            and own["encode"] == ["IDNAError", "Domain too long", True] and dres["encode"]["error"] == own["encode"][:2]
            and wr["direct_fails_like_test"] is True and dom == 275, {"own": own, "domain_bytes_with_dots": dom})

    # paired
    P = {m: pair_table([r for r in rows if r["phase"] == "paired" and r["mutation"] == m], HP) for m in pids}
    for m in pids:
        P[m]["line_ran_in_test"] = sum(1 for r in rows if r["phase"] == "paired" and r["mutation"] == m and r["arm"] == "mutant"
                                       and valid(r) and (r.get("trace") or {}).get("hits_test", 0) > 0)
    st["_P"] = P
    wp = an["paired"]
    p_bad = []
    for m in pids:
        w, v = wp["per_id"].get(str(m)), P[m]
        if w is None or (w["valid_pairs"], w["a_both"], w["b_mutant_only"], w["c_wt_only"], w["d_neither"], w["identical"], w["attributable"],
                         w["trace"]["line_ran_in_test"], w["trace"]["sessions"]) != \
                (v["n"], v["a"], v["b"], v["c"], v["d"], v["identical"], v["attributable"], v["line_ran_in_test"], N_PAIR) \
                or v["n"] != N_PAIR or not close(w["excess_pct"], v["excess"], 1e-9) \
                or not all(close(x, y, TOL_CI) for x, y in zip(w["ci95_pct"], v["ci"])):
            p_bad.append(m)
    add("paired: tables, identity counts, traced test-time counts and labels exact; Newcombe bounds within 0.01 points (22 ids)",
        not p_bad and len(wp["per_id"]) == 22, p_bad[:5])
    wt_rows = [r for r in rows if r["phase"] == "paired" and r["arm"] == "wt" and valid(r)]
    wt_fail = sum(1 for r in wt_rows if failed(r["tests"][HP]))
    lo, hi = wilson(wt_fail, len(wt_rows))
    attr = sorted(m for m in pids if P[m]["attributable"])
    st["_wt"] = (wt_fail, len(wt_rows), 100 * lo, 100 * hi)
    add("paired summary: 20 of 22 attributable, 9657 and 10145 not; unmutated arm 0 of 440 (Wilson 0.0 to 0.87); 0 ids with a test-time hit",
        wp["attributable"] == len(attr) == 20 and wp["attributable_ids"] == attr and wp["not_attributable_ids"] == [9657, 10145]
        == sorted(set(pids) - set(attr)) and wp["ids"] == 22 and wp["valid_pairs"] == sum(P[m]["n"] for m in pids) == 440
        and (wp["unmutated_arm"]["failures"], wp["unmutated_arm"]["sessions"]) == (wt_fail, len(wt_rows)) == (0, 440)
        and close(wp["unmutated_arm"]["wilson_pct"][0], 100 * lo, TOL_CI) and close(wp["unmutated_arm"]["wilson_pct"][1], 100 * hi, TOL_CI)
        and wp["line_ran_in_test_ids"] == sum(1 for m in pids if P[m]["line_ran_in_test"]) == 0,
        {"attributable": len(attr), "wt": [wt_fail, len(wt_rows)], "wilson": [round(100 * lo, 2), round(100 * hi, 2)]})
    full = sorted(m for m in pids if P[m]["b"] == N_PAIR)
    add("paired: 10 ids fail 20 of 20 in the mutant arm (excess 100.0); the rest fail 4 to 12 of 20",
        len(full) == 10 and all(4 <= P[m]["b"] + P[m]["a"] <= 12 for m in pids if m not in full), full)

    # failure handling and run-end
    nv = [r["name"] for r in rows if not valid(r)]
    add("failure handling: 0 of 1,203 not valid", an["not_valid"] == len(nv) == 0 and an["sessions"] == len(rows) == 1203
        and an["not_valid_share_pct"] == 0.0)
    rcc = {}
    for r in rows:
        rcc[str(r["rc"])] = rcc.get(str(r["rc"]), 0) + 1
    add("run-end counts equal the rows (sessions, phases, rc counts, errors, timeouts, missing statistics)",
        end["sessions"] == len(rows) and end["rc_counts"] == rcc and end["errors"] == sum("error" in r for r in rows)
        and end["timed_out"] == sum(bool(r["timed_out"]) for r in rows) and end["missing_stats"] == sum(bool(r["missing"]) for r in rows)
        and {p["phase"]: p.get("sessions", p.get("calls")) for p in end["phases"]} == {"reach": 300, "control": 20, "repro": 3,
                                                                                      "repro-direct": 1, "paired": 880}, rcc)
    return out


def corruptions(st, idna_res):
    tests = []
    base = {k: v for k, v in st.items() if not k.startswith("_")}

    def t(kind, desc, fn):
        c = copy.deepcopy(base)
        c["_static_read"] = st["_static_read"]
        fn(c)
        try:
            bad = [x["check"] for x in check_all(c, idna_res=idna_res) if not x["passed"]]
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

    def reach_idn(c, k):
        return row(c, f"reach-test_hostnames_idn-k{k:03d}")

    def reorder_rows(c):
        c["rows"].reverse()
        a = row(c, "paired-mutant-m01683-j01")
        b = row(c, "paired-wt-m01683-j01")
        a["tests"], b["tests"] = b["tests"], a["tests"]

    def swap_cover(c):
        a, b = reach_idn(c, 3), row(c, "reach-test_decoded_urls-k003")
        a["cover"], b["cover"] = b["cover"], a["cover"]

    def swap_receipts(c):
        a, b = "paired-mutant-m09657-j02", "paired-mutant-m01683-j02"
        c["receipts"][a], c["receipts"][b] = c["receipts"][b], c["receipts"][a]

    def swap_hpack_lines(c):
        m = c["meta"]["hpack_mutants"]
        m["9657"]["line"], m["10145"]["line"] = m["10145"]["line"], m["9657"]["line"]

    def cover_test_hit(c):
        r = reach_idn(c, 40)
        f = c["locs"][117]["file"]
        r["cover"]["test"].setdefault(f, []).append(245)

    imp_id = min(m for m, v in st["_dyn"].items() if v["group"] == "idn_21" and v["dynamic"] == "import")

    def cover_import_drop(c):
        f = c["locs"][imp_id]["file"]
        line = c["locs"][imp_id]["line"]
        for r in c["rows"]:
            if r["phase"] == "reach" and r["tests_run"] == [IDN]:
                r["cover"]["import"][f] = [x for x in r["cover"]["import"].get(f, []) if x != line]

    def late_cover_line(c):
        r = reach_idn(c, 90)
        r["cover"]["test"].setdefault("src/hyperlink/_url.py", []).append(99999)

    def hide_wt_fail(c):
        name = "reach-test_hostnames_idn-k005"
        row(c, name)["tests"][IDN]["foundidx"] = None
        c["receipts"][name]["stats"][IDN]["foundidx"] = None

    def plant_wt_fail(c):
        name = "paired-wt-m09657-j03"
        row(c, name)["tests"][HP]["foundidx"] = 40
        c["receipts"][name]["stats"][HP]["foundidx"] = 40

    def mutant_fail_9657(c):
        for j in range(1, 21):
            name = f"paired-mutant-m09657-j{j:02d}"
            r = row(c, name)
            if r["tests"][HP]["foundidx"] is None:
                r["tests"][HP]["foundidx"] = 50
                c["receipts"][name]["stats"][HP]["foundidx"] = 50
                return

    def control_zero_hits(c):
        row(c, "control-trace-j07")["trace"]["hits_test"] = 0

    def repro_stat(c):
        name = "repro-session-2"
        row(c, name)["tests"][IDN]["validcount"] += 1
        c["receipts"][name]["stats"][IDN]["validcount"] += 1

    def repro_host(c):
        c["receipts"]["repro-session-3"]["host"] = "a.b"

    def paired_trace_hit(c):
        row(c, "paired-mutant-m02231-j04")["trace"]["hits_test"] = 1

    def drop_reach(c):
        name = "reach-test_hostnames_idn-k100"
        c["rows"] = [r for r in c["rows"] if r["name"] != name]
        c["receipts"].pop(name)

    def dup_pair(c):
        r = copy.deepcopy(row(c, "paired-wt-m01683-j05"))
        r["name"] += "-dup"
        c["rows"].append(r)
        c["receipts"][r["name"]] = c["receipts"]["paired-wt-m01683-j05"]

    def drop_control(c):
        c["rows"] = [r for r in c["rows"] if r["name"] != "control-trace-j20"]
        c["receipts"].pop("control-trace-j20")

    def late21_edit(c):
        c["late21"] = [x for x in c["late21"] if x != 1083] + [307]

    def move_late(c):
        c["meta"]["late_by_test"][HP] = c["meta"]["late_by_test"][HP][:-1]
        c["meta"]["late_by_test"][DEC] = c["meta"]["late_by_test"][DEC] + [10145]

    def run8_reorder(c):
        for r in c["run8"]:
            if r["name"] == "idn-baseline-0002":
                r["index"] = 9999
        st2 = min((r for r in c["run8"] if r.get("test") and r["test"].get("foundidx") is not None), key=lambda r: r["index"])
        c["run8_first"] = {"row": st2, "receipt": load_receipt(st2["receipt"])}

    def static_flip(c):
        for m in c["an"]["reach"]["per_mutant"]:
            if m["mutation"] == 18:
                m["static"]["static_reachable"] = False

    def seed_change(c):
        name = "reach-test_decoded_urls-k010"
        row(c, name)["seed"] += 1
        c["receipts"][name]["seed"] += 1

    def wrong_mutant_hash(c):
        c["receipts"]["paired-mutant-m03265-j07"]["files"]["src/hpack/huffman_table.py"] = "0" * 64

    def wt_extra_file(c):
        c["receipts"]["paired-wt-m03265-j07"]["files"]["src/hpack/huffman_table.py"] = c["meta"]["hpack_mutants"]["3265"]["sha256"]

    def control_sha(c):
        c["meta"]["control"]["sha256"] = "f" * 64

    def pair_seed_split(c):
        name = "paired-wt-m04238-j11"
        row(c, name)["seed"] += 7
        c["receipts"][name]["seed"] += 7

    spec = [
        ("reorder", "rows reversed and the statistics of the two arms of pair 1 of id 1683 swapped", reorder_rows),
        ("reorder", "coverage records of two reach sessions of different PBTs swapped (k = 3)", swap_cover),
        ("reorder", "two paired mutant receipts swapped between rows (ids 9657 and 1683, pair 2)", swap_receipts),
        ("reorder", "run-8 indices reordered so a different session becomes the lowest-index failure", run8_reorder),
        ("reorder", "the changed lines of hpack ids 9657 and 10145 swapped in run-meta", swap_hpack_lines),
        ("score change", "id 117's line 245 added to the test-time coverage of one reach session", cover_test_hit),
        ("score change", f"id {imp_id}'s line (an import-time id) removed from the import-time coverage of every test_hostnames_idn reach session", cover_import_drop),
        ("score change", "a new test-time line planted in reach session 90 (saturation count)", late_cover_line),
        ("score change", "one unmutated test_hostnames_idn failure hidden in row and receipt", hide_wt_fail),
        ("score change", "an unmutated paired-arm failure planted for id 9657 in row and receipt", plant_wt_fail),
        ("score change", "one more mutant-arm failure planted for id 9657 in row and receipt", mutant_fail_9657),
        ("score change", "control pair 7 test-time count set to 0", control_zero_hits),
        ("score change", "a repro rerun validcount changed in row and receipt", repro_stat),
        ("score change", "a paired mutant trace given 1 test-time hit (id 2231)", paired_trace_hit),
        ("score change", "Newcombe interval of id 2052 moved", set_(["an", "paired", "per_id", "2052", "ci95_pct"], [15.0, 65.79])),
        ("membership change", "reach session k = 100 of test_hostnames_idn dropped", drop_reach),
        ("membership change", "a paired wt session duplicated", dup_pair),
        ("membership change", "control pair 20 dropped", drop_control),
        ("membership change", "AMENDMENT-5 late list edited (1083 replaced by 307)", late21_edit),
        ("membership change", "a late find moved from hpack's PBT to test_decoded_urls in run-meta", move_late),
        ("label flip", "R changed to 21", set_(["an", "R_primary", "value"], 21)),
        ("label flip", "control pass label flipped to false", set_(["an", "control", "passes"], False)),
        ("label flip", "id 9657 labelled attributable", set_(["an", "paired", "per_id", "9657", "attributable"], True)),
        ("label flip", "repro deterministic flipped to false", set_(["an", "repro", "deterministic"], False)),
        ("label flip", "id 18 dynamic class relabelled test", set_(["an", "reach", "per_mutant", 0, "dynamic"], "test")),
        ("label flip", "id 18 static flag flipped to unreachable", static_flip),
        ("hash", "one reach seed changed in row and receipt", seed_change),
        ("hash", "a paired mutant receipt hashes a different mutated file", wrong_mutant_hash),
        ("hash", "a paired wt receipt also hashes the mutated file", wt_extra_file),
        ("hash", "run-meta control sha256 edited", control_sha),
        ("hash", "the wt arm of one pair given a different seed in row and receipt", pair_seed_split),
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
    idna_res = own_idna(st["meta"]["repro"]["hostname"])
    checks = check_all(st, seals_ok=not any(seal_problems.values()), idna_res=idna_res)
    corr = corruptions(st, idna_res)
    passed = all(c["passed"] for c in checks) and all(c["rejected"] for c in corr)
    dyn, groups, cov, P, T = st["_dyn"], st["_groups"], st["_cov"], st["_P"], st["_T"]
    wt = st["_wt"]
    rec = {
        "validator": "validate/validate_amendment7.py",
        "label": "second implementation", "amendment": "AMENDMENT-7.md", "validated": "results/run-11 (1,203 sessions and 1 direct call)",
        "started": started, "seconds": round(time.time() - t0, 1),
        "command": "environment/.venv/bin/python -B validate/validate_amendment7.py --out " + os.path.relpath(args.out, PKG),
        "imports": "the standard library and toolkit prt.integrity (hashing); nothing from src/ or scripts/; the idna check is "
                   "an inline script run in environment/a3/.venv (idna 2.10)",
        "inputs": {**st["sha"], "receipts parsed": len(st["receipts"]) + 2},
        "tolerances": {"counts, classes, pair tables, trace counts, labels, ids, hashes, seeds, host names": "exact",
                       "Wilson and Newcombe paired bounds": f"{TOL_CI} points"},
        "recomputed": {
            "primary_endpoint": {"R": st["_R"], "of": 21,
                                 "reading": "missed: the dynamic half holds for all 21 (no test-time run in 100 unmutated sessions), "
                                            "the sealed static half calls all 21 reachable"},
            "groups": groups,
            "coverage": {t.split("::")[-1]: {k: (round(v, 2) if isinstance(v, float) else v) for k, v in c.items()
                                             if k != "failure_wilson_pct"} | {"failure_wilson_pct": [round(x, 2) for x in c["failure_wilson_pct"]]}
                         for t, c in cov.items()},
            "dynamic_per_id": {str(m): [v["dynamic"], v["test_sessions"], v["import_sessions"]] for m, v in sorted(dyn.items())},
            "static_own_read": st["_static_read"],
            "control": T,
            "repro": {**st["_repro"], "own_idna": st.get("_idna"), "domain_bytes_with_dots": st.get("_idna_domain_bytes")},
            "paired": {str(m): {"abcd": [v["a"], v["b"], v["c"], v["d"]], "identical": v["identical"], "excess_pp": v["excess"],
                                "ci95": [round(x, 2) for x in v["ci"]], "attributable": v["attributable"],
                                "line_ran_in_test": v["line_ran_in_test"]} for m, v in P.items()},
            "paired_summary": {"attributable": sum(v["attributable"] for v in P.values()), "of": 22,
                               "unmutated_arm": [wt[0], wt[1]], "unmutated_wilson_pct": [round(wt[2], 2), round(wt[3], 2)]},
        },
        "seal_problems": {k: v for k, v in seal_problems.items() if v},
        "checks": [{"name": c["check"], "ok": c["passed"], **({"detail": c["detail"]} if "detail" in c else {})} for c in checks],
        "checks_passed": sum(c["passed"] for c in checks), "checks_total": len(checks),
        "corruption_tests": [{"name": c["corruption"], "kind": c["kind"], "rejected": c["rejected"], "caught_by": c["caught_by"]} for c in corr],
        "corruptions_rejected": sum(c["rejected"] for c in corr), "corruptions_total": len(corr),
        "not_independently_checked": [
            "The static name graph itself (109 of 133 hyperlink functions reached, 39 of 83 hpack) is not rebuilt. AMENDMENT-7 "
            "scopes the own static check to mutants the graph calls unreachable; it calls none, so that check is vacuous. What "
            "this implementation reads itself: the test module's module-level imports (DecodedURL and EncodedURL among them, both "
            "in the sealed root set) and the hpack lines inside the module-level HUFFMAN_TABLE assignment with the functions that "
            "read it.",
            "The import-time versus test-time split is the coverage plugin's (lines after the first test call); this "
            "implementation re-reads the recorded split, it does not re-trace.",
            "The hpack changed lines are taken from run-meta (difflib in the runner); this implementation checks that every "
            "paired trace counts that line and that every line lies in HUFFMAN_TABLE, not the difflib step itself.",
        ],
        "notes": [
            "A dynamic class is test if the mutated line is in the test-time coverage of at least one valid reach session of the "
            "recording PBT, else import if it is in the import-time coverage of one, else never. Saturation counts test-time "
            "(file, line) pairs first seen in reach sessions k = 51 to 100.",
            "Row corruptions keep the original file hashes, as if an editor had also rewritten the analysis inputs; they must be "
            "caught by the receipts, the design checks or the recomputation. Coverage and trace records exist only in "
            "sessions.jsonl; the receipts carry the plugin flags, the seed, the host name and the hashed mutant file.",
        ],
        "passed": passed,
    }
    with integrity.open_new(args.out) as f:
        json.dump(rec, f, indent=1)
        f.write("\n")
    print(json.dumps({"passed": passed, "checks": f"{rec['checks_passed']}/{rec['checks_total']}",
                      "corruptions": f"{rec['corruptions_rejected']}/{rec['corruptions_total']}", "seconds": rec["seconds"],
                      "failed": [{"c": c["check"], "d": c.get("detail")} for c in checks if not c["passed"]],
                      "not_rejected": [c["corruption"] for c in corr if not c["rejected"]]}, indent=1, default=str))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
