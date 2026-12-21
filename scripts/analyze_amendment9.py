"""AMENDMENT-9 analysis (sealed): AMENDMENT-8's A3 and B1 identity counts on run-12 without the wall-clock field.

Usage: python3 -B scripts/analyze_amendment9.py run-12
Reuses the sealed AMENDMENT-8 functions unchanged except the pair comparison, which now compares the exit code
and totalcalls, validcount and foundidx (the statistics block's time field is wall-clock seconds). Writes
results/<run>-a9/analysis.json (refuses to overwrite); results/<run>/analysis.json stays as written.
"""
import importlib.util
import json
import os
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
KEYS = ("totalcalls", "validcount", "foundidx")


def load_a8():
    spec = importlib.util.spec_from_file_location("analyze_amendment8", os.path.join(PKG, "scripts", "analyze_amendment8.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def same(r, s):
    rt, st = r.get("test"), s.get("test")
    if r.get("rc") != s.get("rc") or (rt is None) != (st is None):
        return False
    return rt is None or all(rt[k] == st[k] for k in KEYS)


def main():
    run = sys.argv[1]
    a8 = load_a8()
    out_dir = os.path.join(PKG, "results", f"{run}-a9")
    out_path = os.path.join(out_dir, "analysis.json")
    if os.path.exists(out_path):
        sys.exit(f"refusing to overwrite {out_path}")
    rows = a8.read_jsonl(os.path.join(PKG, "results", run, "sessions.jsonl"))
    run8 = {r["index"]: r for r in a8.read_jsonl(os.path.join(PKG, "results", "run-8", "sessions.jsonl"))}
    d = [r for r in rows if r["arm"] == "default" and a8.valid(r)]
    a3_ident = sum(same(r, run8[r["index"]]) for r in d)
    nodb = {(r["chain"], r["mutation"]): r for r in rows if r["arm"] == "seeded_nodb"}
    pairs = [(r, nodb[(r["chain"], r["mutation"])]) for r in rows if r["arm"] == "shareddb"
             and (r["chain"], r["mutation"]) in nodb]
    both = [(r, s) for r, s in pairs if a8.valid(r) and a8.valid(s)]
    ident = sum(same(r, s) for r, s in both)
    res = {"amendment": 9, "run": run, "compared": ["rc"] + list(KEYS),
           "A3_identical_rc_and_statistics": a3_ident, "A3_pairs": len(d),
           "B1": {"pairs": len(pairs), "both_valid": len(both), "identical": ident,
                  "label": "database inert under the fork's default phases" if both and ident == len(both)
                  else "database changes outcomes"}}
    os.makedirs(out_dir, exist_ok=True)
    with open(out_path, "x") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
