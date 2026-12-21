# Amendment 4: does test_hostnames_idn fail on unmutated hyperlink, and what is left without it

Written 2026-12-10 by the experimenter stage, before any session of this design ran. PROTOCOL.md, AMENDMENT-1.md to AMENDMENT-3.md, their code, their seals and run-1 to run-7 are unchanged and stay on record.

## Why

A post hoc diagnostic of run-7 (results/amendment-3-idn-check.json, not sealed) found that hyperlink's test_hostnames_idn failed on unmutated hyperlink in 5 of 20 baseline sessions, each time after input 100 (inputs 129, 140, 244, 282, 478). In the released sweep it is the earliest finder of 22 of hyperlink's 24 late finds and the only PBT that finds 21 of them; the released late-find total is 46. If the test fails without any mutant, its late "finds" say little about the mutants, and the sealed endpoint rests on them. Twenty sessions give a wide interval for the failure rate (5 of 20, Wilson 11% to 47%). This amendment makes the result confirmatory with a larger sealed baseline and refits the sealed endpoint without the test.

Evidence already seen before this seal, stated so the reader can weigh it: the run-7 baseline receipts show the failing examples raise idna.core.IDNAError "Domain too long" inside idna_encode, re-raised as the test's AssertionError "Invalid IDN host name". E2 below tests whether every new failure has that cause.

## Questions

1. How often does test_hostnames_idn fail on unmutated hyperlink in 500 inputs with the example database off, and at which inputs?
2. What does the session output show as the cause of each failure?
3. With test_hostnames_idn removed from hyperlink, what are the late finds, D, and the sBG, Goel-Okumoto and Musa-Okumoto errors on the released sweep and on each of the 20 run-7 runs?
4. How many of the released 46 late finds remain late finds without the test?

## Sessions

- Environment: the AMENDMENT-3 venv (environment/a3/.venv, resolved set environment/a3/freeze.txt, Hypothesis fork 67bd0b83, Python 3.12.13), unchanged. Project tree: hyperlink at ec7d17268809f89f044e04d71225d6a6e4df264d, the same tree as run-7; its digest goes into run-meta.json. No mutant is written.
- One session is one pytest process on a private copy of hyperlink running only `src/hyperlink/test/test_hypothesis.py::TestHypothesisStrategies::test_hostnames_idn`, through the sealed AMENDMENT-3 command (src/pbt_a3.py session_cmd and session_env) and plugin scripts/a3_profile.py: max_examples 500, database None, deadline None, the same two health checks suppressed.
- Seed of session i (i = 1 to N): `--hypothesis-seed` = int(sha256("amendment-4:hyperlink:idn-baseline:<i>")[:12], 16). These seeds are new: no AMENDMENT-3 seed uses this prefix (checked in tests/test_amendment4.py).
- N = 400 sessions (the floor is 200; 400 gives a Wilson half-width of about 4.3 points at a 25% rate). At most 6 worker processes. Run through `prt heavy` with PRT_HEAVY_GB=3, as run-8.
- Per session: totalcalls, validcount, foundidx and time from the fork's statistics block; found_at = foundidx + 1.
- Outputs: results/run-8/ (run-meta.json, sessions.jsonl, progress.jsonl, run-end.json), one gzip receipt per session in results/receipts/run-8/.

## Endpoints and analysis

Computed by scripts/analyze_amendment4.py, sealed with this file, run once on run-8 (and the already released and run-7 data) through a receipt.

- E1, failure rate (primary): failures F over sessions that ended normally (exit 0 or 1, statistics present), with a Wilson 95% interval; the found_at of every failure; the share of failures after input 100 with its Wilson interval; the per-session rates of a failure within 100 and in inputs 101 to 500. Labels fixed now: "flaky on unmutated code: confirmed" if F >= 1 and the Wilson lower bound of the rate is at least 5%; "mostly after input 100: yes" if the Wilson lower bound of that share is above 50%.
- E2, cause: from each failing session's receipt, the exception types and messages in output order and the falsifying hostname, with its length in characters, UTF-8 bytes and an approximate ASCII (punycode) length. Label: "one cause in every failure" if every failure has the same first exception and message. The cause is stated only from these logs.
- E3, refit without the test: the sealed endpoint at c = 100, H = 500 with the AMENDMENT-1 fits, all four models, on (a) the released sweep with hyperlink's test_hostnames_idn rows removed (V and K recomputed from the remaining PBTs), with the sealed project-cluster bootstrap (B = 2,000, resampling stream 0) and a larger one (B = 10,000, stream 0), and the sealed decision labels of PROTOCOL.md applied; (b) each of the 20 run-7 runs, the AMENDMENT-3 A4 refit with the test removed from hyperlink's sessions: late finds, D, D(Musa-Okumoto), sBG, Goel-Okumoto, Musa-Okumoto and "none" errors, per run and summarised (median, minimum, maximum), with the counts of runs with D > 0, |sBG error| <= 3 and Musa-Okumoto closer than sBG.
- E4, released late finds surviving: of the 46, how many are still first found in inputs 101 to 500 without the test (none can move earlier); the share with a Wilson interval, labelled descriptive because it treats the 46 as exchangeable. In run-7, the same share per run, its 20-run summary and a 95% interval of the mean from resampling the 20 runs (B = 10,000, stream 0), labelled as run-to-run variation of 2 projects.
- S1, secondary: in run-7 hyperlink replicate sessions where no other PBT finds the mutant within 500 inputs, the test's failure rate within 500, against the E1 rate on unmutated code; the difference with a 95% interval (ids resampled with replacement, baseline sessions resampled as a binomial, B = 10,000, stream 0). Label: "consistent with the unmutated rate" if the interval contains 0.

## Costs

From the run-7 baseline receipts (no new session was run before this seal): the test took 1 to 21 s of Hypothesis time per session under heavy load, plus pytest start-up, so about 20 s per session and 400 sessions in about 25 minutes on 6 workers. The analysis refits all four models 12,000 times in the two bootstraps plus 20 run refits, about 10 to 15 CPU minutes; it runs through `prt heavy`.

## Rerun tolerance

- Analysis: rerunning the sealed analysis on the same inputs reproduces every number exactly.
- Sessions: a clean re-execution of 30 run-8 sessions, drawn with random.Random(4), in a fresh venv from environment/a3/freeze.txt must reproduce totalcalls, validcount and foundidx exactly.

## Validation scope

A second implementation by a different agent, importing nothing from src/ or scripts/: its own receipt parser for E1 and E2 (exact), its own Wilson interval, and its own refit for E3 and E4 (within 0.01 points; bootstrap intervals within 0.5 points).

## Failure handling

Sessions with an exit code other than 0 or 1, a timeout, missing statistics or a runner error are kept, counted in run-end.json and left out of E1's denominator; if more than 5% of sessions fail this way, E1 is also reported counting each as a non-failure and as a failure.

## What this cannot say

- The sessions use the pinned environment of AMENDMENT-3 with the database off. Whether the authors' runs (database on, their own idna version) saw the same failures is a question for them.
- E3 removes one test from one project; it adds no project, so the across-projects interval keeps its 37 clusters.
- A failure on unmutated code makes a find by this test uninformative about the mutant; it does not show that a given mutant is undetectable.

## Notes on earlier records (not edited)

- results/amendment-3-run.json, identity_note: the sign of the D identity is reversed there. With p = the predicted share found by input 100, D = p_GO - p_sBG (in all 20 runs both errors are positive); the record says the opposite. FINDINGS.md and C31 carry the correct sign. The record stays as written.
- C29 "lost to Musa-Okumoto (-3.28)" is a point estimate: across projects its interval is -5.37 to 5.62 (inconclusive). The claim text is fixed in the findings stage.

## Seal of this design

`python3 -m prt seal <pkg> AMENDMENT-4.md scripts/run_amendment4.py scripts/analyze_amendment4.py tests/test_amendment4.py --out results/freeze-amendment-4.json --label amendment-4`
