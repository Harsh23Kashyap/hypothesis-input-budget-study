import json
import os
import subprocess
import sys

import numpy as np
import pandas as pd
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(PKG, "src"))
import pbt_budget as pb  # noqa: E402
import pbt_budget_a1 as a1  # noqa: E402
import pbt_budget_a2 as a2  # noqa: E402

SEALED_FIT_GO = pb.fit_go

SWEEP = os.path.abspath(os.path.join(PKG, "..", "..", "cache", "src", "ucsd-salad__python-pbt-eval", "mutation-testing", "data",
                                     "param_sweep_times_df.csv"))
RUNNER = os.path.join(PKG, "scripts", "run_amendment2.py")


def synthetic_units(seed=5, sizes=(7, 40, 13, 1, 25)):
    rng = np.random.default_rng(seed)
    rows = []
    for p, n in enumerate(sizes):
        for m in range(n):
            k = float(rng.geometric(rng.beta(0.3, 20))) if rng.random() < 0.4 else np.inf
            rows.append({"filename": f"proj{p}", "mutation": f"{p}-{m}", "K": k if k <= 500 else np.inf, "V": 500})
    return pd.DataFrame(rows).sample(frac=1, random_state=1).reset_index(drop=True)


@pytest.fixture(autouse=True)
def amendment_1_fits():
    before = pb.fit_go
    a2.install()
    yield
    pb.fit_go = before


def test_bootstrap_uses_the_amendment_1_fits():
    pb.fit_go = SEALED_FIT_GO
    a2.stratified_bootstrap(synthetic_units(), lambda u: {}, b=1, seed=0)
    assert pb.fit_go is a1.fit_go and a2.install() is pb


def test_every_project_and_its_unit_count_kept():
    units = synthetic_units()
    want = units.groupby("filename").size().to_dict()
    draws = a2.stratified_bootstrap(units, lambda u: u.groupby("filename").size().to_dict(), b=50, seed=3)
    assert all(d == want for d in draws)


def test_units_drawn_only_from_their_own_project():
    units = synthetic_units()
    own = units.groupby("filename")["mutation"].apply(set).to_dict()

    def stat(u):
        return {p: set(g["mutation"]) <= own[p] for p, g in u.groupby("filename")}

    assert all(all(d.values()) for d in a2.stratified_bootstrap(units, stat, b=50, seed=4))


def test_resampling_is_with_replacement():
    units = synthetic_units()
    draws = a2.stratified_bootstrap(units, lambda u: {"dups": int(u["mutation"].duplicated().sum())}, b=20, seed=0)
    assert any(d["dups"] > 0 for d in draws)


def test_deterministic_for_a_fixed_seed():
    units = synthetic_units()
    first = [list(i) for i in a2.stratified_indices(units, 30, 7)]
    again = [list(i) for i in a2.stratified_indices(units, 30, 7)]
    other = [list(i) for i in a2.stratified_indices(units, 30, 8)]
    assert first == again and first != other
    stat = lambda u: {"found": float((u["K"] <= 100).sum())}  # noqa: E731
    assert a2.stratified_bootstrap(units, stat, b=30, seed=7) == a2.stratified_bootstrap(units, stat, b=30, seed=7)


def test_strata_in_sorted_order():
    units = synthetic_units()
    keys, pos = a2.strata_positions(units)
    assert keys == sorted(units["filename"].unique())
    assert all((units.loc[p, "filename"] == k).all() for k, p in zip(keys, pos))


@pytest.mark.skipif(not os.path.exists(SWEEP), reason="released sweep not in the cache")
def test_reproduces_the_run_3_point_estimate():
    with open(os.path.join(PKG, "results", "run-3", "primary.json")) as f:
        r3 = json.load(f)["endpoint"]["models"]
    units = pb.mutation_table(pb.load_sweep(SWEEP))
    ep = pb.endpoint(units)
    d = abs(ep["models"]["goel_okumoto"]["error_pp"]) - abs(ep["models"]["sbg"]["error_pp"])
    d3 = abs(r3["goel_okumoto"]["error_pp"]) - abs(r3["sbg"]["error_pp"])
    assert abs(d - d3) < 1e-9 and abs(d - 6.8488) < 1e-4
    for m in pb.MODELS:
        assert abs(ep["models"][m]["error_pp"] - r3[m]["error_pp"]) < 1e-9


def test_runner_needs_all_three_seals(tmp_path):
    pkg = tmp_path / "pkg"
    (pkg / "results").mkdir(parents=True)
    for seal in ("freeze.json", "freeze-amendment-1.json"):
        (pkg / "results" / seal).write_text(json.dumps({"files": {}}))
    r = subprocess.run([sys.executable, RUNNER, "--package", str(pkg), "--run", "run-x", "--sweep", "nofile"],
                       capture_output=True, text=True)
    assert r.returncode != 0 and "freeze-amendment-2.json" in (r.stdout + r.stderr)


def test_runner_smoke_writes_amendment_2_outputs(tmp_path):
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
    pkg = tmp_path / "pkg"
    (pkg / "results").mkdir(parents=True)
    for seal in ("freeze.json", "freeze-amendment-1.json", "freeze-amendment-2.json"):
        (pkg / "results" / seal).write_text(json.dumps({"files": {}}))
    r = subprocess.run([sys.executable, RUNNER, "--package", str(pkg), "--run", "smoke", "--sweep", str(sweep), "--smoke"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-2000:]
    out = pkg / "results" / "smoke"
    assert json.loads((out / "run-meta.json").read_text())["amendment"] == 2
    dec = json.loads((out / "decision.json").read_text())
    assert "(fixed cohort)" in dec["primary"]["decision"]
    assert set(dec["seed_stability"]["sbg"]["endpoints_by_seed"]) == {str(s) for s in range(10)}
    pri = json.loads((out / "primary.json").read_text())
    assert pri["n_projects"] == 6 and sum(pri["units_per_project"].values()) == pri["n_mutations"]
    r2 = subprocess.run([sys.executable, RUNNER, "--package", str(pkg), "--run", "smoke", "--sweep", str(sweep), "--smoke"],
                        capture_output=True, text=True)
    assert r2.returncode != 0 and "refusing to overwrite" in r2.stderr
