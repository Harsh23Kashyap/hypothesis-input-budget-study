"""pytest plugin for AMENDMENT-6 traced sessions: counts executions of one source line.

Environment: A6_TRACE_PATH (absolute path of the file in the session's private copy), A6_TRACE_LINE (1-based line),
A6_TRACE_OUT (JSON written at session end). Uses sys.monitoring LINE events (Python 3.12) on a tool id Hypothesis does
not use (Hypothesis 6.123 takes id 3 for its explain phase); every other code location is disabled after its first
event. Hits before the first test call are "import" hits (collection imports the project), later hits are "test" hits.
The JSON also records the sha256 of the traced file as it is on disk during the session and the __file__ of every
loaded module whose file is the traced path.
"""
import hashlib
import json
import os
import sys

import pytest

_PATH = os.environ.get("A6_TRACE_PATH")
_LINE = int(os.environ.get("A6_TRACE_LINE") or 0)
_OUT = os.environ.get("A6_TRACE_OUT")
_state = {"phase": "import", "import": 0, "test": 0, "tool": None, "tests_called": 0}
_real = {}


def _is_target(filename):
    if filename not in _real:
        _real[filename] = os.path.realpath(filename) == _PATH
    return _real[filename]


def _on_line(code, line):
    mon = sys.monitoring
    if _is_target(code.co_filename) and line == _LINE:
        _state[_state["phase"]] += 1
        return None
    return mon.DISABLE


if _PATH and _LINE and _OUT:
    _PATH = os.path.realpath(_PATH)
    mon = sys.monitoring
    for tool in (4, 2, 1):
        if mon.get_tool(tool) is None:
            mon.use_tool_id(tool, "a6_trace")
            mon.register_callback(tool, mon.events.LINE, _on_line)
            mon.set_events(tool, mon.events.LINE)
            _state["tool"] = tool
            break


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_call(item):
    _state["phase"] = "test"
    _state["tests_called"] += 1


def pytest_sessionfinish(session, exitstatus):
    if not (_PATH and _LINE and _OUT):
        return
    if _state["tool"] is not None:
        sys.monitoring.set_events(_state["tool"], 0)
    try:
        with open(_PATH, "rb") as f:
            digest = hashlib.sha256(f.read()).hexdigest()
    except OSError:
        digest = None
    loaded = sorted(name for name, mod in list(sys.modules.items())
                    if getattr(mod, "__file__", None) and os.path.realpath(mod.__file__) == _PATH)
    with open(_OUT, "w") as f:
        json.dump({"path": _PATH, "line": _LINE, "tool": _state["tool"], "hits_import": _state["import"],
                   "hits_test": _state["test"], "tests_called": _state["tests_called"], "file_sha256": digest,
                   "modules_from_path": loaded}, f)
