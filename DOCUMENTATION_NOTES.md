# Corrections to the preserved study documents

The website and current README use the distinctions below. The original claims and saved result files are retained so the study history can be checked.

## First validator: 68 passed, 3 failed

Claim C16 says the first validation failed, followed by “68 of 71 checks”. That parenthetical is ambiguous. The saved [`results/extension-validation.json`](results/extension-validation.json) contains 71 checks: 68 have `ok: true`, 3 have `ok: false`, and the overall `passed` value is false. The three failures concern the cutoff-50 fit, cutoff stress checks and leave-one-test-out checks. The current [validator guide](validate/README.md) states the pass and failure counts explicitly. The original failure remains on record.

## Four suite kills without an indexed IDN find

Claims C91 and C107 attribute all four additional suite-level kills to other tests. That is broader than the retained evidence supports. [Claim C102](CLAIMS.md#c102) gives the more precise account, backed by [`results/run-13/analysis.json`](results/run-13/analysis.json), under `E0`:

- `hyperlink` records 30 suite-level kills and 26 indexed `test_hostnames_idn` finds.
- `hyperlink.killed_without_idn_find` lists ids 109, 146, 508 and 605.
- `indexless_four` records `test_decoded_urls` finds for ids 146, 508 and 605 at inputs 209, 1 and 218.
- For id 109, `other_tests_with_index` is empty. The two ASCII hostname PBT records are missing, so the killing test cannot be identified from the released records.

The supported summary is **three named other-test finds and one unrecorded killing test**. “No indexed IDN find” describes the IDN rows; it does not mean the whole suite has no indexed find. These wording corrections change no recorded count, numerical result or model comparison. The authors’ execution settings and the cause of their late finds remain unresolved.

## Database-off mean in C107

C107 describes the database-off mean but points to `chains.shareddb.mean_kills` in [`results/run-12/analysis.json`](results/run-12/analysis.json). The database-off path is `chains.seeded_nodb.mean_kills`. Its interval is `chains.seeded_nodb.mean_kills_interval`. Both arms record 181 kills across ten chains, so both means are 18.1; the database-off interval is 15.7 to 20.4. The original claim and result files remain unchanged. Use the `seeded_nodb` paths when checking the database-off result.
