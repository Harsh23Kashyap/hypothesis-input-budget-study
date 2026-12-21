"""Write results/amendment-10-run.json for run-13 from its launch record, run-end.json and the analysis call record.

Usage: python3 -B scripts/write_run_record_a10.py
Refuses to overwrite. results/extension-run.json (run-1) is left as written.
"""
import json
import os
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.path.abspath(os.path.join(PKG, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "toolkit"))
from prt import integrity  # noqa: E402

RUN = "run-13"
SEALS = ["results/freeze.json", "results/freeze-amendment-1.json", "results/freeze-amendment-2.json",
         "results/freeze-amendment-3.json", "results/freeze-amendment-3-analysis.json", "results/freeze-amendment-4.json",
         "results/freeze-amendment-5.json", "results/freeze-amendment-6.json", "results/freeze-amendment-7.json",
         "results/freeze-amendment-8.json", "results/freeze-amendment-9.json", "results/freeze-amendment-10.json",
         "results/freeze-amendment-11.json"]


def load(rel):
    with open(os.path.join(PKG, rel)) as f:
        return json.load(f)


def main():
    launch = load(f"results/receipts/{RUN}.launch.json")
    meta, end = load(f"results/{RUN}/run-meta.json"), load(f"results/{RUN}/run-end.json")
    call = load(f"results/receipts/{RUN}-analysis.call.json")
    with open(os.path.join(PKG, launch["exit_code_file"])) as f:
        exit_code = int(f.read().strip())
    an = load(f"results/{RUN}/analysis.json")
    receipts = sorted(os.listdir(os.path.join(PKG, "results", "receipts", RUN)))
    rec = {"ran": True, "amendment": "AMENDMENT-10.md", "run": RUN,
           "command": f"cd {launch['cwd']} && {launch['command']}",
           "analysis_command": " ".join(call["command"]),
           "started": meta["started"], "finished": end["finished"], "exit_code": exit_code,
           "exit_code_note": "exit status of the prt heavy call, written by the launching shell to " + launch["exit_code_file"],
           "analysis_started": call["started"], "analysis_finished": call["finished"], "analysis_exit_code": call["exit_code"],
           "outputs": [f"results/{RUN}/run-meta.json", f"results/{RUN}/sessions.jsonl", f"results/{RUN}/progress.jsonl",
                       f"results/{RUN}/run-end.json", f"results/{RUN}/analysis.json", f"results/{RUN}-a11/analysis.json"],
           "receipts": len(receipts) + 2,
           "receipt_files": [f"results/receipts/{RUN}/ ({len(receipts)} session receipts)", call["receipt"],
                             f"results/receipts/{RUN}-a11-analysis.json.gz"],
           "run_end": end, "versions": meta["versions"],
           "primary_result": {"E0": {k: an["E0"][k] for k in ("csv_mutants_with_mixed_status", "crosswalk_raw_to_csv_per_mutant",
                                                             "raw_mutants_absent_from_csv", "timeouts_in_csv",
                                                             "timeout_label", "hyperlink")},
                              "E1": {"ids_with_signature": an["E1"]["ids_with_signature"], "label": an["E1"]["label"],
                                     "per_id": {m: {k: v for k, v in d.items() if k != "suite"}
                                                for m, d in an["E1"]["per_id"].items()}},
                              "E2": {k: v for k, v in an["E2"].items() if k != "bootstrap"}, "E3": an["E3"],
                              "E4": {k: an["E4"][k] for k in ("unmutated_default_equal_run12", "unmutated_override_equal_run8",
                                                              "timed_out", "errors")},
                              "AMENDMENT-11_correction": load(f"results/{RUN}-a11/analysis.json")},
           "evidence_label": "actual local execution: test_hostnames_idn on the 75 hyperlink mutants under the fork's defaults "
                             "and the study's overrides, same-seed paired with unmutated hyperlink, plus a whole-suite arm, amendment 10 (analysis correction amendment 11)",
           "seal_checked": all(not integrity.check_seal(PKG, s) for s in SEALS), "seals": SEALS}
    with integrity.open_new(os.path.join(PKG, "results", "amendment-10-run.json")) as f:
        json.dump(rec, f, indent=1)
        f.write("\n")
    print(json.dumps({k: rec[k] for k in ("run", "started", "finished", "receipts", "seal_checked")}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
