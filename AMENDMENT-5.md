# Amendment 5: same-seed pairs of unmutated and mutated hyperlink for test_hostnames_idn

Written 2026-12-11 by the experimenter stage, after a post hoc released-sweep check and before any session of this design ran. PROTOCOL.md, AMENDMENT-1.md to AMENDMENT-4.md, their code, their seals and run-1 to run-8 are unchanged and stay on record.

## Why

AMENDMENT-4 showed that test_hostnames_idn fails on unmutated hyperlink in 97 of 400 sessions (24.3%, Wilson 20.3 to 28.7), 87 of them after input 100, and that in run-7 it fails on mutants that no other PBT finds at about the same rate (25.9% against 24.3%, difference +1.7 points, -3.2 to 6.5). That comparison is unpaired: it says the two rates are not distinguished, and it cannot say whether any single mutant changes the test's outcome. With a fixed seed, Hypothesis draws the same inputs on unmutated and mutated code unless the mutant changes what the strategy draws or what the test computes. Running both with the same seed therefore attributes each discordant pair to the mutant, per mutant.

## Evidence seen before this seal

A post hoc released-sweep check (scripts/check_released_idn_a5.py, output results/amendment-5-released-check.json; mutant locations from scripts/dump_hyperlink_mutants_a5.py, output results/amendment-5-mutant-locations.json), run before this file was written:

- Kill rate in the released sweep: the test records a find for 26 of hyperlink's 75 ids (34.7%, Wilson 24.9 to 46.0), against 24.3% on unmutated code in run-8; difference +10.4 points (-0.3 to 22.4), Fisher p = 0.063. Four more ids are Killed with no index for this test (109, 146, 508, 605).
- Found index: the 26 released find positions against the 97 run-8 failure positions, two-sample KS D = 0.199, p = 0.335 (23 of 26 and 87 of 97 after input 100). For the 21 late finds that only this test makes against the 87 run-8 failures after input 100, D = 0.322, p = 0.046.
- Location: 1 of the 26 finds is in src/hyperlink/hypothesis.py, the module that holds hostnames() and every function it calls (2 of the 75 ids are there); 9 are in import-time code elsewhere (20 ids); 16 are in function bodies elsewhere that hostnames() never calls (53 ids, 30.2%, Wilson 19.5 to 43.5). Of the 21 late finds only this test makes, 1 is in hypothesis.py, 8 in import-time code and 12 in function bodies off the call path.
- The released late finds of this test therefore look like the flake by rate, by timing over all finds and by location; the late-only timing comparison is borderline (p = 0.046) and the released runs had the database on and their own idna version. The paired run below tests it per mutant.

## Questions

1. For each of hyperlink's 75 released ids, how much more often does test_hostnames_idn fail within 500 inputs on the mutant than on unmutated hyperlink with the same seed?
2. How many of the 21 released late finds that only this test makes are attributable to the mutant?
3. In how many pairs is the outcome identical in both arms (same totalcalls, validcount and foundidx)?

## Sessions

- Environment: the AMENDMENT-3 venv (environment/a3/.venv, resolved set environment/a3/freeze.txt, Hypothesis fork 67bd0b83 version 6.123.4, Python 3.12.13), unchanged, with idna 2.10 (the artifact's pin; the runner reads the version from the venv and stops if it is not 2.10). Project tree: hyperlink at ec7d17268809f89f044e04d71225d6a6e4df264d, the same tree as run-7 and run-8.
- Mutants: the 75 released ids through the single AMENDMENT-3 hyperlink mapping and the artifact's mutmut fork (src/pbt_a3.py); the sha256 of each mutated source goes into run-meta.json.
- One session is one pytest process on a private copy of hyperlink running only `src/hyperlink/test/test_hypothesis.py::TestHypothesisStrategies::test_hostnames_idn`, through the sealed AMENDMENT-3 command (src/pbt_a3.py session_cmd and session_env) and plugin scripts/a3_profile.py: max_examples 500, database None, deadline None, and the filter_too_much and too_slow health checks suppressed (that suppression was set for hyperlink's ASCII hostname tests in AMENDMENT-3 and is kept here so the setting matches run-7 and run-8). A mutant session writes the mutated file before the call and restores the original after it.
- Pairs: for each id m and j = 1 to 20, one session on unmutated hyperlink ("wt") and one on the mutant, both with `--hypothesis-seed` = int(sha256("amendment-5:hyperlink:idn-pair:<m>:<j>")[:12], 16). 75 x 20 = 1,500 pairs, 3,000 sessions. These seeds are new (checked against the AMENDMENT-3 and AMENDMENT-4 rules in tests/test_amendment5.py).
- Order: seed-major (all ids for j = 1, then j = 2), so a stopped run leaves whole seeds. At most 6 worker processes. Run through `prt heavy` with PRT_HEAVY_GB=3.
- Outputs: results/run-9/ (run-meta.json, sessions.jsonl, progress.jsonl, run-end.json), one gzip receipt per session in results/receipts/run-9/.

## Endpoints and analysis

Computed by scripts/analyze_amendment5.py, sealed with this file, run once on run-9 through a receipt. A session is valid if it ended with exit code 0 or 1, did not time out and printed the statistics block; a pair is valid if both arms are valid. A failure is a recorded foundidx (found_at = foundidx + 1, at most 500).

- P1 (primary): for each of the 21 released late finds that only this test makes (ids 18, 117, 258, 308, 324, 375, 388, 401, 415, 460, 471, 496, 597, 618, 625, 639, 834, 898, 948, 1008, 1083), the paired excess failure rate p_mutant - p_wt over its valid pairs, with a Newcombe (1998) method 10 paired 95% interval. An id is "mutant-attributable" if the lower bound is above 0. The count k of 21 is labelled, by a rule fixed now: k <= 5 "mostly not mutant-attributable", k >= 16 "mostly mutant-attributable", otherwise "mixed". Also the mean excess over the 21 ids with a percentile interval from resampling ids (B = 10,000, resampling stream 0), and the number of identical pairs.
- P2: the same per-id excess and attribution for all 75 ids, with the pooled mean and its interval, the ids reached (at least one non-identical pair) and the ids with no valid pair.
- S1: the failure rate of the 1,500 wt sessions (Wilson), against run-8's 97 of 400 (Newcombe unpaired difference). The wt sessions use new seeds, so this is a second estimate of AMENDMENT-4's E1.
- S2: attribution and pooled excess per location group of the released finds (results/amendment-5-released-check.json: strategy module, import-time code elsewhere, function bodies elsewhere), descriptive.
- S3: the excess within 100 inputs per id (the same paired interval), descriptive.
- Detectable effect: with 5 wt failures in 20 pairs and no wt-only pair, an id needs at least 5 mutant-only pairs for a lower bound above 0 (lower bound +3.2 points at 5; -0.2 at 4). A mutant that raises the failure rate by less than about 25 points is not detectable per id; the pooled mean carries that case.

## Costs

From run-8 (400 sessions of this test in 8.9 minutes on 6 workers): 3,000 sessions in about 70 minutes if the machine load is similar; the analysis takes seconds.

## Rerun tolerance

- Analysis: rerunning the sealed analysis on the same inputs reproduces every number exactly.
- Sessions: a clean re-execution of 30 pairs, drawn with random.Random(5) from the 1,500, in a fresh venv built from environment/a3/freeze.txt, must reproduce totalcalls, validcount and foundidx of both arms exactly.

## Validation scope

A second implementation by a different agent, importing nothing from src/ or scripts/: its own receipt parser for every session (exact), its own pair table and identity check (exact), and its own Newcombe paired and Wilson intervals (within 0.01 points); the pooled bootstrap within 0.5 points.

## Failure handling

Sessions with an exit code other than 0 or 1, a timeout, missing statistics or a runner error are kept, counted in run-end.json and in the analysis block failure_handling, and their pairs are left out of the per-id table. A mutant that stops hyperlink from importing gives sessions with no statistics; such an id has no valid pair and is listed, not counted as attributable. If more than 5% of all sessions are not valid, the analysis says so and every count is reported with that share next to it.

## What this cannot say

- The sessions use the pinned environment with the database off. A pair shows what the mutant changes in this setup; the authors' runs (database on, their idna version) may differ, and that question stays theirs.
- 20 pairs per id detect only large per-id effects (about 25 points). An id that is not attributable here is not shown to be undetectable by this test.
- The location groups and the 21 ids come from the released sweep; the per-group results are descriptive.

## Seal of this design

`python3 -m prt seal <pkg> AMENDMENT-5.md scripts/run_amendment5.py scripts/analyze_amendment5.py tests/test_amendment5.py scripts/check_released_idn_a5.py scripts/dump_hyperlink_mutants_a5.py results/amendment-5-released-check.json results/amendment-5-mutant-locations.json --out results/freeze-amendment-5.json --label amendment-5`
