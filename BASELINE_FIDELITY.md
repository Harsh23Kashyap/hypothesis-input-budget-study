# Baseline fidelity: RQ3 parameter sweep (Fig. 24 and Table 5)

Reported, Ours and Tolerance were written on 2026-12-09 before the baseline replay below was run. The Verdict was added after the development-slice run.

## Reported

- Source: Ravi and Coblenz, OOPSLA 2025 (DOI 10.1145/3764068), Sec. 5.2, Fig. 24 (page 22) and the RQ3 result box: "Over half of the mutations (55%) were found with a single input to a PBT. 76% of mutations were found within the first 20 inputs to a PBT function, 86% within the first 100 inputs, and 96% within the first 350 inputs." Fig. 24 levels off near 337 mutations at 500 inputs (read off the plot, not printed).
- Table 5 (page 22), mean time in seconds for a PBT function at 100 inputs, by category: type checking 2.519, constant equality 1.085, GE bounds 0.620, GE non-equality 0.519, constant non-equality 0.511, constant bounds 0.391, inclusion 0.387, commutative paths 0.372, roundtrip 0.283, partial roundtrip 0.262, constant inclusion 0.127, exception raising 0.083. The notebook's saved output (pbt-classification/analysis/figures.ipynb, cell 23) prints the same values to more digits.
- Reference implementation: figures.ipynb cells 20 and 21 (Fig. 24) and 23 (Table 5) at commit 29ef46af.

## Ours

- Kind: released-output replay. The input is the released mutation-testing/data/param_sweep_times_df.csv (sha256 466d767a...ea4) and tested_detections.csv (sha256 ed80f8c1...0e0). No mutation testing is rerun.
- Code: src/pbt_budget.py reimplements the notebook rules with pandas 2.2.3 (fig24_counts, table5_times). Rule for Fig. 24: keep rows with status Killed and a recorded foundidx, add 1, take the minimum per (filename, mutation), count mutations at or below each k. Percentages are count(<= k) over count(<= 500), the only denominator that reproduces the printed values; the paper does not state it.
- Setting differences: the notebook reads foundidx with pandas' default NA handling; we read every column as text and parse "None" explicitly. Both give the same set of found rows (1,213 Killed rows with an index). The notebook's Table 5 matches test names by the last "::" segment only, so a test name shared by two projects takes the first match; we keep that rule.
- Development slice before the seal: projects whose sha256(project name) is divisible by 4 (rule in src/pbt_budget.py, dev_projects). The full-cohort replay runs inside the sealed runner.

## Tolerance

- Fig. 24, full cohort: each of the four printed percentages must equal the rounded value of our share (55, 76, 86, 96), and count(<= 500) must lie within 5 mutations of the plotted plateau (332 to 342). An exact replay of the notebook rule should hit these with no slack; any miss is a discrepancy to explain, not to tune away.
- Table 5, full cohort: every category mean must match the printed value to 3 decimals (absolute difference under 0.0005 s).
- Development slice: no numeric target (the paper reports no per-project values). The slice run checks the code path, that the curve is non-decreasing, and that input 1 holds the largest single-input share, as in the paper.

## Verdict

Development slice, run 2026-12-09 twice through scripts/dev_check.py, both runs kept with logs and gzip receipts (results/dev/ and results/dev2/). Evidence label: released-output replay on the development slice. The Fig. 24 part is identical in both runs; they differ only in the extension fits (see PROTOCOL.md).

- Slice: 8 of 37 projects (aiosmtplib, ciw, cyberpandas, dsntnn, ethkeys, habitipy, hissp, hyperlink); 6 have any PBT-found mutation.
- Counts at k = 1, 5, 20, 100, 350, 500: 29, 30, 30, 35, 48, 59. The curve is non-decreasing over all 17 notebook budgets, and input 1 holds the largest single-input count (29 of 59; input 2 holds 1). Both slice checks pass.
- The slice's shape differs from the paper's pooled curve (35 of 59, 59.3%, by 100 inputs against 86% pooled), which is expected from 6 contributing projects and is why the slice is not compared with the paper's numbers.
- Full-cohort verdict: pending the sealed run (results/run-1/baseline.json applies the tolerances above automatically). An earlier authored diagnostic with the stdlib csv module, separate from this code, gave 185, 257, 291 and 322 of 337 (54.9%, 76.3%, 86.4%, 95.5%), which would be within tolerance; it is not this code and not the verdict.

## Final verdict (appended 2026-12-11)

- Full cohort, sealed run-1 and amended run-3 (results/run-1/baseline.json, results/run-3/baseline.json, which apply the tolerances above): Fig. 24 gives 185, 257, 291 and 322 of 337 mutations within 1, 20, 100 and 350 inputs (54.9%, 76.3%, 86.4%, 95.5%), which round to the paper's 55, 76, 86 and 96; count(<= 500) is 337, inside 332 to 342. Table 5: 12 of 12 category means within 0.0005 s of the printed values (largest difference 0.00033 s). Every tolerance passes with no slack used. A second implementation recomputed the same counts (results/amendment-1-validation.json) and the clean reruns matched (results/rerun.json and later rerun records).
- Verdict: the reproduction is exact for Fig. 24 and Table 5. Evidence label: released-output replay. The line above that reads "pending the sealed run" was written before run-1 and is superseded by this section.
- Later analyses did not change it. Without test_hostnames_idn the same rule gives 288 of 313 within 100 inputs (results/amendment-4-fig24-check.json, a post hoc diagnostic, not a fidelity check).
