"""Clean rerun of the amendment 2 run (AMENDMENT-2.md): scripts/run_amendment2.py again into a new
directory, compared with run-5 under the protocol's rerun tolerance. Written from validate/rerun_clean_a1.py
with the runner, the reference run, the compared files, the record path and the seals changed.

The rerun uses environment/.venv-rerun-a2, built from environment/uv.lock with `uv sync --frozen --no-cache`
(no uv cache), and runs with bytecode caching off (PYTHONDONTWRITEBYTECODE=1, PYTHONPYCACHEPREFIX set to
an empty directory, so no existing __pycache__ is read) and user site-packages off. It calls the sealed
scripts/run_amendment2.py as a subprocess into a new run directory and keeps a gzip receipt.

Protocol rule ("Rerun tolerance"): every point estimate to 1e-9 and every bootstrap interval exactly.
Here: numbers under a bootstrap interval path (ci95, bootstrap, seed_stability, D_ci95, endpoints_by_seed)
must be equal; every other number within 1e-9 absolute; strings, booleans and list lengths equal. Timing
fields are excluded.

Usage: python validate/rerun_clean_a2.py run-6
"""
import gzip
import json
import math
import os
import subprocess
import sys
import time

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.path.abspath(os.path.join(PKG, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "toolkit"))
from prt import integrity  # noqa: E402

DATA = os.path.join(ROOT, "cache", "src", "ucsd-salad__python-pbt-eval", "mutation-testing", "data")
SWEEP = os.path.join(DATA, "param_sweep_times_df.csv")
DETECTIONS = os.path.join(DATA, "tested_detections.csv")
VENV_PY = os.path.join(PKG, "environment", ".venv-rerun-a2", "bin", "python")
FILES = ("primary.json", "secondary.json", "decision.json")
EXACT_KEYS = {"ci95", "bootstrap", "seed_stability", "D_ci95", "endpoints_by_seed", "sbg_ci95", "errors_ci95"}
TOL = 1e-9
TIMING_KEYS = {"t", "seconds"}


def compare(a, b, path, exact, diffs, compared):
    if isinstance(a, dict) and isinstance(b, dict):
        if set(a) != set(b):
            diffs.append({"path": path, "kind": "keys", "run1_only": sorted(set(a) - set(b)), "run2_only": sorted(set(b) - set(a))})
        for k in sorted(set(a) & set(b)):
            compare(a[k], b[k], f"{path}.{k}", exact or k in EXACT_KEYS, diffs, compared)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            diffs.append({"path": path, "kind": "length", "run1": len(a), "run2": len(b)})
        for i, (x, y) in enumerate(zip(a, b)):
            compare(x, y, f"{path}[{i}]", exact, diffs, compared)
    elif isinstance(a, bool) or isinstance(b, bool) or isinstance(a, str) or a is None:
        compared["other"] += 1
        if a != b:
            diffs.append({"path": path, "kind": "value", "run1": a, "run2": b})
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)):
        if exact:
            compared["exact"] += 1
            ok = a == b or (isinstance(a, float) and math.isnan(a) and math.isnan(b))
        else:
            compared["tol"] += 1
            ok = abs(a - b) <= TOL or (math.isnan(a) and math.isnan(b))
        if not ok:
            diffs.append({"path": path, "kind": "number", "exact": exact, "run1": a, "run2": b, "abs_diff": abs(a - b)})
    else:
        diffs.append({"path": path, "kind": "type", "run1": repr(a)[:80], "run2": repr(b)[:80]})


def main(run):
    out_dir = os.path.join(PKG, "results", run)
    rec_path = os.path.join(PKG, "results", "amendment-2-rerun.json")
    if os.path.exists(out_dir) or os.path.exists(rec_path):
        sys.exit(f"refusing to overwrite {out_dir} or {rec_path}")
    pycache = os.path.join(PKG, "validate", f".pycache-{run}-unused")
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON") and k not in ("VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT")}
    env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1", PYTHONPYCACHEPREFIX=pycache)
    cmd = [VENV_PY, "-B", os.path.join(PKG, "scripts", "run_amendment2.py"), "--package", PKG, "--run", run,
           "--sweep", SWEEP]
    receipt_path = os.path.join(PKG, "results", "receipts", f"{run}.json.gz")
    started = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    r = integrity.run_with_receipt(cmd, receipt_path, cwd=PKG, timeout=3 * 3600, env=env,
                                   inputs=(SWEEP, os.path.join(PKG, "results", "freeze.json"),
                                           os.path.join(PKG, "results", "freeze-amendment-1.json"),
                                           os.path.join(PKG, "results", "freeze-amendment-2.json")))
    finished = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    diffs, compared = [], {"exact": 0, "tol": 0, "other": 0}
    if r["returncode"] == 0:
        for name in FILES:
            with open(os.path.join(PKG, "results", "run-5", name)) as f:
                a = json.load(f)
            with open(os.path.join(out_dir, name)) as f:
                b = json.load(f)
            compare(a, b, name, False, diffs, compared)
        steps = []
        for rn in ("run-5", run):
            with open(os.path.join(PKG, "results", rn, "progress.jsonl")) as f:
                steps.append([{k: v for k, v in json.loads(line).items() if k not in TIMING_KEYS} for line in f])
        compare(steps[0], steps[1], "progress.jsonl", False, diffs, compared)
        with open(os.path.join(PKG, "results", "run-5", "run-meta.json")) as f:
            m1 = {k: v for k, v in json.load(f).items() if k not in TIMING_KEYS}
        with open(os.path.join(out_dir, "run-meta.json")) as f:
            m2 = {k: v for k, v in json.load(f).items() if k not in TIMING_KEYS}
        compare(m1, m2, "run-meta.json", False, diffs, compared)
    else:
        diffs.append({"path": "(run)", "kind": "exit", "returncode": r["returncode"], "stderr_tail": r["stderr"][-2000:]})
    rec = {
        "label": "clean rerun",
        "run": run, "compared_against": "run-5", "amendment": "AMENDMENT-2.md",
        "environment": "fresh venv environment/.venv-rerun-a2 from environment/uv.lock (uv sync --frozen --no-cache, UV_NO_CACHE=1); "
                       "python -B with PYTHONDONTWRITEBYTECODE=1, PYTHONPYCACHEPREFIX pointed at an empty directory, PYTHONNOUSERSITE=1",
        "commands": [
            "cd environment && UV_NO_CACHE=1 UV_PROJECT_ENVIRONMENT=<pkg>/environment/.venv-rerun-a2 uv sync --frozen --no-cache --python 3.12",
            "python3 <pkg>/validate/rerun_clean_a2.py " + run + " (detached, direct: CPU-only numpy, single process)",
            " ".join(cmd),
        ],
        "started": started, "finished": finished, "exit_code": r["returncode"], "seconds": r["seconds"],
        "receipt": os.path.relpath(receipt_path, PKG),
        "compared": [f"results/{run}/{n} vs results/run-5/{n} (every field)" for n in FILES]
                    + ["progress.jsonl step records", "run-meta.json (versions, smoke flag)"],
        "fields_compared": compared,
        "excluded_fields": ["run-meta.json seconds", "progress.jsonl t and seconds"],
        "tolerances": {"bootstrap intervals (paths under ci95, bootstrap, seed_stability)": "exact",
                       "other numbers": f"absolute {TOL}", "strings, booleans, keys, list lengths": "exact"},
        "matched": r["returncode"] == 0 and not diffs,
        "differences": diffs,
    }
    with integrity.open_new(rec_path) as f:
        json.dump(rec, f, indent=1)
        f.write("\n")
    print(json.dumps({"matched": rec["matched"], "fields": compared, "n_differences": len(diffs), "seconds": r["seconds"]}))
    return 0 if rec["matched"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
