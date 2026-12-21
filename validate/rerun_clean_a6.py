"""Clean rerun for AMENDMENT-6 ("Rerun tolerance"), two parts, one record (results/amendment-6-rerun.json).

1. Sessions: 30 sessions drawn with random.Random(6).sample over the names of the valid run-10 sessions in sorted
   order, re-executed in a fresh venv built from environment/a3/freeze.txt with uv's cache off. Every session gets
   its own fresh copy of its project tree. A mutant arm writes its mutant with validate/a3_mutant_driver.py (file and
   local index from results/amendment-5-mutant-locations.json); the planted control is written from run-meta's
   before and after lines; the written file's sha256 must equal run-meta. Traced sessions load scripts/a6_trace.py
   on the mutated line from the same locations file. The seed is the row's seed, which the second implementation
   (validate/validate_amendment6.py) checked against the AMENDMENT-6 rules. totalcalls, validcount and foundidx of
   every PBT, and for traced sessions hits_import, hits_test, tests_called, file_sha256 and modules_from_path, must
   match run-10 exactly; times and the traced file's absolute path are not compared.
2. Analysis: the sealed scripts/analyze_amendment6.py, run with a fresh venv built from environment/uv.lock
   (uv sync --frozen --no-cache) on a byte-equal copy of run-10's inputs in results/run-10-analysis-rerun/,
   compared with results/run-10/analysis.json: every value exactly.

Usage: python3 validate/rerun_clean_a6.py   (run through prt heavy: it builds two environments)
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
TREES = {"hyperlink": os.path.join(CACHE, "python-hyper__hyperlink@ec7d1726"),
         "hpack": os.path.join(CACHE, "python-hyper__hpack@02afcab2")}
FORKS = {"saviravi__hypothesis": "67bd0b83fb79dfd3bbf0a7958d8d966deced819c"}
RUN = os.path.join(PKG, "results", "run-10")
A3_VENV = os.path.join(PKG, "environment", "a3", ".venv-rerun-a6")
AN_VENV = os.path.join(PKG, "environment", ".venv-rerun-a6")
WORK = os.path.join(PKG, "private", "scratch", "a6-rerun")
RECEIPTS = os.path.join(PKG, "results", "receipts", "a6-rerun")
AN_RUN = "run-10-analysis-rerun"
AN_DIR = os.path.join(PKG, "results", AN_RUN)
REC = os.path.join(PKG, "results", "amendment-6-rerun.json")
N_SESSIONS, DRAW_SEED, WORKERS = 30, 6, 6
SKIP = shutil.ignore_patterns("__pycache__", ".hypothesis", ".pytest_cache", ".mutmut-cache", "*.pyc")
BLOCK = re.compile(r"^\|{8}$")
KEYS = ("totalcalls", "validcount", "foundidx")
TRACE_KEYS = ("line", "hits_import", "hits_test", "tests_called", "file_sha256", "modules_from_path")


def sh(cmd, env=None, cwd=None):
    p = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=cwd)
    return {"cmd": cmd if isinstance(cmd, str) else " ".join(cmd), "rc": p.returncode,
            "stdout_tail": p.stdout[-1500:], "stderr_tail": p.stderr[-1500:]}


def clean_env():
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "UV_")) and k != "VIRTUAL_ENV"}
    env.update(UV_NO_CACHE="1", PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1")
    return env


def parse_blocks(stdout):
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


def rerun_session(row, py, locs, meta):
    name = row["name"]
    copy = os.path.join(WORK, name, row["project"])
    shutil.copytree(TREES[row["project"]], copy, ignore=SKIP)
    test_file = row["tests_run"][0].split("::")[0]
    with open(os.path.join(copy, test_file), "rb") as f:
        test_sha = hashlib.sha256(f.read()).hexdigest()
    with gzip.open(os.path.join(PKG, row["receipt"])) as f:
        orig = json.load(f)
    orig_test_sha = next((v for k, v in orig["input_sha256"].items() if k.endswith("/" + test_file)), None)
    inputs = [os.path.join(copy, test_file)]
    mut, want_sha, target = None, None, None
    if row["arm"] == "mutant":
        if row["phase"] == "control":
            c = meta["control"]
            target = os.path.join(copy, c["file"])
            src = open(target).read()
            before, after = "        " + c["before"] + "\n", "        " + c["after"] + "\n"
            mut = {"applied": src.count(before)}
            with open(target, "w") as f:
                f.write(src.replace(before, after))
            want_sha = c["sha256"]
        else:
            loc = locs[row["mutation"]]
            drv = subprocess.run([py, "-B", os.path.join(PKG, "validate", "a3_mutant_driver.py"), copy, loc["file"], str(loc["local"])],
                                 capture_output=True, text=True, env={"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"})
            mut = json.loads(drv.stdout) if drv.returncode == 0 else {"error": drv.stderr[-500:]}
            target = os.path.join(copy, loc["file"])
            want_sha = meta["mutant_source_sha256"][f"{row['project']}:{row['mutation']}"]
        with open(target, "rb") as f:
            mut["sha256_on_disk"] = hashlib.sha256(f.read()).hexdigest()
        inputs.append(target)
    cmd = [py, "-B", "-m", "pytest", "-p", "a3_profile", "-p", "no:cacheprovider", "-q", "-o", "addopts=",
           "--hypothesis-show-statistics", f"--hypothesis-seed={row['seed']}", *row["tests_run"]]
    env = {"PATH": "/usr/bin:/bin", "HOME": copy, "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8",
           "PYTHONPATH": os.pathsep.join([os.path.join(copy, "src"), os.path.join(PKG, "scripts")]),
           "PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0", "PYTHONNOUSERSITE": "1"}
    trace_out = None
    if row["phase"] == "trace":
        trace_out = os.path.join(WORK, name, "trace.json")
        env.update({"A6_TRACE_PATH": target, "A6_TRACE_LINE": str(locs[row["mutation"]]["line"]), "A6_TRACE_OUT": trace_out})
        cmd[cmd.index("a3_profile") + 1:cmd.index("a3_profile") + 1] = ["-p", "a6_trace"]
    r = integrity.run_with_receipt(cmd, os.path.join(RECEIPTS, name + ".json.gz"), cwd=copy, timeout=900, env=env,
                                   inputs=tuple(inputs))
    stats = parse_blocks(r["stdout"])
    got = {t: stats.get(t) for t in row["tests_run"]}
    want = {t: ({k: row["tests"][t][k] for k in KEYS} if row["tests"].get(t) else None) for t in row["tests_run"]}
    out = {"name": name, "phase": row["phase"], "project": row["project"], "arm": row["arm"], "mutation": row["mutation"],
           "pair": row["pair"], "seed": row["seed"], "rc": r["returncode"], "rc_run10": row["rc"], "timed_out": r["timed_out"],
           "seconds": r["seconds"], "pbts": len(row["tests_run"]),
           "test_file_sha256_matches_receipt": test_sha == orig_test_sha, "matched_stats": want == got,
           "differing_pbts": sorted(t for t in row["tests_run"] if want[t] != got[t])}
    if row["arm"] == "mutant":
        out["mutant_sha256_matches_run_meta"] = mut.get("sha256_on_disk") == want_sha
        out["mutant_write"] = mut
    if trace_out:
        tr = json.load(open(trace_out)) if os.path.exists(trace_out) else None
        tw = {k: row["trace"][k] for k in TRACE_KEYS}
        tg = {k: tr[k] for k in TRACE_KEYS} if tr else None
        out.update({"trace_run10": tw, "trace_rerun": tg, "matched_trace": tw == tg})
    shutil.rmtree(os.path.join(WORK, name), ignore_errors=True)
    out["matched"] = out["matched_stats"] and out.get("matched_trace", True)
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
            diffs.append({"path": path, "kind": "value", "run10": a, "rerun": b})


def valid(r):
    return ("error" not in r and r.get("rc") in (0, 1) and not r.get("timed_out") and not r.get("missing")
            and r.get("tests") and all(r["tests"].get(t) for t in r["tests_run"]))


def main():
    for p in (REC, AN_DIR, RECEIPTS, WORK, A3_VENV, AN_VENV):
        if os.path.exists(p):
            sys.exit(f"refusing to overwrite {p}")
    t0 = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    env = clean_env()
    steps = []
    for repo, commit in FORKS.items():
        head = subprocess.run(["git", "-C", os.path.join(CACHE, repo), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        steps.append({"cmd": f"git -C cache/src/{repo} rev-parse HEAD", "rc": 0 if head == commit else 1, "head": head})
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
    env_an = dict(env, UV_PROJECT_ENVIRONMENT=AN_VENV)
    steps.append(sh(["uv", "sync", "--frozen", "--no-cache", "--python", "3.12"], env=env_an, cwd=os.path.join(PKG, "environment")))
    meta = json.load(open(os.path.join(RUN, "run-meta.json")))
    pinned = vers == [meta["versions"]["idna"], meta["versions"]["hypothesis"], meta["versions"]["python"]]
    build_ok = all(s["rc"] == 0 for s in steps) and pinned

    locs = {m["mutation"]: m for m in json.load(open(os.path.join(PKG, "results", "amendment-5-mutant-locations.json")))["mutants"]}
    with open(os.path.join(RUN, "sessions.jsonl")) as f:
        rows = [json.loads(x) for x in f if x.strip()]
    by = {r["name"]: r for r in rows}
    names = sorted(r["name"] for r in rows if valid(r))
    drawn = random.Random(DRAW_SEED).sample(names, N_SESSIONS)
    todo = [by[n] for n in drawn]
    os.makedirs(RECEIPTS)
    os.makedirs(WORK)
    py = os.path.join(A3_VENV, "bin", "python")
    sessions = []
    if build_ok:
        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            sessions = list(pool.map(lambda r: rerun_session(r, py, locs, meta), todo))
    s_ok = build_ok and len(sessions) == N_SESSIONS and all(
        s["matched"] and s["test_file_sha256_matches_receipt"] and not s["timed_out"]
        and s.get("mutant_sha256_matches_run_meta", True) for s in sessions)

    os.makedirs(AN_DIR)
    copied = {}
    for fn in ("sessions.jsonl", "run-meta.json"):
        shutil.copyfile(os.path.join(RUN, fn), os.path.join(AN_DIR, fn))
        copied[fn] = integrity.sha256_file(os.path.join(AN_DIR, fn)) == integrity.sha256_file(os.path.join(RUN, fn))
    an_out = os.path.join(AN_DIR, "analysis.json")
    an_cmd = [os.path.join(AN_VENV, "bin", "python"), "-B", os.path.join(PKG, "scripts", "analyze_amendment6.py"), "--run", AN_RUN]
    an_env = {k: v for k, v in env.items() if k != "UV_PROJECT_ENVIRONMENT"}
    an_env["PYTHONPYCACHEPREFIX"] = os.path.join(WORK, "pycache-unused")
    r = integrity.run_with_receipt(an_cmd, os.path.join(RECEIPTS, "analysis.json.gz"), cwd=PKG, timeout=3600, env=an_env,
                                   inputs=(os.path.join(AN_DIR, "sessions.jsonl"), os.path.join(PKG, "results", "run-9", "sessions.jsonl")))
    an_diffs, n = [], [0]
    if r["returncode"] == 0:
        compare(json.load(open(os.path.join(RUN, "analysis.json"))), json.load(open(an_out)), "analysis.json", an_diffs, n)
    else:
        an_diffs.append({"path": "(analysis)", "kind": "exit", "rc": r["returncode"], "stderr_tail": r["stderr"][-1500:]})
    a_ok = r["returncode"] == 0 and not an_diffs and all(copied.values())
    shutil.rmtree(WORK, ignore_errors=True)

    phases = {}
    for s in sessions:
        phases[s["phase"]] = phases.get(s["phase"], 0) + 1
    rec = {
        "label": "clean rerun", "amendment": "AMENDMENT-6.md", "compared_against": "results/run-10",
        "environment": ("fresh venvs, uv cache off (UV_NO_CACHE=1, --no-cache): environment/a3/.venv-rerun-a6 from "
                        "environment/a3/freeze.txt (uv pip install --no-deps), environment/.venv-rerun-a6 from environment/uv.lock "
                        "(uv sync --frozen); python -B, PYTHONDONTWRITEBYTECODE=1, PYTHONNOUSERSITE=1; pytest cache provider off; "
                        "example database off through scripts/a3_profile.py; a fresh project copy per session"),
        "versions_in_fresh_venv": vers, "pinned_versions_match": pinned,
        "started": t0, "finished": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "commands": [s["cmd"] for s in steps] + [
            "cd toolkit && PRT_HEAVY_GB=3 python3 -m prt heavy -- python3 validate/rerun_clean_a6.py",
            "mutant arm: <fresh a3 venv>/bin/python -B validate/a3_mutant_driver.py <copy> <file> <local>",
            "per session: <fresh a3 venv>/bin/python -B -m pytest -p a3_profile [-p a6_trace] -p no:cacheprovider -q -o addopts= "
            "--hypothesis-show-statistics --hypothesis-seed=<row seed> <row's PBT node ids>",
            " ".join(an_cmd)],
        "build": {"ok": build_ok, "fresh_freeze_equals_freeze_txt": freeze_match, "steps": steps},
        "sessions": {"drawn_with": f"random.Random({DRAW_SEED}).sample(sorted names of the valid run-10 sessions, {N_SESSIONS})",
                     "population": len(names), "drawn": drawn, "by_phase": phases, "workers": WORKERS,
                     "pbt_results_compared": sum(s["pbts"] for s in sessions),
                     "traced_sessions": sum(1 for s in sessions if "matched_trace" in s),
                     "matched_count": sum(1 for s in sessions if s["matched"]), "matched": s_ok, "results": sessions},
        "analysis": {"exit_code": r["returncode"], "seconds": r["seconds"], "out": os.path.relpath(an_out, PKG),
                     "inputs_copied_byte_equal": copied, "values_compared": n[0], "matched": a_ok, "differences": an_diffs},
        "compared": ["sessions: totalcalls, validcount, foundidx of every PBT in 30 drawn run-10 sessions; for traced sessions "
                     "line, hits_import, hits_test, tests_called, file_sha256 and modules_from_path; test file sha256; mutated "
                     "file sha256",
                     "analysis: every value of results/run-10/analysis.json"],
        "excluded_fields": ["per-test time and session seconds (AMENDMENT-6: times are not compared)",
                            "the traced file's absolute path (a different copy per session)", "pytest exit code recorded, not compared"],
        "tolerances": {"sessions": "exact", "trace hit counts": "exact", "analysis": "exact"},
        "matched": s_ok and a_ok,
        "differences": [{"session": s["name"], "pbts": s["differing_pbts"], "trace_run10": s.get("trace_run10"),
                         "trace_rerun": s.get("trace_rerun")} for s in sessions if not s["matched"]] + an_diffs,
    }
    with integrity.open_new(REC) as f:
        json.dump(rec, f, indent=1)
        f.write("\n")
    print(json.dumps({"matched": rec["matched"], "sessions_matched": s_ok, "analysis_matched": a_ok, "freeze_match": freeze_match,
                      "by_phase": phases, "pinned": pinned}))
    return 0 if rec["matched"] else 1


if __name__ == "__main__":
    sys.exit(main())
