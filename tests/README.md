# tests

pytest suite for src/ and the amendment runners: 9 tests for the sealed module, 7 for AMENDMENT-1, 9 for AMENDMENT-2, 12 for AMENDMENT-3 (9 runner, 3 analysis) 6 for AMENDMENT-4, 13 for AMENDMENT-5, 9 for AMENDMENT-6, 4 for AMENDMENT-7, 3 for AMENDMENT-8 (tests/test_amendment8.py, sealed with it; synthetic inputs only), 5 for AMENDMENT-10 (tests/test_amendment10.py, sealed with it) and 2 for AMENDMENT-11 (tests/test_amendment11.py, the binomial helpers and the corrected label inputs, sealed with it), 79 in total. Last result (12 Dec, round 7 handoff stage): 77 passed, 2 skipped (the two AMENDMENT-3 runner tests that need mutmut skip outside environment/a3/.venv).

```
environment/.venv/bin/python -B -m pytest -q -p no:cacheprovider tests
```

One AMENDMENT-2 test (the run-3 point estimate on the real sweep) reads the released sweep and is skipped when it is not at `../../cache/src/ucsd-salad__python-pbt-eval`. About 15 s.
