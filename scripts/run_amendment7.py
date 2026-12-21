"""AMENDMENT-7 runner: reachability coverage, a traced positive control, a hostname reproducer, and hpack pairs.

Usage: python -B scripts/run_amendment7.py --run run-11 [--reach-sessions 100] [--workers 6]
Phases, in this order, each finished before the next starts:
  reach    each of the three PBTs that record the 46 released late finds (test_hostnames_idn, test_decoded_urls,
           test_ordering_applies_to_encoding) on unmutated code, --reach-sessions sessions each, with line coverage of
           the project's source files split into import time and test time (plugin scripts/a7_cover.py);
  control  the AMENDMENT-6 planted mutant (hostnames() joins labels with "..") traced on its changed line 247 with the
           AMENDMENT-6 tracer (scripts/a6_trace.py, unchanged) and the 20 AMENDMENT-6 control seeds;
  repro    the lowest-index run-8 session that failed: its host name read from the receipt, checked directly with
           scripts/a7_repro_check.py, and its seed rerun 3 times as the same pytest session;
  paired   hpack test_ordering_applies_to_encoding, 20 same-seed pairs (unmutated, mutant) on each of its 22 released
           late finds under the AMENDMENT-3 mapping choice; the mutant arm traces its changed line (scripts/a6_trace.py).
Same pinned environment, profile and session command as AMENDMENT-3 to AMENDMENT-6. One gzip receipt per expensive
call, one JSON line per session. Refuses an existing run directory; checks every seal first.
"""
import argparse
import ast
import difflib
import hashlib
import importlib.util
import json
import os
import re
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

_spec = importlib.util.spec_from_file_location("run_amendment6", os.path.join(PKG, "scripts", "run_amendment6.py"))
a6 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(a6)
a5 = a6.a5

IDN = a5.IDN
DECODED = "src/hyperlink/test/test_hypothesis.py::TestHypothesisStrategies::test_decoded_urls"
ORDERING = "test/test_hpack.py::TestDictToIterable::test_ordering_applies_to_encoding"
REACH_TESTS = [("hyperlink", IDN), ("hyperlink", DECODED), ("hpack", ORDERING)]
SRC_PKG = {"hyperlink": "src/hyperlink", "hpack": "src/hpack"}
CONTROL_LINE = 247
REPRO_RERUNS = 3
SEALS = a6.SEALS + ["results/freeze-amendment-7.json"]
_local = threading.local()
_lock = threading.Lock()


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def reach_seed(project, test, k):
    return int(hashlib.sha256(f"amendment-7:{project}:reach:{test.split('::')[-1]}:{k}".encode()).hexdigest()[:12], 16)


def paired_seed(mutation, j):
    return int(hashlib.sha256(f"amendment-7:hpack:pair:test_ordering_applies_to_encoding:{mutation}:{j}".encode()).hexdigest()[:12], 16)


def changed_line(original, mutated):
    """1-based first line of `original` that the mutation changes (mutmut edits one statement in place)."""
    a, b = original.splitlines(keepends=True), mutated.splitlines(keepends=True)
    for tag, i1, _i2, _j1, _j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag != "equal":
            return i1 + 1
    raise RuntimeError("no changed line")


def falsifying_hostname(stdout):
    """The host name in the AssertionError line of a failed test_hostnames_idn session (a Python repr)."""
    m = re.search(r"^E\s+AssertionError: Invalid IDN host name: (.+)$", stdout, re.M)
    return None if not m else ast.literal_eval(m.group(1))


def workdir(project, work_root):
    key = "wd_" + project
    if not hasattr(_local, key):
        setattr(_local, key, a3.make_workdir(project, os.path.join(work_root, f"t{threading.get_ident()}-{time.time_ns()}", project)))
    return getattr(_local, key)


def run_one(job, ctx):
    """One pytest session: optional mutant written before and restored after; optional coverage or line trace."""
    row = dict(job)
    target = None
    project = job["project"]
    try:
        wd = workdir(project, ctx["work_root"])
        test_file = os.path.join(wd, job["tests_run"][0].split("::")[0])
        env = a3.session_env(project, wd)
        cmd = a3.session_cmd(job["tests_run"], job["seed"])
        at = cmd.index("a3_profile") + 1
        side = None
        if job["arm"] == "mutant":
            rel, source, line = ctx["mutants"][(project, job["mutation"])]
            target = os.path.join(wd, rel)
            with open(target, "w") as f:
                f.write(source)
            row["file"], row["line"] = rel, line
            side = os.path.join(ctx["work_root"], job["name"] + ".trace.json")
            env.update({"A6_TRACE_PATH": target, "A6_TRACE_LINE": str(line), "A6_TRACE_OUT": side})
            cmd[at:at] = ["-p", "a6_trace"]
        elif job["phase"] == "reach":
            side = os.path.join(ctx["work_root"], job["name"] + ".cover.json")
            env.update({"A7_COVER_ROOT": os.path.join(wd, SRC_PKG[project]), "A7_COVER_OUT": side})
            cmd[at:at] = ["-p", "a7_cover"]
        receipt_path = os.path.join(ctx["receipts"], job["name"] + ".json.gz")
        r = integrity.run_with_receipt(cmd, receipt_path, cwd=wd, timeout=a3.SESSION_TIMEOUT, env=env,
                                       inputs=(test_file,) + ((target,) if target else ()))
        stats = a3.parse_stats(r["stdout"])
        tests = {t: stats.get(t) for t in job["tests_run"]}
        row.update({"rc": r["returncode"], "timed_out": r["timed_out"], "seconds": r["seconds"],
                    "receipt": os.path.relpath(receipt_path, PKG), "tests": tests,
                    "missing": sorted(t for t, s in tests.items() if s is None)})
        if job["tests_run"] == [IDN]:
            row["falsifying_hostname"] = falsifying_hostname(r["stdout"])
        if side:
            key = "trace" if job["arm"] == "mutant" else "cover"
            row[key] = json.load(open(side)) if os.path.exists(side) else None
    except Exception:
        row["error"] = traceback.format_exc()[-3000:]
    finally:
        if target:
            shutil.copyfile(os.path.join(a3.PROJECTS[project]["tree"], ctx["mutants"][(project, job["mutation"])][0]), target)
    return row


def run_phase(jobs, ctx, paths, t0, counter):
    rows = []
    with ThreadPoolExecutor(max_workers=ctx["workers"]) as pool:
        for fut in as_completed([pool.submit(run_one, j, ctx) for j in jobs]):
            row = fut.result()
            rows.append(row)
            with _lock:
                counter[0] += 1
                integrity.append_progress(paths["sessions"], row)
                integrity.append_progress(paths["progress"], {"t": now(), "phase": row["phase"], "done": counter[0],
                                                              "elapsed_s": round(time.time() - t0, 1), "last": row["name"],
                                                              "rc": row.get("rc"), "error": "error" in row})
    return rows


def repro_direct(hostname, receipts):
    cmd = [a3.VENV_PY, "-B", os.path.join(PKG, "scripts", "a7_repro_check.py"), json.dumps(hostname)]
    env = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1",
           "PYTHONHASHSEED": "0", "PYTHONNOUSERSITE": "1", "HOME": receipts}
    r = integrity.run_with_receipt(cmd, os.path.join(receipts, "repro-direct.json.gz"), cwd=PKG, timeout=120, env=env,
                                   inputs=(os.path.join(PKG, "scripts", "a7_repro_check.py"),))
    return {"rc": r["returncode"], "receipt": os.path.relpath(os.path.join(receipts, "repro-direct.json.gz"), PKG),
            "result": json.loads(r["stdout"].strip().splitlines()[-1]) if r["returncode"] == 0 else None,
            "stderr_tail": r["stderr"][-1000:]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--reach-sessions", type=int, default=100)
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    if args.workers > 6:
        sys.exit("at most 6 worker processes (AMENDMENT-7)")
    if args.reach_sessions != 100:
        sys.exit("AMENDMENT-7 fixes 100 reachability sessions per PBT")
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
    prior = json.load(open(a6.PRIOR))
    late_by_test = prior["late_without_idn"]["by_test"]
    hp_ids = sorted(late_by_test[ORDERING])
    if len(hp_ids) != 22 or sorted(late_by_test[DECODED]) != [146, 605, 718]:
        sys.exit("expected 22 hpack and 3 test_decoded_urls late finds")

    hl_tree, hp_tree = a3.PROJECTS["hyperlink"]["tree"], a3.PROJECTS["hpack"]["tree"]
    ident = json.load(open(os.path.join(PKG, "results", "run-7", "identity.json")))
    hp_map = {int(i): tuple(v) for i, v in ident["mappings"][ident["choice"]["index"]]["mapping"].items()}
    mutants, per_file, hp_lines = {}, {}, {}
    for m in hp_ids:
        rel, local = hp_map[m]
        if rel not in per_file:
            per_file[rel] = a3.list_file_mutants(hp_tree, rel)
        src = a3.mutated_source(hp_tree, rel, per_file[rel][local])
        with open(os.path.join(hp_tree, rel)) as f:
            line = changed_line(f.read(), src)
        mutants[("hpack", m)] = (rel, src, line)
        hp_lines[str(m)] = {"file": rel, "local": local, "line": line, "sha256": hashlib.sha256(src.encode()).hexdigest()}
    control = a6.control_source(hl_tree)
    with open(os.path.join(hl_tree, a6.CONTROL_FILE)) as f:
        if f.read().splitlines()[CONTROL_LINE - 1] != a6.CONTROL_BEFORE.rstrip("\n"):
            sys.exit("planted control: line 247 is not the hostnames() return")
    mutants[("hyperlink", a6.CONTROL_ID)] = (a6.CONTROL_FILE, control, CONTROL_LINE)

    run8 = [json.loads(x) for x in open(os.path.join(PKG, "results", "run-8", "sessions.jsonl"))]
    failed8 = sorted((r for r in run8 if (r.get("test") or {}).get("foundidx") is not None), key=lambda r: r["index"])
    first = failed8[0]
    with open(os.path.join(PKG, first["receipt"]), "rb") as f:
        import gzip
        hostname = falsifying_hostname(json.loads(gzip.decompress(f.read()))["stdout"])
    if not hostname:
        sys.exit("could not read the host name of the first failed run-8 session")

    os.makedirs(run_dir)
    receipts = os.path.join(PKG, "results", "receipts", args.run)
    os.makedirs(receipts)
    work_root = os.path.join(PKG, "private", "scratch", "a7", f"work-{args.run}")
    os.makedirs(work_root)
    paths = {"sessions": os.path.join(run_dir, "sessions.jsonl"), "progress": os.path.join(run_dir, "progress.jsonl")}
    for p in paths.values():
        integrity.open_new(p).close()
    ctx = {"work_root": work_root, "receipts": receipts, "mutants": mutants, "workers": args.workers}
    meta = {"amendment": 7, "run": args.run, "started": now(), "workers": args.workers, "reach_sessions": args.reach_sessions,
            "versions": versions, "session_timeout_s": a3.SESSION_TIMEOUT, "python": a3.VENV_PY,
            "reach_tests": [t for _, t in REACH_TESTS], "late_by_test": late_by_test, "hpack_mutants": hp_lines,
            "hpack_mapping": {"index": ident["choice"]["index"], "confirmed": ident["choice"]["confirmed"], "lead": ident["choice"]["lead"]},
            "control": {"file": a6.CONTROL_FILE, "line": CONTROL_LINE, "sha256": hashlib.sha256(control.encode()).hexdigest()},
            "repro": {"run8_session": first["name"], "index": first["index"], "seed": first["seed"], "hostname": hostname,
                      "run8_test": first["test"]},
            "seed_rules": {"reach": "int(sha256('amendment-7:<project>:reach:<test name>:<k>')[:12], 16), k = 1..100",
                           "control": "AMENDMENT-6 control seeds, j = 1..20",
                           "repro": "seed of the lowest-index failed run-8 session",
                           "paired": "int(sha256('amendment-7:hpack:pair:test_ordering_applies_to_encoding:<mutation>:<j>')[:12], 16), j = 1..20"},
            "freeze_txt_sha256": integrity.sha256_file(os.path.join(PKG, "environment", "a3", "freeze.txt")),
            "trees": {p: {"commit": a3.PROJECTS[p]["commit"], "sha256": a3.tree_sha256(a3.PROJECTS[p]["tree"])} for p in a3.PROJECTS}}
    with integrity.open_new(os.path.join(run_dir, "run-meta.json")) as f:
        json.dump(meta, f, indent=1)
    print(json.dumps({"started": meta["started"], "run": args.run}), flush=True)

    t0, counter, rows, phases = time.time(), [0], [], []
    reach = [{"phase": "reach", "project": p, "arm": "wt", "mutation": None, "pair": k, "seed": reach_seed(p, t, k),
              "tests_run": [t], "name": f"reach-{t.split('::')[-1]}-k{k:03d}"} for p, t in REACH_TESTS
             for k in range(1, args.reach_sessions + 1)]
    ctrl = [{"phase": "control", "project": "hyperlink", "arm": "mutant", "mutation": a6.CONTROL_ID, "pair": j,
             "seed": a6.control_seed(j), "tests_run": [IDN], "name": f"control-trace-j{j:02d}"} for j in range(1, 21)]
    repro = [{"phase": "repro", "project": "hyperlink", "arm": "wt", "mutation": None, "pair": i, "seed": first["seed"],
              "tests_run": [IDN], "name": f"repro-session-{i}"} for i in range(1, REPRO_RERUNS + 1)]
    paired = [{"phase": "paired", "project": "hpack", "arm": arm, "mutation": m, "pair": j, "seed": paired_seed(m, j),
               "tests_run": [ORDERING], "name": f"paired-{arm}-m{m:05d}-j{j:02d}"}
              for j in range(1, 21) for m in hp_ids for arm in ("wt", "mutant")]
    for name, jobs in (("reach", reach), ("control", ctrl), ("repro", repro)):
        rows += run_phase(jobs, ctx, paths, t0, counter)
        phases.append({"phase": name, "sessions": len(jobs), "finished": now()})
    direct = repro_direct(hostname, receipts)
    with integrity.open_new(os.path.join(run_dir, "repro-direct.json")) as f:
        json.dump(direct, f, indent=1)
    phases.append({"phase": "repro-direct", "calls": 1, "finished": now()})
    rows += run_phase(paired, ctx, paths, t0, counter)
    phases.append({"phase": "paired", "sessions": len(paired), "finished": now()})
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
