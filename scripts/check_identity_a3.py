"""Post hoc check of the AMENDMENT-3 hpack mutation-id mapping and of both projects' released-vs-replicate agreement.

Usage: environment/.venv/bin/python -B scripts/check_identity_a3.py run-7
Writes results/amendment-3-identity-check.json (refuses to overwrite). Descriptive only: it does not change the
sealed "identity not confirmed" label, which comes from the sealed rule (lead of at least 5 ids).
"""
import json
import os
import sys
from collections import Counter

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.path.abspath(os.path.join(PKG, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "toolkit"))
sys.path.insert(0, os.path.join(PKG, "src"))
from prt import integrity  # noqa: E402
import pbt_a3 as a3  # noqa: E402


def found_set(tests):
    return {t for t, v in (tests or {}).items() if v and v.get("foundidx") is not None}


def main(run):
    out = os.path.join(PKG, "results", "amendment-3-identity-check.json")
    if os.path.exists(out):
        sys.exit(f"refusing to overwrite {out}")
    run_dir = os.path.join(PKG, "results", run)
    ident = json.load(open(os.path.join(run_dir, "identity.json")))
    rows = [json.loads(line) for line in open(os.path.join(run_dir, "sessions.jsonl")) if line.strip()]
    choice = ident["choice"]
    maps = {m["index"]: {int(i): tuple(v) for i, v in m["mapping"].items()} for m in ident["mappings"]}
    best = maps[choice["index"]]
    scores = sorted(ident["scores"], key=lambda s: (-s["agree"], s["index"]))
    runner_up = [s for s in scores if s["index"] != choice["index"]]
    tied_family = [s["index"] for s in runner_up if s["agree"] >= choice["agree"] - 1]
    differ = {str(k): sorted(i for i in best if maps[k][i] != best[i]) for k in tied_family}
    next_other = max((s["agree"] for s in runner_up if s["index"] not in tied_family), default=None)

    rel = {p: a3.sweep_found_tests(p) for p in a3.PROJECTS}
    ident_out = {(r["file"], r["local"]): found_set(r.get("tests")) for r in rows if r["phase"] == "identity" and "error" not in r}
    disagree = sorted(i for i, loc in best.items() if ident_out.get(loc) != rel["hpack"][i])
    reps = [r for r in rows if r["phase"] == "replicate" and "error" not in r]
    per_project = {}
    for p in a3.PROJECTS:
        exact, killed, cross = Counter(), Counter(), Counter()
        by_id = {}
        for r in reps:
            if r["project"] != p:
                continue
            s, rk = found_set(r.get("tests")), bool(rel[p][r["mutation"]])
            exact[r["run"]] += s == rel[p][r["mutation"]]
            killed[r["run"]] += bool(s) == rk
            cross[f"released_{'killed' if rk else 'survived'}__replicate_{'killed' if s else 'survived'}"] += 1
            by_id.setdefault(r["mutation"], []).append(bool(s))
        runs = sorted(exact)
        per_project[p] = {
            "ids": len(rel[p]), "released_killed": sum(bool(v) for v in rel[p].values()),
            "exact_found_set_agreement_per_run": [exact[k] for k in runs],
            "killed_status_agreement_per_run": [killed[k] for k in runs],
            "session_cross_tab": dict(sorted(cross.items())),
            "released_killed_ids_never_killed_in_any_run": sum(1 for i, v in by_id.items() if rel[p][i] and not any(v)),
            "released_survived_ids_killed_in_every_run": sum(1 for i, v in by_id.items() if not rel[p][i] and all(v)),
        }
    rep_agree_disagreeing = {str(i): sum(found_set(r.get("tests")) == rel["hpack"][i] for r in reps
                                         if r["project"] == "hpack" and r["mutation"] == i) for i in disagree}
    res = {
        "label": "post hoc identity check of AMENDMENT-3 run-7 (descriptive; the sealed label stays 'identity not confirmed')",
        "run": run, "inputs": {f"results/{run}/identity.json": integrity.sha256_file(os.path.join(run_dir, "identity.json")),
                               f"results/{run}/sessions.jsonl": integrity.sha256_file(os.path.join(run_dir, "sessions.jsonl"))},
        "sealed_choice": choice, "mappings": len(maps), "identity_sessions_ok": len(ident_out),
        "scores_sorted": [[s["index"], s["agree"]] for s in scores],
        "mappings_within_one_id_of_best": tied_family, "ids_where_they_differ_from_best": differ,
        "best_agreement_among_other_mappings": next_other,
        "hpack_identity_disagreeing_ids": disagree,
        "hpack_disagreeing_ids_replicate_agreement_of_20": rep_agree_disagreeing,
        "replicate_agreement": per_project,
        "baseline_finds_on_unmutated_code": {p: sum(1 for r in rows if r["phase"] == "baseline" and r["project"] == p
                                                    and r.get("found_at") is not None) for p in a3.PROJECTS},
        "missing_stats_sessions": [{"name": r["name"], "phase": r["phase"], "missing": r["missing"]} for r in rows if r.get("missing")],
    }
    with integrity.open_new(out) as f:
        json.dump(res, f, indent=1)
        f.write("\n")
    print(json.dumps({k: res[k] for k in ("sealed_choice", "mappings_within_one_id_of_best", "ids_where_they_differ_from_best",
                                          "best_agreement_among_other_mappings")}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
