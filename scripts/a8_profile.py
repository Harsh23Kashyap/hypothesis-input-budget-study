"""pytest plugin for AMENDMENT-8 sessions, chosen by the A8_ARM environment variable.

default: 500 inputs and the example database off; deadline and health checks are the pinned fork's defaults
(deadline 200 ms, every health check on). shareddb: the AMENDMENT-3 settings (deadline None, filter_too_much and
too_slow suppressed) with a directory example database at A8_DB, shared by every session of one chain, and the
fork's default phases (explicit, generate), under which a stored example is never replayed. shareddb_reuse: the
same plus Phase.reuse, which a persistent database needs to replay anything.

The pinned fork turns the example database off whenever --hypothesis-seed is given (core.py: database_key is
None when global_force_seed is set), so shareddb sessions are seeded through A8_SEED instead: the plugin seeds
Hypothesis's own global Random, from which the test draws its 128-bit seed.
"""
import os
import random

import hypothesis.core
from hypothesis import HealthCheck, Phase, settings
from hypothesis.database import DirectoryBasedExampleDatabase
from hypothesis.internal.entropy import register_random

ARM = os.environ["A8_ARM"]
if ARM == "default":
    settings.register_profile("amendment8", max_examples=500, database=None)
elif ARM in ("shareddb", "shareddb_reuse"):
    extra = {"phases": (Phase.explicit, Phase.reuse, Phase.generate)} if ARM == "shareddb_reuse" else {}
    settings.register_profile("amendment8", max_examples=500, database=DirectoryBasedExampleDatabase(os.environ["A8_DB"]),
                              deadline=None, suppress_health_check=[HealthCheck.filter_too_much, HealthCheck.too_slow],
                              **extra)
    hypothesis.core._hypothesis_global_random = random.Random(int(os.environ["A8_SEED"]))
    register_random(hypothesis.core._hypothesis_global_random)
else:
    raise RuntimeError(f"unknown A8_ARM {ARM!r}")
settings.load_profile("amendment8")
