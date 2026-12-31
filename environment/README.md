# Environment

Python 3.12 with four pinned direct dependencies (numpy 2.2.6, pandas 2.2.3, scipy 1.15.3, pytest 8.4.2), locked in uv.lock (13 packages). No GPU, no network at run time, no credentials.

## Fresh machine

1. Install uv (https://docs.astral.sh/uv/; this package used uv 0.11.31).
2. From this directory:

   ```
   uv sync --frozen --python 3.12
   ```

   This creates environment/.venv from uv.lock exactly.
3. Get the released data (CC BY 4.0), either clone or Zenodo:

   ```
   git clone --depth 1 https://github.com/ucsd-salad/python-pbt-eval
   git -C python-pbt-eval checkout 29ef46af8d3a966118bf33890da9468c31422fa2
   ```

   or download python-pbt-eval.zip from https://doi.org/10.5281/zenodo.16921991 (54,452,980 bytes, md5 e6833778b549946f5f7c8347f07fc4b3).
4. Check the two inputs:

   ```
   shasum -a 256 python-pbt-eval/mutation-testing/data/param_sweep_times_df.csv   # 466d767afe98e0addfcfd1c63f9273d624ddc6fbdb08fb6215080ba98ad8cea4
   shasum -a 256 python-pbt-eval/mutation-testing/data/tested_detections.csv      # ed80f8c1545ad634248465726b6837b59f4138687d5daed8024edb8af13e80e0
   ```

5. Tests: `.venv/bin/python -m pytest -q ../tests`.
6. Sealed study (after the protocol seal): `.venv/bin/python ../scripts/run_study.py --package .. --run run-1 --sweep <param_sweep_times_df.csv> --detections <tested_detections.csv>`.

## AMENDMENT-3 environment (environment/a3/)

`build_env.sh` builds environment/a3/.venv: Python 3.12, the artifact's pins in `requirements.txt`, then the Hypothesis and mutmut forks at commits 67bd0b83 and 8d48be9f (cloned under the shared cache). Set `PBT_SOURCE_CACHE` to the absolute path of the directory holding `saviravi__hypothesis` and `saviravi__mutmut` at those commits. From the repository root, run `PBT_SOURCE_CACHE=/absolute/path/to/cache/src bash environment/a3/build_env.sh`. The script writes `environment/a3/freeze.txt`, so use a disposable checkout if you need to retain the published freeze. `freeze.txt` is the resulting freeze; the clean rerun rebuilt from it and got the same freeze. AMENDMENT-4 (run-8) ran in the same environment/a3/.venv, and its clean rerun rebuilt environment/a3/.venv-rerun-a4 from `freeze.txt` with the same result. AMENDMENT-5 (run-9) also ran in environment/a3/.venv (idna 2.10, which the runner checks), and its clean rerun rebuilt a fresh venv from `freeze.txt` with the same freeze and idna 2.10. AMENDMENT-6 (run-10) ran in environment/a3/.venv as well; its clean rerun rebuilt environment/a3/.venv-rerun-a6 from `freeze.txt` (freeze equal, idna 2.10) and environment/.venv-rerun-a6 from uv.lock for the analysis. AMENDMENT-7 (run-11) ran in environment/a3/.venv too; its clean rerun rebuilt environment/a3/.venv-rerun-a7 from `freeze.txt` (freeze equal, idna 2.10, Hypothesis 6.123.4, Python 3.12.13) and environment/.venv-rerun-a7 from uv.lock for the analysis. AMENDMENT-8 (run-12) ran in environment/a3/.venv as well; its clean rerun rebuilt environment/a3/.venv-rerun-a8 from `freeze.txt` (freeze equal, idna 2.10, Hypothesis 6.123.4, Python 3.12.13) and environment/.venv-rerun-a8 from uv.lock, with the uv cache off. Both main venvs were absent at the start of round 7 and were rebuilt without build_env.sh (which rewrites freeze.txt): environment/a3/.venv from `freeze.txt` with `uv pip install --no-deps` (rebuilt freeze equal to freeze.txt) and environment/.venv with `uv sync --frozen`. AMENDMENT-10 (run-13) ran in that environment/a3/.venv; its clean rerun rebuilt environment/a3/.venv-rerun-a10 from `freeze.txt` (freeze equal, idna 2.10, Hypothesis 6.123.4, Python 3.12.13) and environment/.venv-rerun-a10 from uv.lock, with the uv cache off.
