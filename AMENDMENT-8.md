# Amendment 8: test_hostnames_idn under the fork's defaults, and chains of mutants that share an example database

Written 2026-12-12 by the experimenter stage, before any session of this design ran. PROTOCOL.md, AMENDMENT-1.md to AMENDMENT-7.md, their code, their seals and run-1 to run-11 are unchanged and stay on record.

## Why

Two open points from the fifth panel review (private notes, summarised here). First, run-8's 24.3% failure rate of test_hostnames_idn on unmutated hyperlink (97 of 400) was measured with the study's own settings: deadline None and the filter_too_much and too_slow health checks suppressed. If the pinned fork's default deadline (200 ms) or health checks stop or change those sessions, the rate may not hold in a setup closer to the authors'. Second, every session so far ran with the example database off. If the authors' sweep kept one database across mutants, a stored failure could be replayed for later mutants and shape the released late finds.

## Evidence seen before this seal

Tool checks in private/scratch/a8-precheck (pre.py, pre2.py, pre3.py, outputs pre.json, pre2.json, pre3.json), stated so the reader can weigh them; none is an endpoint:

- One session with the default arm settings and run-8's seed 38571920305601 gave (577, 465, 465), the same statistics as run-8 session idn-baseline-0002, and "Domain too long".
- With `--hypothesis-seed` the fork never uses the database: core.py sets database_key to None when global_force_seed is set, and no database directory was created. So database sessions here are seeded through A8_SEED (scripts/a8_profile.py seeds Hypothesis's global Random); the same A8_SEED gave the same statistics twice on two fresh databases (438, 370, 370).
- The fork's default phases are (explicit, generate) (_settings.py line 587, comment "only include explicit and generated inputs"): no reuse and no shrink phase. In 8 sessions after a database held 2 stored failures, the test passed 8 times with no replay. With Phase.reuse added, one session failed on replay with "Domain too long" and the fork printed no statistics block for it.
- The released sweep for this test, already read in earlier stages: 30 of 75 hyperlink mutants Killed, 26 with a find index (inputs 66 to 474, none at input 1) and 4 Killed without one.

## Questions

1. Does the failure rate of test_hostnames_idn on unmutated hyperlink survive the fork's default deadline and health checks (database off, 400 seeds)?
2. Under the fork's default phases, does a database shared across the 75 mutants change any outcome?
3. If the database is replayed (Phase.reuse on), do chains over the 75 mutants in released id order reproduce the released pattern: 30 kills, 4 of them without a find index?

## Sessions

- Environment: environment/a3/.venv (environment/a3/freeze.txt, Hypothesis fork 67bd0b83, idna 2.10, Python 3.12.13), unchanged. hyperlink at ec7d17268809f89f044e04d71225d6a6e4df264d. Session command: src/pbt_a3.py session_cmd and session_env with the plugin scripts/a8_profile.py in place of scripts/a3_profile.py; only test_hostnames_idn runs; 500 inputs.
- Arm default: N = 400 sessions on unmutated hyperlink, database None, no deadline or health-check setting (so the fork's defaults: 200 ms deadline, every health check on). Seed of session i is run-8's seed of session i (`--hypothesis-seed` = int(sha256("amendment-4:hyperlink:idn-baseline:<i>")[:12], 16)), so each session pairs with run-8 session i.
- Chain arms, 10 chains each. A chain runs the 75 released hyperlink ids in ascending id order, one session per mutant, one after the other, in one private hyperlink copy, writing each mutant from the AMENDMENT-5 mapping and restoring the file after. Settings as AMENDMENT-3 (deadline None, the two health checks suppressed). A8_SEED of chain c and id m: int(sha256("amendment-8:hyperlink:chain:<c>:<m>")[:12], 16), the same in all three arms.
  - seeded_nodb: a fresh empty database for every session (nothing can be shared or replayed).
  - shareddb: one fresh database per chain, shared by its 75 sessions; the fork's default phases.
  - shareddb_reuse: the same plus Phase.reuse.
- Sessions: 400 + 3 x 10 x 75 = 2,650. At most 6 worker processes; one chain is one job. Run through `prt heavy` with PRT_HEAVY_GB=3.
- Per session: exit code, the fork's statistics (totalcalls, validcount, foundidx; found_at = foundidx + 1), and which of "Domain too long", "FailedHealthCheck", "DeadlineExceeded", "Flaky" appear in the output. Outputs results/run-12/ (run-meta.json, sessions.jsonl, progress.jsonl, run-end.json, analysis.json) and one gzip receipt per session in results/receipts/run-12/.

## Endpoints and analysis

scripts/analyze_amendment8.py, sealed with this file, run once on run-12. A session is valid if it ended with exit code 0 or 1, no timeout and no runner error; missing statistics do not make it invalid here (a replayed failure prints none).

- A1 (primary for question 1): flake failures (exit 1 with "Domain too long" in the output) over valid default sessions, Wilson 95% interval. Label: "survives the study's overrides" if the Wilson lower bound is at least 5% (the AMENDMENT-4 rule), else "does not survive". Also their find positions and the count within 100 inputs.
- A2: valid default sessions by outcome: pass; "Domain too long"; health-check failure without it; deadline or Flaky failure without either; other failure.
- A3: pairs with run-8 by seed: both fail, default only, run-8 only, neither; the count with identical exit code and statistics; the paired difference in failure rate (default minus run-8) with a Newcombe (1998) method 10 interval. Same-seed pairs differ only in the deadline and health-check settings.
- B1 (question 2): shareddb against seeded_nodb, paired by (chain, id): identical exit code and statistics. Label "database inert under the fork's default phases" if every pair with both sessions valid is identical, else "database changes outcomes".
- B2 (question 3, primary for the database): for shareddb_reuse, kills (exit 1) per chain and the pooled share of kills without a find index, each with a 95% percentile interval from resampling the 10 chains (B = 10,000, resampling stream 0). Label "persistent database reproduces the released pattern": "yes" if the released 30 kills lies inside the interval of mean kills per chain and the released share 4 of 30 lies inside the interval of the share; "no" if neither does; "partly" otherwise. The same summaries for seeded_nodb and shareddb are reported as descriptive.
- Released values (from the sweep CSV): 75 mutants, kills, kills with and without index, finds at input 1, each count with a Wilson interval.

## Rerun tolerance

Rerunning the sealed analysis on the same inputs reproduces every number exactly. A clean re-execution of 30 run-12 default sessions drawn with random.Random(8) and of 2 whole chains (one shareddb, one shareddb_reuse, drawn with the same stream) in a fresh venv from environment/a3/freeze.txt must reproduce exit codes and statistics exactly.

## Validation scope

A second implementation by a different agent, importing nothing from src/ or scripts/: its own receipt reading, cause detection, Wilson and Newcombe intervals, pairing and chain bootstrap (intervals within 0.5 kills and 2 points).

## Failure handling

Sessions that time out, error or end with another exit code are kept, counted in run-end.json and left out of the denominators; if more than 5% of an arm's sessions are lost this way, its endpoint is also reported counting each lost session as a failure and as a pass.

## What this cannot say

- The authors' harness, settings and database location are not released beyond the fork; the chain arms show what a shared database would and would not do with this fork, not what the authors ran.
- The default arm restores the fork's defaults only for deadline and health checks; the database stays off, as in run-8.
- Ten chains per arm give chain-to-chain variation for one order of the 75 ids (the released id order).

## Seal of this design

`python3 -m prt seal <pkg> AMENDMENT-8.md scripts/run_amendment8.py scripts/analyze_amendment8.py scripts/a8_profile.py tests/test_amendment8.py --out results/freeze-amendment-8.json --label amendment-8`
