"""AMENDMENT-4 analysis (E1 to E4, S1), sealed before any run-8 session ran.

Usage: environment/.venv/bin/python -B scripts/analyze_amendment4.py --run run-8 [--out PATH] [--b-large 10000]
Reads results/<run>/sessions.jsonl and its receipts, results/run-7/sessions.jsonl and the released sweep.
Writes results/<run>/analysis.json (refuses to overwrite).
"""
import argparse
import ast
import gzip
import json
import math
import os
import re
import statistics
import sys

import numpy as np

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.path.abspath(os.path.join(PKG, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "toolkit"))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, os.path.join(PKG, "scripts"))
from prt import integrity  # noqa: E402
import analyze_amendment3 as an3  # noqa: E402  (installs the AMENDMENT-1 Goel-Okumoto fit)

pb = an3.pb
IDN = "src/hyperlink/test/test_hypothesis.py::TestHypothesisStrategies::test_hostnames_idn"
RUN7 = os.path.join(PKG, "results", "run-7", "sessions.jsonl")
SEALS = ["results/freeze.json", "results/freeze-amendment-1.json", "results/freeze-amendment-2.json",
         "results/freeze-amendment-3.json", "results/freeze-amendment-3-analysis.json",
         "results/freeze-amendment-4.json"]
Z = 1.959963984540054
MODELS = an3.MODELS
EXC = re.compile(r"^E\s+([A-Za-z_][\w\.]*(?:Error|Exception)):\s?(.*)$", re.M)
HOST = re.compile(r"^E\s+hostname=(.*),\s*$", re.M)


def wilson(k, n, z=Z):
    """Wilson score 95% interval for k successes of n."""
    if n == 0:
        return None
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return {"k": k, "n": n, "p": p, "lo": max(0.0, mid - half), "hi": min(1.0, mid + half)}


def ok(r):
    return "error" not in r and not r.get("timed_out") and r.get("rc") in (0, 1) and not r.get("missing")


def a_label_lengths(hostname):
    """Approximate IDNA length: each non-ASCII label as 'xn--' + stdlib punycode (no nameprep), joined by dots."""
    labels = []
    for lab in hostname.split("."):
        labels.append(lab if lab.isascii() else "xn--" + lab.encode("punycode").decode("ascii"))
    return {"chars": len(hostname), "utf8_bytes": len(hostname.encode("utf-8")),
            "approx_ascii_bytes": len(".".join(labels)), "labels": len(labels),
            "longest_label_approx_bytes": max(len(x) for x in labels)}


def failure_evidence(receipt_path):
    """Exception types and messages, in output order, and the falsifying hostname from one session's receipt."""
    with gzip.open(os.path.join(PKG, receipt_path), "rt") as f:
        stdout = json.load(f)["stdout"]
    excs = [(t, m.strip()[:200]) for t, m in EXC.findall(stdout)]
    host = None
    hm = HOST.search(stdout)
    if hm:
        try:
            host = ast.literal_eval(hm.group(1).strip())
        except (ValueError, SyntaxError):
            host = None
    return {"exceptions": excs, "first_exception": excs[0][0] if excs else None,
            "first_message": excs[0][1] if excs else None, "hostname": host,
            "hostname_lengths": a_label_lengths(host) if isinstance(host, str) else None}


def e1_e2(rows):
    good = [r for r in rows if ok(r)]
    fails = sorted((r for r in good if r["found_at"] is not None), key=lambda r: r["index"])
    idx = [r["found_at"] for r in fails]
    after = sum(1 for k in idx if k > 100)
    e1 = {"sessions": len(rows), "sessions_ok": len(good), "sessions_not_ok": len(rows) - len(good),
          "failures": len(fails), "rate": wilson(len(fails), len(good)),
          "fail_within_100": wilson(sum(1 for k in idx if k <= 100), len(good)),
          "fail_after_100_within_500": wilson(after, len(good)),
          "share_of_failures_after_100": wilson(after, len(fails)) if fails else None,
          "failure_input_index": [{"session": r["name"], "found_at": r["found_at"]} for r in fails],
          "found_at_summary": ({"min": min(idx), "median": statistics.median(idx), "max": max(idx)} if idx else None),
          "validcount_of_passing": sorted({r["test"]["validcount"] for r in good if r["found_at"] is None})}
    rate = e1["rate"]
    e1["labels"] = {"flaky_on_unmutated": "confirmed" if rate and len(fails) >= 1 and rate["lo"] >= 0.05 else "not confirmed",
                    "mostly_after_100": ("yes" if e1["share_of_failures_after_100"] and e1["share_of_failures_after_100"]["lo"] > 0.5
                                         else "no")}
    ev = [{"session": r["name"], "found_at": r["found_at"], **failure_evidence(r["receipt"])} for r in fails]
    firsts, msgs = {}, {}
    for e in ev:
        firsts[str(e["first_exception"])] = firsts.get(str(e["first_exception"]), 0) + 1
        msgs[str(e["first_message"])] = msgs.get(str(e["first_message"]), 0) + 1
    lengths = [e["hostname_lengths"]["approx_ascii_bytes"] for e in ev if e["hostname_lengths"]]
    e2 = {"per_failure": ev, "first_exception_counts": firsts, "first_message_counts": msgs,
          "hostname_parsed": len(lengths), "approx_ascii_bytes_min": min(lengths) if lengths else None,
          "approx_ascii_bytes_max": max(lengths) if lengths else None,
          "label": ("one cause in every failure" if fails and len(firsts) == 1 and len(msgs) == 1 else
                    "more than one cause" if fails else "no failure")}
    return e1, e2


def drop_idn(df):
    return df[~((df["filename"] == "hyperlink") & (df["test"] == IDN))].reset_index(drop=True)


def strip_run_rows(rows):
    """run-7 session rows with test_hostnames_idn removed and found_at recomputed from the other PBTs."""
    out = []
    for r in rows:
        r = dict(r)
        if r["project"] == "hyperlink" and r.get("tests"):
            r["tests"] = {t: v for t, v in r["tests"].items() if t != IDN}
            r["found_at"] = found_at(r["tests"])
        out.append(r)
    return out


def found_at(tests):
    hits = [t["foundidx"] + 1 for t in tests.values() if t and t.get("foundidx") is not None]
    return min(hits) if hits else None


def err_stat(u):
    e = pb.endpoint(u, models=MODELS)
    m = e["models"]
    return {"D": abs(m["goel_okumoto"]["error_pp"]) - abs(m["sbg"]["error_pp"]),
            "D_musa_okumoto": abs(m["musa_okumoto"]["error_pp"]) - abs(m["sbg"]["error_pp"]),
            **{f"{k}_error_pp": m[k]["error_pp"] for k in MODELS}}


def boot(units, b, seed):
    draws = pb.cluster_bootstrap(units, err_stat, b=b, seed=seed)
    keys = draws[0].keys()
    out = {}
    for k in keys:
        lo, hi, n = pb.percentile_ci([d[k] for d in draws])
        out[k] = {"lo": lo, "hi": hi, "finite": n}
    return {"B": b, "seed": seed, "ci95": out}


def sealed_labels(point, ci, late_finds):
    d, s, mo = ci["D"], ci["sbg_error_pp"], ci["D_musa_okumoto"]
    if late_finds < 20:
        primary = "inconclusive (fewer than 20 late finds)"
    elif d["lo"] > 0:
        primary = "supported"
    elif d["hi"] < 0:
        primary = "reversed"
    elif d["lo"] >= -2 and d["hi"] <= 2:
        primary = "tie"
    else:
        primary = "inconclusive"
    e = point["sbg_error_pp"]
    acc = "accurate" if abs(e) <= 3 else ("under-predicts the late finds" if e > 3 else "over-predicts")
    half = (s["hi"] - s["lo"]) / 2
    return {"primary": primary, "sbg_accuracy": acc, "sbg_half_width": half,
            "sbg_reliable": half <= 6, "mo_sbg_tie": mo["lo"] >= -2 and mo["hi"] <= 2}


def e3(released, run7_rows, b_sealed, b_large):
    units_all = pb.mutation_table(released)
    units = pb.mutation_table(drop_idn(released))
    with_idn = an3.refit(released)
    without = an3.refit(drop_idn(released))
    ci_s = boot(units, b_sealed, 0)
    ci_l = boot(units, b_large, 0)
    released_out = {"with_idn": with_idn, "without_idn": without,
                    "late_finds": {"with_idn": int(((units_all["K"] > 100) & (units_all["K"] <= 500)).sum()),
                                   "without_idn": int(((units["K"] > 100) & (units["K"] <= 500)).sum())},
                    "bootstrap_sealed": ci_s, "bootstrap_large": ci_l,
                    "labels_sealed_rules_B_sealed": sealed_labels(without, ci_s["ci95"], without["observed_additions"]),
                    "labels_sealed_rules_B_large": sealed_labels(without, ci_l["ci95"], without["observed_additions"])}
    reps = [r for r in run7_rows if r["phase"] == "replicate"]
    runs = sorted({r["run"] for r in reps})
    per_run = {}
    for k in runs:
        rk = strip_run_rows([r for r in reps if r["run"] == k])
        per_run[k] = an3.refit(drop_idn(an3.replicate_df(released, rk)))
    keys = ["observed_additions", "D", "D_musa_okumoto", "sbg_error_pp", "goel_okumoto_error_pp",
            "musa_okumoto_error_pp", "none_error_pp"]
    summ = {key: an3.describe([per_run[k][key] for k in runs]) for key in keys}
    need = math.ceil(0.95 * len(runs))
    return {"released": released_out,
            "run7": {"runs": runs, "per_run": per_run, "summary": summ,
                     "runs_D_positive": sum(per_run[k]["D"] > 0 for k in runs),
                     "runs_sbg_within_3": sum(abs(per_run[k]["sbg_error_pp"]) <= 3 for k in runs),
                     "runs_mo_closer_than_sbg": sum(abs(per_run[k]["musa_okumoto_error_pp"]) < abs(per_run[k]["sbg_error_pp"]) for k in runs),
                     "runs_needed_for_stable": need}}


def e4(released, run7_rows, b_runs, seed=0):
    units_all = pb.mutation_table(released)
    units = pb.mutation_table(drop_idn(released)).set_index(["filename", "mutation"])["K"]
    late = units_all[(units_all["K"] > 100) & (units_all["K"] <= 500)]
    fate = {"still_late": 0, "after_500_or_never": 0}
    per_project = {}
    for p, m in late[["filename", "mutation"]].itertuples(index=False):
        k = units.loc[(p, m)]
        key = "still_late" if 100 < k <= 500 else "after_500_or_never"
        fate[key] += 1
        per_project.setdefault(p, {"late": 0, "still_late": 0})
        per_project[p]["late"] += 1
        per_project[p]["still_late"] += key == "still_late"
    released_out = {"late_finds": len(late), **fate, "per_project": per_project,
                    "survive_share": wilson(fate["still_late"], len(late)),
                    "interval_note": "Wilson interval treats the released late finds as exchangeable units; descriptive"}
    reps = [r for r in run7_rows if r["phase"] == "replicate" and an3.ok(r)]
    runs = sorted({r["run"] for r in reps})
    per_run = {}
    for k in runs:
        L = S = 0
        for r in (x for x in reps if x["run"] == k):
            fa = r["found_at"]
            if not (fa is not None and 100 < fa <= 500):
                continue
            L += 1
            fb = found_at({t: v for t, v in r["tests"].items() if t != IDN}) if r["project"] == "hyperlink" else fa
            S += fb is not None and 100 < fb <= 500
        per_run[k] = {"late": L, "still_late": S, "share": S / L if L else None}
    shares = [per_run[k]["share"] for k in runs]
    rng = np.random.default_rng(seed)
    arr = np.asarray(shares, float)
    means = arr[rng.integers(0, len(arr), (b_runs, len(arr)))].mean(axis=1)
    return {"released": released_out,
            "run7": {"per_run": per_run, "still_late": an3.describe([per_run[k]["still_late"] for k in runs]),
                     "share": an3.describe(shares),
                     "share_mean_ci95_over_runs": {"lo": float(np.percentile(means, 2.5)), "hi": float(np.percentile(means, 97.5)),
                                                   "B": b_runs, "seed": seed,
                                                   "note": "resampling the 20 runs; run-to-run variation of 2 projects only"}}}


def s1(run7_rows, e1, b, seed=0):
    """test_hostnames_idn's within-500 failure rate in run-7 hyperlink replicate sessions where no other PBT finds
    the mutant within 500, against the run-8 unmutated rate; id-cluster bootstrap of the difference."""
    by_id = {}
    for r in run7_rows:
        if r["phase"] != "replicate" or r["project"] != "hyperlink" or not an3.ok(r):
            continue
        v = r["tests"].get(IDN)
        if v is None:
            continue
        other = found_at({t: x for t, x in r["tests"].items() if t != IDN})
        if other is not None and other <= 500:
            continue
        hit = v["foundidx"] is not None and v["foundidx"] + 1 <= 500
        late = hit and v["foundidx"] + 1 > 100
        s = by_id.setdefault(r["mutation"], [0, 0, 0])
        s[0] += 1
        s[1] += hit
        s[2] += late
    ids = sorted(by_id)
    n = sum(by_id[i][0] for i in ids)
    k = sum(by_id[i][1] for i in ids)
    kl = sum(by_id[i][2] for i in ids)
    base = e1["rate"]
    rng = np.random.default_rng(seed)
    a = np.asarray([by_id[i] for i in ids], float)
    nb, kb = base["n"], base["k"]
    base_draws = rng.binomial(nb, kb / nb, b) / nb
    pick = rng.integers(0, len(ids), (b, len(ids)))
    mut_draws = a[pick, 1].sum(axis=1) / a[pick, 0].sum(axis=1)
    diff = mut_draws - base_draws
    lo, hi = float(np.percentile(diff, 2.5)), float(np.percentile(diff, 97.5))
    return {"ids": len(ids), "sessions": n, "idn_failures": k, "idn_failures_after_100": kl,
            "rate": wilson(k, n), "baseline_rate": base, "difference": k / n - base["p"],
            "difference_ci95": {"lo": lo, "hi": hi, "B": b, "seed": seed,
                                "method": "ids resampled with replacement; baseline sessions resampled as a binomial"},
            "label": "consistent with the unmutated rate" if lo <= 0 <= hi else "differs from the unmutated rate"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--out")
    ap.add_argument("--b-sealed", type=int, default=2000)
    ap.add_argument("--b-large", type=int, default=10000)
    ap.add_argument("--no-seal-check", action="store_true", help="tests only")
    a = ap.parse_args()
    run_dir = os.path.join(PKG, "results", a.run)
    out = a.out or os.path.join(run_dir, "analysis.json")
    if os.path.exists(out):
        sys.exit(f"refusing to overwrite {out}")
    if not a.no_seal_check:
        for seal in SEALS:
            changed = integrity.check_seal(PKG, seal) if os.path.exists(os.path.join(PKG, seal)) else [f"missing seal {seal}"]
            if changed:
                sys.exit(f"seal check failed for {seal}: {changed}")
    sessions = os.path.join(run_dir, "sessions.jsonl")
    with open(sessions) as f:
        rows = [json.loads(line) for line in f if line.strip()]
    with open(RUN7) as f:
        run7 = [json.loads(line) for line in f if line.strip()]
    released = pb.load_sweep(an3.SWEEP)
    r1, r2 = e1_e2(rows)
    result = {"amendment": 4, "run": a.run, "E1_failure_rate": r1, "E2_cause": r2,
              "E3_refit_without_idn": e3(released, run7, a.b_sealed, a.b_large),
              "E4_late_finds_surviving": e4(released, run7, a.b_large),
              "S1_mutant_sessions_vs_unmutated": s1(run7, r1, a.b_large),
              "inputs": {"sweep_sha256": integrity.sha256_file(an3.SWEEP), "sessions_sha256": integrity.sha256_file(sessions),
                         "run7_sessions_sha256": integrity.sha256_file(RUN7)}}
    with integrity.open_new(out) as f:
        json.dump(result, f, indent=1, default=float)
    print(json.dumps({"failures": r1["failures"], "sessions_ok": r1["sessions_ok"], "out": out}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
