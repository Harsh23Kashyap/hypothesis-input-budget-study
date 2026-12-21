# Amendment 7: reachability of the 46 late-find lines, a traced positive control, a reproducer, and hpack pairs

Written 2026-12-11 by the experimenter stage, before any session of this design ran. PROTOCOL.md, AMENDMENT-1.md to AMENDMENT-6.md, their code, their seals and run-1 to run-10 are unchanged and stay on record.

## Why

AMENDMENT-5 and AMENDMENT-6 rest on fresh sessions in one setup (example database off, idna 2.10, new seeds). The review asked for a result about the 46 released late finds that does not depend on seed, database or idna version: can the PBT that recorded each find ever execute the mutated line on unmutated code? It also asked for a positive control for the line tracer (every sealed test-time count so far is 0), for a deterministic reproducer of the test_hostnames_idn failure, and for the same-seed pairs on the 22 hpack late finds that AMENDMENT-6 did not trigger.

## Evidence seen before this seal

- AMENDMENT-6 trace (run-10, 20 seeds per id): for the 21 late-only ids, the mutated line ran during test_hostnames_idn in 0 ids, at import in 10 and never in 11. This amendment repeats that question on unmutated code with a larger input budget and adds a static check.
- While planning the reproducer, one failed run-8 session (idn-baseline-0004, seed 137134656575609, foundidx 219) was opened and its falsifying host name read (five labels). The reproducer rule below picks the lowest-index failed run-8 session, fixed before checking which index that is.
- Pre-seal tool check of the coverage plugin (scripts/a7_cover.py), in private/scratch/a7-precheck (not results): one session of test_hostnames_idn on unmutated hyperlink with seed 12345 recorded test-time lines in two files (src/hyperlink/hypothesis.py, 59 lines; the test file, 8 lines) and import-time lines in 7 files; the covered and an uncovered session with that seed gave the same totalcalls, validcount and foundidx (439, 353, 353). The static index (scripts/a7_static.py) parsed hyperlink's 4 source files (118 functions) and hpack's 8 (38 functions); no classification was computed.
- From scripts/analyze_amendment5.py newcombe_paired: with 0 unmutated failures, a mutant needs at least 5 of 20 mutant-only failures for a lower bound above 0 (4 of 20 gives -0.05).

## Questions

1. Q1 (primary): of the 21 test_hostnames_idn late-only ids, how many have a mutated line that the test cannot run during the test, by both a dynamic and a static check?
2. Q2: the same for the 3 test_decoded_urls finds and the 22 test_ordering_applies_to_encoding finds.
3. Q3: does the line tracer count a line that must run (positive trace control)?
4. Q4: is the test_hostnames_idn failure reproducible from a fixed seed and from the exact host name alone?
5. Q5: of hpack's 22 late finds, how many are attributable to the mutant in same-seed pairs?

## Sessions

Environment, project trees, profile and session command as AMENDMENT-6 (environment/a3/.venv, Hypothesis fork 6.123.4, Python 3.12.13, idna 2.10 checked by the runner; scripts/a3_profile.py: max_examples 500, database None, deadline None, filter_too_much and too_slow suppressed). Runner scripts/run_amendment7.py through `prt heavy` with PRT_HEAVY_GB=3 and at most 6 workers, into results/run-11/ (run-meta.json, sessions.jsonl, progress.jsonl, repro-direct.json, run-end.json), one gzip receipt per call in results/receipts/run-11/. Phases in this order, each finished before the next:

- reach (Q1, Q2): each recording PBT (test_hostnames_idn, test_decoded_urls, test_ordering_applies_to_encoding) runs alone on unmutated code in 100 sessions (input budget up to 500 valid inputs each, plus shrinking after a failure), seeds int(sha256("amendment-7:<project>:reach:<test name>:<k>")[:12], 16), k = 1 to 100. The plugin scripts/a7_cover.py records every executed line of the project's source package, split into import time and test time.
- control (Q3): the AMENDMENT-6 planted mutant (line 247 of src/hyperlink/hypothesis.py, `return u"..".join(labels)`) runs test_hostnames_idn with the 20 AMENDMENT-6 control seeds, traced on line 247 by scripts/a6_trace.py (unchanged). The line is the return of hostnames(), so it runs for every drawn host name; the control shows the tracer is not inert.
- repro (Q4): the lowest-index run-8 session that failed (run-8 is AMENDMENT-4's 400 unmutated sessions). Its host name is read from the AssertionError line of its receipt; scripts/a7_repro_check.py calls check_label on each label and idna.encode on the whole name in the pinned venv; the same pytest session (same seed, same command) runs 3 more times.
- paired (Q5): test_ordering_applies_to_encoding alone, 20 same-seed pairs (unmutated, mutant) for each of the 22 hpack late finds, under the AMENDMENT-3 mapping choice (run-7 identity.json, not confirmed); seeds int(sha256("amendment-7:hpack:pair:test_ordering_applies_to_encoding:<id>:<j>")[:12], 16), j = 1 to 20; 880 sessions. The mutant arm traces its changed line (first line the mutation changes, by difflib) with scripts/a6_trace.py.

## Endpoints and analysis

scripts/analyze_amendment7.py, sealed with this file, run once on run-11 through a receipt. A session is valid if it ended with exit code 0 or 1, did not time out and printed the statistics block of its PBT. A failure is a recorded foundidx. Mutated lines: hyperlink from results/amendment-5-mutant-locations.json (the single hyperlink mapping); hpack from the changed line recorded in run-meta.json.

- Dynamic class per mutant: "test" if the mutated line ran after the first test call in at least one valid reach session of its recording PBT, else "import" if it ran at import, else "never"; with the session counts and a saturation figure (test-time lines first seen in sessions 51 to 100).
- Static class per mutant (scripts/a7_static.py): a name-based call graph from the test function over the project source and the test file, an over-approximation (a name reaches every function, method and class with that name). A body or header line is reachable when its function is reached; a module-level or class-level line is reachable when a name its statement binds is read by a reached function or by any module-level or class-level statement of the project.
- R (primary, Q1): the number of the 21 whose dynamic class is not "test" and whose static class is unreachable. Reading fixed now: R = 21 means that for every one of the 21 the test did not run the line in 100 unmutated sessions and no call path the name graph can see leads from the test to it, so no seed, database setting or idna version can make the test execute it by those paths; R < 21 is reported with the ids that fail each check and why.
- Q2: the same tallies for the 3 and the 22.
- T (Q3): the control passes if 20 of 20 sessions are valid and the traced line has a test-time count above 0 in 20 of 20; also how many repeat run-10's control mutant arm exactly (same seed).
- Repro (Q4): deterministic if the 3 reruns are valid and each repeats the run-8 session's totalcalls, validcount, foundidx and host name; the direct check passes if idna.encode raises a UnicodeError subclass on the host name. The host name is reported in full, also as an ASCII escape.
- P (Q5): per id the AMENDMENT-5 paired excess with its Newcombe method 10 interval (scripts/analyze_amendment6.py pairs_table and paired_summary, unchanged), "mutant-attributable" if the lower bound is above 0; P is the number of the 22 that are attributable, with the unmutated-arm failure count over 440 sessions and the number of ids whose changed line ran during the test. Reading fixed now: an attributable id is a mutant-driven find in this setup under the unconfirmed mapping; a non-attributable id is "not detected under the criterion", not a zero effect.

## Costs

From run-9 and run-10 receipts: a test_hostnames_idn session about 2 to 6 s; test_decoded_urls and test_ordering_applies_to_encoding sessions alone are not timed yet (a 13-PBT hyperlink session took about 135 s, a 9-PBT hpack session about 50 s). Estimate on 6 workers: reach 300 sessions 5 to 15 minutes, control and repro under 1 minute, paired 880 sessions 15 to 40 minutes. If the run has to stop at the delivery deadline, the phases not finished are reported as unrun with the command.

## Rerun tolerance

- Analysis: rerunning the sealed analysis on the same inputs reproduces every number exactly.
- Sessions: a clean re-execution of 30 sessions, drawn with random.Random(7) from the valid run-11 sessions, in a fresh venv built from environment/a3/freeze.txt, reproduces totalcalls, validcount and foundidx exactly, the trace hit counts exactly for traced sessions and the test-time line sets exactly for reach sessions.

## Validation scope

A second implementation by a different agent, importing nothing from src/ or scripts/: its own receipt and coverage parser (exact), its own dynamic class per mutant (exact), its own static check of every mutant the sealed graph calls unreachable (by reading the source, exact agreement or a stated disagreement), its own control and repro checks (exact) and its own Newcombe paired intervals (within 0.01 points).

## Failure handling

Sessions with an exit code other than 0 or 1, a timeout, missing statistics or a runner error are kept, counted in run-end.json and left out of the counts. If more than 5% of sessions are not valid, the analysis says so and every count carries that share. A failed control is reported as failed, and every trace count is then read as not checked by it.

## What this cannot say

- Dynamic coverage is bounded by its budget: 100 sessions of one seed rule. A line not run in them may run for other inputs; the static check is the part that does not depend on inputs.
- The name graph does not model calls through computed names (getattr with a built string, exec). It over-approximates everything else, so "unreachable" is the strong direction and "reachable" can be a false alarm.
- A module-level line that runs at import can still change what the test sees if a value it builds reaches the test; the static check covers that through bound names only.
- The hpack mutants and their lines come from the unconfirmed AMENDMENT-3 mapping choice; the paired result is read under that choice.
- Pairs, reproducer and coverage are in the pinned setup with the database off; they do not show what the authors' runs did.

## Seal of this design

`python3 -m prt seal <pkg> AMENDMENT-7.md scripts/run_amendment7.py scripts/analyze_amendment7.py scripts/a7_cover.py scripts/a7_static.py scripts/a7_repro_check.py tests/test_amendment7.py --out results/freeze-amendment-7.json --label amendment-7`
