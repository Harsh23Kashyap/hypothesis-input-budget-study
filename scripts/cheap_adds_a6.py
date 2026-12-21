"""Fix round 4 additions computed from files already on disk (no session runs here).

Usage: python3 -B scripts/cheap_adds_a6.py
Writes results/amendment-6-prior-evidence.json (refuses to overwrite):
- per-PBT failure counts on unmutated code from run-7's 40 baseline sessions (20 per project), with Wilson intervals;
- zero-event bounds for the 0 discordant pairs among the 420 AMENDMENT-5 pairs of the 21 late-only ids, and for
  the 0 of 1,480 pairs outside id 109;
- id 117: its source line, the loop that guards it, and its 20 run-9 pairs;
- the 25 late finds left without test_hostnames_idn, by the test that records them, with run-7's unpaired find rate
  of that test on those ids.
"""
import csv
import json
import math
import os
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.path.abspath(os.path.join(PKG, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "toolkit"))
from prt import integrity  # noqa: E402

SWEEP = os.path.join(ROOT, "cache", "src", "ucsd-salad__python-pbt-eval", "mutation-testing", "data", "param_sweep_times_df.csv")
TREE_HL = os.path.join(ROOT, "cache", "src", "python-hyper__hyperlink@ec7d1726")
IDN = "src/hyperlink/test/test_hypothesis.py::TestHypothesisStrategies::test_hostnames_idn"
LATE_ONLY_21 = [18, 117, 258, 308, 324, 375, 388, 401, 415, 460, 471, 496, 597, 618, 625, 639, 834, 898, 948, 1008, 1083]
Z = 1.959963984540054
OUT = os.path.join(PKG, "results", "amendment-6-prior-evidence.json")


def wilson(k, n, z=Z):
    if n == 0:
        return [None, None]
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [round(100 * max(0.0, c - h), 2), round(100 * min(1.0, c + h), 2)]


def zero_event(n):
    """Upper bounds in percent for 0 events in n trials: Clopper-Pearson two-sided 95%, one-sided 95%, rule of three."""
    return {"n": n, "events": 0, "clopper_pearson_two_sided_95_upper": round(100 * (1 - 0.025 ** (1 / n)), 3),
            "one_sided_95_upper": round(100 * (1 - 0.05 ** (1 / n)), 3), "rule_of_three": round(100 * 3 / n, 3)}


def jsonl(rel):
    with open(os.path.join(PKG, rel)) as f:
        return [json.loads(line) for line in f]


def baseline_counts(run7):
    out = {}
    for proj in ("hpack", "hyperlink"):
        rows = [r for r in run7 if r["phase"] == "baseline" and r["project"] == proj]
        tests = sorted({t for r in rows for t in (r["tests"] or {})})
        per = {}
        for t in tests:
            n = sum(1 for r in rows if (r["tests"] or {}).get(t))
            k = sum(1 for r in rows if (r["tests"] or {}).get(t) and r["tests"][t]["foundidx"] is not None)
            per[t] = {"failures": k, "sessions": n, "rate_pct": round(100 * k / n, 2), "wilson_95_pct": wilson(k, n)}
        out[proj] = {"sessions": len(rows), "rc": sorted({r["rc"] for r in rows}), "tests": per}
    return out


def released_late_without_idn():
    """Released Killed ids of hpack and hyperlink whose earliest find by a PBT other than test_hostnames_idn is after input 100."""
    per = {}
    with open(SWEEP, newline="") as f:
        for r in csv.DictReader(f):
            if r["filename"] not in ("hpack", "hyperlink") or r["status"] != "Killed":
                continue
            if r["foundidx"] in ("", "None", "nan") or r["test"] == IDN:
                continue
            per.setdefault((r["filename"], int(r["mutation"])), {})[r["test"]] = int(float(r["foundidx"])) + 1
    late = []
    for (proj, m), d in sorted(per.items()):
        first = min(d.values())
        if first > 100:
            late.append({"project": proj, "mutation": m, "found_at": first,
                         "tests": sorted(t for t, v in d.items() if v == first), "finding_tests": len(d)})
    return late


def run7_rates(run7, late):
    out = {}
    for row in late:
        t = row["tests"][0]
        reps = [r for r in run7 if r["phase"] == "replicate" and r["project"] == row["project"] and r["mutation"] == row["mutation"]
                and (r["tests"] or {}).get(t)]
        k = sum(1 for r in reps if r["tests"][t]["foundidx"] is not None)
        out.setdefault(t, {"ids": 0, "sessions": 0, "finds": 0, "per_id": {}})
        out[t]["ids"] += 1
        out[t]["sessions"] += len(reps)
        out[t]["finds"] += k
        out[t]["per_id"][str(row["mutation"])] = [k, len(reps)]
    for t, v in out.items():
        v["rate_pct"] = round(100 * v["finds"] / v["sessions"], 2) if v["sessions"] else None
        v["wilson_95_pct_descriptive"] = wilson(v["finds"], v["sessions"])
    return out


def run9_pairs():
    rows = jsonl("results/run-9/sessions.jsonl")
    arms = {}
    for r in rows:
        t = r.get("test")
        arms.setdefault((r["mutation"], r["pair"]), {})[r["arm"]] = None if t is None else (t["totalcalls"], t["validcount"], t["foundidx"])
    late = [(m, j) for (m, j) in arms if m in LATE_ONLY_21]
    discord = sum(1 for k in late if arms[k]["wt"] != arms[k]["mutant"])
    rest = [(m, j) for (m, j) in arms if m != 109]
    discord_rest = sum(1 for k in rest if arms[k]["wt"] != arms[k]["mutant"])
    p117 = [arms[(117, j)] for j in range(1, 21)]
    return {"late_only_pairs": len(late), "late_only_discordant": discord, "pairs_outside_109": len(rest),
            "outside_109_discordant": discord_rest, "id_117": {"pairs": 20, "identical": sum(1 for a in p117 if a["wt"] == a["mutant"]),
                                                               "both_fail": sum(1 for a in p117 if a["wt"][2] is not None and a["mutant"][2] is not None),
                                                               "neither_fails": sum(1 for a in p117 if a["wt"][2] is None and a["mutant"][2] is None)}}


def id117_source():
    with open(os.path.join(TREE_HL, "src", "hyperlink", "hypothesis.py")) as f:
        lines = f.read().splitlines()
    return {"file": "src/hyperlink/hypothesis.py", "line": 245, "source": lines[244].strip(), "guard_line": 244, "guard": lines[243].strip(),
            "mutant": "labels = labels[:-2]",
            "reading": "the mutated line runs only when the drawn labels joined with dots exceed 252 characters; there it drops two "
                       "labels instead of one, so the mutant's host name is a strict prefix of the unmutated one on those inputs only"}


def main():
    if os.path.exists(OUT):
        sys.exit(f"refusing to overwrite {OUT}")
    run7 = jsonl("results/run-7/sessions.jsonl")
    late = released_late_without_idn()
    pairs = run9_pairs()
    by_test = {}
    for row in late:
        by_test.setdefault(row["tests"][0], []).append(row["mutation"])
    out = {"kind": "authored diagnostic, post hoc, from files on disk; no session ran",
           "inputs_sha256": {"run-7/sessions.jsonl": integrity.sha256_file(os.path.join(PKG, "results", "run-7", "sessions.jsonl")),
                             "run-9/sessions.jsonl": integrity.sha256_file(os.path.join(PKG, "results", "run-9", "sessions.jsonl")),
                             "sweep": integrity.sha256_file(SWEEP)},
           "run7_baseline": baseline_counts(run7),
           "a5_discordance": {**pairs, "bound_late_only": zero_event(pairs["late_only_pairs"]),
                              "bound_outside_109": zero_event(pairs["pairs_outside_109"]),
                              "note": "pairs are treated as independent trials; the 420 pairs are 20 per id over 21 ids, so the bound "
                                      "is for a pair drawn from these 21 ids in this setup, not for any single id"},
           "id_117": id117_source(),
           "late_without_idn": {"count": len(late), "by_test": {t: sorted(v) for t, v in by_test.items()}, "rows": late},
           "run7_unpaired_find_rate_on_those_ids": run7_rates(run7, late)}
    with integrity.open_new(OUT) as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    print(json.dumps({"late": len(late), "by_test": {t: len(v) for t, v in by_test.items()},
                      "a5": pairs, "bound": out["a5_discordance"]["bound_late_only"]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
