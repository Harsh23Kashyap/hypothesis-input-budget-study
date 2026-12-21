"""Validator for the amendment 2 run (AMENDMENT-2.md, run-5): the fixed-cohort stratified bootstrap.

Written by an agent that did not write src/pbt_budget_a2.py or scripts/run_amendment2.py, from
AMENDMENT-2.md, PROTOCOL.md and the released sweep CSV only. It does not import anything from src/ or
scripts/. The censored view, the three likelihoods and their optimisers come from validate/validate_amendment1.py
(the earlier independent validator, also not producer code). The stratified bootstrap here is new and
built differently from the producer's: per-unit weights from one multinomial draw per project
(numpy default_rng(seed).multinomial(n_p, uniform)), turned into the binned view by weighted bincounts,
with a different seed (20261210 by default) and 4 worker processes.

Checks: input hash, all four seals, run-meta, the cohort and its per-project unit counts, every reported
count, point error, likelihood identity, interval ordering, decision label, seed-stability number,
non-finite count, the run-3 interval copied beside, the run record's rounding, the pair-level secondary,
and our own stratified intervals against the reported ones within 2 points (PROTOCOL.md bootstrap
tolerance). Then planted corruptions (reorder, score change, membership change, label flip, seal) must
each make a check that passed on the clean data fail.

Usage:
  python validate/validate_amendment2.py --out results/amendment-2-validation.json
"""
import argparse
import copy
import csv
import io
import json
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import validate_amendment1 as v1  # noqa: E402  (independent validator, not producer code)

PKG = v1.PKG
RUN = os.path.join(PKG, "results", "run-5")
RECORD = os.path.join(PKG, "results", "amendment-2-run.json")
RUN3_DECISION = os.path.join(PKG, "results", "run-3-decision.json")
SEALS = ("results/freeze.json", "results/freeze-amendment-1.json", "results/freeze-amendment-2.json",
         "results/freeze-amendment-2-design.json")
A2_FILES = {"AMENDMENT-2.md", "src/pbt_budget_a2.py", "scripts/run_amendment2.py", "tests/test_pbt_budget_a2.py"}
C, H = 100, v1.H
MODELS = v1.MODELS
TOL_IDENTITY = v1.TOL_IDENTITY
TOL_NLL = v1.TOL_NLL_AT_PARAMS
TOL_GAIN = v1.TOL_OPT_GAIN
TOL_POINT = v1.TOL_POINT_PP
TOL_BOOT = 2.0       # PROTOCOL.md bootstrap tolerance, named in AMENDMENT-2.md Implementation
TOL_SEED = 0.5       # AMENDMENT-2.md seed-stability expectation
CI_KEYS = ("sbg", "goel_okumoto", "musa_okumoto", "none", "observed_share", "d_go", "d_mo", "d_none")


# ----------------------------------------------------------------------------- stratified bootstrap

def unit_indices(units, c=C, shift=1):
    """Per-unit bin positions so that a weighted bincount reproduces v1.view for any unit weights."""
    n = len(units)
    T = c - shift
    found = np.full(n, -1)
    cens = np.full(n, -1)
    dc = np.zeros(n)
    dh = np.zeros(n)
    risk = np.zeros(n)
    for i, u in enumerate(units):
        K, V = u["K"], u["V"]
        if K <= c:
            dc[i] = 1
            if K - shift >= 1:
                found[i] = K - shift
        else:
            risk[i] = V >= c
            if min(V, c) - shift >= 1:
                cens[i] = min(V, c) - shift
        dh[i] = K <= H
    return {"found": found, "cens": cens, "dc": dc, "dh": dh, "risk": risk, "T": T, "c": c, "shift": shift}


def weighted_view(ix, w):
    L = ix["T"] + 1
    fm, cm = ix["found"] >= 0, ix["cens"] >= 0
    return {"found": np.bincount(ix["found"][fm], weights=w[fm], minlength=L).astype(float),
            "cens": np.bincount(ix["cens"][cm], weights=w[cm], minlength=L).astype(float),
            "d_c": float(np.sum(w * ix["dc"])), "d_h": float(np.sum(w * ix["dh"])), "at_risk": float(np.sum(w * ix["risk"])),
            "T": ix["T"], "c": ix["c"], "shift": ix["shift"]}


def strata(units):
    names = sorted({u["project"] for u in units})
    pos = {p: [] for p in names}
    for i, u in enumerate(units):
        pos[u["project"]].append(i)
    return names, [np.array(pos[p]) for p in names]


def stratified_weights(n_units, pos, rng):
    """One replicate: per project, n_p draws with replacement among its own units (multinomial)."""
    w = np.zeros(n_units)
    for p in pos:
        w[p] = rng.multinomial(len(p), np.full(len(p), 1.0 / len(p)))
    return w


_STATE = {}


def _init(start):
    _STATE["start"] = start


def _one(v):
    try:
        return v1.endpoint(v, [_STATE["start"]])["error_pp"], v["d_c"] / v["d_h"]
    except (ValueError, ZeroDivisionError, FloatingPointError, OverflowError):
        return None, None


def stratified_bootstrap(units, B, seed, start, workers=4):
    import multiprocessing as mp
    ix = unit_indices(units)
    names, pos = strata(units)
    rng = np.random.default_rng(seed)
    views, kept = [], True
    for _ in range(B):
        w = stratified_weights(len(units), pos, rng)
        kept &= all(int(w[p].sum()) == len(p) for p in pos)  # every project kept with its own unit count
        views.append(weighted_view(ix, w))
    with mp.get_context("fork").Pool(workers, initializer=_init, initargs=(start,)) as pool:
        res = pool.map(_one, views, chunksize=100)
    vals = {k: [] for k in CI_KEYS}
    nonfinite = 0
    for e, share in res:
        if e is None or not all(math.isfinite(e[m]) for m in MODELS):
            nonfinite += 1
            continue
        for m in MODELS:
            vals[m].append(e[m])
        vals["observed_share"].append(share)
        vals["d_go"].append(abs(e["goel_okumoto"]) - abs(e["sbg"]))
        vals["d_mo"].append(abs(e["musa_okumoto"]) - abs(e["sbg"]))
        vals["d_none"].append(abs(e["none"]) - abs(e["sbg"]))
    ci = {k: [float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5)), len(x)] for k, x in vals.items()}
    return ci, {"non_finite": nonfinite, "strata_kept": bool(kept), "n_strata": len(names),
                "rng": f"numpy default_rng({seed}); per replicate, per project in sorted order, multinomial(n_p, uniform)"}


def reported_ci(boot):
    ci = boot["ci95"]
    out = {m: ci[m] for m in MODELS}
    out["observed_share"] = ci["observed_share"]
    out["d_go"] = ci["abs_err_minus_sbg"]["goel_okumoto"]
    out["d_mo"] = ci["abs_err_minus_sbg"]["musa_okumoto"]
    out["d_none"] = ci["abs_err_minus_sbg"]["none"]
    return out


# ----------------------------------------------------------------------------- checks

def decide(lo, hi, A, floor=20):
    d = v1.decide_primary(lo, hi, A, floor)
    return f"{d} (fixed cohort)"


def fit_checks(ck, label, models, v, ours):
    v1.fit_identity_checks(ck, label, models, v, ours)
    fc = models["sbg"]["fit"]
    ck.add(f"{label} sBG: predicted additions follow from reported (a, b) and the at-risk count",
           v1.close(v1.sbg_predict((math.log(fc["a"]), math.log(fc["b"])), v), models["sbg"]["predicted_additions"], 1e-6))
    g = models["goel_okumoto"]["fit"]
    ck.add(f"{label} Goel-Okumoto: predicted additions follow from reported (a, b)",
           v1.close(v1.go_predict(g["a"], g["b"], v), models["goel_okumoto"]["predicted_additions"], 1e-6))
    m = models["musa_okumoto"]["fit"]
    ck.add(f"{label} Musa-Okumoto: predicted additions follow from reported parameters",
           v1.close(v1.mo_predict((math.log(m["lam"]), math.log(m["th"])), v), models["musa_okumoto"]["predicted_additions"], 1e-6))


def endpoint_checks(ck, label, pe, ep):
    ck.add(f"{label}: counts found by 100, by 500, additions",
           (pe["found_by_cutoff"], pe["found_by_horizon"], pe["observed_additions"]) ==
           (ep["found_by_cutoff"], ep["found_by_horizon"], ep["observed_additions"]),
           f"ours {ep['found_by_cutoff']}/{ep['found_by_horizon']}/{ep['observed_additions']}")
    ck.add(f"{label}: observed share = found by 100 / found by 500",
           v1.close(pe["observed_share"], pe["found_by_cutoff"] / pe["found_by_horizon"], TOL_IDENTITY))
    for m in MODELS:
        p = pe["models"][m]
        sh = pe["found_by_cutoff"] / (pe["found_by_cutoff"] + p["predicted_additions"])
        ck.add(f"{label} {m}: share and error follow from predicted additions",
               v1.close(p["predicted_share"], sh, TOL_IDENTITY) and v1.close(p["error_pp"], 100 * (sh - pe["observed_share"]), TOL_IDENTITY))
        ck.add(f"{label} {m}: error matches our refit within {TOL_POINT} pp", v1.close(p["error_pp"], ep["error_pp"][m], TOL_POINT),
               f"report {p['error_pp']:.6f}, ours {ep['error_pp'][m]:.6f}")


def run_checks(ctx, heavy, B=10000, B_pair=2000, seed=20261210):
    ck = v1.Checks()
    o = ctx["outputs"]
    prim, sec, dec, meta, rec, r3 = (o["primary.json"], o["secondary.json"], o["decision.json"], o["run-meta.json"],
                                     o["amendment-2-run.json"], o["run-3-decision.json"])
    recomputed = {}

    # hashes, seals, run identity
    ck.add("sweep sha256 matches PROTOCOL.md", v1.sha256_bytes(ctx["sweep_text"].encode()) == v1.SWEEP_SHA)
    for name in SEALS:
        s = ctx["seals"][name]
        bad = [f for f, h in s["files"].items() if v1.sha256_file(os.path.join(PKG, f)) != h]
        ck.add(f"seal intact: {name}", not bad and s["files"], f"changed: {bad}")
    s2, sd = ctx["seals"]["results/freeze-amendment-2.json"], ctx["seals"]["results/freeze-amendment-2-design.json"]
    ck.add("amendment 2 seal covers AMENDMENT-2.md and the three code files", set(s2["files"]) == A2_FILES, sorted(s2["files"]))
    ck.add("AMENDMENT-2.md hash equals the design seal (design unchanged since before any interval)",
           s2["files"].get("AMENDMENT-2.md") == sd["files"].get("AMENDMENT-2.md"))
    ck.add("design seal precedes the code seal, which precedes run-5",
           sd["sealed_at"] < s2["sealed_at"] < rec["started"], f"{sd['sealed_at']} < {s2['sealed_at']} < {rec['started']}")
    ck.add("run-meta: amendment 2, not a smoke run", meta.get("amendment") == 2 and meta.get("smoke") is False
           and prim.get("amendment") == 2)
    ck.add("run record: ran, exit 0, three seals checked, outputs listed",
           rec["ran"] is True and rec["exit_code"] == 0 and rec["seal_checked"] is True and rec["run"] == "run-5"
           and list(rec["seals"]) == list(SEALS[:3]))

    # cohort and strata
    rows = v1.parse_sweep(ctx["sweep_text"])
    units = v1.mutation_units(rows)
    names, pos = strata(units)
    upp = {p: len(ix) for p, ix in zip(names, pos)}
    ck.add("cohort: 37,247 rows, 37 projects, 3,219 mutations", (len(rows), len(names), len(units)) == (37247, 37, 3219)
           and (prim["n_projects"], prim["n_mutations"]) == (len(names), len(units)), f"{len(rows)}, {len(names)}, {len(units)}")
    ck.add("units per project equal ours for every project (the strata)", prim["units_per_project"] == upp,
           json.dumps({p: [prim["units_per_project"].get(p), upp[p]] for p in names if prim["units_per_project"].get(p) != upp[p]}))
    ck.add("units per project sum to the mutation count", sum(prim["units_per_project"].values()) == prim["n_mutations"])

    # primary endpoint point estimates
    v = v1.view(units, C)
    ix = unit_indices(units)
    vw = weighted_view(ix, np.ones(len(units)))
    ck.add("our bincount view equals the reference view on unit weights",
           np.array_equal(vw["found"], v["found"]) and np.array_equal(vw["cens"], v["cens"])
           and (vw["d_c"], vw["d_h"], vw["at_risk"]) == (v["d_c"], v["d_h"], v["at_risk"]))
    ep = v1.endpoint(v)
    pe = prim["endpoint"]
    endpoint_checks(ck, "primary", pe, ep)
    fit_checks(ck, "primary", pe["models"], v, ep)
    recomputed["endpoint_c100"] = {k: ep[k] for k in ("found_by_cutoff", "found_by_horizon", "observed_additions", "observed_share", "predicted_additions", "error_pp")}
    e = {m: pe["models"][m]["error_pp"] for m in MODELS}
    Dp = abs(e["goel_okumoto"]) - abs(e["sbg"])
    Dv = abs(ep["error_pp"]["goel_okumoto"]) - abs(ep["error_pp"]["sbg"])
    recomputed["primary_D"] = Dv
    ck.add("primary D identity in decision.json", v1.close(dec["primary"]["point"], Dp, TOL_IDENTITY))
    ck.add("primary D matches our refit within 0.02 pp", v1.close(Dp, Dv, 2 * TOL_POINT), f"report {Dp:.6f}, ours {Dv:.6f}")
    ck.add("primary D equals the run-3 point estimate (unchanged by construction)", v1.close(Dp, r3["primary"]["point"], TOL_IDENTITY),
           f"run-3 {r3['primary']['point']}")
    ck.add("decision.json errors_pp copy the endpoint", all(dec["errors_pp"][m] == e[m] for m in MODELS))

    # intervals and decisions
    boot = prim["bootstrap"]
    rci = reported_ci(boot)
    ck.add("bootstrap is the registered design: stratified, B = 10,000, seed 0",
           boot["design"] == "stratified by project" and boot["B"] == 10000 and boot["seed"] == 0
           and dec["primary"]["B"] == 10000 and dec["primary"]["seed"] == 0)
    ck.add("every interval ordered and on B finite replicates", all(x[0] <= x[1] and x[2] == boot["B"] for x in rci.values()))
    ck.add("intervals contain their point estimates", all(rci[m][0] <= e[m] <= rci[m][1] for m in MODELS)
           and rci["d_go"][0] <= Dp <= rci["d_go"][1] and rci["observed_share"][0] <= pe["observed_share"] <= rci["observed_share"][1])
    lo, hi = rci["d_go"][:2]
    ck.add("decision.json copies the primary interval", dec["primary"]["ci95"] == [lo, hi])
    dprim = decide(lo, hi, pe["observed_additions"])
    ck.add("primary decision follows the registered rule with the fixed-cohort label",
           dec["primary"]["decision"] == dprim and rec["primary_result"]["decision"] == dprim
           and dec["primary"]["met"] is (dprim == "supported (fixed cohort)") and rec["primary_result"]["target_met"] is dec["primary"]["met"]
           and dec["primary"]["observed_additions"] == pe["observed_additions"], dprim)
    slo, shi = rci["sbg"][:2]
    hw = (shi - slo) / 2
    acc = "accurate" if abs(e["sbg"]) <= 3 else ("under-predicts the late finds" if e["sbg"] > 3 else "over-predicts the late finds")
    cp = dec["co_primary"]
    ck.add("co-primary: accuracy, target, half-width and reliability follow the rule",
           cp["sbg_error_pp"] == e["sbg"] and cp["ci95"] == [slo, shi] and cp["accuracy"] == acc and cp["met"] is (abs(e["sbg"]) <= 3)
           and v1.close(cp["half_width"], hw, TOL_IDENTITY) and cp["reliable_for_action"] is (hw <= 6)
           and rec["co_primary"]["reliable_for_action"] is (hw <= 6) and rec["co_primary"]["accuracy"] == acc, f"{acc}, half-width {hw:.4f}")
    mlo, mhi = rci["d_mo"][:2]
    tie = mlo >= -2 and mhi <= 2
    mo = dec["musa_okumoto_vs_sbg"]
    ck.add("Musa-Okumoto vs sBG: point identity, tie rule and direction label",
           v1.close(mo["point"], abs(e["musa_okumoto"]) - abs(e["sbg"]), TOL_IDENTITY) and mo["ci95"] == [mlo, mhi]
           and mo["tie"] is tie and mo["decision"] == decide(mlo, mhi, pe["observed_additions"])
           and rec["musa_okumoto_vs_sbg"]["decision"] == mo["decision"], mo["decision"])
    ck.add("decision.json errors_ci95 copy the bootstrap", all(dec["errors_ci95"][m] == rci[m][:2] for m in MODELS))

    # seed stability
    ss = prim["seed_stability"]
    ds = dec["seed_stability"]
    keymap = {"sbg": "sbg", "D_goel_okumoto": "goel_okumoto", "D_musa_okumoto": "musa_okumoto"}

    def ends(seed_key, k):
        src = boot["ci95"] if seed_key == "0" else ss["by_seed"][seed_key]
        x = src["sbg"] if k == "sbg" else src["abs_err_minus_sbg"][keymap[k]]
        return x[0], x[1]

    seeds = [str(i) for i in range(10)]
    ck.add("seed stability: seeds 1 to 9 at B = 2,000, each on 2,000 finite replicates",
           ss["B"] == 2000 and sorted(ss["by_seed"], key=int) == seeds[1:]
           and all(x[2] == 2000 for s in seeds[1:] for x in [ss["by_seed"][s]["sbg"]] + list(ss["by_seed"][s]["abs_err_minus_sbg"].values())))
    spread = {}
    ok_copy = ok_num = ok_flag = True
    for k in keymap:
        dev0 = max(abs(ends(s, k)[i] - ends("0", k)[i]) for s in seeds[1:] for i in (0, 1))
        pw = max(abs(ends(s, k)[i] - ends(t, k)[i]) for s in seeds for t in seeds for i in (0, 1))
        spread[k] = {"max_deviation_from_seed0": dev0, "max_pairwise_seeds0to9": pw}
        ok_copy &= all(ds[k]["endpoints_by_seed"][s] == list(ends(s, k)) for s in seeds)
        ok_num &= v1.close(ds[k]["max_abs_dev_from_seed0"], dev0, TOL_IDENTITY) and v1.close(ds[k]["max_pairwise"], pw, TOL_IDENTITY) \
            and rec["seed_stability_pp"][k]["max_deviation_from_seed0"] == round(dev0, 2) \
            and rec["seed_stability_pp"][k]["max_pairwise_seeds0to9"] == round(pw, 2)
        ok_flag &= ds[k]["within_tolerance"] is (max(dev0, pw) <= TOL_SEED)
    recomputed["seed_spread_pp"] = spread
    ck.add("seed stability: decision.json endpoints by seed copy primary.json", ok_copy)
    ck.add("seed stability: largest deviation from seed 0 and largest pairwise spread recomputed", ok_num, json.dumps(spread))
    missed = any(max(x.values()) > TOL_SEED for x in spread.values())
    ck.add("seed stability: within_tolerance flags and missed-expectation list follow the 0.5-point rule",
           ok_flag and missed == bool(rec["missed_protocol_expectations"]))
    nf = dec["non_finite_replicates"]
    ck.add("non-finite replicate counts agree with B minus finite replicates",
           all(nf["seed0"][k] == boot["B"] - x[2] for k, x in [(m, rci[m]) for m in MODELS] + [("observed_share", rci["observed_share"])])
           and all(nf["by_seed"][s] == 2000 - ss["by_seed"][s]["sbg"][2] for s in seeds[1:]) and nf == rec["non_finite_replicates"])

    # the project-cluster interval reported beside
    pc = dec["project_cluster_interval_beside"]
    ck.add("project-cluster interval beside equals run-3 (interval, decision, sBG interval, B, seed)",
           pc["D_ci95"] == r3["primary"]["ci95"] and pc["D_decision"] == r3["primary"]["decision"] == "inconclusive"
           and pc["sbg_ci95"] == r3["co_primary"]["ci95"] and pc["B"] == r3["primary"]["B"] and pc["seed"] == r3["primary"]["seed"])
    ck.add("stratified interval is narrower than the project-cluster interval (as AMENDMENT-2.md expects)",
           (hi - lo) < (pc["D_ci95"][1] - pc["D_ci95"][0]), f"{hi - lo:.3f} vs {pc['D_ci95'][1] - pc['D_ci95'][0]:.3f}")
    rp = rec["project_cluster_interval_beside"]
    ck.add("run record rounds every reported number correctly",
           rec["primary_result"]["point"] == round(Dp, 2) and rec["primary_result"]["ci95"] == [round(lo, 2), round(hi, 2)]
           and rec["co_primary"]["sbg_error_pp"] == round(e["sbg"], 2) and rec["co_primary"]["ci95"] == [round(slo, 2), round(shi, 2)]
           and rec["co_primary"]["half_width"] == round(hw, 2) and rec["musa_okumoto_vs_sbg"]["point"] == round(mo["point"], 2)
           and rec["musa_okumoto_vs_sbg"]["ci95"] == [round(mlo, 2), round(mhi, 2)]
           and rp["D_ci95"] == [round(x, 2) for x in pc["D_ci95"]] and rp["sbg_ci95"] == [round(x, 2) for x in pc["sbg_ci95"]]
           and rec["pair_level"]["D_goel_okumoto"] == round(sec["pair_level"]["D_goel_okumoto"], 2)
           and rec["pair_level"]["D_ci95"] == [round(x, 2) for x in sec["pair_level"]["D_ci95"]])

    # pair-level secondary
    pairs = v1.pair_units(rows)
    pv = v1.view(pairs, C)
    ep2 = v1.endpoint(pv)
    sp = sec["pair_level"]
    pe2 = sp["endpoint"]
    ck.add("pair level: 37,247 units", sp["n_units"] == len(pairs) == 37247)
    endpoint_checks(ck, "pair level", pe2, ep2)
    fit_checks(ck, "pair level", pe2["models"], pv, ep2)
    e2 = {m: pe2["models"][m]["error_pp"] for m in MODELS}
    D2 = abs(e2["goel_okumoto"]) - abs(e2["sbg"])
    pci = reported_ci(sp["bootstrap"])
    ck.add("pair level: D identity, interval copy, ordering and decision",
           v1.close(sp["D_goel_okumoto"], D2, TOL_IDENTITY) and sp["D_ci95"] == pci["d_go"][:2]
           and all(x[0] <= x[1] and x[2] == sp["bootstrap"]["B"] for x in pci.values())
           and sp["bootstrap"]["design"] == "stratified by project"
           and sp["decision"] == decide(pci["d_go"][0], pci["d_go"][1], pe2["observed_additions"])
           and rec["pair_level"]["decision"] == sp["decision"], sp["decision"])
    recomputed["pair_level"] = {"error_pp": ep2["error_pp"], "D": abs(ep2["error_pp"]["goel_okumoto"]) - abs(ep2["error_pp"]["sbg"])}

    if heavy:
        t0 = time.time()
        start = [math.log(ep["fits"]["sbg"]["a"]), math.log(ep["fits"]["sbg"]["b"])]
        bci, info = stratified_bootstrap(units, B, seed, start)
        info["seconds"] = round(time.time() - t0, 1)
        recomputed["stratified_bootstrap"] = {"B": B, "seed": seed, **info, "ci95": bci}
        diffs = {k: [round(rci[k][0] - bci[k][0], 4), round(rci[k][1] - bci[k][1], 4)] for k in CI_KEYS}
        tol = {k: (TOL_BOOT / 100 if k == "observed_share" else TOL_BOOT) for k in CI_KEYS}
        ck.add(f"our stratified bootstrap keeps all {len(names)} projects with their unit counts in every replicate", info["strata_kept"])
        ck.add(f"reported B = 10,000 intervals within {TOL_BOOT} pp of ours (B = {B:,}, seed {seed}, different draw scheme)",
               all(abs(x) <= tol[k] for k, d in diffs.items() for x in d), json.dumps(diffs))
        ours_hw = (bci["sbg"][1] - bci["sbg"][0]) / 2
        ck.add("decisions unchanged under our bootstrap (primary, reliability, Musa-Okumoto direction)",
               decide(bci["d_go"][0], bci["d_go"][1], ep["observed_additions"]) == dprim and (ours_hw <= 6) == (hw <= 6)
               and decide(bci["d_mo"][0], bci["d_mo"][1], ep["observed_additions"]) == mo["decision"],
               f"D [{bci['d_go'][0]:.3f}, {bci['d_go'][1]:.3f}], sBG half-width {ours_hw:.3f}, MO-sBG [{bci['d_mo'][0]:.3f}, {bci['d_mo'][1]:.3f}]")
        t0 = time.time()
        start2 = [math.log(ep2["fits"]["sbg"]["a"]), math.log(ep2["fits"]["sbg"]["b"])]
        bci2, info2 = stratified_bootstrap(pairs, B_pair, seed + 1, start2)
        info2["seconds"] = round(time.time() - t0, 1)
        recomputed["pair_stratified_bootstrap"] = {"B": B_pair, "seed": seed + 1, **info2, "ci95": bci2}
        diffs2 = {k: [round(pci[k][0] - bci2[k][0], 4), round(pci[k][1] - bci2[k][1], 4)] for k in CI_KEYS}
        ck.add(f"pair level: reported B = 1,000 intervals within {TOL_BOOT} pp of ours (B = {B_pair:,}) and same decision",
               info2["strata_kept"] and all(abs(x) <= tol[k] for k, d in diffs2.items() for x in d)
               and decide(bci2["d_go"][0], bci2["d_go"][1], ep2["observed_additions"]) == sp["decision"], json.dumps(diffs2))
    return ck, recomputed


# ----------------------------------------------------------------------------- corruptions

def corrupt_contexts(ctx):
    lines = ctx["sweep_text"].splitlines(keepends=True)
    header = lines[0]
    fields = next(csv.reader(io.StringIO(header)))
    ix = {f: i for i, f in enumerate(fields)}
    parsed = list(csv.reader(io.StringIO("".join(lines[1:]))))

    def to_text(rs):
        buf = io.StringIO()
        csv.writer(buf, lineterminator="\n").writerows(rs)
        return header + buf.getvalue()

    kills = {}
    for i, r in enumerate(parsed):
        if r[ix["status"]] == "Killed" and r[ix["foundidx"]] != "None":
            kills.setdefault((r[ix["filename"]], r[ix["mutation"]]), []).append(i)
    target = sorted(i[0] for i in kills.values() if len(i) == 1 and int(parsed[i[0]][ix["foundidx"]]) < 50)[0]
    out = []

    def outputs(name, fn):
        c = copy.deepcopy(ctx)
        fn(c["outputs"])
        out.append((name, c))

    def sweep(name, rs):
        c = copy.deepcopy(ctx)
        c["sweep_text"] = to_text(rs)
        out.append((name, c))

    def swap_ends(o):
        x = o["primary.json"]["bootstrap"]["ci95"]["abs_err_minus_sbg"]["goel_okumoto"]
        x[0], x[1] = x[1], x[0]
    outputs("reorder: swap the two endpoints of the primary interval in primary.json", swap_ends)

    def swap_seeds(o):
        e = o["decision.json"]["seed_stability"]["D_goel_okumoto"]["endpoints_by_seed"]
        e["1"], e["2"] = e["2"], e["1"]
    outputs("reorder: swap seeds 1 and 2 in decision.json seed-stability endpoints", swap_seeds)
    sweep("reorder: reverse the row order of the released sweep CSV", list(reversed(parsed)))

    def bump(o):
        o["primary.json"]["endpoint"]["models"]["sbg"]["error_pp"] += 0.05
    outputs("score change: sBG error +0.05 points in primary.json", bump)

    def low(o):
        o["primary.json"]["bootstrap"]["ci95"]["abs_err_minus_sbg"]["goel_okumoto"][0] = -0.1
        o["decision.json"]["primary"]["ci95"][0] = -0.1
    outputs("score change: primary interval lower end set to -0.1 in both files", low)

    def seedspread(o):
        o["decision.json"]["seed_stability"]["sbg"]["max_pairwise"] -= 0.05
    outputs("score change: sBG pairwise seed spread -0.05 in decision.json", seedspread)
    rs = copy.deepcopy(parsed)
    rs[target][ix["foundidx"]] = "150"
    sweep("score change: one foundidx in the sweep set to 150", rs)

    def drop_proj(o):
        o["primary.json"]["units_per_project"].pop("hpack")
    outputs("membership change: drop hpack from the strata in primary.json", drop_proj)

    def move_unit(o):
        u = o["primary.json"]["units_per_project"]
        u["hpack"] -= 1
        u["hyperlink"] += 1
    outputs("membership change: move one unit from hpack to hyperlink in the strata", move_unit)
    sweep("membership change: delete every hpack row from the sweep", [r for r in parsed if r[ix["filename"]] != "hpack"])
    rs = copy.deepcopy(parsed)
    rs[target][ix["status"]] = "Survived"
    sweep("label flip: one Killed row relabelled Survived", rs)

    def drop_label(o):
        o["decision.json"]["primary"]["decision"] = "supported"
    outputs("label flip: primary decision loses the fixed-cohort label", drop_label)

    def mo_tie(o):
        o["decision.json"]["musa_okumoto_vs_sbg"]["decision"] = "tie (fixed cohort)"
        o["decision.json"]["musa_okumoto_vs_sbg"]["tie"] = True
    outputs("label flip: Musa-Okumoto vs sBG reversed -> tie", mo_tie)

    def beside(o):
        o["decision.json"]["project_cluster_interval_beside"]["D_decision"] = "supported"
    outputs("label flip: project-cluster interval beside relabelled supported", beside)

    def pair_flip(o):
        o["secondary.json"]["pair_level"]["decision"] = "inconclusive (fixed cohort)"
    outputs("label flip: pair-level decision supported -> inconclusive", pair_flip)

    def smoke(o):
        o["run-meta.json"]["smoke"] = True
    outputs("label flip: run-meta smoke false -> true", smoke)

    c = copy.deepcopy(ctx)
    c["seals"]["results/freeze-amendment-2.json"]["files"]["AMENDMENT-2.md"] = "0" * 64
    out.append(("seal: AMENDMENT-2.md hash changed in the amendment 2 seal", c))
    return out


# ----------------------------------------------------------------------------- main

def load_ctx():
    outs = {}
    for n in ("primary.json", "secondary.json", "decision.json", "run-meta.json"):
        with open(os.path.join(RUN, n)) as f:
            outs[n] = json.load(f)
    for n, p in (("amendment-2-run.json", RECORD), ("run-3-decision.json", RUN3_DECISION)):
        with open(p) as f:
            outs[n] = json.load(f)
    seals = {}
    for s in SEALS:
        with open(os.path.join(PKG, s)) as f:
            seals[s] = json.load(f)
    with open(v1.SWEEP, encoding="utf-8") as f:
        sweep_text = f.read()
    return {"outputs": outs, "seals": seals, "sweep_text": sweep_text}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--B", type=int, default=10000)
    ap.add_argument("--B-pair", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=20261210)
    a = ap.parse_args()
    t0 = time.time()
    ctx = load_ctx()
    ck, recomputed = run_checks(ctx, heavy=True, B=a.B, B_pair=a.B_pair, seed=a.seed)
    print(f"main checks: {sum(i['ok'] for i in ck.items)} of {len(ck.items)} ok ({time.time() - t0:.0f} s)", flush=True)
    clean, _ = run_checks(ctx, heavy=False)
    clean_fail = {i["name"] for i in clean.items if not i["ok"]}
    corr = []
    for name, c in corrupt_contexts(ctx):
        cck, _ = run_checks(c, heavy=False)
        failed = [i["name"] for i in cck.items if not i["ok"] and i["name"] not in clean_fail]
        corr.append({"name": name, "rejected": bool(failed), "newly_failed_checks": failed})
        print(f"corruption '{name}': rejected={bool(failed)} ({len(failed)} checks failed)", flush=True)
    files = [f"results/run-5/{n}" for n in ("primary.json", "secondary.json", "decision.json", "run-meta.json")]
    files += ["results/amendment-2-run.json", "results/run-3-decision.json", "AMENDMENT-2.md", "PROTOCOL.md",
              "validate/validate_amendment1.py", *SEALS]
    inputs = {f: v1.sha256_file(os.path.join(PKG, f)) for f in files}
    inputs[os.path.relpath(v1.SWEEP, PKG)] = v1.sha256_file(v1.SWEEP)
    rec = {"validator": "validate/validate_amendment2.py", "amendment": "AMENDMENT-2.md", "run": "run-5", "inputs": inputs,
           "independence": "written by an agent that did not write the amendment 2 code; no import from src/ or scripts/; "
                           "likelihoods and optimisers from validate/validate_amendment1.py (earlier independent validator); "
                           "own stratified bootstrap (multinomial within project, weighted bincount view, seed "
                           f"{a.seed}, 4 workers)",
           "tolerances": {"identity": TOL_IDENTITY, "nll_at_reported_params": TOL_NLL, "optimum_gain": TOL_GAIN,
                          "point_error_pp": TOL_POINT, "bootstrap_endpoint_pp": TOL_BOOT,
                          "observed_share_endpoint": TOL_BOOT / 100, "seed_stability_expectation_pp": TOL_SEED, "counts": "exact"},
           "passed": ck.passed and all(c["rejected"] for c in corr),
           "checks": ck.items, "corruption_tests": corr, "recomputed": recomputed,
           "corruption_scope": "corruption runs repeat every check except our two bootstraps; a corruption counts as rejected only if a check that passed on the clean data fails on the corrupted copy",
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
