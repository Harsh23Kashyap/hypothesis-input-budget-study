# Exposure ledger

Every look at outcome data before the seal, with what was seen. The evaluation cohort is all 37 sweep projects; the development slice is the projects whose sha256(name) is divisible by 4.

| When | Who or what | Data looked at | What was seen |
|---|---|---|---|
| 2026-12-09, reading stage | authored diagnostic (stdlib csv) | full sweep, all 37 projects | Fig. 24 counts at 1, 20, 100, 350, 500: 185, 257, 291, 322, 337. So 46 of 337 mutations were first found after input 100 (observed share at 100 = 86.4%). Row counts by status and foundidx; per-project PBT-find totals (fuzzywuzzy 0). |
| 2026-12-09, this stage | scripts/dev_check.py, run 1 (results/dev/) | development slice only (8 projects) | slice Fig. 24 counts (59 found by 500, 35 by 100); unbounded sBG fit diverged and predicted 0 additions; GO and MO errors -0.25 points; bootstrap widths. |
| 2026-12-09, this stage | scripts/dev_check.py, run 2 (results/dev2/) | development slice only | bounded fits: sBG error +2.5, GO -0.24, MO -0.24 points; projected full-cohort half-widths 13.9 (sBG error) and about 2.6 (paired difference). Led to the primary-endpoint change recorded in PROTOCOL.md. |
| 2026-12-09, this stage | interactive pandas check | full sweep row structure only | validcount equals foundidx on every found row; validcount below 100 on 3,633 unfound rows and 100 to 499 on 2,465; one Survived row has a foundidx. No model was fit to the full cohort. |
| 2026-12-09, this stage | synthetic data only (tests and a timing check) | simulated cohorts, no sweep data | fit speed and parameter recovery. |

Consequence: the full-cohort observed endpoint (46 additions, 86.4%) was known before the models were chosen. The model family (shifted beta-geometric against Goel-Okumoto and Musa-Okumoto, input 1 split off) has no tuning parameter set against that number; the cutoff 100 and horizon 500 are the paper's. The held-out projects (not in the development slice) are reported separately as a secondary result.

## Interruptions

- Restart 5, 2026-12-10 about 20:38 +0530: the laptop rebooted and stopped every background run and stage agent. For this package no sealed run was in flight: run-8, its analysis, its validation and its clean rerun had finished at 14:51 (CONTINUATION.md). The site stage resumed at 23:30 from the files on disk and the taste gate state kept in website/.taste-skill/gate.json (round 1 of 3 done at 15:50). It read only validated results through website/build/project_data.py; no outcome data was looked at that had not been looked at before, and no sealed file changed.

