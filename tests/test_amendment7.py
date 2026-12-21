"""Unit tests for the AMENDMENT-7 helpers (static call graph, changed line, host name parse, seeds, tallies)."""
import importlib.util
import os
import sys
import textwrap

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(PKG, "scripts", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


st = _load("a7_static")


def _tree(tmp_path):
    pkg = tmp_path / "src" / "demo"
    (pkg / "test").mkdir(parents=True)
    (pkg / "__init__.py").write_text("")
    (pkg / "core.py").write_text(textwrap.dedent('''\
        LIMIT = 3
        UNUSED = 5
        import sys
        if sys.platform == "win32":
            class Win:
                _fields_ = [1]

        def used(x, k=2):
            return helper(x) + LIMIT

        def helper(x):
            return x

        def orphan(x):
            return x * 2

        class Box:
            def method(self):
                return 1
        '''))
    (pkg / "test" / "test_core.py").write_text(textwrap.dedent('''\
        from ..core import used, Box

        class TestCore:
            def test_used(self):
                assert used(1) == 4

            def test_box(self):
                assert Box().method() == 1
        '''))
    return str(tmp_path)


def test_static_classifies_body_header_module(tmp_path):
    root = _tree(tmp_path)
    muts = [{"mutation": 1, "file": "src/demo/core.py", "line": 9},    # body of used
            {"mutation": 2, "file": "src/demo/core.py", "line": 15},   # body of orphan
            {"mutation": 3, "file": "src/demo/core.py", "line": 8},    # header of used (default)
            {"mutation": 4, "file": "src/demo/core.py", "line": 1},    # LIMIT, read by used
            {"mutation": 5, "file": "src/demo/core.py", "line": 2},    # UNUSED
            {"mutation": 6, "file": "src/demo/core.py", "line": 6},    # Win._fields_
            {"mutation": 7, "file": "src/demo/core.py", "line": 19}]   # Box.method, not called by test_used
    rows, summary = st.classify(root, "src/demo", "src/demo/test/test_core.py::TestCore::test_used", muts)
    got = {r["mutation"]: (r["context"], r["static_reachable"]) for r in rows}
    assert got[1] == ("body", True)
    assert got[2] == ("body", False)
    assert got[3] == ("header", True)
    assert got[4] == ("module", True)
    assert got[5] == ("module", False)
    assert got[6] == ("module", False)
    assert got[7] == ("body", False)
    rows2, _ = st.classify(root, "src/demo", "src/demo/test/test_core.py::TestCore::test_box", muts[-1:])
    assert rows2[0]["static_reachable"] is True


def _runner():
    sys.path.insert(0, os.path.join(PKG, "src"))
    return _load("run_amendment7")


def test_changed_line_and_hostname_parse():
    r7 = _runner()
    assert r7.changed_line("a\nb\nc\n", "a\nB\nc\n") == 2
    out = "x\nE           AssertionError: Invalid IDN host name: 'ab\\u00e9.c'\nE   Falsifying\n"
    assert r7.falsifying_hostname(out) == "abé.c"
    assert r7.falsifying_hostname("no failure") is None


def test_seeds_are_fixed_and_distinct():
    r7 = _runner()
    assert r7.paired_seed(1683, 1) == r7.paired_seed(1683, 1)
    assert len({r7.paired_seed(m, j) for m in (1683, 2052) for j in range(1, 21)}) == 40
    assert r7.reach_seed("hpack", r7.ORDERING, 1) != r7.reach_seed("hyperlink", r7.IDN, 1)
    assert r7.REPRO_RERUNS == 3 and r7.CONTROL_LINE == 247


def test_tally_counts_agreement():
    an7 = _load("analyze_amendment7")
    per = [{"group": "g", "mutation": 1, "dynamic": "never", "static": {"static_reachable": False}},
           {"group": "g", "mutation": 2, "dynamic": "import", "static": {"static_reachable": True}},
           {"group": "g", "mutation": 3, "dynamic": "test", "static": {"static_reachable": True}}]
    t = an7.tally(per, "g")
    assert t["cannot_run_in_test_both"] == 1
    assert t["never_dynamic_but_static_reachable"] == [2]
    assert t["runs_in_test"] == [3]
    assert t["dynamic"] == {"test": 1, "import": 1, "never": 1}
