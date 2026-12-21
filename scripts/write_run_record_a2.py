"""Write results/amendment-2-run.json for the amendment 2 run, in the format of results/extension-run.json.

Usage: python scripts/write_run_record_a2.py run-5
Reads results/<run>/ and results/receipts/<run>.call.json; refuses to overwrite.
"""
import json
import os
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def load(rel):
    with open(os.path.join(PKG, rel)) as f:
        return json.load(f)


def r2(xs):
    return [round(x, 2) for x in xs]


def main(run):
    call = load(f"results/receipts/{run}.call.json")
    dec = load(f"results/{run}/decision.json")
    sec = load(f"results/{run}/secondary.json")["pair_level"]
    p, cp, mo, st = dec["primary"], dec["co_primary"], dec["musa_okumoto_vs_sbg"], dec["seed_stability"]
    missed = []
    for k in ("sbg", "D_goel_okumoto", "D_musa_okumoto"):
        if not st[k]["within_tolerance"]:
            missed.append(f"seed stability ({k}): largest endpoint deviation from seed 0 (B = 10,000) over seeds 1 to 9 (B = 2,000) is "
                          f"{st[k]['max_abs_dev_from_seed0']:.2f} points, pairwise over seeds 0 to 9 {st[k]['max_pairwise']:.2f}; "
                          f"expected within {st['tolerance']}")
    pc = dec["project_cluster_interval_beside"]
    rec = {
        "ran": True, "amendment": "AMENDMENT-2.md", "run": run, "command": " ".join(call["command"]),
        "started": call["started"], "finished": call["finished"], "exit_code": call["exit_code"], "seconds": call["seconds"],
        "outputs": [f"results/{run}/{n}" for n in ("primary.json", "secondary.json", "decision.json", "run-meta.json", "progress.jsonl")],
        "receipts": 1, "receipt_files": [call["receipt"]],
        "evidence_label": "actual local execution (released-output replay of the sweep), amendment 2",
        "seal_checked": True, "seals": ["results/freeze.json", "results/freeze-amendment-1.json", "results/freeze-amendment-2.json"],
        "estimand": dec["label"],
        "primary_result": {"endpoint": p["endpoint"], "point": round(p["point"], 2), "ci95": r2(p["ci95"]), "B": p["B"], "seed": p["seed"],
                           "bootstrap": p["bootstrap"], "target_met": p["met"], "decision": p["decision"]},
        "co_primary": {"sbg_error_pp": round(cp["sbg_error_pp"], 2), "ci95": r2(cp["ci95"]), "half_width": round(cp["half_width"], 2),
                       "target": cp["target"], "target_met": cp["met"], "accuracy": cp["accuracy"],
                       "reliable_for_action": cp["reliable_for_action"]},
        "musa_okumoto_vs_sbg": {"point": round(mo["point"], 2), "ci95": r2(mo["ci95"]), "tie": mo["tie"], "decision": mo["decision"]},
        "pair_level": {"n_units": sec["n_units"], "observed_additions": sec["endpoint"]["observed_additions"],
                       "D_goel_okumoto": round(sec["D_goel_okumoto"], 2), "D_ci95": r2(sec["D_ci95"]), "B": sec["bootstrap"]["B"],
                       "decision": sec["decision"]},
        "seed_stability_pp": {k: {"max_deviation_from_seed0": round(st[k]["max_abs_dev_from_seed0"], 2),
                                  "max_pairwise_seeds0to9": round(st[k]["max_pairwise"], 2)} for k in ("sbg", "D_goel_okumoto", "D_musa_okumoto")},
        "non_finite_replicates": dec["non_finite_replicates"],
        "missed_protocol_expectations": missed,
        "project_cluster_interval_beside": {"source": pc["source"], "D_ci95": r2(pc["D_ci95"]), "D_decision": pc["D_decision"],
                                            "sbg_ci95": r2(pc["sbg_ci95"]), "B": pc["B"], "seed": pc["seed"]} if pc else None,
    }
    with open(os.path.join(PKG, "results", "amendment-2-run.json"), "x") as f:
        json.dump(rec, f, indent=1)
        f.write("\n")
    print(json.dumps({k: rec[k] for k in ("primary_result", "co_primary", "musa_okumoto_vs_sbg", "pair_level", "seed_stability_pp",
                                          "non_finite_replicates", "project_cluster_interval_beside")}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
