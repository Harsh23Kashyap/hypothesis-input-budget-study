"""Write results/amendment-4-run.json for run-8 from its launch record, run-end.json and the analysis call record.

Usage: python3 -B scripts/write_run_record_a4.py
Refuses to overwrite. results/extension-run.json (run-1) is left as written.
"""
import json
import os
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.path.abspath(os.path.join(PKG, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "toolkit"))
from prt import integrity  # noqa: E402

RUN = "run-8"


def load(rel):
    with open(os.path.join(PKG, rel)) as f:
        return json.load(f)


def main():
    launch = load(f"results/receipts/{RUN}.launch.json")
    meta, end = load(f"results/{RUN}/run-meta.json"), load(f"results/{RUN}/run-end.json")
    call = load(f"results/receipts/{RUN}-analysis.call.json")
    receipts = sorted(os.listdir(os.path.join(PKG, "results", "receipts", RUN)))
    seals = ["results/freeze.json", "results/freeze-amendment-1.json", "results/freeze-amendment-2.json",
             "results/freeze-amendment-3.json", "results/freeze-amendment-3-analysis.json", "results/freeze-amendment-4.json"]
    rec = {"ran": True, "amendment": "AMENDMENT-4.md", "run": RUN,
           "command": (f"cd {launch['cwd']} && PRT_HEAVY_GB=3 python3 -m prt heavy -- {meta['python']} -B "
                       f"{PKG}/scripts/run_amendment4.py --run {RUN} --sessions {meta['sessions']} --workers {meta['workers']}"),
           "analysis_command": " ".join(call["command"]),
           "started": meta["started"], "finished": end["finished"], "exit_code": 0,
           "exit_code_note": ("run_amendment4.py ran detached through prt heavy; it returns 0 on its only completion path, "
                              "after writing run-end.json (present); the process status itself was not captured. "
                              "The launch record's command string repeats '--' once; the argument list run was the one above."),
           "analysis_started": call["started"], "analysis_finished": call["finished"], "analysis_exit_code": call["exit_code"],
           "outputs": [f"results/{RUN}/run-meta.json", f"results/{RUN}/sessions.jsonl", f"results/{RUN}/progress.jsonl",
                       f"results/{RUN}/run-end.json", f"results/{RUN}/analysis.json"],
           "receipts": len(receipts) + 1,
           "receipt_files": [f"results/receipts/{RUN}/ ({len(receipts)} session receipts)", call["receipt"]],
           "run_end": end,
           "evidence_label": "actual local execution: fresh Hypothesis runs of one released PBT on unmutated hyperlink, amendment 4",
           "seal_checked": all(not integrity.check_seal(PKG, s) for s in seals), "seals": seals}
    with integrity.open_new(os.path.join(PKG, "results", "amendment-4-run.json")) as f:
        json.dump(rec, f, indent=1)
        f.write("\n")
    print(json.dumps({k: rec[k] for k in ("run", "started", "finished", "receipts", "seal_checked")}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
