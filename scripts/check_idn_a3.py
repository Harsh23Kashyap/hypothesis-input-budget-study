"""Post hoc, descriptive: how much of run-7's hyperlink late-find count rests on
test_hostnames_idn, the PBT that also fails on unmutated hyperlink in 5 of 20
baseline sessions. Not part of the sealed AMENDMENT-3 analysis.

Usage: python3 -B scripts/check_idn_a3.py
Writes results/amendment-3-idn-check.json.
"""
import collections
import csv
import hashlib
import json
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
SESSIONS = PKG / "results/run-7/sessions.jsonl"
ANALYSIS = PKG / "results/run-7/analysis.json"
SWEEP = PKG.parents[1] / "cache/src/ucsd-salad__python-pbt-eval/mutation-testing/data/param_sweep_times_df.csv"
OUT = PKG / "results/amendment-3-idn-check.json"
IDN = "src/hyperlink/test/test_hypothesis.py::TestHypothesisStrategies::test_hostnames_idn"


def found_at(tests, skip=None):
    idx = [t["foundidx"] + 1 for name, t in tests.items()
           if name != skip and t is not None and t.get("foundidx") is not None]
    return min(idx) if idx else None


def released_check():
    by = collections.defaultdict(list)
    idn_rows = idn_killed = 0
    with SWEEP.open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r["filename"] != "hyperlink":
                continue
            if r["test"] == IDN:
                idn_rows += 1
                idn_killed += r["status"] == "Killed"
            if r["status"] != "Killed" or r["foundidx"] in ("", "None"):
                continue
            by[r["mutation"].strip()].append((int(float(r["foundidx"])) + 1, r["test"]))
    late = sorted(m for m, v in by.items() if 100 < min(v)[0] <= 500)
    earliest = collections.Counter(min(by[m])[1].split("::")[-1] for m in late)
    without = collections.Counter()
    for m in late:
        other = [f for f, t in by[m] if t != IDN]
        w = min(other) if other else None
        without["no other PBT finds it" if w is None else
                "within 100" if w <= 100 else "late" if w <= 500 else "after 500"] += 1
    return {"sweep_sha256": hashlib.sha256(SWEEP.read_bytes()).hexdigest(),
            "hyperlink_late_ids": len(late),
            "earliest_test_of_late_ids": dict(earliest),
            "late_ids_without_this_test": dict(without),
            "rows_of_this_test": idn_rows, "rows_of_this_test_killed": idn_killed}


def main():
    per_run = {}
    baseline_idn = []
    for line in SESSIONS.read_text().splitlines():
        s = json.loads(line)
        if s["project"] != "hyperlink":
            continue
        if s["phase"] == "baseline":
            t = s["tests"].get(IDN)
            if t is not None and t.get("foundidx") is not None:
                baseline_idn.append({"run": s["run"], "found_at": t["foundidx"] + 1})
            continue
        if s["phase"] != "replicate":
            continue
        r = per_run.setdefault(str(s["run"]), {"late": 0, "late_without_idn": 0,
                                               "late_only_via_idn": 0, "n500": 0,
                                               "n500_without_idn": 0})
        fa = found_at(s["tests"])
        fb = found_at(s["tests"], skip=IDN)
        if fa is not None and fa <= 500:
            r["n500"] += 1
        if fb is not None and fb <= 500:
            r["n500_without_idn"] += 1
        if fa is not None and 100 < fa <= 500:
            r["late"] += 1
            if not (fb is not None and 100 < fb <= 500):
                r["late_only_via_idn"] += 1
        if fb is not None and 100 < fb <= 500:
            r["late_without_idn"] += 1

    sealed = json.loads(ANALYSIS.read_text())["A1_late_finds"]["per_run"]
    matches_sealed = all(per_run[k]["late"] == sealed[k]["hyperlink"]["late"] for k in per_run)
    late = [per_run[k]["late"] for k in sorted(per_run, key=int)]
    without = [per_run[k]["late_without_idn"] for k in sorted(per_run, key=int)]
    only = [per_run[k]["late_only_via_idn"] for k in sorted(per_run, key=int)]
    out = {
        "label": "authored diagnostic, post hoc (not in the sealed AMENDMENT-3 analysis)",
        "test": IDN,
        "inputs": {"results/run-7/sessions.jsonl": hashlib.sha256(SESSIONS.read_bytes()).hexdigest()},
        "late_count_matches_sealed_analysis": matches_sealed,
        "baseline_failures_of_test": baseline_idn,
        "hyperlink_late_per_run": late,
        "hyperlink_late_without_test_per_run": without,
        "hyperlink_late_only_via_test_per_run": only,
        "runs": len(late),
        "summary": {
            "late_total_over_runs": sum(late),
            "late_only_via_test_total_over_runs": sum(only),
            "late_without_test_min": min(without),
            "late_without_test_max": max(without),
            "late_without_test_mean": sum(without) / len(without),
        },
        "per_run": per_run,
        "released_sweep": released_check(),
    }
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out["summary"]), "matches_sealed", matches_sealed)
    print(json.dumps(out["released_sweep"]))


if __name__ == "__main__":
    main()
