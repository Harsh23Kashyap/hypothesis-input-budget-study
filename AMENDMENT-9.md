# Amendment 9: correction of AMENDMENT-8's identity counts (analysis only)

Written 2026-12-12 by the experimenter stage, after the sealed AMENDMENT-8 analysis ran once on run-12 and before this correction ran. AMENDMENT-8.md, its code, its seal, run-12 and results/run-12/analysis.json are unchanged and stay on record. No session is run.

## What went wrong

The sealed AMENDMENT-8 function `same` compares a pair's exit codes and the whole statistics dictionary, which includes `time`, the wall-clock seconds the fork prints. Two sessions with the same inputs almost never print the same time, so the sealed counts are wrong by construction: A3 reports 0 of 400 default sessions identical to run-8, and B1 reports 138 of 750 shareddb sessions identical to seeded_nodb, giving the label "database changes outcomes". The protocol's own wording for both is exit code and statistics in the sense of totalcalls, validcount and foundidx, as in every earlier amendment's rerun tolerance.

Seen before this seal, stated so the reader can weigh it: a direct check after the sealed analysis found 400 of 400 and 750 of 750 identical when time is left out (this stage's working notes; not a record).

## Correction

scripts/analyze_amendment9.py loads scripts/analyze_amendment8.py unchanged and replaces only `same`: equal exit code, statistics present in both or in neither, and equal totalcalls, validcount and foundidx. It recomputes the A3 identity count and B1 with the sealed B1 label rule, into a new directory, results/run-12-a9/analysis.json. Every other AMENDMENT-8 endpoint (A1, A2, the A3 two-by-two and interval, B2, the chain summaries) does not use `same` and stands as sealed.

## Seal of this correction

`python3 -m prt seal <pkg> AMENDMENT-9.md scripts/analyze_amendment9.py --out results/freeze-amendment-9.json --label amendment-9`
