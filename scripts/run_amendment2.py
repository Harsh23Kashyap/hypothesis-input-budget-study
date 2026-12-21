"""Amendment 2 runner (AMENDMENT-2.md): the fixed-cohort interval for the primary comparison, nothing else.

Same D = |error(Goel-Okumoto)| - |error(sBG)| at c = 100, H = 500 as run-3, with the AMENDMENT-1 fits, but the
interval comes from a bootstrap stratified by project (src/pbt_budget_a2.py): B = 10,000 at seed 0, seeds 1 to 9
at B = 2,000 each, and the pair-level endpoint ((project, mutation, test) units within project) at B = 1,000.

Usage: python scripts/run_amendment2.py --package <pkg> --run <run-name> --sweep <csv>
Refuses to start unless the three seals (results/freeze.json, results/freeze-amendment-1.json,
results/freeze-amendment-2.json) are intact, and refuses to write into an existing run directory.
"""
import argparse
import json
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
import pbt_budget_a2 as a2  # noqa: E402

pb = a2.install()
SEALS = ("results/freeze.json", "results/freeze-amendment-1.json", "results/freeze-amendment-2.json")
PROJECT_CLUSTER_DECISION = "results/run-3-decision.json"

PRIMARY_B, PRIMARY_SEED = 10000, 0
EXTRA_SEEDS, EXTRA_B = list(range(1, 10)), 2000
SECONDARY_B = 1000
TIE_MARGIN, ACC_TARGET, RELIABLE_HALF_WIDTH, MIN_LATE, SEED_TOL = 2.0, 3.0, 6.0, 20, 0.5
LABEL = "(fixed cohort)"


def check_seal(pkg):
    toolkit = os.path.abspath(os.path.join(HERE, "..", "..", "..", "toolkit"))
    sys.path.insert(0, toolkit)
    from prt import integrity
    for seal in SEALS:
        if not os.path.exists(os.path.join(pkg, seal)):
            sys.exit(f"refusing to run: no seal at {seal}")
        changed = integrity.check_seal(pkg, seal)
        if changed:
            sys.exit(f"refusing to run: {seal} broken: " + "; ".join(changed))


def err_stat(models):
    def stat(u):
        e = pb.endpoint(u, models=models)
        out = {m: e["models"][m]["error_pp"] for m in models}
        out["observed_share"] = e["observed_share"]
        return out
    return stat


def summarize(draws, models):
    s = {m: pb.percentile_ci([d[m] for d in draws]) for m in models}
    s["observed_share"] = pb.percentile_ci([d["observed_share"] for d in draws])
    s["abs_err_minus_sbg"] = {m: pb.percentile_ci([abs(d[m]) - abs(d["sbg"]) for d in draws]) for m in models if m != "sbg"}
    return s


def strip(ep):
    return {**{k: v for k, v in ep.items() if k != "models"},
            "models": {m: {k: v for k, v in r.items()} for m, r in ep["models"].items()}}


def comparison(ci, observed_additions):
    lo, hi = ci[0], ci[1]
    if observed_additions < MIN_LATE:
        return f"inconclusive {LABEL} (too few late finds)"
    if lo > 0:
        return f"supported {LABEL}"
    if hi < 0:
        return f"reversed {LABEL}"
    if -TIE_MARGIN <= lo and hi <= TIE_MARGIN:
        return f"tie {LABEL}"
    return f"inconclusive {LABEL}"


def accuracy(err):
    if abs(err) <= ACC_TARGET:
        return "accurate"
    return "under-predicts the late finds" if err > ACC_TARGET else "over-predicts the late finds"


def pick(ci, key):
    return ci["sbg"][:2] if key == "sbg" else ci["abs_err_minus_sbg"][key][:2]


def decide(ep, ci, by_seed, b, n_draws_by_seed, project_cluster):
    err = {m: r["error_pp"] for m, r in ep["models"].items()}
    a_obs = ep["observed_additions"]
    d_ci, sbg_ci, mo_ci = pick(ci, "goel_okumoto"), pick(ci, "sbg"), pick(ci, "musa_okumoto")
    half = (sbg_ci[1] - sbg_ci[0]) / 2
    seeds = {"0": ci, **{str(s): v for s, v in by_seed.items()}}
    stability = {}
    for name, key in (("sbg", "sbg"), ("D_goel_okumoto", "goel_okumoto"), ("D_musa_okumoto", "musa_okumoto")):
        ends = {s: pick(v, key) for s, v in seeds.items()}
        vs0 = max(abs(ends[s][i] - ends["0"][i]) for s in ends if s != "0" for i in (0, 1))
        pairwise = max(abs(ends[s][i] - ends[t][i]) for s in ends for t in ends for i in (0, 1))
        stability[name] = {"endpoints_by_seed": ends, "max_abs_dev_from_seed0": vs0, "max_pairwise": pairwise,
                           "within_tolerance": vs0 <= SEED_TOL and pairwise <= SEED_TOL}
    non_finite = {"seed0": {k: b - (v[2] if not isinstance(v, dict) else min(x[2] for x in v.values())) for k, v in ci.items()},
                  "by_seed": n_draws_by_seed}
    return {
        "label": "fixed cohort: the 37 projects of the released sweep held fixed; mutation-level sampling noise only",
        "primary": {"endpoint": "|error(goel_okumoto)| - |error(sbg)| at c = 100, H = 500, percentage points",
                    "point": abs(err["goel_okumoto"]) - abs(err["sbg"]), "ci95": d_ci, "B": b, "seed": PRIMARY_SEED,
                    "bootstrap": "stratified by project (units resampled within each project, every project kept)",
                    "observed_additions": a_obs, "found_by_100": ep["found_by_cutoff"], "found_by_500": ep["found_by_horizon"],
                    "target": "D > 0 with the 95% interval above 0", "met": d_ci[0] > 0, "decision": comparison(d_ci, a_obs)},
        "co_primary": {"sbg_error_pp": err["sbg"], "ci95": sbg_ci, "half_width": half, "target": f"|error| <= {ACC_TARGET}",
                       "met": abs(err["sbg"]) <= ACC_TARGET, "accuracy": accuracy(err["sbg"]),
                       "reliable_for_action": half <= RELIABLE_HALF_WIDTH},
        "musa_okumoto_vs_sbg": {"point": abs(err["musa_okumoto"]) - abs(err["sbg"]), "ci95": mo_ci,
                                "tie": -TIE_MARGIN <= mo_ci[0] and mo_ci[1] <= TIE_MARGIN, "decision": comparison(mo_ci, a_obs)},
        "errors_pp": err, "errors_ci95": {m: ci[m][:2] for m in err},
        "seed_stability": {"B_seed0": b, "B_other_seeds": EXTRA_B, "tolerance": SEED_TOL, **stability},
        "non_finite_replicates": non_finite,
        "project_cluster_interval_beside": project_cluster,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--package", required=True)
    ap.add_argument("--run", required=True)
    ap.add_argument("--sweep", required=True)
    ap.add_argument("--smoke", action="store_true", help="tiny bootstrap sizes, for testing the code path on synthetic data only")
    a = ap.parse_args()
    global PRIMARY_B, EXTRA_B, SECONDARY_B
    if a.smoke:
        PRIMARY_B, EXTRA_B, SECONDARY_B = 5, 3, 3
    pkg = os.path.abspath(a.package)
    check_seal(pkg)
    out_dir = os.path.join(pkg, "results", a.run)
    if os.path.exists(out_dir):
        sys.exit(f"refusing to overwrite: {out_dir} exists")
    os.makedirs(out_dir)
    progress = os.path.join(out_dir, "progress.jsonl")

    def log(step, **kw):
        with open(progress, "a") as f:
            f.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "step": step, **kw}, default=float) + "\n")

    def write(name, obj):
        with open(os.path.join(out_dir, name), "x") as f:
            json.dump(obj, f, indent=1, default=float)
            f.write("\n")

    t0 = time.time()
    df = pb.load_sweep(a.sweep)
    units = pb.mutation_table(df)
    sizes = {k: int(v) for k, v in units.groupby("filename").size().items()}
    log("loaded", rows=len(df), projects=len(sizes), mutations=len(units))

    models = pb.MODELS
    stat = err_stat(models)
    primary = pb.endpoint(units)
    draws = a2.stratified_bootstrap(units, stat, b=PRIMARY_B, seed=PRIMARY_SEED,
                                    progress=lambda i: log("primary_draws", seed=PRIMARY_SEED, done=i))
    ci = summarize(draws, models)
    log("primary", seed=PRIMARY_SEED, B=PRIMARY_B)
    by_seed, finite_by_seed = {}, {}
    for s in EXTRA_SEEDS:
        d = a2.stratified_bootstrap(units, stat, b=EXTRA_B, seed=s)
        by_seed[s] = summarize(d, models)
        finite_by_seed[s] = EXTRA_B - min(by_seed[s]["sbg"][2], *(v[2] for v in by_seed[s]["abs_err_minus_sbg"].values()))
        log("seed", seed=s, B=EXTRA_B)
    write("primary.json", {"amendment": 2, "cutoff": 100, "horizon": 500, "n_projects": len(sizes), "n_mutations": len(units),
                           "units_per_project": sizes, "endpoint": strip(primary),
                           "bootstrap": {"design": "stratified by project", "B": PRIMARY_B, "seed": PRIMARY_SEED, "ci95": ci},
                           "seed_stability": {"B": EXTRA_B, "by_seed": by_seed}})

    pairs = pb.pair_table(df)
    pair_ep = pb.endpoint(pairs)
    pair_ci = summarize(a2.stratified_bootstrap(pairs, stat, b=SECONDARY_B, seed=PRIMARY_SEED), models)
    log("pairs", B=SECONDARY_B)
    pair_d = pick(pair_ci, "goel_okumoto")
    write("secondary.json", {"pair_level": {"n_units": len(pairs), "endpoint": strip(pair_ep),
                                            "bootstrap": {"design": "stratified by project", "B": SECONDARY_B, "seed": PRIMARY_SEED,
                                                          "ci95": pair_ci},
                                            "D_goel_okumoto": abs(pair_ep["models"]["goel_okumoto"]["error_pp"]) - abs(pair_ep["models"]["sbg"]["error_pp"]),
                                            "D_ci95": pair_d, "decision": comparison(pair_d, pair_ep["observed_additions"])}})

    pc_path = os.path.join(pkg, PROJECT_CLUSTER_DECISION)
    project_cluster = None
    if os.path.exists(pc_path):
        with open(pc_path) as f:
            r3 = json.load(f)
        project_cluster = {"source": PROJECT_CLUSTER_DECISION, "D_ci95": r3["primary"]["ci95"], "D_decision": r3["primary"]["decision"],
                           "sbg_ci95": r3["co_primary"]["ci95"], "B": r3["primary"]["B"], "seed": r3["primary"]["seed"]}
    write("decision.json", decide(primary, ci, by_seed, PRIMARY_B, finite_by_seed, project_cluster))
    write("run-meta.json", {"amendment": 2, "smoke": a.smoke, "seconds": round(time.time() - t0, 1), "python": sys.version.split()[0],
                            "numpy": np.__version__, "pandas": pd.__version__})
    log("done", seconds=round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
