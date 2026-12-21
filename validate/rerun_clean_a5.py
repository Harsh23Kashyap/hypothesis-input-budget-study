"""Clean rerun for AMENDMENT-5 ("Rerun tolerance"), two parts, one record (results/amendment-5-rerun.json).

1. Sessions: 30 pairs of results/run-9 drawn with random.Random(5).sample over the 1,500 (mutation, pair) keys in
   sorted order, both arms re-executed in a fresh venv built from environment/a3/freeze.txt with uv's cache off.
   Every session gets its own fresh copy of hyperlink at ec7d1726; the mutant arm writes its mutant with
   validate/a3_mutant_driver.py (file and local index from results/amendment-5-mutant-locations.json) and the
   written file's sha256 must equal run-meta.json's mutant_source_sha256. The seed is recomputed from the
   AMENDMENT-5 rule. totalcalls, validcount and foundidx of both arms must match run-9 exactly; times are not
   compared.
2. Analysis: the sealed scripts/analyze_amendment5.py on run-9 with a fresh venv built from environment/uv.lock
   (uv sync --frozen --no-cache) into a new file, compared with results/run-9/analysis.json: every value exactly.

Usage: python3 validate/rerun_clean_a5.py   (run through prt heavy: it builds two environments)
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
RUN = os.path.join(PKG, "results", "run-9")
A3_VENV = os.path.join(PKG, "environment", "a3", ".venv-rerun-a5")
AN_VENV = os.path.join(PKG, "environment", ".venv-rerun-a5")
WORK = os.path.join(PKG, "private", "scratch", "a5-rerun")
RECEIPTS = os.path.join(PKG, "results", "receipts", "a5-rerun")
AN_OUT_DIR = os.path.join(PKG, "results", "run-9-analysis-rerun")
REC = os.path.join(PKG, "results", "amendment-5-rerun.json")
N_PAIRS, DRAW_SEED, WORKERS = 30, 5, 6
SKIP = shutil.ignore_patterns("__pycache__", ".hypothesis", ".pytest_cache", ".mutmut-cache", "*.pyc")
BLOCK = re.compile(r"^\|{8}$")
KEYS = ("totalcalls", "validcount", "foundidx")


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


def seed_rule(m, j):
    return int(hashlib.sha256(f"amendment-5:hyperlink:idn-pair:{m}:{j}".encode()).hexdigest()[:12], 16)


def rerun_session(row, py, loc, want_sha):
    name = row["name"]
    copy = os.path.join(WORK, name, "hyperlink")
    shutil.copytree(TREE, copy, ignore=SKIP)
    with open(os.path.join(copy, TEST_FILE), "rb") as f:
        test_sha = hashlib.sha256(f.read()).hexdigest()
    with gzip.open(os.path.join(PKG, row["receipt"])) as f:
        orig = json.load(f)
    orig_test_sha = next((v for k, v in orig["input_sha256"].items() if k.endswith(TEST_FILE)), None)
    mut = None
    inputs = [os.path.join(copy, TEST_FILE)]
    if row["arm"] == "mutant":
        drv = subprocess.run([py, "-B", os.path.join(PKG, "validate", "a3_mutant_driver.py"), copy, loc["file"], str(loc["local"])],
                             capture_output=True, text=True, env={"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"})
        mut = json.loads(drv.stdout) if drv.returncode == 0 else {"error": drv.stderr[-500:]}
        inputs.append(os.path.join(copy, loc["file"]))
    seed = seed_rule(row["mutation"], row["pair"])
    cmd = [py, "-B", "-m", "pytest", "-p", "a3_profile", "-p", "no:cacheprovider", "-q", "-o", "addopts=",
           "--hypothesis-show-statistics", f"--hypothesis-seed={seed}", TEST]
    env = {"PATH": "/usr/bin:/bin", "HOME": copy, "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8",
           "PYTHONPATH": os.pathsep.join([os.path.join(copy, "src"), os.path.join(PKG, "scripts")]),
           "PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0", "PYTHONNOUSERSITE": "1"}
    r = integrity.run_with_receipt(cmd, os.path.join(RECEIPTS, name + ".json.gz"), cwd=copy, timeout=600, env=env,
                                   inputs=tuple(inputs))
    got = parse_blocks(r["stdout"]).get(TEST)
    want = {k: row["test"][k] for k in KEYS} if row.get("test") else None
    shutil.rmtree(os.path.join(WORK, name), ignore_errors=True)
    out = {"name": name, "arm": row["arm"], "mutation": row["mutation"], "pair": row["pair"], "seed": seed,
           "seed_matches_row": seed == row["seed"], "rc": r["returncode"], "rc_run9": row["rc"], "timed_out": r["timed_out"],
           "seconds": r["seconds"], "test_file_sha256_matches_receipt": test_sha == orig_test_sha,
           "run9": want, "rerun": got, "matched": want == got}
    if row["arm"] == "mutant":
        out["mutant_sha256_matches_run_meta"] = bool(mut) and mut.get("sha256") == want_sha
        out["mutant_driver"] = mut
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
            diffs.append({"path": path, "kind": "value", "run9": a, "rerun": b})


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
    idna = subprocess.run([os.path.join(A3_VENV, "bin", "python"), "-c", "import idna; print(idna.__version__)"],
                          capture_output=True, text=True, env=env).stdout.strip()
    env_an = dict(env, UV_PROJECT_ENVIRONMENT=AN_VENV)
    steps.append(sh(["uv", "sync", "--frozen", "--no-cache", "--python", "3.12"], env=env_an, cwd=os.path.join(PKG, "environment")))
    build_ok = all(s["rc"] == 0 for s in steps) and idna == "2.10"

    meta = json.load(open(os.path.join(RUN, "run-meta.json")))
    locs = {m["mutation"]: m for m in json.load(open(os.path.join(PKG, "results", "amendment-5-mutant-locations.json")))["mutants"]}
    with open(os.path.join(RUN, "sessions.jsonl")) as f:
        rows = [json.loads(x) for x in f if x.strip()]
    by = {(r["mutation"], r["pair"], r["arm"]): r for r in rows}
    keys = sorted({(r["mutation"], r["pair"]) for r in rows})
    drawn = random.Random(DRAW_SEED).sample(keys, N_PAIRS)
    todo = [by[(m, j, arm)] for m, j in drawn for arm in ("wt", "mutant")]
    os.makedirs(RECEIPTS)
    os.makedirs(WORK)
    py = os.path.join(A3_VENV, "bin", "python")
    sessions = []
    if build_ok:
        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            sessions = list(pool.map(lambda r: rerun_session(r, py, locs[r["mutation"]],
                                                             meta["mutant_source_sha256"][str(r["mutation"])]), todo))
    s_ok = build_ok and len(sessions) == 2 * N_PAIRS and all(
        s["matched"] and s["test_file_sha256_matches_receipt"] and s["seed_matches_row"] and not s["timed_out"]
        and s.get("mutant_sha256_matches_run_meta", True) for s in sessions)
    pair_id = {}
    for s in sessions:
        pair_id.setdefault((s["mutation"], s["pair"]), {})[s["arm"]] = s["rerun"]
    identical_rerun = sum(1 for v in pair_id.values() if v.get("wt") is not None and v.get("wt") == v.get("mutant"))
    identical_run9 = sum(1 for m, j in drawn if by[(m, j, "wt")]["test"] and
                         {k: by[(m, j, "wt")]["test"][k] for k in KEYS} == {k: by[(m, j, "mutant")]["test"][k] for k in KEYS})

    os.makedirs(AN_OUT_DIR)
    an_out = os.path.join(AN_OUT_DIR, "analysis.json")
    an_cmd = [os.path.join(AN_VENV, "bin", "python"), "-B", os.path.join(PKG, "scripts", "analyze_amendment5.py"),
              "--run", "run-9", "--out", an_out]
    an_env = {k: v for k, v in env.items() if k != "UV_PROJECT_ENVIRONMENT"}
    an_env["PYTHONPYCACHEPREFIX"] = os.path.join(WORK, "pycache-unused")
    r = integrity.run_with_receipt(an_cmd, os.path.join(RECEIPTS, "analysis.json.gz"), cwd=PKG, timeout=3600, env=an_env,
                                   inputs=(os.path.join(RUN, "sessions.jsonl"), os.path.join(PKG, "results", "run-8", "sessions.jsonl")))
    an_diffs, n = [], [0]
    if r["returncode"] == 0:
        compare(json.load(open(os.path.join(RUN, "analysis.json"))), json.load(open(an_out)), "analysis.json", an_diffs, n)
    else:
        an_diffs.append({"path": "(analysis)", "kind": "exit", "rc": r["returncode"], "stderr_tail": r["stderr"][-1500:]})
    a_ok = r["returncode"] == 0 and not an_diffs
    shutil.rmtree(WORK, ignore_errors=True)

    rec = {
        "label": "clean rerun", "amendment": "AMENDMENT-5.md", "compared_against": "results/run-9",
        "environment": ("fresh venvs, uv cache off (UV_NO_CACHE=1, --no-cache): environment/a3/.venv-rerun-a5 from "
                        "environment/a3/freeze.txt (uv pip install --no-deps), environment/.venv-rerun-a5 from environment/uv.lock "
                        "(uv sync --frozen); python -B, PYTHONDONTWRITEBYTECODE=1, PYTHONNOUSERSITE=1; pytest cache provider off; "
                        "example database off through scripts/a3_profile.py; a fresh hyperlink copy per session"),
        "idna_in_fresh_venv": idna,
        "started": t0, "finished": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "commands": [s["cmd"] for s in steps] + [
            "cd toolkit && PRT_HEAVY_GB=3 python3 -m prt heavy -- python3 validate/rerun_clean_a5.py",
            "mutant arm: <fresh a3 venv>/bin/python -B validate/a3_mutant_driver.py <copy> <file> <local>",
            "per session: <fresh a3 venv>/bin/python -B -m pytest -p a3_profile -p no:cacheprovider -q -o addopts= "
            "--hypothesis-show-statistics --hypothesis-seed=<seed rule> " + TEST,
            " ".join(an_cmd)],
        "build": {"ok": build_ok, "fresh_freeze_equals_freeze_txt": freeze_match, "steps": steps},
        "sessions": {"drawn_with": f"random.Random({DRAW_SEED}).sample(sorted (mutation, pair) keys, {N_PAIRS})",
                     "population_pairs": len(keys), "drawn": [list(k) for k in drawn], "workers": WORKERS,
                     "sessions_rerun": len(sessions),
                     "identical_pairs_run9": identical_run9, "identical_pairs_rerun": identical_rerun,
                     "matched_count": sum(1 for s in sessions if s["matched"]), "matched": s_ok, "results": sessions},
        "analysis": {"exit_code": r["returncode"], "seconds": r["seconds"], "out": os.path.relpath(an_out, PKG),
                     "values_compared": n[0], "matched": a_ok, "differences": an_diffs},
        "compared": ["sessions: totalcalls, validcount, foundidx of test_hostnames_idn in both arms of 30 drawn run-9 pairs; "
                     "test file sha256; mutated file sha256; seed",
                     "analysis: every value of results/run-9/analysis.json"],
        "excluded_fields": ["per-test time and session seconds (AMENDMENT-5: times are not compared)", "pytest exit code recorded, not compared"],
        "tolerances": {"sessions": "exact", "analysis": "exact"},
        "matched": s_ok and a_ok,
        "differences": [{"session": s["name"], "run9": s["run9"], "rerun": s["rerun"]} for s in sessions if not s["matched"]] + an_diffs,
    }
    with integrity.open_new(REC) as f:
        json.dump(rec, f, indent=1)
        f.write("\n")
    print(json.dumps({"matched": rec["matched"], "sessions_matched": s_ok, "analysis_matched": a_ok, "freeze_match": freeze_match,
                      "identical_pairs_rerun": identical_rerun, "identical_pairs_run9": identical_run9}))
    return 0 if rec["matched"] else 1


if __name__ == "__main__":
    sys.exit(main())
