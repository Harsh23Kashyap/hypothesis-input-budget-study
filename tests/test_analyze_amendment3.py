"""The AMENDMENT-3 analysis on sessions rebuilt from the released sweep must give back the released numbers."""
import json
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(PKG, "scripts"))
sys.path.insert(0, os.path.join(PKG, "src"))
pd = pytest.importorskip("pandas")
import analyze_amendment3 as an  # noqa: E402


def released_sessions(runs=(1, 2)):
    df = pd.read_csv(an.SWEEP, keep_default_na=False, dtype=str)
    rows = []
    for r in runs:
        for p in an.PROJECTS:
            d = df[df["filename"] == p]
            for m, g in d.groupby("mutation"):
                tests = {t.test: {"totalcalls": int(t.totalcalls), "validcount": int(t.validcount),
                                  "foundidx": None if t.foundidx == "None" else int(t.foundidx), "time": float(t.time)}
                         for t in g.itertuples(index=False)}
                hits = [v["foundidx"] + 1 for v in tests.values() if v["foundidx"] is not None]
                rows.append({"phase": "replicate", "project": p, "mutation": int(m), "run": r, "rc": 1 if hits else 0,
                             "timed_out": False, "tests": tests, "found_at": min(hits) if hits else None})
    return rows


def test_released_sessions_give_released_numbers():
    rows = released_sessions()
    res = an.analyze(rows, an.pb.load_sweep(an.SWEEP), None)
    assert res["complete_runs"] == 2
    a1 = res["A1_late_finds"]
    assert a1["released"] == {"hpack": 22, "hyperlink": 24, "total": 46}
    assert a1["total_late"]["values"] == [46, 46] and a1["released_position"]["label"] == "typical"
    rel = res["A4_refit"]["released_refit"]
    assert abs(rel["D"] - 6.8488) < 1e-3
    for k in (1, 2):
        run = res["A4_refit"]["per_run"][k]
        assert abs(run["D"] - rel["D"]) < 1e-9 and abs(run["sbg_error_pp"] - rel["sbg_error_pp"]) < 1e-9
    assert res["A3_first_input"]["released_pairs_foundidx0"] == 3
    assert res["A3_first_input"]["counts"]["all"] == 3


def test_a_missing_session_drops_the_run_from_complete():
    rows = released_sessions()
    rows = [r for r in rows if not (r["run"] == 2 and r["project"] == "hpack" and r["mutation"] == 46)]
    res = an.analyze(rows, an.pb.load_sweep(an.SWEEP), None)
    assert res["A1_late_finds"]["complete_runs"] == [1]


def test_analysis_refuses_to_overwrite(tmp_path):
    out = tmp_path / "a.json"
    out.write_text("{}")
    p = subprocess.run([sys.executable, "-B", os.path.join(PKG, "scripts", "analyze_amendment3.py"), "--run", "run-7",
                        "--out", str(out), "--no-seal-check"], capture_output=True, text=True)
    assert p.returncode != 0 and "refusing to overwrite" in p.stderr
