"""Clean rerun for AMENDMENT-8 ("Rerun tolerance") and AMENDMENT-9, one record (results/amendment-8-rerun.json).

1. Sessions, in a fresh venv built from environment/a3/freeze.txt with uv's cache off:
   - 30 default sessions drawn with random.Random(8).sample over the sorted names of the valid run-12 default
     sessions; each gets a fresh copy of the hyperlink tree, A8_ARM=default and the row's --hypothesis-seed.
   - 2 whole chains drawn with the same stream right after the sample: one shareddb chain (rng.randint(1, 10)) and
     one shareddb_reuse chain (rng.randint(1, 10)). A chain runs the 75 ids of run-meta's mutations_in_order in one
     fresh hyperlink copy with one fresh, empty directory database; each mutant is written with
     validate/a3_mutant_driver.py from results/amendment-5-mutant-locations.json (file, local) and its sha256 is
     compared with run-meta; the file is restored from the cache tree after the session. A8_SEED is the row's seed.
   Compared exactly: exit code, totalcalls, validcount and foundidx (or the absence of statistics), the causes, and
   for chains the number of database files before each session. Times and absolute paths are not compared.
2. Analysis: the sealed scripts/analyze_amendment8.py and scripts/analyze_amendment9.py, run with a fresh venv built
   from environment/uv.lock (uv sync --frozen --no-cache) on byte-equal copies of run-12's sessions.jsonl and
   run-meta.json in results/run-12-analysis-rerun/, compared with results/run-12/analysis.json and
   results/run-12-a9/analysis.json: every value exactly.

Usage: cd toolkit && PRT_HEAVY_GB=3 python3 -m prt heavy -- python3 <pkg>/validate/rerun_clean_a8.py
"""
import gzip
import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.path.abspath(os.path.join(PKG, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "toolkit"))
from prt import integrity  # noqa: E402

CACHE = os.path.join(ROOT, "cache", "src")
TREE = os.path.join(CACHE, "python-hyper__hyperlink@ec7d1726")
FORK = ("saviravi__hypothesis", "67bd0b83fb79dfd3bbf0a7958d8d966deced819c")
RUN = os.path.join(PKG, "results", "run-12")
A3_VENV = os.path.join(PKG, "environment", "a3", ".venv-rerun-a8")
AN_VENV = os.path.join(PKG, "environment", ".venv-rerun-a8")
WORK = os.path.join(PKG, "private", "scratch", "a8-rerun")
RECEIPTS = os.path.join(PKG, "results", "receipts", "a8-rerun")
AN_RUN = "run-12-analysis-rerun"
AN_DIR = os.path.join(PKG, "results", AN_RUN)
AN9_DIR = os.path.join(PKG, "results", AN_RUN + "-a9")
REC = os.path.join(PKG, "results", "amendment-8-rerun.json")
N_DEFAULT, DRAW_SEED, WORKERS = 30, 8, 6
IDN = "src/hyperlink/test/test_hypothesis.py::TestHypothesisStrategies::test_hostnames_idn"
TEST_FILE = IDN.split("::")[0]
SKIP = shutil.ignore_patterns("__pycache__", ".hypothesis", ".pytest_cache", ".mutmut-cache", "*.pyc")
BLOCK = re.compile(r"^\|{8}$")
CAUSES = ("Domain too long", "FailedHealthCheck", "DeadlineExceeded", "Flaky")


def sh(cmd, env=None, cwd=None):
    p = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=cwd)
    return {"cmd": " ".join(cmd), "rc": p.returncode, "stdout_tail": p.stdout[-1500:], "stderr_tail": p.stderr[-1500:]}


def clean_env():
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "UV_")) and k != "VIRTUAL_ENV"}
    env.update(UV_NO_CACHE="1", PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1")
    return env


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
    v = out.get(IDN)
    if not v or "bbbtotalex" not in v:
        return None
    return [v.get("bbbtotalex"), v.get("bbbtotalvalid"), v.get("bbbfirstbug")]


def stat3(t):
    return None if t is None else [t["totalcalls"], t["validcount"], t["foundidx"]]


def session_env(copy, extra):
    env = {"PATH": "/usr/bin:/bin", "HOME": copy, "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8",
           "PYTHONPATH": os.pathsep.join([os.path.join(copy, "src"), os.path.join(PKG, "scripts")]),
           "PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0", "PYTHONNOUSERSITE": "1"}
    env.update(extra)
    return env


def command(py, seed=None):
    cmd = [py, "-B", "-m", "pytest", "-p", "a8_profile", "-p", "no:cacheprovider", "-q", "-o", "addopts=",
           "--hypothesis-show-statistics"]
    if seed is not None:
        cmd.append(f"--hypothesis-seed={seed}")
    return cmd + [IDN]


def outcome(r):
    return {"rc": r["returncode"], "stats": parse_stats(r["stdout"]), "causes": [c for c in CAUSES if c in r["stdout"]],
            "timed_out": r["timed_out"]}


def rerun_default(row, py):
    copy = os.path.join(WORK, row["name"], "hyperlink")
    shutil.copytree(TREE, copy, ignore=SKIP)
    r = integrity.run_with_receipt(command(py, row["seed"]), os.path.join(RECEIPTS, row["name"] + ".json.gz"), cwd=copy,
                                   timeout=600, env=session_env(copy, {"A8_ARM": "default"}),
                                   inputs=(os.path.join(copy, TEST_FILE),))
    got = outcome(r)
    want = {"rc": row["rc"], "stats": stat3(row["test"]), "causes": row["causes"]}
    shutil.rmtree(os.path.join(WORK, row["name"]), ignore_errors=True)
    return {"name": row["name"], "seed": row["seed"], "rc": got["rc"], "stats": got["stats"], "causes": got["causes"],
            "timed_out": got["timed_out"], "seconds": r["seconds"],
            "matched": not got["timed_out"] and all(got[k] == want[k] for k in want)}


def rerun_chain(arm, chain, rows, py, locs, meta):
    base = os.path.join(WORK, f"{arm}-c{chain:02d}")
    copy = os.path.join(base, "hyperlink")
    db = os.path.join(base, "examples")
    shutil.copytree(TREE, copy, ignore=SKIP)
    out = []
    for row in sorted(rows, key=lambda r: r["position"]):
        m = locs[row["mutation"]]
        drv = subprocess.run([py, "-B", os.path.join(PKG, "validate", "a3_mutant_driver.py"), copy, m["file"], str(m["local"])],
                             capture_output=True, text=True, env={"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"})
        target = os.path.join(copy, m["file"])
        sha = integrity.sha256_file(target)
        db_before = sum(len(fs) for _, _, fs in os.walk(db)) if os.path.exists(db) else 0
        r = integrity.run_with_receipt(command(py), os.path.join(RECEIPTS, row["name"] + ".json.gz"), cwd=copy, timeout=600,
                                       env=session_env(copy, {"A8_ARM": arm, "A8_DB": db, "A8_SEED": str(row["seed"])}),
                                       inputs=(os.path.join(copy, TEST_FILE), target))
        shutil.copyfile(os.path.join(TREE, m["file"]), target)
        got = outcome(r)
        want = {"rc": row["rc"], "stats": stat3(row["test"]), "causes": row["causes"]}
        out.append({"name": row["name"], "position": row["position"], "mutation": row["mutation"], "rc": got["rc"],
                    "stats": got["stats"], "causes": got["causes"], "db_entries_before": db_before,
                    "mutant_written": drv.returncode == 0,
                    "mutant_sha256_matches_run_meta": sha == meta["mutant_source_sha256"][str(row["mutation"])],
                    "seconds": r["seconds"],
                    "matched": (not got["timed_out"] and all(got[k] == want[k] for k in want)
                                and db_before == row["db_entries_before"])})
    shutil.rmtree(base, ignore_errors=True)
    return out


def compare(a, b, path, diffs, n):
    if isinstance(a, dict) and isinstance(b, dict):
        if set(a) != set(b):
            diffs.append({"path": path, "kind": "keys", "a_only": sorted(set(a) - set(b)), "b_only": sorted(set(b) - set(a))})
        for k in sorted(set(a) & set(b)):
            compare(a[k], b[k], f"{path}.{k}", diffs, n)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            diffs.append({"path": path, "kind": "length", "a": len(a), "b": len(b)})
        for i, (x, y) in enumerate(zip(a, b)):
            compare(x, y, f"{path}[{i}]", diffs, n)
    else:
        n[0] += 1
        if a != b or type(a) is not type(b):
            diffs.append({"path": path, "kind": "value", "run12": a, "rerun": b})


def valid(r):
    return "error" not in r and not r.get("timed_out") and r.get("rc") in (0, 1)


def run_analysis(script, run_arg, env, inputs, receipt):
    cmd = [os.path.join(AN_VENV, "bin", "python"), "-B", os.path.join(PKG, "scripts", script), run_arg]
    r = integrity.run_with_receipt(cmd, os.path.join(RECEIPTS, receipt), cwd=PKG, timeout=3600, env=env, inputs=inputs)
    return cmd, r


def main():
    for p in (REC, AN_DIR, AN9_DIR, RECEIPTS, WORK, A3_VENV, AN_VENV):
        if os.path.exists(p):
            sys.exit(f"refusing to overwrite {p}")
    t0 = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    env = clean_env()
    steps = []
    head = subprocess.run(["git", "-C", os.path.join(CACHE, FORK[0]), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    steps.append({"cmd": f"git -C cache/src/{FORK[0]} rev-parse HEAD", "rc": 0 if head == FORK[1] else 1, "head": head})
    freeze = os.path.join(PKG, "environment", "a3", "freeze.txt")
    steps.append(sh(["uv", "venv", "--no-cache", "--python", "3.12", A3_VENV], env=env))
    steps.append(sh(["uv", "pip", "install", "--no-cache", "--no-deps", "--python", os.path.join(A3_VENV, "bin", "python"),
                     "-r", freeze], env=env))
    full = subprocess.run(["uv", "pip", "freeze", "--python", os.path.join(A3_VENV, "bin", "python")], capture_output=True,
                          text=True, env=env).stdout
    freeze_match = sorted(full.split()) == sorted(open(freeze).read().split())
    vers = subprocess.run([os.path.join(A3_VENV, "bin", "python"), "-c",
                           "import idna, hypothesis, platform; print(idna.__version__, hypothesis.__version__, platform.python_version())"],
                          capture_output=True, text=True, env=env).stdout.split()
    steps.append(sh(["uv", "sync", "--frozen", "--no-cache", "--python", "3.12"], env=dict(env, UV_PROJECT_ENVIRONMENT=AN_VENV),
                    cwd=os.path.join(PKG, "environment")))
    meta = json.load(open(os.path.join(RUN, "run-meta.json")))
    pinned = vers == [meta["versions"]["idna"], meta["versions"]["hypothesis"], meta["versions"]["python"]]
    build_ok = all(s["rc"] == 0 for s in steps) and pinned and freeze_match

    with open(os.path.join(RUN, "sessions.jsonl")) as f:
        rows = [json.loads(x) for x in f if x.strip()]
    by = {r["name"]: r for r in rows}
    names = sorted(r["name"] for r in rows if r["arm"] == "default" and valid(r))
    rng = random.Random(DRAW_SEED)
    drawn = rng.sample(names, N_DEFAULT)
    c_shared, c_reuse = rng.randint(1, 10), rng.randint(1, 10)
    locs = {m["mutation"]: m for m in json.load(open(os.path.join(PKG, "results", "amendment-5-mutant-locations.json")))["mutants"]}
    os.makedirs(RECEIPTS)
    os.makedirs(WORK)
    py = os.path.join(A3_VENV, "bin", "python")
    defaults, chains = [], {}
    if build_ok:
        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            fut_c = {arm: pool.submit(rerun_chain, arm, c, [r for r in rows if r["arm"] == arm and r["chain"] == c], py, locs, meta)
                     for arm, c in (("shareddb", c_shared), ("shareddb_reuse", c_reuse))}
            defaults = list(pool.map(lambda n: rerun_default(by[n], py), drawn))
            chains = {arm: f.result() for arm, f in fut_c.items()}
    d_ok = build_ok and len(defaults) == N_DEFAULT and all(s["matched"] for s in defaults)
    c_ok = build_ok and all(len(v) == 75 and all(s["matched"] and s["mutant_written"] and s["mutant_sha256_matches_run_meta"]
                                                  for s in v) for v in chains.values()) and len(chains) == 2

    os.makedirs(AN_DIR)
    copied = {}
    for fn in ("sessions.jsonl", "run-meta.json"):
        shutil.copyfile(os.path.join(RUN, fn), os.path.join(AN_DIR, fn))
        copied[fn] = integrity.sha256_file(os.path.join(AN_DIR, fn)) == integrity.sha256_file(os.path.join(RUN, fn))
    an_env = {k: v for k, v in env.items() if k != "UV_PROJECT_ENVIRONMENT"}
    run8 = os.path.join(PKG, "results", "run-8", "sessions.jsonl")
    ins = (os.path.join(AN_DIR, "sessions.jsonl"), os.path.join(AN_DIR, "run-meta.json"), run8)
    cmd8, r8 = run_analysis("analyze_amendment8.py", AN_RUN, an_env, ins, "analysis-a8.json.gz")
    cmd9, r9 = run_analysis("analyze_amendment9.py", AN_RUN, an_env, ins, "analysis-a9.json.gz")
    diffs, n = [], [0]
    for r, orig, new, tag in ((r8, os.path.join(RUN, "analysis.json"), os.path.join(AN_DIR, "analysis.json"), "a8"),
                              (r9, os.path.join(PKG, "results", "run-12-a9", "analysis.json"), os.path.join(AN9_DIR, "analysis.json"), "a9")):
        if r["returncode"] == 0:
            compare(json.load(open(orig)), json.load(open(new)), f"{tag}:analysis.json", diffs, n)
        else:
            diffs.append({"path": f"({tag} analysis)", "kind": "exit", "rc": r["returncode"], "stderr_tail": r["stderr"][-1500:]})
    a_ok = r8["returncode"] == 0 and r9["returncode"] == 0 and not diffs and all(copied.values())
    shutil.rmtree(WORK, ignore_errors=True)

    sess_diffs = [{"session": s["name"], "rerun": {k: s[k] for k in ("rc", "stats", "causes")},
                   "run12": {"rc": by[s["name"]]["rc"], "stats": stat3(by[s["name"]]["test"]), "causes": by[s["name"]]["causes"]}}
                  for s in defaults + [x for v in chains.values() for x in v] if not s["matched"]]
    rec = {
        "label": "clean rerun", "amendment": "AMENDMENT-8.md and AMENDMENT-9.md", "compared_against": "results/run-12",
        "environment": ("fresh venvs, uv cache off (UV_NO_CACHE=1, --no-cache): environment/a3/.venv-rerun-a8 from "
                        "environment/a3/freeze.txt (uv pip install --no-deps), environment/.venv-rerun-a8 from environment/uv.lock "
                        "(uv sync --frozen); python -B, PYTHONDONTWRITEBYTECODE=1, PYTHONNOUSERSITE=1; pytest cache provider off; "
                        "a fresh hyperlink copy per default session and per chain; a fresh empty example database per chain"),
        "versions_in_fresh_venv": vers, "pinned_versions_match": pinned,
        "started": t0, "finished": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "commands": [s["cmd"] for s in steps] + [
            "cd toolkit && PRT_HEAVY_GB=3 python3 -m prt heavy -- python3 validate/rerun_clean_a8.py",
            "chain mutant: <fresh a3 venv>/bin/python -B validate/a3_mutant_driver.py <copy> <file> <local>",
            "default session: A8_ARM=default <fresh a3 venv>/bin/python -B -m pytest -p a8_profile -p no:cacheprovider -q -o addopts= "
            "--hypothesis-show-statistics --hypothesis-seed=<row seed> " + IDN,
            "chain session: A8_ARM=<arm> A8_DB=<chain database> A8_SEED=<row seed> <same command without --hypothesis-seed>",
            " ".join(cmd8), " ".join(cmd9)],
        "build": {"ok": build_ok, "fresh_freeze_equals_freeze_txt": freeze_match, "steps": steps},
        "sessions": {"drawn_with": (f"rng = random.Random({DRAW_SEED}); rng.sample(sorted names of the valid run-12 default sessions, "
                                    f"{N_DEFAULT}); then shareddb chain rng.randint(1, 10) and shareddb_reuse chain rng.randint(1, 10)"),
                     "population": len(names), "drawn_default": drawn, "drawn_chains": {"shareddb": c_shared, "shareddb_reuse": c_reuse},
                     "workers": WORKERS,
                     "default": {"n": len(defaults), "matched_count": sum(s["matched"] for s in defaults),
                                 "failures": sum(s["rc"] == 1 for s in defaults), "matched": d_ok, "results": defaults},
                     "chains": {arm: {"chain": c, "n": len(chains.get(arm, [])),
                                      "matched_count": sum(s["matched"] for s in chains.get(arm, [])),
                                      "kills": sum(s["rc"] == 1 for s in chains.get(arm, [])),
                                      "kills_without_statistics": sum(s["rc"] == 1 and s["stats"] is None for s in chains.get(arm, [])),
                                      "mutants_sha256_matched": sum(s["mutant_sha256_matches_run_meta"] for s in chains.get(arm, [])),
                                      "results": chains.get(arm, [])}
                                for arm, c in (("shareddb", c_shared), ("shareddb_reuse", c_reuse))},
                     "matched": d_ok and c_ok},
        "analysis": {"exit_codes": [r8["returncode"], r9["returncode"]], "out": [os.path.relpath(os.path.join(AN_DIR, "analysis.json"), PKG),
                                                                                os.path.relpath(os.path.join(AN9_DIR, "analysis.json"), PKG)],
                     "inputs_copied_byte_equal": copied, "values_compared": n[0], "matched": a_ok},
        "compared": ["sessions: exit code, totalcalls, validcount, foundidx (or no statistics block), causes, for 30 drawn default "
                     "sessions and every session of 2 drawn chains; for chains also the database file count before each session "
                     "and the written mutant's sha256 against run-meta",
                     "analysis: every value of results/run-12/analysis.json and results/run-12-a9/analysis.json"],
        "excluded_fields": ["per-test time and session seconds (times are not compared)", "absolute paths (a fresh copy per session or chain)"],
        "tolerances": {"sessions": "exact", "analysis": "exact"},
        "matched": d_ok and c_ok and a_ok,
        "differences": sess_diffs + diffs,
    }
    with integrity.open_new(REC) as f:
        json.dump(rec, f, indent=1)
        f.write("\n")
    print(json.dumps({"matched": rec["matched"], "default_matched": d_ok, "chains_matched": c_ok, "analysis_matched": a_ok,
                      "freeze_match": freeze_match, "pinned": pinned, "chains": {"shareddb": c_shared, "shareddb_reuse": c_reuse},
                      "values_compared": n[0]}))
    return 0 if rec["matched"] else 1


if __name__ == "__main__":
    sys.exit(main())
