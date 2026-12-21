# Amendment 11: correction of AMENDMENT-10's E2 label, identity counts and an independent-seed reference (analysis only)

Written 2026-12-12 by the experimenter stage, after run-13 ran and the sealed AMENDMENT-10 analysis ran once on it, and before this analysis ran. AMENDMENT-10.md, its code, its seal, run-13 and results/run-13/analysis.json are unchanged and stay on record. No session is run.

## What went wrong

AMENDMENT-10's E2 label rule gives "defaults close the gap" whenever the released 30 lies inside the interval of K_default, without asking whether the defaults changed K at all. In run-13 the defaults changed no session: K_default and K_override are both 22.5, delta 0.0 with interval 0.0 to 0.0. The label fires because one seed j is shared by all 75 mutants, so the seed bootstrap moves every mutant together and gives a wide interval (13.15 to 33.6) for both arms; the released 30 lies inside both. The sealed label "defaults close the gap" is therefore wrong by construction: there is no difference between the arms for the defaults to close.

## Seen before this seal

Stated so the reader can weigh it: the sealed AMENDMENT-10 output (results/run-13/analysis.json), and a direct check in this stage's working session on run-13's sessions.jsonl: under both arms, 74 of the 75 mutants give exactly the same exit code and statistics as unmutated hyperlink in all 40 same-seed sessions; id 109 differs in all 40 (other statistics), with 12 kills against 12, 8 discordant pairs each way. The default and override sessions of each (target, j) were not compared before this seal.

## Correction and additions

scripts/analyze_amendment11.py reads run-13's sessions, AMENDMENT-10's analysis.json and run-12's default sessions, and writes a new directory, results/run-13-a11/analysis.json.

- E2 corrected label: "defaults close the gap" if the lower end of the delta interval is above 0 and the released 30 lies inside the K_default interval; "defaults close part of the gap" if the delta lower end is above 0 otherwise; else "defaults do not close the gap". The sealed label is kept next to it.
- Identity: per arm, the mutants whose 40 sessions all equal the unmutated session with the same seed on exit code and (totalcalls, validcount, foundidx), the session count, and the list of mutants that do not; default against override, the count of (target, j) pairs with equal exit code and statistics.
- Independent-seed reference: AMENDMENT-8's chains seed every mutant session separately, and a single sweep pass presumably does too (not released). If test_hostnames_idn behaves on a mutant as on unmutated code, the kills in one such pass are Binomial(75, p), with p the failure rate on unmutated hyperlink. p is taken from run-12's 400 default sessions (the fork's defaults; run-13's 40 unmutated default sessions repeat run-12's first 40 exactly and add no data). Reported: 75p with 75 times the Wilson bounds, the central 95% interval of Binomial(75, p), whether the released 26 test_hostnames_idn finds and the released 30 mutant-level kills lie inside it, and P(X >= 26) and P(X >= 30) at p and at the Wilson upper bound. The reference rests on the identity result for 74 ids and on 109's equal kill count, not on a separate test.

## What this cannot say

- The authors' seeds per mutant are not released; the independent-seed reference is a model of one pass under the stated assumption, not a count from the authors' pass.
- A tail probability for 26 or 30 is a statement about this setup's flake rate, not about the cause of the released finds.

## Seal of this correction

`python3 -m prt seal <pkg> AMENDMENT-11.md scripts/analyze_amendment11.py tests/test_amendment11.py --out results/freeze-amendment-11.json --label amendment-11`
