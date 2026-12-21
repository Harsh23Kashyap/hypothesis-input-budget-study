# Data and licenses

## Data used

- Ravi and Coblenz, python-pbt-eval, the reproduction package of "An Empirical Evaluation of Property-Based Testing in Python" (OOPSLA 2025). GitHub github.com/ucsd-salad/python-pbt-eval at commit 29ef46af8d3a966118bf33890da9468c31422fa2, and Zenodo record 16921991 (concept DOI 10.5281/zenodo.16912461), python-pbt-eval.zip, 54,452,980 bytes, md5 e6833778b549946f5f7c8347f07fc4b3. License: CC BY 4.0 (LICENSE.txt in the repository; the Zenodo record says the same). The Zenodo files and the GitHub files used here are byte-identical.
- Files read: mutation-testing/data/param_sweep_times_df.csv (sha256 466d767afe98e0addfcfd1c63f9273d624ddc6fbdb08fb6215080ba98ad8cea4) and mutation-testing/data/tested_detections.csv (sha256 ed80f8c1545ad634248465726b6837b59f4138687d5daed8024edb8af13e80e0); pbt-classification/analysis/figures.ipynb, read for the Fig. 24 and Table 5 rules and saved outputs.
- No released file is copied into this repository. Numbers derived from the data (counts, fitted parameters, intervals) are in results/ and on the site, with attribution to the authors.
- Paper: DOI 10.1145/3764068; author copy at https://cseweb.ucsd.edu/~mcoblenz/assets/pdf/OOPSLA_2025_PBT.pdf. Cited, not copied.

## Code read, not copied

- github.com/saviravi/hypothesis at 67bd0b83 (MPL 2.0) and github.com/saviravi/mutmut at 8d48be9f (BSD 3-clause), the forks used to produce the sweep. Read to understand what foundidx counts; no code taken.

## Code run, not redistributed (AMENDMENT-3 to AMENDMENT-10)

- github.com/saviravi/hypothesis at 67bd0b83 (MPL 2.0) and github.com/saviravi/mutmut at 8d48be9f (BSD 3-clause), installed into environment/a3/.venv by environment/a3/build_env.sh to rerun the sweep's PBTs.
- hpack (github.com/python-hyper/hpack at 02afcab2, MIT, Cory Benfield) and hyperlink (github.com/python-hyper/hyperlink at ec7d1726, MIT, Glyph Lefkowitz and contributors), the two projects rerun, at the commits in the artifact's repository list. Each session ran on a fresh local copy; no project code is in this repository.
- The pinned PyPI packages in environment/a3/requirements.txt (the artifact's requirements_for_repos.txt pins) keep their own licenses. Among them idna 2.10 (its metadata says "BSD-like"), whose "Domain too long" error is the first exception in every AMENDMENT-4 failure; AMENDMENT-5 to AMENDMENT-8 and AMENDMENT-10 ran in the same pinned environment.
- Run outputs (receipts in results/receipts/run-7/, results/receipts/run-8/, results/receipts/run-9/, results/receipts/run-10/, results/receipts/run-11/, results/receipts/run-12/ and results/receipts/run-13/, and the clean-rerun receipts) hold test statistics, line-trace hit counts, covered line numbers and stdout from those runs, including the falsifying hostnames that Hypothesis generated, not project source.

## Our code

MIT (LICENSE). Python dependencies (numpy, pandas, scipy, pytest) are installed from environment/uv.lock and keep their own licenses (BSD 3-clause for numpy, pandas and scipy; MIT for pytest). Site fonts, icons and components: THIRD_PARTY_NOTICES.md.

## Attribution

Data: Savitha Ravi and Michael Coblenz, python-pbt-eval, Zenodo, DOI 10.5281/zenodo.16921991, CC BY 4.0. This study changes nothing in the data; every derived number is our computation and our responsibility.
