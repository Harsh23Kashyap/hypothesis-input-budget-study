# src

- `pbt_budget.py`: the sealed study module (results/freeze.json). Fig. 24 and Table 5 replay, the sBG, Goel-Okumoto and Musa-Okumoto fits on inputs 1 to 100, the error in the predicted share found by 500 inputs, and the project-cluster bootstrap. The unit is a mutation, keyed by (filename, mutation), with first-detection input = min(foundidx + 1) over Killed rows with a recorded foundidx, as in the paper's notebook.
- `pbt_budget_a1.py`: AMENDMENT-1. A Goel-Okumoto fit with a profiled out (a = n / (1 - exp(-b T))), so it cannot stop at the a = n bound. `install()` swaps it into the sealed module.
- `pbt_budget_a2.py`: AMENDMENT-2. A bootstrap stratified by project for the fixed-cohort interval: every replicate keeps all 37 projects and resamples units within each.

Seals: results/freeze.json, results/freeze-amendment-1.json, results/freeze-amendment-2.json. Do not edit a sealed file; `python3 -m prt check-seal .` reports any change.
