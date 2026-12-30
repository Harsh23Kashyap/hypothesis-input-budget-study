# Study site: Python PBT input budgets

A static site for the reproduction and extension of the input-budget result in Ravi and Coblenz, "An Empirical Evaluation of Property-Based Testing in Python" (OOPSLA 2025). It shows the paper's Fig. 24 reproduced from the released sweep, the sealed extension (can the first 100 Hypothesis inputs predict what 500 find) under both of its settings, the 37 projects held fixed (AMENDMENT-2, run-5) and projects resampled (run-3), a budget check for each project with any find, and the sealed amendment runs (AMENDMENT-3 to AMENDMENT-10, run-7 to run-13), each read from its validated results.

## Distribution inputs

Set `PBT_SOURCE_CACHE` to the absolute directory holding the pinned `ucsd-salad__python-pbt-eval` and `saviravi__mutmut` checkouts before building and checking. The projection still verifies recorded input hashes. See `../SOURCE_DISTRIBUTION_NOTES.md` for exact copy-hash handling; these distribution copies are not new execution seals.

## Build

```
npm ci
npm run build    # runs build/project_data.py, then vite build into dist/
npm run check    # build/check_projection.py compares every field of dist/data.json back to claims.json, results/ and the released sweep in ../../cache (fetched by the released-data step)
```

`build/project_data.py` refuses to write `public/data.json` unless every validation record that is not superseded passed and every input it hashed is unchanged. The first validation record is superseded under AMENDMENT-1 (see `results/validation-disposition.json`); the fixed-cohort values come from `results/run-5/decision.json` and `results/amendment-2-validation.json`.

`SITE_BASE` sets the base path at build time (default `./`). `SITE_URL` sets the production origin with a trailing slash; when set, og:image and the canonical link are absolute and `sitemap.xml` is written. The current dist/ was built with `SITE_URL=https://pbt-input-budgets.pages.dev/`, a proposed name that is not reserved; rebuild with the real origin if it differs. The page carries `noindex` until it is published.

## Check an exported record

The budget check downloads a JSON record with the data hash and claim ids. From the package folder:

```
python3 website/tools/check_export.py <record.json>
```

It prints `ACCEPT` and exits 0 only when the record matches the data the site loaded.

## Design

The design contract is `UI-SPEC.md`; `palette.json` lists every text and line pair with its contrast; `design-entry.json` is the design-registry entry. Reviews: `TASTE_REVIEW.md`, `UNSLOP_REVIEW.md` and the 6-pillar `UI-REVIEW.md`.

## Public viewer build

See [PUBLIC_BUILD.md](PUBLIC_BUILD.md) for the saved-viewer build and the separate research regeneration commands.
