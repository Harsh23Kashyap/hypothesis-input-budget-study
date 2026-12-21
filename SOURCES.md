# Sources

All accessed 2026-12-09. Shared downloads are under the shared cache directory (cache/papers, cache/datasets, cache/src), not inside this package.

## Paper

- Savitha Ravi and Michael Coblenz. 2025. An Empirical Evaluation of Property-Based Testing in Python. Proc. ACM Program. Lang. 9, OOPSLA2, Article 412. DOI https://doi.org/10.1145/3764068.
  - Copy used: author copy https://cseweb.ucsd.edu/~mcoblenz/assets/pdf/OOPSLA_2025_PBT.pdf, 982,952 bytes, 32 pages, sha256 83709fdc1abf0a9ce82c4f80dcd45d117d4889bb978b542b6913b9722b482301 (PDF created 4 Sep 2025). The ACM PDF link returned HTTP 403 to scripts.
  - License: CC BY 4.0 (stated on page 1).
  - Used for: full reading, the reported numbers, the RQ3 reproduction target (Sec. 5.2, Fig. 24) and the stated limitations.
- OpenAlex work record for DOI 10.1145/3764068, https://api.openalex.org/works/doi:10.1145/3764068. Used for: authorship, affiliations and open-access status.

## Code and data

- Artifact repository: https://github.com/ucsd-salad/python-pbt-eval, commit 29ef46af8d3a966118bf33890da9468c31422fa2 (21 Aug 2025), shallow clone. License: LICENSE.txt, Creative Commons Attribution 4.0 International (sha256 9ba9550ad48438d0836ddab3da480b3b69ffa0aac7b7878b5a0039e7ab429411). Used for: the released mutation-testing and parameter-sweep data and the analysis notebook.
  - mutation-testing/data/param_sweep_times_df.csv, sha256 466d767afe98e0addfcfd1c63f9273d624ddc6fbdb08fb6215080ba98ad8cea4 (37,247 rows). RQ3 input.
  - mutation-testing/data/results_w_cov_test.csv.zip, sha256 220fb2fd6b906aeac22aea0e40f515d2cd1b4ef9c76d2c0627ea8bc761f0b365. RQ2 input (the CSV the authors loaded into JMP).
  - mutation-testing/data/tested_detections.csv, sha256 ed80f8c1545ad634248465726b6837b59f4138687d5daed8024edb8af13e80e0. Category labels per tested PBT function.
  - pbt-classification/analysis/figures.ipynb, sha256 fd5d9e290967a23d88e5efe1a97d175604f5d0126ae3a4a5e835bb2c57b1705b, with saved outputs. Reference implementation of Fig. 24 and Table 5.
- Zenodo reproduction package: https://doi.org/10.5281/zenodo.16921991 (concept DOI 10.5281/zenodo.16912461), published 2025-08-21, license CC BY 4.0. python-pbt-eval.zip 54,452,980 bytes, md5 e6833778b549946f5f7c8347f07fc4b3 (matches the record), sha256 3c176f3a712f631678537eb9f7fe7f1d84bf9c607bb0dfca72c614b6877519e0; LICENSE.txt md5 2ab724713fdaf49e4523c4503bfd068d. Used for: checking the GitHub copy. The zip's mutation-testing/data folder and figures.ipynb are byte-identical to the GitHub commit above, and its bundled mutmut and Hypothesis sources are identical to the two fork commits below.
- Hypothesis fork used for the sweep: https://github.com/saviravi/hypothesis, commit 67bd0b83fb79dfd3bbf0a7958d8d966deced819c (25 Jun 2025), Hypothesis 6.123.4. License: Mozilla Public License 2.0 (LICENSE.txt). Used for: the meaning of foundidx (first_bug_found_at in internal/conjecture/engine.py, the bbb lines in statistics.py) and the max_examples setting in _settings.py.
- mutmut fork used for mutation testing: https://github.com/saviravi/mutmut, commit 8d48be9f5674fc786960ef43335ed67eef7ac024 (25 Jun 2025). License: BSD 3-clause (LICENSE, copyright 2016 Anders Hovmöller). Used for: how per-test sweep records were parsed from pytest output (get_pytest_output in mutmut/__init__.py).

## Profile sources

- https://cse.ucsd.edu/people/faculty-profiles/michael-coblenz (UCSD CSE faculty profile). Used for: email.
- https://profiles.ucsd.edu/michael.coblenz (UCSD Profiles). Used for: title and email.

## Other candidate papers (selection only)

- Jiang and Coblenz, FSE 2024, DOI 10.1145/3660765; author PDF https://cseweb.ucsd.edu/~mcoblenz/assets/pdf/fse24-autocomplete.pdf (read for the Data Availability statement).
- Aldrich, Levin, Coblenz, Foster, OOPSLA 2025, DOI 10.1145/3763055; Zenodo 16916395 (metadata and file list only). <!-- slopscan-ignore: ai-vocab (surname Foster) -->
- Mugnier, Zhou, Jhala, Coblenz, OOPSLA 2025, DOI 10.1145/3763181 (OpenAlex metadata).
- Huang, Ravi, He, Tian, Lerner, Coblenz, ICSE 2025, DOI 10.1109/ICSE55347.2025.00232, arXiv 2503.12309 (OpenAlex metadata).
- Li and Coblenz, FSE 2026, DOI 10.1145/3797077, arXiv 2602.11435 (OpenAlex metadata).
- Pertseva, Chang, Zaman, Coblenz, ICSE 2024, DOI 10.1145/3597503.3639139; Zenodo 10558321 (metadata and file list only).
- Coblenz, Guo, Voozhian, Foster, VL/HCC 2023, DOI 10.1109/VL-HCC57772.2023.00025 (OpenAlex metadata). <!-- slopscan-ignore: ai-vocab (surname Foster) -->
- Zenodo search API https://zenodo.org/api/records (title queries for artifacts).
