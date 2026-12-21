"""Second implementation for AMENDMENT-3 (run-7). Imports nothing from src/ or scripts/.

Reads the raw receipts of results/receipts/run-7/ with its own line parser, the released sweep CSV with the
csv module, AMENDMENT-3.md's definitions and PROTOCOL.md's model definitions, and recomputes: session counts,
seeds, test lists, the hpack identity mappings (from file mutant counts and the released log order), the
identity scores and choice, A1 to A3 exactly, and A4 with its own likelihoods (tolerance 0.01 points).
Then plants corruptions in copies of sessions.jsonl, analysis.json and the parsed receipts and checks that each
one is rejected.

Usage: environment/.venv/bin/python -B validate/validate_amendment3.py --out results/amendment-3-validation.json
"""
import argparse
import copy
import csv
import gzip
import hashlib
import itertools
import json
import math
import os
import re
import statistics
import sys

import numpy as np
from scipy.optimize import minimize, minimize_scalar
from scipy.special import betaln

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.path.abspath(os.path.join(PKG, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "toolkit"))
from prt import integrity  # noqa: E402

DATA = os.path.join(ROOT, "cache", "src", "ucsd-salad__python-pbt-eval", "mutation-testing", "data")
SWEEP = os.path.join(DATA, "param_sweep_times_df.csv")
RAW_LOG = os.path.join(DATA, "raw_data", "param_sweep", "{}.txt")
SWEEP_SHA = "466d767afe98e0addfcfd1c63f9273d624ddc6fbdb08fb6215080ba98ad8cea4"
RUN = os.path.join(PKG, "results", "run-7")
PROJECTS = ("hpack", "hyperlink")
SEALS = ["results/freeze.json", "results/freeze-amendment-1.json", "results/freeze-amendment-2.json",
         "results/freeze-amendment-3.json", "results/freeze-amendment-3-analysis.json"]
C, H, R = 100, 500, 20
TOL_PP = 0.01
MARKER = re.compile(r"^\|{8}$")


def parse_receipt_stdout(stdout):
    """Forked-Hypothesis statistics blocks: a |||||||| line, the node id, then bbb* lines."""
    out, cur, dup = {}, None, []
    for line in stdout.splitlines():
        s = line.strip()
        if MARKER.match(s):
            if cur and cur.get("node") and "totalcalls" in cur:
                if cur["node"] in out:
                    dup.append(cur["node"])
                out[cur.pop("node")] = cur
            cur = {}
            continue
        if cur is None:
            continue
        if "node" not in cur:
            if s:
                cur["node"] = s
            continue
        key, sep, val = s.partition(":")
        if not sep:
            continue
        if key == "bbbtotalex":
            cur["totalcalls"] = int(val)
        elif key == "bbbtotalvalid":
            cur["validcount"] = int(val)
        elif key == "bbbfirstbug":
            cur["foundidx"] = None if val == "None" else int(val)
        elif key == "bbboverallruntime":
            cur["time"] = float(val)
    return out, dup


def load_receipts(names):
    out = {}
    for n in names:
        with gzip.open(os.path.join(PKG, "results", "receipts", "run-7", n + ".json.gz")) as f:
            r = json.load(f)
        stats, dup = parse_receipt_stdout(r["stdout"])
        seed = next((int(a.split("=", 1)[1]) for a in r["cmd"] if a.startswith("--hypothesis-seed=")), None)
        nodes = [a for a in r["cmd"] if "::" in a]
        out[n] = {"stats": stats, "dup": dup, "seed": seed, "nodes": nodes, "rc": r["returncode"],
                  "timed_out": r["timed_out"], "input_sha256": r["input_sha256"]}
    return out


def load_sweep():
    with open(SWEEP, newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["mutation"] = int(r["mutation"].strip())
        r["validcount"] = int(r["validcount"])
        r["foundidx"] = None if r["foundidx"] in ("None", "", "nan") else int(r["foundidx"])
    return rows


def seed_rule(project, mutation, run):
    return int(hashlib.sha256(f"amendment-3:{project}:{mutation}:{run}".encode()).hexdigest()[:12], 16)


# A4 models, written from PROTOCOL.md "Methods" and AMENDMENT-1 (Goel-Okumoto with a profiled out).

def mutation_table(rows):
    """Per (filename, mutation): K = min foundidx + 1 over Killed rows with a recorded foundidx; V = max validcount."""
    tab = {}
    for r in rows:
        key = (r["filename"], r["mutation"])
        k, v = tab.get(key, (math.inf, -1))
        if r["status"] == "Killed" and r["foundidx"] is not None:
            k = min(k, r["foundidx"] + 1)
        tab[key] = (k, max(v, r["validcount"]))
    return list(tab.values())


def view(tab):
    events = [k - 1 for k, v in tab if 2 <= k <= C]
    cens = [min(v, C) - 1 for k, v in tab if k > C and min(v, C) - 1 >= 1]
    at_risk = sum(1 for k, v in tab if k > C and v >= C)
    d_c = sum(1 for k, v in tab if k <= C)
    d_h = sum(1 for k, v in tab if k <= H)
    return np.array(events, float), np.array(cens, float), at_risk, d_c, d_h


def fit_sbg(ev, ce):
    ue, ne = np.unique(ev, return_counts=True)
    uc, nc = np.unique(ce, return_counts=True)

    def nll(x):
        a, b = math.exp(x[0]), math.exp(x[1])
        base = betaln(a, b)
        return -(np.sum(ne * (betaln(a + 1, b + ue - 1) - base)) + np.sum(nc * (betaln(a, b + uc) - base)))

    best = None
    for s in itertools.product((-6, -3, 0, 3, 6), repeat=2):
        r = minimize(nll, s, method="L-BFGS-B", bounds=[(-10, 10), (-10, 10)])
        r2 = minimize(nll, r.x, method="Nelder-Mead", options={"xatol": 1e-10, "fatol": 1e-12, "maxiter": 4000})
        x = np.clip(r2.x, -10, 10)
        val = nll(x)
        if best is None or val < best[0]:
            best = (val, x)
    return math.exp(best[1][0]), math.exp(best[1][1])


def sbg_pred(a, b, at_risk):
    return at_risk * (1 - math.exp(betaln(a, b + H - 1) - betaln(a, b + C - 1)))


def fit_go(ev):
    n, s, T = len(ev), float(np.sum(ev)), C - 1.0
    if n == 0:
        return 0.0, 1.0

    def nll(lb):
        b = math.exp(lb)
        return -(n * math.log(b) - b * s - n * math.log(-math.expm1(-b * T)))

    grid = np.linspace(-15, 3, 1801)
    vals = [nll(g) for g in grid]
    i = int(np.argmin(vals))
    lo, hi = grid[max(i - 1, 0)], grid[min(i + 1, len(grid) - 1)]
    r = minimize_scalar(nll, bounds=(lo, hi), method="bounded", options={"xatol": 1e-12})
    lb = r.x if r.fun <= vals[i] else grid[i]
    b = math.exp(lb)
    return n / -math.expm1(-b * T), b


def go_pred(a, b):
    return a * (math.exp(-b * (C - 1)) - math.exp(-b * (H - 1)))


def fit_mo(ev):
    T = C - 1.0

    def nll(x):
        lam, th = math.exp(x[0]), math.exp(x[1])
        return -(len(ev) * math.log(lam) - np.sum(np.log1p(lam * th * ev)) - math.log1p(lam * th * T) / th)

    best = None
    for s in itertools.product((-6, -3, 0, 2), (-8, -4, -1, 2)):
        r = minimize(nll, s, method="Nelder-Mead", options={"xatol": 1e-10, "fatol": 1e-12, "maxiter": 6000})
        if best is None or r.fun < best.fun:
            best = r
    return math.exp(best.x[0]), math.exp(best.x[1])


def mo_pred(lam, th):
    return (math.log1p(lam * th * (H - 1)) - math.log1p(lam * th * (C - 1))) / th


def endpoint(rows):
    ev, ce, at_risk, d_c, d_h = view(mutation_table(rows))
    obs = d_c / d_h
    preds = {"sbg": sbg_pred(*fit_sbg(ev, ce), at_risk), "goel_okumoto": go_pred(*fit_go(ev)),
             "musa_okumoto": mo_pred(*fit_mo(ev)), "none": 0.0}
    share = {k: d_c / (d_c + v) for k, v in preds.items()}
    err = {k: 100 * (share[k] - obs) for k in preds}
    return {"observed_additions": d_h - d_c, "observed_share": obs, "predicted_share": share,
            "D": abs(err["goel_okumoto"]) - abs(err["sbg"]), "D_musa_okumoto": abs(err["musa_okumoto"]) - abs(err["sbg"]),
            **{f"{k}_error_pp": v for k, v in err.items()}, **{f"{k}_predicted_additions": v for k, v in preds.items()}}


def replaced_rows(sweep, run_rows, released_pairs_only):
    keep = [r for r in sweep if r["filename"] not in PROJECTS]
    released = {(r["filename"], r["mutation"]) : set() for r in sweep if r["filename"] in PROJECTS}
    for r in sweep:
        if r["filename"] in PROJECTS:
            released[(r["filename"], r["mutation"])].add(r["test"])
    out = list(keep)
    for (p, m), tests in released.items():
        st = run_rows[(p, m)]
        use = {t: v for t, v in st.items() if (t in tests or not released_pairs_only)}
        hit = any(v and v.get("foundidx") is not None for v in st.values())
        for t, v in use.items():
            out.append({"filename": p, "mutation": m, "test": t, "status": "Killed" if hit else "Survived",
                        "validcount": v["validcount"] if v else 0, "foundidx": v["foundidx"] if v else None})
    return out


def summ(vals):
    return {"n": len(vals), "mean": statistics.mean(vals), "sd": statistics.stdev(vals), "min": min(vals),
            "max": max(vals), "median": statistics.median(vals)}


def file_order_mappings(counts, printed, wanted):
    """Every file order (files with mutants) under which sorting the released ids by (filename, id) gives the log order."""
    files = sorted(counts)
    found = {}
    for order in itertools.permutations(files):
        start, ranges = 1, []
        for f in order:
            ranges.append((f, start, start + counts[f] - 1))
            start += counts[f]
        loc = {}
        for i in wanted:
            hit = [(f, i - lo) for f, lo, hi in ranges if lo <= i <= hi]
            loc[i] = hit[0] if hit else None
        if any(v is None for v in loc.values()):
            continue
        if [i for i in sorted(wanted, key=lambda i: (loc[i][0], i))] != [i for i in printed if i in wanted]:
            continue
        found.setdefault(tuple(sorted(loc.items())), []).append(order)
    return found


def recompute(sessions, receipts, sweep, meta, ident_file):
    """Everything from receipts + sweep; sessions.jsonl and the identity file are only used for their bookkeeping fields."""
    rel = {p: {} for p in PROJECTS}
    rel_tests = {p: set() for p in PROJECTS}
    rel_found = {p: {} for p in PROJECTS}
    pairs0 = []
    for r in sweep:
        p = r["filename"]
        if p not in PROJECTS:
            continue
        rel_tests[p].add(r["test"])
        rel_found[p].setdefault(r["mutation"], set())
        k = rel[p].get(r["mutation"], math.inf)
        if r["status"] == "Killed" and r["foundidx"] is not None:
            k = min(k, r["foundidx"] + 1)
        if r["foundidx"] is not None:
            rel_found[p][r["mutation"]].add(r["test"])
        if r["foundidx"] == 0:
            pairs0.append((p, r["mutation"], r["test"]))
        rel[p][r["mutation"]] = k
    st = {n: receipts[n]["stats"] for n in receipts}
    reps = [s for s in sessions if s["phase"] == "replicate"]

    def fa(name, tests):
        hits = [st[name][t]["foundidx"] + 1 for t in tests if t in st[name] and st[name][t]["foundidx"] is not None]
        return min(hits) if hits else None

    out = {"released_late": {p: sum(1 for k in rel[p].values() if C < k <= H) for p in PROJECTS}}
    out["released_late"]["total"] = sum(out["released_late"].values())
    by = {(s["run"], s["project"], s["mutation"]): s["name"] for s in reps}
    per_run, a2 = {}, {p: {} for p in PROJECTS}
    run_tables = {}
    for r in range(1, R + 1):
        d = {}
        rows = {}
        for p in PROJECTS:
            tests = meta["tests"][p]
            f = {m: fa(by[(r, p, m)], tests) for m in rel[p]}
            n100 = sum(1 for v in f.values() if v is not None and v <= C)
            n500 = sum(1 for v in f.values() if v is not None and v <= H)
            d[p] = {"n100": n100, "n500": n500, "late": n500 - n100}
            for m, v in f.items():
                e = a2[p].setdefault(m, {"sessions": 0, "found_100": 0, "found_500": 0})
                e["sessions"] += 1
                e["found_100"] += v is not None and v <= C
                e["found_500"] += v is not None and v <= H
                rows[(p, m)] = {t: st[by[(r, p, m)]].get(t) for t in tests}
        d["total_late"] = d["hpack"]["late"] + d["hyperlink"]["late"]
        per_run[str(r)] = d
        run_tables[r] = rows
    out["per_run"] = per_run
    tot = [per_run[str(r)]["total_late"] for r in range(1, R + 1)]
    out["late"] = {p: summ([per_run[str(r)][p]["late"] for r in range(1, R + 1)]) for p in PROJECTS}
    out["total_late"] = summ(tot)
    rl = out["released_late"]["total"]
    out["released_position"] = {"runs_below": sum(t < rl for t in tot), "runs_equal": sum(t == rl for t in tot),
                                "runs_above": sum(t > rl for t in tot), "label": "typical" if min(tot) <= rl <= max(tot) else "atypical"}
    for p in PROJECTS:
        for m, e in a2[p].items():
            e["released_K"] = rel[p][m] if rel[p][m] != math.inf else None
    out["A2"] = a2
    out["A2_counts"] = {p: {"always": sum(e["found_500"] == R for e in a2[p].values()),
                            "never": sum(e["found_500"] == 0 for e in a2[p].values()),
                            "some": sum(0 < e["found_500"] < R for e in a2[p].values())} for p in PROJECTS}
    a3 = []
    for p, m, t in pairs0:
        n0 = sum(1 for r in range(1, R + 1) if (st[by[(r, p, m)]].get(t) or {}).get("foundidx") == 0)
        a3.append({"project": p, "mutation": m, "test": t, "found_at_first_input": n0,
                   "class": "all" if n0 == R else ("none" if n0 == 0 else "some")})
    out["A3"] = a3
    base = [s for s in sessions if s["phase"] == "baseline"]
    bt = {}
    for s in base:
        for t in meta["tests"][s["project"]]:
            e = bt.setdefault(t, {"sessions": 0, "finds": 0, "missing": 0})
            e["sessions"] += 1
            v = st[s["name"]].get(t)
            e["missing"] += v is None
            e["finds"] += bool(v) and v["foundidx"] is not None
    out["A3_baseline"] = bt

    # identity: mappings from counts and log order, then scores from identity receipts
    counts = {k.split(":", 1)[1]: v for k, v in meta["file_mutant_counts"].items() if k.startswith("hpack:")}
    fm = ident_file["mappings"]
    printed = [int(x.group(1)) for x in (re.match(r"^(\d+) :", line) for line in open(RAW_LOG.format("hpack"))) if x]
    ids = sorted(rel["hpack"])
    derived = None
    for sc in range(0, 40):
        c2 = dict(counts, **{"src/hpack/struct.py": sc})
        maps = file_order_mappings(c2, printed, ids)
        if len(maps) == len(fm) and all(
                tuple(sorted((int(i), tuple(v)) for i, v in m["mapping"].items())) in maps for m in fm):
            derived = {"struct_py_mutants": sc, "mappings": len(maps), "orders": sum(len(v) for v in maps.values())}
            break
    out["identity_derivation"] = derived
    ident_sessions = {(s["file"], s["local"]): s["name"] for s in sessions if s["phase"] == "identity"}
    outcomes = {loc: {t for t, v in st[n].items() if v["foundidx"] is not None and t in meta["tests"]["hpack"]}
                for loc, n in ident_sessions.items()}
    scores = []
    for k, m in enumerate(fm):
        agree = sum(1 for i, loc in m["mapping"].items() if outcomes.get(tuple(loc)) == rel_found["hpack"].get(int(i), set()))
        scores.append({"index": k, "agree": agree, "n": len(m["mapping"])})
    best = max(scores, key=lambda s: (s["agree"], -s["index"]))
    lead = best["agree"] - max(s["agree"] for s in scores if s["index"] != best["index"])
    out["identity"] = {"index": best["index"], "agree": best["agree"], "n": best["n"], "lead": lead, "confirmed": lead >= 5}
    out["identity_scores"] = scores

    # A4
    def ep(rows_by_pair):
        return endpoint(replaced_rows(sweep, rows_by_pair, True)), endpoint(replaced_rows(sweep, rows_by_pair, False))
    released_ep = endpoint(sweep)
    a4 = {"released_refit": released_ep, "per_run": {}, "per_run_all_pairs": {}}
    for r in range(1, R + 1):
        a, b = ep(run_tables[r])
        a4["per_run"][str(r)] = a
        a4["per_run_all_pairs"][str(r)] = b
    out["A4"] = a4
    return out


def check_all(sessions, analysis, receipts, rc, meta, run_end, ident_file, sweep_sha, sessions_sha):
    checks = []

    def add(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    add("sweep sha256 equals PROTOCOL.md", sweep_sha == SWEEP_SHA == meta["sweep_sha256"] == analysis["inputs"]["sweep_sha256"], sweep_sha)
    add("analysis input hash equals sessions.jsonl", analysis["inputs"]["sessions_sha256"] == sessions_sha, sessions_sha)
    freeze = integrity.sha256_file(os.path.join(PKG, "environment", "a3", "freeze.txt"))
    add("freeze.txt sha256 equals run-meta", freeze == meta["freeze_txt_sha256"], freeze)
    for s in SEALS:
        bad = integrity.check_seal(PKG, s)
        add(f"seal intact: {s}", not bad, str(bad)[:200])

    phases = {ph: [s for s in sessions if s["phase"] == ph] for ph in ("baseline", "identity", "replicate")}
    names = [s["name"] for s in sessions]
    add("session names unique", len(names) == len(set(names)), f"{len(names)} rows")
    add("every session has a receipt and every receipt a session", set(names) == set(receipts), f"{len(receipts)} receipts")
    add("3,460 replicate sessions = 20 runs x (98 + 75) ids", len(phases["replicate"]) == R * (98 + 75)
        and len({(s["run"], s["project"], s["mutation"]) for s in phases["replicate"]}) == R * 173, str(len(phases["replicate"])))
    add("40 baselines, 20 per project", len(phases["baseline"]) == 40 and all(
        sum(s["project"] == p for s in phases["baseline"]) == 20 for p in PROJECTS))
    add("379 identity sessions", len(phases["identity"]) == 379 == len({(s["file"], s["local"]) for s in phases["identity"]}))
    seeds_ok = all(receipts[s["name"]]["seed"] == s["seed"] == seed_rule(
        s["project"], s["mutation"] if s["phase"] == "replicate" else ("baseline" if s["phase"] == "baseline" else f"{s['file']}:{s['local']}"),
        s["run"] if s["phase"] != "identity" else "identity") for s in sessions if s["name"] in receipts)
    add("every seed follows the sealed rule and equals the receipt's command", seeds_ok)
    add("every receipt runs exactly the project's released PBTs", all(
        receipts[s["name"]]["nodes"] == meta["tests"][s["project"]] for s in sessions if s["name"] in receipts)
        and all(sorted(meta["tests"][p]) == sorted(rc["rel_tests"][p]) for p in PROJECTS))
    mism = []
    for s in sessions:
        rec = receipts.get(s["name"])
        if rec is None:
            continue
        for t in meta["tests"][s["project"]]:
            a = s["tests"].get(t)
            b = rec["stats"].get(t)
            if (a is None) != (b is None) or (a and any(a[k] != b.get(k) for k in ("totalcalls", "validcount", "foundidx", "time"))):
                mism.append((s["name"], t))
        if s.get("rc") != rec["rc"]:
            mism.append((s["name"], "rc"))
    add("sessions.jsonl test stats equal the receipts' stdout, parsed independently", not mism, f"{len(mism)} mismatches {mism[:3]}")
    add("no duplicated statistics block in any receipt", not any(r["dup"] for r in receipts.values()))
    found_at_bad = [s["name"] for s in sessions if s["name"] in receipts and s.get("found_at") != (
        min([v["foundidx"] + 1 for t, v in receipts[s["name"]]["stats"].items() if v["foundidx"] is not None
             and t in meta["tests"][s["project"]]], default=None))]
    add("found_at = min over the project's PBTs of foundidx + 1", not found_at_bad, str(found_at_bad[:3]))
    miss = sum(1 for s in sessions if s["name"] in receipts and any(receipts[s["name"]]["stats"].get(t) is None for t in meta["tests"][s["project"]]))
    rcc = {}
    for s in sessions:
        if s["name"] in receipts:
            key = str(receipts[s["name"]]["rc"])
            rcc[key] = rcc.get(key, 0) + 1
    add("run-end counts", run_end["sessions"] == len(sessions) and run_end["missing_stats_sessions"] == miss
        and run_end["rc_counts"] == rcc and run_end["timed_out"] == sum(r["timed_out"] for r in receipts.values())
        and run_end["errors"] == sum("error" in s for s in sessions), f"missing {miss}, rc {rcc}")
    rep_missing = sum(1 for s in phases["replicate"] if any(receipts[s["name"]]["stats"].get(t) is None for t in meta["tests"][s["project"]]))
    add("no replicate session is missing a statistics block", rep_missing == 0 and analysis["sessions"]["replicate_failed"] == 0)
    ch = ident_file["choice"]
    chosen = {i: tuple(v) for i, v in ident_file["mappings"][ch["index"]]["mapping"].items()}
    add("hpack replicates use the chosen mapping's mutants", all(
        (s["file"], s["local"]) == chosen[str(s["mutation"])] for s in phases["replicate"] if s["project"] == "hpack"))
    add("every mutant receipt records the mutated file's hash", all(
        len(receipts[s["name"]]["input_sha256"]) == 1 for s in sessions if s["phase"] != "baseline"))

    add("identity mappings rederived from file mutant counts and the released log order", rc["identity_derivation"] is not None,
        json.dumps(rc["identity_derivation"]))
    add("identity scores recomputed exactly", [s["agree"] for s in rc["identity_scores"]] == [s["agree"] for s in ident_file["scores"]])
    add("identity choice, lead and label recomputed", rc["identity"] == ch == run_end["identity_choice"] == analysis["identity"],
        json.dumps(rc["identity"]))

    A1 = analysis["A1_late_finds"]
    add("A1 released late finds (22, 24, 46)", A1["released"] == rc["released_late"], json.dumps(rc["released_late"]))
    add("A1 per-run counts exact", A1["per_run"] == rc["per_run"])
    for p in PROJECTS:
        add(f"A1 {p} summary exact", all(A1["late"][p][k] == v for k, v in rc["late"][p].items()))
    add("A1 total summary exact", all(A1["total_late"][k] == v for k, v in rc["total_late"].items()), json.dumps(rc["total_late"]))
    add("A1 released position and label", A1["released_position"] == rc["released_position"], json.dumps(rc["released_position"]))
    A2 = analysis["A2_per_id"]
    add("A2 per-id counts exact", all(A2[p]["ids"][str(m)] == e for p in PROJECTS for m, e in rc["A2"][p].items())
        and all(len(A2[p]["ids"]) == len(rc["A2"][p]) for p in PROJECTS))
    add("A2 always, never, some", all({k: A2[p][k] for k in ("always", "never", "some")} == rc["A2_counts"][p] for p in PROJECTS),
        json.dumps(rc["A2_counts"]))
    A3 = analysis["A3_first_input"]
    mine = sorted((x["project"], x["mutation"], x["test"], x["found_at_first_input"], x["class"]) for x in rc["A3"])
    theirs = sorted((x["project"], x["mutation"], x["test"], x["found_at_first_input"], x["class"]) for x in A3["pairs"])
    add("A3 released foundidx-0 pairs and classes", mine == theirs and A3["released_pairs_foundidx0"] == len(mine) == 3, json.dumps(mine))
    add("A3 class counts", A3["counts"] == {c: sum(x[4] == c for x in mine) for c in ("all", "none", "some")})
    add("A3 baseline per-test failure counts", A3["baseline"]["per_test"] == rc["A3_baseline"] and A3["baseline"]["sessions"] == 40)

    A4 = analysis["A4_refit"]
    keys = ["D", "D_musa_okumoto", "sbg_error_pp", "goel_okumoto_error_pp", "musa_okumoto_error_pp", "none_error_pp"]
    rr = rc["A4"]["released_refit"]
    worst = max(abs(A4["released_refit"][k] - rr[k]) for k in keys)
    add("A4 released refit within 0.01 points (D 6.85, sBG 6.49)", worst <= TOL_PP and A4["released_refit"]["observed_additions"] == 46,
        f"max abs diff {worst:.2e}; D {rr['D']:.4f}, sBG {rr['sbg_error_pp']:.4f}")
    diffs = [abs(A4["per_run"][r][k] - rc["A4"]["per_run"][r][k]) for r in rc["A4"]["per_run"] for k in keys]
    add("A4 per-run refits within 0.01 points", max(diffs) <= TOL_PP and all(
        A4["per_run"][r]["observed_additions"] == rc["A4"]["per_run"][r]["observed_additions"] for r in rc["A4"]["per_run"]),
        f"max abs diff {max(diffs):.2e} over {len(diffs)} values")
    pr = [rc["A4"]["per_run"][str(r)] for r in range(1, R + 1)]
    nD = sum(x["D"] > 0 for x in pr)
    n3 = sum(abs(x["sbg_error_pp"]) <= 3 for x in pr)
    nmo = sum(abs(x["musa_okumoto_error_pp"]) < abs(x["sbg_error_pp"]) for x in pr)
    add("A4 run counts (D > 0, sBG within 3, MO closer)", (A4["runs_D_positive"], A4["runs_sbg_within_3"], A4["runs_mo_closer_than_sbg"]) == (nD, n3, nmo),
        f"{nD}, {n3}, {nmo} of 20")
    for k in ("D", "sbg_error_pp", "D_musa_okumoto"):
        v = [x[k] for x in pr]
        add(f"A4 {k} median, min, max within 0.01", all(abs(A4["summary"][k][s] - f(v)) <= TOL_PP for s, f in
                                                       (("median", statistics.median), ("min", min), ("max", max))),
            f"median {statistics.median(v):.4f}, min {min(v):.4f}, max {max(v):.4f}")
    lab = {"sign_of_D": "stable across runs" if nD >= 19 else "not stable",
           "sbg_3_point_target": "met across runs" if n3 >= 19 else "not met across runs"}
    add("A4 labels", A4["labels"] == lab, json.dumps(lab))
    ident_ok = all(x["goel_okumoto_error_pp"] > 0 and x["sbg_error_pp"] > 0 and
                   abs(x["D"] - 100 * (x["predicted_share"]["goel_okumoto"] - x["predicted_share"]["sbg"])) < 1e-9 for x in pr)
    add("identity D = share_GO - share_sBG holds in every run (both errors positive)", ident_ok)
    return checks


def corruptions(sessions, analysis, receipts, rc, meta, run_end, ident_file, sweep_sha, sessions_sha):
    """Each planted corruption must make at least one check fail."""
    tests = []

    def run(name, s=None, a=None, rec=None, ident=None, ssha=None):
        ch = check_all(s or sessions, a or analysis, rec or receipts, rc, meta, run_end, ident or ident_file, sweep_sha,
                       ssha or sessions_sha)
        failed = [c["name"] for c in ch if not c["ok"]]
        tests.append({"name": name, "rejected": bool(failed), "failed_checks": failed[:4]})

    reps = [i for i, s in enumerate(sessions) if s["phase"] == "replicate"]
    found = [i for i in reps if sessions[i]["found_at"] is not None and sessions[i]["found_at"] > 1]
    surv = [i for i in reps if sessions[i]["found_at"] is None and sessions[i]["project"] == sessions[found[0]]["project"]]
    s = copy.deepcopy(sessions)
    s[found[0]]["tests"], s[surv[0]]["tests"] = s[surv[0]]["tests"], s[found[0]]["tests"]
    run("reorder: swap the test stats of a found and a surviving replicate session", s=s)
    a = copy.deepcopy(analysis)
    a["A1_late_finds"]["per_run"]["1"], a["A1_late_finds"]["per_run"]["4"] = a["A1_late_finds"]["per_run"]["4"], a["A1_late_finds"]["per_run"]["1"]
    run("reorder: swap the per-run late-find counts of runs 1 and 4", a=a)
    s = copy.deepcopy(sessions)
    t = next(k for k, v in s[found[1]]["tests"].items() if v and v["foundidx"] is not None)
    s[found[1]]["tests"][t]["foundidx"] += 150
    run("score change: one foundidx moved by 150 inputs in sessions.jsonl", s=s)
    rec = copy.deepcopy(receipts)
    n = sessions[found[2]]["name"]
    t = next(k for k, v in rec[n]["stats"].items() if v["foundidx"] is not None)
    rec[n]["stats"][t]["foundidx"] = None
    run("score change: one find removed from a parsed receipt", rec=rec)
    a = copy.deepcopy(analysis)
    a["A4_refit"]["per_run"]["7"]["D"] += 0.05
    run("score change: one run's D moved by 0.05 points", a=a)
    a = copy.deepcopy(analysis)
    a["A1_late_finds"]["total_late"]["sd"] += 0.01
    run("score change: total late-find SD moved by 0.01", a=a)
    s = [x for i, x in enumerate(sessions) if i != reps[5]]
    run("membership: one replicate session dropped", s=s)
    s = sessions + [copy.deepcopy(sessions[reps[6]])]
    run("membership: one replicate session duplicated", s=s)
    s = copy.deepcopy(sessions)
    h = next(i for i in reps if s[i]["project"] == "hpack")
    s[h]["local"] += 6
    run("membership: an hpack replicate pointed at another candidate mutant", s=s)
    ident = copy.deepcopy(ident_file)
    ident["scores"][22]["agree"] += 1
    run("membership: one identity score raised by one id", ident=ident)
    a = copy.deepcopy(analysis)
    a["A1_late_finds"]["released_position"]["label"] = "atypical"
    run("label flip: released 46 called atypical", a=a)
    a = copy.deepcopy(analysis)
    a["identity"]["confirmed"] = True
    run("label flip: hpack identity called confirmed", a=a)
    a = copy.deepcopy(analysis)
    a["A4_refit"]["labels"]["sbg_3_point_target"] = "met across runs"
    run("label flip: sBG 3-point target called met", a=a)
    a = copy.deepcopy(analysis)
    a["A3_first_input"]["pairs"][0]["class"] = "some"
    run("label flip: one foundidx-0 pair moved to some", a=a)
    run("hash: sessions.jsonl hash changed", ssha="0" * 64)
    a = copy.deepcopy(analysis)
    a["inputs"]["sweep_sha256"] = "1" + a["inputs"]["sweep_sha256"][1:]
    run("hash: sweep hash changed in the analysis", a=a)
    s = copy.deepcopy(sessions)
    s[reps[8]]["seed"] += 1
    run("seed: one replicate seed changed", s=s)
    return tests


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if os.path.exists(a.out):
        sys.exit(f"refusing to overwrite {a.out}")
    paths = {k: os.path.join(RUN, k) for k in ("sessions.jsonl", "analysis.json", "run-meta.json", "run-end.json", "identity.json")}
    with open(paths["sessions.jsonl"]) as f:
        sessions = [json.loads(x) for x in f if x.strip()]
    analysis = json.load(open(paths["analysis.json"]))
    meta = json.load(open(paths["run-meta.json"]))
    run_end = json.load(open(paths["run-end.json"]))
    ident = json.load(open(paths["identity.json"]))
    receipts = load_receipts([s["name"] for s in sessions])
    sweep = load_sweep()
    sweep_sha = integrity.sha256_file(SWEEP)
    sessions_sha = integrity.sha256_file(paths["sessions.jsonl"])
    rc = recompute(sessions, receipts, sweep, meta, ident)
    rc["rel_tests"] = {p: sorted({r["test"] for r in sweep if r["filename"] == p}) for p in PROJECTS}
    checks = check_all(sessions, analysis, receipts, rc, meta, run_end, ident, sweep_sha, sessions_sha)
    corr = corruptions(sessions, analysis, receipts, rc, meta, run_end, ident, sweep_sha, sessions_sha)
    pr = [rc["A4"]["per_run"][str(r)] for r in range(1, R + 1)]
    ap_ = [rc["A4"]["per_run_all_pairs"][str(r)] for r in range(1, R + 1)]
    rel_pairs = {(r["mutation"], r["test"]) for r in sweep if r["filename"] == "hyperlink"}
    hl_ids = sorted({m for m, _ in rel_pairs})
    outside = sorted([m, t] for m in hl_ids for t in meta["tests"]["hyperlink"] if (m, t) not in rel_pairs)
    extra = {"hyperlink_pairs_outside_release": outside,
             "A4_all_1050_hyperlink_pairs": {
                 "max_abs_diff_vs_released_pairs_pp": max(abs(x[k] - y[k]) for x, y in zip(pr, ap_) for k in ("D", "sbg_error_pp")),
                 "runs_D_positive": sum(x["D"] > 0 for x in ap_), "runs_sbg_within_3": sum(abs(x["sbg_error_pp"]) <= 3 for x in ap_),
                 "D_median": statistics.median(x["D"] for x in ap_), "sbg_error_median": statistics.median(x["sbg_error_pp"] for x in ap_)},
             "note": ("A4 in this validator replaces the released pairs only, as the sealed analysis does; the second block "
                      "refits with all 1,050 hyperlink pairs per run, which AMENDMENT-3 keeps for mutation-level use.")}
    rec = {
        "validator": "validate/validate_amendment3.py",
        "label": "separately implemented local validation",
        "amendment": "AMENDMENT-3.md",
        "independence": "written by the validation stage agent, which did not write src/pbt_a3.py, scripts/run_amendment3.py or "
                        "scripts/analyze_amendment3.py; own receipt parser, csv reader, mapping derivation and likelihoods",
        "inputs": {os.path.relpath(p, PKG): integrity.sha256_file(p) for p in paths.values()} | {
            os.path.relpath(SWEEP, ROOT): sweep_sha, "results/receipts/run-7/ (count)": len(receipts)},
        "passed": all(c["ok"] for c in checks) and all(t["rejected"] for t in corr),
        "checks": checks,
        "corruption_tests": corr,
        "recomputed": {
            "primary_endpoint": {"released_refit_D": rc["A4"]["released_refit"]["D"],
                                 "D_per_run_median": statistics.median(x["D"] for x in pr),
                                 "D_per_run_min": min(x["D"] for x in pr), "D_per_run_max": max(x["D"] for x in pr)},
            "A1_total_late": rc["total_late"], "A1_late": rc["late"], "A1_released_position": rc["released_position"],
            "A2_counts": rc["A2_counts"], "A3": rc["A3"], "identity": rc["identity"],
            "identity_derivation": rc["identity_derivation"],
            "A4_released_refit": {k: v for k, v in rc["A4"]["released_refit"].items() if k != "predicted_share"},
            "A4_runs": {"D_positive": sum(x["D"] > 0 for x in pr), "sbg_within_3": sum(abs(x["sbg_error_pp"]) <= 3 for x in pr),
                        "mo_closer_than_sbg": sum(abs(x["musa_okumoto_error_pp"]) < abs(x["sbg_error_pp"]) for x in pr),
                        "sbg_error_median": statistics.median(x["sbg_error_pp"] for x in pr),
                        "musa_okumoto_error_median": statistics.median(x["musa_okumoto_error_pp"] for x in pr),
                        "goel_okumoto_error_median": statistics.median(x["goel_okumoto_error_pp"] for x in pr)},
        },
        "sensitivity": extra,
    }
    with integrity.open_new(a.out) as f:
        json.dump(rec, f, indent=1, default=float)
        f.write("\n")
    print(json.dumps({"passed": rec["passed"], "checks_ok": sum(c["ok"] for c in checks), "checks": len(checks),
                      "corruptions_rejected": sum(t["rejected"] for t in corr), "corruptions": len(corr)}))
    for c in checks:
        if not c["ok"]:
            print("FAIL", c["name"], c["detail"][:300])
    return 0 if rec["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
