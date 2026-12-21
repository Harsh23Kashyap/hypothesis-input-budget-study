# Paper selection: Michael Coblenz (UCSD)

Checked 2026-12-09. Authorship and affiliations come from each paper's OpenAlex record and, where the PDF was fetched, its author block. Candidates are papers from 2023 on listed at https://cseweb.ucsd.edu/~mcoblenz/publications/. The chosen paper was fixed in advance by the study plan; it is still put through the same gate as the others.

Feasibility gate columns: authorship (Coblenz is an author with a UCSD affiliation), access (full text fetchable by script), artifact (code or data public, license read), data, compute fit (CPU-only Apple laptop, free tools, no Docker, no paid API, under 3 GB in the package), scale (the headline effect can be checked at the paper's own scale here).

Substance scores: scientific value /30, centrality to Coblenz's work /25, headroom for one new result /20, scale invariance /15, application and fit /10.

## 1. An Empirical Evaluation of Property-Based Testing in Python (chosen)

- Venue and year: Proc. ACM Program. Lang. 9 (OOPSLA2), Article 412, October 2025. DOI 10.1145/3764068.
- Authors: Savitha Ravi (UCSD), Michael Coblenz (UCSD). Coblenz is second and last author.
- Open-access URL: https://cseweb.ucsd.edu/~mcoblenz/assets/pdf/OOPSLA_2025_PBT.pdf (32 pages, sha256 83709fdc1abf0a9ce82c4f80dcd45d117d4889bb978b542b6913b9722b482301). The ACM copy https://dl.acm.org/doi/pdf/10.1145/3764068 returns HTTP 403 to scripts. The paper itself is CC BY 4.0.
- Code: https://github.com/ucsd-salad/python-pbt-eval, commit 29ef46af8d3a966118bf33890da9468c31422fa2 (21 Aug 2025). LICENSE.txt read: Creative Commons Attribution 4.0 International. Submodules: github.com/saviravi/mutmut at 8d48be9f (LICENSE read: BSD 3-clause, copyright Anders Hovmöller) and github.com/saviravi/hypothesis at 67bd0b83 (LICENSE.txt read: Mozilla Public License 2.0; Hypothesis 6.123.4).
- Data: Zenodo record 16921991 (concept DOI 10.5281/zenodo.16912461), python-pbt-eval.zip 54,452,980 bytes plus LICENSE.txt, license CC BY 4.0. The GitHub copy holds the same data folders: mutation-testing/data/param_sweep_times_df.csv (37,247 rows), results_w_cov_test.csv.zip, tested_detections.csv (778 rows), mut_stats.csv, raw_data/param_sweep/*.txt (37 projects), raw_data/raw_outputs/*_mutations.txt (40 projects), and pbt-classification/analysis/figures.ipynb with saved outputs.
- Gate: authorship pass; access pass (author's copy); artifact pass (CC BY 4.0 code and data, licensed forks); data pass; compute pass (pandas over a 4 MB CSV and a 5 MB zipped CSV; no mutation rerun needed); scale pass (the released outputs are the paper's full sweep, so the RQ3 numbers can be re-scored exactly). A 2-minute probe with the stdlib csv module on the released sweep CSV, using the notebook's rule (status Killed, foundidx not None, foundidx + 1, minimum over tests per mutation), gave 185 of 337 found at input 1 (54.9%), 257 of 337 within 20 (76.3%), 291 of 337 within 100 (86.4%) and 322 of 337 within 350 (95.5%), against the paper's 55%, 76%, 86% and 96%. This probe is an authored diagnostic, not the frozen baseline.
- Substance: scientific value 26, centrality 24, headroom 17, scale invariance 15, fit 10. Total 92.
- Why it won: it is the paper the study plan fixed in advance, it passes every gate, the released per-test sweep outputs allow exact re-scoring at full scale on a laptop, and the paper itself flags open questions this data can address: one random run per test ("Due to the randomness of property-based testing, it may not always be the case that the n th input will find the bug", Sec. 3.4) and "further work studying how the number of inputs relates to bugs found" (Sec. 8). The released data can test one such question: how much a checker misses when no answer key exists, here how many mutations Hypothesis's default 100 inputs leave unfound, estimated from the first 100 inputs alone.

## 2. An Analysis of the Costs and Benefits of Autocomplete in IDEs

- Venue and year: Proc. ACM Softw. Eng. 1 (FSE), Article 58, July 2024. DOI 10.1145/3660765.
- Authors: Shaokang Jiang (UCSD), Michael Coblenz (UCSD). Coblenz is last author.
- Open-access URL: https://cseweb.ucsd.edu/~mcoblenz/assets/pdf/fse24-autocomplete.pdf (23 pages, fetched).
- Code and data: the paper's Data Availability section says the replication package, study data and analysis scripts are "available in the ACM Digital Library [17]". The ACM DL blocks scripts (HTTP 403), so the package and its license could not be read. No Zenodo copy found by title search.
- Gate: authorship pass; access pass; artifact unverified (license not readable); data unverified; compute pass if obtained (N=32 eye-tracking experiment, statistical re-analysis only); scale pass if obtained.
- Substance: scientific value 20, centrality 20, headroom 12, scale invariance 12, fit 5. Total 69.

## 3. RestPi: Path-Sensitive Type Inference for REST APIs

- Venue and year: Proc. ACM Program. Lang. (OOPSLA2), 2025. DOI 10.1145/3763055.
- Authors: Mark W. Aldrich (Tufts), Kyla H. Levin (UMass Amherst), Michael Coblenz (UCSD), Jeffrey S. Foster (Tufts). Coblenz is third of four. <!-- slopscan-ignore: ai-vocab (surname Foster) -->
- Open-access URL: https://cseweb.ucsd.edu/~mcoblenz/assets/pdf/OOPSLA_2025_REST.pdf (download from the UCSD server repeatedly truncated on 2026-12-09); ACM copy blocked to scripts.
- Code and data: Zenodo 16916395, "Replication Package for RestPi", license metadata CC BY 4.0 (no separate LICENSE file in the record). Files: restpi-artifact.vdi 34,751,905,792 bytes, a .vbox file and README.md.
- Gate: authorship pass; access partial; artifact pass on license; compute fail (a 34.8 GB VirtualBox disk image exceeds the 3 GB package budget and the shared cache cap; Ruby type-inference toolchain inside a VM); scale fail.
- Substance: scientific value 22, centrality 15, headroom 10, scale invariance 5, fit 4. Total 56.

## 4. On the Impact of Formal Verification on Software Development

- Venue and year: Proc. ACM Program. Lang. (OOPSLA2), 2025. DOI 10.1145/3763181.
- Authors: Eric Mugnier (UCSD), Yuanyuan Zhou (UCSD), Ranjit Jhala (UCSD), Michael Coblenz (UCSD). Coblenz is last author.
- Open-access URL: https://cseweb.ucsd.edu/~mcoblenz/assets/pdf/OOPSLA_2025_Dafny.pdf (download truncated on 2026-12-09); ACM copy diamond open access but blocked to scripts.
- Code and data: none found (Zenodo title search returned no record). The study is an interview study of 14 Dafny users analysed with grounded theory.
- Gate: authorship pass; access partial; artifact fail; data fail (interview transcripts not public); compute not applicable; scale fail (no computational result to reproduce).
- Substance: scientific value 18, centrality 18, headroom 6, scale invariance 3, fit 4. Total 49.

## 5. How Scientists Use Jupyter Notebooks: Goals, Quality Attributes, and Opportunities

- Venue and year: ICSE 2025. DOI 10.1109/ICSE55347.2025.00232. arXiv 2503.12309.
- Authors: Ruanqianqian (Lisa) Huang, Savitha Ravi, Mingyi He (listed as Michael He on the publications page), Boyu Tian, Sorin Lerner, Michael Coblenz (all UCSD). Coblenz is last author.
- Open-access URL: https://arxiv.org/abs/2503.12309; https://escholarship.org/uc/item/67z2116k.
- Code and data: the arXiv comment reports artifact badges (Available, Functional, Reusable); the artifact was not located by Zenodo title search in this pass, so no license was read.
- Gate: authorship pass; access pass; artifact unverified; data qualitative (observations of 20 scientists); compute not applicable; scale fail (qualitative coding, no numeric headline to re-score).
- Substance: scientific value 18, centrality 18, headroom 6, scale invariance 3, fit 5. Total 50.

## 6. A Grounded Theory of Debugging in Professional Software Engineering Practice

- Venue and year: Proc. ACM Softw. Eng. (FSE), 2026. DOI 10.1145/3797077. arXiv 2602.11435. ACM SIGSOFT Distinguished Paper Award.
- Authors: Haolin Li (UCSD), Michael Coblenz (UCSD). Coblenz is last author.
- Open-access URL: https://arxiv.org/abs/2602.11435.
- Code and data: none found; 12 participants on 17 debugging tasks, qualitative.
- Gate: authorship pass; access pass; artifact fail; data fail; compute not applicable; scale fail.
- Substance: scientific value 20, centrality 20, headroom 5, scale invariance 2, fit 4. Total 51.

## 7. A Theory of Scientific Programming Efficacy

- Venue and year: ICSE 2024. DOI 10.1145/3597503.3639139.
- Authors: Elizaveta Pertseva (Stanford), Melinda Chang (no affiliation in OpenAlex), Ulia Zaman (UC Irvine), Michael Coblenz (UCSD). Coblenz is last author.
- Open-access URL: https://cseweb.ucsd.edu/~mcoblenz/assets/pdf/Scientific_Computing__ICSE_2024.pdf.
- Code and data: Zenodo 10558321, license metadata CC BY 4.0. Files: README.pdf, "code system.docx", "Interview Questions.pdf", "Demographics Survey (Responses).xlsx". No transcripts or coded segments.
- Gate: authorship pass; access pass; artifact pass on license; data partial (code book and demographics only); compute pass; scale fail (no quantitative result can be recomputed from the code book).
- Substance: scientific value 16, centrality 16, headroom 5, scale invariance 3, fit 4. Total 44.

## 8. A Qualitative Study of REST API Design and Specification Practices

- Venue and year: IEEE VL/HCC 2023. DOI 10.1109/VL-HCC57772.2023.00025.
- Authors: Michael Coblenz (University of California system in OpenAlex; first author), Wentao Guo (University of Maryland), Kamatchi Voozhian (Nokia), Jeffrey S. Foster (Tufts). <!-- slopscan-ignore: ai-vocab (surname Foster) -->
- Open-access URL: https://cseweb.ucsd.edu/~mcoblenz/assets/pdf/vlhcc23.pdf (author copy; OpenAlex marks the IEEE version closed).
- Code and data: none found.
- Gate: authorship pass; access pass via author copy; artifact fail; data fail; scale fail.
- Substance: scientific value 14, centrality 14, headroom 4, scale invariance 2, fit 3. Total 37.

## Decision

Chosen paper: An Empirical Evaluation of Property-Based Testing in Python (Ravi and Coblenz, OOPSLA 2025), candidate 1. It is the only candidate of the 8 that passes all six gate checks, and the only one where a headline number can be re-scored exactly from released outputs on this laptop. The backup named in the plan uses the same paper and artifact (the Table 4 odds ratios from results_w_cov_test.csv), so no second paper is needed.
