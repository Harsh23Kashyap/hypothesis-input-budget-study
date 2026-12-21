# Gap

Paper: Savitha Ravi and Michael Coblenz, "An Empirical Evaluation of Property-Based Testing in Python", PACMPL 9 (OOPSLA2), Article 412, 2025, DOI 10.1145/3764068. Artifact: github.com/ucsd-salad/python-pbt-eval at 29ef46af, Zenodo 10.5281/zenodo.16921991 (CC BY 4.0).

## Demonstrated

- RQ3 (Sec. 5.2, Fig. 24): in a parameter sweep over 37 projects (40 mutation-tested projects minus forgi and chopsticks, which the paper excludes, and BIGSI, which is absent from the released sweep without comment), each project's property-based tests (PBTs) were run with 500 Hypothesis inputs against a random subset of about 100 mutations. For each mutation the minimum input number at which any PBT first failed was recorded. Of the mutations a PBT found within 500 inputs, 55% were found at input 1, 76% within 20, 86% within 100 (Hypothesis's default) and 96% within 350. The denominator, not printed, is the count found within 500 (about 337 in Fig. 24).
- Assumptions: one random run per (test, mutation) pair ("Due to the randomness of property-based testing, it may not always be the case that the n th input will find the bug", Sec. 3.4); the share is relative to what 500 inputs found, not to all detectable mutations; mutations no PBT caught within 500 inputs do not enter the denominator.
- RQ2 (Table 4, Fig. 21): PBT functions kill mutations at higher per-test rates than unit tests (odds ratio 51.91 with coverage as a covariate), and exception, inclusion and type-checking PBTs have the highest odds ratios among the 12 categories. Not the target of this study.

## Reproducible here

- Fig. 24 and the four RQ3 percentages: exactly, by replaying the notebook rule (figures.ipynb cell 21) on the released param_sweep_times_df.csv (37,247 rows). An authored diagnostic in the reading stage gave 185, 257, 291 and 322 of 337 mutations (54.9%, 76.3%, 86.4%, 95.5%).
- Table 5 (mean time per category at 100 inputs): exactly, from the same CSV and tested_detections.csv (figures.ipynb cell 23).
- Not reproducible here: rerunning mutmut and Hypothesis on the 37 projects (each needs its own pinned dependencies and some ran on a cluster), and therefore any second random run per pair.

## Weakness

- The paper reads the curve at fixed budgets but gives no way to know, from a run at the default 100 inputs, how much a larger budget would add. A developer who runs 100 inputs sees only what was found; the 14% of 500-input finds that need more than 100 inputs are invisible without the 500-input run. This is a measurement of what a checker misses without the answer key.
- Input 1 is not a random input. In the pinned Hypothesis fork (6.123.4 at 67bd0b83), generate_new_examples first tries the all-zeros buffer (the simplest example), and a replayed failure from the example database also reports foundidx 0. So the 55% "single input" share mixes a deterministic phase with random generation, and any extrapolation that fits the curve from input 1 mixes two processes.
- One random run per pair: the paper's curve is a single realization. The sweep cannot be rerun here, but the uncertainty from which projects happened to be sampled can be measured with a project-level cluster bootstrap, which the paper does not report.
- Data facts that limit any reanalysis (checked in the reading stage): 26 of 37 sweep projects have any PBT-found mutation; fuzzywuzzy has 399 Killed rows in the sweep, all with no recorded index, while Table 2 credits its PBTs with 69 of 71 main-run mutations; 3,633 unfound rows stopped before 100 valid inputs and 2,465 between 100 and 499, so the 500 budget was not reached by every test; the script that built the CSV from the raw logs is not released.
- Superseding note (12 Dec 2026, the second bullet above is kept as written): "a replayed failure from the example database also reports foundidx 0" does not hold for the pinned fork. AMENDMENT-8 found that its default phases are explicit and generate only, so a stored example is never replayed unless Phase.reuse is added, and that a replayed failure prints no statistics, so it carries no index. Whether any released foundidx-0 row came from replay is unresolved. The all-zeros first example named there is not affected by this note.

## Prior work

- The paper itself (Sec. 8) calls for "further work studying how the number of inputs relates to bugs found in the real world" and does not model the curve.
- Software testing as species discovery (Böhme, TOSEM 2018, DOI 10.1145/3210309) and residual-risk estimation in greybox fuzzing (Böhme, Liyanage and Wüstholz, FSE 2021, https://mboehme.github.io/paper/FSE21.pdf) estimate undiscovered mass from Good-Turing singleton counts. They need abundance data (how many inputs hit each species). Hypothesis stops a test at its first failure, so the sweep records only first-hit times; singleton counts do not exist in this data. Lee and Böhme (ICSE 2026, DOI 10.1145/3744916.3773180) report that Good-Turing overestimates residual risk in fuzzing; they work on coverage elements, not mutation kills.
- Software reliability growth models (Goel and Okumoto, IEEE Transactions on Reliability, 1979; Musa and Okumoto, ICSE 1984) extrapolate fault discovery from the times of first detection, which is the shape of this data. Their usual setting is calendar test time on one system, not inputs per property test.
- Etna (Shi et al., ICFP 2023, DOI 10.1145/3607860) measures inputs-to-failure for Haskell PBT generators on injected bugs, and Goldstein et al. (ICSE 2024, DOI 10.1145/3597503.3639581) interview PBT users; neither tests whether the default budget's misses can be predicted from the default run.
- No work found that fits a detection model on the first 100 Hypothesis inputs and checks its prediction against a 500-input run (novelty check in IDEAS.md).

## Outcomes

- Useful: a model fit only on inputs 2 to 100 predicts the share of 500-input finds already found by 100 (observed 86.4%) within 3 percentage points, with a 95% project-cluster bootstrap interval, and beats a homogeneous-hazard model by a margin whose interval excludes zero. That would give a developer an estimate of what the default budget misses from the default run alone.
- Tie: the mechanism-linked model and the logarithmic reliability model differ by less than 2 points in absolute error, interval inside plus or minus 2. Then the simpler curve is enough and heterogeneity adds nothing measurable at this cohort size.
- Failure: every model misses by more than 3 points in the same direction. Under-prediction would mean late finds come from something the first 100 inputs do not show (for example generation that changes with the input count, or mutations that only the rare long inputs reach); that is itself a finding about when a 100-input estimate should not be trusted.
