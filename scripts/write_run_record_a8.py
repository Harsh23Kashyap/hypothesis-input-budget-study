"""Write results/amendment-8-run.json for run-12 from its launch record, run-end.json and the analysis call record.

Usage: python3 -B scripts/write_run_record_a8.py
Refuses to overwrite. results/extension-run.json (run-1) is left as written.
"""
import json
import os
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.path.abspath(os.path.join(PKG, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "toolkit"))
from prt import integrity  # noqa: E402

RUN = "run-12"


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
    seals = ["results/freeze.json", "results/freeze-amendment-1.json", "results/freeze-amendment-2.json",
             "results/freeze-amendment-3.json", "results/freeze-amendment-3-analysis.json", "results/freeze-amendment-4.json",
             "results/freeze-amendment-5.json", "results/freeze-amendment-6.json", "results/freeze-amendment-7.json",
             "results/freeze-amendment-8.json", "results/freeze-amendment-9.json"]
    rec = {"ran": True, "amendment": "AMENDMENT-8.md", "run": RUN,
           "command": f"cd {launch['cwd']} && {launch['command']}",
           "analysis_command": " ".join(call["command"]),
           "started": meta["started"], "finished": end["finished"], "exit_code": exit_code,
           "exit_code_note": "exit status of the prt heavy call, written by the launching shell to " + launch["exit_code_file"],
           "analysis_started": call["started"], "analysis_finished": call["finished"], "analysis_exit_code": call["exit_code"],
           "outputs": [f"results/{RUN}/run-meta.json", f"results/{RUN}/sessions.jsonl", f"results/{RUN}/progress.jsonl",
                       f"results/{RUN}/run-end.json", f"results/{RUN}/analysis.json", f"results/{RUN}-a9/analysis.json"],
           "receipts": len(receipts) + 2,
           "receipt_files": [f"results/receipts/{RUN}/ ({len(receipts)} session receipts)", call["receipt"], "results/receipts/run-12-a9-analysis.json.gz"],
           "run_end": end, "versions": meta["versions"],
           "primary_result": {"A1": {k: an["A1"][k] for k in ("flake_failures", "valid", "rate", "wilson", "label")},
                              "A2": an["A2"], "A3": an["A3"], "B1_as_sealed": an["B1"], "B2": an["B2"],
                              "AMENDMENT-9_correction": load(f"results/{RUN}-a9/analysis.json")},
           "evidence_label": "actual local execution: test_hostnames_idn with the fork's default deadline and health checks, and chains of the 75 hyperlink mutants sharing an example database, amendment 8",
           "seal_checked": all(not integrity.check_seal(PKG, s) for s in seals), "seals": seals}
    with integrity.open_new(os.path.join(PKG, "results", "amendment-8-run.json")) as f:
        json.dump(rec, f, indent=1)
        f.write("\n")
    print(json.dumps({k: rec[k] for k in ("run", "started", "finished", "receipts", "seal_checked")}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
