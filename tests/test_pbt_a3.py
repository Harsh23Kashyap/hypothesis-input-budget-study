"""Tests for the AMENDMENT-3 replicate runner (run with environment/a3/.venv, which has the forked mutmut)."""
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(PKG, "src"))
import pbt_a3 as a3  # noqa: E402

SAMPLE = """============================ Hypothesis Statistics =============================
||||||||
test/test_hpack.py::TestDictToIterable::test_ordering_applies_to_encoding
bbbtotalex:3
bbbtotalvalid:2
bbbfirstbug:2
bbboverallruntime:0.25
    - Events:
      * 10.00%, Retried draw
||||||||


||||||||
test/test_huffman.py::TestHuffmanDecoder::test_huffman_decoder_properly_handles_all_bytestrings
bbbtotalex:500
bbbtotalvalid:500
bbbfirstbug:None
bbboverallruntime:0.58
||||||||
"""


def test_parse_stats_reads_both_blocks():
    s = a3.parse_stats(SAMPLE)
    assert s["test/test_hpack.py::TestDictToIterable::test_ordering_applies_to_encoding"] == {
        "totalcalls": 3, "validcount": 2, "foundidx": 2, "time": 0.25}
    assert s["test/test_huffman.py::TestHuffmanDecoder::test_huffman_decoder_properly_handles_all_bytestrings"]["foundidx"] is None


def test_session_seed_fixed_and_distinct():
    assert a3.session_seed("hpack", 46, 1) == a3.session_seed("hpack", 46, 1)
    seeds = {a3.session_seed(p, m, r) for p in a3.PROJECTS for m in (10, 46, 674) for r in range(1, 21)}
    assert len(seeds) == 2 * 3 * 20


def test_found_at_is_min_over_tests_plus_one():
    assert a3.found_at({"a": {"foundidx": 7}, "b": {"foundidx": 2}, "c": None, "d": {"foundidx": None}}) == 3
    assert a3.found_at({"a": {"foundidx": None}, "b": None}) is None


def test_choose_mapping_needs_margin():
    scores = [{"index": 0, "agree": 90, "n": 98, "orders": 1}, {"index": 1, "agree": 86, "n": 98, "orders": 1}]
    c = a3.choose_mapping(scores, margin=5)
    assert c["index"] == 0 and c["lead"] == 4 and c["confirmed"] is False
    scores[1]["agree"] = 80
    assert a3.choose_mapping(scores, margin=5)["confirmed"] is True
    tie = [{"index": 0, "agree": 50, "n": 98, "orders": 1}, {"index": 1, "agree": 50, "n": 98, "orders": 2}]
    assert a3.choose_mapping(tie)["index"] == 0


def test_score_mappings_counts_matching_outcomes():
    mappings = [{"mapping": {1: ("f", 0), 2: ("f", 1)}, "orders": [()]}, {"mapping": {1: ("f", 1), 2: ("f", 2)}, "orders": [()]}]
    outcomes = {("f", 0): {"t"}, ("f", 1): set(), ("f", 2): {"t"}}
    released = {1: {"t"}, 2: set()}
    assert [s["agree"] for s in a3.score_mappings(mappings, outcomes, released)] == [2, 0]


def test_hyperlink_mapping_is_unique_and_hpack_file_mostly_fixed():
    pytest.importorskip("mutmut")
    assert len(a3.project_mappings("hyperlink")) == 1
    hp = a3.project_mappings("hpack")
    assert len(hp) == 26
    files = {}
    for m in hp:
        for i, (f, _) in m["mapping"].items():
            files.setdefault(i, set()).add(f)
    assert sum(len(v) > 1 for v in files.values()) == 1 and len(files) == 98


def test_mutated_source_changes_one_line():
    pytest.importorskip("mutmut")
    tree = a3.PROJECTS["hyperlink"]["tree"]
    rel = "src/hyperlink/_socket.py"
    mid = a3.list_file_mutants(tree, rel)[0]
    old = open(os.path.join(tree, rel)).read()
    new = a3.mutated_source(tree, rel, mid)
    diff = [(x, y) for x, y in zip(old.splitlines(), new.splitlines()) if x != y]
    assert len(diff) == 1 and len(old.splitlines()) == len(new.splitlines())


def test_runner_refuses_existing_run_directory():
    p = subprocess.run([sys.executable, "-B", os.path.join(PKG, "scripts", "run_amendment3.py"), "--run", "run-1"],
                       capture_output=True, text=True)
    assert p.returncode != 0 and "refusing to overwrite" in p.stderr
    assert os.path.exists(os.path.join(PKG, "results", "run-1", "primary.json"))


def test_runner_caps_workers():
    p = subprocess.run([sys.executable, "-B", os.path.join(PKG, "scripts", "run_amendment3.py"), "--run", "run-x", "--workers", "7"],
                       capture_output=True, text=True)
    assert p.returncode != 0 and "at most 6" in p.stderr
    assert not os.path.exists(os.path.join(PKG, "results", "run-x"))
