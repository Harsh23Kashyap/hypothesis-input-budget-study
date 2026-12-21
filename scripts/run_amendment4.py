"""AMENDMENT-4 runner: baseline sessions of hyperlink's test_hostnames_idn on unmutated hyperlink.

Usage: python -B scripts/run_amendment4.py --run run-8 [--sessions 400] [--workers 6]
Same pinned environment, plugin and session command as AMENDMENT-3 (src/pbt_a3.py, scripts/a3_profile.py:
500 inputs, database None, deadline None); only the one PBT node id runs; no mutant is written.
One gzip receipt per pytest session (results/receipts/<run>/), one JSON line per session
(results/<run>/sessions.jsonl) and progress lines. Refuses an existing run directory and checks
every seal before any session starts.
"""
import argparse
import hashlib
import json
import os
import shutil
import sys
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.path.abspath(os.path.join(PKG, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "toolkit"))
sys.path.insert(0, os.path.join(PKG, "src"))
from prt import integrity  # noqa: E402
import pbt_a3 as a3  # noqa: E402

PROJECT = "hyperlink"
IDN = "src/hyperlink/test/test_hypothesis.py::TestHypothesisStrategies::test_hostnames_idn"
SEALS = ["results/freeze.json", "results/freeze-amendment-1.json", "results/freeze-amendment-2.json",
         "results/freeze-amendment-3.json", "results/freeze-amendment-3-analysis.json",
         "results/freeze-amendment-4.json"]
_local = threading.local()
_lock = threading.Lock()


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def session_seed(i):
    """Hypothesis seed of baseline session i (1-based): fixed, distinct from every AMENDMENT-3 seed rule."""
    return int(hashlib.sha256(f"amendment-4:{PROJECT}:idn-baseline:{i}".encode()).hexdigest()[:12], 16)


def workdir(work_root):
    if not hasattr(_local, "wd"):
        _local.wd = a3.make_workdir(PROJECT, os.path.join(work_root, f"t{threading.get_ident()}-{time.time_ns()}", PROJECT))
    return _local.wd


def run_session(job, ctx):
    row = dict(job)
    try:
        wd = workdir(ctx["work_root"])
        test_file = os.path.join(wd, IDN.split("::")[0])
        receipt_path = os.path.join(ctx["receipts"], job["name"] + ".json.gz")
        r = integrity.run_with_receipt(a3.session_cmd([IDN], job["seed"]), receipt_path, cwd=wd,
                                       timeout=a3.SESSION_TIMEOUT, env=a3.session_env(PROJECT, wd), inputs=(test_file,))
        stats = a3.parse_stats(r["stdout"]).get(IDN)
        row.update({"rc": r["returncode"], "timed_out": r["timed_out"], "seconds": r["seconds"],
                    "receipt": os.path.relpath(receipt_path, PKG), "test": stats, "missing": stats is None,
                    "found_at": None if stats is None or stats["foundidx"] is None else stats["foundidx"] + 1})
    except Exception:
        row["error"] = traceback.format_exc()[-3000:]
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--sessions", type=int, default=400)
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    if args.workers > 6:
        sys.exit("at most 6 worker processes (AMENDMENT-4)")
    if args.sessions < 200:
        sys.exit("at least 200 sessions (AMENDMENT-4)")
    run_dir = os.path.join(PKG, "results", args.run)
    if os.path.exists(run_dir):
        sys.exit(f"refusing to overwrite {run_dir}")
    for seal in SEALS:
        changed = integrity.check_seal(PKG, seal) if os.path.exists(os.path.join(PKG, seal)) else [f"missing seal {seal}"]
        if changed:
            sys.exit(f"seal check failed for {seal}: {changed}")
    if IDN not in a3.sweep_tests(PROJECT):
        sys.exit("test_hostnames_idn is not a released hyperlink PBT")
    os.makedirs(run_dir)
    receipts = os.path.join(PKG, "results", "receipts", args.run)
    os.makedirs(receipts)
    work_root = os.path.join(PKG, "private", "scratch", "a4", f"work-{args.run}")
    os.makedirs(work_root)
    ctx = {"work_root": work_root, "receipts": receipts}
    sessions_path, progress_path = os.path.join(run_dir, "sessions.jsonl"), os.path.join(run_dir, "progress.jsonl")
    for path in (sessions_path, progress_path):
        integrity.open_new(path).close()
    tree = a3.PROJECTS[PROJECT]["tree"]
    meta = {"amendment": 4, "run": args.run, "started": now(), "sessions": args.sessions, "workers": args.workers,
            "test": IDN, "python": a3.VENV_PY, "session_timeout_s": a3.SESSION_TIMEOUT,
            "seed_rule": "int(sha256('amendment-4:hyperlink:idn-baseline:<i>')[:12], 16), i = 1..N",
            "profile": "scripts/a3_profile.py (max_examples 500, database None, deadline None)",
            "freeze_txt_sha256": integrity.sha256_file(os.path.join(PKG, "environment", "a3", "freeze.txt")),
            "tree": {"commit": a3.PROJECTS[PROJECT]["commit"], "sha256": a3.tree_sha256(tree)},
            "command_example": a3.session_cmd([IDN], session_seed(1))}
    with integrity.open_new(os.path.join(run_dir, "run-meta.json")) as f:
        json.dump(meta, f, indent=1)
    print(json.dumps({"started": meta["started"], "run": args.run}), flush=True)

    jobs = [{"phase": "idn-baseline", "index": i, "seed": session_seed(i), "name": f"idn-baseline-{i:04d}"}
            for i in range(1, args.sessions + 1)]
    rows, done, t0 = [], 0, time.time()
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for fut in as_completed([pool.submit(run_session, j, ctx) for j in jobs]):
            row = fut.result()
            rows.append(row)
            done += 1
            with _lock:
                integrity.append_progress(sessions_path, row)
                integrity.append_progress(progress_path, {"t": now(), "done": done, "total": len(jobs),
                                                          "elapsed_s": round(time.time() - t0, 1), "last": row["name"],
                                                          "rc": row.get("rc"), "error": "error" in row})
    end = {"finished": now(), "sessions": len(rows), "errors": sum("error" in r for r in rows),
           "timed_out": sum(bool(r.get("timed_out")) for r in rows), "missing_stats": sum(bool(r.get("missing")) for r in rows),
           "rc_counts": {str(k): sum(1 for r in rows if r.get("rc") == k) for k in sorted({r.get("rc") for r in rows}, key=str)},
           "failures": sum(1 for r in rows if r.get("found_at") is not None)}
    with integrity.open_new(os.path.join(run_dir, "run-end.json")) as f:
        json.dump(end, f, indent=1)
    shutil.rmtree(work_root, ignore_errors=True)
    print(json.dumps(end), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
