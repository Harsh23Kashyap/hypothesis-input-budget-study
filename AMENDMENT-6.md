# Amendment 6: unmutated-control audit of the other 22 PBTs, with a traced positive control

Written 2026-12-11 by the experimenter stage, after a post hoc look at files already on disk and before any session of this design ran. PROTOCOL.md, AMENDMENT-1.md to AMENDMENT-5.md, their code, their seals and run-1 to run-9 are unchanged and stay on record.

## Why

AMENDMENT-4 and AMENDMENT-5 showed that test_hostnames_idn fails on unmutated hyperlink (97 of 400 sessions) and that its 21 late-only finds are identical to its unmutated failures in 420 of 420 same-seed pairs in this setup. Without that test, 25 of the 46 released late finds remain: 22 in hpack and 3 in hyperlink. No unmutated failure rate has been reported for the PBTs that record them. This amendment measures it for all 22 other PBTs of the two projects, and adds two checks the review asked for: that the mutant arm of the AMENDMENT-5 harness really runs the mutant, and a planted mutant that the harness must detect.

## Evidence seen before this seal

From scripts/cheap_adds_a6.py (authored diagnostic, post hoc, no session; output results/amendment-6-prior-evidence.json):

- run-7's 40 baseline sessions (20 per project, AMENDMENT-3 seeds): each of the 22 other PBTs fails 0 of 20 times on unmutated code (Wilson 0.0 to 16.1); test_hostnames_idn fails 5 of 20.
- The 25 late finds left without test_hostnames_idn are all recorded by one PBT each in the released sweep: 22 by hpack's test_ordering_applies_to_encoding (test/test_hpack.py::TestDictToIterable) and 3 by hyperlink's test_decoded_urls (ids 146, 605, 718).
- In run-7's replicates (unpaired, descriptive), test_ordering_applies_to_encoding finds those 22 hpack mutants in 301 of 440 sessions, 20 of 20 for 10 of them; test_decoded_urls finds its 3 in 0 of 60. The hpack mutants come from the AMENDMENT-3 mapping choice, which was not confirmed (index 23, lead 1 id, margin 5).
- AMENDMENT-5: 0 of the 420 pairs of the 21 late-only ids are discordant (Clopper-Pearson two-sided 95% upper bound 0.87%, one-sided 0.71%); outside id 109, 0 of 1,480 (upper bound 0.25%). The pairs are 20 per id, so this bound is for a pair from these 21 ids, not for any single id.
- id 117 changes `labels = labels[:-1]` to `labels[:-2]` on line 245 of src/hyperlink/hypothesis.py, inside the loop `while sum(len(label) for label in labels) + len(labels) - 1 > 252:`. The line runs only for a drawn host name over 252 characters. In run-9 its 20 pairs are identical: both arms fail at the same input in 2, neither fails in 18.
- Pre-seal tool check of the line tracer (scripts/a6_trace.py), 11 sessions of test_hostnames_idn with seed 12345 in private/scratch/a6-precheck (not results): the loop guard on line 244 ran 710 times during the test; import-time lines of hypothesis.py and _url.py ran at import; line 245 ran 0 times for that seed; a traced and an untraced session with the same seed gave the same totalcalls, validcount and foundidx (439, 353, 353) for ids 117 and 10.

## Questions

1. Q1 (primary): of the 25 released late finds left without test_hostnames_idn, how many are recorded by a PBT that fails on unmutated code in this setup?
2. Q2: for each of the 22 other PBTs of hpack and hyperlink, how often does it fail within 500 inputs on unmutated code?
3. Q3: in the AMENDMENT-5 harness, does the mutant arm run the mutated file, and does the mutated line execute?
4. Q4: does the harness detect a planted mutant that must fail?

## Sessions

- Environment, project trees, plugin and session command as AMENDMENT-5 (environment/a3/.venv, Hypothesis fork 6.123.4, Python 3.12.13, idna 2.10 checked by the runner; scripts/a3_profile.py: max_examples 500, database None, deadline None, filter_too_much and too_slow suppressed). Runner scripts/run_amendment6.py, run through `prt heavy` with PRT_HEAVY_GB=3, at most 6 workers, into results/run-10/ (run-meta.json, sessions.jsonl, progress.jsonl, run-end.json) with one gzip receipt per session in results/receipts/run-10/. Phases run in this order, each finished before the next:
- trace (Q3): test_hostnames_idn on each of hyperlink's 75 mutants with the run-9 seed of pair 1, and on the 21 late-only ids with the run-9 seeds of pairs 2 to 20 (474 sessions). The plugin scripts/a6_trace.py counts executions of the mutated line before the first test call (import) and after it (test), records the sha256 of the traced file during the session and the modules loaded from it.
- control (Q4): 20 same-seed pairs through the AMENDMENT-5 session function (scripts/run_amendment5.py run_session, unchanged): unmutated hyperlink and a planted mutant that changes `return u".".join(labels)` in hostnames() to `return u"..".join(labels)`, so every drawn host name holds an empty label, which idna's check_label rejects. Seeds int(sha256("amendment-6:hyperlink:control-pair:<j>")[:12], 16).
- audit (Q2): 300 sessions on unmutated hpack running its 9 PBTs, then the paired phase for hpack, then 300 sessions on unmutated hyperlink running its 13 PBTs other than test_hostnames_idn, then the paired phase for hyperlink. Seeds int(sha256("amendment-6:<project>:audit:<k>")[:12], 16), k = 1 to 300. Hpack goes first so that a stopped run leaves hpack complete.
- paired: for each audited PBT that fails at least once in its 300 sessions and records at least one of the 25 late finds, 20 same-seed pairs (unmutated, mutant) per such id running only that PBT; seeds int(sha256("amendment-6:<project>:pair:<test name>:<id>:<j>")[:12], 16).

## Endpoints and analysis

scripts/analyze_amendment6.py, sealed with this file, run once on run-10 through a receipt. A session is valid if it ended with exit code 0 or 1, did not time out and printed the statistics block for every PBT it ran. A failure is a recorded foundidx.

- E (primary, Q1): the count of the 25 late finds whose recording PBT fails at least once in its valid audit sessions, with each PBT's failure count and Wilson 95% interval. A PBT with no valid audit session leaves its finds "unrun". Reading fixed now: E = 0 means none of the 25 sits on a PBT seen to fail on unmutated code in this setup, and the per-PBT Wilson upper bound (about 1.3% for 0 of 300) is the figure to quote; E > 0 is read with the paired phase below.
- A (Q2): failures, Wilson interval and failures within 100 inputs for each of the 22 PBTs.
- C: for any paired phase, the AMENDMENT-5 per-id paired excess with its Newcombe method 10 interval (scripts/analyze_amendment5.py newcombe_paired), "mutant-attributable" if the lower bound is above 0.
- T1 (Q3): per id, the number of traced sessions in which the mutated line ran at import and during the test, in which the traced file's sha256 equals the run-9 mutant source sha256, and in which totalcalls, validcount and foundidx equal the run-9 mutant arm with the same seed; counts by released location group (results/amendment-5-released-check.json) for the 26 released finds.
- T2 (Q4): the planted control passes if all 20 pairs are valid, the mutant arm fails in 20 of 20 and the paired lower bound is above 0. A failed control is reported as a failed control and every AMENDMENT-5 result is then read as not checked by this control.

## Costs

From run-7 and run-9 receipts: an hpack session of 9 PBTs about 50 s, a hyperlink session of 13 PBTs about 135 s, a test_hostnames_idn session about 2 s. On 6 workers: trace and control about 4 minutes, hpack audit about 42 minutes, hyperlink audit about 1.9 hours; a paired phase for test_ordering_applies_to_encoding would add 880 sessions, about 40 minutes. Total about 2.7 to 3.5 hours if the load is similar. If the orchestrator has to stop the run at the delivery deadline, the phases not finished are reported as unrun with the command.

## Rerun tolerance

- Analysis: rerunning the sealed analysis on the same inputs reproduces every number exactly.
- Sessions: a clean re-execution of 30 sessions, drawn with random.Random(6) from the valid run-10 sessions, in a fresh venv built from environment/a3/freeze.txt, reproduces totalcalls, validcount and foundidx of every PBT exactly, and the trace hit counts exactly for traced sessions.

## Validation scope

A second implementation by a different agent, importing nothing from src/ or scripts/: its own receipt parser (exact), its own audit counts and Wilson intervals (within 0.01 points), its own endpoint count (exact), its own trace table (exact) and, for any paired phase, its own Newcombe paired intervals (within 0.01 points).

## Failure handling

Sessions with an exit code other than 0 or 1, a timeout, missing statistics or a runner error are kept, counted in run-end.json and in failure_handling, and left out of the counts. If more than 5% of sessions are not valid, the analysis says so and every count carries that share.

## What this cannot say

- The setup is the pinned one with the database off; the authors' runs had the database on and their own seeds. A PBT that does not fail here may fail in theirs.
- 0 failures in 300 sessions bounds a per-session rate at about 1.3%, not at 0.
- The hpack mutants come from an unconfirmed mapping choice (AMENDMENT-3); the audit itself runs no mutant and does not depend on it.
- The trace shows whether a mutated line ran in a session; it does not show why an outcome did or did not change.

## Seal of this design

`python3 -m prt seal <pkg> AMENDMENT-6.md scripts/run_amendment6.py scripts/analyze_amendment6.py scripts/a6_trace.py tests/test_amendment6.py scripts/cheap_adds_a6.py results/amendment-6-prior-evidence.json --out results/freeze-amendment-6.json --label amendment-6`
