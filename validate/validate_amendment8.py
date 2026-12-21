"""Second implementation for AMENDMENT-8 and AMENDMENT-9 (run-12). Imports nothing from src/ or scripts/.

Inputs: the 2,650 run-12 session receipts (own parse of the pytest stdout: statistics block, causes from the
traceback's E lines, the reuse-phase replay block, seed flag, plugins, node id, hashed input files),
results/run-12/sessions.jsonl, run-meta.json, run-end.json, analysis.json, results/run-12-a9/analysis.json, the
run-8 sessions and receipts, the released sweep CSV, results/amendment-5-mutant-locations.json,
results/amendment-8-run.json, the analysis receipts and AMENDMENT-8.md and AMENDMENT-9.md's definitions.

Recomputes A1, A2, A3 (with its own run-8 failure reading and its own Newcombe method 10 interval), the identity
counts under both definitions (AMENDMENT-8's sealed one, which includes wall-clock time, and AMENDMENT-9's), B1, the
per-chain summaries, its own chain bootstrap (own resampling stream and quantile rule) for B2, and the released
values. Checks seals, seeds, the chain design (released id order, positions, database growth), mutant hashes
(regenerated with validate/a3_mutant_driver.py in the pinned venv) and file hashes, then plants corruptions in
copies of the inputs and checks that each is rejected.

Usage: environment/.venv/bin/python -B validate/validate_amendment8.py --out results/amendment-8-validation.json
"""
import argparse
import copy
import csv
import gzip
import hashlib
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.path.abspath(os.path.join(PKG, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "toolkit"))
from prt import integrity  # noqa: E402

RES = os.path.join(PKG, "results")
RUN12, RUN12A9, RUN8 = (os.path.join(RES, r) for r in ("run-12", "run-12-a9", "run-8"))
CACHE = os.path.join(ROOT, "cache", "src")
SWEEP = os.path.join(CACHE, "ucsd-salad__python-pbt-eval", "mutation-testing", "data", "param_sweep_times_df.csv")
TREE = os.path.join(CACHE, "python-hyper__hyperlink@ec7d1726")
A3_PY = os.path.join(PKG, "environment", "a3", ".venv", "bin", "python")
IDN = "src/hyperlink/test/test_hypothesis.py::TestHypothesisStrategies::test_hostnames_idn"
TEST_FILE = IDN.split("::")[0]
SEALS = ["results/freeze.json", "results/freeze-amendment-1.json", "results/freeze-amendment-2.json",
         "results/freeze-amendment-3.json", "results/freeze-amendment-3-analysis.json", "results/freeze-amendment-4.json",
         "results/freeze-amendment-5.json", "results/freeze-amendment-6.json", "results/freeze-amendment-7.json",
         "results/freeze-amendment-8.json", "results/freeze-amendment-9.json"]
ARMS = ("seeded_nodb", "shareddb", "shareddb_reuse")
N_DEFAULT, N_CHAINS, N_IDS = 400, 10, 75
B_OWN, OWN_STREAM = 10000, 20261212
TOL_CI = 0.01          # points, Wilson and Newcombe
TOL_KILLS, TOL_SHARE = 0.5, 2.0   # AMENDMENT-8 "Validation scope": kills, points
Z = 1.959963984540054
BLOCK = re.compile(r"^\|{8}$")
CAUSE_RE = {"Domain too long": re.compile(r"^E\s+.*IDNAError: Domain too long", re.M),
            "FailedHealthCheck": re.compile(r"^E\s+.*FailedHealthCheck", re.M),
            "DeadlineExceeded": re.compile(r"^E\s+.*DeadlineExceeded", re.M),
            "Flaky": re.compile(r"^E\s+.*Flaky", re.M)}
REPLAY = re.compile(r"during reuse phase.*?\n\s*- 0 passing examples, 1 failing examples", re.S)


# own statistics

def wilson(k, n):
    p = k / n
    den = 1 + Z * Z / n
    mid = (p + Z * Z / (2 * n)) / den
    half = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / den
    return max(0.0, mid - half), min(1.0, mid + half)


def newcombe_paired(a, b, c, d):
    """Newcombe (1998) method 10 for p_default - p_run8, in points; a both, b default only, c run-8 only, d neither."""
    n = a + b + c + d
    p1, p2 = (a + b) / n, (a + c) / n
    l1, u1 = wilson(a + b, n)
    l2, u2 = wilson(a + c, n)
    den = (a + b) * (c + d) * (a + c) * (b + d)
    num = a * d - b * c
    if num > 0:
        num = max(num - n / 2, 0)
    phi = num / math.sqrt(den) if den else 0.0
    th = p1 - p2
    lo = th - math.sqrt(max((p1 - l1) ** 2 - 2 * phi * (p1 - l1) * (u2 - p2) + (u2 - p2) ** 2, 0))
    hi = th + math.sqrt(max((p2 - l2) ** 2 - 2 * phi * (p2 - l2) * (u1 - p1) + (u1 - p1) ** 2, 0))
    return 100 * th, 100 * lo, 100 * hi


def seed_of(text):
    return int(hashlib.sha256(text.encode()).hexdigest()[:12], 16)


def own_boot(per):
    """Resample the 10 chains with replacement; nearest-rank 2.5% and 97.5% quantiles (ceil(q * B))."""
    rng = random.Random(OWN_STREAM)
    n = len(per)
    means, shares = [], []
    for _ in range(B_OWN):
        idx = [rng.randrange(n) for _ in range(n)]
        k = sum(per[i]["kills"] for i in idx)
        means.append(k / n)
        shares.append(sum(per[i]["kills_without_index"] for i in idx) / k if k else 0.0)
    means.sort()
    shares.sort()
    lo, hi = math.ceil(0.025 * B_OWN) - 1, math.ceil(0.975 * B_OWN) - 1
    return (means[lo], means[hi]), (shares[lo], shares[hi])


# loading

def jsonl(path):
    with open(path) as f:
        return [json.loads(x) for x in f if x.strip()]


def parse_stats(stdout):
    out, cur = {}, None
    for line in stdout.splitlines():
        s = line.strip()
        if BLOCK.match(s):
            if cur and "node" in cur:
                out[cur["node"]] = cur["vals"]
            cur = {"vals": {}}
            continue
        if cur is None:
            continue
        if "node" not in cur:
            if s:
                cur["node"] = s
            continue
        key, sep, val = s.partition(":")
        if sep and key in ("bbbtotalex", "bbbtotalvalid", "bbbfirstbug"):
            cur["vals"][key] = None if val == "None" else int(val)
    return {n: {"totalcalls": v.get("bbbtotalex"), "validcount": v.get("bbbtotalvalid"), "foundidx": v.get("bbbfirstbug")}
            for n, v in out.items() if "bbbtotalex" in v}


def load_receipt(path):
    with gzip.open(os.path.join(PKG, path)) as f:
        rc = json.load(f)
    files = {}
    for p, digest in rc["input_sha256"].items():
        m = re.search(r"/hyperlink/((?:src)/.*)$", p)
        files[m.group(1) if m else p] = digest
    cmd, out = rc["cmd"], rc["stdout"]
    return {"stats": parse_stats(out).get(IDN), "rc": rc["returncode"], "timed_out": rc["timed_out"],
            "causes": sorted(k for k, r in CAUSE_RE.items() if r.search(out)),
            "replay": bool(REPLAY.search(out)),
            "seed": next((int(a.split("=", 1)[1]) for a in cmd if a.startswith("--hypothesis-seed=")), None),
            "nodes": [a for a in cmd if "::" in a], "profile_a8": "a8_profile" in cmd, "profile_a3": "a3_profile" in cmd,
            "no_cache": "no:cacheprovider" in cmd, "files": files}


def load_sweep():
    rows = []
    with open(SWEEP, newline="") as f:
        for r in csv.DictReader(f):
            if r["filename"] == "hyperlink" and r["test"].strip() == IDN:
                fi = r["foundidx"].strip()
                rows.append({"mutation": int(r["mutation"].strip()), "status": r["status"].strip(),
                             "found_at": None if fi in ("None", "", "nan") else int(float(fi)) + 1})
    return rows


def regenerate_mutants(locs):
    """Write each of the 75 mutants with the mutmut fork in the pinned venv; return {id: sha256}."""
    out = {}
    tmp = tempfile.mkdtemp(prefix="a8-val-")
    try:
        for m in locs:
            d = os.path.join(tmp, str(m["mutation"]))
            os.makedirs(os.path.join(d, os.path.dirname(m["file"])))
            shutil.copyfile(os.path.join(TREE, m["file"]), os.path.join(d, m["file"]))
            p = subprocess.run([A3_PY, "-B", os.path.join(PKG, "validate", "a3_mutant_driver.py"), d, m["file"], str(m["local"])],
                               capture_output=True, text=True, env={"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"})
            out[m["mutation"]] = json.loads(p.stdout)["sha256"] if p.returncode == 0 else None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return out


def load_state():
    st = {"rows": jsonl(os.path.join(RUN12, "sessions.jsonl")),
          "meta": json.load(open(os.path.join(RUN12, "run-meta.json"))),
          "end": json.load(open(os.path.join(RUN12, "run-end.json"))),
          "an": json.load(open(os.path.join(RUN12, "analysis.json"))),
          "an9": json.load(open(os.path.join(RUN12A9, "analysis.json"))),
          "record": json.load(open(os.path.join(RES, "amendment-8-run.json"))),
          "run8": jsonl(os.path.join(RUN8, "sessions.jsonl")),
          "sweep": load_sweep(),
          "locs": json.load(open(os.path.join(RES, "amendment-5-mutant-locations.json")))}
    st["receipts"] = {r["name"]: load_receipt(r["receipt"]) for r in st["rows"]}
    st["receipts8"] = {r["name"]: load_receipt(r["receipt"]) for r in st["run8"]}
    st["receipt_files"] = sorted(os.listdir(os.path.join(RES, "receipts", "run-12")))
    st["tree_test_sha"] = integrity.sha256_file(os.path.join(TREE, TEST_FILE))
    an_rc = {}
    for name in ("run-12-analysis", "run-12-a9-analysis"):
        with gzip.open(os.path.join(RES, "receipts", name + ".json.gz")) as f:
            an_rc[name] = json.load(f)
    st["an_receipts"] = an_rc
    st["sha_now"] = {os.path.join(PKG, p): integrity.sha256_file(os.path.join(PKG, p))
                     for p in ("results/run-12/sessions.jsonl", "results/run-12/run-meta.json", "results/run-8/sessions.jsonl",
                               "results/freeze-amendment-8.json", "results/freeze-amendment-9.json")}
    st["sha"] = {os.path.relpath(p, PKG): h for p, h in st["sha_now"].items()}
    for p in ("results/run-12/run-end.json", "results/run-12/analysis.json", "results/run-12-a9/analysis.json",
              "results/amendment-8-run.json", "results/amendment-5-mutant-locations.json"):
        st["sha"][p] = integrity.sha256_file(os.path.join(PKG, p))
    st["sha"][os.path.relpath(SWEEP, ROOT)] = integrity.sha256_file(SWEEP)
    st["regen"] = regenerate_mutants(st["locs"]["mutants"])
    return st


# recomputation

def valid(r):
    return "error" not in r and not r.get("timed_out") and r.get("rc") in (0, 1)


def stat3(t):
    return None if t is None else (t.get("totalcalls"), t.get("validcount"), t.get("foundidx"))


def same_a9(r, s):
    return r.get("rc") == s.get("rc") and stat3(r.get("test")) == stat3(s.get("test"))


def same_a8_sealed(r, s):
    return r.get("rc") == s.get("rc") and r.get("test") == s.get("test")


def chain_per(rows):
    per = []
    for c in sorted({r["chain"] for r in rows}):
        rs = sorted((r for r in rows if r["chain"] == c), key=lambda r: r["position"])
        kills = [r for r in rs if valid(r) and r["rc"] == 1]
        first = min((r["position"] for r in kills), default=None)
        after = [r for r in kills if first is not None and r["position"] > first]
        widx = [r for r in kills if r.get("found_at") is not None]
        per.append({"chain": c, "sessions": len(rs), "valid": sum(valid(r) for r in rs), "kills": len(kills),
                    "kills_with_index": len(widx), "kills_without_index": len(kills) - len(widx),
                    "found_at_1": sum(r["found_at"] == 1 for r in widx), "first_kill_position": first,
                    "kills_after_first": len(after),
                    "without_index_after_first": sum(r.get("found_at") is None for r in after),
                    "domain_too_long_kills": sum("Domain too long" in r.get("causes", []) for r in kills)})
    return per


def recompute(st):
    rows = st["rows"]
    rel = st["sweep"]
    killed = [r for r in rel if r["status"] == "Killed"]
    idx = sorted(r["found_at"] for r in killed if r["found_at"] is not None)
    released = {"mutants": len(rel), "kills": len(killed), "kills_with_index": len(idx),
                "kills_without_index": len(killed) - len(idx), "found_at_1": sum(x == 1 for x in idx),
                "kills_wilson": wilson(len(killed), len(rel)),
                "without_index_share_wilson": wilson(len(killed) - len(idx), len(killed)),
                "found_at_min": idx[0] if idx else None, "found_at_sorted": idx}
    d = sorted((r for r in rows if r["arm"] == "default"), key=lambda r: r["index"])
    dv = [r for r in d if valid(r)]
    rcpt = st["receipts"]
    flake = [r for r in dv if rcpt[r["name"]]["rc"] == 1 and "Domain too long" in rcpt[r["name"]]["causes"]]
    fail = [r for r in dv if rcpt[r["name"]]["rc"] == 1]
    hc = [r for r in fail if r not in flake and "FailedHealthCheck" in rcpt[r["name"]]["causes"]]
    dl = [r for r in fail if r not in flake and r not in hc
          and ({"DeadlineExceeded", "Flaky"} & set(rcpt[r["name"]]["causes"]))]
    fa = sorted(rcpt[r["name"]]["stats"]["foundidx"] + 1 for r in flake
                if rcpt[r["name"]]["stats"] and rcpt[r["name"]]["stats"]["foundidx"] is not None)
    w = wilson(len(flake), len(dv))
    A1 = {"sessions": len(d), "valid": len(dv), "not_valid": len(d) - len(dv), "flake_failures": len(flake),
          "rate": len(flake) / len(dv), "wilson": w,
          "label": "survives the study's overrides" if w[0] >= 0.05 else "does not survive",
          "flake_found_at": fa, "flake_within_100": sum(x <= 100 for x in fa),
          "flake_without_index": len(flake) - len(fa), "missing_stats": sum(rcpt[r["name"]]["stats"] is None for r in dv)}
    A2 = {"pass": sum(rcpt[r["name"]]["rc"] == 0 for r in dv), "domain_too_long": len(flake),
          "health_check_no_domain": len(hc), "deadline_or_flaky_no_domain": len(dl),
          "other_failure": len(fail) - len(flake) - len(hc) - len(dl)}
    r8 = {r["index"]: r for r in st["run8"]}
    a = b = c = dd = 0
    ident_a9 = ident_a8 = 0
    seed_pairs_ok = True
    run8_readings_agree = True
    for r in dv:
        o = r8.get(r["index"])
        if o is None or o["seed"] != r["seed"]:
            seed_pairs_ok = False
            continue
        o_rc = st["receipts8"][o["name"]]
        old = o_rc["rc"] == 1 and "Domain too long" in o_rc["causes"]
        run8_readings_agree &= old == (o.get("found_at") is not None)
        new = r in flake
        a += new and old
        b += new and not old
        c += old and not new
        dd += (not new) and (not old)
        ident_a9 += same_a9(r, o)
        ident_a8 += same_a8_sealed(r, o)
    A3 = {"pairs": a + b + c + dd, "both": a, "default_only": b, "run8_only": c, "neither": dd, "run8_failures": a + c,
          "newcombe_pp": newcombe_paired(a, b, c, dd), "identical_a8_sealed": ident_a8, "identical_a9": ident_a9,
          "seed_pairs_ok": seed_pairs_ok, "run8_readings_agree": run8_readings_agree}
    chains = {}
    for arm in ARMS:
        per = chain_per([r for r in rows if r["arm"] == arm])
        k = sum(x["kills"] for x in per)
        mi, si = own_boot(per)
        chains[arm] = {"per_chain": per, "chains": len(per), "valid": sum(x["valid"] for x in per),
                       "sessions": sum(x["sessions"] for x in per), "kills": k, "mean_kills": k / len(per),
                       "own_mean_kills_interval": mi,
                       "kills_without_index": sum(x["kills_without_index"] for x in per),
                       "without_index_share": sum(x["kills_without_index"] for x in per) / k if k else None,
                       "own_without_index_share_interval": si, "found_at_1": sum(x["found_at_1"] for x in per),
                       "kills_after_first": sum(x["kills_after_first"] for x in per),
                       "without_index_after_first": sum(x["without_index_after_first"] for x in per)}
    nodb = {(r["chain"], r["mutation"]): r for r in rows if r["arm"] == "seeded_nodb"}
    pairs = [(r, nodb.get((r["chain"], r["mutation"]))) for r in rows if r["arm"] == "shareddb"]
    pairs = [(r, s) for r, s in pairs if s is not None]
    bv = [(r, s) for r, s in pairs if valid(r) and valid(s)]
    B1 = {"pairs": len(pairs), "both_valid": len(bv), "identical_a8_sealed": sum(same_a8_sealed(r, s) for r, s in bv),
          "identical_a9": sum(same_a9(r, s) for r, s in bv)}
    B1["label_a9"] = ("database inert under the fork's default phases" if bv and B1["identical_a9"] == len(bv)
                      else "database changes outcomes")
    B1["label_a8_sealed"] = ("database inert under the fork's default phases" if bv and B1["identical_a8_sealed"] == len(bv)
                             else "database changes outcomes")
    re_ = chains["shareddb_reuse"]
    share_rel = released["kills_without_index"] / released["kills"]
    an_b2 = st["an"]["B2"]
    kin = an_b2["reuse_mean_kills_interval"][0] <= released["kills"] <= an_b2["reuse_mean_kills_interval"][1]
    sin = an_b2["reuse_without_index_share_interval"][0] <= share_rel <= an_b2["reuse_without_index_share_interval"][1]
    okin = re_["own_mean_kills_interval"][0] <= released["kills"] <= re_["own_mean_kills_interval"][1]
    osin = re_["own_without_index_share_interval"][0] <= share_rel <= re_["own_without_index_share_interval"][1]
    lab = lambda x, y: "yes" if x and y else ("no" if not x and not y else "partly")  # noqa: E731
    B2 = {"released_kills": released["kills"], "released_without_index_share": share_rel,
          "inside_on_sealed_intervals": [kin, sin], "label_on_sealed_intervals": lab(kin, sin),
          "inside_on_own_intervals": [okin, osin], "label_on_own_intervals": lab(okin, osin)}
    return {"released": released, "A1": A1, "A2": A2, "A3": A3, "chains": chains, "B1": B1, "B2": B2}


def close(a, b, tol):
    return a is not None and b is not None and abs(a - b) <= tol + 1e-12


# checks

def check_all(st, seals_ok=True):
    out = []

    def chk(name, ok, detail=None):
        out.append({"check": name, "passed": bool(ok), **({"detail": detail} if detail is not None else {})})

    rows, meta, an, an9, rcpt = st["rows"], st["meta"], st["an"], st["an9"], st["receipts"]
    chk("all twelve seals verify (freeze.json and eleven amendment seals)", seals_ok)
    names = [r["name"] for r in rows]
    by_arm = {a: [r for r in rows if r["arm"] == a] for a in ("default",) + ARMS}
    chk("2,650 sessions: 400 default and 750 per chain arm, unique names",
        len(rows) == 2650 and len(set(names)) == len(names) and len(by_arm["default"]) == N_DEFAULT
        and all(len(by_arm[a]) == N_CHAINS * N_IDS for a in ARMS),
        {a: len(v) for a, v in by_arm.items()})
    chk("one receipt per session and no other file in receipts/run-12",
        st["receipt_files"] == sorted(n + ".json.gz" for n in names) and all(
            r["receipt"] == f"results/receipts/run-12/{r['name']}.json.gz" for r in rows))
    # rows against receipts
    bad = [r["name"] for r in rows if r["rc"] != rcpt[r["name"]]["rc"] or r["timed_out"] != rcpt[r["name"]]["timed_out"]]
    chk("exit code and timeout of every row equal its receipt", not bad, bad[:5])
    bad = [r["name"] for r in rows if stat3(r.get("test")) != stat3(rcpt[r["name"]]["stats"])]
    chk("totalcalls, validcount and foundidx of every row equal the own parse of its receipt", not bad, bad[:5])
    bad = [r["name"] for r in rows if r.get("missing") != (rcpt[r["name"]]["stats"] is None)]
    chk("missing flag equals the absence of a statistics block", not bad, bad[:5])
    bad = [r["name"] for r in rows if r.get("found_at") != (None if not rcpt[r["name"]]["stats"]
                                                           or rcpt[r["name"]]["stats"]["foundidx"] is None
                                                           else rcpt[r["name"]]["stats"]["foundidx"] + 1)]
    chk("found_at = foundidx + 1 from the receipt", not bad, bad[:5])
    bad = [r["name"] for r in rows if sorted(r.get("causes", [])) != rcpt[r["name"]]["causes"]]
    chk("causes equal the own detection on the traceback's E lines", not bad, bad[:5])
    nostat = [r for r in rows if rcpt[r["name"]]["stats"] is None]
    chk("every session without statistics is a reuse-phase replay failure (1 failing example) in shareddb_reuse",
        all(r["arm"] == "shareddb_reuse" and rcpt[r["name"]]["rc"] == 1 and rcpt[r["name"]]["replay"] for r in nostat)
        and not any(rcpt[r["name"]]["replay"] for r in rows if rcpt[r["name"]]["stats"] is not None),
        {"without_statistics": len(nostat)})
    # commands, seeds, design
    bad = [r["name"] for r in rows if rcpt[r["name"]]["nodes"] != [IDN] or not rcpt[r["name"]]["profile_a8"]
           or rcpt[r["name"]]["profile_a3"] or not rcpt[r["name"]]["no_cache"]]
    chk("every command runs only test_hostnames_idn with the a8_profile plugin and pytest's cache off", not bad, bad[:5])
    d = by_arm["default"]
    bad = [r["name"] for r in d if r["seed"] != seed_of(f"amendment-4:hyperlink:idn-baseline:{r['index']}")
           or rcpt[r["name"]]["seed"] != r["seed"] or r["name"] != f"default-{r['index']:04d}"]
    chk("default seeds follow run-8's rule and equal the --hypothesis-seed flag", not bad and sorted(r["index"] for r in d)
        == list(range(1, N_DEFAULT + 1)), bad[:5])
    ch = [r for r in rows if r["arm"] in ARMS]
    bad = [r["name"] for r in ch if r["seed"] != seed_of(f"amendment-8:hyperlink:chain:{r['chain']}:{r['mutation']}")
           or rcpt[r["name"]]["seed"] is not None]
    chk("chain seeds follow the A8_SEED rule and no chain command carries --hypothesis-seed", not bad, bad[:5])
    rel_ids = sorted(r["mutation"] for r in st["sweep"])
    loc_ids = sorted(m["mutation"] for m in st["locs"]["mutants"])
    chk("mutations_in_order is the 75 released ids of test_hostnames_idn in ascending order, equal to the AMENDMENT-5 mapping",
        meta["mutations_in_order"] == rel_ids and len(rel_ids) == N_IDS and loc_ids == rel_ids)
    order = meta["mutations_in_order"]
    bad = []
    for a in ARMS:
        for c in range(1, N_CHAINS + 1):
            rs = sorted((r for r in by_arm[a] if r["chain"] == c), key=lambda r: r["position"])
            if [r["position"] for r in rs] != list(range(1, N_IDS + 1)) or [r["mutation"] for r in rs] != order or any(
                    r["name"] != f"{a}-c{c:02d}-p{r['position']:02d}-m{r['mutation']:05d}" for r in rs):
                bad.append(f"{a}-c{c:02d}")
    chk("each of the 30 chains runs positions 1 to 75 over the released order, names consistent", not bad, bad[:5])
    locs = {m["mutation"]: m for m in st["locs"]["mutants"]}
    bad = [r["name"] for r in ch if r.get("file") != locs[r["mutation"]]["file"]
           or rcpt[r["name"]]["files"].get(r["file"]) != meta["mutant_source_sha256"][str(r["mutation"])]
           or rcpt[r["name"]]["files"].get(TEST_FILE) != st["tree_test_sha"]]
    chk("every chain receipt hashes the mapped mutant file as run-meta and the unchanged test file", not bad, bad[:5])
    badm = [m for m in order if st["regen"].get(m) != meta["mutant_source_sha256"][str(m)]]
    chk("the 75 mutant sources regenerated with the mutmut fork in the pinned venv equal run-meta's hashes", not badm, badm[:5])
    bad = [r["name"] for r in d if set(rcpt[r["name"]]["files"]) != {TEST_FILE}
           or rcpt[r["name"]]["files"][TEST_FILE] != st["tree_test_sha"]]
    chk("default receipts hash only the unchanged test file (unmutated hyperlink)", not bad, bad[:5])
    bad = []
    for a in ARMS:
        for c in range(1, N_CHAINS + 1):
            rs = sorted((r for r in by_arm[a] if r["chain"] == c), key=lambda r: r["position"])
            first = min((r["position"] for r in rs if r["rc"] == 1), default=None)
            for r in rs:
                n = r["db_entries_before"]
                if a == "seeded_nodb":
                    want_ok = n == 0
                else:
                    want_ok = (n == 0) if (first is None or r["position"] <= first) else (n >= 1)
                if not want_ok:
                    bad.append(r["name"])
    chk("database growth: seeded_nodb always empty; shared databases empty up to the first kill and non-empty after it",
        not bad, bad[:5])
    chk("run-meta versions are idna 2.10, Hypothesis fork 6.123.4, Python 3.12.13; tree is hyperlink ec7d1726",
        meta["versions"] == {"idna": "2.10", "hypothesis": "6.123.4", "python": "3.12.13"}
        and meta["tree"]["commit"] == "ec7d17268809f89f044e04d71225d6a6e4df264d"
        and meta["freeze_txt_sha256"] == integrity.sha256_file(os.path.join(PKG, "environment", "a3", "freeze.txt"))
        and meta["sweep_sha256"] == integrity.sha256_file(SWEEP))
    # run-end and failure handling
    rcc = {}
    for r in rows:
        rcc[f"{r['arm']}:{r['rc']}"] = rcc.get(f"{r['arm']}:{r['rc']}", 0) + 1
    miss = {a: sum(r.get("missing", False) for r in by_arm[a]) for a in ("default",) + ARMS}
    chk("run-end counts equal the own recount (rc per arm, missing statistics, 0 errors, 0 timeouts)",
        st["end"]["rc_counts"] == rcc and st["end"]["missing_stats"] == miss and st["end"]["errors"] == sum("error" in r for r in rows)
        and st["end"]["timed_out"] == sum(bool(r["timed_out"]) for r in rows) and st["end"]["sessions"] == len(rows))
    lost = {a: sum(not valid(r) for r in by_arm[a]) for a in ("default",) + ARMS}
    chk("failure handling: no arm loses more than 5% of sessions, so no bounding branch is needed",
        all(v <= 0.05 * len(by_arm[a]) for a, v in lost.items()), lost)

    rc = recompute(st)
    st["_rc"] = rc
    # released
    R, aR = rc["released"], an["released"]
    chk("released values exact (75 mutants, kills, with and without index, finds at input 1, sorted find positions)",
        all(R[k] == aR[k] for k in ("mutants", "kills", "kills_with_index", "kills_without_index", "found_at_1",
                                    "found_at_min", "found_at_sorted")),
        {k: R[k] for k in ("mutants", "kills", "kills_with_index", "kills_without_index", "found_at_1")})
    chk("released Wilson intervals within 0.01 points",
        all(close(100 * x, 100 * y, TOL_CI) for k in ("kills_wilson", "without_index_share_wilson") for x, y in zip(R[k], aR[k])))
    # A1, A2
    A1, aA1 = rc["A1"], an["A1"]
    chk("A1 counts, find positions and label exact",
        all(A1[k] == aA1[k] for k in ("sessions", "valid", "not_valid", "flake_failures", "label", "flake_found_at",
                                      "flake_within_100", "flake_without_index", "missing_stats")),
        {k: A1[k] for k in ("flake_failures", "valid", "label", "flake_within_100")})
    chk("A1 rate exact and Wilson interval within 0.01 points",
        A1["rate"] == aA1["rate"] and all(close(100 * x, 100 * y, TOL_CI) for x, y in zip(A1["wilson"], aA1["wilson"])),
        [round(100 * x, 2) for x in A1["wilson"]])
    chk("A2 outcome table exact", rc["A2"] == an["A2"], rc["A2"])
    A3, aA3 = rc["A3"], an["A3"]
    chk("A3 pairs run-8 session i by seed and the own run-8 failure reading (receipt rc 1 with Domain too long) agrees "
        "with run-8's found_at", A3["seed_pairs_ok"] and A3["run8_readings_agree"])
    chk("A3 two-by-two exact", all(A3[k] == aA3[k] for k in ("pairs", "both", "default_only", "run8_only", "neither",
                                                             "run8_failures")),
        {k: A3[k] for k in ("both", "default_only", "run8_only", "neither")})
    chk("A3 Newcombe method 10 difference and interval within 0.01 points",
        all(close(x, 100 * y, TOL_CI) for x, y in zip(A3["newcombe_pp"], aA3["difference_newcombe"])),
        [round(x, 2) for x in A3["newcombe_pp"]])
    chk("A3 sealed identity count reproduced under its own (time-including) definition", A3["identical_a8_sealed"]
        == aA3["identical_rc_and_statistics"], A3["identical_a8_sealed"])
    chk("AMENDMENT-9 A3 identity count exact (rc and the three statistics)", A3["identical_a9"] == an9["A3_identical_rc_and_statistics"]
        and an9["A3_pairs"] == A3["pairs"] and an9["compared"] == ["rc", "totalcalls", "validcount", "foundidx"],
        A3["identical_a9"])
    # chains
    bad = []
    for a in ARMS:
        o, s = rc["chains"][a], an["chains"][a]
        if o["per_chain"] != s["per_chain"] or any(o[k] != s[k] for k in (
                "chains", "valid", "sessions", "kills", "mean_kills", "kills_without_index", "without_index_share",
                "found_at_1", "kills_after_first", "without_index_after_first")):
            bad.append(a)
    chk("per-chain summaries and pooled chain counts exact for all three arms", not bad, bad)
    bad = []
    for a in ARMS:
        o, s = rc["chains"][a], an["chains"][a]
        if not (all(close(x, y, TOL_KILLS) for x, y in zip(o["own_mean_kills_interval"], s["mean_kills_interval"]))
                and all(close(100 * x, 100 * y, TOL_SHARE) for x, y in zip(o["own_without_index_share_interval"],
                                                                          s["without_index_share_interval"]))):
            bad.append(a)
    chk("own chain bootstrap (10,000 resamples, own stream and quantile rule) within 0.5 kills and 2 points", not bad,
        {a: [list(rc["chains"][a]["own_mean_kills_interval"]),
             [round(100 * x, 2) for x in rc["chains"][a]["own_without_index_share_interval"]]] for a in ARMS})
    B1, aB1 = rc["B1"], an["B1"]
    chk("B1 sealed count and label reproduced under the sealed (time-including) definition",
        B1["pairs"] == aB1["pairs"] and B1["both_valid"] == aB1["both_valid"] and B1["identical_a8_sealed"] == aB1["identical"]
        and B1["label_a8_sealed"] == aB1["label"], [B1["identical_a8_sealed"], B1["label_a8_sealed"]])
    chk("AMENDMENT-9 B1 count and label exact", B1["identical_a9"] == an9["B1"]["identical"] and B1["label_a9"] == an9["B1"]["label"]
        and an9["B1"]["pairs"] == B1["pairs"] and an9["B1"]["both_valid"] == B1["both_valid"], [B1["identical_a9"], B1["label_a9"]])
    B2, aB2 = rc["B2"], an["B2"]
    chk("B2 inside flags and label exact on the sealed intervals, and the same label on the own intervals",
        B2["inside_on_sealed_intervals"] == [aB2["released_kills_inside"], aB2["released_share_inside"]]
        and B2["label_on_sealed_intervals"] == aB2["label"] and B2["label_on_own_intervals"] == aB2["label"]
        and aB2["released_kills"] == B2["released_kills"] and aB2["released_without_index_share"] == B2["released_without_index_share"]
        and aB2["reuse_mean_kills"] == rc["chains"]["shareddb_reuse"]["mean_kills"]
        and aB2["reuse_mean_kills_interval"] == an["chains"]["shareddb_reuse"]["mean_kills_interval"]
        and aB2["reuse_without_index_share_interval"] == an["chains"]["shareddb_reuse"]["without_index_share_interval"],
        B2["label_on_own_intervals"])
    # record and hashes
    pr = st["record"]["primary_result"]
    chk("amendment-8-run.json primary result equals the analysis (A1, A2, A3)",
        all(pr["A1"][k] == an["A1"][k] for k in pr["A1"]) and pr["A2"] == an["A2"]
        and all(pr["A3"][k] == an["A3"][k] for k in pr["A3"]),
        None)
    chk("amendment-8-run.json: ran, exit 0, 2,652 receipts, run-end copy equal",
        st["record"]["ran"] is True and st["record"]["exit_code"] == 0 and st["record"]["receipts"] == len(rows) + 2
        and st["record"]["run_end"] == st["end"])
    bad = []
    for name, rcp in st["an_receipts"].items():
        if str(rcp["returncode"]) != "0":
            bad.append(name)
        for p, h in rcp["input_sha256"].items():
            if st["sha_now"].get(p) != h:
                bad.append(f"{name}:{os.path.relpath(p, PKG)}")
    chk("both analysis receipts exited 0 and their input hashes equal today's files", not bad, bad)
    return out


# corruptions

def corruptions(st):
    base = copy.deepcopy({k: v for k, v in st.items() if k not in ("receipts", "receipts8", "regen", "_rc")})

    def first(rows, **kw):
        return next(i for i, r in enumerate(rows) if all(r.get(k) == v for k, v in kw.items()))

    def mk(fn):
        def run():
            s = copy.deepcopy(base)
            s["receipts"], s["receipts8"], s["regen"] = st["receipts"], st["receipts8"], st["regen"]
            fn(s)
            return s
        return run

    def swap_positions(s):
        i = first(s["rows"], arm="shareddb_reuse", chain=1, position=5)
        j = first(s["rows"], arm="shareddb_reuse", chain=1, position=6)
        s["rows"][i]["position"], s["rows"][j]["position"] = 6, 5

    def swap_found(s):
        i = first(s["rows"], arm="default", index=2)
        j = first(s["rows"], arm="default", index=4)
        a, b = s["rows"][i], s["rows"][j]
        a["test"], b["test"] = b["test"], a["test"]
        a["found_at"], b["found_at"] = b["found_at"], a["found_at"]

    def score_up(s):
        i = first(s["rows"], arm="default", index=2)
        s["rows"][i]["test"]["foundidx"] += 1
        s["rows"][i]["found_at"] += 1

    def rc_flip(s):
        i = first(s["rows"], arm="default", index=3)
        s["rows"][i]["rc"] = 1
        s["rows"][i]["causes"] = ["Domain too long"]

    def drop_cause(s):
        i = first(s["rows"], arm="default", index=2)
        s["rows"][i]["causes"] = []

    def drop_row(s):
        del s["rows"][first(s["rows"], arm="default", index=7)]

    def dup_row(s):
        s["rows"].append(copy.deepcopy(s["rows"][first(s["rows"], arm="shareddb", chain=3, position=10)]))

    def move_chain(s):
        i = first(s["rows"], arm="seeded_nodb", chain=2, position=40)
        s["rows"][i]["chain"] = 3

    def seed_default(s):
        s["rows"][first(s["rows"], arm="default", index=9)]["seed"] += 1

    def seed_chain(s):
        s["rows"][first(s["rows"], arm="shareddb", chain=4, position=4)]["seed"] += 1

    def missing_flip(s):
        i = first(s["rows"], arm="shareddb_reuse", chain=2, position=20)
        s["rows"][i]["missing"] = False

    def db_zero(s):
        s["rows"][first(s["rows"], arm="shareddb_reuse", chain=1, position=30)]["db_entries_before"] = 0

    def mutant_hash(s):
        s["meta"]["mutant_source_sha256"]["117"] = "0" * 64

    def order_swap(s):
        o = s["meta"]["mutations_in_order"]
        o[3], o[4] = o[4], o[3]

    def run8_found(s):
        i = first(s["run8"], index=3)
        s["run8"][i]["found_at"] = 300

    def a1_count(s):
        s["an"]["A1"]["flake_failures"] = 98

    def a1_label(s):
        s["an"]["A1"]["label"] = "does not survive"

    def a1_wilson(s):
        s["an"]["A1"]["wilson"][0] -= 0.01

    def a3_newcombe(s):
        s["an"]["A3"]["difference_newcombe"][2] += 0.005

    def a3_identity_sealed(s):
        s["an"]["A3"]["identical_rc_and_statistics"] = 400

    def a9_identity(s):
        s["an9"]["A3_identical_rc_and_statistics"] = 399

    def b1_sealed(s):
        s["an"]["B1"]["identical"] = 137

    def a9_label(s):
        s["an9"]["B1"]["label"] = "database changes outcomes"

    def b2_label(s):
        s["an"]["B2"]["label"] = "partly"

    def boot_shift(s):
        s["an"]["chains"]["shareddb_reuse"]["mean_kills_interval"][0] -= 1.0

    def share_shift(s):
        s["an"]["chains"]["seeded_nodb"]["without_index_share_interval"][1] = 0.05

    def per_chain_kills(s):
        s["an"]["chains"]["shareddb"]["per_chain"][0]["kills"] += 1

    def released_found(s):
        s["an"]["released"]["found_at_sorted"][0] = 1

    def released_membership(s):
        s["sweep"] = [r for r in s["sweep"] if r["mutation"] != 1083]

    def released_label_flip(s):
        r = next(r for r in s["sweep"] if r["status"] == "Survived")
        r["status"], r["found_at"] = "Killed", 1

    def runend_counts(s):
        s["end"]["rc_counts"]["shareddb_reuse:1"] = 722

    def record_rate(s):
        s["record"]["primary_result"]["A1"]["rate"] = 0.25

    def file_hash(s):
        s["sha_now"][os.path.join(PKG, "results/run-12/sessions.jsonl")] = "f" * 64

    plan = [
        ("reorder: swap two chain positions (shareddb_reuse chain 1, positions 5 and 6)", "reorder", swap_positions),
        ("reorder: swap the statistics of default sessions 2 and 4", "reorder", swap_found),
        ("reorder: swap two ids in run-meta's released order", "reorder", order_swap),
        ("score change: foundidx + 1 in default session 2", "score change", score_up),
        ("score change: A1 flake failures 97 to 98 in analysis.json", "score change", a1_count),
        ("score change: A1 Wilson lower bound - 1 point", "score change", a1_wilson),
        ("score change: A3 Newcombe upper bound + 0.5 points", "score change", a3_newcombe),
        ("score change: shareddb_reuse mean-kills interval lower bound - 1 kill", "score change", boot_shift),
        ("score change: seeded_nodb share interval upper bound 0 to 5%", "score change", share_shift),
        ("score change: shareddb chain 1 kills + 1 in analysis.json", "score change", per_chain_kills),
        ("score change: released first find position to input 1", "score change", released_found),
        ("score change: AMENDMENT-9 A3 identity 400 to 399", "score change", a9_identity),
        ("score change: sealed B1 identity 138 to 137", "score change", b1_sealed),
        ("score change: sealed A3 identity 0 to 400 (hides the AMENDMENT-9 defect)", "score change", a3_identity_sealed),
        ("score change: run-end shareddb_reuse kills 723 to 722", "score change", runend_counts),
        ("score change: amendment-8-run.json A1 rate 0.2425 to 0.25", "score change", record_rate),
        ("score change: run-8 session 3 given a find (pairing input)", "score change", run8_found),
        ("membership change: drop default session 7", "membership change", drop_row),
        ("membership change: duplicate a shareddb session", "membership change", dup_row),
        ("membership change: move a seeded_nodb session from chain 2 to chain 3", "membership change", move_chain),
        ("membership change: drop released id 1083 from the sweep", "membership change", released_membership),
        ("membership change: seed of default session 9 + 1", "membership change", seed_default),
        ("membership change: A8_SEED of a shareddb session + 1", "membership change", seed_chain),
        ("membership change: mutant 117's source hash in run-meta", "membership change", mutant_hash),
        ("membership change: database empty before shareddb_reuse chain 1 position 30", "membership change", db_zero),
        ("membership change: sessions.jsonl hash differs from the analysis receipts", "membership change", file_hash),
        ("label flip: default session 3 pass to flake failure", "label flip", rc_flip),
        ("label flip: drop Domain too long from default session 2's causes", "label flip", drop_cause),
        ("label flip: missing statistics false on a replayed failure", "label flip", missing_flip),
        ("label flip: A1 'survives' to 'does not survive'", "label flip", a1_label),
        ("label flip: AMENDMENT-9 B1 'inert' to 'changes outcomes'", "label flip", a9_label),
        ("label flip: B2 'no' to 'partly'", "label flip", b2_label),
        ("label flip: a released Survived row to Killed at input 1", "label flip", released_label_flip),
    ]
    res = []
    for name, kind, fn in plan:
        s = mk(fn)()
        failed = [c["check"] for c in check_all(s) if not c["passed"]]
        res.append({"corruption": name, "kind": kind, "rejected": bool(failed), "caught_by": failed[:3]})
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    if os.path.exists(args.out):
        sys.exit(f"refusing to overwrite {args.out}")
    t0 = time.time()
    started = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    seal_problems = {s: integrity.check_seal(PKG, s) for s in SEALS}
    st = load_state()
    checks = check_all(st, seals_ok=not any(seal_problems.values()))
    rc = st["_rc"]
    corr = corruptions(st)
    passed = all(c["passed"] for c in checks) and all(c["rejected"] for c in corr)
    A1, A3, B1 = rc["A1"], rc["A3"], rc["B1"]
    reuse = rc["chains"]["shareddb_reuse"]
    rec = {
        "validator": "validate/validate_amendment8.py",
        "label": "second implementation", "amendment": "AMENDMENT-8.md and AMENDMENT-9.md",
        "validated": "results/run-12 (2,650 sessions), results/run-12/analysis.json, results/run-12-a9/analysis.json",
        "started": started, "seconds": round(time.time() - t0, 1),
        "command": "environment/.venv/bin/python -B validate/validate_amendment8.py --out " + os.path.relpath(args.out, PKG),
        "imports": "the standard library and toolkit prt.integrity (hashing, seal check); nothing from src/ or scripts/; "
                   "mutant sources regenerated by validate/a3_mutant_driver.py in environment/a3/.venv",
        "inputs": {**st["sha"], "receipts parsed": len(st["receipts"]) + len(st["receipts8"]) + 2},
        "tolerances": {"counts, find positions, pair tables, identity counts, labels, ids, seeds, hashes": "exact",
                       "Wilson and Newcombe bounds": f"{TOL_CI} points",
                       "chain bootstrap intervals": f"{TOL_KILLS} kills and {TOL_SHARE} points (AMENDMENT-8 Validation scope)"},
        "recomputed": {
            "primary_endpoint": {"A1_flake_failures": A1["flake_failures"], "A1_valid": A1["valid"], "A1_rate": A1["rate"],
                                 "A1_wilson_pct": [round(100 * x, 2) for x in A1["wilson"]], "A1_label": A1["label"],
                                 "B2_reuse_mean_kills": reuse["mean_kills"],
                                 "B2_reuse_own_interval": list(reuse["own_mean_kills_interval"]),
                                 "B2_reuse_without_index_share_pct": round(100 * reuse["without_index_share"], 2),
                                 "B2_reuse_own_share_interval_pct": [round(100 * x, 2) for x in reuse["own_without_index_share_interval"]],
                                 "B2_label": rc["B2"]["label_on_own_intervals"]},
            "released": {k: (v if not isinstance(v, tuple) else [round(100 * x, 2) for x in v]) for k, v in rc["released"].items()
                         if k != "found_at_sorted"},
            "A2": rc["A2"],
            "A3": {k: (v if not isinstance(v, tuple) else [round(x, 2) for x in v]) for k, v in A3.items()},
            "B1": B1,
            "chains": {a: {k: (v if not isinstance(v, tuple) else list(v)) for k, v in c.items() if k != "per_chain"}
                       for a, c in rc["chains"].items()},
        },
        "seal_problems": {k: v for k, v in seal_problems.items() if v},
        "checks": [{"name": c["check"], "ok": c["passed"], **({"detail": c["detail"]} if "detail" in c else {})} for c in checks],
        "checks_passed": sum(c["passed"] for c in checks), "checks_total": len(checks),
        "corruption_tests": [{"name": c["corruption"], "kind": c["kind"], "rejected": c["rejected"], "caught_by": c["caught_by"]}
                             for c in corr],
        "corruptions_rejected": sum(c["rejected"] for c in corr), "corruptions_total": len(corr),
        "not_independently_checked": [
            "Which arm a chain session ran in (A8_ARM, A8_DB, A8_SEED) is in the session environment, which the receipts do "
            "not store; it is read from sessions.jsonl and the row names, and checked indirectly by the seed rule, the "
            "database-growth pattern and the replay signature (only shareddb_reuse sessions replay).",
            "The fork-level facts behind the design (the database is off under --hypothesis-seed; the default phases leave "
            "out reuse) are the experimenter's pre-seal reading; this implementation does not re-read the fork's source.",
        ],
        "notes": [
            "AMENDMENT-8's sealed identity definition includes the wall-clock time the fork prints; this implementation "
            "reproduces the sealed counts under that definition (0 of 400, 138 of 750) and the AMENDMENT-9 counts under "
            "rc plus totalcalls, validcount and foundidx (400 of 400, 750 of 750). AMENDMENT-9's B1 label is the one to read.",
            "Row corruptions keep the original receipts, as if an editor had rewritten sessions.jsonl; they must be caught by "
            "the receipts, the design checks or the recomputation.",
        ],
        "passed": passed,
    }
    with integrity.open_new(args.out) as f:
        json.dump(rec, f, indent=1, default=list)
        f.write("\n")
    print(json.dumps({"passed": passed, "checks": f"{rec['checks_passed']}/{rec['checks_total']}",
                      "corruptions": f"{rec['corruptions_rejected']}/{rec['corruptions_total']}", "seconds": rec["seconds"],
                      "failed": [{"c": c["check"], "d": c.get("detail")} for c in checks if not c["passed"]],
                      "not_rejected": [c["corruption"] for c in corr if not c["rejected"]]}, indent=1, default=str))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
