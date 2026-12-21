"""Pre-seal development run: baseline replay and the discriminating-power check, development slice only.

Usage: python scripts/dev_check.py <sweep_csv> <out_dir>
"""
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import pbt_budget as pb  # noqa: E402


def main(sweep, out_dir):
    started = time.time()
    df = pb.load_sweep(sweep)
    projects = sorted(df["filename"].unique())
    dev = pb.dev_projects(projects)
    d = df[df["filename"].isin(dev)]
    counts = pb.fig24_counts(d)
    shares = pb.fig24_shares(counts)
    units = pb.mutation_table(d)
    found_any = sorted(units.loc[units["K"] <= 500, "filename"].unique())
    single = {k: int((units["K"] == k).sum()) for k in range(1, 6)}
    ep = pb.endpoint(units)

    def stat(u):
        e = pb.endpoint(u)
        return {m: e["models"][m]["error_pp"] for m in pb.MODELS} | {"observed_share": e["observed_share"]}

    draws = pb.cluster_bootstrap(units, stat, b=500, seed=11)
    ci = {m: pb.percentile_ci([x[m] for x in draws]) for m in pb.MODELS}
    diffs = {m: pb.percentile_ci([abs(x[m]) - abs(x["sbg"]) for x in draws]) for m in pb.MODELS if m != "sbg"}
    n_full, n_dev = len(projects), len(dev)
    half = {m: (ci[m][1] - ci[m][0]) / 2 for m in pb.MODELS}
    projected = {m: half[m] * np.sqrt(n_dev / n_full) for m in pb.MODELS}
    out = {
        "slice_rule": "int(sha256(project).hexdigest(), 16) % 4 == 0",
        "dev_projects": dev, "n_projects_total": n_full, "dev_projects_with_pbt_finds": found_any,
        "fig24_counts": counts, "fig24_shares": shares, "single_input_counts": single,
        "monotone": all(counts[a] <= counts[b] for a, b in zip(pb.FIG24_KS, pb.FIG24_KS[1:])),
        "endpoint": ep, "bootstrap": {"B": 500, "seed": 11, "ci95_error_pp": ci, "ci95_abs_error_minus_sbg": diffs,
                                       "half_width_pp": half, "projected_full_half_width_pp": projected},
        "seconds": round(time.time() - started, 2),
    }
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "baseline-dev.json"), "x") as f:
        json.dump(out, f, indent=1, default=float)
    print(json.dumps({k: out[k] for k in ("dev_projects", "dev_projects_with_pbt_finds", "fig24_counts", "monotone")}, default=float))
    print(json.dumps({m: {k: v for k, v in ep["models"][m].items() if k != "fit"} for m in pb.MODELS}, default=float))
    print(json.dumps(out["bootstrap"], default=float))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
