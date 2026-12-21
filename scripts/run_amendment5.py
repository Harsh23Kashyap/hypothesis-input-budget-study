"""AMENDMENT-5 runner: same-seed pairs of unmutated and mutated hyperlink for test_hostnames_idn.

Usage: python -B scripts/run_amendment5.py --run run-9 [--seeds 20] [--workers 6]
For each of hyperlink's 75 released ids and each pair index j = 1..20, one session on unmutated hyperlink and one
on the mutant, both with the seed of (id, j). Same pinned environment, plugin and session command as AMENDMENT-3
and AMENDMENT-4 (src/pbt_a3.py, scripts/a3_profile.py: 500 inputs, database None, deadline None, filter_too_much and
too_slow suppressed); only the one PBT node id runs. One gzip receipt per pytest session, one JSON line per session.
Refuses an existing run directory and checks every seal before any session starts.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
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
         "results/freeze-amendment-4.json", "results/freeze-amendment-5.json"]
_local = threading.local()
_lock = threading.Lock()


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def pair_seed(mutation, j):
    """Hypothesis seed shared by the unmutated and the mutant session of pair (mutation, j)."""
    return int(hashlib.sha256(f"amendment-5:{PROJECT}:idn-pair:{mutation}:{j}".encode()).hexdigest()[:12], 16)


def build_jobs(ids, seeds):
    """Seed-major order (all ids for j = 1, then j = 2, ...), unmutated session first in each pair."""
    jobs = []
    for j in range(1, seeds + 1):
        for m in ids:
            s = pair_seed(m, j)
            for arm in ("wt", "mutant"):
                jobs.append({"arm": arm, "mutation": m, "pair": j, "seed": s, "name": f"{arm}-m{m:05d}-j{j:02d}"})
    return jobs


def workdir(work_root):
    if not hasattr(_local, "wd"):
        _local.wd = a3.make_workdir(PROJECT, os.path.join(work_root, f"t{threading.get_ident()}-{time.time_ns()}", PROJECT))
    return _local.wd


def run_session(job, ctx):
    row = dict(job)
    target = None
    try:
        wd = workdir(ctx["work_root"])
        test_file = os.path.join(wd, IDN.split("::")[0])
        if job["arm"] == "mutant":
            rel, source = ctx["mutants"][job["mutation"]]
            target = os.path.join(wd, rel)
            with open(target, "w") as f:
                f.write(source)
            row["file"] = rel
        receipt_path = os.path.join(ctx["receipts"], job["name"] + ".json.gz")
        r = integrity.run_with_receipt(a3.session_cmd([IDN], job["seed"]), receipt_path, cwd=wd,
                                       timeout=a3.SESSION_TIMEOUT, env=a3.session_env(PROJECT, wd),
                                       inputs=(test_file,) + ((target,) if target else ()))
        stats = a3.parse_stats(r["stdout"]).get(IDN)
        row.update({"rc": r["returncode"], "timed_out": r["timed_out"], "seconds": r["seconds"],
                    "receipt": os.path.relpath(receipt_path, PKG), "test": stats, "missing": stats is None,
                    "found_at": None if stats is None or stats["foundidx"] is None else stats["foundidx"] + 1})
    except Exception:
        row["error"] = traceback.format_exc()[-3000:]
    finally:
        if target:
            shutil.copyfile(os.path.join(a3.PROJECTS[PROJECT]["tree"], ctx["mutants"][job["mutation"]][0]), target)
    return row


def venv_versions():
    code = "import idna, hypothesis, sys; print(idna.__version__); print(hypothesis.__version__); print(sys.version.split()[0])"
    out = subprocess.run([a3.VENV_PY, "-c", code], capture_output=True, text=True, timeout=120, env={"PATH": "/usr/bin:/bin"})
    idna_v, hyp_v, py_v = out.stdout.split()
    return {"idna": idna_v, "hypothesis": hyp_v, "python": py_v}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--seeds", type=int, default=20)
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    if args.workers > 6:
        sys.exit("at most 6 worker processes (AMENDMENT-5)")
    if args.seeds != 20:
        sys.exit("AMENDMENT-5 fixes 20 seeds per mutant")
    run_dir = os.path.join(PKG, "results", args.run)
    if os.path.exists(run_dir):
        sys.exit(f"refusing to overwrite {run_dir}")
    for seal in SEALS:
        changed = integrity.check_seal(PKG, seal) if os.path.exists(os.path.join(PKG, seal)) else [f"missing seal {seal}"]
        if changed:
            sys.exit(f"seal check failed for {seal}: {changed}")
    if IDN not in a3.sweep_tests(PROJECT):
        sys.exit("test_hostnames_idn is not a released hyperlink PBT")
    versions = venv_versions()
    if versions["idna"] != "2.10":
        sys.exit(f"expected idna 2.10 in the pinned venv, found {versions['idna']}")

    tree = a3.PROJECTS[PROJECT]["tree"]
    mappings = a3.project_mappings(PROJECT)
    if len(mappings) != 1:
        sys.exit(f"hyperlink: expected one mapping, found {len(mappings)}")
    mapping = mappings[0]["mapping"]
    ids = a3.sweep_ids(PROJECT)
    if len(ids) != 75 or set(ids) != set(mapping):
        sys.exit("expected the 75 released hyperlink ids in the mapping")
    per_file = {}
    mutants = {}
    for m in ids:
        rel, local = mapping[m]
        if rel not in per_file:
            per_file[rel] = a3.list_file_mutants(tree, rel)
        mutants[m] = (rel, a3.mutated_source(tree, rel, per_file[rel][local]))

    os.makedirs(run_dir)
    receipts = os.path.join(PKG, "results", "receipts", args.run)
    os.makedirs(receipts)
    work_root = os.path.join(PKG, "private", "scratch", "a5", f"work-{args.run}")
    os.makedirs(work_root)
    ctx = {"work_root": work_root, "receipts": receipts, "mutants": mutants}
    sessions_path, progress_path = os.path.join(run_dir, "sessions.jsonl"), os.path.join(run_dir, "progress.jsonl")
    for path in (sessions_path, progress_path):
        integrity.open_new(path).close()
    jobs = build_jobs(ids, args.seeds)
    meta = {"amendment": 5, "run": args.run, "started": now(), "seeds": args.seeds, "workers": args.workers,
            "mutations": ids, "pairs": len(ids) * args.seeds, "sessions": len(jobs), "test": IDN,
            "python": a3.VENV_PY, "versions": versions, "session_timeout_s": a3.SESSION_TIMEOUT,
            "seed_rule": "int(sha256('amendment-5:hyperlink:idn-pair:<mutation>:<j>')[:12], 16), j = 1..20, shared by both arms",
            "profile": "scripts/a3_profile.py (max_examples 500, database None, deadline None, filter_too_much and too_slow suppressed)",
            "freeze_txt_sha256": integrity.sha256_file(os.path.join(PKG, "environment", "a3", "freeze.txt")),
            "sweep_sha256": integrity.sha256_file(a3.SWEEP_CSV),
            "tree": {"commit": a3.PROJECTS[PROJECT]["commit"], "sha256": a3.tree_sha256(tree)},
            "mutant_source_sha256": {str(m): hashlib.sha256(s.encode()).hexdigest() for m, (_, s) in mutants.items()},
            "command_example": a3.session_cmd([IDN], pair_seed(ids[0], 1))}
    with integrity.open_new(os.path.join(run_dir, "run-meta.json")) as f:
        json.dump(meta, f, indent=1)
    print(json.dumps({"started": meta["started"], "run": args.run, "sessions": len(jobs)}), flush=True)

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
           "failures": {arm: sum(1 for r in rows if r["arm"] == arm and r.get("found_at") is not None) for arm in ("wt", "mutant")}}
    with integrity.open_new(os.path.join(run_dir, "run-end.json")) as f:
        json.dump(end, f, indent=1)
    shutil.rmtree(work_root, ignore_errors=True)
    print(json.dumps(end), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
