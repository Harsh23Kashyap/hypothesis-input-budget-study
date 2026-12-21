# Claims

Every sentence and number that may appear on the site or in the email. Evidence paths are relative to the package root; the label is the evidence label from the package standard. The machine-readable copy is claims.json.

## C1

Using the notebook's own rule, 185, 257, 291 and 322 of 337 mutations are found within 1, 20, 100 and 350 inputs (54.9%, 76.3%, 86.4%, 95.5%); the paper reports 55%, 76%, 86% and 96%.

- Label: released-output replay
- Evidence: results/run-3/baseline.json#/fig24_counts, results/run-3/baseline.json#/checks, results/amendment-1-validation.json#/recomputed/fig24_counts, BASELINE_FIDELITY.md
- Display values: 185, 257, 291, 322, 337, 1, 20, 100, 350, 54.9%, 76.3%, 86.4%, 95.5%, 55%, 76%, 86%, 96%

## C2

All 12 Table 5 means are within 0.0005 of the paper's printed values.

- Label: released-output replay
- Evidence: results/run-3/baseline.json#/checks/table5, results/amendment-1-validation.json#/recomputed/table5
- Display values: 12, 5, 0.0005

## C3

46 of 337 mutations (13.6%) were first found between input 101 and input 500.

- Label: released-output replay
- Evidence: results/run-3-decision.json#/primary/observed_additions, results/run-3-decision.json#/primary/found_by_500
- Display values: 46, 337, 13.6%, 101, 500

## C4

All 46 late finds come from 2 of the 26 projects with any find: hyperlink (24) and hpack (22).

- Label: released-output replay
- Evidence: results/run-3-decision.json#/decision_rule/late_find_projects, results/run-3-decision.json#/decision_rule/n_projects
- Display values: 46, 2, 26, 24, 22

## C5

Across projects (the sealed result): D = |error(Goel-Okumoto)| - |error(sBG)| = 6.85 points, 95% project-cluster interval -5.31 to 9.83 (B = 2,000, resampling stream 0), so the sealed decision is inconclusive. This is a bootstrap interval over the 37 projects, not a prediction interval for a new project, and only 2 projects carry late finds.

- Label: separately implemented local validation
- Evidence: results/run-3-decision.json#/primary, results/amendment-1-validation.json#/recomputed/primary_endpoint, results/amendment-1-rerun.json
- Display values: 6.85, 95%, -5.31, 9.83, 2,000, 0, 37, 2

## C6

The validator's own bootstrap (B = 10,000, resampling stream 20261209) gives -5.19 to 9.97 for D, the same decision.

- Label: separately implemented local validation
- Evidence: results/amendment-1-validation.json#/recomputed/bootstrap/ci95/d_go
- Display values: 10,000, 20261209, -5.19, 9.97

## C7

sBG predicts 22.4 more mutations from inputs 101 to 500 against 46 observed: a predicted share of 92.8% against the observed 86.4%, error +6.49 points, interval -5.33 to 18.42.

- Label: separately implemented local validation
- Evidence: results/run-3-decision.json#/co_primary, results/amendment-1-validation.json#/recomputed/endpoint_c100
- Display values: 22.4, 101, 500, 46, 92.8%, 86.4%, +6.49, -5.33, 18.42

## C8

Across projects, the sBG interval's half-width is 11.88 points, above the 6-point reliability limit, so by the sealed rule the estimate is not reliable enough to act on; the interval is a bootstrap over these 37 projects, not a prediction interval for a new project (C5).

- Label: separately implemented local validation
- Evidence: results/run-3-decision.json#/co_primary/half_width, PROTOCOL.md
- Display values: 11.88, 6, 37

## C9

Goel-Okumoto, the control with one shared hazard, predicts 0.9 more mutations against 46 observed; its error of +13.34 points is almost the same as the +13.65 of predicting none.

- Label: separately implemented local validation
- Evidence: results/run-3-decision.json#/errors_pp, results/amendment-1-validation.json#/recomputed/endpoint_c100/predicted_additions
- Display values: 0.9, 46, +13.34, +13.65

## C10

Musa-Okumoto, the second control named in the sealed PROTOCOL.md with a tie rule but no decision rule of its own, has error +3.21 points; across projects, |error(Musa-Okumoto)| - |error(sBG)| = -3.28 points as a point estimate (interval -5.37 to 5.62), neither a win nor a tie under the 2-point margin, so the comparison is post hoc and inconclusive.

- Label: separately implemented local validation
- Evidence: results/run-3-decision.json#/musa_okumoto_vs_sbg, results/run-3-decision.json#/errors_pp/musa_okumoto
- Display values: +3.21, -3.28, -5.37, 5.62, 2

## C11

Per project, sBG predicts 10.7 late finds for hyperlink (24 observed) and 51.1 for hpack (22 observed).

- Label: separately implemented local validation
- Evidence: results/run-3-decision.json#/decision_rule/late_find_projects
- Display values: 10.7, 24, 51.1, 22

## C12

Leave-one-project-out, the sBG error ranges from 0.23 to 7.58 points over 37 refits; leave-one-test-out over 147 full pytest ids, from 1.11 to 7.48.

- Label: separately implemented local validation
- Evidence: results/run-3-decision.json#/lopo_sbg_error_pp, results/run-3-decision.json#/loto_sbg_error_pp, results/amendment-1-validation.json#/recomputed/loto_min_max
- Display values: 0.23, 7.58, 37, 147, 1.11, 7.48

## C13

A rule that raises the budget when a project's predicted additions are at least 0.5 flags 10 of 26 projects: both projects with late finds and 8 without.

- Label: separately implemented local validation
- Evidence: results/run-3-decision.json#/decision_rule
- Display values: 0.5, 10, 26, 8

## C14

On the 29 held-out projects (22 late finds, all from hpack, so this check covers hpack only), the sBG error is +0.52 points (interval -6.25 to 6.23) and D is 7.22 (interval -6.22 to 10.80): inconclusive.

- Label: separately implemented local validation
- Evidence: results/run-3-decision.json#/heldout, results/amendment-1-validation.json#/recomputed/heldout_error_pp
- Display values: 29, 22, +0.52, -6.25, 6.23, 7.22, -6.22, 10.80

## C15

Fitting sBG from input 1, without the first-input split, gives error +3.50 points, smaller than the sealed two-phase sBG's +6.49.

- Label: separately implemented local validation
- Evidence: results/run-3-decision.json#/ablation_no_first_input_split_error_pp, results/amendment-1-validation.json#/recomputed/ablation_error_pp
- Display values: 1, +3.50, +6.49

## C16

The first validation had 68 passing checks and 3 failures out of 71. The Goel-Okumoto fit stopped at a bound at cutoff 50 (error 20.121 against 20.144 at the optimum), and leave-one-test-out merged 19 same-named tests into 8 keys.

- Label: separately implemented local validation
- Evidence: results/extension-validation.json, AMENDMENT-1.md, results/validation-disposition.json
- Display values: 68, 3, 71, 50, 20.121, 20.144, 19, 8

## C17

After the sealed amendment, the validation passed 72 of 72 checks and rejected 11 of 11 planted corruptions; the primary result did not change.

- Label: separately implemented local validation
- Evidence: results/amendment-1-validation.json, results/amendment-1-run.json#/versus_run_1
- Display values: 72, 11

## C18

Clean reruns in fresh environments matched exactly: 1,050 fields for the sealed run, 1,087 for the first amended run and 588 for the fixed-cohort run, 0 differences.

- Label: clean rerun
- Evidence: results/rerun.json, results/amendment-1-rerun.json, results/amendment-2-rerun.json#/matched, results/amendment-2-rerun.json#/fields_compared
- Display values: 1,050, 1,087, 588, 0

## C19

Under the project-cluster bootstrap, resampling-stream stability missed its 0.5-point expectation: the sBG interval moved up to 1.28 points from resampling stream 0 and 1.60 pairwise over resampling streams 0 to 4.

- Label: separately implemented local validation
- Evidence: results/amendment-1-run.json#/seed_stability_pp, results/amendment-1-validation.json#/recomputed/seed_spread_pp
- Display values: 0.5, 1.28, 0, 1.60, 4

## C20

foundidx 0 covers 988 of 1,213 PBT-kill rows; whether any of them came from example-database replay is unresolved, since under the pinned fork's default phases a stored example is never replayed and a replayed failure prints no statistics.

- Label: authored diagnostic
- Evidence: READ_COVERAGE.json, AMENDMENT-8.md
- Display values: 0, 988, 1,213

## C21

The fixed-cohort interval is a post hoc within-cohort analysis: AMENDMENT-2.md, a locally hash-sealed protocol, set it out before any interval under it was computed but after the across-projects result was known to be inconclusive; it holds the 37 projects fixed and does not carry to a new project.

- Label: locally frozen
- Evidence: AMENDMENT-2.md, results/freeze-amendment-2-design.json, results/freeze-amendment-2.json, results/run-5/decision.json#/label
- Display values: 2, 37

## C22

Post hoc, within the cohort: with the 37 projects held fixed and the 3,219 mutations resampled within each project, D = 6.85 points has a 95% interval of 5.46 to 8.20 (B = 10,000, resampling stream 0, 0 non-finite replicates): supported (fixed cohort), for these 37 projects only. D is a difference in absolute errors, so this is a fixed-cohort accuracy difference; by the identity in C31 it is also the difference between the two predicted shares, and the cohort still includes test_hostnames_idn. For a new project the across-projects interval stands.

- Label: separately implemented local validation
- Evidence: results/run-5/decision.json#/primary, results/run-5/decision.json#/non_finite_replicates/seed0, results/amendment-2-validation.json#/recomputed/stratified_bootstrap/ci95/d_go, results/amendment-2-rerun.json#/matched
- Display values: 37, 3,219, 6.85, 95%, 5.46, 8.20, 10,000, 0

## C23

On the fixed cohort, the sBG error of +6.49 points has interval 2.78 to 10.33 (half-width 3.78, inside the 6-point reliability limit). The point estimate misses the 3-point target, which the sealed rule labels under-predicting the late finds, but the interval's lower end is below 3, so the interval itself does not show a miss.

- Label: separately implemented local validation
- Evidence: results/run-5/decision.json#/co_primary, results/amendment-2-validation.json#/recomputed/stratified_bootstrap/ci95/sbg
- Display values: +6.49, 2.78, 10.33, 3.78, 6, 3

## C24

On the same fixed cohort, the post hoc comparison with Musa-Okumoto gives |error(Musa-Okumoto)| - |error(sBG)| = -3.28 points, interval -4.03 to -2.23, reversed (fixed cohort); this cohort includes test_hostnames_idn and was not refit without it.

- Label: separately implemented local validation
- Evidence: results/run-5/decision.json#/musa_okumoto_vs_sbg, results/amendment-2-validation.json#/recomputed/stratified_bootstrap/ci95/d_mo
- Display values: -3.28, -4.03, -2.23

## C25

Descriptive: at pair level (37,247 (project, mutation, test) units, 52 late finds), the fixed-cohort D = 2.79 points, interval 2.26 to 3.31 (B = 1,000); it resamples the rows as if independent, though pairs of one mutation share it, so the interval is likely too narrow and carries no inferential label, and it includes test_hostnames_idn.

- Label: separately implemented local validation
- Evidence: results/run-5/secondary.json#/pair_level, results/amendment-2-validation.json#/recomputed/pair_stratified_bootstrap
- Display values: 37,247, 52, 2.79, 2.26, 3.31, 1,000

## C26

A validator written by an agent that did not write the fixed-cohort code ran its own stratified bootstrap (B = 10,000, resampling stream 20261210): D 5.46 to 8.19, largest endpoint gap over 8 intervals 0.10 points; it passed 72 of 72 checks and rejected 17 of 17 planted corruptions.

- Label: separately implemented local validation
- Evidence: results/amendment-2-validation.json#/recomputed/stratified_bootstrap, results/amendment-2-validation.json#/checks/69, results/amendment-2-validation.json#/passed, results/amendment-2-validation.json#/corruption_tests
- Display values: 10,000, 20261210, 5.46, 8.19, 8, 0.10, 72, 17

## C27

Fixed-cohort resampling-stream stability met its 0.5-point expectation: over resampling streams 1 to 9 (B = 2,000 each), the largest endpoint deviation from resampling stream 0 is 0.21 points for sBG, 0.11 for D(Goel-Okumoto) and 0.18 for D(Musa-Okumoto).

- Label: separately implemented local validation
- Evidence: results/run-5/decision.json#/seed_stability, results/amendment-2-validation.json#/recomputed/seed_spread_pp
- Display values: 0.5, 1, 9, 2,000, 0.21, 0, 0.11, 0.18

## C28

The result matches the Failure outcome that GAP.md listed before the analysis; GAP.md is not in a seal list, so this is not a pre-registered outcome: every model misses by more than 3 points in the same direction (Goel-Okumoto +13.34, sBG +6.49, Musa-Okumoto +3.21).

- Label: separately implemented local validation
- Evidence: GAP.md, results/run-3-decision.json#/errors_pp, results/run-7/analysis.json#/A4_refit/released_refit
- Display values: 3, +13.34, +6.49, +3.21

## C29

The sealed hypothesis is not confirmed: sBG missed its 3-point target as a point estimate (+6.49), and the D interval crosses 0, so the sealed test is inconclusive; Musa-Okumoto's absolute error was smaller by 3.28 points as a point estimate (-3.28, interval -5.37 to 5.62 across projects, inconclusive), and sBG's own no-split ablation had error +3.50.

- Label: separately implemented local validation
- Evidence: PROTOCOL.md, results/run-3-decision.json#/co_primary, results/run-3-decision.json#/musa_okumoto_vs_sbg, results/run-3-decision.json#/ablation_no_first_input_split_error_pp
- Display values: 3, +6.49, 3.28, -3.28, -5.37, 5.62, +3.50

## C30

The 6-point reliability limit and the 2-point tie margin are in the sealed PROTOCOL.md; the 2-point tolerance for the fixed-cohort validator was set later, in AMENDMENT-2.md, so it is post-seal.

- Label: locally frozen
- Evidence: PROTOCOL.md, results/freeze.json, AMENDMENT-2.md, results/freeze-amendment-2-design.json
- Display values: 6, 2

## C31

When both errors are positive, D = p_GO - p_sBG, the two models' predicted shares found by 100 inputs (99.69% minus 92.84% = 6.85 on the released sweep), so the observed late finds cancel; Goel-Okumoto's error (+13.34) is close to that of predicting none (+13.65).

- Label: separately implemented local validation
- Evidence: results/run-7/analysis.json#/A4_refit/released_refit, results/amendment-3-validation.json#/recomputed/A4_released_refit, results/amendment-3-validation.json#/checks/43
- Display values: 99.69%, 92.84%, 6.85, 100, +13.34, +13.65

## C32

AMENDMENT-3 ran hpack and hyperlink 20 times each with distinct seeds, 500 inputs and the example database off: 3,879 sessions, 0 errors, 0 timeouts, all 20 runs complete.

- Label: actual local execution
- Evidence: AMENDMENT-3.md, results/amendment-3-run.json#/sessions, results/run-7/run-end.json, results/freeze-amendment-3.json
- Display values: 20, 500, 3,879, 0

## C33

Over the 20 runs, late finds per run averaged 39.6 (SD 5.94, range 28 to 52); the released 46 lies within that range, near its upper end: 17 runs fall below it, 1 equals it and 2 are above.

- Label: separately implemented local validation
- Evidence: results/run-7/analysis.json#/A1_late_finds/total_late, results/run-7/analysis.json#/A1_late_finds/released_position, results/amendment-3-validation.json#/recomputed/A1_total_late, results/amendment-3-validation.json#/recomputed/A1_released_position
- Display values: 20, 39.6, 5.94, 28, 52, 46, 17, 1, 2

## C34

hpack averaged 22.35 late finds per run (15 to 32; released 22) and hyperlink 17.25 (8 to 25; released 24).

- Label: separately implemented local validation
- Evidence: results/run-7/analysis.json#/A1_late_finds/late, results/amendment-3-validation.json#/recomputed/A1_late
- Display values: 22.35, 15, 32, 22, 17.25, 8, 25, 24

## C35

Found within 500 inputs in every run, in none and in some: hpack 35, 10 and 53 of 98 ids; hyperlink 2, 0 and 73 of 75.

- Label: separately implemented local validation
- Evidence: results/run-7/analysis.json#/A2_per_id/hpack, results/run-7/analysis.json#/A2_per_id/hyperlink, results/amendment-3-validation.json#/recomputed/A2_counts
- Display values: 500, 35, 10, 53, 98, 2, 0, 73, 75

## C36

All 3 released foundidx-0 pairs of these two projects are found at the first input in 20 of 20 database-free runs, so none of them needs database replay; they are 3 of the sweep's 988 foundidx-0 kill rows.

- Label: separately implemented local validation
- Evidence: results/run-7/analysis.json#/A3_first_input, results/amendment-3-validation.json#/recomputed/A3, READ_COVERAGE.json
- Display values: 3, 0, 20, 988

## C37

Refit per run, D has median 6.86 (6.49 to 7.30, SD 0.22) and is above 0 in 20 of 20 runs, an empirical result; the sealed label is stable across runs. Because both errors stayed positive in every run, D there is a difference of the two predicted shares (C38), so its stability says nothing about which model is accurate. The sBG error has median 4.87 points (1.04 to 8.88) and is within 3 points in 2 of 20; Musa-Okumoto, a post hoc comparator, is closer than sBG in 18 of 20.

- Label: separately implemented local validation
- Evidence: results/run-7/analysis.json#/A4_refit/summary, results/run-7/analysis.json#/A4_refit/runs_D_positive, results/run-7/analysis.json#/A4_refit/runs_sbg_within_3, results/run-7/analysis.json#/A4_refit/runs_mo_closer_than_sbg, results/amendment-3-validation.json#/recomputed/A4_runs
- Display values: 6.86, 6.49, 7.30, 0.22, 0, 20, 4.87, 1.04, 8.88, 3, 2, 18

## C38

When both errors are positive, D = p_GO - p_sBG and the observed late finds cancel; that cancellation is algebraic. The spread that remains across runs (SD 0.22, against 5.94 for the late finds) is the run-to-run variation of the two fitted predicted shares, so D's stability says nothing about which model is accurate.

- Label: separately implemented local validation
- Evidence: results/run-7/analysis.json#/A4_refit/summary/D, results/run-7/analysis.json#/A1_late_finds/total_late, results/amendment-3-validation.json#/checks/43
- Display values: 0.22, 5.94

## C39

hpack mutant identity is not confirmed: the best mapping agrees with the released found-test set on 79 of 98 ids and leads the next by 1 id (the sealed rule needs 5); replicate runs agree on 74 to 84 of 98 per run.

- Label: separately implemented local validation
- Evidence: results/run-7/analysis.json#/identity, results/amendment-3-validation.json#/recomputed/identity, results/amendment-3-identity-check.json#/replicate_agreement/hpack
- Display values: 79, 98, 1, 5, 74, 84

## C40

hyperlink's test_hostnames_idn fails on unmutated code in 5 of 20 baseline sessions, all after input 100; in the released sweep it is the only PBT that finds 21 of hyperlink's 24 late finds.

- Label: authored diagnostic
- Evidence: results/amendment-3-idn-check.json#/baseline_failures_of_test, results/amendment-3-idn-check.json#/released_sweep, results/run-7/analysis.json#/A3_first_input/baseline
- Display values: 5, 20, 100, 21, 24

## C41

In the 20 fresh runs, 323 of the 345 hyperlink late finds come from that test alone; without it, hyperlink has 0 to 3 late finds per run.

- Label: authored diagnostic
- Evidence: results/amendment-3-idn-check.json#/summary
- Display values: 20, 323, 345, 0, 3

## C42

A second implementation parsed all 3,879 receipts with its own parser and refit with its own likelihoods: 44 of 44 checks passed, 17 of 17 planted corruptions rejected, refits within 0.01 points.

- Label: separately implemented local validation
- Evidence: results/amendment-3-validation.json#/passed, results/amendment-3-validation.json#/checks, results/amendment-3-validation.json#/corruption_tests
- Display values: 3,879, 44, 17, 0.01

## C43

A clean re-execution of 30 replicate sessions in fresh venvs matched 340 of 340 tests exactly, and the sealed analysis rerun matched 1,536 of 1,536 values.

- Label: clean rerun
- Evidence: results/amendment-3-rerun.json#/sessions, results/amendment-3-rerun.json#/analysis, results/amendment-3-rerun.json#/matched
- Display values: 30, 340, 1,536

## C44

AMENDMENT-4 ran hyperlink's test_hostnames_idn alone on unmutated hyperlink in 400 sessions with fresh seeds, 500 inputs and the example database off; 400 of 400 ended normally (0 errors, 0 timeouts).

- Label: actual local execution
- Evidence: AMENDMENT-4.md, results/freeze-amendment-4.json, results/amendment-4-run.json#/run_end, results/run-8/run-end.json
- Display values: 400, 500, 0

## C45

test_hostnames_idn fails on unmutated hyperlink in 97 of 400 sessions, 24.3% (95% interval 20.3% to 28.7%); 87 of the 97 failures come after input 100 (89.7%, 82.1% to 94.3%).

- Label: separately implemented local validation
- Evidence: results/run-8/analysis.json#/E1_failure_rate/rate, results/run-8/analysis.json#/E1_failure_rate/share_of_failures_after_100, results/run-8/analysis.json#/E1_failure_rate/labels, results/amendment-4-validation.json#/recomputed/E1
- Display values: 97, 400, 24.3%, 20.3%, 28.7%, 87, 100, 89.7%, 82.1%, 94.3%

## C46

Failures fall between input 65 and input 492 (median 258); 10 of 400 sessions fail within the default 100 inputs and 87 of 400 (21.8%) in inputs 101 to 500.

- Label: separately implemented local validation
- Evidence: results/run-8/analysis.json#/E1_failure_rate/found_at_summary, results/run-8/analysis.json#/E1_failure_rate/fail_within_100, results/run-8/analysis.json#/E1_failure_rate/fail_after_100_within_500, results/amendment-4-validation.json#/recomputed/E1
- Display values: 65, 492, 258, 10, 400, 100, 87, 21.8%, 101, 500

## C47

In 97 of 97 failures the first exception is idna.core.IDNAError "Domain too long"; the falsifying hostnames have an approximate encoded length of 254 to 299 bytes, over the 253-byte DNS limit.

- Label: separately implemented local validation
- Evidence: results/run-8/analysis.json#/E2_cause/first_exception_counts, results/run-8/analysis.json#/E2_cause/first_message_counts, results/run-8/analysis.json#/E2_cause/approx_ascii_bytes_min, results/run-8/analysis.json#/E2_cause/approx_ascii_bytes_max, results/amendment-4-validation.json#/checks/29, results/amendment-4-validation.json#/checks/30
- Display values: 97, 254, 299, 253

## C48

On hyperlink mutants that no other PBT finds (73 ids, 1,435 sessions), the test fails in 372 sessions (25.9%, 23.7% to 28.3%) against 24.3% on unmutated code, a difference of +1.7 points (-3.2 to 6.5): the two rates are not distinguished. The 73 ids were selected by an outcome, so this is a rate difference over a selected set, not a causal bound, and it says nothing about any single mutant.

- Label: separately implemented local validation
- Evidence: results/run-8/analysis.json#/S1_mutant_sessions_vs_unmutated, results/amendment-4-validation.json#/recomputed/S1
- Display values: 73, 1,435, 372, 25.9%, 23.7%, 28.3%, 24.3%, +1.7, -3.2, 6.5

## C49

Without the test, 25 of the released 46 late finds remain late finds (54.3%): hpack 22 of 22, hyperlink 3 of 24. This is a count over the whole sweep, so no interval is given.

- Label: separately implemented local validation
- Evidence: results/run-8/analysis.json#/E4_late_finds_surviving/released, results/amendment-4-validation.json#/recomputed/E4_released
- Display values: 25, 46, 54.3%, 22, 3, 24

## C50

With the test removed, the notebook's rule finds 185, 257, 288 and 308 of 313 mutations within 1, 20, 100 and 350 inputs (59.1%, 82.1%, 92.0%, 98.4%), and the share that inputs 101 to 500 add falls from 13.6% to 8.0%.

- Label: authored diagnostic
- Evidence: results/amendment-4-fig24-check.json#/without_idn, results/amendment-4-fig24-check.json#/with_idn, results/run-8/analysis.json#/E3_refit_without_idn/released/without_idn/observed_share, scripts/check_fig24_without_idn_a4.py
- Display values: 185, 257, 288, 308, 313, 1, 20, 100, 350, 59.1%, 82.1%, 92.0%, 98.4%, 101, 500, 13.6%, 8.0%

## C51

Post hoc sensitivity analysis: refit on the released sweep without the test, D = 6.69 (-5.33 to 10.00), still inconclusive; sBG's error falls from +6.49 to +1.11 points (-5.46 to 6.08, half-width 5.77). These numbers fall inside the sealed PROTOCOL.md thresholds for the labels accurate and reliable, but no label applies: the test was removed after the fact, +1.11 is the minimum of 147 leave-one-test-out refits, the interval crosses the 3-point target and 22 of the 25 remaining late finds are in hpack.

- Label: separately implemented local validation
- Evidence: results/run-8/analysis.json#/E3_refit_without_idn/released/without_idn, results/run-8/analysis.json#/E3_refit_without_idn/released/bootstrap_sealed, results/run-8/analysis.json#/E3_refit_without_idn/released/labels_sealed_rules_B_sealed, results/amendment-4-validation.json#/recomputed/E3_released_without_idn, results/amendment-4-validation.json#/recomputed/E3_bootstrap_B2000
- Display values: 6.69, -5.33, 10.00, +6.49, +1.11, -5.46, 6.08, 5.77, 147, 3, 22, 25

## C52

Without the test (post hoc sensitivity analysis), Goel-Okumoto's error falls from +13.34 to +7.81 and Musa-Okumoto's moves from +3.21 to -2.18; |error(Musa-Okumoto)| - |error(sBG)| is +1.07 (-4.26 to 6.35), neither a win nor a tie, so inconclusive.

- Label: separately implemented local validation
- Evidence: results/run-8/analysis.json#/E3_refit_without_idn/released/with_idn, results/run-8/analysis.json#/E3_refit_without_idn/released/without_idn, results/run-8/analysis.json#/E3_refit_without_idn/released/bootstrap_sealed/ci95/D_musa_okumoto, results/amendment-4-validation.json#/recomputed/E3_released_without_idn
- Display values: +13.34, +7.81, +3.21, -2.18, +1.07, -4.26, 6.35

## C53

Over the 20 run-7 runs without the test (post hoc, after the test was chosen), sBG is within 3 points in 19 of 20 (2 of 20 with it) and Musa-Okumoto is closer than sBG in 3 of 20 (18 of 20 with it); sBG's error has median +0.42 (-2.38 to 3.95) and late finds median 22.5 (16 to 33).

- Label: separately implemented local validation
- Evidence: results/run-8/analysis.json#/E3_refit_without_idn/run7/summary, results/run-8/analysis.json#/E3_refit_without_idn/run7/runs_sbg_within_3, results/run-8/analysis.json#/E3_refit_without_idn/run7/runs_mo_closer_than_sbg, results/run-7/analysis.json#/A4_refit/runs_sbg_within_3, results/run-7/analysis.json#/A4_refit/runs_mo_closer_than_sbg, results/amendment-4-validation.json#/recomputed/E3_run7
- Display values: 20, 3, 19, 2, 18, +0.42, -2.38, 3.95, 22.5, 16, 33

## C54

In run-7 the share of late finds that remain without the test ranges from 40.0% to 75.0% per run, mean 59.8% (95% interval of the mean 56.0% to 63.6%, 2 projects only).

- Label: separately implemented local validation
- Evidence: results/run-8/analysis.json#/E4_late_finds_surviving/run7/share, results/run-8/analysis.json#/E4_late_finds_surviving/run7/share_mean_ci95_over_runs, results/amendment-4-validation.json#/recomputed/E4_run7_share_mean
- Display values: 40.0%, 75.0%, 59.8%, 56.0%, 63.6%, 2

## C55

AMENDMENT-4 was hash-sealed before any of its 400 sessions ran but written after the sealed hypothesis had failed and after a post hoc diagnostic had named the test; its refit is a sensitivity analysis, not 21 corrected kills, and the sealed result stands as reported.

- Label: locally frozen
- Evidence: AMENDMENT-4.md, results/freeze-amendment-4.json, results/amendment-4-run.json#/seals
- Display values: 400, 21

## C56

The sealed leave-one-test-out had already pointed at this test: of 147 single-test removals, dropping test_hostnames_idn gives the smallest sBG error, +1.11. Because that test was chosen after the fact and +1.11 is the minimum of 147 refits, the figure is optimistic for sBG.

- Label: released-output replay
- Evidence: results/run-3/secondary.json#/loto_sbg_error_pp/min, results/run-3/secondary.json#/loto_sbg_error_pp/by_test
- Display values: 147, +1.11

## C57

Without the test, both errors are positive in only 13 of 20 run-7 runs, so D = p_GO - p_sBG holds in those 13; D = |error(Goel-Okumoto)| - |error(sBG)| holds in all 20 by definition.

- Label: separately implemented local validation
- Evidence: results/amendment-4-validation.json#/notes/amendment_3_identity_note_sign, results/run-8/analysis.json#/E3_refit_without_idn/run7/per_run
- Display values: 13, 20

## C58

A second implementation of AMENDMENT-4 passed 69 of 69 checks and rejected 23 of 23 planted corruptions; its bootstrap interval ends are within 0.22 points of the sealed analysis.

- Label: separately implemented local validation
- Evidence: results/amendment-4-validation.json#/passed, results/amendment-4-validation.json#/checks, results/amendment-4-validation.json#/corruption_tests, results/amendment-4-validation.json#/recomputed/E3_bootstrap_B2000
- Display values: 69, 23, 0.22

## C59

A clean re-execution of 30 run-8 sessions in fresh venvs matched 30 of 30 exactly, and the sealed analysis rerun matched 2,266 of 2,266 values.

- Label: clean rerun
- Evidence: results/amendment-4-rerun.json#/sessions, results/amendment-4-rerun.json#/analysis, results/amendment-4-rerun.json#/matched
- Display values: 30, 2,266

## C60

Descriptive check on the released sweep: test_hostnames_idn records a find for 26 of hyperlink's 75 mutants (34.7%, 24.9% to 46.0%) against 97 of 400 unmutated run-8 sessions (24.3%), a difference of +10.4 points (-0.3 to 22.4, Fisher p = 0.063), not distinguished from 0 and not small.

- Label: authored diagnostic
- Evidence: results/amendment-5-released-check.json#/kill_rate/released, results/amendment-5-released-check.json#/kill_rate/unmutated_run8, results/amendment-5-validation.json#/recomputed/released
- Display values: 26, 75, 34.7%, 24.9%, 46.0%, 97, 400, 24.3%, +10.4, -0.3, 22.4, 0.063

## C61

Descriptive check: the released find positions of the test do not differ detectably from its failure positions on unmutated code (Kolmogorov-Smirnov D = 0.199, p = 0.335, 26 against 97), which is a non-rejection, not a match; for the 21 late-only finds against the 87 unmutated failures after input 100, D = 0.322 and p = 0.046.

- Label: authored diagnostic
- Evidence: results/amendment-5-released-check.json#/found_at/ks_all, results/amendment-5-released-check.json#/found_at/ks_late_only_vs_unmutated_after_100, results/amendment-5-validation.json#/recomputed/released/ks_all
- Display values: 0.199, 0.335, 26, 97, 21, 87, 100, 0.322, 0.046

## C62

By source-level location, 20 of the 21 late-only released finds are mutants outside src/hyperlink/hypothesis.py, the module that holds hostnames() and every function it calls: 8 in import-time code and 12 in function bodies. Execution-traced on the mutant files in this setup (AMENDMENT-6), the mutated line ran during the test in 0 of the 21 ids over 420 sessions; it ran at import for 10 ids and never for 11. AMENDMENT-7's trace on unmutated code gives 9 and 12 (C83); the one id that moves, 1083, deletes an @overload line, so the line numbers of its mutant file shift.

- Label: separately implemented local validation
- Evidence: results/amendment-5-released-check.json#/location/late_only_idn_by_group, results/amendment-5-released-check.json#/location/rule, results/amendment-5-mutant-locations.json, results/run-10/analysis.json#/T1_trace/late_only_21, results/amendment-6-validation.json#/recomputed/trace/late_only_21, results/run-11/analysis.json#/reach/groups/idn_21
- Display values: 20, 21, 8, 12, 0, 420, 10, 11, 9, 1083

## C63

AMENDMENT-5 was hash-sealed after that released-sweep check and before any of its 3,000 sessions: 75 mutants x 20 seeds = 1,500 pairs, each running unmutated and mutant hyperlink with the same seed, 500 inputs, the example database off, idna 2.10, the Hypothesis fork 6.123.4 and Python 3.12.13, with the filter_too_much and too_slow health checks suppressed.

- Label: locally frozen
- Evidence: AMENDMENT-5.md, results/freeze-amendment-5.json, results/amendment-5-run.json#/seals, results/amendment-5-run.json#/versions
- Display values: 3,000, 75, 20, 1,500, 500, 2.10, 6.123.4, 3.12.13

## C64

Run-9: 3,000 of 3,000 sessions ended normally (0 errors, 0 timeouts, 0 missing statistics); the test failed in 368 unmutated and 367 mutant sessions.

- Label: actual local execution
- Evidence: results/amendment-5-run.json#/run_end, results/run-9/analysis.json#/failure_handling
- Display values: 3,000, 0, 368, 367

## C65

In this setup, 420 of 420 same-seed pairs of the 21 released late-only mutants give the identical outcome in both arms (same totalcalls, validcount and foundidx), failing at the same input in 95 and in neither in 325; none is detected as mutant-attributable under the sealed criterion. Each mutant's paired excess is 0.0 points, with upper 95% bounds of 9.1 to 17.1 points, so a smaller per-mutant effect is not excluded.

- Label: separately implemented local validation
- Evidence: results/run-9/analysis.json#/P1_late21, results/run-9/analysis.json#/per_mutant, results/amendment-5-validation.json#/recomputed/P1
- Display values: 0, 21, 420, 95, 325, 0.0, 9.1, 17.1

## C66

Over all 75 mutants, 0 are mutant-attributable and 1,480 of 1,500 pairs are identical; only id 109 (hostnames() min_size 1 to 2) changes any outcome, excess -5.0 points (-30.5 to 21.4); id 117 (hostnames() labels[:-1] to labels[:-2]) is identical in 20 of 20 pairs because its mutated line never ran in those seeds (C77).

- Label: separately implemented local validation
- Evidence: results/run-9/analysis.json#/P2_all75, results/run-9/analysis.json#/per_mutant/109, results/run-9/analysis.json#/per_mutant/117, results/amendment-5-mutant-locations.json, results/amendment-5-validation.json#/recomputed/P2
- Display values: 75, 0, 1,480, 1,500, 109, 1, 2, -5.0, -30.5, 21.4, 117, 20

## C67

On unmutated hyperlink the test fails in 368 of 1,500 run-9 sessions (24.5%, 22.4% to 26.8%), 0.28 points from run-8 (-4.63 to 4.82).

- Label: separately implemented local validation
- Evidence: results/run-9/analysis.json#/S1_wt_rate, results/amendment-5-validation.json#/recomputed/S1
- Display values: 368, 1,500, 24.5%, 22.4%, 26.8%, 0.28, -4.63, 4.82

## C68

A second implementation of AMENDMENT-5 passed 51 of 51 checks and rejected 28 of 28 planted corruptions; a plain-phi variant of the paired interval gives the same attribution (0 of 21, 0 of 75).

- Label: separately implemented local validation
- Evidence: results/amendment-5-validation.json#/checks_passed, results/amendment-5-validation.json#/corruptions_rejected, results/amendment-5-validation.json#/recomputed/plain_phi_variant
- Display values: 51, 28, 0, 21, 75

## C69

A clean rerun of 30 pairs (60 sessions) in a fresh venv with idna 2.10 matched all 60 sessions exactly, and the sealed analysis rerun matched 1,538 of 1,538 values.

- Label: clean rerun
- Evidence: results/amendment-5-rerun.json#/sessions, results/amendment-5-rerun.json#/analysis, results/amendment-5-rerun.json#/idna_in_fresh_venv, results/amendment-5-rerun.json#/matched
- Display values: 30, 60, 2.10, 1,538

## C70

Without the test, 313 of the 337 mutations found by input 500 are still found. The other 24 are the 21 late-only finds and 3 that only this test finds within 100 inputs (ids 307, 1078 and 422, at inputs 67, 85 and 89), which is why 291 becomes 288 within 100; all 3 are identical in 20 of 20 run-9 pairs.

- Label: authored diagnostic
- Evidence: results/amendment-5-idn-only-reconcile.json, scripts/reconcile_idn_only_a5.py, results/amendment-4-fig24-check.json#/without_idn/counts, results/run-9/analysis.json#/per_mutant/307, results/run-9/analysis.json#/per_mutant/1078, results/run-9/analysis.json#/per_mutant/422
- Display values: 24, 337, 313, 21, 3, 100, 307, 1078, 422, 67, 85, 89, 291, 288, 20

## C71

AMENDMENT-6 primary: of the 25 released late finds left without test_hostnames_idn, 3 sit on a PBT that fails on unmutated code in this setup (hyperlink's test_decoded_urls, ids 146, 605 and 718); the other 22 sit on hpack's test_ordering_applies_to_encoding, which failed in 0 of 300 unmutated sessions (Wilson 95% upper bound 1.26%); 0 unrun.

- Label: separately implemented local validation
- Evidence: results/run-10/analysis.json#/E_endpoint, results/amendment-6-validation.json#/recomputed/primary_endpoint, results/amendment-6-validation.json#/recomputed/late_finds
- Display values: 25, 3, 146, 605, 718, 22, 0, 300, 1.26%

## C72

Unmutated-control audit, 300 sessions per project: each of hpack's 9 PBTs fails 0 of 300 (0.0% to 1.26%); hyperlink's test_decoded_urls fails 11 of 300 (3.7%, 2.06% to 6.45%), 1 of them within 100 inputs; hyperlink's other 12 audited PBTs fail 0 of 300.

- Label: separately implemented local validation
- Evidence: results/run-10/analysis.json#/A_audit/hpack, results/run-10/analysis.json#/A_audit/hyperlink, results/amendment-6-validation.json#/recomputed/audit
- Display values: 300, 9, 0, 0.0%, 1.26%, 11, 3.7%, 2.06%, 6.45%, 1, 100, 12

## C73

For test_decoded_urls's 3 late-find mutants, 60 of 60 same-seed pairs are identical and 0 of 3 are mutant-attributable: excess 0.0 points with bounds -17.05 to 17.05 for ids 146 and 605 and -16.11 to 16.11 for id 718.

- Label: separately implemented local validation
- Evidence: results/run-10/analysis.json#/C_paired, results/amendment-6-validation.json#/recomputed/paired
- Display values: 3, 60, 0, 0.0, -17.05, 17.05, 146, 605, -16.11, 16.11, 718

## C74

Across the 46 released late finds, 21 sit on test_hostnames_idn (24.3% unmutated failure rate in this setup) and 3 on test_decoded_urls (3.7%), kept as separate counts; the other 22 sit on hpack's test_ordering_applies_to_encoding, with no unmutated failure in 300 sessions. In run-7 that hpack PBT finds those 22 mutants in 301 of 440 sessions (68.4%, descriptive, under the unconfirmed hpack mapping).

- Label: authored diagnostic
- Evidence: results/run-10/analysis.json#/E_endpoint, results/amendment-6-validation.json#/recomputed/late_finds, results/amendment-6-prior-evidence.json#/run7_unpaired_find_rate_on_those_ids, results/run-9/analysis.json#/P1_late21, results/run-8/analysis.json#/E1_failure_rate/rate, results/run-10/analysis.json#/A_audit/hyperlink
- Display values: 46, 21, 24.3%, 3, 3.7%, 22, 300, 301, 440, 68.4%

## C75

Planted positive control through the unchanged AMENDMENT-5 session function (hostnames() joining labels with two dots): the mutant arm fails at input 1 in 20 of 20 pairs, while the unmutated arm fails somewhere in its 500 inputs in 8 of 20; paired excess +60.0 points (33.26 to 78.12), mutant-attributable; the control passes, which shows the harness is not inert.

- Label: separately implemented local validation
- Evidence: results/run-10/analysis.json#/T2_control, results/amendment-6-validation.json#/recomputed/control
- Display values: 1, 20, 500, 8, +60.0, 33.26, 78.12

## C76

Line trace of the AMENDMENT-5 harness: 474 of 474 traced mutant sessions loaded the mutated file (sha256 equal to run-9's mutant source) and repeated run-9's mutant arm exactly on the same seed.

- Label: separately implemented local validation
- Evidence: results/run-10/analysis.json#/T1_trace/sessions, results/run-10/analysis.json#/T1_trace/file_is_mutant, results/run-10/analysis.json#/T1_trace/same_as_run9, results/amendment-6-validation.json#/recomputed/trace/sessions, results/amendment-6-validation.json#/recomputed/trace/same_as_run9
- Display values: 474

## C77

id 117 changes labels[:-1] to labels[:-2] on line 245 of src/hyperlink/hypothesis.py, inside a loop that runs only for a drawn host name over 252 characters; in its 20 run-9 seeds the line ran 0 times, so the mutant never executed, which is why its 20 pairs are identical (2 both fail, 18 neither).

- Label: separately implemented local validation
- Evidence: results/run-10/analysis.json#/T1_trace/id_117, results/amendment-6-validation.json#/recomputed/trace/id_117, results/amendment-6-prior-evidence.json#/id_117, results/amendment-6-prior-evidence.json#/a5_discordance/id_117
- Display values: 117, 1, 2, 245, 252, 20, 0, 18

## C78

Zero-event bound for AMENDMENT-5: 0 of 420 late-only pairs are discordant, Clopper-Pearson two-sided 95% upper bound 0.87% (one-sided 0.71%); outside id 109, 0 of 1,480 (upper bound 0.25%). The pairs are 20 per id, so these pair-level bounds treat clustered pairs as independent; counted per mutant, 0 of 21 ids have any discordant pair, upper bound 16.11% (one-sided 13.29%), and 0 of 74 ids outside id 109 (upper bound 4.86%).

- Label: authored diagnostic
- Evidence: results/amendment-6-prior-evidence.json#/a5_discordance, results/amendment-6-validation.json#/recomputed/prior, results/amendment-7-writer-bounds.json#/late21_ids, results/amendment-7-writer-bounds.json#/all75_without_109_ids
- Display values: 0, 420, 95%, 0.87%, 0.71%, 109, 1,480, 0.25%, 20, 21, 16.11%, 13.29%, 74, 4.86%

## C79

run-7's 40 unmutated baseline sessions (20 per project) already showed each of the 22 other PBTs failing 0 of 20 times (Wilson 0.0% to 16.1%), against 5 of 20 for test_hostnames_idn.

- Label: authored diagnostic
- Evidence: results/amendment-6-prior-evidence.json#/run7_baseline
- Display values: 40, 20, 22, 0, 0.0%, 16.1%, 5

## C80

AMENDMENT-6 was hash-sealed before any of its sessions; run-10 ran 1,234 sessions (474 trace, 40 control, 600 audit, 120 paired) with 0 errors, 0 timeouts and 0 missing statistics, in 37 minutes on 6 workers.

- Label: actual local execution
- Evidence: AMENDMENT-6.md, results/freeze-amendment-6.json, results/amendment-6-run.json#/run_end, results/run-10/analysis.json#/failure_handling
- Display values: 1,234, 474, 40, 600, 120, 0, 37, 6

## C81

A second implementation of AMENDMENT-6 passed 34 of 34 checks and rejected 30 of 30 planted corruptions; a clean rerun of 30 run-10 sessions in a fresh venv matched every PBT statistic and trace record exactly, and the sealed analysis rerun matched 941 of 941 values.

- Label: clean rerun
- Evidence: results/amendment-6-validation.json#/checks_passed, results/amendment-6-validation.json#/corruptions_rejected, results/amendment-6-rerun.json#/sessions, results/amendment-6-rerun.json#/analysis, results/amendment-6-rerun.json#/matched
- Display values: 34, 30, 941

## C82

Two separate facts. In the released sweep, test_hostnames_idn is the only PBT behind 21 of the 46 late finds. In this study's pinned, database-off setup, it fails on unmutated hyperlink. What caused the authors' 21 finds is not observed. As a post hoc deletion sensitivity result, not a corrected figure, removing the test moves the notebook's 100-input share from 86.4% to 92.0%.

- Label: authored diagnostic
- Evidence: results/amendment-3-idn-check.json#/released_sweep, results/amendment-4-fig24-check.json#/without_idn, results/amendment-4-fig24-check.json#/with_idn, results/amendment-5-idn-only-reconcile.json, results/run-8/analysis.json#/E1_failure_rate/rate
- Display values: 21, 46, 100, 86.4%, 92.0%

## C83

AMENDMENT-7's sealed primary R is 0 of 21 and misses its target: in 100 unmutated sessions of test_hostnames_idn, none of the 21 mutated lines ran during the test (9 ran only at import, 12 never), which means they did not execute in 100 sessions, not that they cannot execute; the sealed static name graph calls all 21 reachable, because it takes the test module's module-level imports as roots, so the static check is uninformative here. AMENDMENT-6's trace on the mutant files gave 10 and 11 (C62), because id 1083 deletes an @overload line and shifts its mutant file's line numbers.

- Label: separately implemented local validation
- Evidence: results/run-11/analysis.json#/R_primary, results/run-11/analysis.json#/reach/groups/idn_21, results/amendment-7-validation.json#/recomputed/primary_endpoint, results/amendment-7-validation.json#/recomputed/groups/idn_21, results/amendment-7-validation.json#/recomputed/static_own_read, results/run-10/analysis.json#/T1_trace/late_only_21
- Display values: 0, 21, 100, 9, 12, 10, 11, 1083

## C84

Coverage budget: over 100 unmutated sessions each, test_hostnames_idn covers 67 hyperlink lines during the test, test_decoded_urls 211 and hpack's test_ordering_applies_to_encoding 227, and 0 test-time lines are first seen in sessions 51 to 100 in any of the three.

- Label: separately implemented local validation
- Evidence: results/run-11/analysis.json#/reach/coverage, results/amendment-7-validation.json#/recomputed/coverage
- Display values: 100, 67, 211, 227, 0, 51

## C85

For test_decoded_urls's 3 late finds, the mutated line of id 605 ran during the test in 100 of 100 sessions, id 146 only at import and id 718 never; every mutated line of the 22 hpack late finds sits in the module-level HUFFMAN_TABLE data and ran only at import.

- Label: separately implemented local validation
- Evidence: results/run-11/analysis.json#/reach/groups/decoded_3, results/run-11/analysis.json#/reach/groups/hpack_22, results/amendment-7-validation.json#/recomputed/groups, results/amendment-7-validation.json#/recomputed/static_own_read/huffman_table_span
- Display values: 3, 605, 100, 146, 718, 22

## C86

In this setup, under the unconfirmed hpack mapping, 20 of hpack's 22 late finds are mutant-attributable in 20 same-seed pairs each, with 0 of 440 unmutated failures (Wilson 0.0% to 0.87%); 10 ids fail in 20 of 20 mutant sessions (excess 100.0 points, 77.21 to 100.0), and ids 9657 and 10145 fail in 4 of 20 (excess 20.0, -0.05 to 41.6), not detected under the criterion.

- Label: separately implemented local validation
- Evidence: results/run-11/analysis.json#/paired/attributable, results/run-11/analysis.json#/paired/unmutated_arm, results/run-11/analysis.json#/paired/per_id, results/amendment-7-validation.json#/recomputed/paired_summary, results/amendment-7-validation.json#/recomputed/paired
- Display values: 20, 22, 0, 440, 0.0%, 0.87%, 10, 100.0, 77.21, 9657, 10145, 4, 20.0, -0.05, 41.6

## C87

The changed hpack line ran during the test in 0 of 22 ids, yet 20 are attributable, because the Huffman table built at import is what the test reads: a line that runs only at import can still change the outcome, so for the 9 import-time ids among the 21 the absence of an effect rests on the 420 of 420 identical pairs, not on reachability.

- Label: separately implemented local validation
- Evidence: results/run-11/analysis.json#/paired/line_ran_in_test_ids, results/run-11/analysis.json#/paired/attributable, results/run-11/analysis.json#/reach/groups/idn_21, results/run-9/analysis.json#/P1_late21
- Display values: 0, 22, 20, 9, 21, 420

## C88

Over the 46 released late finds, same-seed pairs in this setup attribute 20 to the mutant, all in hpack, each judged pointwise by its own interval and under the unconfirmed hpack mapping (it leads the next mapping by 1 id where the rule needs 5), and detect none of hyperlink's 24 (0 of 21 on test_hostnames_idn, 0 of 3 on test_decoded_urls).

- Label: authored diagnostic
- Evidence: results/amendment-7-writer-bounds.json#/late46_by_paired_attribution, results/run-9/analysis.json#/P1_late21, results/run-10/analysis.json#/C_paired, results/run-11/analysis.json#/paired/attributable, results/amendment-3-validation.json
- Display values: 46, 20, 1, 5, 24, 0, 21, 3

## C89

Traced positive control: the planted two-dot mutant's line has a test-time count of 2 in 20 of 20 sessions, all 20 fail at input 1 and repeat run-10's control mutant arm exactly on the same seed, so the line tracer counts a line that must run.

- Label: clean rerun
- Evidence: results/run-11/analysis.json#/control/passes, results/run-11/analysis.json#/control/hits_test_min, results/run-11/analysis.json#/control/hits_test_positive, results/amendment-7-validation.json#/recomputed/control, results/amendment-7-rerun-controls.json#/control_test_time_hits_positive
- Display values: 2, 20, 1

## C90

Deterministic reproducer: run-8 session idn-baseline-0002, seed 38571920305601, gives (totalcalls, validcount, foundidx) = (577, 465, 465) in 3 of 3 reruns with the same falsifying host name; that name has 100 characters in 5 labels, each passes check_label, and its A-labels total 275 bytes with the dots, over the 253-byte limit, so idna 2.10 raises IDNAError "Domain too long".

- Label: clean rerun
- Evidence: results/run-11/analysis.json#/repro, results/amendment-7-validation.json#/recomputed/repro, results/amendment-7-rerun-controls.json#/hostnames_matched
- Display values: 0002, 38571920305601, 577, 465, 3, 100, 5, 275, 253, 2.10

## C91

Counter-signals in the released sweep, descriptive only (different configurations and an outcome-selected late-only set, so the p-values carry no inferential weight): test_hostnames_idn records a find with an index for 26 of 75 hyperlink mutants (34.7%) against 24.3% unmutated here, +10.4 points (-0.3 to 22.4, Fisher p = 0.063), and the 4 further Killed ids with no index on its rows (30 of 75 in all) are kills by other tests; its 21 late-only find positions differ from the 87 late unmutated failures by Kolmogorov-Smirnov D = 0.322, p = 0.046. Whether the authors' late finds came from the same unmutated failure is not shown.

- Label: authored diagnostic
- Evidence: results/amendment-5-released-check.json#/kill_rate, results/amendment-5-released-check.json#/found_at/ks_late_only_vs_unmutated_after_100, results/run-12/analysis.json#/released, results/run-13/analysis.json#/E0/hyperlink/killed_without_idn_find
- Display values: 26, 75, 34.7%, 24.3%, +10.4, -0.3, 22.4, 0.063, 4, 30, 21, 87, 0.322, 0.046

## C92

hyperlink has one possible mutant mapping, so its 35 to 45 of 75 per-run agreement with the released found-test set is not a mapping choice; 73 of 75 hyperlink ids change found status between runs and 323 of 345 run-7 hyperlink late finds come from test_hostnames_idn, which is the reading offered for the low agreement, not separately tested.

- Label: authored diagnostic
- Evidence: results/run-7/analysis.json#/identity, results/run-7/analysis.json#/A2_per_id, results/amendment-3-idn-check.json
- Display values: 35, 45, 75, 73, 323, 345

## C93

AMENDMENT-7 was hash-sealed before any session; run-11 ran 1,203 sessions plus one direct reproducer call (reach 300, control 20, repro 3, paired 880) with 0 errors, 0 timeouts and 0 not valid, in 14 minutes on 6 workers.

- Label: actual local execution
- Evidence: AMENDMENT-7.md, results/freeze-amendment-7.json, results/amendment-7-run.json#/run_end, results/amendment-7-run.json#/seal_checked, results/run-11/analysis.json#/sessions, results/run-11/analysis.json#/not_valid
- Display values: 1,203, 300, 20, 3, 880, 0, 14, 6

## C94

A second implementation of AMENDMENT-7 passed 39 of 39 checks and rejected 31 of 31 planted corruptions; a clean rerun of 30 run-11 sessions plus all 23 control and reproducer sessions in a fresh venv matched exactly, and the sealed analysis rerun matched 1,580 of 1,580 values.

- Label: clean rerun
- Evidence: results/amendment-7-validation.json#/checks_passed, results/amendment-7-validation.json#/corruptions_rejected, results/amendment-7-rerun.json#/matched, results/amendment-7-rerun.json#/analysis/values_compared, results/amendment-7-rerun-controls.json#/matched_count, results/amendment-7-rerun-controls.json#/matched
- Display values: 39, 31, 30, 23, 1,580

## C95

With the fork's default 200 ms deadline and every health check on (database off, run-8's 400 seeds), test_hostnames_idn fails with "Domain too long" in 97 of 400 unmutated sessions, 24.3% (Wilson 20.3% to 28.7%), label "survives the study's overrides"; 303 pass, and 0 fail on a health check, a deadline or another error.

- Label: separately implemented local validation
- Evidence: results/run-12/analysis.json#/A1/flake_failures, results/run-12/analysis.json#/A1/wilson, results/run-12/analysis.json#/A1/label, results/run-12/analysis.json#/A2, results/amendment-8-validation.json#/recomputed/primary_endpoint, results/amendment-8-validation.json#/recomputed/A2
- Display values: 200, 400, 97, 24.3%, 20.3%, 28.7%, 303, 0

## C96

Same-seed pairs of those 400 sessions with run-8: 97 fail in both, 0 in one arm only, 303 in neither (difference 0.0 points, Newcombe -0.69 to 0.69), and 400 of 400 repeat exit code, totalcalls, validcount and foundidx (AMENDMENT-9's count), so in this setup the deadline and health checks change no session.

- Label: separately implemented local validation
- Evidence: results/run-12/analysis.json#/A3, results/run-12-a9/analysis.json#/A3_identical_rc_and_statistics, results/amendment-8-validation.json#/recomputed/A3
- Display values: 400, 97, 0, 303, 0.0, -0.69, 0.69

## C97

Under the fork's default phases (explicit and generate, no replay), an example database shared across a chain of the 75 hyperlink mutants changes no session: 750 of 750 match their fresh-database pair (AMENDMENT-9's count), label "database inert under the fork's default phases"; both arms kill 18.1 mutants per chain (chain-bootstrap 95% confidence interval of the mean 15.7 to 20.4), none without an index.

- Label: separately implemented local validation
- Evidence: results/run-12-a9/analysis.json#/B1, results/run-12/analysis.json#/chains/shareddb/mean_kills, results/run-12/analysis.json#/chains/seeded_nodb/mean_kills_interval, results/run-12/analysis.json#/chains/shareddb/kills_without_index, results/amendment-8-validation.json#/recomputed/B1, AMENDMENT-8.md
- Display values: 75, 750, 18.1, 95%, 15.7, 20.4

## C98

With replay on (Phase.reuse), chains over the 75 mutants in released id order kill 72.3 per chain (70.8 to 73.6), and 713 of 723 kills (98.6%) have no find index, against the released 30 kills, 4 of them without an index and 0 at input 1; label "persistent database reproduces the released pattern: no".

- Label: separately implemented local validation
- Evidence: results/run-12/analysis.json#/B2, results/run-12/analysis.json#/chains/shareddb_reuse/kills, results/run-12/analysis.json#/chains/shareddb_reuse/kills_without_index, results/run-12/analysis.json#/released, results/amendment-8-validation.json#/recomputed/primary_endpoint, results/amendment-8-validation.json#/recomputed/released
- Display values: 75, 72.3, 70.8, 73.6, 713, 723, 98.6%, 30, 4, 0, 1

## C99

AMENDMENT-8's sealed identity count included wall-clock time and read 0 of 400 and 138 of 750 identical (label "database changes outcomes"), wrong by construction; AMENDMENT-9, sealed before it ran, compares exit code, totalcalls, validcount and foundidx and gives 400 of 400 and 750 of 750 in a new file, with AMENDMENT-8's output kept on record.

- Label: separately implemented local validation
- Evidence: results/run-12/analysis.json#/A3/identical_rc_and_statistics, results/run-12/analysis.json#/B1, results/run-12-a9/analysis.json#/A3_identical_rc_and_statistics, results/run-12-a9/analysis.json#/B1/identical, results/amendment-8-validation.json#/recomputed/B1, AMENDMENT-9.md
- Display values: 0, 400, 138, 750

## C100

A second implementation of AMENDMENT-8 and AMENDMENT-9 passed 39 of 39 checks and rejected 33 of 33 planted corruptions; a clean rerun in fresh venvs matched 30 of 30 default sessions and two whole chains (75 of 75 sessions each) and every count, interval and label of both sealed analyses, but its record reads matched false because 2 of 560 compared values are the run-name field.

- Label: clean rerun
- Evidence: results/amendment-8-validation.json#/checks_passed, results/amendment-8-validation.json#/corruptions_rejected, results/amendment-8-rerun.json#/matched, results/amendment-8-rerun-disposition.json#/what_matched, results/amendment-8-rerun-disposition.json#/differences
- Display values: 39, 33, 30, 75, 2, 560

## C101

In the released CSV a Killed status is the mutant's mutmut status for the whole hyperlink suite, the same on every test row (0 of 3,219 mutants mixed); the 86 timed-out mutants of the raw logs are absent from the CSV, so timeouts are not counted as kills; label "timed-out mutants are absent from the released CSV".

- Label: separately implemented local validation
- Evidence: results/run-13/analysis.json#/E0/csv_mutants, results/run-13/analysis.json#/E0/csv_mutants_with_mixed_status, results/run-13/analysis.json#/E0/raw_status_counts/bad_timeout, results/run-13/analysis.json#/E0/timeouts_in_csv, results/run-13/analysis.json#/E0/timeout_label, results/amendment-10-validation.json#/recomputed/E0/timeout_label
- Display values: 0, 3,219, 86

## C102

Of hyperlink's 30 released kills, 26 have a test_hostnames_idn find; on the other 4, test_hostnames_idn passed 500 valid inputs, test_decoded_urls finds ids 146, 508 and 605 at inputs 209, 1 and 218, and the test that killed id 109 is not in the released records.

- Label: separately implemented local validation
- Evidence: results/run-13/analysis.json#/E0/hyperlink/killed, results/run-13/analysis.json#/E0/hyperlink/idn_finds, results/run-13/analysis.json#/E0/hyperlink/killed_without_idn_find, results/run-13/analysis.json#/E0/indexless_four/109/idn_record/validcount, results/run-13/analysis.json#/E0/indexless_four/146/other_tests_with_index, results/run-13/analysis.json#/E0/indexless_four/508/other_tests_with_index, results/run-13/analysis.json#/E0/indexless_four/605/other_tests_with_index, results/run-13/analysis.json#/E0/indexless_four/109/other_tests_with_index, results/run-13/analysis.json#/E0/indexless_four/109/pbts_without_record
- Display values: 30, 26, 4, 500, 146, 508, 605, 209, 1, 218, 109

## C103

Under the fork's default 200 ms deadline and health checks, test_hostnames_idn on each of ids 109, 146, 508 and 605 shows 0 of 40 deadline or health-check failures (one-sided 95% upper bound 7.2%) and 12 of 40 kills (Wilson 18.1% to 45.4%), all "Domain too long"; label "none of the 4 carries one".

- Label: separately implemented local validation
- Evidence: results/run-13/analysis.json#/E1/label, results/run-13/analysis.json#/E1/ids_with_signature, results/run-13/analysis.json#/E1/per_id/109/signature_sessions, results/run-13/analysis.json#/E1/per_id/109/signature_upper_one_sided_95, results/run-13/analysis.json#/E1/per_id/109/kills, results/run-13/analysis.json#/E1/per_id/109/kill_wilson, results/run-13/analysis.json#/E1/per_id/146/kills, results/run-13/analysis.json#/E1/per_id/508/kills, results/run-13/analysis.json#/E1/per_id/605/kills, results/run-13/analysis.json#/E4/causes_by_arm/default, results/amendment-10-validation.json#/recomputed/primary_endpoint/E1_label
- Display values: 200, 109, 146, 508, 605, 0, 40, 95%, 7.2%, 12, 18.1%, 45.4%, 4

## C104

The fork's defaults change no session on the 75 mutants: default and override sessions are identical in 3,040 of 3,040 same-seed pairs, expected kills per pass are 22.5 in both arms and the difference is 0.0 (0.0 to 0.0); the sealed label "defaults close the gap" is wrong by construction, and AMENDMENT-11's corrected label is "defaults do not close the gap".

- Label: separately implemented local validation
- Evidence: results/run-13-a11/analysis.json#/identity/default_vs_override_identical, results/run-13/analysis.json#/E2/expected_kills_default, results/run-13/analysis.json#/E2/expected_kills_override, results/run-13/analysis.json#/E2/delta, results/run-13/analysis.json#/E2/delta_interval, results/run-13/analysis.json#/E2/label, results/run-13-a11/analysis.json#/E2_corrected/label, results/amendment-10-validation.json#/recomputed/primary_endpoint/E2_corrected_label_AMENDMENT_11, AMENDMENT-11.md
- Display values: 75, 3,040, 22.5, 0.0

## C105

In each arm, 74 of 75 mutants repeat unmutated hyperlink in all 40 same-seed sessions (2,960 of 3,000); id 109 differs in all 40 but has 12 kills against 12.

- Label: separately implemented local validation
- Evidence: results/run-13-a11/analysis.json#/identity/default/mutants_all_identical, results/run-13-a11/analysis.json#/identity/default/sessions_identical, results/run-13-a11/analysis.json#/identity/override/mutants_all_identical, results/run-13-a11/analysis.json#/identity/default/mutants_not_all_identical/109, results/run-13/analysis.json#/E1/per_id/109/kills, results/run-13/analysis.json#/unmutated/default/failures, results/amendment-10-validation.json#/recomputed/A11_identity/default/mutants_all_identical
- Display values: 74, 75, 40, 2,960, 3,000, 109, 12

## C106

If each mutant got its own seed and behaved as unmutated hyperlink, one pass would give Binomial(75, 0.2425) test_hostnames_idn kills (p = 97 of 400): expected 18.19 (15.23 to 21.51), central 95% range 11 to 26; the released 26 finds sit at its upper edge (P(X >= 26) = 0.028, 0.154 at the Wilson upper bound) and the released 30 kills outside it (P(X >= 30) = 0.0018).

- Label: separately implemented local validation
- Evidence: results/run-13-a11/analysis.json#/independent_seed_reference/p, results/run-13-a11/analysis.json#/independent_seed_reference/failures, results/run-13-a11/analysis.json#/independent_seed_reference/sessions, results/run-13-a11/analysis.json#/independent_seed_reference/expected_kills, results/run-13-a11/analysis.json#/independent_seed_reference/expected_kills_wilson, results/run-13-a11/analysis.json#/independent_seed_reference/binomial_central_95_at_p, results/run-13-a11/analysis.json#/independent_seed_reference/tail_at_least_26_at_p, results/run-13-a11/analysis.json#/independent_seed_reference/tail_at_least_26_at_wilson_upper, results/run-13-a11/analysis.json#/independent_seed_reference/tail_at_least_30_at_p, results/amendment-10-validation.json#/recomputed/A11_reference/central
- Display values: 75, 0.2425, 97, 400, 18.19, 15.23, 21.51, 95%, 11, 26, 0.028, 0.154, 30, 0.0018

## C107

The open gap: database-off chains kill 18.1 of 75 mutants per chain (95% confidence interval of the mean 15.7 to 20.4) against 30 released kills; 4 of the 30 are other tests' kills, and the other 26 test_hostnames_idn finds exceed the 18.19 expected by about 7.8, which the fork's defaults, the two database regimes tested and the same-seed pairs do not explain in this setup.

- Label: authored diagnostic
- Evidence: results/run-12/analysis.json#/chains/shareddb/mean_kills, results/run-12/analysis.json#/chains/seeded_nodb/mean_kills_interval, results/run-13/analysis.json#/E2/released_kills, results/run-13/analysis.json#/E2/released_idn_finds, results/run-13/analysis.json#/E0/hyperlink/killed_without_idn_find, results/run-13-a11/analysis.json#/independent_seed_reference/expected_kills
- Display values: 18.1, 75, 95%, 15.7, 20.4, 30, 4, 26, 18.19, 7.8

## C108

Descriptive, 5 sessions: under the fork's pure defaults the whole hyperlink suite fails on unmutated hyperlink in 5 of 5 sessions with FailedHealthCheck in the ASCII hostname tests, so in this setup's reading the authors' runs did not use this fork's default health checks for those tests.

- Label: actual local execution
- Evidence: results/run-13/analysis.json#/E1/suite_unmutated, results/run-13/analysis.json#/E4/causes_by_arm/suite/FailedHealthCheck, results/amendment-10-validation.json#/recomputed/E4/causes_by_arm/suite
- Display values: 5

## C109

A second implementation of AMENDMENT-10 and AMENDMENT-11 passed 58 of 58 checks and rejected 27 of 27 planted corruptions; the clean rerun re-executed a sample, 30 of 6,080 pair sessions and 5 suite sessions, which matched 30 of 30 and 5 of 5 in fresh venvs, and both sealed analyses matched 3,627 of 3,627 values.

- Label: clean rerun
- Evidence: results/amendment-10-validation.json#/checks_passed, results/amendment-10-validation.json#/corruptions_rejected, results/amendment-10-rerun.json#/sessions/population, results/amendment-10-rerun.json#/sessions/pair/matched_count, results/amendment-10-rerun.json#/sessions/suite/matched_count, results/amendment-10-rerun.json#/analysis/values_compared, results/amendment-10-rerun.json#/matched
- Display values: 58, 27, 30, 6,080, 5, 3,627
