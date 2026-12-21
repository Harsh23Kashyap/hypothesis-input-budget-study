"""AMENDMENT-8 runner: test_hostnames_idn under the fork's default health checks and deadline, and in chains of
the 75 hyperlink mutants that share one example database.

Usage: python -B scripts/run_amendment8.py --run run-12 [--workers 6]
Arm default: 400 sessions on unmutated hyperlink with run-8's seeds (--hypothesis-seed), database off, the fork's
default deadline and health checks (scripts/a8_profile.py, A8_ARM=default).
Chain arms seeded_nodb, shareddb, shareddb_reuse: 10 chains each; a chain runs the 75 released ids in ascending
id order, one session per mutant, sequentially, in one private hyperlink copy; shareddb and shareddb_reuse chains
share one fresh directory database per chain. Seeds come through A8_SEED (the fork ignores the database under
--hypothesis-seed) and are the same for the three chain arms. One gzip receipt per session, one JSON line per
session, progress lines. Refuses an existing run directory and checks every seal first.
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
         "results/freeze-amendment-4.json", "results/freeze-amendment-5.json", "results/freeze-amendment-6.json",
         "results/freeze-amendment-7.json", "results/freeze-amendment-8.json"]
CHAIN_ARMS = ("seeded_nodb", "shareddb", "shareddb_reuse")
N_DEFAULT = 400
N_CHAINS = 10
CAUSES = ("Domain too long", "FailedHealthCheck", "DeadlineExceeded", "Flaky")
_lock = threading.Lock()


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def default_seed(i):
    """run-8's seed rule (AMENDMENT-4), so each default session pairs with run-8 session i."""
    return int(hashlib.sha256(f"amendment-4:{PROJECT}:idn-baseline:{i}".encode()).hexdigest()[:12], 16)


def chain_seed(chain, mutation):
    """A8_SEED of one chain session; the same for the three chain arms."""
    return int(hashlib.sha256(f"amendment-8:{PROJECT}:chain:{chain}:{mutation}".encode()).hexdigest()[:12], 16)


def command(seed=None):
    cmd = [c for c in a3.session_cmd([IDN], 0) if not c.startswith("--hypothesis-seed")]
    cmd[cmd.index("a3_profile")] = "a8_profile"
    if seed is not None:
        cmd.insert(len(cmd) - 1, f"--hypothesis-seed={seed}")
    return cmd


def causes(stdout):
    return [c for c in CAUSES if c in stdout]


def one_session(name, cmd, wd, env, receipts, inputs):
    receipt_path = os.path.join(receipts, name + ".json.gz")
    r = integrity.run_with_receipt(cmd, receipt_path, cwd=wd, timeout=a3.SESSION_TIMEOUT, env=env, inputs=inputs)
    stats = a3.parse_stats(r["stdout"]).get(IDN)
    return {"rc": r["returncode"], "timed_out": r["timed_out"], "seconds": r["seconds"],
            "receipt": os.path.relpath(receipt_path, PKG), "test": stats, "missing": stats is None,
            "causes": causes(r["stdout"]),
            "found_at": None if stats is None or stats["foundidx"] is None else stats["foundidx"] + 1}


def run_default(i, ctx):
    row = {"arm": "default", "index": i, "seed": default_seed(i), "name": f"default-{i:04d}"}
    try:
        wd = os.path.join(ctx["work_root"], f"default-{i:04d}", PROJECT)
        a3.make_workdir(PROJECT, wd)
        env = a3.session_env(PROJECT, wd)
        env["A8_ARM"] = "default"
        row.update(one_session(row["name"], command(row["seed"]), wd, env, ctx["receipts"],
                               (os.path.join(wd, IDN.split("::")[0]),)))
        shutil.rmtree(os.path.dirname(wd), ignore_errors=True)
    except Exception:
        row["error"] = traceback.format_exc()[-3000:]
    return [row]


def run_chain(arm, chain, ctx):
    rows = []
    wd = os.path.join(ctx["work_root"], f"{arm}-c{chain:02d}", PROJECT)
    db = os.path.join(ctx["work_root"], f"{arm}-c{chain:02d}", "examples")
    a3.make_workdir(PROJECT, wd)
    for pos, m in enumerate(ctx["ids"], start=1):
        row = {"arm": arm, "chain": chain, "position": pos, "mutation": m, "seed": chain_seed(chain, m),
               "name": f"{arm}-c{chain:02d}-p{pos:02d}-m{m:05d}"}
        rel, source = ctx["mutants"][m]
        target = os.path.join(wd, rel)
        try:
            with open(target, "w") as f:
                f.write(source)
            env = a3.session_env(PROJECT, wd)
            env.update({"A8_ARM": "shareddb" if arm == "seeded_nodb" else arm, "A8_SEED": str(row["seed"])})
            if arm == "seeded_nodb":
                env["A8_DB"] = os.path.join(ctx["work_root"], f"{arm}-c{chain:02d}", f"throwaway-{pos:02d}")
            else:
                env["A8_DB"] = db
            row["db_entries_before"] = sum(len(fs) for _, _, fs in os.walk(db)) if os.path.exists(db) else 0
            row["file"] = rel
            row.update(one_session(row["name"], command(), wd, env, ctx["receipts"],
                                   (os.path.join(wd, IDN.split("::")[0]), target)))
            if arm == "seeded_nodb":
                shutil.rmtree(env["A8_DB"], ignore_errors=True)
        except Exception:
            row["error"] = traceback.format_exc()[-3000:]
        finally:
            shutil.copyfile(os.path.join(a3.PROJECTS[PROJECT]["tree"], rel), target)
        rows.append(row)
        with _lock:
            integrity.append_progress(ctx["progress"], {"t": now(), "last": row["name"], "rc": row.get("rc"),
                                                        "error": "error" in row})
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
        sys.exit("at most 6 worker processes (AMENDMENT-8)")
    run_dir = os.path.join(PKG, "results", args.run)
    if os.path.exists(run_dir):
        sys.exit(f"refusing to overwrite {run_dir}")
    for seal in SEALS:
        changed = integrity.check_seal(PKG, seal) if os.path.exists(os.path.join(PKG, seal)) else [f"missing seal {seal}"]
        if changed:
            sys.exit(f"seal check failed for {seal}: {changed}")
    versions = venv_versions()
    if versions["idna"] != "2.10":
        sys.exit(f"expected idna 2.10 in the pinned venv, found {versions['idna']}")
    tree = a3.PROJECTS[PROJECT]["tree"]
    mappings = a3.project_mappings(PROJECT)
    if len(mappings) != 1:
        sys.exit(f"hyperlink: expected one mapping, found {len(mappings)}")
    mapping = mappings[0]["mapping"]
    ids = sorted(a3.sweep_ids(PROJECT))
    if len(ids) != 75 or set(ids) != set(mapping):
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
    work_root = os.path.join(PKG, "private", "scratch", "a8", f"work-{args.run}")
    os.makedirs(work_root)
    sessions_path, progress_path = os.path.join(run_dir, "sessions.jsonl"), os.path.join(run_dir, "progress.jsonl")
    for path in (sessions_path, progress_path):
        integrity.open_new(path).close()
    ctx = {"work_root": work_root, "receipts": receipts, "ids": ids, "mutants": mutants, "progress": progress_path}
    meta = {"amendment": 8, "run": args.run, "started": now(), "workers": args.workers, "test": IDN,
            "default_sessions": N_DEFAULT, "chains_per_arm": N_CHAINS, "chain_arms": list(CHAIN_ARMS),
            "mutations_in_order": ids, "python": a3.VENV_PY, "versions": versions,
            "session_timeout_s": a3.SESSION_TIMEOUT,
            "default_seed_rule": "run-8's: int(sha256('amendment-4:hyperlink:idn-baseline:<i>')[:12], 16), i = 1..400",
            "chain_seed_rule": "A8_SEED = int(sha256('amendment-8:hyperlink:chain:<c>:<mutation>')[:12], 16), c = 1..10",
            "profile": "scripts/a8_profile.py",
            "freeze_txt_sha256": integrity.sha256_file(os.path.join(PKG, "environment", "a3", "freeze.txt")),
            "sweep_sha256": integrity.sha256_file(a3.SWEEP_CSV),
            "tree": {"commit": a3.PROJECTS[PROJECT]["commit"], "sha256": a3.tree_sha256(tree)},
            "mutant_source_sha256": {str(m): hashlib.sha256(s.encode()).hexdigest() for m, (_, s) in mutants.items()},
            "command_default_example": command(default_seed(1)), "command_chain_example": command()}
    with integrity.open_new(os.path.join(run_dir, "run-meta.json")) as f:
        json.dump(meta, f, indent=1)
    print(json.dumps({"started": meta["started"], "run": args.run}), flush=True)

    rows = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(run_chain, arm, c, ctx) for c in range(1, N_CHAINS + 1) for arm in CHAIN_ARMS]
        futs += [pool.submit(run_default, i, ctx) for i in range(1, N_DEFAULT + 1)]
        for fut in as_completed(futs):
            out = fut.result()
            with _lock:
                for row in out:
                    rows.append(row)
                    integrity.append_progress(sessions_path, row)
                    if row["arm"] == "default":
                        integrity.append_progress(progress_path, {"t": now(), "last": row["name"], "rc": row.get("rc"),
                                                                  "error": "error" in row})
    end = {"finished": now(), "sessions": len(rows), "errors": sum("error" in r for r in rows),
           "timed_out": sum(bool(r.get("timed_out")) for r in rows),
           "missing_stats": {arm: sum(1 for r in rows if r["arm"] == arm and r.get("missing"))
                             for arm in ("default",) + CHAIN_ARMS},
           "rc_counts": {f"{arm}:{k}": sum(1 for r in rows if r["arm"] == arm and r.get("rc") == k)
                         for arm in ("default",) + CHAIN_ARMS
                         for k in sorted({r.get("rc") for r in rows if r["arm"] == arm}, key=str)}}
    with integrity.open_new(os.path.join(run_dir, "run-end.json")) as f:
        json.dump(end, f, indent=1)
    shutil.rmtree(work_root, ignore_errors=True)
    print(json.dumps(end), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
