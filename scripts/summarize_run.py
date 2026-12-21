"""Apply PROTOCOL.md's decision rules to one finished run directory; writes results/<run>-decision.json.

Usage: python scripts/summarize_run.py <run-name>
Reads only the run's JSON outputs. Refuses to overwrite an existing decision file.
"""
import json
import os
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
TIE_MARGIN, ACC_TARGET, RELIABLE_HALF_WIDTH, MIN_LATE, MIN_LATE_HELDOUT, SEED_TOL = 2.0, 3.0, 6.0, 20, 10, 0.5


def comparison(ci, observed_additions, floor):
    lo, hi = ci[0], ci[1]
    if observed_additions < floor:
        return "inconclusive (too few late finds)"
    if lo > 0:
        return "supported"
    if hi < 0:
        return "reversed"
    if -TIE_MARGIN <= lo and hi <= TIE_MARGIN:
        return "tie"
    return "inconclusive"


def accuracy(err):
    if abs(err) <= ACC_TARGET:
        return "accurate"
    return "under-predicts the late finds" if err > ACC_TARGET else "over-predicts the late finds"


def main(run):
    rd = os.path.join(PKG, "results", run)
    base = json.load(open(os.path.join(rd, "baseline.json")))
    pri = json.load(open(os.path.join(rd, "primary.json")))
    sec = json.load(open(os.path.join(rd, "secondary.json")))
    ep, ci = pri["endpoint"], pri["bootstrap"]["ci95"]
    a_obs = ep["observed_additions"]
    err = {m: r["error_pp"] for m, r in ep["models"].items()}
    d_point = abs(err["goel_okumoto"]) - abs(err["sbg"])
    d_ci = ci["abs_err_minus_sbg"]["goel_okumoto"]
    sbg_ci = ci["sbg"]
    half = (sbg_ci[1] - sbg_ci[0]) / 2
    mo_ci = ci["abs_err_minus_sbg"]["musa_okumoto"]

    seed_dev = {}
    for name, path in [("sbg", ("sbg",)), ("D_goel_okumoto", ("abs_err_minus_sbg", "goel_okumoto")),
                       ("D_musa_okumoto", ("abs_err_minus_sbg", "musa_okumoto"))]:
        ref = ci
        for k in path:
            ref = ref[k]
        devs = []
        for s, v in pri["seed_stability"]["by_seed"].items():
            x = v
            for k in path:
                x = x[k]
            devs.append({"seed": int(s), "lo": x[0], "hi": x[1], "max_abs_dev": max(abs(x[0] - ref[0]), abs(x[1] - ref[1]))})
        seed_dev[name] = {"seed0": ref[:2], "by_seed": devs, "max_abs_dev": max(d["max_abs_dev"] for d in devs),
                          "within_tolerance": all(d["max_abs_dev"] <= SEED_TOL for d in devs)}

    def n_excluded(c):
        out = {}
        for k, v in c.items():
            if isinstance(v, dict):
                out.update({f"{k}.{kk}": vv for kk, vv in n_excluded(v).items()})
            else:
                out[k] = v[2]
        return out

    held = sec["heldout"]
    h_ep, h_ci = held["endpoint"], held["ci95"]
    pp = sec["per_project"]
    tp = sum(1 for r in pp if r["predicted_additions"] >= 0.5 and r["observed_additions"] >= 1)
    fp = sum(1 for r in pp if r["predicted_additions"] >= 0.5 and r["observed_additions"] == 0)
    fn = sum(1 for r in pp if r["predicted_additions"] < 0.5 and r["observed_additions"] >= 1)
    tn = len(pp) - tp - fp - fn
    late_projects = {r["project"]: {"observed": r["observed_additions"], "predicted": r["predicted_additions"]}
                     for r in pp if r["observed_additions"] >= 1}

    out = {
        "run": run,
        "baseline_within_tolerance": base["within_tolerance"],
        "fig24_counts": {k: base["fig24_counts"][k] for k in ("1", "20", "100", "350", "500")},
        "primary": {
            "endpoint": "|error(goel_okumoto)| - |error(sbg)| at c = 100, H = 500, percentage points",
            "point": d_point, "ci95": d_ci[:2], "B": pri["bootstrap"]["B"], "seed": pri["bootstrap"]["seed"],
            "observed_additions": a_obs, "found_by_100": ep["found_by_cutoff"], "found_by_500": ep["found_by_horizon"],
            "target": "D > 0 with the 95% interval above 0", "met": d_ci[0] > 0,
            "decision": comparison(d_ci, a_obs, MIN_LATE)},
        "co_primary": {
            "sbg_error_pp": err["sbg"], "ci95": sbg_ci[:2], "half_width": half,
            "target": f"|error| <= {ACC_TARGET}", "met": abs(err["sbg"]) <= ACC_TARGET,
            "accuracy": accuracy(err["sbg"]),
            "reliable_for_action": half <= RELIABLE_HALF_WIDTH,
            "predicted_additions": ep["models"]["sbg"]["predicted_additions"],
            "predicted_share": ep["models"]["sbg"]["predicted_share"], "observed_share": ep["observed_share"]},
        "errors_pp": err, "errors_ci95": {m: ci[m][:2] for m in err},
        "musa_okumoto_vs_sbg": {"point": abs(err["musa_okumoto"]) - abs(err["sbg"]), "ci95": mo_ci[:2],
                                "tie": -TIE_MARGIN <= mo_ci[0] and mo_ci[1] <= TIE_MARGIN,
                                "decision": comparison(mo_ci, a_obs, MIN_LATE)},
        "seed_stability": seed_dev,
        "bootstrap_finite_replicates": n_excluded(ci),
        "heldout": {"n_projects": len(held["projects"]), "observed_additions": h_ep["observed_additions"],
                    "sbg_error_pp": h_ep["models"]["sbg"]["error_pp"], "sbg_ci95": h_ci["sbg"][:2],
                    "D_goel_okumoto": abs(h_ep["models"]["goel_okumoto"]["error_pp"]) - abs(h_ep["models"]["sbg"]["error_pp"]),
                    "D_ci95": h_ci["abs_err_minus_sbg"]["goel_okumoto"][:2],
                    "decision": comparison(h_ci["abs_err_minus_sbg"]["goel_okumoto"], h_ep["observed_additions"], MIN_LATE_HELDOUT)},
        "cutoffs": {c: {"observed_additions": v["endpoint"]["observed_additions"],
                        "errors_pp": {m: r["error_pp"] for m, r in v["endpoint"]["models"].items()},
                        "sbg_ci95": v["ci95"]["sbg"][:2], "D_goel_okumoto_ci95": v["ci95"]["abs_err_minus_sbg"]["goel_okumoto"][:2]}
                    for c, v in sec["cutoffs"].items()},
        "lopo_sbg_error_pp": {"min": sec["lopo_sbg_error_pp"]["min"], "max": sec["lopo_sbg_error_pp"]["max"],
                              "argmin": min(sec["lopo_sbg_error_pp"]["by_project"], key=sec["lopo_sbg_error_pp"]["by_project"].get)},
        "loto_sbg_error_pp": {"min": sec["loto_sbg_error_pp"]["min"], "max": sec["loto_sbg_error_pp"]["max"],
                              "n_tests": len(sec["loto_sbg_error_pp"]["by_test"])},
        "pair_level_errors_pp": {m: r["error_pp"] for m, r in sec["pair_level"]["models"].items()},
        "ablation_no_first_input_split_error_pp": sec["ablation_no_first_input_split"]["error_pp"],
        "decision_rule": {**sec["decision_rule"], "true_pos": tp, "false_pos": fp, "false_neg": fn, "true_neg": tn,
                          "late_find_projects": late_projects},
    }
    path = os.path.join(PKG, "results", f"{run}-decision.json")
    with open(path, "x") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    print(json.dumps({k: out[k] for k in ("primary", "co_primary")}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
