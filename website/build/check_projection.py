"""Compare every field in dist/data.json back to claims.json and results/. Exit 1 on any difference."""
import hashlib
import json
import os
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DIST = os.path.join(os.path.dirname(__file__), "..", "dist", "data.json")
TOL = 1e-12


def load(rel):
    with open(os.path.join(PKG, rel)) as f:
        return json.load(f)


def same(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= TOL
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    return a == b


def main():
    data = json.load(open(DIST))
    problems = []
    claims = {c["id"]: c for c in load("claims.json")["claims"]}
    if {c["id"] for c in data["claims"]} != set(claims):
        problems.append("claim ids differ from claims.json")
    for c in data["claims"]:
        src = claims.get(c["id"])
        if not src or src["text"] != c["text"] or src["display_values"] != c["display_values"]:
            problems.append(f"claim {c['id']} differs from claims.json")

    base = load("results/run-3/baseline.json")
    prim = load("results/run-3/primary.json")
    sec = load("results/run-3/secondary.json")
    dec = load("results/run-3-decision.json")
    val = load("results/amendment-1-validation.json")
    ep = prim["endpoint"]

    def expect(name, got, want):
        if not same(got, want):
            problems.append(f"{name}: {got!r} != {want!r}")

    expect("fig24.n", data["fig24"]["n"], ep["found_by_horizon"])
    expect("fig24.points", data["fig24"]["points"], [[int(k), v] for k, v in sorted(base["fig24_counts"].items(), key=lambda kv: int(kv[0])) if int(k) > 0])
    for key in ("cutoff", "horizon", "n_projects"):
        expect(f"endpoint.{key}", data["endpoint"][key], prim[key])
    for key in ("found_by_cutoff", "found_by_horizon", "observed_additions"):
        expect(f"endpoint.{key}", data["endpoint"][key], ep[key])
    expect("endpoint.models keys", sorted(data["endpoint"]["models"]), sorted(ep["models"]))
    for m, v in data["endpoint"]["models"].items():
        for key in ("predicted_additions", "error_pp"):
            expect(f"endpoint.models.{m}.{key}", v[key], ep["models"][m][key])
    for key in ("point", "ci95", "B", "decision"):
        expect(f"primary.{key}", data["primary"][key], dec["primary"][key])
    for key in ("ci95", "half_width"):
        expect(f"co_primary.{key}", data["co_primary"][key], dec["co_primary"][key])
    src_rows = {r["project"]: r for r in sec["per_project"]}
    expect("projects count", len(data["projects"]), len(src_rows))
    for r in data["projects"]:
        s = src_rows.get(r["project"])
        if not s:
            problems.append(f"project {r['project']} not in results")
            continue
        for key in ("found_by_100", "observed_additions", "predicted_additions"):
            expect(f"projects.{r['project']}.{key}", r[key], s[key])
    rule = sec["decision_rule"]
    expect("rule.text", data["rule"]["text"], rule["rule"])
    for key in ("n_projects", "flagged", "with_late_find", "agree"):
        expect(f"rule.{key}", data["rule"][key], rule[key])
    flagged = [r for r in data["projects"] if r["predicted_additions"] >= data["rule"]["threshold"]]
    expect("rule.flagged recomputed", len(flagged), rule["flagged"])
    expect("rule.with_late_find recomputed", sum(1 for r in flagged if r["observed_additions"] > 0), rule["with_late_find"])
    dec5 = load("results/run-5/decision.json")
    val2 = load("results/amendment-2-validation.json")
    pv = data["project_validator"]
    expect("project_validator.d_ci95", pv["d_ci95"], val["recomputed"]["bootstrap"]["ci95"]["d_go"][:2])
    expect("project_validator.B", pv["B"], val["recomputed"]["bootstrap"]["B"])
    fc = data["fixed_cohort"]
    expect("fixed_cohort.label", fc["label"], dec5["label"])
    for key in ("point", "ci95", "B", "seed", "decision"):
        expect(f"fixed_cohort.primary.{key}", fc["primary"][key], dec5["primary"][key])
    for key in ("ci95", "half_width", "reliable_for_action", "met"):
        expect(f"fixed_cohort.co_primary.{key}", fc["co_primary"][key], dec5["co_primary"][key])
    for key in ("point", "ci95", "decision"):
        expect(f"fixed_cohort.musa_okumoto_vs_sbg.{key}", fc["musa_okumoto_vs_sbg"][key], dec5["musa_okumoto_vs_sbg"][key])
    sb = val2["recomputed"]["stratified_bootstrap"]
    expect("fixed_cohort.validator.d_ci95", fc["validator"]["d_ci95"], sb["ci95"]["d_go"][:2])
    expect("fixed_cohort.validator.B", fc["validator"]["B"], sb["B"])
    if abs(fc["primary"]["point"] - data["primary"]["point"]) > 1e-9:
        problems.append("fixed-cohort and project-cluster point estimates differ")
    a3 = load("results/run-7/analysis.json")
    idn = load("results/amendment-3-idn-check.json")
    val3 = load("results/amendment-3-validation.json")
    d3 = data["amendment_3"]
    a1, a4 = a3["A1_late_finds"], a3["A4_refit"]
    expect("amendment_3.complete_runs", d3["complete_runs"], a3["complete_runs"])
    expect("amendment_3.sessions", d3["sessions"], a3["sessions"])
    expect("amendment_3.identity", d3["identity"], a3["identity"])
    expect("amendment_3.released", d3["released"], a1["released"])
    expect("amendment_3.released_position", d3["released_position"], a1["released_position"])
    for p in ("hpack", "hyperlink"):
        expect(f"amendment_3.late.{p}", d3["late"][p], a1["late"][p]["values"])
        expect(f"amendment_3.per_id.{p}", d3["per_id"][p], {k: v for k, v in a3["A2_per_id"][p].items() if k != "ids"})
    expect("amendment_3.late.total", d3["late"]["total"], a1["total_late"]["values"])
    expect("amendment_3.late.total = hpack + hyperlink", d3["late"]["total"], [a + b for a, b in zip(d3["late"]["hpack"], d3["late"]["hyperlink"])])
    expect("amendment_3.first_input", d3["first_input"], a3["A3_first_input"]["counts"])
    for key in ("D", "sbg_error_pp", "musa_okumoto_error_pp"):
        expect(f"amendment_3.refit.{key}", d3["refit"][key], a4["summary"][key]["values"])
    for key in ("runs_D_positive", "runs_sbg_within_3", "runs_mo_closer_than_sbg", "labels"):
        expect(f"amendment_3.refit.{key}", d3["refit"][key], a4[key])
    expect("amendment_3.refit D > 0 recomputed", sum(1 for v in d3["refit"]["D"] if v > 0), a4["runs_D_positive"])
    expect("amendment_3.idn.baseline_failures", d3["idn"]["baseline_failures"], [b["found_at"] for b in idn["baseline_failures_of_test"]])
    expect("amendment_3.idn.hyperlink_late_without_test", d3["idn"]["hyperlink_late_without_test"], idn["hyperlink_late_without_test_per_run"])
    expect("amendment_3.idn.late_only_via_test_total", d3["idn"]["late_only_via_test_total"], idn["summary"]["late_only_via_test_total_over_runs"])
    expect("amendment_3.idn.late_total", d3["idn"]["late_total"], sum(d3["late"]["hyperlink"]))
    expect("amendment_3.rerun.matched", d3["rerun"]["matched"], load("results/amendment-3-rerun.json")["matched"])
    for c, (name, v) in zip(data["validation"]["checks"], (("amendment-1-validation.json", val), ("amendment-2-validation.json", val2), ("amendment-3-validation.json", val3))):
        expect(f"validation.{name}.record", c["record"], name)
        expect(f"validation.{name}.ok", c["ok"], sum(1 for x in v["checks"] if x.get("ok")))
        expect(f"validation.{name}.total", c["total"], len(v["checks"]))
        expect(f"validation.{name} passed", v["passed"], True)

    # AMENDMENT-4: every projected field against results/run-8/analysis.json, the Fig. 24 check and the rerun record
    d4 = data["amendment_4"]
    r8 = load("results/run-8/analysis.json")
    e1, e2, e3, e4, s1 = (r8[k] for k in ("E1_failure_rate", "E2_cause", "E3_refit_without_idn", "E4_late_finds_surviving",
                                           "S1_mutant_sessions_vs_unmutated"))
    for k in ("sessions", "sessions_ok", "failures", "labels"):
        expect(f"amendment_4.{k}", d4[k], e1[k])
    expect("amendment_4.rate", d4["rate"], e1["rate"])
    expect("amendment_4.fail_within_100", d4["fail_within_100"], e1["fail_within_100"])
    expect("amendment_4.fail_after_100_within_500", d4["fail_after_100_within_500"], e1["fail_after_100_within_500"])
    expect("amendment_4.share_after_100", d4["share_after_100"], e1["share_of_failures_after_100"])
    expect("amendment_4.found_at_summary", d4["found_at_summary"], e1["found_at_summary"])
    fa = sorted(f["found_at"] for f in e1["failure_input_index"])
    expect("amendment_4.found_at", d4["found_at"], fa)
    expect("amendment_4.found_at count = failures", len(d4["found_at"]), e1["failures"])
    expect("amendment_4.found_at within 100 recomputed", sum(1 for v in d4["found_at"] if v <= 100), e1["fail_within_100"]["k"])
    expect("amendment_4.found_at after 100 recomputed", sum(1 for v in d4["found_at"] if v > 100), e1["share_of_failures_after_100"]["k"])
    expect("amendment_4.cause", d4["cause"], {"exception": e2["first_exception_counts"], "message": e2["first_message_counts"],
                                              "bytes_min": e2["approx_ascii_bytes_min"], "bytes_max": e2["approx_ascii_bytes_max"]})
    rel = e3["released"]
    for side in ("with_idn", "without_idn"):
        for k, v in d4["released"][side].items():
            expect(f"amendment_4.released.{side}.{k}", v, rel[side][k])
    for k, v in d4["released"]["ci95"].items():
        expect(f"amendment_4.released.ci95.{k}", v, [rel["bootstrap_sealed"]["ci95"][k]["lo"], rel["bootstrap_sealed"]["ci95"][k]["hi"]])
    expect("amendment_4.released.B", d4["released"]["B"], rel["bootstrap_sealed"]["B"])
    expect("amendment_4.released.labels", d4["released"]["labels"], rel["labels_sealed_rules_B_sealed"])
    r7 = e3["run7"]
    for k, src in (("sbg_error_pp", "sbg_error_pp"), ("D", "D"), ("late", "observed_additions")):
        expect(f"amendment_4.run7.{k}", d4["run7"][k], r7["summary"][src]["values"])
    for k in ("runs_D_positive", "runs_sbg_within_3", "runs_mo_closer_than_sbg"):
        expect(f"amendment_4.run7.{k}", d4["run7"][k], r7[k])
    expect("amendment_4.run7 sBG within 3 recomputed", sum(1 for v in d4["run7"]["sbg_error_pp"] if abs(v) <= 3), r7["runs_sbg_within_3"])
    sv = e4["released"]
    expect("amendment_4.surviving", d4["surviving"], {"late": sv["late_finds"], "still_late": sv["still_late"],
                                                      "per_project": sv["per_project"], "share": sv["survive_share"]})
    fig = load("results/amendment-4-fig24-check.json")
    expect("amendment_4.fig24_without_idn", d4["fig24_without_idn"], fig["without_idn"]["counts"])
    expect("amendment_4.mutant_sessions", d4["mutant_sessions"], {k: s1[k] for k in d4["mutant_sessions"]})
    expect("amendment_4.mutant_sessions keys", sorted(d4["mutant_sessions"]), sorted(["ids", "sessions", "idn_failures", "rate", "difference", "difference_ci95"]))
    rr4 = load("results/amendment-4-rerun.json")
    expect("amendment_4.rerun", d4["rerun"], {"matched": rr4["matched"], "values": rr4["analysis"]["values_compared"]})
    val4 = load("results/amendment-4-validation.json")
    c4 = data["validation"]["checks"][3]
    expect("validation.amendment-4.record", c4["record"], "amendment-4-validation.json")
    expect("validation.amendment-4.ok", c4["ok"], sum(1 for x in val4["checks"] if x.get("passed")))
    expect("validation.amendment-4.total", c4["total"], len(val4["checks"]))
    expect("validation.amendment-4 passed", val4["passed"], True)

    val5 = load("results/amendment-5-validation.json")
    c5 = data["validation"]["checks"][4]
    expect("validation.amendment-5.record", c5["record"], "amendment-5-validation.json")
    expect("validation.amendment-5.ok", c5["ok"], sum(1 for x in val5["checks"] if x.get("passed")))
    expect("validation.amendment-5.total", c5["total"], len(val5["checks"]))
    expect("validation.amendment-5 passed", val5["passed"], True)

    # AMENDMENT-5: the pair matrix recounted from run-9's sessions, not from its analysis
    d5, a5 = data["amendment_5"], load("results/run-9/analysis.json")
    arms = {}
    with open(os.path.join(PKG, "results/run-9/sessions.jsonl")) as f:
        for line in f:
            r = json.loads(line)
            t = r["test"]
            arms[(r["mutation"], r["pair"], r["arm"])] = (r["rc"], t["totalcalls"], t["validcount"], t["foundidx"])
    expect("amendment_5 sessions", len(arms), 3000)
    late21 = a5["P1_late21"]["ids"]
    expect("amendment_5.rows ids", [r["id"] for r in d5["rows"]], late21)
    identical = 0
    for row in d5["rows"]:
        m, both, neither = row["id"], 0, 0
        for j in range(1, 21):
            wt, mu = arms[(m, j, "wt")], arms[(m, j, "mutant")]
            identical += wt == mu
            both += wt == mu and wt[0] == 1
            neither += wt == mu and wt[0] == 0
        expect(f"amendment_5.rows.{m}.both recounted", row["both"], both)
        expect(f"amendment_5.rows.{m}.neither recounted", row["neither"], neither)
        expect(f"amendment_5.rows.{m}.pairs", row["pairs"], 20)
        pm = a5["per_mutant"][str(m)]
        expect(f"amendment_5.rows.{m}.excess", [row["excess_pp"], row["excess_ci95"], row["attributable"]],
               [pm["excess_pp"], pm["excess_ci95"], pm["attributable"]])
        group = [g for g, v in a5["S2_released_groups"].items() if m in v["ids"]]
        expect(f"amendment_5.rows.{m}.group", [row["group"]], group)
    expect("amendment_5 identical pairs recounted", identical, a5["P1_late21"]["identical_pairs"])
    expect("amendment_5 both recounted", sum(r["both"] for r in d5["rows"]), 95)
    expect("amendment_5 neither recounted", sum(r["neither"] for r in d5["rows"]), 325)
    expect("amendment_5.late21", d5["late21"], {k: a5["P1_late21"][k] for k in d5["late21"]})
    expect("amendment_5.all75", d5["all75"], {k: a5["P2_all75"][k] for k in d5["all75"]})
    expect("amendment_5.wt_rate", d5["wt_rate"], {k: a5["S1_wt_rate"][k] for k in d5["wt_rate"]})
    expect("amendment_5 wt failures recounted", sum(1 for (m, j, arm), v in arms.items() if arm == "wt" and v[0] == 1), d5["wt_rate"]["failed"])
    expect("amendment_5.rerun", d5["rerun"], {"matched": load("results/amendment-5-rerun.json")["matched"]})

    # AMENDMENT-6: the audit rows recounted from run-10's sessions, the trace column from its trace sessions
    d6, a6 = data["amendment_6"], load("results/run-10/analysis.json")
    s10 = [json.loads(line) for line in open(os.path.join(PKG, "results/run-10/sessions.jsonl"))]
    expect("amendment_6 sessions", len(s10), 1234)
    fails, runs = {}, {}
    for r in s10:
        if r["phase"] != "audit":
            continue
        for t, v in r["tests"].items():
            key = (r["project"], t.split("::")[-1])
            runs[key] = runs.get(key, 0) + 1
            fails[key] = fails.get(key, 0) + (v["foundidx"] is not None)
    audited = [row for row in d6["rows"] if row["run"] == "run-10"]
    expect("amendment_6 audited PBTs", len(audited), 22)
    expect("amendment_6 audited keys", sorted((r["project"], r["test"]) for r in audited), sorted(runs))
    for row in audited:
        key = (row["project"], row["test"])
        expect(f"amendment_6.{row['test']}.failures recounted", row["failures"], fails[key])
        expect(f"amendment_6.{row['test']}.sessions recounted", row["sessions"], runs[key])
    idn = [row for row in d6["rows"] if row["run"] == "run-8"]
    e1 = load("results/run-8/analysis.json")["E1_failure_rate"]
    expect("amendment_6 test_hostnames_idn row", [(r["test"], r["failures"], r["sessions"], r["late_finds"]) for r in idn],
           [("test_hostnames_idn", e1["failures"], e1["sessions"], a5["P1_late21"]["n"])])
    late = {r["test"].split("::")[-1]: r["late_finds"] for r in a6["E_endpoint"]["per_test"]}
    expect("amendment_6 late finds per PBT", {r["test"]: r["late_finds"] for r in audited if r["late_finds"]}, late)
    expect("amendment_6 late finds total", sum(r["late_finds"] for r in d6["rows"]), 46)
    expect("amendment_6.endpoint", d6["endpoint"], {k: a6["E_endpoint"][k] for k in ("E", "of", "unrun")})
    expect("amendment_6 endpoint recounted", sum(1 for r in audited if r["late_finds"] and r["failures"]) and
           sum(r["late_finds"] for r in audited if r["failures"]), d6["endpoint"]["E"])
    ctl = [r for r in s10 if r["phase"] == "control"]
    mut = sum(1 for r in ctl if r["arm"] == "mutant" and r["rc"] == 1)
    wt = sum(1 for r in ctl if r["arm"] == "wt" and r["rc"] == 1)
    expect("amendment_6 control recounted", [d6["control"]["mutant_fails"], d6["control"]["wt_fails"]], [mut, wt])
    hits = {}
    for r in s10:
        if r["phase"] == "trace":
            h = hits.setdefault(r["mutation"], [0, 0, 0])
            h[0] += 1
            h[1] += r["trace"]["hits_import"] > 0
            h[2] += r["trace"]["hits_test"] > 0
    for row in d5["rows"]:
        n, imp, tst = hits[row["id"]]
        want = "test" if tst else "import" if imp == n else "never" if imp == 0 else "mixed"
        expect(f"amendment_5.rows.{row['id']}.line_ran recounted", [row["line_ran"], row["trace_sessions"]], [want, n])
    expect("amendment_6 trace column", {k: sum(1 for r in d5["rows"] if r["line_ran"] == k) for k in ("test", "import", "never")},
           {"test": a6["T1_trace"]["late_only_21"]["line_ran_in_test_any"], "import": a6["T1_trace"]["late_only_21"]["line_ran_at_import_any"],
            "never": a6["T1_trace"]["late_only_21"]["line_never_ran"]})
    expect("amendment_6.rerun", d6["rerun"], {"matched": load("results/amendment-6-rerun.json")["matched"]})

    # AMENDMENT-7: reach classes from the analysis's per-mutant session counts, the hpack pairs recounted from run-11's sessions
    d7, a7 = data["amendment_7"], load("results/run-11/analysis.json")
    s11 = [json.loads(line) for line in open(os.path.join(PKG, "results/run-11/sessions.jsonl"))]
    expect("amendment_7 sessions", [len(s11), d7["sessions"]], [1203, 1203])
    for key, g in d7["groups"].items():
        pm = {m["mutation"]: m for m in a7["reach"]["per_mutant"] if m["group"] == key}
        want = ["test" if pm[i]["test_sessions"] else "import" if pm[i]["import_sessions"] else "never" for i in [x["id"] for x in g["ids"]]]
        expect(f"amendment_7.groups.{key} classes recounted", [x["dynamic"] for x in g["ids"]], want)
        expect(f"amendment_7.groups.{key} ids", sorted(x["id"] for x in g["ids"]), sorted(pm))
    expect("amendment_7 group sizes", [d7["groups"][k]["n"] for k in ("idn_21", "decoded_3", "hpack_22")], [21, 3, 22])
    expect("amendment_7 idn_21 ids match AMENDMENT-5", sorted(x["id"] for x in d7["groups"]["idn_21"]["ids"]), sorted(a5["P1_late21"]["ids"]))
    expect("amendment_7.R recounted", d7["R"]["value"], sum(1 for x in d7["groups"]["idn_21"]["ids"] if x["dynamic"] == "test"))
    pairs = {}
    for r in s11:
        if r["phase"] == "paired":
            pairs.setdefault(r["mutation"], {}).setdefault(r["pair"], {})[r["arm"]] = r["rc"] == 1
    wt_fail = sum(v["wt"] for d in pairs.values() for v in d.values())
    expect("amendment_7 unmutated arm recounted", [wt_fail, sum(len(d) for d in pairs.values())],
           [d7["paired"]["unmutated_arm"]["failures"], d7["paired"]["unmutated_arm"]["sessions"]])
    for row in d7["paired"]["rows"]:
        d = pairs[row["id"]]
        expect(f"amendment_7.paired.{row['id']} recounted", [row["pairs"], row["mutant_only"]],
               [len(d), sum(1 for v in d.values() if v["mutant"] and not v["wt"])])
        expect(f"amendment_7.paired.{row['id']} excess", row["excess_pp"], round(100 * (sum(v["mutant"] for v in d.values()) - sum(v["wt"] for v in d.values())) / len(d), 1))
    expect("amendment_7 attributable", sum(r["attributable"] for r in d7["paired"]["rows"]), a7["paired"]["attributable"])
    expect("amendment_7 hpack ids match the reach group", sorted(r["id"] for r in d7["paired"]["rows"]), sorted(x["id"] for x in d7["groups"]["hpack_22"]["ids"]))
    ctl = [r for r in s11 if r["phase"] == "control"]
    expect("amendment_7 control recounted", [len(ctl), sum(r["rc"] == 1 for r in ctl), sum(r["trace"]["hits_test"] > 0 for r in ctl), min(r["trace"]["hits_test"] for r in ctl)],
           [d7["control"]["sessions"], d7["control"]["fails"], d7["control"]["hits_test_positive"], d7["control"]["hits_test_min"]])
    rep = [r for r in s11 if r["phase"] == "repro"]
    expect("amendment_7 repro recounted", sorted({(r["seed"], tuple(next(iter(r["tests"].values()))[k] for k in ("totalcalls", "validcount", "foundidx"))) for r in rep}),
           [(d7["repro"]["seed"], tuple(d7["repro"]["stat"]))])
    expect("amendment_7.rerun", d7["rerun"], {"matched": load("results/amendment-7-rerun.json")["matched"],
                                               "controls_matched": load("results/amendment-7-rerun-controls.json")["matched"]})

    # AMENDMENT-8 (run-12) recounted from its session rows, the released sweep and both analysis files
    d8, a8, a9 = data["amendment_8"], load("results/run-12/analysis.json"), load("results/run-12-a9/analysis.json")
    with open(os.path.join(PKG, "results/run-12/sessions.jsonl")) as f:
        s12 = [json.loads(line) for line in f if line.strip()]
    expect("amendment_8 sessions", len(s12), 2650)
    dflt = [r for r in s12 if r["arm"] == "default"]
    expect("amendment_8 default recounted", [len(dflt), sum(r["rc"] == 1 for r in dflt), sum(1 for r in dflt if r["rc"] == 1 and (r.get("found_at") or 999) <= 100)],
           [d8["default"]["sessions"], d8["default"]["failures"], d8["default"]["within_100"]])
    expect("amendment_8 default against the analysis", [d8["default"]["failures"], d8["default"]["wilson"], d8["default"]["label"]],
           [a8["A1"]["flake_failures"], a8["A1"]["wilson"], a8["A1"]["label"]])
    expect("amendment_8 identity (AMENDMENT-9)", [d8["default"]["identical_a9"], d8["B1"]["a9"]["identical"]], [a9["A3_identical_rc_and_statistics"], a9["B1"]["identical"]])
    import csv
    sweep = os.path.join(PKG, "..", "..", "cache/src/ucsd-salad__python-pbt-eval/mutation-testing/data/param_sweep_times_df.csv")
    if os.environ.get("PBT_SOURCE_CACHE"):
        sweep = os.path.join(os.environ["PBT_SOURCE_CACHE"], "ucsd-salad__python-pbt-eval/mutation-testing/data/param_sweep_times_df.csv")
    if os.environ.get("PBT_SWEEP_CSV"):
        sweep = os.environ["PBT_SWEEP_CSV"]
    with open(sweep, "rb") as input_file:
        assert hashlib.sha256(input_file.read()).hexdigest() == "466d767afe98e0addfcfd1c63f9273d624ddc6fbdb08fb6215080ba98ad8cea4", "released sweep hash mismatch"
    with open(sweep, newline="") as f:
        rel = {int(r["mutation"]): r for r in csv.DictReader(f) if r["filename"] == "hyperlink" and r["test"].endswith("::test_hostnames_idn")}
    expect("amendment_8 ids", d8["ids"], sorted(rel))
    want = "".join(("r" if rel[i]["foundidx"] in ("", "None", "nan") else "k") if rel[i]["status"] == "Killed" else "-" for i in sorted(rel))
    expect("amendment_8 released codes", d8["released"]["codes"], want)
    for arm in ("seeded_nodb", "shareddb", "shareddb_reuse"):
        rows = [r for r in s12 if r["arm"] == arm]
        strips = []
        for c in sorted({r["chain"] for r in rows}):
            cells = sorted((r for r in rows if r["chain"] == c), key=lambda r: r["position"])
            expect(f"amendment_8.{arm} chain {c} id order", [r["mutation"] for r in cells], d8["ids"])
            strips.append("".join(("k" if r.get("found_at") is not None else "r") if r["rc"] == 1 else "-" for r in cells))
        expect(f"amendment_8.{arm} strips", d8["chains"][arm]["strips"], strips)
        expect(f"amendment_8.{arm} mean kills", [d8["chains"][arm]["mean_kills"], d8["chains"][arm]["mean_kills_interval"]],
               [a8["chains"][arm]["mean_kills"], a8["chains"][arm]["mean_kills_interval"]])
    expect("amendment_8 default-phase chains match their fresh-database pairs", d8["chains"]["shareddb"]["strips"], d8["chains"]["seeded_nodb"]["strips"])
    expect("amendment_8.rerun", d8["rerun"], {"matched": load("results/amendment-8-rerun.json")["matched"],
                                               "disposition": load("results/amendment-8-rerun-disposition.json")["disposition"]})

    # AMENDMENT-10 and AMENDMENT-11: recount the released row, the seed matrix and the binomial reference from source
    d10, a10, a11 = data["amendment_10"], load("results/run-13/analysis.json"), load("results/run-13-a11/analysis.json")
    expect("amendment_10 ids", d10["ids"], sorted(rel))
    want10 = "".join(("o" if rel[i]["foundidx"] in ("", "None", "nan") else "k") if rel[i]["status"] == "Killed" else "-" for i in sorted(rel))
    expect("amendment_10 released codes", d10["released"]["codes"], want10)
    expect("amendment_10 released counts", [d10["released"]["kills"], d10["released"]["idn_finds"], d10["released"]["other_test_kills"]],
           [a10["E0"]["hyperlink"]["killed"], a10["E0"]["hyperlink"]["idn_finds"], a10["E0"]["hyperlink"]["killed_without_idn_find"]])
    expect("amendment_10 other-test kills are the no-index ids", sorted(i for i in sorted(rel) if want10[sorted(rel).index(i)] == "o"), d10["released"]["other_test_kills"])
    with open(os.path.join(PKG, "results/run-13/sessions.jsonl")) as f:
        s13 = [json.loads(line) for line in f if line.strip()]
    expect("amendment_10 sessions", len(s13), 6105)
    dflt10 = {(r["target"], r["j"]): r["rc"] for r in s13 if r["arm"] == "default"}
    over10 = {(r["target"], r["j"]): r["rc"] for r in s13 if r["arm"] == "override"}
    rows10 = ["".join("x" if dflt10[(t, j)] == 1 else "-" for t in [0] + d10["ids"]) for j in range(1, 41)]
    expect("amendment_10 seed matrix", d10["seeds"]["rows"], rows10)
    expect("amendment_10 override arm has the same exit codes", sorted(over10.items()), sorted(dflt10.items()))
    expect("amendment_10 unmutated failures", d10["seeds"]["unmutated_failures"], sum(r[0] == "x" for r in rows10))
    expect("amendment_10 E1", [d10["E1"]["label"], {k: v["kills"] for k, v in d10["E1"]["per_id"].items()}, {k: v["signature_sessions"] for k, v in d10["E1"]["per_id"].items()}],
           [a10["E1"]["label"], {k: v["kills"] for k, v in a10["E1"]["per_id"].items()}, {k: v["signature_sessions"] for k, v in a10["E1"]["per_id"].items()}])
    for k, m in enumerate(d10["ids"], start=1):
        if str(m) in d10["E1"]["per_id"]:
            expect(f"amendment_10 E1 kills {m} recounted", sum(r[k] == "x" for r in rows10), d10["E1"]["per_id"][str(m)]["kills"])
    expect("amendment_10 E2", [d10["E2"]["k_default"], d10["E2"]["delta"], d10["E2"]["sealed_label"], d10["E2"]["label"]],
           [a10["E2"]["expected_kills_default"], a10["E2"]["delta"], a10["E2"]["label"], a11["E2_corrected"]["label"]])
    expect("amendment_10 K is 75 times the per-seed kill share", d10["E2"]["k_default"], sum(r[1:].count("x") for r in rows10) / 40)
    ref = a11["independent_seed_reference"]
    from math import comb
    p10 = ref["failures"] / ref["sessions"]
    expect("amendment_10 reference p", d10["reference"]["p"], p10)
    pmf10 = [comb(75, k) * p10 ** k * (1 - p10) ** (75 - k) for k in range(76)]
    if len(d10["reference"]["pmf"]) != 76 or max(abs(x - y) for x, y in zip(d10["reference"]["pmf"], pmf10)) > 1e-12:
        problems.append("amendment_10 reference pmf differs from Binomial(75, 97/400)")
    expect("amendment_10 reference against AMENDMENT-11", [d10["reference"]["expected"], d10["reference"]["central"], d10["reference"]["tail_26"], d10["reference"]["tail_30"]],
           [ref["expected_kills"], ref["binomial_central_95_at_p"], ref["tail_at_least_26_at_p"], ref["tail_at_least_30_at_p"]])
    expect("amendment_10 identity", [d10["identity"]["default_vs_override"], d10["identity"]["mutants_all_identical"]],
           [a11["identity"]["default_vs_override_identical"], a11["identity"]["default"]["mutants_all_identical"]])
    expect("amendment_10 chains", [d10["chains_mean"], d10["chains_interval"]], [a8["chains"]["seeded_nodb"]["mean_kills"], a8["chains"]["seeded_nodb"]["mean_kills_interval"]])
    expect("amendment_10.rerun", d10["rerun"], {"matched": load("results/amendment-10-rerun.json")["matched"]})

    expect("validation.checks count", len(data["validation"]["checks"]), 9)
    for row in data["ledger"]:
        v = load(f"results/{row['record']}")
        expect(f"ledger.{row['record']}.passed", row["passed"], v["passed"])
        expect(f"ledger.{row['record']}.ok", row["ok"], sum(1 for c in v["checks"] if c.get("ok", c.get("passed"))))
        expect(f"ledger.{row['record']}.total", row["total"], len(v["checks"]))
        expect(f"ledger.{row['record']}.rejected", row["rejected"], sum(1 for t in v["corruption_tests"] if t.get("rejected")))
        expect(f"ledger.{row['record']}.planted", row["planted"], len(v["corruption_tests"]))
    expect("ledger records", [r["record"] for r in data["ledger"]], ["extension-validation.json", "amendment-1-validation.json", "amendment-2-validation.json", "amendment-3-validation.json", "amendment-4-validation.json", "amendment-5-validation.json", "amendment-6-validation.json", "amendment-7-validation.json", "amendment-8-validation.json", "amendment-10-validation.json"])
    body = {k: v for k, v in data.items() if k != "data_sha256"}
    expect("data_sha256", data["data_sha256"], hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest())

    for p in problems:
        print("FAIL", p)
    print("projection check", "FAIL" if problems else "PASS")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
