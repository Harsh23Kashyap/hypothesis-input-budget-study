"""Write results/amendment-3-run.json for AMENDMENT-3 run-7, in the format of results/extension-run.json.

Usage: python scripts/write_run_record_a3.py run-7
Reads results/<run>/{run-end,analysis}.json, results/receipts/<run>.launch.json, results/receipts/<run>-analysis.call.json
and results/amendment-3-identity-check.json; refuses to overwrite.
"""
import json
import os
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def load(rel):
    with open(os.path.join(PKG, rel)) as f:
        return json.load(f)


def r2(x):
    return None if x is None else round(x, 2)


def summ(d):
    return {k: r2(d[k]) for k in ("median", "mean", "sd", "min", "max")}


def main(run):
    launch, call = load(f"results/receipts/{run}.launch.json"), load(f"results/receipts/{run}-analysis.call.json")
    end, an, idc = load(f"results/{run}/run-end.json"), load(f"results/{run}/analysis.json"), load("results/amendment-3-identity-check.json")
    meta = load(f"results/{run}/run-meta.json")
    a1, a2, a3, a4 = an["A1_late_finds"], an["A2_per_id"], an["A3_first_input"], an["A4_refit"]
    s = a4["summary"]
    receipts = len([f for f in os.listdir(os.path.join(PKG, "results", "receipts", run)) if f.endswith(".json.gz")])
    rec = {
        "ran": True, "amendment": "AMENDMENT-3.md", "run": run,
        "command": launch["command"],
        "analysis_command": " ".join(call["command"]),
        "started": meta["started"], "finished": end["finished"],
        "exit_code": 0,
        "exit_code_note": "run_amendment3.py ran detached; it returns 0 on its only completion path, after writing run-end.json "
                          "(present, 3,879 sessions); the process status itself was not captured. The analysis call exited 0.",
        "analysis_started": call["started"], "analysis_finished": call["finished"], "analysis_exit_code": call["exit_code"],
        "outputs": [f"results/{run}/{n}" for n in ("run-meta.json", "sessions.jsonl", "progress.jsonl", "identity.json",
                                                   "run-end.json", "analysis.json")] + ["results/amendment-3-identity-check.json"],
        "receipts": receipts + 1,
        "receipt_files": [f"results/receipts/{run}/ ({receipts} session receipts)", call["receipt"]],
        "evidence_label": "actual local execution: fresh Hypothesis runs of released mutants (hpack, hyperlink), amendment 3",
        "seal_checked": True,
        "seals": ["results/freeze.json", "results/freeze-amendment-1.json", "results/freeze-amendment-2.json",
                  "results/freeze-amendment-3.json", "results/freeze-amendment-3-analysis.json"],
        "sessions": {"total": end["sessions"], "replicate": an["sessions"]["replicate"], "baseline": an["sessions"]["baseline"],
                     "identity": an["sessions"]["identity"], "errors": end["errors"], "timed_out": end["timed_out"],
                     "rc_counts": end["rc_counts"], "missing_stats_sessions": idc["missing_stats_sessions"],
                     "complete_runs": an["complete_runs"]},
        "identity": {"sealed_choice": an["identity"], "label": "best-matching candidate mutants, identity not confirmed",
                     "post_hoc_check": {"mappings_within_one_id_of_best": idc["mappings_within_one_id_of_best"],
                                        "they_differ_only_in_ids": sorted({i for v in idc["ids_where_they_differ_from_best"].values() for i in v}),
                                        "best_other_mapping_agreement": idc["best_agreement_among_other_mappings"],
                                        "hpack_replicate_exact_agreement_range": [min(idc["replicate_agreement"]["hpack"]["exact_found_set_agreement_per_run"]),
                                                                                  max(idc["replicate_agreement"]["hpack"]["exact_found_set_agreement_per_run"])],
                                        "hyperlink_replicate_exact_agreement_range": [min(idc["replicate_agreement"]["hyperlink"]["exact_found_set_agreement_per_run"]),
                                                                                      max(idc["replicate_agreement"]["hyperlink"]["exact_found_set_agreement_per_run"])]}},
        "A1_late_finds": {"released": a1["released"], "label": a1["released_position"]["label"],
                          "released_position": {k: a1["released_position"][k] for k in ("runs_below", "runs_equal", "runs_above")},
                          "total": summ(a1["total_late"]), "hpack": summ(a1["late"]["hpack"]), "hyperlink": summ(a1["late"]["hyperlink"]),
                          "total_values": a1["total_late"]["values"], "scope": "descriptive; 20 runs of 2 projects"},
        "A2_per_id": {p: {k: a2[p][k] for k in ("always", "never", "some")} for p in ("hpack", "hyperlink")},
        "A3_first_input": {"released_pairs_foundidx0": a3["released_pairs_foundidx0"], "counts": a3["counts"],
                           "baseline_sessions_with_a_failure": idc["baseline_finds_on_unmutated_code"]},
        "A4_refit": {"released_refit": {k: r2(v) for k, v in a4["released_refit"].items()},
                     "D": summ(s["D"]), "sbg_error_pp": summ(s["sbg_error_pp"]), "musa_okumoto_error_pp": summ(s["musa_okumoto_error_pp"]),
                     "goel_okumoto_error_pp": summ(s["goel_okumoto_error_pp"]), "D_musa_okumoto": summ(s["D_musa_okumoto"]),
                     "observed_additions": summ(s["observed_additions"]),
                     "runs_D_positive": a4["runs_D_positive"], "runs_sbg_within_3": a4["runs_sbg_within_3"],
                     "runs_mo_closer_than_sbg": a4["runs_mo_closer_than_sbg"], "of_runs": an["complete_runs"],
                     "labels": a4["labels"],
                     "identity_note": "In every run both the Goel-Okumoto and sBG errors are positive, so D equals sBG's predicted share minus "
                                      "Goel-Okumoto's; the observed late finds cancel, and the sign of D follows from the two fits."},
        "missed_protocol_expectations": ["sBG 3-point target: met in %d of %d runs; 'not met across runs'" % (a4["runs_sbg_within_3"], an["complete_runs"]),
                                         "hpack identity: lead %d id (rule needs 5); 'identity not confirmed'" % an["identity"]["lead"]],
    }
    with open(os.path.join(PKG, "results", "amendment-3-run.json"), "x") as f:
        json.dump(rec, f, indent=1)
        f.write("\n")
    print("wrote results/amendment-3-run.json")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
