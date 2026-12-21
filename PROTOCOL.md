# Protocol: can the 100-input default predict what it misses?

Paper: Ravi and Coblenz, "An Empirical Evaluation of Property-Based Testing in Python", OOPSLA 2025, DOI 10.1145/3764068. Artifact: github.com/ucsd-salad/python-pbt-eval @ 29ef46af (CC BY 4.0).

## Status at registration

UNRUN; locally frozen. Registered 2026-12-09 before the sealed run. The seal (results/freeze.json) covers this file, src/pbt_budget.py, scripts/run_study.py, tests/test_pbt_budget.py, environment/pyproject.toml and environment/uv.lock. Before the seal, only the development slice was analysed with the models (results/dev/); the full-cohort Fig. 24 counts were seen in the reading stage (results/exposure-ledger.md).

## Question

From what a developer sees after Hypothesis's default 100 inputs, can one estimate how many more mutations a 500-input budget would find? In the released sweep, 500 inputs found 337 mutations and 100 inputs had found 291 of them (the paper's 86%). The question is whether a model fit on the first 100 inputs alone recovers that 86% without the 500-input run.

## Hypothesis

After a deterministic first input (the simplest example, or a replayed failure), each random input finds a given mutation with a chance p that differs across mutations. A shifted beta-geometric (sBG) model, p ~ Beta(a, b), fit on inputs 2 to 100, predicts the share of 500-input finds already found at 100 inputs within 3 percentage points of the observed share, and has smaller absolute error than a Goel-Okumoto model (one shared exponential hazard), with the 95% cluster-bootstrap interval of the difference above zero.

## Data

- mutation-testing/data/param_sweep_times_df.csv, sha256 466d767afe98e0addfcfd1c63f9273d624ddc6fbdb08fb6215080ba98ad8cea4: 37,247 (project, mutation, PBT) rows over 37 projects, 3,219 mutations.
- mutation-testing/data/tested_detections.csv, sha256 ed80f8c1545ad634248465726b6837b59f4138687d5daed8024edb8af13e80e0 (Table 5 replay only).
- Kind: released-output replay. Nothing in the sweep is rerun.

## Evaluation cohort

- Rule (fixed now): every mutation in the released sweep, all 37 projects, unit = (filename, mutation). First-detection input K = min over that mutation's rows with status Killed and a recorded foundidx of foundidx + 1 (the notebook's Fig. 24 rule); K is infinite if there is no such row. V = the largest validcount over the mutation's rows.
- View at the cutoff c = 100: mutations with K <= 100 are observed with their K; the others survived min(V, 100) inputs and are at risk beyond 100 only if V >= 100. Nothing at K > 100 enters any fit.
- Target: observed additions A = number with 100 < K <= 500; observed share S = D(100) / D(500), D(k) = number with K <= k.
- Development slice (used before the seal): projects with sha256(name) divisible by 4. Held-out set for a secondary result: the other projects.

## Methods

All fits use only the view at c = 100 and model inputs after the first: j = K - 1 for found mutations with K >= 2, and survival lengths min(V, c) - 1.

- sBG (hypothesis model): P(J = j) = B(a + 1, b + j - 1) / B(a, b), survival B(a, b + j) / B(a, b); maximum likelihood with right censoring; L-BFGS-B from four fixed starts on log a, log b, each bounded to [-10, 10]; a fit at a bound is flagged. Predicted additions = (number at risk at c) x (1 - S(H - 1) / S(c - 1)), H = 500.
- Goel-Okumoto (control): non-homogeneous Poisson process on j with mean a(1 - exp(-b j)), maximum likelihood on detection times in (0, c - 1], L-BFGS-B with bounds on log a and log b. On the development slice this fit went to its constant-rate limit (b near 0), so in practice it is a linear extrapolation of the find rate over inputs 2 to 100. Predicted additions = m(H - 1) - m(c - 1).
- Musa-Okumoto (second control): mean ln(1 + lambda theta j) / theta, same fitting and prediction.
- none (reference): predicts 0 additions, which is what stopping at 100 inputs assumes.
- Predicted share = D(100) / (D(100) + predicted additions). Error = 100 x (predicted share - S), in percentage points.
- Baseline replay in the same run: Fig. 24 counts and shares and Table 5 means, checked against the tolerances in BASELINE_FIDELITY.md.

## Control

Goel-Okumoto with the same input-1 split and the same censored view: equally informed (identical data, identical cutoff), differs only in assuming one shared hazard. Musa-Okumoto is a second control with a decreasing hazard but no per-mutation heterogeneity. The "none" model is the status quo of reading the 100-input run at face value.

## Primary endpoint

Changed before the seal after the discriminating-power check (see that section): the primary endpoint is the paired comparison D = |error(Goel-Okumoto)| - |error(sBG)| at c = 100, H = 500 on the full cohort, in percentage points, with a 95% percentile project-cluster bootstrap interval (B = 2,000, seed 0). Numerical target: D > 0 with the interval above 0 (sBG more accurate than one shared hazard). Co-primary, reported with the same interval: the sBG error itself, with point target |error| <= 3.0 points; whether its interval is narrow enough to act on is part of the answer, not a precondition.

## Analysis plan

- Independent unit: the project. The bootstrap resamples the 37 projects with replacement (26 of them contribute any PBT find) and refits every model in every replicate; each resampled copy of a project is a separate cluster.
- Sample size and minimum detectable effect: the cohort is fixed by the artifact (37 projects, 3,219 mutations, 46 late finds observed in the reading-stage diagnostic). The development-slice check (results/dev/baseline-dev.json) is used to project the full-cohort interval half-width; see the discriminating-power note below.
- Discordant-pair floor: not a paired binary design. The analogous floor: the endpoint is reported as resolvable only if the cohort has at least 20 late finds (A >= 20); the held-out secondary needs A >= 10.
- Equivalence margin for a tie: sBG and Musa-Okumoto tie if the 95% interval of |error(MO)| - |error(sBG)| lies inside plus or minus 2 points.
- Decision on the primary comparison: supported if the D interval lies above 0; reversed if it lies below 0 (one shared hazard is more accurate); a tie if it lies inside plus or minus 2 points; inconclusive otherwise, or if A < 20.
- Decision on the co-primary accuracy: accurate if |error(sBG)| <= 3; under-predicts the late finds if error > 3 (predicted share too high); over-predicts if error < -3. Reliability for action (Harsh's question 1): the estimate is called reliable at this cohort size only if the sBG interval half-width is at most 6 points; otherwise the result is reported as "point estimate close or not, but not reliable enough to act on across projects".
- Seeds: primary seed 0 with B = 2,000; seeds 1 to 4 with B = 1,000 each to show the interval does not depend on the seed (endpoints expected within 0.5 points of each other).
- Discriminating power (checked on the development slice before the seal), two runs, both kept:
  - results/dev/ (first attempt, 444.6 s): the sBG fit with unbounded Nelder-Mead ran to a = 5.5e11, b = 5.5e15 with a positive log-likelihood, a numerical failure of betaln at huge arguments, and predicted 0 additions. Fixed before the seal by bounding log a and log b to [-10, 10] and switching all three fits to L-BFGS-B with bounds; the fit reports at_bound.
  - results/dev2/ (bounded fits, 65.6 s, B = 500, seed 11): 8 of 37 projects in the slice, 6 with any find; D(1) = 29, D(20) = 30, D(100) = 35, D(350) = 48, D(500) = 59, so the cumulative ordering and the input-1 dominance of the paper hold on the slice (29 of 59 at input 1, the largest single-input share). Observed share at 100: 35/59 = 59.3% (24 late finds). Errors: sBG +2.5 points (21.6 predicted additions), Goel-Okumoto -0.24, Musa-Okumoto -0.24, none +40.7. Both reliability-growth fits went to the constant-rate limit (b about 3e-7), so on this data they act as a linear extrapolation of the find rate over inputs 2 to 100.
  - Interval widths on the slice: sBG error [-13.3, 46.4]; GO minus sBG absolute error [-8.0, 3.1]. Scaled by sqrt(8/37), the projected full-cohort half-width is 13.9 points for the sBG error and about 2.6 points for the paired difference.
  - Consequence: the original primary target (sBG within 3 points with an interval) cannot be resolved at 37 projects, because late finds concentrate in a few projects and the project bootstrap spreads the error by more than 10 points. The paired model difference cancels most of that project-to-project variation and can resolve a difference of about 3 points. So the primary endpoint was changed to the paired comparison, and the accuracy of sBG became a co-primary with an explicit reliability rule. This change was made before the seal and before any model was fit to the full cohort.

## Secondary measures

- Held-out projects only (not in the development slice): the same endpoint and interval (B = 1,000).
- Cutoff stress: c in {20, 50, 100, 200}, H = 500, all models, B = 1,000.
- Leave-one-project-out range of the sBG error (37 refits) and leave-one-test-out range over every (project, test) with at least one recorded find.
- Pair level: the same endpoint with (project, mutation, test) as the unit.
- Ablation of the mechanism: sBG fit from input 1 (no deterministic first-input split).
- Decision rule (Harsh's question 1): per project with any find by 100, flag "raise the budget" when predicted additions >= 0.5; report how many flags agree with an observed late find.

## Costs

CPU only. Each bootstrap replicate refits three two-parameter likelihoods on binned counts. About 11,000 endpoint evaluations plus 37 and about 100 leave-one-out refits; run through `prt heavy`. No downloads, no GPU, no paid service.

## Rerun tolerance

A full clean rerun (new run directory, same seal, same inputs) must reproduce every point estimate to 1e-9 and every bootstrap interval exactly, since all seeds are fixed and the fits are deterministic. Any difference is a failure to report, not to average.

## Failure handling

- A runner exit with an error keeps its run directory, progress.jsonl and receipt; the fix goes in AMENDMENT-1.md and a new run directory.
- A fit that hits a parameter bound or fails to converge is reported with its parameters, not dropped; bootstrap replicates with a non-finite error are counted and excluded, and the count is reported next to the interval.
- If the baseline replay misses its tolerance, the extension still runs, and the discrepancy is reported before any extension result.

## Validation scope

- Unit tests on synthetic data (tests/test_pbt_budget.py): notebook-rule equivalence for Fig. 24, the censored view, parameter recovery for sBG and Goel-Okumoto on simulated data, the bootstrap keeping projects whole, the runner refusing to run without a seal or into an existing directory, and an end-to-end runner smoke test on a synthetic 6-project sweep (--smoke, bootstrap size 3; the sealed run never uses --smoke). 9 tests passed at registration.
- A separately implemented local validation of the Fig. 24 counts (stdlib csv) and of one sBG fit (direct likelihood grid) is planned for the validation stage.
- Not validated: whether the sweep's foundidx values match the raw logs (the CSV-building script is not released).

## Unrun

- A second random sweep per (test, mutation) pair, which would measure Hypothesis's own run-to-run variation: needs the 37 project environments; command per project: `mutmut run --use-subset-size 100 --test-time-multiplier 2` with the forked Hypothesis set to 500 examples (mutation-testing/run_mutation_testing.sh).
- Separating database replay from the all-zeros first example at foundidx 0: needs the sweep rerun with the example database disabled (`settings(database=None)`).
- Matching sweep mutations to main-run mutations: needs the mutation-id mapping from the authors.
