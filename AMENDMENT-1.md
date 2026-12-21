# Amendment 1: Goel-Okumoto fit at a bound, and leave-one-test-out keys

Written 2026-12-09, after the sealed run (results/run-1/) and its first validation (results/extension-validation.json, passed = false, 68 of 71 checks ok). PROTOCOL.md, the sealed code and run-1 are unchanged. The amended run goes into a new directory, results/run-3/ (run-2 is the clean rerun of run-1).

## What failed

1. Goel-Okumoto fit stopped at a bound. The sealed fit_go runs L-BFGS-B on (log a, log b) with log a bounded below at log n, where n is the number of detections after input 1. At cutoff 50 it stopped at a = 84.000 = n with nll -39.0200; the optimum is a = 84.092, b = 0.1392, nll -39.2646. The reported Goel-Okumoto error at cutoff 50 is 20.121 points; at the optimum it is 20.144 (difference 0.023 points, validator tolerance 0.01). For fixed b the maximum-likelihood a is n / (1 - exp(-b T)), which is always above n, so the bound itself is harmless; the optimiser stopping on it is the defect.
   - Wider effect (authored diagnostic, not a sealed result): on 150 project-bootstrap resamples per cutoff, seed 5, the sealed fit was short of the profile optimum by more than 1e-4 in nll in 25 of 150 resamples at cutoff 50, 12 of 150 at cutoff 100 and 0 of 150 at cutoff 20. So the bootstrap intervals that involve Goel-Okumoto, the primary endpoint among them, contain some replicates fit short of the optimum. A version with only the bound on log a relaxed by 3 was still short in 7 of 150 at cutoff 50, so the fix profiles a out instead.
2. Leave-one-test-out keys merged tests. The sealed runner keyed a test as project plus the last "::" segment of its pytest id. Of 136 such keys, 8 merge 19 different test functions that share a name in different files or classes (for example argon2cffi test_hash_fast in test_legacy.py and in test_low_level.py). The record keeps one entry per merged key, and each such refit removes every same-named test at once. PROTOCOL.md says "every (project, test)", so the unit is the full test id.
3. Seed-stability wording (not a code defect). The run record's 1.28 points is the largest deviation of seeds 1 to 4 from seed 0. Read pairwise over seeds 0 to 4, as PROTOCOL.md's "within 0.5 points of each other" says, the spread is 1.60 for the sBG interval, 0.54 for D(Goel-Okumoto) and 0.41 for D(Musa-Okumoto). Both readings miss the 0.5 expectation; the amended run record reports both.

## Changes

- src/pbt_budget_a1.py (new): fit_go profiles a out (a = n / (1 - exp(-b T))) and searches log b alone over the sealed range [-15, 3]: a 361-point grid, then L-BFGS-B from the best grid point. With no detection after input 1 it returns a = 0, which predicts 0 additions. install() replaces pbt_budget.fit_go with it; every other function of the sealed module is used as sealed.
- scripts/run_amendment1.py (new, a copy of scripts/run_study.py): imports pbt_budget_a1 and calls install(); keys leave-one-test-out by the full pytest id (pbt_budget_a1.loto_key); checks both seals; writes run-meta.json with "amendment": 1. No other line differs; check with `diff scripts/run_study.py scripts/run_amendment1.py`.
- scripts/receipt_run_a1.py (new, a copy of scripts/receipt_run.py) calls the amendment runner and keeps the receipt.
- tests/test_pbt_budget_a1.py (new): the profile fit reaches a many-start two-parameter optimum on simulated data, is never worse than the sealed fit on 40 simulated cases, predicts 0 with no detection, replaces only fit_go, keeps same-named tests apart, needs both seals, and a smoke run on a synthetic sweep. 16 of 16 tests pass (9 sealed, 7 new).

Nothing else changes: same data and hashes, cohort, models, sBG and Musa-Okumoto fits, cutoffs, seeds (0 at B = 2,000; 1 to 4 at B = 1,000), decision rules, tolerances and rerun rule. The primary and co-primary endpoints and their targets are those of PROTOCOL.md.

## What this amendment cannot change

The run-1 results stay on record and are reported. FINDINGS.md must say that the first validation failed and why, and give the run-3 numbers beside the run-1 numbers for every result that moved.

## Validation of the amendment

The validator (validate/validate_amendment1.py, a copy of validate/validate_extension.py) differs only in what the amendment defines: it reads results/run-3/, results/run-3-decision.json and results/amendment-1-run.json, also checks the amendment seal, keys leave-one-test-out by the full pytest id, and checks the seed-stability numbers against the values the amended run record states. Every tolerance and every other check is unchanged, including the Goel-Okumoto optimum check that failed at cutoff 50. Output: results/amendment-1-validation.json, with its own corruption tests. The independence caveat: the same agent wrote this amendment and the validator, so for the two amended items the validator is a second implementation by the same author (the validator profiles a with bounded Brent search; the amendment uses a grid then L-BFGS-B).

## Seal

`python3 -m prt seal <pkg> AMENDMENT-1.md src/pbt_budget_a1.py scripts/run_amendment1.py scripts/receipt_run_a1.py tests/test_pbt_budget_a1.py --out results/freeze-amendment-1.json --label amendment-1`, before run-3 starts.
