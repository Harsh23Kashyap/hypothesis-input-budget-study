"""Amendment 1 runner (AMENDMENT-1.md): the sealed study with two changes and nothing else.

1. Goel-Okumoto is fit with a profiled out (src/pbt_budget_a1.py), so it cannot stop at a = n.
2. Leave-one-test-out keys tests by the full pytest id, so same-named functions in different files stay apart.

Usage: python scripts/run_amendment1.py --package <pkg> --run <run-name> --sweep <csv> --detections <csv>
Refuses to start unless both seals (results/freeze.json and results/freeze-amendment-1.json) are intact,
and refuses to write into an existing run directory.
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
import pbt_budget_a1 as a1  # noqa: E402

pb = a1.install()
SEALS = ("results/freeze.json", "results/freeze-amendment-1.json")

PAPER_SHARES = {1: 55, 20: 76, 100: 86, 350: 96}
PAPER_TABLE5 = {"typecheck": 2.519, "const_eq": 1.085, "gen_val_bounds": 0.620, "gen_val_neq": 0.519, "const_neq": 0.511,
                "const_bounds": 0.391, "inclusion": 0.387, "commutative": 0.372, "roundtrip": 0.283,
                "partial_roundtrip": 0.262, "const_inclusion": 0.127, "exception": 0.083}
PRIMARY_B, PRIMARY_SEED = 2000, 0
EXTRA_SEEDS, EXTRA_B = [1, 2, 3, 4], 1000
SECONDARY_B = 1000
CUTOFFS = [20, 50, 100, 200]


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
    if "sbg" in models:
        s["abs_err_minus_sbg"] = {m: pb.percentile_ci([abs(d[m]) - abs(d["sbg"]) for d in draws]) for m in models if m != "sbg"}
    return s


def strip(ep):
    return {**{k: v for k, v in ep.items() if k != "models"},
            "models": {m: {k: v for k, v in r.items()} for m, r in ep["models"].items()}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--package", required=True)
    ap.add_argument("--run", required=True)
    ap.add_argument("--sweep", required=True)
    ap.add_argument("--detections", required=True)
    ap.add_argument("--smoke", action="store_true", help="tiny bootstrap sizes, for testing the code path on synthetic data only")
    a = ap.parse_args()
    global PRIMARY_B, EXTRA_B, SECONDARY_B
    if a.smoke:
        PRIMARY_B = EXTRA_B = SECONDARY_B = 3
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
    det = pd.read_csv(a.detections, keep_default_na=False, dtype=str)
    log("loaded", rows=len(df), projects=int(df["filename"].nunique()))

    counts = pb.fig24_counts(df)
    shares = pb.fig24_shares(counts)
    t5 = pb.table5_times(df, det)
    checks = {f"share_at_{k}": {"ours_pct": 100 * shares[k], "paper_pct": v, "pass": round(100 * shares[k]) == v}
              for k, v in PAPER_SHARES.items()}
    checks["plateau_500"] = {"ours": counts[500], "range": [332, 342], "pass": 332 <= counts[500] <= 342}
    checks["table5"] = {c: {"ours": t5[c], "paper": v, "pass": abs(t5[c] - v) < 0.0005} for c, v in PAPER_TABLE5.items()}
    within = all(v["pass"] for k, v in checks.items() if k != "table5") and all(v["pass"] for v in checks["table5"].values())
    write("baseline.json", {"fig24_counts": counts, "fig24_shares": shares, "table5": t5, "checks": checks,
                            "within_tolerance": within})
    log("baseline", within_tolerance=within)

    units = pb.mutation_table(df)
    projects = sorted(units["filename"].unique())
    dev = pb.dev_projects(projects)
    models = pb.MODELS
    primary = pb.endpoint(units)
    draws = pb.cluster_bootstrap(units, err_stat(models), b=PRIMARY_B, seed=PRIMARY_SEED)
    seed_runs = {}
    for s in EXTRA_SEEDS:
        seed_runs[s] = summarize(pb.cluster_bootstrap(units, err_stat(models), b=EXTRA_B, seed=s), models)
        log("seed", seed=s)
    write("primary.json", {"cutoff": 100, "horizon": 500, "n_projects": len(projects), "n_mutations": len(units),
                           "endpoint": strip(primary),
                           "bootstrap": {"B": PRIMARY_B, "seed": PRIMARY_SEED, "ci95": summarize(draws, models)},
                           "seed_stability": {"B": EXTRA_B, "by_seed": seed_runs}})
    log("primary", error_pp={m: primary["models"][m]["error_pp"] for m in models})

    held = units[~units["filename"].isin(dev)]
    held_ep = pb.endpoint(held)
    held_ci = summarize(pb.cluster_bootstrap(held, err_stat(models), b=SECONDARY_B, seed=PRIMARY_SEED), models)
    log("heldout")

    cut = {}
    for c in CUTOFFS:
        e = pb.endpoint(units, cutoff=c)
        ci = summarize(pb.cluster_bootstrap(units, lambda u, c=c: {**{m: pb.endpoint(u, cutoff=c, models=models)["models"][m]["error_pp"] for m in models},
                                                                     "observed_share": pb.endpoint(u, cutoff=c, models=["none"])["observed_share"]},
                                            b=SECONDARY_B, seed=PRIMARY_SEED), models)
        cut[c] = {"endpoint": strip(e), "ci95": ci}
        log("cutoff", cutoff=c)

    lopo = {p: pb.endpoint(units[units["filename"] != p], models=["sbg"])["models"]["sbg"]["error_pp"] for p in projects}
    log("lopo")
    finders = df[(df["status"] == "Killed") & df["found"]].groupby(["filename", "test"]).size()
    loto = {}
    for (p, t), n in finders.items():
        u = pb.mutation_table(df[~((df["filename"] == p) & (df["test"] == t))])
        loto[a1.loto_key(p, t)] = {"rows_found": int(n), "sbg_error_pp": pb.endpoint(u, models=["sbg"])["models"]["sbg"]["error_pp"]}
    log("loto", tests=len(loto))

    pairs = pb.pair_table(df)
    pair_ep = pb.endpoint(pairs)
    log("pairs")

    # Ablation of the mechanism: fit sBG from input 1 (no deterministic first phase split).
    t_found, surv, at_risk = pb.censored_view(units, 100)
    fit1 = pb.fit_sbg(t_found + 1, surv + 1)
    s_c, s_h = pb.sbg_survival(fit1["a"], fit1["b"], 100), pb.sbg_survival(fit1["a"], fit1["b"], 500)
    add1 = at_risk * (1 - s_h / s_c)
    d_c = primary["found_by_cutoff"]
    ablation = {"fit": fit1, "predicted_additions": float(add1),
                "error_pp": 100 * (d_c / (d_c + add1) - primary["observed_share"])}

    per_project = []
    for p in projects:
        u = units[units["filename"] == p]
        if (u["K"] <= 100).sum() == 0:
            continue
        e = pb.endpoint(u, models=["sbg"])
        per_project.append({"project": p, "found_by_100": e["found_by_cutoff"], "observed_additions": e["observed_additions"],
                            "predicted_additions": e["models"]["sbg"]["predicted_additions"]})
    pp = pd.DataFrame(per_project)
    rule = {"rule": "raise the budget when the project's predicted additions are at least 0.5 mutations",
            "n_projects": len(pp),
            "flagged": int((pp["predicted_additions"] >= 0.5).sum()),
            "with_late_find": int((pp["observed_additions"] >= 1).sum()),
            "agree": int(((pp["predicted_additions"] >= 0.5) == (pp["observed_additions"] >= 1)).sum())}

    write("secondary.json", {"heldout": {"projects": sorted(held["filename"].unique()), "endpoint": strip(held_ep), "ci95": held_ci},
                             "cutoffs": cut, "lopo_sbg_error_pp": {"by_project": lopo, "min": min(lopo.values()), "max": max(lopo.values())},
                             "loto_sbg_error_pp": {"by_test": loto, "min": min(v["sbg_error_pp"] for v in loto.values()),
                                                   "max": max(v["sbg_error_pp"] for v in loto.values())},
                             "pair_level": strip(pair_ep), "ablation_no_first_input_split": ablation,
                             "per_project": per_project, "decision_rule": rule})
    write("run-meta.json", {"amendment": 1, "smoke": a.smoke, "seconds": round(time.time() - t0, 1), "python": sys.version.split()[0],
                            "numpy": np.__version__, "pandas": pd.__version__})
    log("done", seconds=round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
