"""Diagnostic after results/extension-validation.json: leave-one-test-out with tests keyed by the full
pytest id instead of project plus the last '::' segment.

The sealed run keys tests as '<project>::<function name>', so test functions with the same name in
different files or classes share a key. This script counts those collisions and recomputes the
leave-one-test-out range of the sBG error over every distinct test with a recorded find. It uses the
validator's own functions, not the producer's.

Usage: python validate/diag_loto_full_tests.py --out results/loto-full-tests-diagnostic.json
"""
import argparse
import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import validate_extension as V  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    with open(V.SWEEP, encoding="utf-8") as f:
        rows = V.parse_sweep(f.read())
    found = collections.Counter((r["project"], r["test"]) for r in rows if r["status"] == "Killed" and r["foundidx"] is not None)
    short = collections.defaultdict(list)
    for (p, t), n in found.items():
        short[f"{p}::{t.split('::')[-1]}"].append({"test": t, "rows_found": n})
    collisions = {k: v for k, v in short.items() if len(v) > 1}
    by_test = {}
    for (p, t), n in sorted(found.items()):
        keep = [r for r in rows if not (r["project"] == p and r["test"] == t)]
        by_test[f"{p}::{t}"] = {"rows_found": n, "sbg_error_pp": V.endpoint(V.view(V.mutation_units(keep), 100))["error_pp"]["sbg"]}
    errs = [x["sbg_error_pp"] for x in by_test.values()]
    rec = {"script": "validate/diag_loto_full_tests.py", "sweep_sha256": V.sha256_file(V.SWEEP),
           "short_keys": len(short), "distinct_tests": len(found), "colliding_short_keys": len(collisions),
           "tests_in_collisions": sum(len(v) for v in collisions.values()), "collisions": collisions,
           "min": min(errs), "max": max(errs),
           "argmin": min(by_test, key=lambda k: by_test[k]["sbg_error_pp"]),
           "argmax": max(by_test, key=lambda k: by_test[k]["sbg_error_pp"]), "by_test": by_test}
    with open(a.out, "x") as f:
        json.dump(rec, f, indent=1)
        f.write("\n")
    print(json.dumps({k: rec[k] for k in ("short_keys", "distinct_tests", "colliding_short_keys", "tests_in_collisions", "min", "max", "argmin", "argmax")}, indent=1))


if __name__ == "__main__":
    main()
