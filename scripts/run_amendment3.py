"""AMENDMENT-3 runner: replicate Hypothesis sessions of the released sweep's hpack and hyperlink mutations.

Usage: python -B scripts/run_amendment3.py --run run-7 [--runs 20] [--workers 6]
Phases: (1) baseline, one unmutated session per project and run, plus identity, every hpack candidate mutant
once; (2) replicates, every released id of both projects in runs 1..R. One gzip receipt per pytest session
(results/receipts/<run>/), one JSON line per session (results/<run>/sessions.jsonl) and progress lines.
Refuses an existing run directory and checks all four seals before any session starts.
"""
import argparse
import difflib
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

SEALS = ["results/freeze.json", "results/freeze-amendment-1.json", "results/freeze-amendment-2.json",
         "results/freeze-amendment-3.json"]
_local = threading.local()
_lock = threading.Lock()
_sources = {}
_mut_lock = threading.Lock()


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def workdir(work_root, project):
    dirs = _local.__dict__.setdefault("dirs", {})
    if project not in dirs:
        dirs[project] = a3.make_workdir(project, os.path.join(work_root, f"t{threading.get_ident()}-{time.time_ns()}", project))
    return dirs[project]


def diff_line(old, new):
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, old.splitlines(), new.splitlines(), autojunk=False).get_opcodes():
        if tag != "equal":
            return {"line": i1 + 1, "before": "\n".join(old.splitlines()[i1:i2])[:300], "after": "\n".join(new.splitlines()[j1:j2])[:300]}
    return None


def mutant_source(project, rel, local, mutants):
    """Mutated source and its changed line, computed once per (project, file, local index)."""
    key = (project, rel, local)
    with _mut_lock:  # mutmut and parso run one at a time
        if key not in _sources:
            tree = a3.PROJECTS[project]["tree"]
            with open(os.path.join(tree, rel)) as f:
                old = f.read()
            new = a3.mutated_source(tree, rel, mutants[(project, rel)][local])
            _sources[key] = (new, diff_line(old, new))
        return _sources[key]


def run_session(job, ctx):
    project, rel = job["project"], job.get("file")
    row = {k: job[k] for k in ("phase", "project", "mutation", "file", "local", "run", "seed", "name")}
    target = None
    try:
        wd = workdir(ctx["work_root"], project)
        target = os.path.join(wd, rel) if rel else None
        if rel:
            source, row["change"] = mutant_source(project, rel, job["local"], ctx["mutants"])
            with open(target, "w") as f:
                f.write(source)
        receipt_path = os.path.join(ctx["receipts"], job["name"] + ".json.gz")
        r = integrity.run_with_receipt(a3.session_cmd(ctx["tests"][project], job["seed"]), receipt_path, cwd=wd,
                                       timeout=a3.SESSION_TIMEOUT, env=a3.session_env(project, wd),
                                       inputs=(target,) if rel else ())
        stats = a3.parse_stats(r["stdout"])
        tests = {t: stats.get(t) for t in ctx["tests"][project]}
        row.update({"rc": r["returncode"], "timed_out": r["timed_out"], "seconds": r["seconds"],
                    "receipt": os.path.relpath(receipt_path, PKG), "tests": tests,
                    "missing": [t for t, v in tests.items() if v is None], "found_at": a3.found_at(tests)})
    except Exception:
        row["error"] = traceback.format_exc()[-3000:]
    finally:
        if target:
            shutil.copyfile(os.path.join(a3.PROJECTS[project]["tree"], rel), target)
    return row


def run_jobs(jobs, ctx, workers, phase):
    done, t0, rows = 0, time.time(), []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(run_session, j, ctx) for j in jobs]
        for fut in as_completed(futures):
            row = fut.result()
            rows.append(row)
            done += 1
            with _lock:
                integrity.append_progress(ctx["sessions"], row)
                integrity.append_progress(ctx["progress"], {"t": now(), "phase": phase, "done": done, "total": len(jobs),
                                                            "elapsed_s": round(time.time() - t0, 1), "last": row["name"],
                                                            "rc": row.get("rc"), "error": "error" in row})
    return rows


def mutant_job(phase, project, mutation, loc, run, seed, name):
    return {"phase": phase, "project": project, "mutation": mutation, "file": loc[0], "local": loc[1], "run": run,
            "seed": seed, "name": name}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--runs", type=int, default=20)
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    if args.workers > 6:
        sys.exit("at most 6 worker processes (AMENDMENT-3)")
    run_dir = os.path.join(PKG, "results", args.run)
    if os.path.exists(run_dir):
        sys.exit(f"refusing to overwrite {run_dir}")
    for seal in SEALS:
        changed = integrity.check_seal(PKG, seal) if os.path.exists(os.path.join(PKG, seal)) else [f"missing seal {seal}"]
        if changed:
            sys.exit(f"seal check failed for {seal}: {changed}")
    os.makedirs(run_dir)
    receipts = os.path.join(PKG, "results", "receipts", args.run)
    os.makedirs(receipts)
    work_root = os.path.join(PKG, "private", "scratch", "a3", f"work-{args.run}")
    os.makedirs(work_root)
    ctx = {"work_root": work_root, "receipts": receipts, "sessions": os.path.join(run_dir, "sessions.jsonl"),
           "progress": os.path.join(run_dir, "progress.jsonl"), "tests": {p: a3.sweep_tests(p) for p in a3.PROJECTS}}
    for path in (ctx["sessions"], ctx["progress"]):
        integrity.open_new(path).close()

    mappings = {p: a3.project_mappings(p) for p in a3.PROJECTS}
    if len(mappings["hyperlink"]) != 1:
        sys.exit(f"hyperlink: expected one mapping, found {len(mappings['hyperlink'])}")
    files = {(p, f) for p in a3.PROJECTS for m in mappings[p] for f, _ in m["mapping"].values()}
    mutants = {(p, f): a3.list_file_mutants(a3.PROJECTS[p]["tree"], f) for p, f in sorted(files)}
    ctx["mutants"] = mutants
    meta = {"amendment": 3, "run": args.run, "started": now(), "runs": args.runs, "workers": args.workers,
            "python": a3.VENV_PY, "session_timeout_s": a3.SESSION_TIMEOUT, "identity_margin": a3.IDENTITY_MARGIN,
            "seed_rule": "int(sha256('amendment-3:<project>:<mutation>:<run>')[:12], 16)",
            "sweep_sha256": integrity.sha256_file(a3.SWEEP_CSV),
            "freeze_txt_sha256": integrity.sha256_file(os.path.join(PKG, "environment", "a3", "freeze.txt")),
            "trees": {p: {"commit": c["commit"], "sha256": a3.tree_sha256(c["tree"])} for p, c in a3.PROJECTS.items()},
            "tests": ctx["tests"], "mapping_counts": {p: len(m) for p, m in mappings.items()},
            "file_mutant_counts": {f"{p}:{f}": len(v) for (p, f), v in mutants.items()}}
    with integrity.open_new(os.path.join(run_dir, "run-meta.json")) as f:
        json.dump(meta, f, indent=1)
    print(json.dumps({"started": meta["started"], "run": args.run}), flush=True)

    # phase 1: baselines and the hpack identity pass
    jobs = [{"phase": "baseline", "project": p, "mutation": None, "file": None, "local": None, "run": r,
             "seed": a3.session_seed(p, "baseline", r), "name": f"baseline-{p}-r{r:02d}"}
            for r in range(1, args.runs + 1) for p in a3.PROJECTS]
    cands = sorted({tuple(loc) for m in mappings["hpack"] for loc in m["mapping"].values()})
    jobs += [mutant_job("identity", "hpack", None, loc, 0, a3.session_seed("hpack", f"{loc[0]}:{loc[1]}", "identity"),
                        f"identity-hpack-{os.path.basename(loc[0])}-{loc[1]:05d}") for loc in cands]
    rows = run_jobs(jobs, ctx, args.workers, "baseline+identity")
    outcomes = {(r["file"], r["local"]): {t for t, v in r.get("tests", {}).items() if v and v["foundidx"] is not None}
                for r in rows if r["phase"] == "identity" and "error" not in r}
    released = a3.sweep_found_tests("hpack")
    scores = a3.score_mappings(mappings["hpack"], outcomes, released)
    choice = a3.choose_mapping(scores)
    with integrity.open_new(os.path.join(run_dir, "identity.json")) as f:
        json.dump({"candidates": len(cands), "sessions_ok": len(outcomes), "scores": scores, "choice": choice,
                   "mappings": [{"index": k, "orders": m["orders"], "mapping": {str(i): list(v) for i, v in m["mapping"].items()}}
                                for k, m in enumerate(mappings["hpack"])]}, f, indent=1)
    print(json.dumps({"identity": choice}), flush=True)

    # phase 2: replicates of every released id, run-major so that a stopped run leaves whole runs
    chosen = {"hpack": mappings["hpack"][choice["index"]]["mapping"], "hyperlink": mappings["hyperlink"][0]["mapping"]}
    jobs = [mutant_job("replicate", p, i, tuple(chosen[p][i]), r, a3.session_seed(p, i, r), f"rep-{p}-r{r:02d}-m{i:05d}")
            for r in range(1, args.runs + 1) for p in a3.PROJECTS for i in a3.sweep_ids(p)]
    rows2 = run_jobs(jobs, ctx, args.workers, "replicate")
    allrows = rows + rows2
    end = {"finished": now(), "sessions": len(allrows), "errors": sum("error" in r for r in allrows),
           "timed_out": sum(bool(r.get("timed_out")) for r in allrows),
           "rc_counts": {str(k): sum(1 for r in allrows if r.get("rc") == k) for k in sorted({r.get("rc") for r in allrows}, key=str)},
           "missing_stats_sessions": sum(1 for r in allrows if r.get("missing")), "identity_choice": choice}
    with integrity.open_new(os.path.join(run_dir, "run-end.json")) as f:
        json.dump(end, f, indent=1)
    shutil.rmtree(work_root, ignore_errors=True)
    print(json.dumps(end), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
