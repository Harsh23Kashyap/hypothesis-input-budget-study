# Source distribution status

This candidate includes all 19,088 result files, including 18,916 path-redacted historical receipts. See RECEIPT_COPY_NOTES.md and RECEIPT_COPY_PROVENANCE.json. Original execution seals are preserved; they do not authenticate transformed distribution files. RESULT_COPY_PROVENANCE.json records exact original/release pairs for 55 path-redacted result summaries and two environment files. The website projection accepts only the documented expected original hash paired with the exact current copy hash, or an unchanged original file. Missing files fail. It does not change historical validation pass/fail outcomes.

ENVIRONMENT_RELEASE_NOTES.md explains the portable setup adapter. To build/check the website, set PBT_SOURCE_CACHE to an absolute existing directory containing ucsd-salad__python-pbt-eval and saviravi__mutmut at the study's pinned revisions. PBT_SWEEP_CSV optionally names the exact released sweep file. Original recorded input hashes are still required; the projection checker also verifies the sweep SHA-256 explicitly. These settings locate existing inputs; they do not download or execute research.

Local candidate npm ci/build/data projection passed. All21 runtime files match the previously tested working website. This is not a new research run, full semantic source review, complete manual accessibility review or published deployment.
