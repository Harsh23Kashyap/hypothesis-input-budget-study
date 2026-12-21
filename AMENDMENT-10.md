# Amendment 10: the fork's defaults on the 75 hyperlink mutants, same-seed paired against unmutated hyperlink

Written 2026-12-12 by the experimenter stage, before any session of this design ran. PROTOCOL.md, AMENDMENT-1.md to AMENDMENT-9.md, their code, their seals and run-1 to run-12 are unchanged and stay on record.

## Why

Two open points from the sixth panel review (private notes, summarised here). First, the released sweep marks 30 of the 75 hyperlink mutants Killed on the test_hostnames_idn rows, 4 of them (ids 109, 146, 508, 605) without a find index; no run so far tested whether the fork's default deadline (200 ms) or health checks give those 4 a signature. Second, AMENDMENT-8's database-off chains under the study's overrides kill 18.1 mutants per chain (chain bootstrap of the mean 15.7 to 20.4) against the released 30, and no run measured how much of that gap the fork's defaults close on mutated code. AMENDMENT-8 ran the defaults only on unmutated hyperlink.

## Evidence seen before this seal

Stated so the reader can weigh it; none of it is a session of this design.

- Both venvs (environment/a3/.venv and environment/.venv) were absent at the start of this stage. They were rebuilt through prt heavy by private/scratch/a10/rebuild_env.sh: environment/a3/.venv from environment/a3/freeze.txt with `uv pip install --no-deps` (the rebuilt freeze equals freeze.txt; Hypothesis 6.123.4, pytest 8.3.3, idna 2.10, Python 3.12.13), environment/.venv from environment/uv.lock with `uv sync --frozen`. freeze.txt was not rewritten.
- E0 below was computed once before this seal by calling `released_reading()` of scripts/analyze_amendment10.py on the released files (a tool check of the function; the sealed analysis recomputes it). It showed: the CSV status is the same on every test row of a mutant (0 of 3,219 mutants mixed); per mutant, raw mutmut ok_killed (736) and ok_suspicious (50) both map to Killed and bad_survived (2,433) to Survived; the 86 bad_timeout mutants of the raw logs do not appear in the CSV at all; of hyperlink's 30 Killed, 26 are ok_suspicious and 4 ok_killed; for 146, 508 and 605 the raw record shows test_decoded_urls finding the mutant (inputs 209, 1, 218) while test_hostnames_idn passed 500 valid inputs; for 109 no recorded PBT found it and the records for test_hostnames_ascii and test_hostnames_ascii_nolead are missing.
- Source reading of the mutmut fork (cache/src/saviravi__mutmut, 8d48be9f, mutmut/__init__.py, run_mutation): a mutant is killed when the whole test command exits non-zero; a kill slower than test_time_base plus baseline time times test_time_multiplier is returned as ok_suspicious, still a kill; a run past 10 times the baseline time raises TimeoutError and is returned as bad_timeout, not a kill. The authors' runner (mutation-testing/mutation_testing_info.txt, run_mutation_testing.sh) is `pytest` over src/hyperlink/test with `--test-time-multiplier 2`, so one mutant's status covers the whole hyperlink suite, not one PBT.

So the protocol's reading of "4 kills without an index" as test_hostnames_idn kills is likely wrong at the source: on those rows the status belongs to the mutant, and the test itself recorded no find. This design keeps the two sealed questions and adds a small whole-suite arm that can show which test fails.

## Questions

1. Under the fork's defaults, does test_hostnames_idn on ids 109, 146, 508 and 605 fail with a deadline or health-check signature?
2. On the 75 mutants, how much of the gap between kills under the study's overrides and the released 30 do the fork's defaults close, same seed against same seed?
3. What does a released Killed mean, and do timeouts count as kills? (E0, released files and the fork's source; no session.)

## Sessions

- Environment: environment/a3/.venv (as rebuilt above), hyperlink at ec7d17268809f89f044e04d71225d6a6e4df264d, mutants from the AMENDMENT-5 mapping (the single mapping for hyperlink), written into a private copy per job and never into the cache tree. Plugin scripts/a10_profile.py; 500 inputs; database off.
- Seeds: session j (j = 1 to 40) of every target and arm uses run-8's seed j, `--hypothesis-seed` = int(sha256("amendment-4:hyperlink:idn-baseline:<j>")[:12], 16). A session on mutant m and the session on unmutated hyperlink with the same j form one same-seed pair; so do the default and override sessions of one (m, j).
- Arm default: the fork's defaults (200 ms deadline, every health check on), test_hostnames_idn only, 40 sessions on unmutated hyperlink and 40 on each of the 75 mutants: 3,040 sessions.
- Arm override: the study's AMENDMENT-3 settings (deadline None, filter_too_much and too_slow suppressed), the same 3,040 sessions.
- Arm suite (defaults): the whole src/hyperlink/test directory, the authors' runner scope, `-rfE` so pytest lists every failed test, on unmutated hyperlink and on ids 109, 146, 508, 605, seeds j = 1 to 5: 25 sessions.
- Total 6,105 sessions; at most 6 worker processes; one job is one (arm, target). Run through `prt heavy` with PRT_HEAVY_GB=3. Per session: exit code, the fork's statistics (totalcalls, validcount, foundidx; found_at = foundidx + 1), which of "Domain too long", "FailedHealthCheck", "DeadlineExceeded", "Flaky", "Unsatisfiable" appear in the output, and for the suite arm the failed test ids and every test's statistics. Outputs in results/run-13/ (run-meta.json, sessions.jsonl, progress.jsonl, run-end.json, analysis.json) and one gzip receipt per session in results/receipts/run-13/.

## Endpoints and analysis

scripts/analyze_amendment10.py, sealed with this file, run once on run-13. A session is valid if it ended with exit code 0 or 1, no timeout and no runner error. A kill is a valid session with exit code 1.

- E0 (question 3, deterministic recount): per-mutant status consistency in the CSV; the raw-to-CSV status crosswalk per mutant; raw mutants absent from the CSV by status; label "timed-out mutants are absent from the released CSV" if no bad_timeout mutant is in the CSV and at least one is in the raw logs; hyperlink's kills, test_hostnames_idn finds and the Killed ids without one; for each of the 4 ids its raw status, test_hostnames_idn's own record and the other PBTs with a find index; three string checks on the fork's source.
- E1 (primary for question 1): for each of the 4 ids under the default arm, sessions that fail with "FailedHealthCheck", "DeadlineExceeded" or "Flaky" in the output (signature sessions), kills with a Wilson 95% interval, and the excess kill rate over unmutated hyperlink (paired by j) with a Newcombe (1998) method 10 interval at the Bonferroni level for 75 mutants (z = 3.403). Label per id: "deadline or health-check signature" if at least one signature session, else "no signature in <n> sessions" with the one-sided 95% Clopper-Pearson upper bound for 0 events. Overall: "all 4 carry ...", "none of the 4 carries one" or "<k> of 4 carry one". The suite arm's failed tests per session are reported next to it as descriptive.
- E2 (primary for question 2): expected kills in one pass over the 75 mutants, K = sum over mutants of the kill share across its valid sessions, for each arm; delta = K_default minus K_override; the fraction of the gap closed, delta over (30 minus K_override). Intervals: 95% percentile from resampling the 40 seed indices with replacement, one draw shared by both arms and all 75 mutants (B = 10,000, resampling stream 0). Label: "defaults close the gap" if the released 30 lies inside the K_default interval; else "defaults close part of the gap" if the delta interval's lower end is above 0; else "defaults do not close the gap". Reported beside it: whether the released 26 test_hostnames_idn finds lie inside each arm's K interval, and AMENDMENT-8's seeded_nodb 18.1 (15.7 to 20.4) as a descriptive reference (different seeding mechanism).
- E3 (secondary, per mutant): in each arm, the mutants whose Bonferroni-level excess over unmutated has a lower end above 0, and the mutants with at least one kill; default against override per mutant (same seeds): mutants with any discordant pair, discordant session pairs, and mutants whose Bonferroni-level paired interval excludes 0.
- E4 (checks, descriptive): the unmutated default sessions against run-12's default sessions 1 to 40 and the unmutated override sessions against run-8's sessions 1 to 40, counted identical on exit code and the three statistics; sessions per cause in each arm; timeouts and errors; the shortest and longest session time for each of the 4 ids under defaults.

## Rerun tolerance

Rerunning the sealed analysis on the same inputs reproduces every number exactly. A clean re-execution of 30 run-13 pair sessions drawn with random.Random(10) over the sorted session names, plus all 5 suite sessions of one of the 4 ids drawn with the same stream, in a fresh venv from environment/a3/freeze.txt, must reproduce exit codes and statistics exactly.

## Validation scope

A second implementation by a different agent, importing nothing from src/ or scripts/: its own receipt reading, cause detection, Wilson, Newcombe and Clopper-Pearson intervals, pairing by j and the seed bootstrap (intervals within 0.3 kills and 2 points), and its own reading of the released CSV and raw logs for E0.

## Failure handling

Sessions that time out, error or end with another exit code are kept, counted in run-end.json and left out of the denominators; if more than 5% of an arm's sessions are lost this way, E1 and E2 are also reported counting each lost session as a kill and as a pass.

## What this cannot say

- The authors' harness settings beyond the fork and the runner line are not released; the default arm shows what the fork's defaults do here, not what the authors ran.
- E2 sums per-mutant kill shares from 40 seeds; it is the expected count for one pass with a random seed in this setup, not a count from the authors' single pass.
- The suite arm has 5 sessions per target: it can show that a test fails, not how often.

## Seal of this design

`python3 -m prt seal <pkg> AMENDMENT-10.md scripts/run_amendment10.py scripts/analyze_amendment10.py scripts/a10_profile.py tests/test_amendment10.py --out results/freeze-amendment-10.json --label amendment-10`
