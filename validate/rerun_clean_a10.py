"""Clean rerun for AMENDMENT-10 ("Rerun tolerance") and AMENDMENT-11, one record (results/amendment-10-rerun.json).

1. Sessions, in a fresh venv built from environment/a3/freeze.txt with uv's cache off:
   - 30 pair sessions drawn with rng = random.Random(10); rng.sample over the sorted names of the valid run-13
     default and override sessions; then one of the 4 indexless ids (109, 146, 508, 605) with rng.choice, whose
     5 suite sessions are all rerun.
   - Each pair session gets a fresh copy of the hyperlink tree; a mutant is written with validate/a3_mutant_driver.py
     from results/amendment-5-mutant-locations.json (file, local) and its sha256 is compared with run-meta.
     A10_ARM is the row's arm (the suite arm uses A10_ARM=default) and --hypothesis-seed is the row's seed.
   Compared exactly: exit code, the three statistics of test_hostnames_idn (or their absence) and the causes; for the
   suite sessions also the sorted failed test ids and the three statistics of every test. Times and paths are not.
2. Analysis: the sealed scripts/analyze_amendment10.py and scripts/analyze_amendment11.py, run in a fresh venv built
   from environment/uv.lock (uv sync --frozen --no-cache) on byte-equal copies of run-13's sessions.jsonl and
   run-meta.json in results/run-13-analysis-rerun/, compared with results/run-13/analysis.json and
   results/run-13-a11/analysis.json on every value except the top-level "run" field, which both sealed scripts fill
   with their run-name argument and which therefore differs by construction.

Usage: cd toolkit && PRT_HEAVY_GB=3 python3 -m prt heavy -- python3 <pkg>/validate/rerun_clean_a10.py
"""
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
RUN = os.path.join(PKG, "results", "run-13")
A3_VENV = os.path.join(PKG, "environment", "a3", ".venv-rerun-a10")
AN_VENV = os.path.join(PKG, "environment", ".venv-rerun-a10")
WORK = os.path.join(PKG, "private", "scratch", "a10-rerun")
RECEIPTS = os.path.join(PKG, "results", "receipts", "a10-rerun")
AN_RUN = "run-13-analysis-rerun"
AN_DIR = os.path.join(PKG, "results", AN_RUN)
AN11_DIR = os.path.join(PKG, "results", AN_RUN + "-a11")
REC = os.path.join(PKG, "results", "amendment-10-rerun.json")
N_PAIR, DRAW_SEED, WORKERS = 30, 10, 6
INDEXLESS = [109, 146, 508, 605]
IDN = "src/hyperlink/test/test_hypothesis.py::TestHypothesisStrategies::test_hostnames_idn"
TEST_FILE = IDN.split("::")[0]
SUITE_DIR = "src/hyperlink/test"
SKIP = shutil.ignore_patterns("__pycache__", ".hypothesis", ".pytest_cache", ".mutmut-cache", "*.pyc")
BLOCK = re.compile(r"^\|{8}$")
CAUSES = ("Domain too long", "FailedHealthCheck", "DeadlineExceeded", "Flaky", "Unsatisfiable")
FAILED = re.compile(r"^(?:FAILED|ERROR) (\S+)", re.M)


def sh(cmd, env=None, cwd=None):
    p = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=cwd)
    return {"cmd": " ".join(cmd), "rc": p.returncode, "stdout_tail": p.stdout[-1500:], "stderr_tail": p.stderr[-1500:]}


def clean_env():
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "UV_")) and k != "VIRTUAL_ENV"}
    env.update(UV_NO_CACHE="1", PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1")
    return env


def all_stats(stdout):
    """{node: [totalcalls, validcount, foundidx]} from the fork's statistics blocks."""
    out, cur = {}, None
    for line in stdout.splitlines():
        s = line.strip()
        if BLOCK.match(s):
            if cur and "node" in cur and "bbbtotalex" in cur["vals"]:
                out[cur["node"]] = [cur["vals"].get("bbbtotalex"), cur["vals"].get("bbbtotalvalid"), cur["vals"].get("bbbfirstbug")]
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


def stat3(t):
    return None if t is None else [t["totalcalls"], t["validcount"], t["foundidx"]]


def session_env(copy, arm):
    return {"PATH": "/usr/bin:/bin", "HOME": copy, "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8",
            "PYTHONPATH": os.pathsep.join([os.path.join(copy, "src"), os.path.join(PKG, "scripts")]),
            "PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0", "PYTHONNOUSERSITE": "1", "A10_ARM": arm}


def command(py, seed, suite):
    return [py, "-B", "-m", "pytest", "-p", "a10_profile", "-p", "no:cacheprovider", "-q", "-o", "addopts=",
            "--hypothesis-show-statistics", f"--hypothesis-seed={seed}"] + (["-rfE", SUITE_DIR] if suite else [IDN])


def write_mutant(py, copy, loc):
    drv = subprocess.run([py, "-B", os.path.join(PKG, "validate", "a3_mutant_driver.py"), copy, loc["file"], str(loc["local"])],
                         capture_output=True, text=True, env={"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"})
    return drv.returncode == 0, integrity.sha256_file(os.path.join(copy, loc["file"]))


def rerun_pair(row, py, locs, meta):
    base = os.path.join(WORK, row["name"])
    copy = os.path.join(base, "hyperlink")
    shutil.copytree(TREE, copy, ignore=SKIP)
    written, sha_ok, inputs = True, True, [os.path.join(copy, TEST_FILE)]
    if row["target"]:
        loc = locs[row["target"]]
        written, sha = write_mutant(py, copy, loc)
        sha_ok = sha == meta["mutant_source_sha256"][str(row["target"])]
        inputs.append(os.path.join(copy, loc["file"]))
    r = integrity.run_with_receipt(command(py, row["seed"], False), os.path.join(RECEIPTS, row["name"] + ".json.gz"),
                                   cwd=copy, timeout=600, env=session_env(copy, row["arm"]), inputs=tuple(inputs))
    got = {"rc": r["returncode"], "stats": all_stats(r["stdout"]).get(IDN), "causes": [c for c in CAUSES if c in r["stdout"]]}
    want = {"rc": row["rc"], "stats": stat3(row["test"]), "causes": row["causes"]}
    shutil.rmtree(base, ignore_errors=True)
    return {"name": row["name"], "arm": row["arm"], "target": row["target"], "j": row["j"], "seed": row["seed"], **got,
            "timed_out": r["timed_out"], "seconds": r["seconds"], "mutant_written": written, "mutant_sha256_matches_run_meta": sha_ok,
            "matched": not r["timed_out"] and written and sha_ok and got == want}


def rerun_suite(target, rows, py, locs, meta):
    base = os.path.join(WORK, f"suite-t{target:05d}")
    copy = os.path.join(base, "hyperlink")
    shutil.copytree(TREE, copy, ignore=SKIP)
    loc = locs[target]
    written, sha = write_mutant(py, copy, loc)
    sha_ok = sha == meta["mutant_source_sha256"][str(target)]
    out = []
    for row in sorted(rows, key=lambda r: r["j"]):
        r = integrity.run_with_receipt(command(py, row["seed"], True), os.path.join(RECEIPTS, row["name"] + ".json.gz"),
                                       cwd=copy, timeout=900, env=session_env(copy, "default"),
                                       inputs=(os.path.join(copy, TEST_FILE), os.path.join(copy, loc["file"])))
        st = all_stats(r["stdout"])
        got = {"rc": r["returncode"], "causes": [c for c in CAUSES if c in r["stdout"]],
               "failed": sorted(set(FAILED.findall(r["stdout"]))), "stats": {k: st[k] for k in sorted(st)}}
        want = {"rc": row["rc"], "causes": row["causes"], "failed": row["failed"],
                "stats": {k: stat3(v) for k, v in sorted(row["stats"].items())}}
        diff = sorted(k for k in want if got[k] != want[k])
        out.append({"name": row["name"], "j": row["j"], "seed": row["seed"], "rc": got["rc"], "causes": got["causes"],
                    "failed_count": len(got["failed"]), "tests_with_statistics": len(st), "fields_differing": diff,
                    "timed_out": r["timed_out"], "seconds": r["seconds"], "mutant_written": written,
                    "mutant_sha256_matches_run_meta": sha_ok, "matched": not r["timed_out"] and written and sha_ok and not diff})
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
            diffs.append({"path": path, "kind": "value", "run13": a, "rerun": b})


def valid(r):
    return "error" not in r and not r.get("timed_out") and r.get("rc") in (0, 1)


def run_analysis(script, env, inputs, receipt):
    cmd = [os.path.join(AN_VENV, "bin", "python"), "-B", os.path.join(PKG, "scripts", script), AN_RUN]
    r = integrity.run_with_receipt(cmd, os.path.join(RECEIPTS, receipt), cwd=PKG, timeout=3600, env=env, inputs=inputs)
    return cmd, r


def without_run(d):
    return {k: v for k, v in d.items() if k != "run"}


def main():
    for p in (REC, AN_DIR, AN11_DIR, RECEIPTS, WORK, A3_VENV, AN_VENV):
        if os.path.exists(p):
            sys.exit(f"refusing to overwrite {p}")
    t0 = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    env = clean_env()
    steps = []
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
    names = sorted(r["name"] for r in rows if r["arm"] in ("default", "override") and valid(r))
    rng = random.Random(DRAW_SEED)
    drawn = rng.sample(names, N_PAIR)
    suite_id = rng.choice(INDEXLESS)
    suite_rows = [r for r in rows if r["arm"] == "suite" and r["target"] == suite_id]
    locs = {m["mutation"]: m for m in json.load(open(os.path.join(PKG, "results", "amendment-5-mutant-locations.json")))["mutants"]}
    os.makedirs(RECEIPTS)
    os.makedirs(WORK)
    py = os.path.join(A3_VENV, "bin", "python")
    pairs, suite = [], []
    if build_ok:
        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            fut_s = pool.submit(rerun_suite, suite_id, suite_rows, py, locs, meta)
            pairs = list(pool.map(lambda n: rerun_pair(by[n], py, locs, meta), drawn))
            suite = fut_s.result()
    p_ok = build_ok and len(pairs) == N_PAIR and all(s["matched"] for s in pairs)
    s_ok = build_ok and len(suite) == 5 and all(s["matched"] for s in suite)

    os.makedirs(AN_DIR)
    copied = {}
    for fn in ("sessions.jsonl", "run-meta.json"):
        shutil.copyfile(os.path.join(RUN, fn), os.path.join(AN_DIR, fn))
        copied[fn] = integrity.sha256_file(os.path.join(AN_DIR, fn)) == integrity.sha256_file(os.path.join(RUN, fn))
    an_env = {k: v for k, v in env.items() if k != "UV_PROJECT_ENVIRONMENT"}
    ins = (os.path.join(AN_DIR, "sessions.jsonl"), os.path.join(AN_DIR, "run-meta.json"),
           os.path.join(PKG, "results", "run-8", "sessions.jsonl"), os.path.join(PKG, "results", "run-12", "sessions.jsonl"),
           os.path.join(PKG, "results", "run-12", "analysis.json"))
    cmd10, r10 = run_analysis("analyze_amendment10.py", an_env, ins, "analysis-a10.json.gz")
    cmd11, r11 = run_analysis("analyze_amendment11.py", an_env, ins + (os.path.join(AN_DIR, "analysis.json"),), "analysis-a11.json.gz")
    diffs, n = [], [0]
    run_field = {}
    for r, orig, new, tag in ((r10, os.path.join(RUN, "analysis.json"), os.path.join(AN_DIR, "analysis.json"), "a10"),
                              (r11, os.path.join(PKG, "results", "run-13-a11", "analysis.json"), os.path.join(AN11_DIR, "analysis.json"), "a11")):
        if r["returncode"] == 0:
            a, b = json.load(open(orig)), json.load(open(new))
            run_field[tag] = {"run13": a.get("run"), "rerun": b.get("run")}
            compare(without_run(a), without_run(b), f"{tag}:analysis.json", diffs, n)
        else:
            diffs.append({"path": f"({tag} analysis)", "kind": "exit", "rc": r["returncode"], "stderr_tail": r["stderr"][-1500:]})
    a_ok = r10["returncode"] == 0 and r11["returncode"] == 0 and not diffs and all(copied.values())
    shutil.rmtree(WORK, ignore_errors=True)

    sess_diffs = [{"session": s["name"], "rerun": {k: s[k] for k in ("rc", "stats", "causes")},
                   "run13": {"rc": by[s["name"]]["rc"], "stats": stat3(by[s["name"]]["test"]), "causes": by[s["name"]]["causes"]}}
                  for s in pairs if not s["matched"]]
    sess_diffs += [{"session": s["name"], "fields_differing": s["fields_differing"], "rerun_rc": s["rc"], "rerun_causes": s["causes"],
                    "run13_rc": by[s["name"]]["rc"], "run13_causes": by[s["name"]]["causes"]} for s in suite if not s["matched"]]
    rec = {
        "label": "clean rerun", "amendment": "AMENDMENT-10.md and AMENDMENT-11.md", "compared_against": "results/run-13",
        "scope": ("sampled session re-executions (30 of 6,080 pair sessions and the 5 suite sessions of one drawn id) plus the "
                  "two sealed analyses rerun on byte-equal inputs; not a re-execution of all 6,105 sessions"),
        "environment": ("fresh venvs, uv cache off (UV_NO_CACHE=1, --no-cache): environment/a3/.venv-rerun-a10 from "
                        "environment/a3/freeze.txt (uv pip install --no-deps), environment/.venv-rerun-a10 from environment/uv.lock "
                        "(uv sync --frozen); python -B, PYTHONDONTWRITEBYTECODE=1, PYTHONNOUSERSITE=1; pytest cache provider off; "
                        "database off (scripts/a10_profile.py); a fresh hyperlink copy per pair session and per suite target"),
        "versions_in_fresh_venv": vers, "pinned_versions_match": pinned,
        "started": t0, "finished": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "commands": [s["cmd"] for s in steps] + [
            "cd toolkit && PRT_HEAVY_GB=3 python3 -m prt heavy -- python3 validate/rerun_clean_a10.py",
            "mutant: <fresh a3 venv>/bin/python -B validate/a3_mutant_driver.py <copy> <file> <local>",
            "pair session: A10_ARM=<arm> <fresh a3 venv>/bin/python -B -m pytest -p a10_profile -p no:cacheprovider -q -o addopts= "
            "--hypothesis-show-statistics --hypothesis-seed=<row seed> " + IDN,
            "suite session: A10_ARM=default <same command> -rfE " + SUITE_DIR,
            " ".join(cmd10), " ".join(cmd11)],
        "build": {"ok": build_ok, "fresh_freeze_equals_freeze_txt": freeze_match, "steps": steps},
        "sessions": {"drawn_with": (f"rng = random.Random({DRAW_SEED}); rng.sample(sorted names of the valid run-13 default and "
                                    f"override sessions, {N_PAIR}); then rng.choice({INDEXLESS}) for the suite target"),
                     "population": len(names), "drawn_pair": drawn, "drawn_suite_target": suite_id, "workers": WORKERS,
                     "pair": {"n": len(pairs), "matched_count": sum(s["matched"] for s in pairs),
                              "kills": sum(s["rc"] == 1 for s in pairs), "mutant_sessions": sum(bool(s["target"]) for s in pairs),
                              "matched": p_ok, "results": pairs},
                     "suite": {"target": suite_id, "n": len(suite), "matched_count": sum(s["matched"] for s in suite),
                               "matched": s_ok, "results": suite},
                     "matched": p_ok and s_ok},
        "analysis": {"exit_codes": [r10["returncode"], r11["returncode"]],
                     "out": [os.path.relpath(os.path.join(AN_DIR, "analysis.json"), PKG), os.path.relpath(os.path.join(AN11_DIR, "analysis.json"), PKG)],
                     "inputs_copied_byte_equal": copied, "values_compared": n[0], "run_field": run_field, "matched": a_ok},
        "compared": ["pair sessions: exit code, test_hostnames_idn totalcalls, validcount, foundidx (or no statistics block), causes, "
                     "and the written mutant's sha256 against run-meta",
                     "suite sessions: exit code, causes, the sorted failed test ids, and the three statistics of every test",
                     "analysis: every value of results/run-13/analysis.json and results/run-13-a11/analysis.json except the top-level run field"],
        "excluded_fields": ["per-test time and session seconds (times are not compared)", "absolute paths (a fresh copy per session)",
                            "the top-level run field of both analysis files (the sealed scripts write their run-name argument there)"],
        "tolerances": {"sessions": "exact", "analysis": "exact"},
        "matched": p_ok and s_ok and a_ok,
        "differences": sess_diffs + diffs,
    }
    with integrity.open_new(REC) as f:
        json.dump(rec, f, indent=1)
        f.write("\n")
    print(json.dumps({"matched": rec["matched"], "pair_matched": p_ok, "suite_matched": s_ok, "analysis_matched": a_ok,
                      "freeze_match": freeze_match, "pinned": pinned, "suite_target": suite_id, "values_compared": n[0]}))
    return 0 if rec["matched"] else 1


if __name__ == "__main__":
    sys.exit(main())
