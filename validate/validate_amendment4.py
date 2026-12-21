"""Second implementation for AMENDMENT-4 (run-8). Imports nothing from src/ or scripts/.

Inputs: the 400 run-8 receipts (own parse of the pytest stdout: statistics block, exception lines, falsifying
hostname), results/run-8/sessions.jsonl, run-end.json and run-meta.json, the run-7 replicate receipts, the released
sweep CSV, AMENDMENT-4.md's definitions and PROTOCOL.md's decision rules. The likelihoods and the stdout statistics
parser come from validate/validate_amendment3.py (the earlier second implementation, not producer code). The
project-cluster bootstrap here is its own: binned sufficient statistics per project, its own resampling streams.

Recomputes E1 (exact), E2 (exact), E3 point values (within 0.01 points) and bootstrap intervals (within 0.5 points),
E4 (exact counts; resampled interval within 0.5 points), S1 (exact counts; interval within 0.5 points), checks
identities, splits, seeds and hashes, then plants corruptions in copies and checks each is rejected.

Usage: environment/.venv/bin/python -B validate/validate_amendment4.py --out results/amendment-4-validation.json
"""
import argparse
import ast
import copy
import gzip
import hashlib
import itertools
import json
import math
import os
import re
import statistics
import sys
import time
from multiprocessing import Pool

import numpy as np
from scipy.optimize import minimize, minimize_scalar
from scipy.special import betaln

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import validate_amendment3 as va3  # noqa: E402  (earlier second implementation: parser and likelihoods)

PKG, ROOT = va3.PKG, va3.ROOT
from prt import integrity  # noqa: E402

RUN8 = os.path.join(PKG, "results", "run-8")
RUN7 = os.path.join(PKG, "results", "run-7")
IDN = "src/hyperlink/test/test_hypothesis.py::TestHypothesisStrategies::test_hostnames_idn"
SEALS = va3.SEALS + ["results/freeze-amendment-4.json"]
C, H, R = 100, 500, 20
TOL_PP, TOL_BOOT_PP = 0.01, 0.5
EXC = re.compile(r"^E\s+([A-Za-z_][\w.]*(?:Error|Exception)): (.*)$")
HOST = re.compile(r"^E\s+hostname=(.*),\s*$")


# small statistics, own

def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return {"k": k, "n": n, "p": None, "lo": None, "hi": None}
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return {"k": k, "n": n, "p": p, "lo": mid - half, "hi": mid + half}


def approx_ascii(host):
    out = []
    for lab in host.split("."):
        out.append(len(lab) if lab.isascii() else 4 + len(lab.encode("punycode")))
    return sum(out) + len(out) - 1, max(out) if out else 0


# receipts

def parse_failure(stdout):
    exc = [list(m.groups()) for m in (EXC.match(l) for l in stdout.splitlines()) if m]
    host = None
    for l in stdout.splitlines():
        m = HOST.match(l)
        if m:
            host = ast.literal_eval(m.group(1))
    return exc, host


def load_run8_receipts(sessions):
    out = {}
    for s in sessions:
        with gzip.open(os.path.join(PKG, s["receipt"])) as f:
            r = json.load(f)
        stats, dup = va3.parse_receipt_stdout(r["stdout"])
        seed = next((int(a.split("=", 1)[1]) for a in r["cmd"] if a.startswith("--hypothesis-seed=")), None)
        exc, host = parse_failure(r["stdout"])
        out[s["name"]] = {"stats": stats, "dup": dup, "seed": seed, "nodes": [a for a in r["cmd"] if "::" in a],
                          "rc": r["returncode"], "timed_out": r["timed_out"],
                          "test_sha": sorted(set(r["input_sha256"].values())), "exceptions": exc, "hostname": host}
    return out


def load_run7(meta7):
    with open(os.path.join(RUN7, "sessions.jsonl")) as f:
        rows = [json.loads(x) for x in f if x.strip()]
    reps = [r for r in rows if r["phase"] == "replicate"]
    st = {}
    for r in reps:
        with gzip.open(os.path.join(PKG, r["receipt"])) as f:
            st[r["name"]] = va3.parse_receipt_stdout(json.load(f)["stdout"])[0]
    return reps, st


# binned endpoint and project bootstrap

def project_stats(rows):
    """Per project: event counts by k - 1 (k = 2..100), censoring counts by min(V, 100) - 1, at_risk, d_c, d_h."""
    by = {}
    for r in rows:
        by.setdefault(r["filename"], []).append(r)
    names = sorted(by)
    ev = np.zeros((len(names), C), float)
    ce = np.zeros((len(names), C), float)
    sc = np.zeros((len(names), 3), float)
    for i, p in enumerate(names):
        for k, v in va3.mutation_table(by[p]):
            if 2 <= k <= C:
                ev[i, int(k - 1)] += 1
            if k > C and min(v, C) - 1 >= 1:
                ce[i, int(min(v, C) - 1)] += 1
            sc[i] += [k > C and v >= C, k <= C, k <= H]
    return names, ev, ce, sc


def fit_sbg_b(ev, ce):
    xe, ne = np.nonzero(ev)[0].astype(float), ev[ev > 0]
    xc, nc = np.nonzero(ce)[0].astype(float), ce[ce > 0]

    def nll(x):
        a, b = math.exp(x[0]), math.exp(x[1])
        base = betaln(a, b)
        return -(np.sum(ne * (betaln(a + 1, b + xe - 1) - base)) + np.sum(nc * (betaln(a, b + xc) - base)))

    best = None
    for s in itertools.product((-6, -3, 0, 3, 6), repeat=2):
        r = minimize(nll, s, method="L-BFGS-B", bounds=[(-10, 10), (-10, 10)])
        if best is None or r.fun < best.fun:
            best = r
    r2 = minimize(nll, best.x, method="Nelder-Mead", options={"xatol": 1e-10, "fatol": 1e-12, "maxiter": 4000})
    x = np.clip(r2.x, -10, 10) if nll(np.clip(r2.x, -10, 10)) <= best.fun else best.x
    return math.exp(x[0]), math.exp(x[1])


def fit_go_b(ev):
    x = np.arange(C, dtype=float)
    n, s, T = float(ev.sum()), float((ev * x).sum()), C - 1.0
    if n == 0:
        return 0.0, 1.0
    grid = np.linspace(-15, 3, 1801)
    b = np.exp(grid)
    vals = -(n * grid - b * s - n * np.log(-np.expm1(-b * T)))
    i = int(np.argmin(vals))

    def nll(lb):
        bb = math.exp(lb)
        return -(n * lb - bb * s - n * math.log(-math.expm1(-bb * T)))

    r = minimize_scalar(nll, bounds=(grid[max(i - 1, 0)], grid[min(i + 1, len(grid) - 1)]), method="bounded",
                        options={"xatol": 1e-12})
    lb = r.x if r.fun <= vals[i] else grid[i]
    bb = math.exp(lb)
    return n / -math.expm1(-bb * T), bb


def fit_mo_b(ev):
    xe, ne = np.nonzero(ev)[0].astype(float), ev[ev > 0]
    n, T = float(ne.sum()), C - 1.0

    def nll(x):
        if not (-700 < x[0] < 700 and -700 < x[1] < 700):
            return 1e300
        lam, th = math.exp(x[0]), math.exp(x[1])
        v = -(n * math.log(lam) - np.sum(ne * np.log1p(lam * th * xe)) - math.log1p(lam * th * T) / th)
        return v if math.isfinite(v) else 1e300

    best = None
    for s in itertools.product((-6, -3, 0, 2), (-8, -4, -1, 2)):
        r = minimize(nll, s, method="Nelder-Mead", options={"xatol": 1e-10, "fatol": 1e-12, "maxiter": 6000})
        if best is None or r.fun < best.fun:
            best = r
    return math.exp(best.x[0]), math.exp(best.x[1])


def endpoint_b(ev, ce, sc):
    at_risk, d_c, d_h = sc
    if d_h == 0:
        return None
    obs = d_c / d_h
    preds = {"sbg": va3.sbg_pred(*fit_sbg_b(ev, ce), at_risk), "goel_okumoto": va3.go_pred(*fit_go_b(ev)),
             "musa_okumoto": va3.mo_pred(*fit_mo_b(ev)), "none": 0.0}
    err = {k: 100 * (d_c / (d_c + v) - obs) for k, v in preds.items()}
    return {"D": abs(err["goel_okumoto"]) - abs(err["sbg"]), "D_musa_okumoto": abs(err["musa_okumoto"]) - abs(err["sbg"]),
            **{f"{k}_error_pp": v for k, v in err.items()}}


_BOOT = {}


def _init(ev, ce, sc):
    _BOOT.update(ev=ev, ce=ce, sc=sc)


def _one(w):
    w = np.asarray(w, float)
    return endpoint_b((w[:, None] * _BOOT["ev"]).sum(0), (w[:, None] * _BOOT["ce"]).sum(0), (w[:, None] * _BOOT["sc"]).sum(0))


def bootstrap(ev, ce, sc, B, stream, workers):
    rng = np.random.default_rng([20261211, stream])
    J = ev.shape[0]
    ws = [np.bincount(rng.integers(0, J, J), minlength=J).tolist() for _ in range(B)]
    with Pool(workers, initializer=_init, initargs=(ev, ce, sc)) as pool:
        res = pool.map(_one, ws, chunksize=25)
    keys = ["D", "D_musa_okumoto", "sbg_error_pp", "goel_okumoto_error_pp", "musa_okumoto_error_pp", "none_error_pp"]
    out = {}
    for k in keys:
        v = np.array([r[k] for r in res if r is not None and math.isfinite(r[k])])
        out[k] = {"lo": float(np.percentile(v, 2.5)), "hi": float(np.percentile(v, 97.5)), "finite": int(len(v))}
    return out


def labels(point, ci):
    d = ci["D"]
    prim = ("supported" if d["lo"] > 0 else "reversed" if d["hi"] < 0 else "tie" if -2 <= d["lo"] and d["hi"] <= 2
            else "inconclusive")
    e = point["sbg_error_pp"]
    acc = "accurate" if abs(e) <= 3 else ("under-predicts" if e > 3 else "over-predicts")
    hw = (ci["sbg_error_pp"]["hi"] - ci["sbg_error_pp"]["lo"]) / 2
    m = ci["D_musa_okumoto"]
    return {"primary": prim, "sbg_accuracy": acc, "sbg_half_width": hw, "sbg_reliable": hw <= 6,
            "mo_sbg_tie": -2 <= m["lo"] and m["hi"] <= 2}


# recomputation

def released_K(sweep, drop_idn):
    K = {}
    for r in sweep:
        if drop_idn and r["filename"] == "hyperlink" and r["test"] == IDN:
            continue
        key = (r["filename"], r["mutation"])
        k = K.get(key, math.inf)
        if r["status"] == "Killed" and r["foundidx"] is not None:
            k = min(k, r["foundidx"] + 1)
        K[key] = k
    return K


def cheap(sessions, rc8):
    """E1, E2 from the run-8 receipts only."""
    ok = [s for s in sessions if rc8[s["name"]]["rc"] in (0, 1) and IDN in rc8[s["name"]]["stats"]
          and not rc8[s["name"]]["timed_out"]]
    fails = []
    for s in sorted(ok, key=lambda s: s["name"]):
        v = rc8[s["name"]]["stats"][IDN]
        if v["foundidx"] is not None:
            fails.append({"session": s["name"], "found_at": v["foundidx"] + 1})
    n, F = len(ok), len(fails)
    w100 = sum(f["found_at"] <= C for f in fails)
    late = sum(C < f["found_at"] <= H for f in fails)
    fa = sorted(f["found_at"] for f in fails)
    e1 = {"sessions": len(sessions), "sessions_ok": n, "sessions_not_ok": len(sessions) - n, "failures": F,
          "rate": wilson(F, n), "fail_within_100": wilson(w100, n), "fail_after_100_within_500": wilson(late, n),
          "share_of_failures_after_100": wilson(late, F), "failure_input_index": fails,
          "found_at_summary": {"min": fa[0], "median": statistics.median(fa), "max": fa[-1]} if fa else None}
    e1["labels"] = {"flaky_on_unmutated": "confirmed" if F >= 1 and e1["rate"]["lo"] >= 0.05 else "not confirmed",
                    "mostly_after_100": "yes" if F and e1["share_of_failures_after_100"]["lo"] > 0.5 else "no"}
    per = []
    for f in fails:
        r = rc8[f["session"]]
        h = r["hostname"]
        ab, lab_max = approx_ascii(h) if h is not None else (None, None)
        per.append({"session": f["session"], "found_at": f["found_at"], "exceptions": r["exceptions"],
                    "first_exception": r["exceptions"][0][0] if r["exceptions"] else None,
                    "first_message": r["exceptions"][0][1] if r["exceptions"] else None, "hostname": h,
                    "chars": len(h) if h else None, "utf8_bytes": len(h.encode()) if h else None,
                    "labels": len(h.split(".")) if h else None, "approx_ascii_bytes": ab, "longest_label_approx_bytes": lab_max})
    firsts = {(p["first_exception"], p["first_message"]) for p in per}
    e2 = {"per_failure": per, "first_pairs": sorted(map(list, firsts)),
          "label": "one cause in every failure" if len(firsts) == 1 and per else "more than one cause",
          "approx_ascii_bytes_min": min(p["approx_ascii_bytes"] for p in per) if per else None,
          "approx_ascii_bytes_max": max(p["approx_ascii_bytes"] for p in per) if per else None}
    return e1, e2


def heavy(sweep, reps7, st7, meta7, e1, B_sealed, B_large, workers):
    out = {}
    rows_wo = [r for r in sweep if not (r["filename"] == "hyperlink" and r["test"] == IDN)]
    out["released_with"] = va3.endpoint(sweep)
    out["released_without"] = va3.endpoint(rows_wo)
    names, ev, ce, sc = project_stats(rows_wo)
    out["clusters"] = len(names)
    binned = endpoint_b(ev.sum(0), ce.sum(0), sc.sum(0))
    out["binned_equals_rowwise"] = max(abs(binned[k] - out["released_without"][k]) for k in binned)
    t = time.time()
    out["boot_sealed"] = bootstrap(ev, ce, sc, B_sealed, 0, workers)
    out["boot_large"] = bootstrap(ev, ce, sc, B_large, 1, workers)
    out["boot_seconds"] = time.time() - t
    out["labels_sealed"] = labels(out["released_without"], out["boot_sealed"])
    out["labels_large"] = labels(out["released_without"], out["boot_large"])

    Kw, Ko = released_K(sweep, False), released_K(sweep, True)
    late = [key for key, k in Kw.items() if C < k <= H]
    still = [key for key in late if C < Ko[key] <= H]
    out["E4_released"] = {"late_finds": len(late), "still_late": len(still), "after_500_or_never": len(late) - len(still),
                          "per_project": {p: {"late": sum(1 for x in late if x[0] == p), "still_late": sum(1 for x in still if x[0] == p)}
                                          for p in sorted({x[0] for x in late})},
                          "survive_share": wilson(len(still), len(late)),
                          "earlier_without_test": sum(1 for key in Kw if Ko[key] < Kw[key])}

    by = {(s["run"], s["project"], s["mutation"]): s["name"] for s in reps7}
    rel_ids = {p: sorted({r["mutation"] for r in sweep if r["filename"] == p}) for p in va3.PROJECTS}
    per_run, e4 = {}, {}
    for run in range(1, R + 1):
        rows, lt, sl = {}, 0, 0
        for p in va3.PROJECTS:
            tests = [t for t in meta7["tests"][p] if not (p == "hyperlink" and t == IDN)]
            for m in rel_ids[p]:
                s = st7[by[(run, p, m)]]
                rows[(p, m)] = {t: s.get(t) for t in tests}
                f_all = [v["foundidx"] + 1 for t, v in s.items() if t in meta7["tests"][p] and v["foundidx"] is not None]
                f_wo = [v["foundidx"] + 1 for t, v in s.items() if t in tests and v["foundidx"] is not None]
                a = min(f_all) if f_all else math.inf
                b = min(f_wo) if f_wo else math.inf
                if C < a <= H:
                    lt += 1
                    sl += C < b <= H
        ep = va3.endpoint(va3.replaced_rows(sweep, rows, True))
        per_run[str(run)] = ep
        e4[str(run)] = {"late": lt, "still_late": sl, "share": sl / lt}
    out["run7_per_run"] = per_run
    out["E4_run7"] = e4
    vals = lambda k: [per_run[str(r)][k] for r in range(1, R + 1)]
    out["run7_counts"] = {"runs_D_positive": sum(v > 0 for v in vals("D")),
                          "runs_sbg_within_3": sum(abs(v) <= 3 for v in vals("sbg_error_pp")),
                          "runs_mo_closer_than_sbg": sum(abs(a) < abs(b) for a, b in zip(vals("musa_okumoto_error_pp"), vals("sbg_error_pp"))),
                          "median": {k: statistics.median(vals(k)) for k in ("observed_additions", "D", "D_musa_okumoto",
                                     "sbg_error_pp", "goel_okumoto_error_pp", "musa_okumoto_error_pp")},
                          "min": {k: min(vals(k)) for k in ("observed_additions", "D", "sbg_error_pp")},
                          "max": {k: max(vals(k)) for k in ("observed_additions", "D", "sbg_error_pp")}}
    shares = np.array([e4[str(r)]["share"] for r in range(1, R + 1)])
    rng = np.random.default_rng([20261211, 2])
    mb = shares[rng.integers(0, R, (10000, R))].mean(1)
    out["E4_run7_share_mean"] = {"mean": float(shares.mean()), "lo": float(np.percentile(mb, 2.5)), "hi": float(np.percentile(mb, 97.5))}

    # S1
    others = [t for t in meta7["tests"]["hyperlink"] if t != IDN]
    sess_by_id = {}
    for s in reps7:
        if s["project"] != "hyperlink":
            continue
        st = st7[s["name"]]
        if any(st.get(t) and st[t]["foundidx"] is not None and st[t]["foundidx"] + 1 <= H for t in others):
            continue
        v = st.get(IDN)
        sess_by_id.setdefault(s["mutation"], []).append(
            (bool(v and v["foundidx"] is not None and v["foundidx"] + 1 <= H), bool(v and v["foundidx"] is not None and C < v["foundidx"] + 1 <= H)))
    ids = sorted(sess_by_id)
    k = np.array([sum(a for a, _ in sess_by_id[i]) for i in ids], float)
    n = np.array([len(sess_by_id[i]) for i in ids], float)
    K, N = int(k.sum()), int(n.sum())
    rate = K / N
    base_k, base_n = e1["failures"], e1["sessions_ok"]
    rng = np.random.default_rng([20261211, 3])
    idx = rng.integers(0, len(ids), (10000, len(ids)))
    rb = k[idx].sum(1) / n[idx].sum(1)
    bb = rng.binomial(base_n, base_k / base_n, 10000) / base_n
    diff = rb - bb
    out["S1"] = {"ids": len(ids), "sessions": N, "idn_failures": K,
                 "idn_failures_after_100": int(sum(b for i in ids for _, b in sess_by_id[i])),
                 "rate": wilson(K, N), "difference": rate - base_k / base_n,
                 "difference_ci95": {"lo": float(np.percentile(diff, 2.5)), "hi": float(np.percentile(diff, 97.5))}}
    lo, hi = out["S1"]["difference_ci95"]["lo"], out["S1"]["difference_ci95"]["hi"]
    out["S1"]["label"] = "consistent with the unmutated rate" if lo <= 0 <= hi else "differs from the unmutated rate"
    return out


# checks

def close(a, b, tol):
    return a is not None and b is not None and abs(a - b) <= tol


def check_all(sessions, an, rc8, run_end, meta8, hv, hashes):
    ck = []

    def add(name, ok, detail=None):
        ck.append({"check": name, "passed": bool(ok), **({"detail": detail} if detail is not None else {})})

    e1, e2 = cheap(sessions, rc8)
    A1, A2 = an["E1_failure_rate"], an["E2_cause"]
    # seals and hashes
    add("all six seals intact", all(not integrity.check_seal(PKG, s) for s in SEALS))
    add("sessions.jsonl sha256 equals analysis inputs", hashes["sessions"] == an["inputs"]["sessions_sha256"])
    add("run-7 sessions.jsonl sha256 equals analysis inputs", hashes["run7_sessions"] == an["inputs"]["run7_sessions_sha256"])
    add("sweep sha256 equals analysis inputs and the released hash", hashes["sweep"] == an["inputs"]["sweep_sha256"] == va3.SWEEP_SHA)
    # bookkeeping
    names = [s["name"] for s in sessions]
    add("400 sessions, unique names, indices 1..400", len(names) == 400 and len(set(names)) == 400
        and sorted(s["index"] for s in sessions) == list(range(1, 401)))
    add("seed of every session follows the AMENDMENT-4 rule (row and receipt)", all(
        s["seed"] == rc8[s["name"]]["seed"] == int(hashlib.sha256(f"amendment-4:hyperlink:idn-baseline:{s['index']}".encode()).hexdigest()[:12], 16)
        for s in sessions))
    add("every receipt runs exactly test_hostnames_idn", all(rc8[n]["nodes"] == [IDN] for n in names))
    add("one test-file hash across all receipts (same tree, no mutant)", len({tuple(rc8[n]["test_sha"]) for n in names}) == 1)
    add("no duplicate statistics block in any receipt", all(not rc8[n]["dup"] for n in names))
    add("sessions.jsonl test stats equal the receipts' stdout", all(
        {k: s["test"][k] for k in ("totalcalls", "validcount", "foundidx")} == {k: rc8[s["name"]]["stats"][IDN][k] for k in ("totalcalls", "validcount", "foundidx")}
        and s["rc"] == rc8[s["name"]]["rc"] for s in sessions))
    add("found_at = foundidx + 1 in sessions.jsonl", all(
        (s["found_at"] is None) == (s["test"]["foundidx"] is None) and (s["found_at"] is None or s["found_at"] == s["test"]["foundidx"] + 1)
        for s in sessions))
    add("exit code 1 exactly when a failure is recorded", all((rc8[n]["rc"] == 1) == (rc8[n]["stats"][IDN]["foundidx"] is not None) for n in names))
    rcc = {str(c): sum(1 for n in names if rc8[n]["rc"] == c) for c in sorted({rc8[n]["rc"] for n in names})}
    add("run-end counts equal the receipts", run_end["sessions"] == len(names) and run_end["rc_counts"] == rcc
        and run_end["failures"] == e1["failures"] and run_end["errors"] == 0 and run_end["timed_out"] == 0
        and run_end["missing_stats"] == e1["sessions_not_ok"], {"rc_counts": rcc})
    add("run-meta names the test and the tree commit", meta8["test"] == IDN and meta8["tree"]["commit"] == "ec7d17268809f89f044e04d71225d6a6e4df264d")
    # E1 exact
    for k in ("sessions", "sessions_ok", "sessions_not_ok", "failures"):
        add(f"E1 {k} exact", A1[k] == e1[k], [A1[k], e1[k]])
    for k in ("rate", "fail_within_100", "fail_after_100_within_500", "share_of_failures_after_100"):
        add(f"E1 {k} Wilson exact (1e-12)", A1[k]["k"] == e1[k]["k"] and A1[k]["n"] == e1[k]["n"]
            and all(abs(A1[k][x] - e1[k][x]) < 1e-12 for x in ("p", "lo", "hi")), [A1[k], e1[k]])
    add("E1 failure input index list exact, session order", A1["failure_input_index"] == e1["failure_input_index"])
    add("E1 found_at summary exact", A1["found_at_summary"] == e1["found_at_summary"])
    add("E1 labels by the sealed rules", A1["labels"] == e1["labels"], [A1["labels"], e1["labels"]])
    add("E1 split: within 100 + after 100 = failures", e1["fail_within_100"]["k"] + e1["fail_after_100_within_500"]["k"] == e1["failures"]
        and A1["fail_within_100"]["k"] + A1["fail_after_100_within_500"]["k"] == A1["failures"])
    # E2 exact
    P2 = {p["session"]: p for p in A2["per_failure"]}
    add("E2 one entry per failure, same sessions", sorted(P2) == [f["session"] for f in e1["failure_input_index"]])
    add("E2 exception sequence, first exception and message equal per failure", all(
        P2.get(p["session"], {}).get("exceptions") == p["exceptions"] and P2[p["session"]]["first_exception"] == p["first_exception"]
        and P2[p["session"]]["first_message"] == p["first_message"] for p in e2["per_failure"]))
    add("E2 falsifying hostname and its char, byte and label counts equal per failure", all(
        P2.get(p["session"], {}).get("hostname") == p["hostname"]
        and P2[p["session"]]["hostname_lengths"]["chars"] == p["chars"] and P2[p["session"]]["hostname_lengths"]["utf8_bytes"] == p["utf8_bytes"]
        and P2[p["session"]]["hostname_lengths"]["labels"] == p["labels"] for p in e2["per_failure"]))
    nappr = sum(1 for p in e2["per_failure"] if P2.get(p["session"], {}).get("hostname_lengths", {}).get("approx_ascii_bytes") == p["approx_ascii_bytes"])
    add("E2 approximate punycode length equal per failure (own punycode codec)", nappr == len(e2["per_failure"]), {"equal": nappr, "of": len(e2["per_failure"])})
    add("E2 every approximate encoded length is over 253 bytes", all(p["approx_ascii_bytes"] > 253 for p in e2["per_failure"]),
        {"min": e2["approx_ascii_bytes_min"], "max": e2["approx_ascii_bytes_max"]})
    add("E2 min and max approximate length", A2["approx_ascii_bytes_min"] == e2["approx_ascii_bytes_min"] and A2["approx_ascii_bytes_max"] == e2["approx_ascii_bytes_max"])
    add("E2 first-exception counts", A2["first_exception_counts"] == {e: sum(1 for p in e2["per_failure"] if p["first_exception"] == e) for e in {p["first_exception"] for p in e2["per_failure"]}})
    add("E2 label", A2["label"] == e2["label"], [A2["label"], e2["label"]])
    # E3 released
    E3 = an["E3_refit_without_idn"]["released"]
    keys = ["D", "D_musa_okumoto", "sbg_error_pp", "goel_okumoto_error_pp", "musa_okumoto_error_pp", "none_error_pp"]
    for side, mine in (("with_idn", hv["released_with"]), ("without_idn", hv["released_without"])):
        dmax = max(abs(E3[side][k] - mine[k]) for k in keys)
        add(f"E3 released {side} point values within 0.01 points", dmax <= TOL_PP and E3[side]["observed_additions"] == mine["observed_additions"], {"max_diff": dmax})
    add("E3 late finds 46 with the test, recomputed without it", E3["late_finds"] == {"with_idn": hv["released_with"]["observed_additions"],
        "without_idn": hv["released_without"]["observed_additions"]}, E3["late_finds"])
    add("E3 binned endpoint equals the row-wise endpoint (1e-4, optimiser tolerance)", hv["binned_equals_rowwise"] < 1e-4, hv["binned_equals_rowwise"])
    add("E3 bootstrap clusters = 37 projects", hv["clusters"] == 37)
    for tag, bk, mk in (("B 2,000", "bootstrap_sealed", "boot_sealed"), ("B 10,000", "bootstrap_large", "boot_large")):
        theirs, mine = E3[bk]["ci95"], hv[mk]
        gated = keys if bk == "bootstrap_large" else ["D", "D_musa_okumoto", "sbg_error_pp"]
        diffs = {k: max(abs(theirs[k][e] - mine[k][e]) for e in ("lo", "hi")) for k in keys}
        dmax = max(diffs[k] for k in gated)
        add(f"E3 bootstrap {tag} interval ends within 0.5 points for {', '.join(gated)} (own resampling stream)", dmax <= TOL_BOOT_PP,
            {"max_diff_gated": dmax, "per_quantity_max_diff": diffs})
        add(f"E3 bootstrap {tag} all replicates finite", all(theirs[k]["finite"] == mine[k]["finite"] == E3[bk]["B"] for k in keys))
        lab = E3["labels_sealed_rules_B_sealed" if bk == "bootstrap_sealed" else "labels_sealed_rules_B_large"]
        rl = labels(E3["without_idn"], theirs)
        add(f"E3 {tag} labels by the PROTOCOL.md rules on the reported intervals",
            all(rl[x] == lab[x] for x in ("primary", "sbg_accuracy", "sbg_reliable", "mo_sbg_tie"))
            and abs(rl["sbg_half_width"] - lab["sbg_half_width"]) < 1e-9, lab)
        mylab = hv["labels_sealed" if bk == "bootstrap_sealed" else "labels_large"]
        add(f"E3 {tag} labels on the own intervals agree", all(mylab[x] == lab[x] for x in ("primary", "sbg_accuracy", "sbg_reliable", "mo_sbg_tie")), mylab)
    # identities
    for side in ("with_idn", "without_idn"):
        e = E3[side]
        add(f"identity D = |GO| - |sBG| ({side})", abs(e["D"] - (abs(e["goel_okumoto_error_pp"]) - abs(e["sbg_error_pp"]))) < 1e-9)
        add(f"identity D(MO) = |MO| - |sBG| ({side})", abs(e["D_musa_okumoto"] - (abs(e["musa_okumoto_error_pp"]) - abs(e["sbg_error_pp"]))) < 1e-9)
    # E3 run-7
    R7 = an["E3_refit_without_idn"]["run7"]
    dmax = max(abs(R7["per_run"][str(r)][k] - hv["run7_per_run"][str(r)][k]) for r in range(1, R + 1) for k in keys)
    add("E3 run-7 per-run values within 0.01 points (20 runs x 6)", dmax <= TOL_PP, {"max_diff": dmax})
    add("E3 run-7 per-run late finds exact", all(R7["per_run"][str(r)]["observed_additions"] == hv["run7_per_run"][str(r)]["observed_additions"] for r in range(1, R + 1)))
    for k in ("runs_D_positive", "runs_sbg_within_3", "runs_mo_closer_than_sbg"):
        add(f"E3 run-7 {k}", R7[k] == hv["run7_counts"][k], [R7[k], hv["run7_counts"][k]])
    add("E3 run-7 medians within 0.01", all(close(R7["summary"][k]["median"], hv["run7_counts"]["median"][k], TOL_PP) for k in hv["run7_counts"]["median"]))
    pos = sum(1 for r in range(1, R + 1) if R7["per_run"][str(r)]["sbg_error_pp"] > 0 and R7["per_run"][str(r)]["goel_okumoto_error_pp"] > 0)
    add("identity per run: D = |GO| - |sBG| (1e-9)", all(abs(R7["per_run"][str(r)]["D"] - (abs(R7["per_run"][str(r)]["goel_okumoto_error_pp"])
        - abs(R7["per_run"][str(r)]["sbg_error_pp"]))) < 1e-9 for r in range(1, R + 1)), {"runs_with_both_errors_positive": pos})
    # E4
    E4 = an["E4_late_finds_surviving"]
    add("E4 released counts exact", all(E4["released"][k] == hv["E4_released"][k] for k in ("late_finds", "still_late", "after_500_or_never", "per_project")),
        hv["E4_released"])
    add("E4 split: still late + after 500 or never = 46", E4["released"]["still_late"] + E4["released"]["after_500_or_never"] == E4["released"]["late_finds"] == 46)
    add("E4 no late find moves earlier without the test", hv["E4_released"]["earlier_without_test"] == 0)
    add("E4 Wilson share exact", all(abs(E4["released"]["survive_share"][x] - hv["E4_released"]["survive_share"][x]) < 1e-12 for x in ("p", "lo", "hi")))
    add("E4 run-7 per-run late, still late, share exact", all(E4["run7"]["per_run"][str(r)] == hv["E4_run7"][str(r)] for r in range(1, R + 1)))
    add("E4 run-7 still late equals E3 late finds per run", all(hv["E4_run7"][str(r)]["still_late"] == hv["run7_per_run"][str(r)]["observed_additions"] for r in range(1, R + 1)))
    sm = E4["run7"]["share_mean_ci95_over_runs"]
    add("E4 run-7 share mean exact and interval within 0.5 points", abs(E4["run7"]["share"]["mean"] - hv["E4_run7_share_mean"]["mean"]) < 1e-12
        and abs(sm["lo"] - hv["E4_run7_share_mean"]["lo"]) <= 0.005 and abs(sm["hi"] - hv["E4_run7_share_mean"]["hi"]) <= 0.005,
        [sm, hv["E4_run7_share_mean"]])
    # S1
    S1 = an["S1_mutant_sessions_vs_unmutated"]
    add("S1 ids, sessions, failures exact", all(S1[k] == hv["S1"][k] for k in ("ids", "sessions", "idn_failures", "idn_failures_after_100")),
        {k: [S1[k], hv["S1"][k]] for k in ("ids", "sessions", "idn_failures", "idn_failures_after_100")})
    add("S1 rate and difference exact", all(abs(S1["rate"][x] - hv["S1"]["rate"][x]) < 1e-12 for x in ("p", "lo", "hi"))
        and abs(S1["difference"] - hv["S1"]["difference"]) < 1e-12 and S1["baseline_rate"] == A1["rate"])
    add("S1 interval within 0.5 points", abs(S1["difference_ci95"]["lo"] - hv["S1"]["difference_ci95"]["lo"]) <= 0.005
        and abs(S1["difference_ci95"]["hi"] - hv["S1"]["difference_ci95"]["hi"]) <= 0.005, [S1["difference_ci95"], hv["S1"]["difference_ci95"]])
    add("S1 label", S1["label"] == hv["S1"]["label"] == ("consistent with the unmutated rate" if S1["difference_ci95"]["lo"] <= 0 <= S1["difference_ci95"]["hi"] else "differs from the unmutated rate"))
    return ck


def corruptions(sessions, an, rc8, run_end, meta8, hv, hashes):
    tests = []

    def t(kind, desc, s=None, a=None, r=None, h=None):
        ck = check_all(s if s is not None else sessions, a if a is not None else an, r if r is not None else rc8,
                       run_end, meta8, hv, h if h is not None else hashes)
        failed = [c["check"] for c in ck if not c["passed"]]
        tests.append({"kind": kind, "corruption": desc, "rejected": bool(failed), "caught_by": failed[:4]})

    fail_names = [s["name"] for s in sessions if s["found_at"] is not None]
    # reorder
    s = list(reversed(sessions))
    h = dict(hashes, sessions=hashlib.sha256("".join(json.dumps(x) + "\n" for x in s).encode()).hexdigest())
    t("reorder", "sessions.jsonl rows reversed (file rewritten)", s=s, h=h)
    a = copy.deepcopy(an); fl = a["E1_failure_rate"]["failure_input_index"]; fl[0], fl[1] = fl[1], fl[0]
    t("reorder", "two entries of E1 failure_input_index swapped", a=a)
    a = copy.deepcopy(an); pr = a["E3_refit_without_idn"]["run7"]["per_run"]; pr["1"], pr["12"] = pr["12"], pr["1"]
    t("reorder", "run-7 per-run refits of runs 1 and 12 swapped", a=a)
    # score change
    s = copy.deepcopy(sessions); i = next(i for i, x in enumerate(s) if x["found_at"] is not None)
    s[i]["test"]["foundidx"] += 30; s[i]["found_at"] += 30
    t("score change", "one failing session's foundidx +30 in sessions.jsonl", s=s)
    r = copy.deepcopy(rc8); n0 = fail_names[0]; r[n0]["stats"][IDN]["foundidx"] = 50
    t("score change", "one failing receipt's foundidx moved inside 100", r=r)
    a = copy.deepcopy(an); a["E3_refit_without_idn"]["released"]["without_idn"]["sbg_error_pp"] += 0.05
    t("score change", "released sBG error without the test +0.05 points", a=a)
    a = copy.deepcopy(an); a["E3_refit_without_idn"]["released"]["bootstrap_sealed"]["ci95"]["D"]["lo"] += 1.0
    t("score change", "sealed-bootstrap D lower end +1.0 point", a=a)
    a = copy.deepcopy(an); a["E1_failure_rate"]["rate"]["lo"] += 0.001
    t("score change", "E1 Wilson lower bound +0.001", a=a)
    # membership change
    s = [x for x in sessions if x["name"] != fail_names[0]]
    t("membership change", "one failing session dropped from sessions.jsonl", s=s)
    s = sessions + [copy.deepcopy(sessions[0])]
    t("membership change", "one session duplicated in sessions.jsonl", s=s)
    a = copy.deepcopy(an); a["E2_cause"]["per_failure"].pop()
    t("membership change", "last E2 failure entry dropped", a=a)
    r = copy.deepcopy(rc8); r[sessions[0]["name"]]["nodes"] = [IDN, IDN + "_nolead"]
    t("membership change", "a second test added to one receipt's command", r=r)
    a = copy.deepcopy(an); a["E4_late_finds_surviving"]["released"]["per_project"]["hyperlink"]["still_late"] += 1
    t("membership change", "one extra hyperlink late find counted as surviving", a=a)
    # label flip
    for path, val in ((("E1_failure_rate", "labels", "flaky_on_unmutated"), "not confirmed"),
                      (("E1_failure_rate", "labels", "mostly_after_100"), "no"),
                      (("E2_cause", "label"), "more than one cause"),
                      (("E3_refit_without_idn", "released", "labels_sealed_rules_B_sealed", "primary"), "supported"),
                      (("E3_refit_without_idn", "released", "labels_sealed_rules_B_large", "sbg_reliable"), False),
                      (("S1_mutant_sessions_vs_unmutated", "label"), "differs from the unmutated rate")):
        a = copy.deepcopy(an); d = a
        for k in path[:-1]:
            d = d[k]
        d[path[-1]] = val
        t("label flip", f"{'.'.join(path)} set to {val!r}", a=a)
    r = copy.deepcopy(rc8); r[fail_names[0]]["exceptions"][0][1] = "Empty label"
    t("label flip", "one failure's first exception message changed", r=r)
    # hash
    a = copy.deepcopy(an); a["inputs"]["sweep_sha256"] = "0" * 64
    t("hash", "analysis inputs sweep hash changed", a=a)
    r = copy.deepcopy(rc8); r[sessions[3]["name"]]["test_sha"] = ["f" * 64]
    t("hash", "one receipt's test-file hash changed (a mutant or another tree)", r=r)
    s = copy.deepcopy(sessions); s[5]["seed"] += 1
    t("hash", "one session seed off the AMENDMENT-4 rule", s=s)
    return tests


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--B-sealed", type=int, default=2000)
    ap.add_argument("--B-large", type=int, default=10000)
    args = ap.parse_args()
    out = os.path.join(PKG, args.out) if not os.path.isabs(args.out) else args.out
    if os.path.exists(out):
        sys.exit(f"refusing to overwrite {out}")
    t0 = time.time()
    started = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    with open(os.path.join(RUN8, "sessions.jsonl")) as f:
        sessions = [json.loads(x) for x in f if x.strip()]
    an = json.load(open(os.path.join(RUN8, "analysis.json")))
    run_end = json.load(open(os.path.join(RUN8, "run-end.json")))
    meta8 = json.load(open(os.path.join(RUN8, "run-meta.json")))
    meta7 = json.load(open(os.path.join(RUN7, "run-meta.json")))
    rc8 = load_run8_receipts(sessions)
    reps7, st7 = load_run7(meta7)
    sweep = va3.load_sweep()
    hashes = {"sessions": integrity.sha256_file(os.path.join(RUN8, "sessions.jsonl")),
              "run7_sessions": integrity.sha256_file(os.path.join(RUN7, "sessions.jsonl")), "sweep": integrity.sha256_file(va3.SWEEP)}
    e1, _ = cheap(sessions, rc8)
    hv = heavy(sweep, reps7, st7, meta7, e1, args.B_sealed, args.B_large, args.workers)
    checks = check_all(sessions, an, rc8, run_end, meta8, hv, hashes)
    corr = corruptions(sessions, an, rc8, run_end, meta8, hv, hashes)
    a3rec = json.load(open(os.path.join(PKG, "results", "amendment-3-run.json")))
    note = a3rec.get("identity_note", "")
    R7 = an["E3_refit_without_idn"]["run7"]["per_run"]
    rel = an["E3_refit_without_idn"]["released"]["without_idn"]
    passed = all(c["passed"] for c in checks) and all(c["rejected"] for c in corr)
    rec = {
        "label": "second implementation", "amendment": "AMENDMENT-4.md", "validated": "results/run-8/analysis.json",
        "started": started, "seconds": round(time.time() - t0, 1),
        "command": "environment/.venv/bin/python -B validate/validate_amendment4.py --out " + args.out,
        "imports": "numpy, scipy, toolkit prt.integrity, validate/validate_amendment3.py (receipt statistics parser, sweep reader, "
                   "mutation table, sBG/Goel-Okumoto/Musa-Okumoto prediction formulas and the row-wise endpoint); nothing from src/ or scripts/",
        "inputs": {"run8_sessions_sha256": hashes["sessions"], "run7_sessions_sha256": hashes["run7_sessions"], "sweep_sha256": hashes["sweep"],
                   "run8_receipts": len(rc8), "run7_replicate_receipts": len(st7)},
        "tolerances": {"E1, E2, E4 and S1 counts": "exact", "Wilson intervals": "1e-12", "E3 point values": f"{TOL_PP} points",
                       "bootstrap and resampled intervals": (f"{TOL_BOOT_PP} points (own resampling streams, so not bit-equal); at B 10,000 for all six "
                                              "error quantities; at B 2,000 for the three the sealed labels use (D, D(MO), sBG error), the other "
                                              "three reported per quantity without a gate because their 2.5/97.5 percentiles at B 2,000 carry more "
                                              "Monte Carlo spread than 0.5 points (seen at B 400 before this run: none error upper end 21.6 vs 19.6)")},
        "recomputed": {
            "E1": {k: e1[k] for k in ("sessions_ok", "failures", "rate", "fail_within_100", "fail_after_100_within_500",
                                      "share_of_failures_after_100", "found_at_summary", "labels")},
            "E3_released_without_idn": {k: hv["released_without"][k] for k in ("observed_additions", "D", "D_musa_okumoto", "sbg_error_pp",
                                                                               "goel_okumoto_error_pp", "musa_okumoto_error_pp")},
            "E3_bootstrap_B2000": hv["boot_sealed"], "E3_bootstrap_B10000": hv["boot_large"],
            "E3_labels_own_B2000": hv["labels_sealed"], "E3_labels_own_B10000": hv["labels_large"],
            "E3_run7": hv["run7_counts"], "E4_released": hv["E4_released"], "E4_run7_share_mean": hv["E4_run7_share_mean"],
            "S1": hv["S1"], "bootstrap_seconds": round(hv["boot_seconds"], 1)},
        "checks": checks, "checks_passed": sum(c["passed"] for c in checks), "checks_total": len(checks),
        "corruption_tests": corr, "corruptions_rejected": sum(c["rejected"] for c in corr), "corruptions_total": len(corr),
        "notes": {
            "amendment_3_identity_note_sign": {
                "record": "results/amendment-3-run.json identity_note", "text": note,
                "finding": ("reversed: with p = predicted share found by input 100 and both errors positive, "
                            "D = |err_GO| - |err_sBG| = 100 * (p_GO - p_sBG); the record says sBG's minus Goel-Okumoto's. Noted, not edited."),
                "check_on_released_without_idn": {"D": rel["D"], "100*(p_GO - p_sBG)": 100 * (rel["predicted_share"]["goel_okumoto"] - rel["predicted_share"]["sbg"])}
                if "predicted_share" in rel else None,
                "run7_runs_with_both_errors_positive_without_idn": sum(1 for r in R7.values() if r["sbg_error_pp"] > 0 and r["goel_okumoto_error_pp"] > 0)},
            "C29": "the -3.28 Musa-Okumoto figure in C29 is a point estimate (D_musa_okumoto with the test, released sweep); "
                   "its interval is not part of this validation; the claim text fix belongs to the findings stage",
            "E2_cause_scope": "the logs show every failure raises idna.core.IDNAError 'Domain too long' first; the recomputed encoded "
                              "lengths are approximations from Python's punycode codec, not the idna package's own output",
        },
        "passed": passed,
    }
    with integrity.open_new(out) as f:
        json.dump(rec, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print(json.dumps({"passed": passed, "checks": f"{rec['checks_passed']}/{rec['checks_total']}",
                      "corruptions": f"{rec['corruptions_rejected']}/{rec['corruptions_total']}", "seconds": rec["seconds"],
                      "failed": [c["check"] for c in checks if not c["passed"]],
                      "not_rejected": [c["corruption"] for c in corr if not c["rejected"]]}, indent=1))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
