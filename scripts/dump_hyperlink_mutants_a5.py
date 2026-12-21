"""Locations of hyperlink's 75 released mutation ids: file, changed line and enclosing function.

Usage: environment/a3/.venv/bin/python -B scripts/dump_hyperlink_mutants_a5.py --out results/amendment-5-mutant-locations.json
Uses the single hyperlink id mapping of AMENDMENT-3 (src/pbt_a3.py) and the artifact's mutmut fork. Writes no session.
"""
import argparse
import ast
import difflib
import json
import os
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, os.path.join(PKG, "..", "..", "toolkit"))
import pbt_a3 as a3  # noqa: E402
from prt import integrity  # noqa: E402


def enclosing(source, line):
    """Innermost def or class name chain that contains `line`, or '<module>'."""
    best = []

    def walk(node, chain):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if child.lineno <= line <= child.end_lineno:
                    best[:] = chain + [child.name]
                    walk(child, chain + [child.name])
            else:
                walk(child, chain)
    walk(ast.parse(source), [])
    return ".".join(best) or "<module>"


def changed_line(old, new):
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, old.splitlines(), new.splitlines(), autojunk=False).get_opcodes():
        if tag != "equal":
            return i1 + 1, "\n".join(old.splitlines()[i1:i2])[:200], "\n".join(new.splitlines()[j1:j2])[:200]
    return None, None, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    project = "hyperlink"
    tree = a3.PROJECTS[project]["tree"]
    mappings = a3.project_mappings(project)
    if len(mappings) != 1:
        sys.exit(f"expected one hyperlink mapping, found {len(mappings)}")
    mapping = mappings[0]["mapping"]
    mutants = {}
    rows = []
    for mid in sorted(mapping):
        rel, local = mapping[mid]
        if rel not in mutants:
            mutants[rel] = a3.list_file_mutants(tree, rel)
        with open(os.path.join(tree, rel)) as f:
            old = f.read()
        new = a3.mutated_source(tree, rel, mutants[rel][local])
        line, before, after = changed_line(old, new)
        rows.append({"mutation": mid, "file": rel, "local": local, "line": line, "function": enclosing(old, line),
                     "before": before, "after": after})
    out = {"label": "authored diagnostic: mutant locations from the AMENDMENT-3 hyperlink mapping",
           "tree": {"commit": a3.PROJECTS[project]["commit"], "sha256": a3.tree_sha256(tree)},
           "n": len(rows), "mutants": rows}
    with integrity.open_new(os.path.join(PKG, args.out)) as f:
        json.dump(out, f, indent=1)
    print(json.dumps({"n": len(rows), "files": sorted({r["file"] for r in rows})}))


if __name__ == "__main__":
    main()
