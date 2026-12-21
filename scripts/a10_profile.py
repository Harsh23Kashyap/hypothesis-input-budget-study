"""pytest plugin for AMENDMENT-10 sessions, chosen by the A10_ARM environment variable.

default: 500 inputs and the example database off; deadline and health checks are the pinned fork's defaults
(deadline 200 ms, every health check on), as AMENDMENT-8's default arm.
override: the study's AMENDMENT-3 settings (500 inputs, database off, deadline None, filter_too_much and too_slow
suppressed), as scripts/a3_profile.py.
"""
import os

from hypothesis import HealthCheck, settings

ARM = os.environ["A10_ARM"]
if ARM == "default":
    settings.register_profile("amendment10", max_examples=500, database=None)
elif ARM == "override":
    settings.register_profile("amendment10", max_examples=500, database=None, deadline=None,
                              suppress_health_check=[HealthCheck.filter_too_much, HealthCheck.too_slow])
else:
    raise RuntimeError(f"unknown A10_ARM {ARM!r}")
settings.load_profile("amendment10")
