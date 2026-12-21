"""Validator for the amendment 1 run (AMENDMENT-1.md) of the 100-input budget study.

A copy of validate/validate_extension.py. It differs only where AMENDMENT-1.md changes a definition:
it reads results/run-3/, results/run-3-decision.json and results/amendment-1-run.json, also checks the
amendment seal, keys leave-one-test-out by the full pytest id, and checks the seed-stability numbers
against the values the amended run record states. Tolerances and every other check are unchanged.

Original description:
Independent validator for the sealed run of the 100-input budget study.

Written from PROTOCOL.md, the paper's Fig. 24 rule (figures.ipynb cell 21) and its Table 5 rule
(cell 23) only. It does not import src/pbt_budget.py or scripts/run_study.py. It reads the released
CSV files with the stdlib csv module, recomputes every reported count and point estimate with its
own likelihoods and optimiser, runs its own project-cluster bootstrap (B = 10,000 by default), and
then checks that planted corruptions of the inputs and outputs are rejected.

Usage:
  python validate/validate_amendment1.py --run results/run-3 --record results/amendment-1-run.json --out results/amendment-1-validation.json
"""
import argparse
import copy
import csv
import hashlib
import io
import json
import math
import os
import sys
import time

import numpy as np
from scipy.optimize import minimize, minimize_scalar
from scipy.special import betaln

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.path.abspath(os.path.join(PKG, "..", ".."))
DATA = os.path.join(ROOT, "cache", "src", "ucsd-salad__python-pbt-eval", "mutation-testing", "data")
SWEEP = os.path.join(DATA, "param_sweep_times_df.csv")
DETECTIONS = os.path.join(DATA, "tested_detections.csv")
SWEEP_SHA = "466d767afe98e0addfcfd1c63f9273d624ddc6fbdb08fb6215080ba98ad8cea4"
DETECTIONS_SHA = "ed80f8c1545ad634248465726b6837b59f4138687d5daed8024edb8af13e80e0"
FIG24_K = [0, 1, 5, 10, 20, 30, 40, 50, 100, 150, 200, 250, 300, 350, 400, 450, 500]
TABLE5_COLS = ["roundtrip", "partial_roundtrip", "commutative", "const_eq", "const_inclusion", "inclusion",
               "typecheck", "const_bounds", "gen_val_bounds", "exception", "const_neq", "gen_val_neq"]
# Table 5 values the notebook prints (figures.ipynb cell 23, saved output at commit 29ef46af).
NOTEBOOK_TABLE5 = {"roundtrip": 0.2828541666666667, "partial_roundtrip": 0.2621538461538461,
                   "commutative": 0.3717777777777779, "const_eq": 1.084963768115942,
                   "const_inclusion": 0.12670588235294117, "inclusion": 0.387, "typecheck": 2.51876923076923,
                   "const_bounds": 0.39080000000000004, "gen_val_bounds": 0.6203333333333333,
                   "exception": 0.08266666666666667, "const_neq": 0.511, "gen_val_neq": 0.519}
PAPER_PCT = {1: 55, 20: 76, 100: 86, 350: 96}
H = 500
MODELS = ("sbg", "goel_okumoto", "musa_okumoto", "none")

# Tolerances, fixed before the first comparison was run.
TOL_IDENTITY = 1e-9        # arithmetic identities on reported numbers
TOL_NLL_AT_PARAMS = 1e-6   # our likelihood at the producer's parameters vs the producer's nll
TOL_OPT_GAIN = 1e-4        # our optimum may not beat the producer's nll by more than this
TOL_POINT_PP = 0.01        # point errors (percentage points) from two independent optimisers
TOL_PER_PROJECT_ADD = 0.05 # per-project predicted additions, absolute, or 1% relative
TOL_BOOT_PP = 2.0          # bootstrap interval endpoints, different RNG streams (B = 2,000 vs ours)


# ----------------------------------------------------------------------------- data

def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(path):
    with open(path, "rb") as f:
        return sha256_bytes(f.read())


def parse_sweep(text):
    rows = []
    for r in csv.DictReader(io.StringIO(text)):
        rows.append({"project": r["filename"], "mutation": r["mutation"], "status": r["status"], "test": r["test"],
                     "validcount": int(r["validcount"]), "foundidx": None if r["foundidx"] == "None" else int(r["foundidx"]),
                     "time": float(r["time"])})
    return rows


def parse_detections(text):
    return list(csv.DictReader(io.StringIO(text)))


def mutation_units(rows):
    """One unit per (project, mutation): K = min(foundidx + 1) over Killed rows with an index, V = max validcount."""
    units = {}
    for r in rows:
        key = (r["project"], r["mutation"])
        u = units.setdefault(key, {"project": r["project"], "K": math.inf, "V": -1})
        u["V"] = max(u["V"], r["validcount"])
        if r["status"] == "Killed" and r["foundidx"] is not None:
            u["K"] = min(u["K"], r["foundidx"] + 1)
    return list(units.values())


def pair_units(rows):
    out = []
    for r in rows:
        k = r["foundidx"] + 1 if (r["status"] == "Killed" and r["foundidx"] is not None) else math.inf
        out.append({"project": r["project"], "K": k, "V": r["validcount"]})
    return out


def fig24(units):
    return {k: sum(1 for u in units if u["K"] <= k) for k in FIG24_K}


def table5(rows, detections):
    groups = {}
    for r in rows:
        groups.setdefault((r["project"], r["test"]), []).append(r["time"])
    first = {}
    for d in detections:
        first.setdefault(d["function"], d)  # notebook: first matching row by bare function name
    cat = {c: [] for c in TABLE5_COLS}
    for (proj, test) in sorted(groups):  # pandas groupby sorts keys; order only affects float summation
        med = float(np.median(groups[(proj, test)]))
        t100 = med / 500 * 100
        name = test.split("::")[-1]
        if name in first:
            for c in TABLE5_COLS:
                if first[name][c] == "True":
                    cat[c].append(t100)
    return {c: (sum(v) / len(v) if v else float("nan")) for c, v in cat.items()}


def dev_project(name):
    return int(hashlib.sha256(name.encode()).hexdigest(), 16) % 4 == 0


# ----------------------------------------------------------------------------- censored view and fits

def view(units, c, shift=1):
    """Binned view at cutoff c. shift = 1 drops the deterministic first input (the sealed design);
    shift = 0 is the ablation that fits from input 1.
    found[j]: units found at input K with j = K - shift in 1..c - shift; cens[l]: units not found by c
    that survived l = min(V, c) - shift inputs (l >= 1 only; l <= 0 carries no information).
    """
    T = c - shift
    found = np.zeros(T + 1)
    cens = np.zeros(T + 1)
    d_c = d_h = at_risk = 0
    for u in units:
        K, V = u["K"], u["V"]
        if K <= c:
            d_c += 1
            j = K - shift
            if j >= 1:
                found[j] += 1
        else:
            if V >= c:
                at_risk += 1
            l = min(V, c) - shift
            if l >= 1:
                cens[l] += 1
        if K <= H:
            d_h += 1
    return {"found": found, "cens": cens, "T": T, "d_c": d_c, "d_h": d_h, "at_risk": at_risk, "c": c, "shift": shift}


def add_views(views, weights):
    out = {"found": 0, "cens": 0, "d_c": 0, "d_h": 0, "at_risk": 0}
    for v, w in zip(views, weights):
        if w == 0:
            continue
        for k in out:
            out[k] = out[k] + w * v[k]
    base = views[0]
    out.update(T=base["T"], c=base["c"], shift=base["shift"])
    return out


def sbg_nll(theta, v):
    a, b = math.exp(theta[0]), math.exp(theta[1])
    j = np.arange(len(v["found"]), dtype=float)
    lb = betaln(a, b)
    ll = 0.0
    m = v["found"] > 0
    if m.any():
        ll += float(np.sum(v["found"][m] * (betaln(a + 1, b + j[m] - 1) - lb)))
    m = v["cens"] > 0
    if m.any():
        ll += float(np.sum(v["cens"][m] * (betaln(a, b + j[m]) - lb)))
    return -ll


def fit_sbg(v, starts=None):
    best = None
    grid = [(x, y) for x in (-8, -5, -2, 1, 4) for y in (-6, -3, 0, 3, 6)]
    cand = sorted(grid, key=lambda t: sbg_nll(t, v))[:3] + list(starts or [])
    for s in cand:
        r = minimize(sbg_nll, np.array(s, float), args=(v,), method="Nelder-Mead",
                     options={"xatol": 1e-10, "fatol": 1e-12, "maxiter": 20000, "maxfev": 40000})
        r = minimize(sbg_nll, r.x, args=(v,), method="L-BFGS-B", bounds=[(-10, 10), (-10, 10)],
                     options={"ftol": 1e-15, "gtol": 1e-10, "maxiter": 5000})
        if best is None or r.fun < best[1]:
            best = (np.clip(r.x, -10, 10), float(r.fun))
    return best


def sbg_predict(theta, v):
    a, b = math.exp(theta[0]), math.exp(theta[1])
    hc = H - v["shift"]
    cc = v["c"] - v["shift"]
    ratio = math.exp(betaln(a, b + hc) - betaln(a, b + cc))
    return v["at_risk"] * (1.0 - ratio)


def det_times(v):
    j = np.arange(len(v["found"]), dtype=float)
    m = v["found"] > 0
    return j[m], v["found"][m]


def go_nll(a, b, v):
    j, w = det_times(v)
    n = w.sum()
    return -(n * math.log(a) + n * math.log(b) - b * float(np.sum(w * j))) + a * (1 - math.exp(-b * v["T"]))


def fit_go(v):
    j, w = det_times(v)
    n = float(w.sum())
    sj = float(np.sum(w * j))
    T = v["T"]

    def prof(lb):  # profile out a: a_hat = n / (1 - exp(-b T))
        b = math.exp(lb)
        a = n / -math.expm1(-b * T)
        return go_nll(a, b, v)

    r = minimize_scalar(prof, bounds=(-20, 5), method="bounded", options={"xatol": 1e-12})
    b = math.exp(r.x)
    a = n / -math.expm1(-b * T)
    return a, b, float(r.fun), sj


def go_predict(a, b, v):
    return a * (math.exp(-b * (v["c"] - 1)) - math.exp(-b * (H - 1)))


def mo_nll(theta, v):
    if not (-30 <= theta[0] <= 30 and -30 <= theta[1] <= 30):
        return 1e300  # outside the search box; theta -> 0 is the constant-rate limit, reached within the box
    lam, th = math.exp(theta[0]), math.exp(theta[1])
    j, w = det_times(v)
    return -float(np.sum(w * (math.log(lam) - np.log1p(lam * th * j)))) + math.log1p(lam * th * v["T"]) / th


def fit_mo(v):
    best = None
    grid = [(x, y) for x in (-2, 0, 2, 4, 6) for y in (-8, -5, -3, -1, 1)]
    cand = sorted(grid, key=lambda t: mo_nll(t, v))[:3]
    for s in cand:
        r = minimize(mo_nll, np.array(s, float), args=(v,), method="Nelder-Mead",
                     options={"xatol": 1e-10, "fatol": 1e-12, "maxiter": 20000, "maxfev": 40000})
        if best is None or r.fun < best[1]:
            best = (r.x, float(r.fun))
    return best


def mo_predict(theta, v):
    lam, th = math.exp(theta[0]), math.exp(theta[1])
    m = lambda t: math.log1p(lam * th * t) / th
    return m(H - 1) - m(v["c"] - 1)


def endpoint(v, sbg_starts=None):
    out = {"found_by_cutoff": v["d_c"], "found_by_horizon": v["d_h"], "observed_additions": v["d_h"] - v["d_c"]}
    obs = v["d_c"] / v["d_h"] if v["d_h"] else float("nan")
    out["observed_share"] = obs
    th, nll = fit_sbg(v, sbg_starts)
    preds = {"sbg": sbg_predict(th, v)}
    fits = {"sbg": {"a": math.exp(th[0]), "b": math.exp(th[1]), "nll": nll}}
    if det_times(v)[1].sum() > 0:
        a, b, gnll, _ = fit_go(v)
        preds["goel_okumoto"] = go_predict(a, b, v)
        fits["goel_okumoto"] = {"a": a, "b": b, "nll": gnll}
        mth, mnll = fit_mo(v)
        preds["musa_okumoto"] = mo_predict(mth, v)
        fits["musa_okumoto"] = {"lam": math.exp(mth[0]), "th": math.exp(mth[1]), "nll": mnll}
    else:
        preds["goel_okumoto"] = preds["musa_okumoto"] = 0.0
    preds["none"] = 0.0
    err = {}
    for m, p in preds.items():
        share = v["d_c"] / (v["d_c"] + p) if (v["d_c"] + p) > 0 else float("nan")
        err[m] = 100.0 * (share - obs)
    out.update(predicted_additions=preds, error_pp=err, fits=fits)
    return out


# ----------------------------------------------------------------------------- bootstrap

def project_views(units, c, shift=1):
    projects = sorted({u["project"] for u in units})
    by = {p: [] for p in projects}
    for u in units:
        by[u["project"]].append(u)
    return projects, [view(by[p], c, shift) for p in projects]


_POOL_STATE = {}


def _boot_init(pviews, sbg_start):
    _POOL_STATE["pviews"] = pviews
    _POOL_STATE["start"] = sbg_start


def _boot_one(w):
    v = add_views(_POOL_STATE["pviews"], w)
    try:
        return endpoint(v, [_POOL_STATE["start"]])["error_pp"], None
    except (ValueError, ZeroDivisionError, FloatingPointError, OverflowError) as ex:
        return None, repr(ex)


def cluster_bootstrap(pviews, B, seed, sbg_start, workers=10):
    """Resample whole projects with replacement. All B resamples are drawn up front from one
    numpy default_rng(seed) stream, so the result does not depend on the number of workers."""
    import multiprocessing as mp
    rng = np.random.default_rng(seed)
    n = len(pviews)
    weights = [np.bincount(rng.integers(0, n, n), minlength=n) for _ in range(B)]
    with mp.get_context("fork").Pool(workers, initializer=_boot_init, initargs=(pviews, sbg_start)) as pool:
        results = pool.map(_boot_one, weights, chunksize=50)
    vals = {"sbg": [], "goel_okumoto": [], "musa_okumoto": [], "none": [], "d_go": [], "d_mo": [], "d_none": []}
    nonfinite = 0
    errors = []
    for e, err in results:
        if e is None or not all(math.isfinite(e[m]) for m in MODELS):
            nonfinite += 1
            errors.append(err)
            continue
        for m in MODELS:
            vals[m].append(e[m])
        vals["d_go"].append(abs(e["goel_okumoto"]) - abs(e["sbg"]))
        vals["d_mo"].append(abs(e["musa_okumoto"]) - abs(e["sbg"]))
        vals["d_none"].append(abs(e["none"]) - abs(e["sbg"]))
    ci = {k: [float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5)), len(x)] for k, x in vals.items()}
    return ci, {"count": nonfinite, "reasons": sorted(set(e for e in errors if e))[:5]}


def fit_identity_checks(ck, label, models, v, ours):
    """For one reported endpoint: our likelihood at the reported parameters equals the reported nll, and
    our own optimum is not lower than the reported nll by more than TOL_OPT_GAIN (the report is the MLE)."""
    f = models["sbg"]["fit"]
    at = sbg_nll((math.log(f["a"]), math.log(f["b"])), v)
    ck.add(f"{label} sBG: likelihood identity and optimum", close(at, f["nll"], TOL_NLL_AT_PARAMS)
           and ours["fits"]["sbg"]["nll"] >= f["nll"] - TOL_OPT_GAIN, f"nll at reported {at:.9f}, reported {f['nll']:.9f}, our optimum {ours['fits']['sbg']['nll']:.9f}")
    g = models["goel_okumoto"]["fit"]
    if "a" in g:
        at = go_nll(g["a"], g["b"], v)
        ck.add(f"{label} Goel-Okumoto: likelihood identity and optimum", close(at, g["nll"], TOL_NLL_AT_PARAMS)
               and ours["fits"]["goel_okumoto"]["nll"] >= g["nll"] - TOL_OPT_GAIN,
               f"reported a {g['a']:.6f} b {g['b']:.6f} nll {g['nll']:.9f} (ours at those {at:.9f}); our optimum a {ours['fits']['goel_okumoto']['a']:.6f} b {ours['fits']['goel_okumoto']['b']:.6f} nll {ours['fits']['goel_okumoto']['nll']:.9f}; detections {int(det_times(v)[1].sum())}")
    m = models["musa_okumoto"]["fit"]
    if "lam" in m:
        at = mo_nll((math.log(m["lam"]), math.log(m["th"])), v)
        ck.add(f"{label} Musa-Okumoto: likelihood identity and optimum", close(at, m["nll"], TOL_NLL_AT_PARAMS)
               and ours["fits"]["musa_okumoto"]["nll"] >= m["nll"] - TOL_OPT_GAIN, f"nll at reported {at:.9f}, reported {m['nll']:.9f}, our optimum {ours['fits']['musa_okumoto']['nll']:.9f}")


# ----------------------------------------------------------------------------- checks

class Checks:
    def __init__(self):
        self.items = []

    def add(self, name, ok, detail=""):
        self.items.append({"name": name, "ok": bool(ok), "detail": detail})
        return ok

    @property
    def passed(self):
        return all(i["ok"] for i in self.items)


def close(x, y, tol):
    return x is not None and y is not None and math.isfinite(x) and math.isfinite(y) and abs(x - y) <= tol


def decide_primary(lo, hi, A, floor=20):
    if A < floor:
        return "inconclusive"
    if lo > 0:
        return "supported"
    if hi < 0:
        return "reversed"
    if lo >= -2 and hi <= 2:
        return "tie"
    return "inconclusive"


def run_checks(ctx, heavy, boot_B=10000, boot_seed=20261209):
    """All checks on one context (raw text plus output dicts). heavy = False skips the refit loops
    (bootstrap, leave-one-out, per-project) so corruption tests stay fast; every count, hash, identity,
    point fit and decision check still runs."""
    ck = Checks()
    out = ctx["outputs"]
    base, prim, sec = out["baseline.json"], out["primary.json"], out["secondary.json"]
    dec, ext = out["run-1-decision.json"], out["extension-run.json"]
    recomputed = {}

    # hashes and seal
    ck.add("sweep sha256 matches PROTOCOL.md", sha256_bytes(ctx["sweep_text"].encode()) == SWEEP_SHA)
    ck.add("detections sha256 matches PROTOCOL.md", sha256_bytes(ctx["det_text"].encode()) == DETECTIONS_SHA)
    proto = ctx["protocol_text"]
    ck.add("PROTOCOL.md states both input hashes", SWEEP_SHA in proto and DETECTIONS_SHA in proto)
    seal_bad = [f for f, h in ctx["seal"]["files"].items() if sha256_file(os.path.join(PKG, f)) != h]
    ck.add("seal intact (every sealed file matches results/freeze.json)", not seal_bad, f"changed: {seal_bad}")
    a1_bad = [f for f, h in ctx["seal_a1"]["files"].items() if sha256_file(os.path.join(PKG, f)) != h]
    ck.add("amendment seal intact (results/freeze-amendment-1.json)", not a1_bad and "AMENDMENT-1.md" in ctx["seal_a1"]["files"],
           f"changed: {a1_bad}")

    rows = parse_sweep(ctx["sweep_text"])
    dets = parse_detections(ctx["det_text"])
    units = mutation_units(rows)
    projects = sorted({r["project"] for r in rows})
    ck.add("cohort size 37,247 rows, 37 projects, 3,219 mutations",
           (len(rows), len(projects), len(units)) == (37247, 37, 3219) == (37247, prim["n_projects"], prim["n_mutations"]),
           f"rows {len(rows)}, projects {len(projects)}, mutations {len(units)}")

    # Fig. 24
    counts = fig24(units)
    recomputed["fig24_counts"] = counts
    rep = {int(k): v for k, v in base["fig24_counts"].items()}
    ck.add("Fig. 24 counts equal the notebook rule at all 17 cutoffs", rep == counts, f"ours {counts}")
    ck.add("Fig. 24 counts non-decreasing in the report", all(rep[a] <= rep[b] for a, b in zip(FIG24_K, FIG24_K[1:])))
    shares_ok = all(close(base["fig24_shares"][str(k)], counts[k] / counts[500], TOL_IDENTITY) for k in FIG24_K)
    ck.add("Fig. 24 shares = count(<= k) / count(<= 500)", shares_ok)
    pct = {k: round(100 * counts[k] / counts[500]) for k in PAPER_PCT}
    ck.add("rounded shares equal the paper's 55, 76, 86, 96", pct == PAPER_PCT, f"ours {pct}")
    ck.add("plateau at 500 within 332 to 342", 332 <= counts[500] <= 342, f"{counts[500]}")

    # Table 5
    t5 = table5(rows, dets)
    recomputed["table5"] = t5
    ok_nb = all(close(t5[c], NOTEBOOK_TABLE5[c], 1e-12) for c in TABLE5_COLS)
    ok_rep = all(close(t5[c], base["table5"][c], 1e-12) for c in TABLE5_COLS)
    ck.add("Table 5 means equal the notebook's saved output (1e-12)", ok_nb,
           "; ".join(f"{c} {t5[c]:.15g}" for c in TABLE5_COLS if not close(t5[c], NOTEBOOK_TABLE5[c], 1e-12)))
    ck.add("Table 5 means equal the reported baseline (1e-12)", ok_rep)
    ck.add("baseline within_tolerance flag agrees", base["within_tolerance"] is (pct == PAPER_PCT and ok_nb and 332 <= counts[500] <= 342))

    # primary endpoint, point estimates
    v100 = view(units, 100)
    ep = endpoint(v100)
    recomputed["endpoint_c100"] = {k: ep[k] for k in ("found_by_cutoff", "found_by_horizon", "observed_additions", "observed_share", "predicted_additions", "error_pp")}
    pe = prim["endpoint"]
    ck.add("endpoint counts 291 / 337 / 46", (pe["found_by_cutoff"], pe["found_by_horizon"], pe["observed_additions"]) ==
           (ep["found_by_cutoff"], ep["found_by_horizon"], ep["observed_additions"]),
           f"ours {ep['found_by_cutoff']}/{ep['found_by_horizon']}/{ep['observed_additions']}")
    ck.add("observed share identity", close(pe["observed_share"], ep["observed_share"], TOL_IDENTITY))
    pm = pe["models"]
    for m in MODELS:
        p = pm[m]
        sh = pe["found_by_cutoff"] / (pe["found_by_cutoff"] + p["predicted_additions"])
        ck.add(f"{m}: predicted share and error follow from predicted additions",
               close(p["predicted_share"], sh, TOL_IDENTITY) and close(p["error_pp"], 100 * (sh - pe["observed_share"]), TOL_IDENTITY))
        ck.add(f"{m}: error matches our independent refit within {TOL_POINT_PP} pp",
               close(p["error_pp"], ep["error_pp"][m], TOL_POINT_PP), f"report {p['error_pp']:.6f}, ours {ep['error_pp'][m]:.6f}")
    # likelihood identities at the producer's parameters
    f = pm["sbg"]["fit"]
    th_rep = (math.log(f["a"]), math.log(f["b"]))
    ck.add("sBG: our likelihood at the reported (a, b) equals the reported nll",
           close(sbg_nll(th_rep, v100), f["nll"], TOL_NLL_AT_PARAMS), f"ours {sbg_nll(th_rep, v100):.9f} vs {f['nll']:.9f}")
    ck.add("sBG: predicted additions follow from the reported (a, b) and the at-risk count",
           close(sbg_predict(th_rep, v100), pm["sbg"]["predicted_additions"], 1e-6), f"at risk {v100['at_risk']}")
    ck.add("sBG: reported fit is the optimum (ours not lower by more than 1e-4)", ep["fits"]["sbg"]["nll"] >= f["nll"] - TOL_OPT_GAIN,
           f"ours {ep['fits']['sbg']['nll']:.9f}")
    g = pm["goel_okumoto"]["fit"]
    ck.add("GO: our likelihood at the reported (a, b) equals the reported nll", close(go_nll(g["a"], g["b"], v100), g["nll"], TOL_NLL_AT_PARAMS),
           f"ours {go_nll(g['a'], g['b'], v100):.9f} vs {g['nll']:.9f}")
    ck.add("GO: predicted additions follow from the reported (a, b)", close(go_predict(g["a"], g["b"], v100), pm["goel_okumoto"]["predicted_additions"], 1e-6))
    ck.add("GO: reported fit is the optimum", ep["fits"]["goel_okumoto"]["nll"] >= g["nll"] - TOL_OPT_GAIN)
    mo = pm["musa_okumoto"]["fit"]
    th_mo = (math.log(mo["lam"]), math.log(mo["th"]))
    ck.add("MO: our likelihood at the reported (lambda, theta) equals the reported nll", close(mo_nll(th_mo, v100), mo["nll"], TOL_NLL_AT_PARAMS),
           f"ours {mo_nll(th_mo, v100):.9f} vs {mo['nll']:.9f}")
    ck.add("MO: predicted additions follow from the reported parameters", close(mo_predict(th_mo, v100), pm["musa_okumoto"]["predicted_additions"], 1e-6))
    ck.add("MO: reported fit is the optimum", ep["fits"]["musa_okumoto"]["nll"] >= mo["nll"] - TOL_OPT_GAIN)

    # primary decision, from the reported interval and from the protocol rules
    Dp = abs(pm["goel_okumoto"]["error_pp"]) - abs(pm["sbg"]["error_pp"])
    Dv = abs(ep["error_pp"]["goel_okumoto"]) - abs(ep["error_pp"]["sbg"])
    recomputed["primary_endpoint"] = Dv
    ci = prim["bootstrap"]["ci95"]
    lo, hi, nb = ci["abs_err_minus_sbg"]["goel_okumoto"]
    ck.add("primary D = |err GO| - |err sBG| identity (decision file)", close(dec["primary"]["point"], Dp, TOL_IDENTITY))
    ck.add("primary D matches our refit within 0.02 pp", close(Dp, Dv, 2 * TOL_POINT_PP), f"report {Dp:.6f}, ours {Dv:.6f}")
    ck.add("all intervals ordered and use B finite replicates", all(
        (x[0] <= x[1] and x[2] == prim["bootstrap"]["B"]) for x in [ci[m] for m in MODELS] + list(ci["abs_err_minus_sbg"].values())))
    ck.add("decision file copies the reported primary interval", dec["primary"]["ci95"] == [lo, hi] and dec["primary"]["B"] == 2000 and dec["primary"]["seed"] == 0)
    dprim = decide_primary(lo, hi, pe["observed_additions"])
    ck.add("primary decision follows the protocol rule", dec["primary"]["decision"] == dprim and ext["primary_result"]["decision"] == dprim
           and dec["primary"]["met"] is (dprim == "supported") and ext["primary_result"]["target_met"] is (dprim == "supported"), dprim)
    slo, shi, _ = ci["sbg"]
    hw = (shi - slo) / 2
    e_s = pm["sbg"]["error_pp"]
    acc = "accurate" if abs(e_s) <= 3 else ("under-predicts the late finds" if e_s > 3 else "over-predicts the late finds")
    cp = dec["co_primary"]
    ck.add("co-primary accuracy label and reliability follow the protocol rule",
           cp["accuracy"] == acc and cp["met"] is (abs(e_s) <= 3) and close(cp["half_width"], hw, TOL_IDENTITY)
           and cp["reliable_for_action"] is (hw <= 6) and ext["co_primary"]["accuracy"] == acc
           and ext["co_primary"]["reliable_for_action"] is (hw <= 6), f"{acc}, half-width {hw:.4f}")
    mlo, mhi, _ = ci["abs_err_minus_sbg"]["musa_okumoto"]
    tie = mlo >= -2 and mhi <= 2
    ck.add("MO vs sBG tie rule", dec["musa_okumoto_vs_sbg"]["tie"] is tie and dec["musa_okumoto_vs_sbg"]["ci95"] == [mlo, mhi])
    ck.add("run record rounds the primary numbers correctly",
           ext["primary_result"]["point"] == round(Dp, 2) and ext["primary_result"]["ci95"] == [round(lo, 2), round(hi, 2)]
           and ext["co_primary"]["sbg_error_pp"] == round(e_s, 2) and ext["co_primary"]["ci95"] == [round(slo, 2), round(shi, 2)])
    # seed stability claim
    seeds = dict(prim["seed_stability"]["by_seed"])
    seeds["0"] = ci

    def ends(s, key):
        x = seeds[s]["sbg"] if key == "sbg" else seeds[s]["abs_err_minus_sbg"][key]
        return x[0], x[1]

    keys = {"sbg": "sbg", "d_go": "goel_okumoto", "d_mo": "musa_okumoto"}
    vs0 = {k: max(abs(ends(s, key)[i] - ends("0", key)[i]) for s in "1234" for i in (0, 1)) for k, key in keys.items()}
    pairwise = {k: max(abs(ends(s, key)[i] - ends(t, key)[i]) for s in "01234" for t in "01234" for i in (0, 1)) for k, key in keys.items()}
    recomputed["seed_spread_pp"] = {"max_deviation_from_seed0": vs0, "max_pairwise_seeds0to4": pairwise}
    stated = ext.get("seed_stability_pp", {})
    ck.add("seed-stability numbers in the amended record equal the largest endpoint deviation from seed 0 and the largest pairwise spread over seeds 0 to 4",
           all(round(vs0[k], 2) == stated.get("max_deviation_from_seed0", {}).get(k) for k in keys)
           and all(round(pairwise[k], 2) == stated.get("max_pairwise_seeds0to4", {}).get(k) for k in keys),
           f"deviation from seed 0 {json.dumps(vs0)}; the protocol's 'within 0.5 points of each other' read pairwise over seeds 0 to 4 gives {json.dumps(pairwise)}")
    missed = any(v > 0.5 for v in list(vs0.values()) + list(pairwise.values()))
    ck.add("seed-stability expectation (0.5 points): the record lists it as missed exactly when a spread exceeds 0.5",
           missed == any("seed stability" in x for x in ext.get("missed_protocol_expectations", [])))

    # held-out split
    dev = sorted(p for p in projects if dev_project(p))
    held = sorted(p for p in projects if not dev_project(p))
    ck.add("development slice is 8 projects by sha256 % 4 == 0; held-out list is the other 29",
           len(dev) == 8 and sorted(sec["heldout"]["projects"]) == held and len(sec["heldout"]["projects"]) == len(set(sec["heldout"]["projects"])) == 29,
           f"dev {dev}")
    vh = view([u for u in units if u["project"] in set(held)], 100)
    eh = endpoint(vh)
    he = sec["heldout"]["endpoint"]
    ck.add("held-out counts", (he["found_by_cutoff"], he["found_by_horizon"], he["observed_additions"]) ==
           (eh["found_by_cutoff"], eh["found_by_horizon"], eh["observed_additions"]), f"ours {eh['found_by_cutoff']}/{eh['found_by_horizon']}")
    ck.add("held-out point errors match our refit", all(close(he["models"][m]["error_pp"], eh["error_pp"][m], TOL_POINT_PP) for m in MODELS),
           json.dumps({m: [he["models"][m]["error_pp"], eh["error_pp"][m]] for m in MODELS}))
    fit_identity_checks(ck, "held-out", he["models"], vh, eh)
    recomputed["heldout_error_pp"] = eh["error_pp"]

    # cutoff stress
    cut_ok, cut_detail = True, {}
    for c in (20, 50, 100, 200):
        vc = view(units, c)
        ec = endpoint(vc)
        rc = sec["cutoffs"][str(c)]["endpoint"]
        fit_identity_checks(ck, f"cutoff {c}", rc["models"], vc, ec)
        ok = (rc["found_by_cutoff"], rc["found_by_horizon"]) == (ec["found_by_cutoff"], ec["found_by_horizon"]) and \
            all(close(rc["models"][m]["error_pp"], ec["error_pp"][m], TOL_POINT_PP) for m in MODELS)
        cut_ok &= ok
        cut_detail[c] = {m: round(ec["error_pp"][m], 4) for m in MODELS}
    recomputed["cutoff_error_pp"] = cut_detail
    ck.add("cutoff stress (20, 50, 100, 200): counts and point errors match our refits", cut_ok, json.dumps(cut_detail))

    # pair level
    pv = view(pair_units(rows), 100)
    ep2 = endpoint(pv)
    rp = sec["pair_level"]
    ck.add("pair level counts 1,161 / 1,213 and point errors", (rp["found_by_cutoff"], rp["found_by_horizon"]) == (ep2["found_by_cutoff"], ep2["found_by_horizon"])
           and all(close(rp["models"][m]["error_pp"], ep2["error_pp"][m], TOL_POINT_PP) for m in MODELS),
           json.dumps({m: round(ep2["error_pp"][m], 4) for m in MODELS}))
    fit_identity_checks(ck, "pair level", rp["models"], pv, ep2)
    recomputed["pair_error_pp"] = ep2["error_pp"]

    # ablation: fit from input 1
    va = view(units, 100, shift=0)
    tha, _ = fit_sbg(va)
    pa = sbg_predict(tha, va)
    ea = 100 * (va["d_c"] / (va["d_c"] + pa) - va["d_c"] / va["d_h"])
    ab = sec["ablation_no_first_input_split"]
    ck.add("ablation (sBG from input 1) matches our refit", close(ab["error_pp"], ea, TOL_POINT_PP), f"report {ab['error_pp']:.6f}, ours {ea:.6f}")
    recomputed["ablation_error_pp"] = ea

    if heavy:
        # leave one project out
        lopo = {}
        for p in projects:
            lopo[p] = endpoint(view([u for u in units if u["project"] != p], 100))["error_pp"]["sbg"]
        rl = sec["lopo_sbg_error_pp"]
        bad = {p: [rl["by_project"][p], lopo[p]] for p in projects if not close(rl["by_project"][p], lopo[p], TOL_POINT_PP)}
        ck.add("leave-one-project-out: 37 refits match", not bad and close(rl["min"], min(lopo.values()), TOL_POINT_PP)
               and close(rl["max"], max(lopo.values()), TOL_POINT_PP), f"mismatches {bad}; ours min {min(lopo.values()):.4f} max {max(lopo.values()):.4f}")
        recomputed["lopo_min_max"] = [min(lopo.values()), max(lopo.values())]
        # leave one test out, tests keyed by the full pytest id (AMENDMENT-1.md)
        tests, full = {}, {}
        for r in rows:
            if r["status"] == "Killed" and r["foundidx"] is not None:
                key = f"{r['project']}::{r['test']}"
                tests[key] = tests.get(key, 0) + 1
                full[key] = (r["project"], r["test"])
        rt = sec["loto_sbg_error_pp"]
        loto, bad = {}, {}
        for key in tests:
            proj, name = full[key]
            keep = [r for r in rows if not (r["project"] == proj and r["test"] == name)]
            loto[key] = endpoint(view(mutation_units(keep), 100))["error_pp"]["sbg"]
            got = rt["by_test"].get(key)
            if got is None or got["rows_found"] != tests[key] or not close(got["sbg_error_pp"], loto[key], TOL_POINT_PP):
                bad[key] = [got, tests[key], loto[key]]
        ck.add(f"leave-one-test-out: {len(tests)} tests, rows_found and refits match", not bad and len(tests) == len(rt["by_test"])
               and close(rt["min"], min(loto.values()), TOL_POINT_PP) and close(rt["max"], max(loto.values()), TOL_POINT_PP),
               f"mismatches {list(bad)[:5]}; ours min {min(loto.values()):.4f} max {max(loto.values()):.4f}")
        recomputed["loto_min_max"] = [min(loto.values()), max(loto.values())]
        # per project fits and decision rule
        rpp = {x["project"]: x for x in sec["per_project"]}
        names, pviews = project_views(units, 100)
        flags = {}
        bad = {}
        for p, pvw in zip(names, pviews):
            if pvw["d_c"] == 0:
                continue
            th, _ = fit_sbg(pvw)
            pr = sbg_predict(th, pvw)
            flags[p] = (pr >= 0.5, pvw["d_h"] - pvw["d_c"] > 0)
            got = rpp.get(p)
            if got is None or got["found_by_100"] != pvw["d_c"] or got["observed_additions"] != pvw["d_h"] - pvw["d_c"] or \
                    (got["predicted_additions"] >= 0.5) != (pr >= 0.5) or \
                    abs(got["predicted_additions"] - pr) > max(TOL_PER_PROJECT_ADD, 0.01 * abs(pr)):
                bad[p] = [got, pr]
        dr = sec["decision_rule"]
        fl = sum(1 for f_, _ in flags.values() if f_)
        late = sum(1 for _, l_ in flags.values() if l_)
        agree = sum(1 for f_, l_ in flags.values() if f_ == l_)
        tp = sum(1 for f_, l_ in flags.values() if f_ and l_)
        ck.add("per-project fits (26 projects with a find by 100) and decision-rule counts", not bad and len(flags) == len(rpp) == dr["n_projects"] == 26
               and (dr["flagged"], dr["with_late_find"], dr["agree"]) == (fl, late, agree),
               f"flagged {fl}, late {late}, agree {agree}, true positives {tp}; mismatches {list(bad)}")
        recomputed["decision_rule"] = {"flagged": fl, "with_late_find": late, "agree": agree, "true_positives": tp}
        # our own cluster bootstrap
        t0 = time.time()
        names, pviews = project_views(units, 100)
        start = [math.log(ep["fits"]["sbg"]["a"]), math.log(ep["fits"]["sbg"]["b"])]
        bci, nonfinite = cluster_bootstrap(pviews, boot_B, boot_seed, start)
        recomputed["bootstrap"] = {"B": boot_B, "seed": boot_seed, "nonfinite": nonfinite, "rng": "numpy default_rng(seed).integers(0, 37, 37) per replicate over projects sorted by name", "ci95": bci, "seconds": round(time.time() - t0, 1)}
        pairs = [("sbg", ci["sbg"]), ("goel_okumoto", ci["goel_okumoto"]), ("musa_okumoto", ci["musa_okumoto"]),
                 ("d_go", ci["abs_err_minus_sbg"]["goel_okumoto"]), ("d_mo", ci["abs_err_minus_sbg"]["musa_okumoto"])]
        diffs = {k: [round(r[0] - bci[k][0], 3), round(r[1] - bci[k][1], 3)] for k, r in pairs}
        ck.add(f"reported B = 2,000 intervals within {TOL_BOOT_PP} pp of our B = {boot_B:,} intervals (separate RNG stream)",
               all(abs(x) <= TOL_BOOT_PP for d in diffs.values() for x in d), json.dumps(diffs))
        ours_dec = decide_primary(bci["d_go"][0], bci["d_go"][1], ep["observed_additions"])
        ours_hw = (bci["sbg"][1] - bci["sbg"][0]) / 2
        ck.add("decisions unchanged under our bootstrap (primary, reliability, MO tie)",
               ours_dec == dprim and (ours_hw <= 6) == (hw <= 6) and (bci["d_mo"][0] >= -2 and bci["d_mo"][1] <= 2) == tie,
               f"primary {ours_dec} [{bci['d_go'][0]:.3f}, {bci['d_go'][1]:.3f}], sBG half-width {ours_hw:.3f}")
    return ck, recomputed


# ----------------------------------------------------------------------------- corruptions

def corrupt_contexts(ctx):
    rows = ctx["sweep_text"].splitlines(keepends=True)
    header, body = rows[0], rows[1:]
    parsed = list(csv.reader(io.StringIO("".join(body))))
    fields = next(csv.reader(io.StringIO(header)))
    ix = {f: i for i, f in enumerate(fields)}

    def to_text(rs):
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        for r in rs:
            w.writerow(r)
        return header + buf.getvalue()

    # mutations killed by exactly one row with an index, found within 100 inputs
    kills = {}
    for i, r in enumerate(parsed):
        if r[ix["status"]] == "Killed" and r[ix["foundidx"]] != "None":
            kills.setdefault((r[ix["filename"]], r[ix["mutation"]]), []).append(i)
    single = sorted(i[0] for k, i in kills.items() if len(i) == 1 and int(parsed[i[0]][ix["foundidx"]]) < 50)
    target = single[0]

    out = []

    def with_outputs(name, fn):
        c = copy.deepcopy(ctx)
        fn(c["outputs"])
        out.append((name, c))

    def with_sweep(name, rs, keep_hash=False):
        c = copy.deepcopy(ctx)
        c["sweep_text"] = to_text(rs)
        out.append((name, c))

    def swap_fig24(o):
        b = o["baseline.json"]["fig24_counts"]
        b["20"], b["100"] = b["100"], b["20"]
    with_outputs("reorder: swap the Fig. 24 counts at 20 and 100 inputs", swap_fig24)
    with_sweep("reorder: reverse the row order of the released sweep CSV", list(reversed(parsed)))

    def bump(o):
        o["primary.json"]["endpoint"]["models"]["sbg"]["error_pp"] += 0.05
    with_outputs("score change: sBG error +0.05 points in primary.json", bump)

    def bump_ci(o):
        o["primary.json"]["bootstrap"]["ci95"]["abs_err_minus_sbg"]["goel_okumoto"][0] = 0.1
    with_outputs("score change: primary interval lower end moved to +0.1", bump_ci)
    rs = copy.deepcopy(parsed)
    rs[target][ix["foundidx"]] = "150"
    with_sweep("score change: one foundidx in the sweep set to 150", rs)

    def drop_held(o):
        o["secondary.json"]["heldout"]["projects"] = o["secondary.json"]["heldout"]["projects"][1:]
    with_outputs("membership change: drop one project from the held-out list", drop_held)

    def add_dev(o):
        o["secondary.json"]["heldout"]["projects"] = sorted(set(o["secondary.json"]["heldout"]["projects"]) | {"hyperlink"})
    with_outputs("membership change: move a development project into the held-out list", add_dev)
    with_sweep("membership change: delete every hpack row from the sweep", [r for r in parsed if r[ix["filename"]] != "hpack"])
    rs = copy.deepcopy(parsed)
    rs[target][ix["status"]] = "Survived"
    with_sweep("label flip: one Killed row relabelled Survived", rs)

    def flip_dec(o):
        o["run-1-decision.json"]["primary"]["decision"] = "supported"
    with_outputs("label flip: primary decision inconclusive -> supported", flip_dec)

    def flip_rel(o):
        o["run-1-decision.json"]["co_primary"]["reliable_for_action"] = True
    with_outputs("label flip: co-primary reliable_for_action false -> true", flip_rel)
    return out


# ----------------------------------------------------------------------------- main

def load_ctx(run_dir, record_path):
    outs = {}
    for name in ("baseline.json", "primary.json", "secondary.json"):
        with open(os.path.join(run_dir, name)) as f:
            outs[name] = json.load(f)
    run = os.path.basename(os.path.normpath(run_dir))
    for name, path in (("run-1-decision.json", os.path.join(PKG, "results", f"{run}-decision.json")),
                       ("extension-run.json", record_path)):
        with open(path) as f:
            outs[name] = json.load(f)
    with open(SWEEP, encoding="utf-8") as f:
        sweep_text = f.read()
    with open(DETECTIONS, encoding="utf-8") as f:
        det_text = f.read()
    with open(os.path.join(PKG, "PROTOCOL.md"), encoding="utf-8") as f:
        protocol = f.read()
    with open(os.path.join(PKG, "results", "freeze.json")) as f:
        seal = json.load(f)
    with open(os.path.join(PKG, "results", "freeze-amendment-1.json")) as f:
        seal_a1 = json.load(f)
    return {"outputs": outs, "sweep_text": sweep_text, "det_text": det_text, "protocol_text": protocol, "seal": seal,
            "seal_a1": seal_a1}, run


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default=os.path.join(PKG, "results", "run-3"))
    ap.add_argument("--record", default=os.path.join(PKG, "results", "amendment-1-run.json"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--B", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=20261209)
    a = ap.parse_args()
    t0 = time.time()
    ctx, run = load_ctx(a.run, a.record)
    ck, recomputed = run_checks(ctx, heavy=True, boot_B=a.B, boot_seed=a.seed)
    print(f"main checks: {sum(i['ok'] for i in ck.items)} of {len(ck.items)} ok ({time.time() - t0:.0f} s)", flush=True)
    clean, _ = run_checks(ctx, heavy=False)
    clean_fail = {i["name"] for i in clean.items if not i["ok"]}
    corr = []
    for name, c in corrupt_contexts(ctx):
        cck, _ = run_checks(c, heavy=False)
        failed = [i["name"] for i in cck.items if not i["ok"] and i["name"] not in clean_fail]
        corr.append({"name": name, "rejected": bool(failed), "newly_failed_checks": failed})
        print(f"corruption '{name}': rejected={bool(failed)} ({len(failed)} checks failed)", flush=True)
    files = {os.path.relpath(os.path.join(a.run, n), PKG): None for n in ("baseline.json", "primary.json", "secondary.json")}
    files[f"results/{run}-decision.json"] = None
    files[os.path.relpath(os.path.abspath(a.record), PKG)] = None
    files["results/freeze.json"] = None
    files["results/freeze-amendment-1.json"] = None
    files["PROTOCOL.md"] = None
    files["AMENDMENT-1.md"] = None
    inputs = {k: sha256_file(os.path.join(PKG, k)) for k in files}
    inputs[os.path.relpath(SWEEP, PKG)] = sha256_file(SWEEP)
    inputs[os.path.relpath(DETECTIONS, PKG)] = sha256_file(DETECTIONS)
    rec = {"validator": "validate/validate_amendment1.py", "amendment": "AMENDMENT-1.md", "supersedes": "results/extension-validation.json",
           "run": run, "inputs": inputs,
           "independence": "stdlib csv parsing, own likelihoods, own optimiser (grid plus Nelder-Mead plus bounded L-BFGS-B polish, profile likelihood for Goel-Okumoto), own bootstrap; no import of src/ or scripts/",
           "tolerances": {"identity": TOL_IDENTITY, "nll_at_reported_params": TOL_NLL_AT_PARAMS, "optimum_gain": TOL_OPT_GAIN,
                          "point_error_pp": TOL_POINT_PP, "per_project_additions": f"{TOL_PER_PROJECT_ADD} absolute or 1% relative",
                          "bootstrap_endpoint_pp": TOL_BOOT_PP, "counts": "exact"},
           "passed": ck.passed and all(c["rejected"] for c in corr),
           "checks": ck.items, "corruption_tests": corr, "recomputed": recomputed,
           "corruption_scope": "corruption runs repeat every check except the refit loops (bootstrap, leave-one-out, per-project); a corruption counts as rejected only if a check that passed on the clean data fails on the corrupted copy",
           "clean_light_failures": sorted(clean_fail),
           "seconds": round(time.time() - t0, 1)}
    with open(a.out, "x") as f:  # never overwrite a validation record
        json.dump(rec, f, indent=1, default=float)
        f.write("\n")
    print(json.dumps({"passed": rec["passed"], "failed": [i["name"] for i in ck.items if not i["ok"]],
                      "not_rejected": [c["name"] for c in corr if not c["rejected"]]}, indent=1))
    return 0 if rec["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
