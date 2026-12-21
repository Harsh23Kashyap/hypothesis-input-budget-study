"""Non-author review checks for validate/validate_amendment1.py.

Covers two points the amended validator does not check directly:
1. results/run-3/run-meta.json says "amendment": 1 (so the record under validation is the amended run).
2. The leave-one-test-out key count from the raw sweep CSV: keys by full pytest id must number 147,
   keys by project plus the last "::" segment must number 136 (AMENDMENT-1.md), and the full-id key
   set must equal the key set in results/run-3/secondary.json.

Stdlib only; imports nothing from src/ or scripts/.

Usage:
  python3 validate/review_a1_validator.py --out results/amendment-1-validator-review.json
"""
import argparse
import csv
import hashlib
import json
import os

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.path.abspath(os.path.join(PKG, "..", ".."))
SWEEP = os.path.join(ROOT, "cache", "src", "ucsd-salad__python-pbt-eval", "mutation-testing", "data",
                     "param_sweep_times_df.csv")
SWEEP_SHA = "466d767afe98e0addfcfd1c63f9273d624ddc6fbdb08fb6215080ba98ad8cea4"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    checks = []

    def add(name, ok, detail):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    with open(SWEEP, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    add("sweep CSV sha256", sha == SWEEP_SHA, sha)

    with open(os.path.join(PKG, "results", "run-3", "run-meta.json")) as f:
        meta = json.load(f)
    add("run-3 run-meta.json amendment == 1", meta.get("amendment") == 1, f"amendment = {meta.get('amendment')!r}")

    full, short = set(), set()
    with open(SWEEP, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if r["status"] == "Killed" and r["foundidx"] != "None":
                full.add(f"{r['filename']}::{r['test']}")
                short.add((r["filename"], r["test"].split("::")[-1]))
    with open(os.path.join(PKG, "results", "run-3", "secondary.json")) as f:
        reported = set(json.load(f)["loto_sbg_error_pp"]["by_test"])
    add("full pytest id keys == 147", len(full) == 147, f"{len(full)} keys")
    add("last-segment keys == 136", len(short) == 136, f"{len(short)} keys")
    add("run-3 key set equals raw full-id key set", reported == full,
        f"reported {len(reported)}, only in reported {len(reported - full)}, only in raw {len(full - reported)}")

    rec = {"reviewer_note": "written by an agent other than the author of AMENDMENT-1.md and validate_amendment1.py",
           "passed": all(c["ok"] for c in checks), "checks": checks}
    with open(a.out, "x") as f:
        json.dump(rec, f, indent=1)
    print(json.dumps(rec, indent=1))


if __name__ == "__main__":
    main()
