"""AMENDMENT-10 runner: test_hostnames_idn on the 75 released hyperlink mutants under the fork's defaults and under
the study's overrides, same-seed paired against unmutated hyperlink, plus a small whole-suite arm for the 4 ids
that the released sweep marks Killed without a test_hostnames_idn find index.

Usage: python -B scripts/run_amendment10.py --run run-13 [--workers 6]
Pair arms default and override: for target 0 (unmutated) and each of the 75 ids, N_PAIRS sessions with run-8's
seeds 1..N_PAIRS (--hypothesis-seed), so session j of every target and both arms shares one seed.
Suite arm (defaults only): the whole src/hyperlink/test directory, the authors' mutmut runner scope, for target 0
and ids 109, 146, 508, 605, seeds 1..N_SUITE. One job is one (arm, target); it runs its sessions one after the
other in one private hyperlink copy. One gzip receipt per session, one JSON line per session, progress lines.
Refuses an existing run directory and checks every seal first.
"""
import argparse
import hashlib
import json
import os
import re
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
SUITE_DIR = "src/hyperlink/test"
INDEXLESS = (109, 146, 508, 605)
SEALS = ["results/freeze.json", "results/freeze-amendment-1.json", "results/freeze-amendment-2.json",
         "results/freeze-amendment-3.json", "results/freeze-amendment-3-analysis.json",
         "results/freeze-amendment-4.json", "results/freeze-amendment-5.json", "results/freeze-amendment-6.json",
         "results/freeze-amendment-7.json", "results/freeze-amendment-8.json", "results/freeze-amendment-9.json",
         "results/freeze-amendment-10.json"]
PAIR_ARMS = ("default", "override")
N_PAIRS = 40
N_SUITE = 5
CAUSES = ("Domain too long", "FailedHealthCheck", "DeadlineExceeded", "Flaky", "Unsatisfiable")
FAILED_LINE = re.compile(r"^(FAILED|ERROR) (\S+)", re.M)
_lock = threading.Lock()


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def seed(j):
    """run-8's seed rule (AMENDMENT-4): session j of every target and arm uses run-8 session j's seed."""
    return int(hashlib.sha256(f"amendment-4:{PROJECT}:idn-baseline:{j}".encode()).hexdigest()[:12], 16)


def command(s, suite=False):
    cmd = [a3.VENV_PY, "-B", "-m", "pytest", "-p", "a10_profile", "-p", "no:cacheprovider", "-q", "-o", "addopts=",
           "--hypothesis-show-statistics", f"--hypothesis-seed={s}"]
    return cmd + (["-rfE", SUITE_DIR] if suite else [IDN])


def causes(stdout):
    return [c for c in CAUSES if c in stdout]


def run_job(arm, target, n, suite, ctx):
    tag = f"{'suite' if suite else arm}-t{target:05d}"
    wd = os.path.join(ctx["work_root"], tag, PROJECT)
    a3.make_workdir(PROJECT, wd)
    rel = target_path = None
    if target:
        rel, source = ctx["mutants"][target]
        target_path = os.path.join(wd, rel)
        with open(target_path, "w") as f:
            f.write(source)
    rows = []
    try:
        for j in range(1, n + 1):
            name = f"{tag}-s{j:02d}"
            row = {"arm": "suite" if suite else arm, "target": target, "j": j, "seed": seed(j), "name": name,
                   "file": rel}
            try:
                env = a3.session_env(PROJECT, wd)
                env["A10_ARM"] = arm
                inputs = (os.path.join(wd, IDN.split("::")[0]),) + ((target_path,) if target_path else ())
                receipt_path = os.path.join(ctx["receipts"], name + ".json.gz")
                r = integrity.run_with_receipt(command(row["seed"], suite), receipt_path, cwd=wd,
                                               timeout=a3.SESSION_TIMEOUT, env=env, inputs=inputs)
                stats = a3.parse_stats(r["stdout"])
                row.update({"rc": r["returncode"], "timed_out": r["timed_out"], "seconds": r["seconds"],
                            "receipt": os.path.relpath(receipt_path, PKG), "causes": causes(r["stdout"])})
                if suite:
                    row["failed"] = sorted({m.group(2) for m in FAILED_LINE.finditer(r["stdout"])})
                    row["stats"] = stats
                else:
                    t = stats.get(IDN)
                    row.update({"test": t, "missing": t is None,
                                "found_at": None if t is None or t["foundidx"] is None else t["foundidx"] + 1})
            except Exception:
                row["error"] = traceback.format_exc()[-3000:]
            rows.append(row)
            with _lock:
                integrity.append_progress(ctx["progress"], {"t": now(), "last": name, "rc": row.get("rc"),
                                                            "error": "error" in row})
    finally:
        shutil.rmtree(os.path.dirname(wd), ignore_errors=True)
    return rows


def venv_versions():
    code = "import idna, hypothesis, sys; print(idna.__version__); print(hypothesis.__version__); print(sys.version.split()[0])"
    out = subprocess.run([a3.VENV_PY, "-c", code], capture_output=True, text=True, timeout=120, env={"PATH": "/usr/bin:/bin"})
    idna_v, hyp_v, py_v = out.stdout.split()
    return {"idna": idna_v, "hypothesis": hyp_v, "python": py_v}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    if args.workers > 6:
        sys.exit("at most 6 worker processes (AMENDMENT-10)")
    run_dir = os.path.join(PKG, "results", args.run)
    if os.path.exists(run_dir):
        sys.exit(f"refusing to overwrite {run_dir}")
    for s in SEALS:
        changed = integrity.check_seal(PKG, s) if os.path.exists(os.path.join(PKG, s)) else [f"missing seal {s}"]
        if changed:
            sys.exit(f"seal check failed for {s}: {changed}")
    versions = venv_versions()
    if versions["idna"] != "2.10":
        sys.exit(f"expected idna 2.10 in the pinned venv, found {versions['idna']}")
    tree = a3.PROJECTS[PROJECT]["tree"]
    mappings = a3.project_mappings(PROJECT)
    if len(mappings) != 1:
        sys.exit(f"hyperlink: expected one mapping, found {len(mappings)}")
    mapping = mappings[0]["mapping"]
    ids = sorted(a3.sweep_ids(PROJECT))
    if len(ids) != 75 or set(ids) != set(mapping) or not set(INDEXLESS) <= set(ids):
        sys.exit("expected the 75 released hyperlink ids in the mapping")
    per_file, mutants = {}, {}
    for m in ids:
        rel, local = mapping[m]
        if rel not in per_file:
            per_file[rel] = a3.list_file_mutants(tree, rel)
        mutants[m] = (rel, a3.mutated_source(tree, rel, per_file[rel][local]))

    os.makedirs(run_dir)
    receipts = os.path.join(PKG, "results", "receipts", args.run)
    os.makedirs(receipts)
    work_root = os.path.join(PKG, "private", "scratch", "a10", f"work-{args.run}")
    os.makedirs(work_root)
    sessions_path, progress_path = os.path.join(run_dir, "sessions.jsonl"), os.path.join(run_dir, "progress.jsonl")
    for path in (sessions_path, progress_path):
        integrity.open_new(path).close()
    ctx = {"work_root": work_root, "receipts": receipts, "mutants": mutants, "progress": progress_path}
    meta = {"amendment": 10, "run": args.run, "started": now(), "workers": args.workers, "test": IDN,
            "suite_dir": SUITE_DIR, "pair_arms": list(PAIR_ARMS), "pairs_per_target": N_PAIRS,
            "suite_targets": [0, *INDEXLESS], "suite_sessions_per_target": N_SUITE, "mutations": ids,
            "python": a3.VENV_PY, "versions": versions, "session_timeout_s": a3.SESSION_TIMEOUT,
            "seed_rule": "run-8's: int(sha256('amendment-4:hyperlink:idn-baseline:<j>')[:12], 16), j = 1..40",
            "profile": "scripts/a10_profile.py",
            "freeze_txt_sha256": integrity.sha256_file(os.path.join(PKG, "environment", "a3", "freeze.txt")),
            "sweep_sha256": integrity.sha256_file(a3.SWEEP_CSV),
            "tree": {"commit": a3.PROJECTS[PROJECT]["commit"], "sha256": a3.tree_sha256(tree)},
            "mutant_source_sha256": {str(m): hashlib.sha256(s.encode()).hexdigest() for m, (_, s) in mutants.items()},
            "command_pair_example": command(seed(1)), "command_suite_example": command(seed(1), suite=True)}
    with integrity.open_new(os.path.join(run_dir, "run-meta.json")) as f:
        json.dump(meta, f, indent=1)
    print(json.dumps({"started": meta["started"], "run": args.run}), flush=True)

    jobs = [("default", t, N_SUITE, True) for t in (0, *INDEXLESS)]
    jobs += [(arm, t, N_PAIRS, False) for t in [0, *ids] for arm in PAIR_ARMS]
    rows = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(run_job, arm, t, n, suite, ctx) for arm, t, n, suite in jobs]
        for fut in as_completed(futs):
            out = fut.result()
            with _lock:
                for row in out:
                    rows.append(row)
                    integrity.append_progress(sessions_path, row)
    arms = ("suite",) + PAIR_ARMS
    end = {"finished": now(), "sessions": len(rows), "errors": sum("error" in r for r in rows),
           "timed_out": sum(bool(r.get("timed_out")) for r in rows),
           "missing_stats": {arm: sum(1 for r in rows if r["arm"] == arm and r.get("missing")) for arm in PAIR_ARMS},
           "rc_counts": {f"{arm}:{k}": sum(1 for r in rows if r["arm"] == arm and r.get("rc") == k)
                         for arm in arms for k in sorted({r.get("rc") for r in rows if r["arm"] == arm}, key=str)}}
    with integrity.open_new(os.path.join(run_dir, "run-end.json")) as f:
        json.dump(end, f, indent=1)
    shutil.rmtree(work_root, ignore_errors=True)
    print(json.dumps(end), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
