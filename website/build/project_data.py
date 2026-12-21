"""Write public/data.json from validated results only.

Fails if a validation that is not superseded did not pass, or if any input it hashed changed since it ran.
A record superseded under a sealed amendment (results/validation-disposition.json) is kept on disk as the first
record and skipped here; the record that supersedes it must have passed.
"""
import hashlib
import json
import os

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(os.path.dirname(__file__), "..", "public", "data.json")
RUN = "results/run-3"
RUN_FIXED = "results/run-5"
RUN_A3 = "results/run-7"
RUN_A4 = "results/run-8"
# AMENDMENT-4's validation names its inputs by role, not by path
A4_INPUTS = {"run8_sessions_sha256": "results/run-8/sessions.jsonl", "run7_sessions_sha256": "results/run-7/sessions.jsonl",
             "sweep_sha256": "cache/src/ucsd-salad__python-pbt-eval/mutation-testing/data/param_sweep_times_df.csv"}
# AMENDMENT-5's validation also names its inputs by role
A5_INPUTS = {"sessions": "results/run-9/sessions.jsonl", "run-8 sessions": "results/run-8/sessions.jsonl",
             "released check": "results/amendment-5-released-check.json",
             "mutant locations": "results/amendment-5-mutant-locations.json",
             "sweep": "cache/src/ucsd-salad__python-pbt-eval/mutation-testing/data/param_sweep_times_df.csv"}
RUN_A5 = "results/run-9"
# AMENDMENT-6's validation names its inputs by role as well
A6_INPUTS = {"sessions": "results/run-10/sessions.jsonl", "run9_sessions": "results/run-9/sessions.jsonl",
             "run7_sessions": "results/run-7/sessions.jsonl", "analysis": "results/run-10/analysis.json",
             "sweep": "cache/src/ucsd-salad__python-pbt-eval/mutation-testing/data/param_sweep_times_df.csv"}
RUN_A6 = "results/run-10"
# AMENDMENT-7's validation names its inputs by role too
A7_INPUTS = {"sessions": "results/run-11/sessions.jsonl", "run_meta": "results/run-11/run-meta.json",
             "analysis": "results/run-11/analysis.json", "run8_sessions": "results/run-8/sessions.jsonl",
             "run10_sessions": "results/run-10/sessions.jsonl", "freeze_txt": "environment/a3/freeze.txt",
             "sweep": "cache/src/ucsd-salad__python-pbt-eval/mutation-testing/data/param_sweep_times_df.csv"}
RUN_A7 = "results/run-11"
RUN_A8 = "results/run-12"
RUN_A10 = "results/run-13"
SWEEP = "cache/src/ucsd-salad__python-pbt-eval/mutation-testing/data/param_sweep_times_df.csv"
IDN_TEST = "src/hyperlink/test/test_hypothesis.py::TestHypothesisStrategies::test_hostnames_idn"
RULE_THRESHOLD = 0.5


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()



def matches_recorded_input(path, expected):
    actual = sha256(path)  # Missing files fail here; never accept absence.
    if actual == expected:
        return True
    relative = os.path.relpath(path, PKG)
    pairs = load("RESULT_COPY_PROVENANCE.json")["entries"]
    pairs += [{"path": e["path"], "original_sha256": e["original_gzip_sha256"],
               "release_sha256": e["release_gzip_sha256"]}
              for e in load("RECEIPT_COPY_PROVENANCE.json")["entries"]]
    return any(e["path"] == relative and e["original_sha256"] == expected
               and e["release_sha256"] == actual for e in pairs)


def load(rel):
    with open(os.path.join(PKG, rel)) as f:
        return json.load(f)


def input_path(rel):
    """A validation input: absolute, in the package, or in the shared download cache two folders up."""
    cache_rel = rel.removeprefix("../../")
    if cache_rel.startswith("cache/src/") and os.environ.get("PBT_SOURCE_CACHE"):
        return os.path.join(os.environ["PBT_SOURCE_CACHE"], cache_rel[len("cache/src/"):])
    if rel == SWEEP and os.environ.get("PBT_SWEEP_CSV"):
        return os.environ["PBT_SWEEP_CSV"]
    if os.path.isabs(rel):
        return rel
    if rel.startswith("cache/") and not os.path.exists(os.path.join(PKG, rel)):
        return os.path.join(PKG, "..", "..", rel)
    return os.path.join(PKG, rel)


def checked_validations():
    names = sorted(f for f in os.listdir(os.path.join(PKG, "results")) if f.endswith("-validation.json"))
    assert names, "no validation results"
    superseded = {}
    disp = os.path.join(PKG, "results", "validation-disposition.json")
    if os.path.exists(disp):
        superseded = {d["record"]: d["superseded_by"] for d in load("results/validation-disposition.json")["superseded"]}
    used = []
    for name in names:
        if name in superseded:
            assert superseded[name] in names, f"{name} is superseded by a record that does not exist"
            continue
        rec = load(f"results/{name}")
        assert rec["passed"] is True, f"{name} did not pass"
        for rel, digest in rec["inputs"].items():
            if name == "amendment-10-validation.json" and rel == "receipts parsed":
                # the validator counts the run-13 session receipts plus the two analysis receipts
                n = len(os.listdir(os.path.join(PKG, "results/receipts/run-13")))
                assert n + 2 == digest, f"{rel} changed after {name}"
                continue
            if name == "amendment-8-validation.json" and rel == "receipts parsed":
                # the validator counts the run-12 and run-8 session receipts plus 2
                n = len(os.listdir(os.path.join(PKG, "results/receipts/run-12"))) + len(os.listdir(os.path.join(PKG, "results/receipts/run-8")))
                assert n + 2 == digest, f"{rel} changed after {name}"
                continue
            if name == "amendment-7-validation.json":
                # the validator counts the session receipts plus 2
                if rel == "receipts parsed":
                    assert load(f"{RUN_A7}/analysis.json")["sessions"] + 2 == digest, f"{rel} changed after {name}"
                else:
                    assert matches_recorded_input(input_path(A7_INPUTS[rel]), digest), f"{rel} changed after {name}"
                continue
            if name == "amendment-6-validation.json":
                if rel == "receipts parsed":
                    assert len(os.listdir(os.path.join(PKG, "results/receipts/run-10"))) == digest, f"{rel} changed after {name}"
                else:
                    assert matches_recorded_input(input_path(A6_INPUTS[rel]), digest), f"{rel} changed after {name}"
                continue
            if name == "amendment-5-validation.json":
                if rel == "receipts parsed":
                    assert len(os.listdir(os.path.join(PKG, "results/receipts/run-9"))) == digest, f"{rel} changed after {name}"
                else:
                    assert matches_recorded_input(input_path(A5_INPUTS[rel]), digest), f"{rel} changed after {name}"
                continue
            if rel in A4_INPUTS:
                assert matches_recorded_input(input_path(A4_INPUTS[rel]), digest), f"{rel} changed after {name}"
                continue
            if rel == "run8_receipts":
                assert len(os.listdir(os.path.join(PKG, "results/receipts/run-8"))) == digest, f"{rel} changed after {name}"
                continue
            if rel == "run7_replicate_receipts":
                n = sum(1 for f in os.listdir(os.path.join(PKG, "results/receipts/run-7")) if f.startswith("rep-"))
                assert n == digest, f"{rel} changed after {name}"
                continue
            if rel.endswith(" (count)"):  # a receipt folder recorded by its file count
                folder = os.path.join(PKG, rel[: -len(" (count)")])
                assert len(os.listdir(folder)) == digest, f"{rel} changed after {name}"
                continue
            path = input_path(rel)
            assert matches_recorded_input(path, digest), f"{rel} changed after {name}"
        used.append(name)
    return used, superseded


def project(data_inputs):
    base = load(f"{RUN}/baseline.json")
    prim = load(f"{RUN}/primary.json")
    sec = load(f"{RUN}/secondary.json")
    dec = load("results/run-3-decision.json")
    val = load("results/amendment-1-validation.json")
    dec5 = load(f"{RUN_FIXED}/decision.json")
    val2 = load("results/amendment-2-validation.json")
    a4v = load("results/amendment-4-validation.json")
    ep = prim["endpoint"]
    fig = {int(k): v for k, v in base["fig24_counts"].items() if int(k) > 0}
    rows = sorted(sec["per_project"], key=lambda r: r["project"])
    rule = sec["decision_rule"]
    return {
        "run": "run-3",
        "fig24": {"n": ep["found_by_horizon"], "points": [[k, fig[k]] for k in sorted(fig)]},
        "endpoint": {
            "cutoff": prim["cutoff"],
            "horizon": prim["horizon"],
            "n_projects": prim["n_projects"],
            "found_by_cutoff": ep["found_by_cutoff"],
            "found_by_horizon": ep["found_by_horizon"],
            "observed_additions": ep["observed_additions"],
            "models": {m: {"predicted_additions": v["predicted_additions"], "error_pp": v["error_pp"]} for m, v in ep["models"].items()},
        },
        "primary": {"point": dec["primary"]["point"], "ci95": dec["primary"]["ci95"], "B": dec["primary"]["B"], "decision": dec["primary"]["decision"]},
        "co_primary": {"ci95": dec["co_primary"]["ci95"], "half_width": dec["co_primary"]["half_width"]},
        "project_validator": {"d_ci95": val["recomputed"]["bootstrap"]["ci95"]["d_go"][:2], "B": val["recomputed"]["bootstrap"]["B"]},
        "fixed_cohort": {
            "run": "run-5",
            "label": dec5["label"],
            "primary": {k: dec5["primary"][k] for k in ("point", "ci95", "B", "seed", "decision")},
            "co_primary": {k: dec5["co_primary"][k] for k in ("ci95", "half_width", "reliable_for_action", "met")},
            "musa_okumoto_vs_sbg": {k: dec5["musa_okumoto_vs_sbg"][k] for k in ("point", "ci95", "decision")},
            "validator": {"d_ci95": val2["recomputed"]["stratified_bootstrap"]["ci95"]["d_go"][:2],
                          "B": val2["recomputed"]["stratified_bootstrap"]["B"]},
        },
        "amendment_3": amendment_3(),
        "amendment_4": amendment_4(),
        "amendment_5": amendment_5(),
        "amendment_6": amendment_6(),
        "amendment_7": amendment_7(),
        "amendment_8": amendment_8(),
        "amendment_10": amendment_10(),
        "projects": [{"project": r["project"], "found_by_100": r["found_by_100"], "observed_additions": r["observed_additions"],
                      "predicted_additions": r["predicted_additions"]} for r in rows],
        "rule": {"text": rule["rule"], "threshold": RULE_THRESHOLD, "n_projects": rule["n_projects"], "flagged": rule["flagged"],
                 "with_late_find": rule["with_late_find"], "agree": rule["agree"]},
        "validation": {"records": data_inputs,
                       "checks": [{"record": name, "ok": sum(1 for c in v["checks"] if c.get("ok")), "total": len(v["checks"])}
                                  for name, v in (("amendment-1-validation.json", val), ("amendment-2-validation.json", val2),
                                                  ("amendment-3-validation.json", load("results/amendment-3-validation.json")))]
                                  + [{"record": n, "ok": v["checks_passed"], "total": v["checks_total"]}
                                     for n, v in (("amendment-4-validation.json", a4v),
                                                  ("amendment-5-validation.json", load("results/amendment-5-validation.json")),
                                                  ("amendment-6-validation.json", load("results/amendment-6-validation.json")),
                                                  ("amendment-7-validation.json", load("results/amendment-7-validation.json")),
                                                  ("amendment-8-validation.json", load("results/amendment-8-validation.json")),
                                                  ("amendment-10-validation.json", load("results/amendment-10-validation.json")))]},
    }


def amendment_3():
    """The 20 database-free runs of hpack and hyperlink (sealed AMENDMENT-3 analysis) and the post hoc check of one test."""
    a3 = load(f"{RUN_A3}/analysis.json")
    idn = load("results/amendment-3-idn-check.json")
    rerun = load("results/amendment-3-rerun.json")
    a1, a4 = a3["A1_late_finds"], a3["A4_refit"]
    summ = a4["summary"]
    return {
        "run": "run-7",
        "complete_runs": a3["complete_runs"],
        "sessions": a3["sessions"],
        "identity": a3["identity"],
        "released": a1["released"],
        "released_position": a1["released_position"],
        "late": {"hpack": a1["late"]["hpack"]["values"], "hyperlink": a1["late"]["hyperlink"]["values"],
                 "total": a1["total_late"]["values"]},
        "per_id": {p: {k: v for k, v in a3["A2_per_id"][p].items() if k != "ids"} for p in ("hpack", "hyperlink")},
        "first_input": a3["A3_first_input"]["counts"],
        "refit": {"D": summ["D"]["values"], "sbg_error_pp": summ["sbg_error_pp"]["values"],
                  "musa_okumoto_error_pp": summ["musa_okumoto_error_pp"]["values"],
                  "runs_D_positive": a4["runs_D_positive"], "runs_sbg_within_3": a4["runs_sbg_within_3"],
                  "runs_mo_closer_than_sbg": a4["runs_mo_closer_than_sbg"], "labels": a4["labels"]},
        "idn": {"label": idn["label"], "test": idn["test"],
                "baseline_failures": [b["found_at"] for b in idn["baseline_failures_of_test"]],
                "hyperlink_late_without_test": idn["hyperlink_late_without_test_per_run"],
                "late_only_via_test_total": idn["summary"]["late_only_via_test_total_over_runs"],
                "late_total": idn["summary"]["late_total_over_runs"]},
        "rerun": {"matched": rerun["matched"]},
    }


def amendment_4():
    """test_hostnames_idn alone on unmutated hyperlink (400 sessions, run-8) and the refit without it (sealed AMENDMENT-4)."""
    a = load(f"{RUN_A4}/analysis.json")
    fig = load("results/amendment-4-fig24-check.json")
    rerun = load("results/amendment-4-rerun.json")
    e1, e2, e3, e4, s1 = (a[k] for k in ("E1_failure_rate", "E2_cause", "E3_refit_without_idn", "E4_late_finds_surviving",
                                          "S1_mutant_sessions_vs_unmutated"))
    rel = e3["released"]
    keep = ("observed_additions", "observed_share", "D", "D_musa_okumoto", "sbg_error_pp", "goel_okumoto_error_pp",
            "musa_okumoto_error_pp", "none_error_pp")
    ci = rel["bootstrap_sealed"]["ci95"]
    r7 = e3["run7"]
    return {
        "run": "run-8",
        "sessions": e1["sessions"], "sessions_ok": e1["sessions_ok"], "failures": e1["failures"],
        "rate": e1["rate"], "fail_within_100": e1["fail_within_100"], "fail_after_100_within_500": e1["fail_after_100_within_500"],
        "share_after_100": e1["share_of_failures_after_100"], "found_at_summary": e1["found_at_summary"],
        "found_at": sorted(f["found_at"] for f in e1["failure_input_index"]),
        "labels": e1["labels"],
        "cause": {"exception": e2["first_exception_counts"], "message": e2["first_message_counts"],
                  "bytes_min": e2["approx_ascii_bytes_min"], "bytes_max": e2["approx_ascii_bytes_max"]},
        "released": {"with_idn": {k: rel["with_idn"][k] for k in keep}, "without_idn": {k: rel["without_idn"][k] for k in keep},
                     "ci95": {k: [ci[k]["lo"], ci[k]["hi"]] for k in ("D", "D_musa_okumoto", "sbg_error_pp")},
                     "B": rel["bootstrap_sealed"]["B"], "labels": rel["labels_sealed_rules_B_sealed"]},
        "run7": {"sbg_error_pp": r7["summary"]["sbg_error_pp"]["values"], "D": r7["summary"]["D"]["values"],
                 "late": r7["summary"]["observed_additions"]["values"],
                 "runs_D_positive": r7["runs_D_positive"], "runs_sbg_within_3": r7["runs_sbg_within_3"],
                 "runs_mo_closer_than_sbg": r7["runs_mo_closer_than_sbg"]},
        "surviving": {"late": e4["released"]["late_finds"], "still_late": e4["released"]["still_late"],
                      "per_project": e4["released"]["per_project"], "share": e4["released"]["survive_share"]},
        "fig24_without_idn": dict(fig["without_idn"]["counts"]),
        "mutant_sessions": {k: s1[k] for k in ("ids", "sessions", "idn_failures", "rate", "difference", "difference_ci95")},
        "rerun": {"matched": rerun["matched"], "values": rerun["analysis"]["values_compared"]},
    }


def amendment_5():
    """Same-seed pairs of unmutated and mutant hyperlink for test_hostnames_idn (sealed AMENDMENT-5, run-9).

    One row per released late-only mutant: its location group, the pairs where both arms fail (all at the same input,
    since every pair of these ids is identical) and where neither fails, and its paired excess with the 95% interval.
    """
    a = load(f"{RUN_A5}/analysis.json")
    rerun = load("results/amendment-5-rerun.json")
    p1, pm = a["P1_late21"], a["per_mutant"]
    group_of = {i: g for g, v in a["S2_released_groups"].items() for i in v["ids"]}
    trace = load(f"{RUN_A6}/analysis.json")["T1_trace"]["per_id"]
    rows = []
    for i in p1["ids"]:
        m = pm[str(i)]
        assert m["identical_pairs"] == m["pairs_valid"] == m["a_both"] + m["d_neither"], f"id {i} has a differing pair"
        t = trace[str(i)]
        assert t["sessions"] == t["valid"] == t["same_as_run9"] == t["file_is_mutant"] and t["import_hit"] in (0, t["sessions"]), f"id {i} trace"
        line = "test" if t["test_hit"] else "import" if t["import_hit"] else "never"
        rows.append({"id": i, "group": group_of[i], "both": m["a_both"], "neither": m["d_neither"], "pairs": m["pairs_valid"],
                     "excess_pp": m["excess_pp"], "excess_ci95": m["excess_ci95"], "attributable": m["attributable"],
                     "line_ran": line, "trace_sessions": t["sessions"]})
    return {
        "run": "run-9",
        "late21": {k: p1[k] for k in ("n", "k", "label", "identical_pairs", "valid_pairs")},
        "all75": {k: a["P2_all75"][k] for k in ("n", "k", "identical_pairs", "valid_pairs")},
        "wt_rate": {k: a["S1_wt_rate"][k] for k in ("failed", "n", "rate_pct", "wilson95")},
        "rows": rows,
        "rerun": {"matched": rerun["matched"]},
    }


def amendment_6():
    """The unmutated-control audit of the other 22 PBTs of hpack and hyperlink (sealed AMENDMENT-6, run-10).

    One row per PBT: its unmutated failures over the audit sessions with the Wilson interval, and the released late
    finds it records (test_hostnames_idn from run-8 and AMENDMENT-5, the rest from the AMENDMENT-6 endpoint).
    """
    a = load(f"{RUN_A6}/analysis.json")
    a4 = load(f"{RUN_A4}/analysis.json")["E1_failure_rate"]
    late21 = load(f"{RUN_A5}/analysis.json")["P1_late21"]["n"]
    late_of = {r["test"]: r["late_finds"] for r in a["E_endpoint"]["per_test"]}
    rows = [{"project": "hyperlink", "test": "test_hostnames_idn", "run": "run-8", "failures": a4["failures"], "sessions": a4["sessions"],
             "wilson95": [round(a4["rate"]["lo"] * 100, 2), round(a4["rate"]["hi"] * 100, 2)], "late_finds": late21}]
    for proj in ("hyperlink", "hpack"):
        for full, t in sorted(a["A_audit"][proj]["tests"].items()):
            assert t["sessions"] == a["A_audit"][proj]["sessions"], f"{full} sessions"
            rows.append({"project": proj, "test": full.split("::")[-1], "run": "run-10", "failures": t["failures"], "sessions": t["sessions"],
                         "wilson95": t["wilson_95_pct"], "late_finds": late_of.get(full, 0)})
    e = a["E_endpoint"]
    assert sum(r["late_finds"] for r in rows) == late21 + e["of"], "late finds do not add up"
    c = a["T2_control"]
    return {
        "run": "run-10",
        "rows": rows,
        "endpoint": {k: e[k] for k in ("E", "of", "unrun")},
        "control": {"valid_pairs": c["valid_pairs"], "mutant_fails": c["mutant_fails"], "wt_fails": c["a_both"] + c["c_wt_only"],
                    "excess_pct": c["excess_pct"], "ci95_pct": c["ci95_pct"], "passes": c["passes"]},
        "trace": {k: a["T1_trace"][k] for k in ("sessions", "same_as_run9")} | {"late_only_21": a["T1_trace"]["late_only_21"]},
        "rerun": {"matched": load("results/amendment-6-rerun.json")["matched"]},
    }


def amendment_7():
    """Line reach of the 46 released late finds on unmutated code, and hpack's 22 on shared seeds (sealed AMENDMENT-7, run-11).

    Reach: per mutant id, where its mutated line ran over 100 unmutated sessions of the PBT that records it (during the
    test, only at import, or never), in three groups by that PBT. Pairs: per hpack id, its paired excess with the 95%
    interval and whether the sealed criterion attributes the find to the mutant.
    """
    a = load(f"{RUN_A7}/analysis.json")
    groups = {}
    for key, test in (("idn_21", "test_hostnames_idn"), ("decoded_3", "test_decoded_urls"), ("hpack_22", "test_ordering_applies_to_encoding")):
        g = a["reach"]["groups"][key]
        ids = [{"id": m["mutation"], "dynamic": m["dynamic"]} for m in a["reach"]["per_mutant"] if m["group"] == key]
        assert len(ids) == g["n"] and {c: sum(1 for i in ids if i["dynamic"] == c) for c in ("test", "import", "never")} == g["dynamic"], key
        groups[key] = {"test": test, "n": g["n"], "dynamic": g["dynamic"], "ids": ids}
    cov = {k.split("::")[-1]: {f: v[f] for f in ("sessions", "test_lines_covered", "test_lines_first_seen_in_second_half", "unmutated_failures")}
           for k, v in a["reach"]["coverage"].items()}
    pa = a["paired"]
    rows = sorted(({"id": int(i), "excess_pp": v["excess_pct"], "excess_ci95": v["ci95_pct"], "attributable": v["attributable"],
                    "mutant_only": v["b_mutant_only"], "pairs": v["valid_pairs"], "line_ran_in_test": v["trace"]["line_ran_in_test"]}
                   for i, v in pa["per_id"].items()), key=lambda r: (-r["excess_pp"], r["id"]))
    assert len(rows) == pa["ids"] and sum(r["attributable"] for r in rows) == pa["attributable"]
    c, rp = a["control"], a["repro"]
    return {
        "run": "run-11",
        "sessions": a["sessions"],
        "R": {k: a["R_primary"][k] for k in ("value", "of")},
        "groups": groups,
        "coverage": cov,
        "paired": {"ids": pa["ids"], "attributable": pa["attributable"], "unmutated_arm": pa["unmutated_arm"],
                   "line_ran_in_test_ids": pa["line_ran_in_test_ids"], "rows": rows},
        "control": {k: c[k] for k in ("sessions", "valid", "fails", "hits_test_min", "hits_test_positive", "same_as_run10", "passes")},
        "repro": {"run8_session": rp["run8_session"], "seed": rp["seed"], "stat": rp["run8_stat"],
                  "reruns_same": sum(1 for r in rp["reruns"] if r["same_stat"] and r["same_hostname"]), "reruns": len(rp["reruns"]),
                  "hostname_chars": rp["direct"]["hostname_chars"], "labels": len(rp["direct"]["labels"]), "idna": rp["direct"]["idna_version"]},
        "rerun": {"matched": load("results/amendment-7-rerun.json")["matched"], "controls_matched": load("results/amendment-7-rerun-controls.json")["matched"]},
    }


def amendment_8():
    """test_hostnames_idn with the fork's defaults, and chains of the 75 hyperlink mutants (sealed AMENDMENT-8, run-12),
    with AMENDMENT-9's corrected identity counts.

    Chains: per arm and chain, one code per mutant in released id order: k killed with a find index, r killed with no
    index (a replayed failure prints no statistics), - not killed. The released row uses the same codes from the sweep.
    """
    import csv
    a = load(f"{RUN_A8}/analysis.json")
    a9 = load("results/run-12-a9/analysis.json")
    with open(os.path.join(PKG, RUN_A8, "sessions.jsonl")) as f:
        rows = [json.loads(line) for line in f if line.strip()]
    with open(input_path(SWEEP), newline="") as f:
        rel_rows = [r for r in csv.DictReader(f) if r["filename"] == "hyperlink" and r["test"] == IDN_TEST]
    ids = sorted(int(r["mutation"]) for r in rel_rows)
    assert len(ids) == len(set(ids)) == a["released"]["mutants"], "released ids"

    def code(killed, indexed):
        return ("k" if indexed else "r") if killed else "-"

    released = {}
    for r in rel_rows:
        killed = r["status"] == "Killed"
        released[int(r["mutation"])] = code(killed, killed and r["foundidx"] not in ("", "None", "nan"))
    released = "".join(released[i] for i in ids)
    rel = a["released"]
    assert released.count("k") == rel["kills_with_index"] and released.count("r") == rel["kills_without_index"], "released codes"
    chains = {}
    for arm in ("seeded_nodb", "shareddb", "shareddb_reuse"):
        per = {}
        for r in rows:
            if r["arm"] != arm:
                continue
            ok = "error" not in r and not r.get("timed_out") and r.get("rc") in (0, 1)
            assert ok, f"{r['name']} not valid"
            per.setdefault(r["chain"], {})[r["position"]] = (r["mutation"], code(r["rc"] == 1, r.get("found_at") is not None))
        strips = []
        for c in sorted(per):
            cells = per[c]
            assert sorted(cells) == list(range(1, len(ids) + 1)) and [cells[p][0] for p in sorted(cells)] == ids, f"{arm} chain {c} order"
            strips.append("".join(cells[p][1] for p in sorted(cells)))
        s = a["chains"][arm]
        for strip, pc in zip(strips, s["per_chain"]):
            assert strip.count("k") + strip.count("r") == pc["kills"] and strip.count("r") == pc["kills_without_index"], f"{arm} chain counts"
        chains[arm] = {"strips": strips, "mean_kills": s["mean_kills"], "mean_kills_interval": s["mean_kills_interval"],
                       "kills": s["kills"], "kills_without_index": s["kills_without_index"], "found_at_1": s["found_at_1"]}
    a1, a3 = a["A1"], a["A3"]
    disp = load("results/amendment-8-rerun-disposition.json")
    return {
        "run": "run-12",
        "ids": ids,
        "default": {"sessions": a1["sessions"], "failures": a1["flake_failures"], "wilson": a1["wilson"], "label": a1["label"],
                    "within_100": a1["flake_within_100"], "causes": a["A2"],
                    "pairs": {k: a3[k] for k in ("pairs", "both", "default_only", "run8_only", "neither", "difference_newcombe")},
                    "identical_a9": a9["A3_identical_rc_and_statistics"], "identical_a8": a3["identical_rc_and_statistics"]},
        "chains": chains,
        "released": {"codes": released, "kills": rel["kills"], "kills_without_index": rel["kills_without_index"], "found_at_1": rel["found_at_1"]},
        "B1": {"a9": a9["B1"], "a8": a["B1"]},
        "B2": {k: a["B2"][k] for k in ("label", "reuse_mean_kills", "reuse_mean_kills_interval", "released_kills")},
        "rerun": {"matched": load("results/amendment-8-rerun.json")["matched"], "disposition": disp["disposition"]},
    }


def amendment_10():
    """test_hostnames_idn on unmutated hyperlink and its 75 mutants on 40 shared seeds under the fork's defaults
    (sealed AMENDMENT-10, run-13), with AMENDMENT-11's corrected label, identity counts and independent-seed reference.

    released: one code per mutant in released id order: k a test_hostnames_idn find, o killed by another test, - not
    killed. seeds: per seed j (1 to 40), the default arm's outcome for unmutated hyperlink, then each mutant in released
    id order: x the test failed, - it passed. reference: the Binomial(75, p) probabilities for 0 to 75 kills.
    """
    import csv
    import math
    a = load(f"{RUN_A10}/analysis.json")
    a11 = load("results/run-13-a11/analysis.json")
    e0, e1, e2 = a["E0"], a["E1"], a["E2"]
    with open(input_path(SWEEP), newline="") as f:
        rel_rows = [r for r in csv.DictReader(f) if r["filename"] == "hyperlink" and r["test"] == IDN_TEST]
    ids = sorted(int(r["mutation"]) for r in rel_rows)
    assert len(ids) == len(set(ids)) == e0["hyperlink"]["mutants"], "released ids"
    other = set(e0["hyperlink"]["killed_without_idn_find"])
    codes = {}
    for r in rel_rows:
        m = int(r["mutation"])
        killed = r["status"] == "Killed"
        indexed = r["foundidx"] not in ("", "None", "nan")
        assert not indexed or killed, f"{m} indexed but not killed"
        assert (killed and not indexed) == (m in other), f"{m} other-test kill"
        codes[m] = ("k" if indexed else "o") if killed else "-"
    released = "".join(codes[i] for i in ids)
    assert released.count("k") == e0["hyperlink"]["idn_finds"] and released.count("o") == len(other), "released codes"
    with open(os.path.join(PKG, RUN_A10, "sessions.jsonl")) as f:
        rows = [json.loads(line) for line in f if line.strip()]
    cell = {}
    for r in rows:
        if r["arm"] != "default":
            continue
        assert not r.get("timed_out") and r["rc"] in (0, 1), f"{r['name']} not valid"
        cell[(r["target"], r["j"])] = "x" if r["rc"] == 1 else "-"
    seeds = list(range(1, a["pairs_per_target"] + 1))
    targets = [0] + ids
    assert len(cell) == len(targets) * len(seeds), "default arm size"
    matrix = ["".join(cell[(t, j)] for t in targets) for j in seeds]
    assert sum(row[0] == "x" for row in matrix) == a["unmutated"]["default"]["failures"], "unmutated failures"
    for k, m in enumerate(ids, start=1):
        assert sum(row[k] == "x" for row in matrix) == a["per_mutant"][str(m)]["default"]["kills"], f"{m} kills"
    ref = a11["independent_seed_reference"]
    n, p = len(ids), ref["p"]
    assert abs(p - ref["failures"] / ref["sessions"]) < 1e-12, "reference p"
    pmf = [math.comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(n + 1)]
    cdf, lo, hi = 0.0, None, None
    for k, v in enumerate(pmf):
        cdf += v
        if lo is None and cdf >= 0.025:
            lo = k
        if hi is None and cdf >= 0.975:
            hi = k
    assert [lo, hi] == ref["binomial_central_95_at_p"], "central range"
    assert abs(sum(pmf[26:]) - ref["tail_at_least_26_at_p"]) < 1e-9 and abs(sum(pmf[30:]) - ref["tail_at_least_30_at_p"]) < 1e-9, "tails"
    ident = a11["identity"]
    return {
        "run": "run-13",
        "ids": ids,
        "released": {"codes": released, "kills": e0["hyperlink"]["killed"], "idn_finds": e0["hyperlink"]["idn_finds"],
                     "other_test_kills": sorted(other)},
        "csv": {"mutants": e0["csv_mutants"], "mixed": e0["csv_mutants_with_mixed_status"], "timeouts_raw": e0["raw_status_counts"]["bad_timeout"],
                "timeouts_in_csv": e0["timeouts_in_csv"], "label": e0["timeout_label"]},
        "seeds": {"arm": "default", "targets": len(targets), "rows": matrix, "unmutated_failures": a["unmutated"]["default"]["failures"]},
        "E1": {"label": e1["label"], "per_id": {k: {f: v[f] for f in ("valid", "kills", "signature_sessions", "signature_upper_one_sided_95")}
                                                for k, v in e1["per_id"].items()}},
        "E2": {"k_default": e2["expected_kills_default"], "k_override": e2["expected_kills_override"], "delta": e2["delta"],
               "delta_interval": e2["delta_interval"], "sealed_label": e2["label"], "label": a11["E2_corrected"]["label"]},
        "identity": {"default_vs_override": ident["default_vs_override_identical"], "mutants_all_identical": ident["default"]["mutants_all_identical"],
                     "sessions_identical": ident["default"]["sessions_identical"], "sessions": ident["default"]["sessions"]},
        "reference": {"p": p, "failures": ref["failures"], "sessions": ref["sessions"], "expected": ref["expected_kills"],
                      "expected_wilson": ref["expected_kills_wilson"], "central": ref["binomial_central_95_at_p"], "pmf": pmf,
                      "tail_26": ref["tail_at_least_26_at_p"], "tail_30": ref["tail_at_least_30_at_p"]},
        "chains_mean": e2["run12_seeded_nodb_mean_kills"], "chains_interval": e2["run12_seeded_nodb_interval"],
        "rerun": {"matched": load("results/amendment-10-rerun.json")["matched"]},
    }


def main():
    used, superseded = checked_validations()
    claims = load("claims.json")["claims"]
    data = {"schema": 1, "package_version": "1.0.0",
            "claims": [{k: c[k] for k in ("id", "text", "display_values")} for c in claims]}
    data.update(project(used))
    data["superseded"] = sorted(superseded)
    # every validation record, the superseded first one included, for the check ledger in the sources section
    names = ["extension-validation.json", "amendment-1-validation.json", "amendment-2-validation.json", "amendment-3-validation.json",
             "amendment-4-validation.json", "amendment-5-validation.json", "amendment-6-validation.json", "amendment-7-validation.json",
             "amendment-8-validation.json", "amendment-10-validation.json"]
    data["ledger"] = []
    for name in names:
        v = load(f"results/{name}")
        data["ledger"].append({"record": name, "passed": v["passed"], "ok": sum(1 for c in v["checks"] if c.get("ok", c.get("passed"))), "total": len(v["checks"]),
                               "rejected": sum(1 for t in v["corruption_tests"] if t.get("rejected")), "planted": len(v["corruption_tests"]),
                               "superseded": name in superseded})
    body = json.dumps(data, sort_keys=True)
    data["data_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, indent=1)
    print("wrote", os.path.relpath(OUT, PKG))


if __name__ == "__main__":
    main()
