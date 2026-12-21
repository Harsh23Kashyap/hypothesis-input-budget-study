"""Run the amendment 2 study (scripts/run_amendment2.py) once and keep a gzip receipt of the call.

Usage: python scripts/receipt_run_a2.py <run-name>
Writes results/receipts/<run-name>.json.gz (refuses to overwrite) and results/receipts/<run-name>.call.json.
"""
import json
import os
import sys
import time

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.path.abspath(os.path.join(PKG, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "toolkit"))
from prt import integrity  # noqa: E402

DATA = os.path.join(ROOT, "cache", "src", "ucsd-salad__python-pbt-eval", "mutation-testing", "data")
SWEEP = os.path.join(DATA, "param_sweep_times_df.csv")


def main(run):
    cmd = [os.path.join(PKG, "environment", ".venv", "bin", "python"), os.path.join(PKG, "scripts", "run_amendment2.py"),
           "--package", PKG, "--run", run, "--sweep", SWEEP]
    receipt_path = os.path.join(PKG, "results", "receipts", f"{run}.json.gz")
    started = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    r = integrity.run_with_receipt(cmd, receipt_path, cwd=PKG, timeout=6 * 3600,
                                   inputs=(SWEEP, os.path.join(PKG, "results", "freeze.json"),
                                           os.path.join(PKG, "results", "freeze-amendment-1.json"),
                                           os.path.join(PKG, "results", "freeze-amendment-2.json")))
    finished = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    with integrity.open_new(os.path.join(PKG, "results", "receipts", f"{run}.call.json")) as f:
        json.dump({"run": run, "command": cmd, "started": started, "finished": finished,
                   "exit_code": r["returncode"], "timed_out": r["timed_out"], "seconds": r["seconds"],
                   "receipt": os.path.relpath(receipt_path, PKG)}, f, indent=1)
        f.write("\n")
    print(json.dumps({"exit_code": r["returncode"], "seconds": r["seconds"], "stderr_tail": r["stderr"][-2000:]}))
    return 0 if r["returncode"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
