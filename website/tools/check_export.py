"""Check a budget record downloaded from the site.

Usage: python3 website/tools/check_export.py <record.json> [--data website/dist/data.json]

Accepts the file only when its provenance ties it to the exact data.json the site loaded (same package version
and sha256, the hash recomputed from the file itself), every claim id exists, every project row equals the row in
data.json, and the rule outcome is recomputed from the threshold. Exit 0 on acceptance, 1 otherwise.
"""
import argparse
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DATA = [os.path.join(HERE, "..", "dist", "data.json"), os.path.join(HERE, "..", "public", "data.json")]


def outcome(row, threshold):
    flagged = row["predicted_additions"] >= threshold
    late = row["observed_additions"] > 0
    if flagged:
        return flagged, "flagged, late finds seen" if late else "flagged, no late find"
    return flagged, "not flagged, late finds missed" if late else "not flagged, no late find"


def check(record, data):
    if not isinstance(record, dict):
        return ["record must be a JSON object"]
    if not isinstance(data, dict):
        return ["data.json must be a JSON object"]
    if not isinstance(record.get("rule"), dict):
        return ["rule must be a JSON object"]
    projects = record.get("projects")
    if not isinstance(projects, list) or not all(isinstance(p, dict) for p in projects):
        return ["projects must be an array of project objects"]
    claim_ids = record.get("claim_ids")
    if not isinstance(claim_ids, list) or not all(isinstance(c, str) for c in claim_ids):
        return ["claim_ids must be an array of strings"]
    if not all(isinstance(p.get("project"), str) for p in projects):
        return ["each project must have a string project name"]
    problems = []
    body = {k: v for k, v in data.items() if k != "data_sha256"}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != data.get("data_sha256"):
        problems.append("data.json does not match its own data_sha256")
    if type(record.get("schema")) is not int or record["schema"] != 1:
        problems.append("schema is not 1")
    if record.get("record") != "pbt-budget-check":
        problems.append("not a budget record")
    if record.get("package_version") != data.get("package_version"):
        problems.append("package_version differs from data.json")
    if record.get("data_sha256") != data.get("data_sha256"):
        problems.append("data_sha256 differs from data.json")
    if record.get("run") != data.get("run"):
        problems.append("run differs from data.json")
    ids = {c["id"] for c in data["claims"]}
    claim_ids = record.get("claim_ids") or []
    if not claim_ids or any(c not in ids for c in claim_ids):
        problems.append(f"claim ids not all in data.json: {claim_ids}")
    rule = record.get("rule", {})
    if rule.get("threshold") != data["rule"]["threshold"] or rule.get("text") != data["rule"]["text"]:
        problems.append("rule differs from data.json")
    ep = data["endpoint"]
    want_cohort = {"found_by_100": ep["found_by_cutoff"], "found_by_500": ep["found_by_horizon"], "observed_additions": ep["observed_additions"]}
    if record.get("cohort") != want_cohort:
        problems.append("cohort totals differ from data.json")
    rows = {r["project"]: r for r in data["projects"]}
    projects = record.get("projects") or []
    if not 1 <= len(projects) <= 2:
        problems.append("a record holds one or two projects")
    for p in projects:
        src = rows.get(p.get("project"))
        if src is None:
            problems.append(f"unknown project {p.get('project')!r}")
            continue
        for key, skey in (("found_by_100", "found_by_100"), ("observed_additions", "observed_additions"), ("predicted_additions_sbg", "predicted_additions")):
            if p.get(key) != src[skey]:
                problems.append(f"{src['project']}: {key} {p.get(key)!r} != {src[skey]!r}")
        fr = p.get("fresh_runs")
        a3 = data.get("amendment_3", {})
        if src["project"] in ("hpack", "hyperlink"):
            want = {"run": a3.get("run"), "late_per_run": a3.get("late", {}).get(src["project"]),
                    "released_late": a3.get("released", {}).get(src["project"])}
            if src["project"] == "hyperlink":
                want["late_per_run_without_test_hostnames_idn"] = a3.get("idn", {}).get("hyperlink_late_without_test")
            if fr != want:
                problems.append(f"{src['project']}: fresh_runs differ from data.json amendment_3")
        elif fr is not None:
            problems.append(f"{src['project']}: has no fresh runs in data.json")
        flagged, label = outcome(src, data["rule"]["threshold"])
        if p.get("flagged") is not flagged or p.get("outcome") != label:
            problems.append(f"{src['project']}: rule outcome should be {label!r}")
    return problems


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("record")
    ap.add_argument("--data")
    args = ap.parse_args()
    data_path = args.data or next((p for p in DEFAULT_DATA if os.path.exists(p)), None)
    if not data_path:
        print("REJECT: no data.json found; build the site or pass --data")
        return 1
    try:
        with open(args.record) as f:
            record = json.load(f)
        with open(data_path) as f:
            data = json.load(f)
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        print(f"REJECT: unable to read JSON input ({type(error).__name__})")
        return 1
    problems = check(record, data)
    for p in problems:
        print("REJECT:", p)
    if not problems:
        names = ", ".join(p["project"] for p in record["projects"])
        print(f"ACCEPT: budget record for {names}, data sha256 {record['data_sha256'][:12]}, claims {', '.join(record['claim_ids'])}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
