# Amendment 3: twenty independent Hypothesis runs of the two projects that hold every late find

Written 2026-12-10 by the experimenter stage, before any replicate, identity or baseline session of this design ran. PROTOCOL.md, AMENDMENT-1.md, AMENDMENT-2.md, their code, their seals and run-1 to run-6 are unchanged and stay on record.

## Why

All 46 late finds of the released sweep (first found after input 100 and by input 500) sit in two of the 26 projects with any find: hyperlink 24 and hpack 22. The sweep holds one random run per (test, mutation) pair, with the Hypothesis example database on. Every sealed result so far (the across-projects D of 6.85 with interval -5.31 to 9.83, and the fixed-cohort interval 5.46 to 8.20) treats that one run's first-find index as fixed. Two things are unmeasured: how much the late-find count moves from one run to the next, and how much of foundidx 0 is database replay rather than a find on the first generated input. Repeated runs of the same mutants with distinct seeds and the database off measure both.

## Questions

1. Across 20 independent runs (distinct seeds, no example database, 500 inputs), how many of the released mutation ids in hpack and hyperlink are first found after input 100, and how much does that count vary between runs?
2. Of the released (test, mutation) pairs of these two projects with foundidx 0, what share is found at the first input in every database-free run, in none, and in some?
3. With one run's outcomes in place of the released rows of these two projects (the other 35 projects unchanged), what are D and the sBG error when the sealed models are refit, and how do they vary over the 20 runs?

## Cohort and mutant identity

- Projects: hpack at commit 02afcab28ca56eb5259904fd414baa89e9f50266 (98 released ids, 9 PBTs, 882 released pairs) and hyperlink at ec7d17268809f89f044e04d71225d6a6e4df264d (75 ids, 14 PBTs, 1,048 released pairs), from the artifact's repository list; the artifact has no diff for either project. Every session runs all of the project's released PBTs, so hyperlink gives 1,050 pairs per run; the 2 pairs absent from the release are kept but left out of pair-level comparisons with it. Tree digests go into run-meta.json.
- A released id is the forked mutmut's (8d48be9f) cache primary key: mutants are numbered from 1 in file-traversal order, and within a file in mutmut's own order. The authors' traversal order is not released. Rule: keep every file order under which the released ids, sorted by (filename, id) as `mutmut results` prints them, reproduce the order of the released log.
- hyperlink: one mapping (4 orders, differing only in where the mutant-free `__init__.py` falls).
- hpack: 26 distinct mappings (1,680 orders). The file of 97 of the 98 ids is the same under all of them; the index inside the file has up to 4 candidates (offsets 0, 6, 62 and 68: whether `struct.py`, 6 mutants, and `huffman.py`, 62 mutants, come before the id's file).
- hpack identity pass, before the replicates: every distinct candidate mutant (379) runs once (seed rule below, run label "identity"). A mapping's agreement is the number of the 98 ids whose candidate gives the same set of finding PBTs as the released rows. The mapping with the highest agreement is used (lowest index on a tie). Identity is "confirmed" if that mapping leads every other mapping by at least 5 ids; otherwise every hpack result of this amendment is labelled "best-matching candidate mutants, identity not confirmed". The pass is one run per candidate, and that caveat goes with its agreement numbers.

## Sessions

- Environment: environment/a3, built by environment/a3/build_env.sh: a uv venv with Python 3.12.13, the artifact's requirements_for_repos.txt pins for the packages these two projects need (environment/a3/requirements.txt), then the artifact's Hypothesis fork (67bd0b83, version 6.123.4) and mutmut fork (8d48be9f, version 2.5.1) from their pinned commits; resolved set in environment/a3/freeze.txt. No Docker.
- One session is one pytest process on a private copy of one project with one mutant written into it (none for a baseline), running exactly the project's released PBT node ids. Plugin scripts/a3_profile.py loads a profile with max_examples 500, database None, deadline None, and the filter_too_much and too_slow health checks suppressed. Reason for the suppression: the release ran hyperlink's three ASCII hostname tests to 5,000 calls with about 100 valid inputs, while the pinned fork's default health check stops them at the start (seen in a pre-seal timing session on the unmutated project, which ran no mutant). Settings written in the projects' tests stay as written.
- Seed: `--hypothesis-seed` = int(sha256("amendment-3:<project>:<mutation>:<run>")[:12], 16); PYTHONHASHSEED 0; bytecode writing and the pytest cache off; timeout 600 s per session.
- Per test: totalcalls, validcount, foundidx (the fork's bbbfirstbug, valid inputs before the first failure) and time, parsed from the fork's statistics block. A test without a block (an error or a health check) is recorded as missing and is not a find.
- Runs: R = 20 replicate runs per released id, plus one unmutated baseline session per project and run (40). At most 6 worker processes. Run-major order, so a stopped run leaves whole runs.
- Outputs: results/run-7/ (run-meta.json, sessions.jsonl, progress.jsonl, identity.json, run-end.json) and one gzip receipt per session in results/receipts/run-7/. A stopped or failed run is kept with its log; a correction is AMENDMENT-4.md and a new run directory.

## Endpoints and analysis

Computed from sessions.jsonl by an analysis script that is sealed in its own record before any session output is read; it follows this section exactly.

- Per run r and id: found_at = min over the project's PBTs of foundidx + 1 (the released notebook rule). n_k(r) = ids with found_at <= k. Late finds L(r) = n_500(r) - n_100(r), per project and in total.
- A1, run-to-run variation: mean, SD, minimum and maximum of L(r) over the 20 runs, per project and in total; where the released 46 (22 and 24) falls among the 20 totals. Descriptive: 20 runs of 2 projects give no interval for a population of projects.
- A2, per id: the share of the 20 runs that find it within 100 inputs and within 500; the counts of ids found within 500 in every run, in none, and in some.
- A3, foundidx 0: among the released pairs of these two projects with foundidx 0 (3 pairs; the other 1,927 released pairs record a later find or none), the share found at foundidx 0 in all 20 runs (a first-input find that needs no database), in none (consistent with database replay or with a find tied to the authors' seed), and in some. The 40 baseline sessions give each PBT's failure count on unmutated code.
- A4, refit per run: for each run, the released sweep with the hpack and hyperlink rows replaced by that run's rows (same columns; status Killed when any PBT found the id), then the sealed endpoint at c = 100, H = 500 with the AMENDMENT-1 fits: D, the sBG error, the Musa-Okumoto and Goel-Okumoto errors and the predicted additions. Report the 20 values (median, minimum, maximum), the number of runs with D > 0, with |sBG error| <= 3, and with |Musa-Okumoto error| < |sBG error|. No bootstrap inside a run.
- Labels, fixed now: the released total of 46 is "typical" if it lies within the minimum and maximum of the 20 run totals and "atypical" otherwise; the sign of D is "stable across runs" if D > 0 in at least 19 of 20 runs, otherwise "not stable"; the sBG 3-point target is "met across runs" only if it is met in at least 19 of 20 runs.

## Costs

Pre-seal timing on unmutated projects, two sessions at once under a load average of about 19: hpack 14.4 s and hyperlink 42.2 s per session. Sessions: 40 baselines, 379 identity candidates and 3,460 replicates (3,879 in all), about 97,000 CPU seconds, about 4.5 hours on 6 workers. Started detached through `prt heavy` with PRT_HEAVY_GB=3.

## Rerun tolerance

- Analysis: rerunning the sealed analysis on sessions.jsonl reproduces every number exactly.
- Sessions: with a fixed seed Hypothesis is deterministic in the same environment. A clean re-execution of 30 replicate sessions, drawn with seed 3, in a fresh venv built from environment/a3/freeze.txt must reproduce totalcalls, validcount and foundidx of every test exactly; times are not compared.

## Validation scope

A second implementation by a different agent, importing nothing from src/ or scripts/, re-parses the receipts' stdout with its own parser, recomputes A1 to A3 and the identity scores exactly, and refits A4 with its own likelihoods (within 0.01 points).

## Failure handling

Sessions with a pytest exit code other than 0 or 1, timeouts, missing statistics blocks and runner errors are kept and counted in run-end.json. If more than 5% of replicate sessions fail in one of these ways, the analysis reports every result with and without them.

## What this cannot say

- The replicates measure Hypothesis's run-to-run variation on 173 mutants of 2 projects. They add no project; the across-projects interval stays as sealed.
- If hpack identity is not confirmed, the hpack results describe candidate mutants in the same files, not the released ids.
- The released runs had the database on and a random seed; these runs differ in both by design. A3 cannot separate database replay from a first-input find tied to one seed with certainty.

## Unrun at registration

The analysis script, the second implementation and the clean re-execution are later stages. The other 35 projects are not rerun.

## Seal of this design

`python3 -m prt seal <pkg> AMENDMENT-3.md src/pbt_a3.py scripts/run_amendment3.py scripts/a3_profile.py tests/test_pbt_a3.py environment/a3/requirements.txt environment/a3/freeze.txt environment/a3/build_env.sh --out results/freeze-amendment-3.json --label amendment-3`
