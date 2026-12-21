import json
import os
import subprocess
import sys

import numpy as np
import pandas as pd
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
import pbt_budget as pb  # noqa: E402


def sweep_rows(spec):
    """spec: list of (project, mutation, status, test, validcount, foundidx or None)."""
    return pd.DataFrame([{"filename": p, "mutation": m, "status": s, "test": t, "totalcalls": str(v),
                          "validcount": str(v), "foundidx": "None" if f is None else str(f), "time": "0.5"}
                         for p, m, s, t, v, f in spec])


def write_csv(tmp_path, spec):
    path = tmp_path / "sweep.csv"
    sweep_rows(spec).to_csv(path)
    return str(path)


def test_fig24_rule_matches_notebook(tmp_path):
    spec = [("a", "1", "Killed", "t1", 0, 0), ("a", "1", "Killed", "t2", 4, 4),
            ("a", "2", "Killed", "t1", 19, 19), ("a", "3", "Killed", "t1", 500, None),
            ("b", "1", "Killed", "t1", 150, 150), ("b", "2", "Survived", "t1", 7, 7),
            ("b", "3", "Survived", "t1", 500, None)]
    df = pb.load_sweep(write_csv(tmp_path, spec))
    c = pb.fig24_counts(df)
    # notebook: foundidx + 1, min per mutation, Killed only; the Survived row with an index is dropped
    assert c[0] == 0 and c[1] == 1 and c[20] == 2 and c[100] == 2 and c[150] == 2 and c[200] == 3 and c[500] == 3
    nb = sweep_rows(spec)
    nb["foundidx"] = pd.to_numeric(nb["foundidx"].replace("None", np.nan))
    nb = nb[(nb["status"] == "Killed") & nb["foundidx"].notna()].copy()
    nb["foundidx"] += 1
    m = nb.groupby(["filename", "mutation"])["foundidx"].min()
    assert {k: int((m <= k).sum()) for k in pb.FIG24_KS} == c


def test_censored_view_and_risk_set():
    units = pd.DataFrame({"filename": ["a"] * 4, "mutation": list("1234"),
                          "K": [1.0, 50.0, 300.0, np.inf], "V": [500, 500, 299, 60]})
    t, s, r = pb.censored_view(units, 100)
    assert sorted(t) == [1.0, 50.0]
    assert sorted(s) == [60.0, 100.0]
    assert r == 1


def test_sbg_recovers_parameters():
    rng = np.random.default_rng(3)
    a, b, n = 0.4, 3.0, 20000
    p = np.clip(rng.beta(a, b, n), 1e-9, 1)
    j = rng.geometric(p)
    k = j + 1  # input 1 is the separate deterministic phase
    units = pd.DataFrame({"filename": "x", "mutation": np.arange(n).astype(str), "K": k.astype(float), "V": 500})
    units.loc[units["K"] > 500, "K"] = np.inf
    t, s, _ = pb.censored_view(units, 100)
    fit = pb.fit_sbg(t, s)
    assert abs(fit["a"] - a) / a < 0.15 and abs(fit["b"] - b) / b < 0.3
    pred, _ = pb.predict_additions(units, 100, 500, "sbg")
    obs = ((units["K"] > 100) & (units["K"] <= 500)).sum()
    assert abs(pred - obs) / obs < 0.1


def test_go_fit_on_exponential_process():
    rng = np.random.default_rng(5)
    a, b = 400, 0.03
    times = np.sort(rng.exponential(1 / b, rng.poisson(a)))
    units = pd.DataFrame({"filename": "x", "mutation": np.arange(len(times) + 50).astype(str),
                          "K": np.concatenate([np.floor(times) + 2, np.full(50, np.inf)]), "V": 500})
    fit = pb.fit_go(units["K"].to_numpy(float)[units["K"] <= 100], 100)
    assert abs(fit["b"] - b) / b < 0.3


def test_endpoint_zero_model_and_share():
    units = pd.DataFrame({"filename": ["a"] * 5, "mutation": list("12345"),
                          "K": [1.0, 2.0, 3.0, 200.0, np.inf], "V": 500})
    e = pb.endpoint(units, models=["none"])
    assert e["found_by_cutoff"] == 3 and e["found_by_horizon"] == 4 and e["observed_additions"] == 1
    assert e["models"]["none"]["predicted_share"] == 1.0
    assert e["models"]["none"]["error_pp"] == pytest.approx(25.0)


def test_cluster_bootstrap_keeps_clusters_whole():
    units = pd.DataFrame({"filename": ["a", "a", "b"], "mutation": ["1", "2", "1"], "K": [1.0, 2.0, 3.0], "V": 500})
    draws = pb.cluster_bootstrap(units, lambda u: {"n": len(u), "groups": u["filename"].nunique()}, b=50, seed=1)
    for d in draws:
        assert d["n"] in (2, 3, 4, 5, 6)
        assert d["groups"] == 2


def test_dev_slice_rule_is_fixed():
    assert pb.dev_projects(["a", "b", "c"]) == pb.dev_projects(["c", "b", "a"])


def test_runner_refuses_overwrite_and_checks_seal(tmp_path):
    pkg = tmp_path / "pkg"
    (pkg / "results" / "run-x").mkdir(parents=True)
    runner = os.path.join(HERE, "..", "scripts", "run_study.py")
    r = subprocess.run([sys.executable, runner, "--package", str(pkg), "--run", "run-x", "--sweep", "nofile",
                        "--detections", "nofile"], capture_output=True, text=True)
    assert r.returncode != 0
    assert "seal" in (r.stdout + r.stderr).lower() or "exists" in (r.stdout + r.stderr).lower()
    (pkg / "results" / "freeze.json").write_text(json.dumps({"files": {}}))
    r = subprocess.run([sys.executable, runner, "--package", str(pkg), "--run", "run-x", "--sweep", "nofile",
                        "--detections", "nofile"], capture_output=True, text=True)
    assert r.returncode != 0
    assert "exists" in (r.stdout + r.stderr).lower()


def test_runner_smoke_on_synthetic_package(tmp_path):
    rng = np.random.default_rng(7)
    spec = []
    for p in range(6):
        for m in range(40):
            for t in range(2):
                q = rng.beta(0.3, 20)
                k = int(rng.geometric(q)) if rng.random() < 0.3 else None
                if k is not None and k > 500:
                    k = None
                spec.append((f"proj{p}", str(m), "Killed" if k is not None else "Survived", f"proj{p}/tests/t.py::test_{t}",
                             k if k is not None else 500, None if k is None else k - 1))
    sweep = write_csv(tmp_path, spec)
    det = tmp_path / "det.csv"
    pd.DataFrame([{"function": "test_0", **{c: "True" if c == "roundtrip" else "False" for c in pb.DETECTION_COLS}}]).to_csv(det, index=False)
    pkg = tmp_path / "pkg"
    (pkg / "results").mkdir(parents=True)
    (pkg / "results" / "freeze.json").write_text(json.dumps({"files": {}}))
    runner = os.path.join(HERE, "..", "scripts", "run_study.py")
    r = subprocess.run([sys.executable, runner, "--package", str(pkg), "--run", "smoke", "--sweep", sweep,
                        "--detections", str(det), "--smoke"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-2000:]
    for name in ("baseline.json", "primary.json", "secondary.json", "run-meta.json", "progress.jsonl"):
        assert (pkg / "results" / "smoke" / name).exists()
