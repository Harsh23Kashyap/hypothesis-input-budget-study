import json
import math
import os
import subprocess
import sys

import numpy as np
import pandas as pd
import pytest
from scipy import optimize

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
import pbt_budget as pb  # noqa: E402
import pbt_budget_a1 as a1  # noqa: E402

SEALED_FIT_GO = pb.fit_go


@pytest.fixture(autouse=True)
def restore_sealed_fit():
    yield
    pb.fit_go = SEALED_FIT_GO


def brute_force_go(jt, horizon):
    """Two-parameter search on (log a, log b) from many starts, with a allowed below n."""
    n = len(jt)

    def nll(th):
        a, b = np.exp(th)
        return -(n * math.log(a) + n * math.log(b) - b * jt.sum()) + a * (1 - math.exp(-b * horizon))

    best = min((optimize.minimize(nll, [math.log(n) + da, lb], method="Nelder-Mead",
                                  options={"xatol": 1e-12, "fatol": 1e-12, "maxiter": 20000})
                for da in (0.0, 0.5, 2.0) for lb in (-8.0, -4.0, -2.0, 0.0)), key=lambda r: r.fun)
    return best.fun


def test_profile_fit_reaches_the_two_parameter_optimum():
    rng = np.random.default_rng(3)
    for a, b, c in [(90, 0.14, 50), (400, 0.03, 100), (60, 0.5, 20), (120, 0.004, 100)]:
        times = rng.exponential(1 / b, rng.poisson(a))
        k = np.floor(times) + 2
        t_found = k[k <= c]
        fit = a1.fit_go(t_found, c)
        jt = t_found[t_found >= 2] - 1
        assert fit["a"] >= len(jt)
        assert fit["nll"] <= brute_force_go(jt, c - 1) + 1e-6


def test_profile_fit_never_worse_than_sealed_fit():
    rng = np.random.default_rng(11)
    for _ in range(40):
        a, b, c = rng.uniform(20, 300), math.exp(rng.uniform(-6, -1)), int(rng.choice([20, 50, 100, 200]))
        times = rng.exponential(1 / b, rng.poisson(a))
        k = np.floor(times) + 2
        t_found = k[k <= c]
        if (t_found >= 2).sum() < 2:
            continue
        assert a1.fit_go(t_found, c)["nll"] <= SEALED_FIT_GO(t_found, c)["nll"] + 1e-9


def test_no_detection_predicts_zero():
    units = pd.DataFrame({"filename": "x", "mutation": ["1", "2", "3"], "K": [1.0, np.inf, np.inf], "V": 500})
    a1.install()
    add, fit = pb.predict_additions(units, 100, 500, "goel_okumoto")
    assert add == 0.0 and fit["profiled"]


def test_install_replaces_only_the_go_fit():
    m = a1.install()
    assert m is pb and pb.fit_go is a1.fit_go and pb.fit_sbg.__module__ == "pbt_budget"


def test_loto_key_keeps_same_named_tests_apart():
    k1 = a1.loto_key("argon2cffi", "tests/test_legacy.py::test_hash_fast")
    k2 = a1.loto_key("argon2cffi", "tests/test_low_level.py::test_hash_fast")
    assert k1 != k2 and k1.startswith("argon2cffi::")


def test_amendment_runner_needs_both_seals(tmp_path):
    pkg = tmp_path / "pkg"
    (pkg / "results").mkdir(parents=True)
    (pkg / "results" / "freeze.json").write_text(json.dumps({"files": {}}))
    runner = os.path.join(HERE, "..", "scripts", "run_amendment1.py")
    r = subprocess.run([sys.executable, runner, "--package", str(pkg), "--run", "run-x", "--sweep", "nofile",
                        "--detections", "nofile"], capture_output=True, text=True)
    assert r.returncode != 0 and "freeze-amendment-1.json" in (r.stdout + r.stderr)


def test_amendment_runner_smoke_and_full_id_keys(tmp_path):
    rng = np.random.default_rng(7)
    rows = []
    for p in range(6):
        for m in range(40):
            for f in ("a", "b"):
                q = rng.beta(0.3, 20)
                k = int(rng.geometric(q)) if rng.random() < 0.3 else None
                if k is not None and k > 500:
                    k = None
                rows.append({"filename": f"proj{p}", "mutation": str(m), "status": "Killed" if k is not None else "Survived",
                             "test": f"proj{p}/tests/test_{f}.py::test_same", "totalcalls": "500",
                             "validcount": str(k if k is not None else 500), "foundidx": "None" if k is None else str(k - 1),
                             "time": "0.5"})
    sweep = tmp_path / "sweep.csv"
    pd.DataFrame(rows).to_csv(sweep)
    det = tmp_path / "det.csv"
    pd.DataFrame([{"function": "test_same", **{c: "True" if c == "roundtrip" else "False" for c in pb.DETECTION_COLS}}]).to_csv(det, index=False)
    pkg = tmp_path / "pkg"
    (pkg / "results").mkdir(parents=True)
    for seal in ("freeze.json", "freeze-amendment-1.json"):
        (pkg / "results" / seal).write_text(json.dumps({"files": {}}))
    runner = os.path.join(HERE, "..", "scripts", "run_amendment1.py")
    r = subprocess.run([sys.executable, runner, "--package", str(pkg), "--run", "smoke", "--sweep", str(sweep),
                        "--detections", str(det), "--smoke"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-2000:]
    sec = json.loads((pkg / "results" / "smoke" / "secondary.json").read_text())
    keys = set(sec["loto_sbg_error_pp"]["by_test"])
    assert any(k.endswith("test_a.py::test_same") for k in keys) and any(k.endswith("test_b.py::test_same") for k in keys)
    assert json.loads((pkg / "results" / "smoke" / "run-meta.json").read_text())["amendment"] == 1
