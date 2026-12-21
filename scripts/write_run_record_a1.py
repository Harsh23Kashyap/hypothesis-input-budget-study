"""Write results/amendment-1-run.json for the amendment 1 run, in the format of results/extension-run.json.

Usage: python scripts/write_run_record_a1.py run-3
Reads results/<run>/, results/<run>-decision.json and results/receipts/<run>.call.json; refuses to overwrite.
"""
import json
import os
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SEED_TOL = 0.5


def load(rel):
    with open(os.path.join(PKG, rel)) as f:
        return json.load(f)


def ends(ci, key):
    x = ci["sbg"] if key == "sbg" else ci["abs_err_minus_sbg"][key]
    return x[0], x[1]


def main(run):
    call = load(f"results/receipts/{run}.call.json")
    dec = load(f"results/{run}-decision.json")
    pri = load(f"results/{run}/primary.json")
    old = load("results/run-1-decision.json")
    seeds = {"0": pri["bootstrap"]["ci95"], **pri["seed_stability"]["by_seed"]}
    keys = {"sbg": "sbg", "d_go": "goel_okumoto", "d_mo": "musa_okumoto"}
    vs0 = {k: max(abs(ends(seeds[s], key)[i] - ends(seeds["0"], key)[i]) for s in "1234" for i in (0, 1)) for k, key in keys.items()}
    pairwise = {k: max(abs(ends(seeds[s], key)[i] - ends(seeds[t], key)[i]) for s in "01234" for t in "01234" for i in (0, 1))
                for k, key in keys.items()}
    missed = []
    if any(v > SEED_TOL for v in list(vs0.values()) + list(pairwise.values())):
        missed.append("seed stability: largest endpoint deviation from seed 0 over seeds 1 to 4 (B = 1,000) is "
                      f"{vs0['sbg']:.2f} points for the sBG interval, {vs0['d_go']:.2f} for D(Goel-Okumoto), {vs0['d_mo']:.2f} for D(Musa-Okumoto); "
                      f"pairwise over seeds 0 to 4 it is {pairwise['sbg']:.2f}, {pairwise['d_go']:.2f}, {pairwise['d_mo']:.2f}; expected within {SEED_TOL}")
    p, cp = dec["primary"], dec["co_primary"]
    rec = {
        "ran": True, "amendment": "AMENDMENT-1.md", "run": run, "command": " ".join(call["command"]),
        "started": call["started"], "finished": call["finished"], "exit_code": call["exit_code"], "seconds": call["seconds"],
        "outputs": [f"results/{run}/{n}" for n in ("baseline.json", "primary.json", "secondary.json", "run-meta.json", "progress.jsonl")]
                   + [f"results/{run}-decision.json"],
        "receipts": 1, "receipt_files": [call["receipt"]],
        "evidence_label": "actual local execution (released-output replay of the sweep), amendment 1",
        "seal_checked": True, "seals": ["results/freeze.json", "results/freeze-amendment-1.json"],
        "primary_result": {"endpoint": p["endpoint"], "point": round(p["point"], 2), "ci95": [round(x, 2) for x in p["ci95"]],
                           "B": p["B"], "seed": p["seed"], "target_met": p["met"], "decision": p["decision"]},
        "co_primary": {"sbg_error_pp": round(cp["sbg_error_pp"], 2), "ci95": [round(x, 2) for x in cp["ci95"]],
                       "half_width": round(cp["half_width"], 2), "target": cp["target"], "target_met": cp["met"],
                       "accuracy": cp["accuracy"], "reliable_for_action": cp["reliable_for_action"]},
        "seed_stability_pp": {"max_deviation_from_seed0": {k: round(v, 2) for k, v in vs0.items()},
                              "max_pairwise_seeds0to4": {k: round(v, 2) for k, v in pairwise.items()}},
        "missed_protocol_expectations": missed,
        "versus_run_1": {
            "primary_point": [old["primary"]["point"], p["point"]], "primary_ci95": [old["primary"]["ci95"], p["ci95"]],
            "primary_decision": [old["primary"]["decision"], p["decision"]],
            "sbg_error_pp": [old["co_primary"]["sbg_error_pp"], cp["sbg_error_pp"]], "sbg_ci95": [old["co_primary"]["ci95"], cp["ci95"]],
            "cutoff_50_goel_okumoto_error_pp": [old["cutoffs"]["50"]["errors_pp"]["goel_okumoto"], dec["cutoffs"]["50"]["errors_pp"]["goel_okumoto"]],
            "loto_sbg_error_pp": [old["loto_sbg_error_pp"], dec["loto_sbg_error_pp"]]},
    }
    path = os.path.join(PKG, "results", "amendment-1-run.json")
    with open(path, "x") as f:
        json.dump(rec, f, indent=1)
        f.write("\n")
    print(json.dumps({k: rec[k] for k in ("primary_result", "co_primary", "seed_stability_pp", "versus_run_1")}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
