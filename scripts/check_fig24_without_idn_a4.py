"""Post hoc, not sealed: Fig. 24 counts on the released sweep with and without hyperlink's test_hostnames_idn.

Uses the notebook's rule (status Killed, first index foundidx + 1, minimum over a mutation's tests).
Writes results/amendment-4-fig24-check.json.
"""
import json
import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import analyze_amendment3 as an3  # noqa: E402

KS = (1, 20, 100, 350, 500)


def counts(killed):
    first = killed.groupby(["filename", "mutation"])["found_at"].min()
    return {str(k): int((first <= k).sum()) for k in KS}


def main():
    df = pd.read_csv(an3.SWEEP)
    killed = df[df["status"] == "Killed"].copy()
    killed["found_at"] = killed["foundidx"] + 1
    idn = (killed["filename"] == "hyperlink") & killed["test"].str.contains("test_hostnames_idn", regex=False)
    out = {"label": "authored diagnostic (post hoc, not sealed)", "rule": "status Killed; foundidx + 1; minimum over tests per mutation; share = count at <= k over count at <= 500",
           "rows_removed": int(idn.sum()), "sweep_sha256": an3.integrity.sha256_file(an3.SWEEP)}
    for name, part in (("with_idn", killed), ("without_idn", killed[~idn])):
        c = counts(part)
        out[name] = {"counts": c, "shares": {k: c[k] / c["500"] for k in c}}
    path = os.path.join(ROOT, "results", "amendment-4-fig24-check.json")
    with open(path, "w") as fh:
        json.dump(out, fh, indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
