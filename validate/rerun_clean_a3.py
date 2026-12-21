"""Clean rerun for AMENDMENT-3 ("Rerun tolerance"), two parts, one record (results/amendment-3-rerun.json).

1. Sessions: 30 replicate sessions of results/run-7/sessions.jsonl, drawn with random.Random(3).sample over
   the replicate session names in sorted order, re-executed in a fresh venv built from environment/a3/freeze.txt
   with uv's cache off. Each session gets its own fresh copy of the project tree (the sealed runner reused one
   copy per worker thread), its mutant written by validate/a3_mutant_driver.py, and the sealed pytest command
   with the fresh venv's python. totalcalls, validcount and foundidx of every test must match exactly; times
   are not compared. The mutated file's sha256 is compared with the one in the run-7 receipt.
2. Analysis: the sealed scripts/analyze_amendment3.py on run-7's sessions.jsonl, run with a fresh venv built
   from environment/uv.lock (uv sync --frozen --no-cache) into a new file, compared with
   results/run-7/analysis.json: every value exactly.

Usage: python3 validate/rerun_clean_a3.py   (run through prt heavy: it builds two environments)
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
TREES = {"hpack": os.path.join(CACHE, "python-hyper__hpack@02afcab2"),
         "hyperlink": os.path.join(CACHE, "python-hyper__hyperlink@ec7d1726")}
FORKS = {"saviravi__hypothesis": "67bd0b83fb79dfd3bbf0a7958d8d966deced819c",
         "saviravi__mutmut": "8d48be9f5674fc786960ef43335ed67eef7ac024"}
RUN = os.path.join(PKG, "results", "run-7")
A3_VENV = os.path.join(PKG, "environment", "a3", ".venv-rerun")
AN_VENV = os.path.join(PKG, "environment", ".venv-rerun-a3")
WORK = os.path.join(PKG, "private", "scratch", "a3-rerun")
RECEIPTS = os.path.join(PKG, "results", "receipts", "a3-rerun")
AN_OUT_DIR = os.path.join(PKG, "results", "run-7-analysis-rerun")
REC = os.path.join(PKG, "results", "amendment-3-rerun.json")
N_SESSIONS, DRAW_SEED, WORKERS = 30, 3, 4
SKIP = shutil.ignore_patterns("__pycache__", ".hypothesis", ".pytest_cache", ".mutmut-cache", "*.pyc")
BLOCK = re.compile(r"^\|{8}$")


def sh(cmd, env=None, cwd=None):
    p = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=cwd)
    return {"cmd": cmd if isinstance(cmd, str) else " ".join(cmd), "rc": p.returncode,
            "stdout_tail": p.stdout[-1500:], "stderr_tail": p.stderr[-1500:]}


def clean_env():
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "UV_")) and k != "VIRTUAL_ENV"}
    env.update(UV_NO_CACHE="1", PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1")
    return env


def parse_blocks(stdout):
    """Statistics blocks of the forked Hypothesis: lines between |||||||| markers. Own parser, line based."""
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


def session_seed(project, mutation, run):
    return int(hashlib.sha256(f"amendment-3:{project}:{mutation}:{run}".encode()).hexdigest()[:12], 16)


def rerun_session(row, py):
    name, project = row["name"], row["project"]
    copy = os.path.join(WORK, name, project)
    shutil.copytree(TREES[project], copy, ignore=SKIP)
    drv = subprocess.run([py, "-B", os.path.join(PKG, "validate", "a3_mutant_driver.py"), copy, row["file"], str(row["local"])],
                         capture_output=True, text=True, env={"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1",
                                                              "PYTHONNOUSERSITE": "1", "HOME": copy})
    if drv.returncode != 0:
        return {"name": name, "error": "mutant driver: " + drv.stderr[-800:]}
    mutant_sha = json.loads(drv.stdout)["sha256"]
    with gzip.open(os.path.join(PKG, row["receipt"])) as f:
        orig = json.load(f)
    orig_sha = next(iter(orig["input_sha256"].values()), None)
    tests = list(row["tests"])
    seed = session_seed(project, row["mutation"], row["run"])
    cmd = [py, "-B", "-m", "pytest", "-p", "a3_profile", "-p", "no:cacheprovider", "-q", "-o", "addopts=",
           "--hypothesis-show-statistics", f"--hypothesis-seed={seed}", *tests]
    env = {"PATH": "/usr/bin:/bin", "HOME": copy, "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8",
           "PYTHONPATH": os.pathsep.join([os.path.join(copy, "src"), os.path.join(PKG, "scripts")]),
           "PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0", "PYTHONNOUSERSITE": "1"}
    r = integrity.run_with_receipt(cmd, os.path.join(RECEIPTS, name + ".json.gz"), cwd=copy, timeout=600, env=env,
                                   inputs=(os.path.join(copy, row["file"]),))
    new = parse_blocks(r["stdout"])
    diffs = []
    for t in tests:
        want = {k: row["tests"][t][k] for k in ("totalcalls", "validcount", "foundidx")} if row["tests"][t] else None
        got = new.get(t)
        if want != got:
            diffs.append({"test": t, "run7": want, "rerun": got})
    shutil.rmtree(os.path.join(WORK, name), ignore_errors=True)
    return {"name": name, "project": project, "mutation": row["mutation"], "run": row["run"], "seed": seed,
            "seed_matches_row": seed == row["seed"], "rc": r["returncode"], "rc_run7": row["rc"],
            "timed_out": r["timed_out"], "seconds": r["seconds"], "mutant_sha256": mutant_sha,
            "mutant_sha256_matches_receipt": mutant_sha == orig_sha, "tests": len(tests), "test_differences": diffs}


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
            diffs.append({"path": path, "kind": "value", "run7": a, "rerun": b})


def main():
    for p in (REC, AN_OUT_DIR, RECEIPTS, WORK, A3_VENV, AN_VENV):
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
    steps.append(sh(["uv", "pip", "freeze", "--python", os.path.join(A3_VENV, "bin", "python")], env=env))
    full = subprocess.run(["uv", "pip", "freeze", "--python", os.path.join(A3_VENV, "bin", "python")], capture_output=True,
                          text=True, env=env).stdout
    freeze_match = sorted(full.split()) == sorted(open(freeze).read().split())
    env_an = dict(env, UV_PROJECT_ENVIRONMENT=AN_VENV)
    steps.append(sh(["uv", "sync", "--frozen", "--no-cache", "--python", "3.12"], env=env_an, cwd=os.path.join(PKG, "environment")))
    build_ok = all(s["rc"] == 0 for s in steps)

    with open(os.path.join(RUN, "sessions.jsonl")) as f:
        rows = [json.loads(x) for x in f if x.strip()]
    reps = {r["name"]: r for r in rows if r["phase"] == "replicate"}
    drawn = random.Random(DRAW_SEED).sample(sorted(reps), N_SESSIONS)
    os.makedirs(RECEIPTS)
    os.makedirs(WORK)
    py = os.path.join(A3_VENV, "bin", "python")
    sessions = []
    if build_ok:
        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            sessions = list(pool.map(lambda n: rerun_session(reps[n], py), drawn))
    s_ok = build_ok and len(sessions) == N_SESSIONS and all(
        "error" not in s and not s["test_differences"] and s["mutant_sha256_matches_receipt"] and s["seed_matches_row"]
        and not s["timed_out"] for s in sessions)

    os.makedirs(AN_OUT_DIR)
    an_out = os.path.join(AN_OUT_DIR, "analysis.json")
    an_cmd = [os.path.join(AN_VENV, "bin", "python"), "-B", os.path.join(PKG, "scripts", "analyze_amendment3.py"),
              "--run", "run-7", "--out", an_out]
    an_env = {k: v for k, v in env.items() if k != "UV_PROJECT_ENVIRONMENT"}
    an_env["PYTHONPYCACHEPREFIX"] = os.path.join(WORK, "pycache-unused")
    r = integrity.run_with_receipt(an_cmd, os.path.join(RECEIPTS, "analysis.json.gz"), cwd=PKG, timeout=3600, env=an_env,
                                   inputs=(os.path.join(RUN, "sessions.jsonl"), os.path.join(RUN, "identity.json")))
    an_diffs, n = [], [0]
    if r["returncode"] == 0:
        compare(json.load(open(os.path.join(RUN, "analysis.json"))), json.load(open(an_out)), "analysis.json", an_diffs, n)
    else:
        an_diffs.append({"path": "(analysis)", "kind": "exit", "rc": r["returncode"], "stderr_tail": r["stderr"][-1500:]})
    a_ok = r["returncode"] == 0 and not an_diffs
    shutil.rmtree(WORK, ignore_errors=True)

    rec = {
        "label": "clean rerun", "amendment": "AMENDMENT-3.md", "compared_against": "results/run-7",
        "environment": ("fresh venvs, uv cache off (UV_NO_CACHE=1, --no-cache): environment/a3/.venv-rerun from "
                        "environment/a3/freeze.txt (uv pip install --no-deps), environment/.venv-rerun-a3 from environment/uv.lock "
                        "(uv sync --frozen); python -B, PYTHONDONTWRITEBYTECODE=1, PYTHONNOUSERSITE=1; pytest cache provider off; "
                        "a fresh project copy per session"),
        "started": t0, "finished": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "commands": [s["cmd"] for s in steps] + ["python3 validate/rerun_clean_a3.py (through prt heavy)",
                                                 "per session: <fresh a3 venv>/bin/python -B validate/a3_mutant_driver.py <copy> <file> <local>; "
                                                 "<fresh a3 venv>/bin/python -B -m pytest -p a3_profile -p no:cacheprovider -q -o addopts= "
                                                 "--hypothesis-show-statistics --hypothesis-seed=<seed rule> <released PBT ids>",
                                                 " ".join(an_cmd)],
        "build": {"ok": build_ok, "fresh_freeze_equals_freeze_txt": freeze_match, "steps": steps},
        "sessions": {"drawn_with": f"random.Random({DRAW_SEED}).sample(sorted replicate names, {N_SESSIONS})",
                     "population": len(reps), "drawn": drawn, "workers": WORKERS,
                     "by_project": {p: sum(1 for d in drawn if reps[d]["project"] == p) for p in TREES},
                     "tests_compared": sum(s.get("tests", 0) for s in sessions), "matched": s_ok, "results": sessions},
        "analysis": {"exit_code": r["returncode"], "seconds": r["seconds"], "out": os.path.relpath(an_out, PKG),
                     "values_compared": n[0], "matched": a_ok, "differences": an_diffs},
        "compared": ["sessions: tests.<id>.totalcalls, validcount, foundidx of 30 drawn replicate sessions; mutated file sha256; seed",
                     "analysis: every value of results/run-7/analysis.json"],
        "excluded_fields": ["per-test time and session seconds (AMENDMENT-3: times are not compared)", "pytest exit code recorded, not compared"],
        "tolerances": {"sessions": "exact", "analysis": "exact"},
        "matched": s_ok and a_ok,
        "differences": [{"session": s["name"], **d} for s in sessions for d in s.get("test_differences", [])]
                       + [{"session": s["name"], "error": s["error"]} for s in sessions if "error" in s] + an_diffs,
    }
    with integrity.open_new(REC) as f:
        json.dump(rec, f, indent=1)
        f.write("\n")
    print(json.dumps({"matched": rec["matched"], "sessions_matched": s_ok, "analysis_matched": a_ok, "freeze_match": freeze_match}))
    return 0 if rec["matched"] else 1


if __name__ == "__main__":
    sys.exit(main())
