"""Clean rerun for AMENDMENT-4 ("Rerun tolerance"), two parts, one record (results/amendment-4-rerun.json).

1. Sessions: 30 sessions of results/run-8/sessions.jsonl, drawn with random.Random(4).sample over the session
   names in sorted order, re-executed in a fresh venv built from environment/a3/freeze.txt with uv's cache off.
   Each session gets its own fresh copy of the unmutated hyperlink tree and the sealed pytest command (one test,
   test_hostnames_idn) with the fresh venv's python. totalcalls, validcount and foundidx must match exactly;
   times are not compared. The test file's sha256 is compared with the one in the run-8 receipt, and the seed
   is recomputed from the AMENDMENT-4 seed rule.
2. Analysis: the sealed scripts/analyze_amendment4.py on run-8, run with a fresh venv built from
   environment/uv.lock (uv sync --frozen --no-cache) into a new file, compared with results/run-8/analysis.json:
   every value exactly.

Usage: python3 validate/rerun_clean_a4.py   (run through prt heavy: it builds two environments)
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
TEST = "src/hyperlink/test/test_hypothesis.py::TestHypothesisStrategies::test_hostnames_idn"
TEST_FILE = "src/hyperlink/test/test_hypothesis.py"
FORKS = {"saviravi__hypothesis": "67bd0b83fb79dfd3bbf0a7958d8d966deced819c"}
RUN = os.path.join(PKG, "results", "run-8")
A3_VENV = os.path.join(PKG, "environment", "a3", ".venv-rerun-a4")
AN_VENV = os.path.join(PKG, "environment", ".venv-rerun-a4")
WORK = os.path.join(PKG, "private", "scratch", "a4-rerun")
RECEIPTS = os.path.join(PKG, "results", "receipts", "a4-rerun")
AN_OUT_DIR = os.path.join(PKG, "results", "run-8-analysis-rerun")
REC = os.path.join(PKG, "results", "amendment-4-rerun.json")
N_SESSIONS, DRAW_SEED, WORKERS = 30, 4, 4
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
    """Statistics blocks of the forked Hypothesis: lines between |||||||| markers. Line based."""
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


def seed_rule(i):
    return int(hashlib.sha256(f"amendment-4:hyperlink:idn-baseline:{i}".encode()).hexdigest()[:12], 16)


def rerun_session(row, py):
    name = row["name"]
    copy = os.path.join(WORK, name, "hyperlink")
    shutil.copytree(TREE, copy, ignore=SKIP)
    with open(os.path.join(copy, TEST_FILE), "rb") as f:
        test_sha = hashlib.sha256(f.read()).hexdigest()
    with gzip.open(os.path.join(PKG, row["receipt"])) as f:
        orig = json.load(f)
    orig_sha = next(iter(orig["input_sha256"].values()), None)
    seed = seed_rule(row["index"])
    cmd = [py, "-B", "-m", "pytest", "-p", "a3_profile", "-p", "no:cacheprovider", "-q", "-o", "addopts=",
           "--hypothesis-show-statistics", f"--hypothesis-seed={seed}", TEST]
    env = {"PATH": "/usr/bin:/bin", "HOME": copy, "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8",
           "PYTHONPATH": os.pathsep.join([os.path.join(copy, "src"), os.path.join(PKG, "scripts")]),
           "PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0", "PYTHONNOUSERSITE": "1"}
    r = integrity.run_with_receipt(cmd, os.path.join(RECEIPTS, name + ".json.gz"), cwd=copy, timeout=600, env=env,
                                   inputs=(os.path.join(copy, TEST_FILE),))
    got = parse_blocks(r["stdout"]).get(TEST)
    want = {k: row["test"][k] for k in ("totalcalls", "validcount", "foundidx")} if row.get("test") else None
    shutil.rmtree(os.path.join(WORK, name), ignore_errors=True)
    return {"name": name, "index": row["index"], "seed": seed, "seed_matches_row": seed == row["seed"],
            "rc": r["returncode"], "rc_run8": row["rc"], "timed_out": r["timed_out"], "seconds": r["seconds"],
            "test_file_sha256_matches_receipt": test_sha == orig_sha,
            "run8": want, "rerun": got, "matched": want == got}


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
            diffs.append({"path": path, "kind": "value", "run8": a, "rerun": b})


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
    full = subprocess.run(["uv", "pip", "freeze", "--python", os.path.join(A3_VENV, "bin", "python")], capture_output=True,
                          text=True, env=env).stdout
    freeze_match = sorted(full.split()) == sorted(open(freeze).read().split())
    env_an = dict(env, UV_PROJECT_ENVIRONMENT=AN_VENV)
    steps.append(sh(["uv", "sync", "--frozen", "--no-cache", "--python", "3.12"], env=env_an, cwd=os.path.join(PKG, "environment")))
    build_ok = all(s["rc"] == 0 for s in steps)

    with open(os.path.join(RUN, "sessions.jsonl")) as f:
        rows = {r["name"]: r for r in (json.loads(x) for x in f if x.strip())}
    drawn = random.Random(DRAW_SEED).sample(sorted(rows), N_SESSIONS)
    os.makedirs(RECEIPTS)
    os.makedirs(WORK)
    py = os.path.join(A3_VENV, "bin", "python")
    sessions = []
    if build_ok:
        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            sessions = list(pool.map(lambda n: rerun_session(rows[n], py), drawn))
    s_ok = build_ok and len(sessions) == N_SESSIONS and all(
        s["matched"] and s["test_file_sha256_matches_receipt"] and s["seed_matches_row"] and not s["timed_out"] for s in sessions)

    os.makedirs(AN_OUT_DIR)
    an_out = os.path.join(AN_OUT_DIR, "analysis.json")
    an_cmd = [os.path.join(AN_VENV, "bin", "python"), "-B", os.path.join(PKG, "scripts", "analyze_amendment4.py"),
              "--run", "run-8", "--out", an_out]
    an_env = {k: v for k, v in env.items() if k != "UV_PROJECT_ENVIRONMENT"}
    an_env["PYTHONPYCACHEPREFIX"] = os.path.join(WORK, "pycache-unused")
    r = integrity.run_with_receipt(an_cmd, os.path.join(RECEIPTS, "analysis.json.gz"), cwd=PKG, timeout=7200, env=an_env,
                                   inputs=(os.path.join(RUN, "sessions.jsonl"), os.path.join(PKG, "results", "run-7", "sessions.jsonl")))
    an_diffs, n = [], [0]
    if r["returncode"] == 0:
        compare(json.load(open(os.path.join(RUN, "analysis.json"))), json.load(open(an_out)), "analysis.json", an_diffs, n)
    else:
        an_diffs.append({"path": "(analysis)", "kind": "exit", "rc": r["returncode"], "stderr_tail": r["stderr"][-1500:]})
    a_ok = r["returncode"] == 0 and not an_diffs
    shutil.rmtree(WORK, ignore_errors=True)

    rec = {
        "label": "clean rerun", "amendment": "AMENDMENT-4.md", "compared_against": "results/run-8",
        "environment": ("fresh venvs, uv cache off (UV_NO_CACHE=1, --no-cache): environment/a3/.venv-rerun-a4 from "
                        "environment/a3/freeze.txt (uv pip install --no-deps), environment/.venv-rerun-a4 from environment/uv.lock "
                        "(uv sync --frozen); python -B, PYTHONDONTWRITEBYTECODE=1, PYTHONNOUSERSITE=1; pytest cache provider off; "
                        "example database off through scripts/a3_profile.py; a fresh unmutated hyperlink copy per session"),
        "started": t0, "finished": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "commands": [s["cmd"] for s in steps] + ["python3 validate/rerun_clean_a4.py (through prt heavy)",
                                                 "per session: <fresh a3 venv>/bin/python -B -m pytest -p a3_profile -p no:cacheprovider -q "
                                                 "-o addopts= --hypothesis-show-statistics --hypothesis-seed=<seed rule> " + TEST,
                                                 " ".join(an_cmd)],
        "build": {"ok": build_ok, "fresh_freeze_equals_freeze_txt": freeze_match, "steps": steps},
        "sessions": {"drawn_with": f"random.Random({DRAW_SEED}).sample(sorted session names, {N_SESSIONS})",
                     "population": len(rows), "drawn": drawn, "workers": WORKERS,
                     "failures_in_draw_run8": sum(1 for d in drawn if rows[d]["rc"] == 1),
                     "matched_count": sum(1 for s in sessions if s["matched"]), "matched": s_ok, "results": sessions},
        "analysis": {"exit_code": r["returncode"], "seconds": r["seconds"], "out": os.path.relpath(an_out, PKG),
                     "values_compared": n[0], "matched": a_ok, "differences": an_diffs},
        "compared": ["sessions: totalcalls, validcount, foundidx of test_hostnames_idn in 30 drawn run-8 sessions; test file sha256; seed",
                     "analysis: every value of results/run-8/analysis.json"],
        "excluded_fields": ["per-test time and session seconds (AMENDMENT-4: times are not compared)", "pytest exit code recorded, not compared"],
        "tolerances": {"sessions": "exact", "analysis": "exact"},
        "matched": s_ok and a_ok,
        "differences": [{"session": s["name"], "run8": s["run8"], "rerun": s["rerun"]} for s in sessions if not s["matched"]] + an_diffs,
    }
    with integrity.open_new(REC) as f:
        json.dump(rec, f, indent=1)
        f.write("\n")
    print(json.dumps({"matched": rec["matched"], "sessions_matched": s_ok, "analysis_matched": a_ok, "freeze_match": freeze_match}))
    return 0 if rec["matched"] else 1


if __name__ == "__main__":
    sys.exit(main())
