"""Supplement to the AMENDMENT-7 clean rerun: the random.Random(7) draw of 30 run-11 sessions picked no control and
no repro session, so this re-executes all 20 traced control sessions and all 3 repro sessions with the same per-session
procedure (validate/rerun_clean_a7.py rerun_session: a fresh project copy, the planted control written from run-10's
before and after lines, the a6_trace plugin on line 247, the row's seed) in the fresh venv that rerun built
(environment/a3/.venv-rerun-a7, from environment/a3/freeze.txt with uv's cache off). Compared exactly: totalcalls,
validcount, foundidx, the falsifying host name and, for control sessions, line, hits_import, hits_test, tests_called,
file_sha256 and modules_from_path. Writes results/amendment-7-rerun-controls.json.

Usage: cd toolkit && PRT_HEAVY_GB=2 python3 -m prt heavy -- python3 <pkg>/validate/rerun_controls_a7.py
"""
import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rerun_clean_a7 as rc  # noqa: E402

PKG = rc.PKG
OUT = os.path.join(PKG, "results", "amendment-7-rerun-controls.json")
rc.RECEIPTS = os.path.join(PKG, "results", "receipts", "a7-rerun-controls")
rc.WORK = os.path.join(PKG, "private", "scratch", "a7-rerun-controls")


def main():
    for p in (OUT, rc.RECEIPTS, rc.WORK):
        if os.path.exists(p):
            sys.exit(f"refusing to overwrite {p}")
    t0 = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    py = os.path.join(rc.A3_VENV, "bin", "python")
    vers = subprocess.run([py, "-c", "import idna, hypothesis, platform; print(idna.__version__, hypothesis.__version__, "
                          "platform.python_version())"], capture_output=True, text=True).stdout.split()
    meta = json.load(open(os.path.join(rc.RUN, "run-meta.json")))
    control = json.load(open(os.path.join(rc.RUN10, "run-meta.json")))["control"]
    with open(os.path.join(rc.RUN, "sessions.jsonl")) as f:
        rows = [json.loads(x) for x in f if x.strip()]
    todo = sorted((r for r in rows if r["phase"] in ("control", "repro")), key=lambda r: r["name"])
    os.makedirs(rc.RECEIPTS)
    os.makedirs(rc.WORK)
    with ThreadPoolExecutor(max_workers=rc.WORKERS) as pool:
        res = list(pool.map(lambda r: rc.rerun_session(r, py, meta, control), todo))
    shutil.rmtree(rc.WORK, ignore_errors=True)
    ok = (vers == ["2.10", "6.123.4", "3.12.13"] and len(res) == 23 and all(
        s["matched"] and s["test_file_sha256_matches_receipt"] and not s["timed_out"] and s.get("mutant_sha256_matches_run_meta", True)
        for s in res))
    rec = {"label": "clean rerun supplement", "amendment": "AMENDMENT-7.md", "compared_against": "results/run-11",
           "why": "the sealed random.Random(7) draw of 30 sessions contained no control and no repro session",
           "environment": "environment/a3/.venv-rerun-a7 (built fresh by validate/rerun_clean_a7.py, uv cache off); a fresh project copy per session",
           "versions_in_fresh_venv": vers, "started": t0, "finished": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
           "command": "cd toolkit && PRT_HEAVY_GB=2 python3 -m prt heavy -- python3 validate/rerun_controls_a7.py",
           "sessions": len(res), "by_phase": {p: sum(1 for s in res if s["phase"] == p) for p in ("control", "repro")},
           "matched_count": sum(1 for s in res if s["matched"]),
           "control_test_time_hits_positive": sum(1 for s in res if s["phase"] == "control" and (s.get("trace_rerun") or {}).get("hits_test", 0) > 0),
           "hostnames_matched": sum(1 for s in res if s.get("matched_hostname")),
           "tolerances": "exact", "matched": ok, "results": res}
    with rc.integrity.open_new(OUT) as f:
        json.dump(rec, f, indent=1)
        f.write("\n")
    print(json.dumps({k: rec[k] for k in ("matched", "sessions", "by_phase", "matched_count", "control_test_time_hits_positive",
                                          "hostnames_matched", "versions_in_fresh_venv")}))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
