# Amendment 2: a fixed-cohort interval for the primary comparison

Written 2026-12-09 by the validation stage, after run-3 (AMENDMENT-1) finished and before any computation under this design. PROTOCOL.md, AMENDMENT-1.md, their code and run-1 to run-4 are unchanged and stay on record.

## Why

The amended primary result is still inconclusive. run-3 gives D = |error(Goel-Okumoto)| - |error(sBG)| = 6.85 points with a 95% project-cluster interval of [-5.31, 9.83] (B = 2,000, seed 0), against run-1's 6.85 and [-5.31, 9.83]; the Goel-Okumoto fix moved the upper endpoint by less than 1e-6 points. The cause is structural, not numerical: all 46 late finds (inputs 101 to 500) come from 2 of the 26 projects with any find (hyperlink 24, hpack 22). A bootstrap that resamples projects has 2 informative clusters, so a replicate that draws hpack twice and hyperlink zero times, or the reverse, swings the sign of D. No resampling of the released sweep can make the population-of-projects question conclusive. That question stays answered as inconclusive by run-1 and run-3.

A narrower question can be settled with the same data: for the 37 projects in the released sweep, taken as fixed, is the per-mutation detection pattern clear enough that sBG beats one shared hazard beyond mutation-level sampling noise? This amendment registers that fixed-cohort estimand as a separate primary, labelled as such, with its own decision rule, before any interval under it is computed.

## Design

- Estimand: the same D at c = 100, H = 500 on the full cohort (point estimate 6.85 points, unchanged by construction).
- Interval: 95% percentile interval from a bootstrap stratified by project. Every replicate keeps all 37 projects; within each project the (filename, mutation) units are drawn with replacement, as many as the project has. Every model is refit in every replicate with the AMENDMENT-1 fits (sBG as sealed, Goel-Okumoto with a profiled out, Musa-Okumoto as sealed).
- Size and seeds: B = 10,000 at seed 0 for the reported interval; seeds 1 to 9 at B = 2,000 each for seed stability (endpoints expected within 0.5 points pairwise; a miss is reported, not fixed). Non-finite replicates are counted and excluded, and the count is reported next to the interval.
- Decision rule (unchanged wording, new label): supported (fixed cohort) if the interval lies above 0; reversed (fixed cohort) if below 0; tie (fixed cohort) if inside plus or minus 2 points; inconclusive otherwise, or if fewer than 20 late finds. The co-primary sBG error gets the same stratified interval and the same reliability rule (half-width at most 6 points).
- Secondaries under the same stratified bootstrap: the Musa-Okumoto versus sBG tie rule, and the pair-level endpoint ((project, mutation, test) units resampled within project).
- One amendment only on this endpoint: if the fixed-cohort interval is also inconclusive, that is the reported answer and no further resampling design is tried.

## What a result can and cannot say

- A "supported (fixed cohort)" result says that, in this sweep and with these projects held fixed, the per-mutation heterogeneity model is closer to the 500-input count than one shared hazard by more than mutation-level noise. It does not say that the same holds for a new project; FINDINGS.md, the website and the email must keep that qualifier and must report the project-cluster interval of run-3 beside it.
- The stratified interval ignores project-to-project variation by design, so it will be narrower than the run-3 interval. Its width is not known at registration; it was not computed or estimated on any part of the data before this file was written.

## Implementation (for the producer stage, not written here)

- src/pbt_budget_a2.py: a stratified bootstrap function (resample units within each project, keep the project list) that calls the AMENDMENT-1 fits; nothing else.
- scripts/run_amendment2.py: a copy of scripts/run_amendment1.py that writes only the amendment 2 endpoints into results/run-5/, checks all three seals, and writes run-meta.json with "amendment": 2.
- tests/test_pbt_budget_a2.py: the stratified bootstrap keeps every project and each project's unit count, is deterministic for a fixed seed, and reproduces the run-3 point estimate.
- Seal before run-5: `python3 -m prt seal <pkg> AMENDMENT-2.md src/pbt_budget_a2.py scripts/run_amendment2.py tests/test_pbt_budget_a2.py --out results/freeze-amendment-2.json --label amendment-2`.
- Validation by an agent that did not write the amendment 2 code: an independent stratified bootstrap at B = 10,000 with a different seed, endpoints within 2 points (the PROTOCOL.md bootstrap tolerance), plus the planted-corruption tests; then a clean rerun as run-6 compared exactly.

## The route to the population question (not run here)

More projects with late finds, or replicate sweeps of the two projects that carry them, are what the population question needs. A second random sweep per (test, mutation) pair with the forked Hypothesis at 500 examples, starting with hpack and hyperlink: `mutmut run --use-subset-size 100 --test-time-multiplier 2` in each project environment (mutation-testing/run_mutation_testing.sh). It needs the per-project environments and several CPU hours per project, so it is outside this laptop budget and stays unrun.

## Seal of this design

`python3 -m prt seal <pkg> AMENDMENT-2.md --out results/freeze-amendment-2-design.json --label amendment-2-design`, written before any stratified interval exists.
