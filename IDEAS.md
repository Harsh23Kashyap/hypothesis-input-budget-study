# Ideas

All candidates use only the released artifact (CC BY 4.0) and run on a laptop CPU.

## Candidates

1. Predict the default budget's misses from the default run (chosen). Fit a discrete-time detection model on what a 100-input run shows (first-detection inputs 2 to 100, survivors at 100) and predict how many more mutations inputs 101 to 500 find. Compare with the 46 of 337 observed. Ties to two of Harsh's questions: how to measure what a checker misses without the correct answers, and when an estimate is reliable enough to act on (raise the budget) or not.
2. Within-mutation conditional analysis of Table 4. Re-fit the 12 category odds ratios with a conditional logit that compares PBT categories on the same mutation, using results_w_cov_test.csv.zip (1,916,905 test-mutation pairs). Tests whether the category ranking survives once mutation difficulty is held fixed. Backup study named in the plan.
3. Input-1 decomposition. Split the 55% single-input share by test strategy type (for example tests whose all-zeros example is a valid edge case), using the raw sweep logs. Limited by the missing CSV-building script and by foundidx 0 also covering database replay, which the logs do not separate.
4. Cost-aware budget curve. Combine Fig. 24 with the per-test time column to give mutations found per second as a function of budget, per category (extends Table 5). Descriptive; the paper already reports both halves.
5. Main run against sweep consistency. Check whether mutations found by PBTs in the 100-input main run are found within 100 inputs in the sweep. Blocked: sweep and main-run mutation ids use different schemes and separate random subsets (reading notes), so matching is not established.
6. Project-level heterogeneity of the curve. Bootstrap the Fig. 24 shares over projects to report how much of the 55/76/86/96 pattern rests on a few projects (26 of 37 contribute any find). Folded into candidate 1 as the cluster bootstrap.

## Novelty check

Searched on 2026-12-09 (about 10 minutes; OpenAlex returned HTTP 429, so web search and the papers' own reference lists were used): "number of inputs property-based testing bugs", "estimating undiscovered bugs from the discovery curve", "residual risk fuzzing", "property-based testing empirical evaluation Hypothesis".

- Ravi and Coblenz, OOPSLA 2025, DOI 10.1145/3764068: reports the curve at fixed budgets; Sec. 8 calls for further work on inputs against bugs found; no extrapolation.
- Böhme, "STADS: Software Testing as Species Discovery", TOSEM 27(2), 2018, DOI 10.1145/3210309: Good-Turing discovery probability f1/n from species abundance during fuzzing. Needs per-species hit counts; a Hypothesis test stops at its first failure, so the sweep has no singleton counts.
- Böhme, Liyanage and Wüstholz, "Estimating Residual Risk in Greybox Fuzzing", FSE 2021, https://mboehme.github.io/paper/FSE21.pdf: adjusts Good-Turing for adaptive bias in greybox fuzzing. Same data requirement.
- Lee and Böhme, "Dependency-aware Residual Risk Analysis", ICSE 2026, DOI 10.1145/3744916.3773180: finds Good-Turing overestimates residual risk; coverage elements on FuzzBench, not mutation kills in PBT.
- Shi, Keleş, Goldstein, Pierce and Lampropoulos, "Etna: An Evaluation Platform for Property-Based Testing", ICFP 2023, DOI 10.1145/3607860: measures inputs to failure across Haskell generators and sizes; compares strategies, does not predict a budget's misses.
- Goldstein, Cutler, Dickstein, Pierce and Head, "Property-Based Testing in Practice", ICSE 2024, DOI 10.1145/3597503.3639581: interviews; developers rely on defaults.
- Classical software reliability growth models (Goel and Okumoto 1979; Musa and Okumoto 1984) and the shifted beta-geometric model (Fader and Hardie, Journal of Interactive Marketing, 2007) supply the model forms; they are used here as off-the-shelf estimators, not as a contribution.

Verdict: the closest work estimates undiscovered mass in fuzzing from abundance counts. No paper found tests a prediction of the default Hypothesis budget's misses against a 500-input run, and the first-hit-only structure of PBT data rules out the Good-Turing estimators those papers use.

## Chosen hypothesis

Mechanism: Hypothesis's first input is deterministic (the simplest example, or a replayed failure), and after it each random input finds a given mutation with a per-mutation chance p that varies widely across mutations. If p varies across mutations, the per-input hazard falls with the input count, and a model of that heterogeneity fit on inputs 2 to 100 should predict the late finds; a model with one shared hazard should under-predict them.

Hypothesis: a shifted beta-geometric model (p drawn from a Beta distribution), fit on inputs 2 to 100 only, predicts the share of 500-input finds already found at 100 inputs within 3 percentage points of the observed share, and its absolute error is smaller than that of the Goel-Okumoto model (shared exponential hazard), with a 95% project-cluster bootstrap interval for the difference above zero.

Outcomes that can be told apart:
- Supported: sBG error within plus or minus 3 points, and the Goel-Okumoto minus sBG absolute-error interval above zero.
- Heterogeneity not needed: Goel-Okumoto also within 3 points, or the difference interval includes zero.
- Mechanism incomplete: sBG under-predicts by more than 3 points (the predicted share is too high), meaning the first 100 inputs understate the late finds.
- Over-prediction by more than 3 points: the Beta tail puts weight on mutations that 500 inputs still do not find, which would argue for reporting the estimate as an upper bound.
- Ablation: fitting sBG from input 1 (no split) should do worse if the deterministic first phase is a different process; if it does not, the split is not needed.
