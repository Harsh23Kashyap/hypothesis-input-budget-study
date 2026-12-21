"""pytest plugin for AMENDMENT-7 reachability sessions: line coverage of the project's source files, split by phase.

Environment: A7_COVER_ROOT (absolute path of the project's source package in the session's private copy, for example
<workdir>/src/hyperlink), A7_COVER_OUT (JSON written at session end). Uses sys.monitoring LINE events (Python 3.12) on
tool id 4, 2 or 1 (Hypothesis 6.123 takes id 3 for its explain phase). Each code location is disabled after its first
event; at the first test call every disabled location is re-enabled once (sys.monitoring.restart_events), so a line
that ran at import is counted again if it also runs during the test. Lines are recorded per file relative to the
package root's parent directory's parent (the tree root), as "import" (before the first test call) and "test" (after).
"""
import json
import os
import sys

import pytest

_ROOT = os.environ.get("A7_COVER_ROOT")
_OUT = os.environ.get("A7_COVER_OUT")
_state = {"phase": "import", "tool": None, "tests_called": 0}
_hits = {"import": {}, "test": {}}
_real = {}


def _rel(filename):
    if filename not in _real:
        real = os.path.realpath(filename)
        _real[filename] = os.path.relpath(real, _TREE) if real.startswith(_ROOT + os.sep) else None
    return _real[filename]


def _on_line(code, line):
    rel = _rel(code.co_filename)
    if rel is not None:
        _hits[_state["phase"]].setdefault(rel, set()).add(line)
    return sys.monitoring.DISABLE


if _ROOT and _OUT:
    _ROOT = os.path.realpath(_ROOT)
    _TREE = os.path.dirname(os.path.dirname(_ROOT))
    mon = sys.monitoring
    for tool in (4, 2, 1):
        if mon.get_tool(tool) is None:
            mon.use_tool_id(tool, "a7_cover")
            mon.register_callback(tool, mon.events.LINE, _on_line)
            mon.set_events(tool, mon.events.LINE)
            _state["tool"] = tool
            break


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_call(item):
    if _state["phase"] == "import" and _state["tool"] is not None:
        sys.monitoring.restart_events()
    _state["phase"] = "test"
    _state["tests_called"] += 1


def pytest_sessionfinish(session, exitstatus):
    if not (_ROOT and _OUT):
        return
    if _state["tool"] is not None:
        sys.monitoring.set_events(_state["tool"], 0)
    with open(_OUT, "w") as f:
        json.dump({"root": _ROOT, "tool": _state["tool"], "tests_called": _state["tests_called"],
                   "import": {k: sorted(v) for k, v in sorted(_hits["import"].items())},
                   "test": {k: sorted(v) for k, v in sorted(_hits["test"].items())}}, f)
