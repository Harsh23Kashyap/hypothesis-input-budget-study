"""Mutations in the released sweep that only test_hostnames_idn finds, split at input 100.

Reconciles the Fig. 24 total with the test removed (337 to 313) with the 21 late finds.
Authored diagnostic, post hoc, released-output replay; stdlib only.
"""

import csv
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
SWEEP = PKG.parents[1] / "cache/src/ucsd-salad__python-pbt-eval/mutation-testing/data/param_sweep_times_df.csv"
SWEEP_SHA256 = "466d767afe98e0addfcfd1c63f9273d624ddc6fbdb08fb6215080ba98ad8cea4"
OUT = PKG / "results/amendment-5-idn-only-reconcile.json"
TEST = "test_hostnames_idn"


def main():
    digest = hashlib.sha256(SWEEP.read_bytes()).hexdigest()
    if digest != SWEEP_SHA256:
        sys.exit(f"sweep sha256 {digest} does not match {SWEEP_SHA256}")
    finds = defaultdict(list)
    with SWEEP.open(newline="") as fh:
        for row in csv.DictReader(fh):
            if row["status"] != "Killed" or row["foundidx"] in ("", "None", "nan"):
                continue
            key = (row["filename"].strip(), row["mutation"].strip())
            finds[key].append((int(float(row["foundidx"])) + 1, TEST in row["test"]))
    total = len(finds)
    only = sorted(
        (min(at for at, _ in v), k) for k, v in finds.items() if all(is_idn for _, is_idn in v)
    )
    within = [{"project": k[0], "mutation": int(k[1]), "found_at": at} for at, k in only if at <= 100]
    late = [{"project": k[0], "mutation": int(k[1]), "found_at": at} for at, k in only if at > 100]
    result = {
        "label": "authored diagnostic, post hoc, released-output replay",
        "sweep_sha256": digest,
        "rule": "status Killed, foundidx recorded, found_at = foundidx + 1; a mutation is idn-only if every such row is test_hostnames_idn",
        "found_by_500_with_test": total,
        "idn_only": len(only),
        "found_by_500_without_test": total - len(only),
        "idn_only_within_100": len(within),
        "idn_only_after_100": len(late),
        "within_100": within,
        "after_100_ids": [x["mutation"] for x in late],
    }
    OUT.write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k not in ("within_100", "after_100_ids")}))


if __name__ == "__main__":
    main()
