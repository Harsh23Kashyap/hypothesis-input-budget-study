"""pytest plugin for every AMENDMENT-3 session: 500 inputs, no example database, no deadline.

filter_too_much and too_slow are suppressed: the released sweep ran hyperlink's three ASCII hostname tests to
5,000 calls with about 100 valid inputs, which the pinned fork's default health check stops at the start.
"""
from hypothesis import HealthCheck, settings

settings.register_profile("amendment3", max_examples=500, database=None, deadline=None,
                          suppress_health_check=[HealthCheck.filter_too_much, HealthCheck.too_slow])
settings.load_profile("amendment3")
