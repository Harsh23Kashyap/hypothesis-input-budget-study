"""Run the sealed AMENDMENT-6 analysis (scripts/analyze_amendment6.py) once on a run and keep a gzip receipt of the call.

Usage: python scripts/receipt_analyze_a6.py run-10
Writes results/<run>/analysis.json (through the analysis script), results/receipts/<run>-analysis.json.gz and
results/receipts/<run>-analysis.call.json; refuses to overwrite either receipt file.
"""
import json
import os
import sys
import time

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.path.abspath(os.path.join(PKG, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "toolkit"))
from prt import integrity  # noqa: E402

SWEEP = os.path.join(ROOT, "cache", "src", "ucsd-salad__python-pbt-eval", "mutation-testing", "data", "param_sweep_times_df.csv")


def main(run):
    cmd = [os.path.join(PKG, "environment", ".venv", "bin", "python"), "-B",
           os.path.join(PKG, "scripts", "analyze_amendment6.py"), "--run", run]
    receipt_path = os.path.join(PKG, "results", "receipts", f"{run}-analysis.json.gz")
    run_dir = os.path.join(PKG, "results", run)
    inputs = (SWEEP, os.path.join(run_dir, "sessions.jsonl"), os.path.join(run_dir, "run-meta.json"),
              os.path.join(PKG, "results", "run-9", "sessions.jsonl"), os.path.join(PKG, "results", "run-9", "run-meta.json"),
              os.path.join(PKG, "results", "amendment-5-released-check.json"), os.path.join(PKG, "results", "amendment-6-prior-evidence.json"),
              *(os.path.join(PKG, "results", s) for s in ("freeze.json", "freeze-amendment-1.json", "freeze-amendment-2.json",
                                                         "freeze-amendment-3.json", "freeze-amendment-3-analysis.json",
                                                         "freeze-amendment-4.json", "freeze-amendment-5.json",
                                                         "freeze-amendment-6.json")))
    started = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    r = integrity.run_with_receipt(cmd, receipt_path, cwd=PKG, timeout=7200, inputs=inputs)
    finished = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    with integrity.open_new(os.path.join(PKG, "results", "receipts", f"{run}-analysis.call.json")) as f:
        json.dump({"run": run, "command": cmd, "started": started, "finished": finished,
                   "exit_code": r["returncode"], "timed_out": r["timed_out"], "seconds": r["seconds"],
                   "receipt": os.path.relpath(receipt_path, PKG)}, f, indent=1)
        f.write("\n")
    print(json.dumps({"exit_code": r["returncode"], "seconds": r["seconds"], "stdout_tail": r["stdout"][-1000:],
                      "stderr_tail": r["stderr"][-2000:]}))
    return 0 if r["returncode"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
