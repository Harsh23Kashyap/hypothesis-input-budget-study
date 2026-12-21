# Feasibility

Checked 2026-12-09 on an Apple M4 Pro laptop (14 cores, 48 GB), macOS, no GPU used.

## Tools and versions

- uv 0.11.31 (Homebrew), CPython 3.12.13 (uv-managed).
- Locked in environment/uv.lock (sha256 2053d1bbc373cebdc051dddea5fecf8fec312b9d14e63a3fc763af632641ae6d): numpy 2.2.6, pandas 2.2.3, scipy 1.15.3, pytest 8.4.2, and their dependencies (13 packages in total).
- environment/pyproject.toml sha256 a17d0d3e252b04475504269cecc14c224fd77c6a9869f3d7a2de50807568fea9.

## Install commands actually used

```
cd environment
uv lock --python 3.12
UV_PROJECT_ENVIRONMENT=$PWD/.venv uv sync --frozen --python 3.12
.venv/bin/python -c "import numpy, pandas, scipy, pytest"   # 3.12.13 2.2.6 2.2.3 1.15.3 8.4.2
```

## Pinned inputs

| Input | Source | sha256 |
|---|---|---|
| param_sweep_times_df.csv (37,247 rows, 37 projects) | github.com/ucsd-salad/python-pbt-eval @ 29ef46af, mutation-testing/data/ | 466d767afe98e0addfcfd1c63f9273d624ddc6fbdb08fb6215080ba98ad8cea4 |
| tested_detections.csv (778 rows) | same commit, mutation-testing/data/ | ed80f8c1545ad634248465726b6837b59f4138687d5daed8024edb8af13e80e0 |
| figures.ipynb (reference rules) | same commit, pbt-classification/analysis/ | fd5d9e290967a23d88e5efe1a97d175604f5d0126ae3a4a5e835bb2c57b1705b |

The same files are inside the Zenodo package 10.5281/zenodo.16921991 and are byte-identical (checked in the reading stage). The shared clone sits in the cache (cache/src/ucsd-salad__python-pbt-eval), outside this package.

## Preflight

- `.venv/bin/python -m pytest -q tests`: 9 passed (synthetic data only: notebook-rule equivalence, censoring, parameter recovery for the beta-geometric and Goel-Okumoto fits, cluster bootstrap, runner refusal, end-to-end runner smoke test).
- Development-slice baseline and discriminating-power check: see BASELINE_FIDELITY.md and results/dev/.
- Disk: the two inputs stay in the shared cache and the package holds only small JSON outputs; the venv is 174 MB and is excluded from manifests.

## Not feasible here

- Rerunning mutmut and Hypothesis on the 37 projects (per-project dependency pins, the paper ran on a cluster, and some suites time out above 100 inputs). So no second random run per pair; listed as unrun in PROTOCOL.md.
