"""AMENDMENT-6 runner: traced mutant sessions, a planted positive control, and the unmutated-control audit.

Usage: python -B scripts/run_amendment6.py --run run-10 [--audit-sessions 300] [--workers 6]
Phases, in this order, each finished before the next starts:
  trace    test_hostnames_idn on each of hyperlink's 75 mutants with the run-9 seed of pair 1 (and pairs 2 to 20 for the
           21 late-only ids), counting executions of the mutated line (plugin scripts/a6_trace.py);
  control  20 same-seed pairs (unmutated, planted mutant) of test_hostnames_idn through the AMENDMENT-5 session
           function, the planted mutant joining host name labels with ".." so every drawn host name has an empty label;
  audit    unmutated hpack (9 PBTs), then its paired phase, then unmutated hyperlink (13 PBTs, test_hostnames_idn left out),
           then its paired phase; --audit-sessions sessions per project, one pytest process each;
  paired   for each audited PBT that fails at least once on unmutated code and records at least one of the 25 released
           late finds left without test_hostnames_idn: 20 same-seed pairs per such id, running only that PBT.
Same pinned environment, plugin and session command as AMENDMENT-3 to AMENDMENT-5 (src/pbt_a3.py, scripts/a3_profile.py).
One gzip receipt per pytest session, one JSON line per session. Refuses an existing run directory; checks every seal first.
"""
import argparse
import hashlib
import importlib.util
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

_spec = importlib.util.spec_from_file_location("run_amendment5", os.path.join(PKG, "scripts", "run_amendment5.py"))
a5 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(a5)

IDN = a5.IDN
LATE_ONLY_21 = [18, 117, 258, 308, 324, 375, 388, 401, 415, 460, 471, 496, 597, 618, 625, 639, 834, 898, 948, 1008, 1083]
CONTROL_ID = 0
CONTROL_FILE = "src/hyperlink/hypothesis.py"
CONTROL_BEFORE = '        return u".".join(labels)\n'
CONTROL_AFTER = '        return u"..".join(labels)\n'
PRIOR = os.path.join(PKG, "results", "amendment-6-prior-evidence.json")
SEALS = a5.SEALS + ["results/freeze-amendment-6.json"]
_local = threading.local()
_lock = threading.Lock()


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def control_seed(j):
    return int(hashlib.sha256(f"amendment-6:hyperlink:control-pair:{j}".encode()).hexdigest()[:12], 16)


def audit_seed(project, k):
    return int(hashlib.sha256(f"amendment-6:{project}:audit:{k}".encode()).hexdigest()[:12], 16)


def paired_seed(project, test, mutation, j):
    return int(hashlib.sha256(f"amendment-6:{project}:pair:{test}:{mutation}:{j}".encode()).hexdigest()[:12], 16)


def control_source(tree):
    with open(os.path.join(tree, CONTROL_FILE)) as f:
        src = f.read()
    if src.count(CONTROL_BEFORE) != 1:
        raise RuntimeError("planted control: expected one return line in hostnames()")
    return src.replace(CONTROL_BEFORE, CONTROL_AFTER)


def trace_jobs(ids):
    jobs = []
    for j in range(1, 21):
        for m in ids:
            if j == 1 or m in LATE_ONLY_21:
                jobs.append({"phase": "trace", "project": "hyperlink", "arm": "mutant", "mutation": m, "pair": j,
                             "seed": a5.pair_seed(m, j), "tests_run": [IDN], "name": f"trace-m{m:05d}-j{j:02d}"})
    return jobs


def audit_jobs(project, tests, n):
    return [{"phase": "audit", "project": project, "arm": "wt", "mutation": None, "pair": k, "seed": audit_seed(project, k),
             "tests_run": tests, "name": f"audit-{project}-k{k:03d}"} for k in range(1, n + 1)]


def paired_jobs(project, test, ids):
    short = test.split("::")[-1]
    jobs = []
    for j in range(1, 21):
        for m in ids:
            s = paired_seed(project, short, m, j)
            for arm in ("wt", "mutant"):
                jobs.append({"phase": "paired", "project": project, "arm": arm, "mutation": m, "pair": j, "seed": s,
                             "tests_run": [test], "name": f"paired-{project}-{short}-{arm}-m{m:05d}-j{j:02d}"})
    return jobs


def triggered(audit_rows, project, late_by_test):
    """PBTs of `project` that failed at least once in the audit and record at least one released late find."""
    fails = {}
    for r in audit_rows:
        if r["project"] != project or not r.get("tests"):
            continue
        for t, s in r["tests"].items():
            if s and s.get("foundidx") is not None:
                fails[t] = fails.get(t, 0) + 1
    return {t: sorted(late_by_test[t]) for t in sorted(fails) if t in late_by_test}


def workdir(project, work_root):
    key = "wd_" + project
    if not hasattr(_local, key):
        setattr(_local, key, a3.make_workdir(project, os.path.join(work_root, f"t{threading.get_ident()}-{time.time_ns()}", project)))
    return getattr(_local, key)


def run_one(job, ctx):
    """One pytest session: optional mutant written before and restored after; optional line trace."""
    row = dict(job)
    target = None
    project = job["project"]
    try:
        wd = workdir(project, ctx["work_root"])
        test_file = os.path.join(wd, job["tests_run"][0].split("::")[0])
        env = a3.session_env(project, wd)
        cmd = a3.session_cmd(job["tests_run"], job["seed"])
        trace_out = None
        if job["arm"] == "mutant":
            rel, source, line = ctx["mutants"][(project, job["mutation"])]
            target = os.path.join(wd, rel)
            with open(target, "w") as f:
                f.write(source)
            row["file"] = rel
            if job["phase"] == "trace":
                trace_out = os.path.join(ctx["work_root"], job["name"] + ".trace.json")
                env.update({"A6_TRACE_PATH": target, "A6_TRACE_LINE": str(line), "A6_TRACE_OUT": trace_out})
                at = cmd.index("a3_profile") + 1
                cmd[at:at] = ["-p", "a6_trace"]
        receipt_path = os.path.join(ctx["receipts"], job["name"] + ".json.gz")
        r = integrity.run_with_receipt(cmd, receipt_path, cwd=wd, timeout=a3.SESSION_TIMEOUT, env=env,
                                       inputs=(test_file,) + ((target,) if target else ()))
        stats = a3.parse_stats(r["stdout"])
        tests = {t: stats.get(t) for t in job["tests_run"]}
        row.update({"rc": r["returncode"], "timed_out": r["timed_out"], "seconds": r["seconds"],
                    "receipt": os.path.relpath(receipt_path, PKG), "tests": tests,
                    "missing": sorted(t for t, s in tests.items() if s is None)})
        if trace_out:
            row["trace"] = json.load(open(trace_out)) if os.path.exists(trace_out) else None
    except Exception:
        row["error"] = traceback.format_exc()[-3000:]
    finally:
        if target:
            shutil.copyfile(os.path.join(a3.PROJECTS[project]["tree"], ctx["mutants"][(project, job["mutation"])][0]), target)
    return row


def run_control(job, ctx):
    """Planted control through the sealed AMENDMENT-5 session function (unchanged), mapped into this run's row shape."""
    r = a5.run_session({k: job[k] for k in ("arm", "mutation", "pair", "seed", "name")}, ctx["a5ctx"])
    row = dict(job)
    row.update({k: r.get(k) for k in ("rc", "timed_out", "seconds", "receipt", "file", "error") if k in r})
    row["tests"] = {IDN: r.get("test")}
    row["missing"] = [IDN] if r.get("test") is None and "error" not in r else []
    return row


def run_phase(jobs, fn, ctx, paths, t0, counter):
    rows = []
    with ThreadPoolExecutor(max_workers=ctx["workers"]) as pool:
        for fut in as_completed([pool.submit(fn, j, ctx) for j in jobs]):
            row = fut.result()
            rows.append(row)
            with _lock:
                counter[0] += 1
                integrity.append_progress(paths["sessions"], row)
                integrity.append_progress(paths["progress"], {"t": now(), "phase": row["phase"], "done": counter[0],
                                                              "elapsed_s": round(time.time() - t0, 1), "last": row["name"],
                                                              "rc": row.get("rc"), "error": "error" in row})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--audit-sessions", type=int, default=300)
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    if args.workers > 6:
        sys.exit("at most 6 worker processes (AMENDMENT-6)")
    if args.audit_sessions != 300:
        sys.exit("AMENDMENT-6 fixes 300 audit sessions per project")
    run_dir = os.path.join(PKG, "results", args.run)
    if os.path.exists(run_dir):
        sys.exit(f"refusing to overwrite {run_dir}")
    for seal in SEALS:
        changed = integrity.check_seal(PKG, seal) if os.path.exists(os.path.join(PKG, seal)) else [f"missing seal {seal}"]
        if changed:
            sys.exit(f"seal check failed for {seal}: {changed}")
    versions = a5.venv_versions()
    if versions["idna"] != "2.10":
        sys.exit(f"expected idna 2.10 in the pinned venv, found {versions['idna']}")
    prior = json.load(open(PRIOR))
    late_by_test = prior["late_without_idn"]["by_test"]
    if sum(len(v) for v in late_by_test.values()) != 25:
        sys.exit("expected 25 released late finds without test_hostnames_idn")

    hl_tree, hp_tree = a3.PROJECTS["hyperlink"]["tree"], a3.PROJECTS["hpack"]["tree"]
    hl_maps = a3.project_mappings("hyperlink")
    if len(hl_maps) != 1:
        sys.exit("hyperlink: expected one mapping")
    ident = json.load(open(os.path.join(PKG, "results", "run-7", "identity.json")))
    hp_map = {int(i): tuple(v) for i, v in ident["mappings"][ident["choice"]["index"]]["mapping"].items()}
    locs = {m["mutation"]: m["line"] for m in json.load(open(os.path.join(PKG, "results", "amendment-5-mutant-locations.json")))["mutants"]}
    mutants, per_file = {}, {}

    def add(project, tree, m, rel, local, line):
        if (project, rel) not in per_file:
            per_file[(project, rel)] = a3.list_file_mutants(tree, rel)
        mutants[(project, m)] = (rel, a3.mutated_source(tree, rel, per_file[(project, rel)][local]), line)

    hl_ids = a3.sweep_ids("hyperlink")
    for m in hl_ids:
        rel, local = hl_maps[0]["mapping"][m]
        add("hyperlink", hl_tree, m, rel, local, locs[m])
    for t, ids in late_by_test.items():
        project = "hpack" if t.startswith("test/") else "hyperlink"
        for m in ids:
            if project == "hpack":
                rel, local = hp_map[m]
                add("hpack", hp_tree, m, rel, local, None)
    control = control_source(hl_tree)
    hp_tests = a3.sweep_tests("hpack")
    hl_tests = [t for t in a3.sweep_tests("hyperlink") if t != IDN]
    if len(hp_tests) + len(hl_tests) != 22:
        sys.exit(f"expected 22 audited PBTs, found {len(hp_tests) + len(hl_tests)}")

    os.makedirs(run_dir)
    receipts = os.path.join(PKG, "results", "receipts", args.run)
    os.makedirs(receipts)
    work_root = os.path.join(PKG, "private", "scratch", "a6", f"work-{args.run}")
    os.makedirs(work_root)
    paths = {"sessions": os.path.join(run_dir, "sessions.jsonl"), "progress": os.path.join(run_dir, "progress.jsonl")}
    for p in paths.values():
        integrity.open_new(p).close()
    a5ctx = {"work_root": os.path.join(work_root, "control"), "receipts": receipts,
             "mutants": {CONTROL_ID: (CONTROL_FILE, control)}}
    os.makedirs(a5ctx["work_root"])
    ctx = {"work_root": work_root, "receipts": receipts, "mutants": mutants, "workers": args.workers, "a5ctx": a5ctx}
    meta = {"amendment": 6, "run": args.run, "started": now(), "workers": args.workers, "audit_sessions": args.audit_sessions,
            "versions": versions, "session_timeout_s": a3.SESSION_TIMEOUT, "python": a3.VENV_PY,
            "audited_tests": {"hpack": hp_tests, "hyperlink": hl_tests}, "late_by_test": late_by_test,
            "hpack_mapping": {"index": ident["choice"]["index"], "confirmed": ident["choice"]["confirmed"], "lead": ident["choice"]["lead"]},
            "seed_rules": {"trace": "run-9 pair seed of (mutation, j)",
                           "control": "int(sha256('amendment-6:hyperlink:control-pair:<j>')[:12], 16), j = 1..20",
                           "audit": "int(sha256('amendment-6:<project>:audit:<k>')[:12], 16), k = 1..300",
                           "paired": "int(sha256('amendment-6:<project>:pair:<test name>:<mutation>:<j>')[:12], 16), j = 1..20"},
            "control": {"file": CONTROL_FILE, "before": CONTROL_BEFORE.strip(), "after": CONTROL_AFTER.strip(),
                        "sha256": hashlib.sha256(control.encode()).hexdigest()},
            "freeze_txt_sha256": integrity.sha256_file(os.path.join(PKG, "environment", "a3", "freeze.txt")),
            "sweep_sha256": integrity.sha256_file(a3.SWEEP_CSV),
            "trees": {p: {"commit": a3.PROJECTS[p]["commit"], "sha256": a3.tree_sha256(a3.PROJECTS[p]["tree"])} for p in a3.PROJECTS},
            "mutant_source_sha256": {f"{p}:{m}": hashlib.sha256(s.encode()).hexdigest() for (p, m), (_, s, _l) in mutants.items()}}
    with integrity.open_new(os.path.join(run_dir, "run-meta.json")) as f:
        json.dump(meta, f, indent=1)
    print(json.dumps({"started": meta["started"], "run": args.run}), flush=True)

    t0, counter, rows, phases = time.time(), [0], [], []
    plan = [("trace", trace_jobs(hl_ids), run_one), ("control", None, run_control)]
    for name, jobs, fn in plan:
        if name == "control":
            jobs = [{"phase": "control", "project": "hyperlink", "arm": arm, "mutation": CONTROL_ID, "pair": j, "seed": control_seed(j),
                     "tests_run": [IDN], "name": f"control-{arm}-j{j:02d}"} for j in range(1, 21) for arm in ("wt", "mutant")]
        rows += run_phase(jobs, fn, ctx, paths, t0, counter)
        phases.append({"phase": name, "sessions": len(jobs), "finished": now()})
    for project, tests in (("hpack", hp_tests), ("hyperlink", hl_tests)):
        audit = run_phase(audit_jobs(project, tests, args.audit_sessions), run_one, ctx, paths, t0, counter)
        rows += audit
        phases.append({"phase": f"audit-{project}", "sessions": len(audit), "finished": now()})
        trig = triggered(audit, project, late_by_test)
        pj = [j for t, ids in trig.items() for j in paired_jobs(project, t, ids)]
        for t in trig:
            for m in trig[t]:
                if (project, m) not in mutants:
                    rel, local = hl_maps[0]["mapping"][m] if project == "hyperlink" else hp_map[m]
                    add(project, a3.PROJECTS[project]["tree"], m, rel, local, None)
        rows += run_phase(pj, run_one, ctx, paths, t0, counter) if pj else []
        phases.append({"phase": f"paired-{project}", "triggered": trig, "sessions": len(pj), "finished": now()})
    end = {"finished": now(), "sessions": len(rows), "phases": phases, "errors": sum("error" in r for r in rows),
           "timed_out": sum(bool(r.get("timed_out")) for r in rows), "missing_stats": sum(bool(r.get("missing")) for r in rows),
           "rc_counts": {str(k): sum(1 for r in rows if r.get("rc") == k) for k in sorted({r.get("rc") for r in rows}, key=str)}}
    with integrity.open_new(os.path.join(run_dir, "run-end.json")) as f:
        json.dump(end, f, indent=1)
    shutil.rmtree(work_root, ignore_errors=True)
    print(json.dumps(end), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
