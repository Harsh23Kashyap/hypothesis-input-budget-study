"""Check claims.json against the package: every evidence file exists, every JSON pointer resolves,
every display value occurs in its claim text, and CLAIMS.md is the rendering of claims.json.

Usage: python3 validate/check_claims.py [--ids C101,C102]
"""
import argparse
import json
import pathlib
import sys

PKG = pathlib.Path(__file__).resolve().parent.parent


def resolve(doc, pointer):
    for raw in pointer.lstrip("/").split("/"):
        key = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(doc, list):
            doc = doc[int(key)]
        elif isinstance(doc, dict) and key in doc:
            doc = doc[key]
        else:
            raise KeyError(key)
    return doc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", default="")
    a = ap.parse_args()
    only = set(filter(None, a.ids.split(",")))
    claims = json.loads((PKG / "claims.json").read_text())["claims"]
    problems = []
    cache = {}
    for c in claims:
        if only and c["id"] not in only:
            continue
        for ev in c["evidence"]:
            path, _, pointer = ev.partition("#")
            f = PKG / path
            if not f.exists():
                problems.append(f"{c['id']}: missing file {path}")
                continue
            if pointer:
                if path not in cache:
                    cache[path] = json.loads(f.read_text())
                try:
                    resolve(cache[path], pointer)
                except (KeyError, IndexError, ValueError):
                    problems.append(f"{c['id']}: pointer {ev} does not resolve")
        for v in c["display_values"]:
            if v not in c["text"]:
                problems.append(f"{c['id']}: display value {v!r} not in text")
    md = (PKG / "CLAIMS.md").read_text()
    for c in claims:
        block = f"## {c['id']}\n\n{c['text']}\n\n- Label: {c['label']}\n- Evidence: {', '.join(c['evidence'])}\n- Display values: {', '.join(c['display_values'])}\n"
        if block not in md:
            problems.append(f"{c['id']}: CLAIMS.md block differs from claims.json")
    for p in problems:
        print("FAIL", p)
    n = len(only) if only else len(claims)
    print(f"{'PASS' if not problems else 'FAIL'} check_claims: {n} claims, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
