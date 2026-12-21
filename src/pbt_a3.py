"""AMENDMENT-3: replicate Hypothesis runs of the released sweep's hpack and hyperlink mutations.

Mutants come from the artifact's forked mutmut (8d48be9f), so a released mutation id is the mutmut cache
primary key: mutants are numbered from 1 in file-traversal order, and within a file in mutmut's own order.
The traversal order of the authors' machine is not released; candidate_mappings() keeps every file order
under which sorting the released ids by (filename, id), as `mutmut results` prints them, gives the printed
order of the released log.
"""
import csv
import hashlib
import itertools
import os
import re
import shutil

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.path.abspath(os.path.join(PKG, "..", ".."))
CACHE = os.path.join(ROOT, "cache", "src")
ARTIFACT = os.path.join(CACHE, "ucsd-salad__python-pbt-eval", "mutation-testing")
SWEEP_CSV = os.path.join(ARTIFACT, "data", "param_sweep_times_df.csv")
RAW_LOG = os.path.join(ARTIFACT, "data", "raw_data", "param_sweep", "{project}.txt")
VENV_PY = os.path.join(PKG, "environment", "a3", ".venv", "bin", "python")
PLUGIN_DIR = os.path.join(PKG, "scripts")
SESSION_TIMEOUT = 600
IDENTITY_MARGIN = 5

PROJECTS = {
    "hpack": {"tree": os.path.join(CACHE, "python-hyper__hpack@02afcab2"), "commit": "02afcab28ca56eb5259904fd414baa89e9f50266",
              "paths_to_mutate": "src/hpack", "tests_dirs": ["test"], "pythonpath": "src"},
    "hyperlink": {"tree": os.path.join(CACHE, "python-hyper__hyperlink@ec7d1726"), "commit": "ec7d17268809f89f044e04d71225d6a6e4df264d",
                  "paths_to_mutate": "src/hyperlink", "tests_dirs": ["src/hyperlink/test"], "pythonpath": "src"},
}

STATS = re.compile(r"\|\|\|\|\|\|\|\|\n([^\|]+?)\nbbbtotalex:([0-9]+)\nbbbtotalvalid:([0-9]+)\nbbbfirstbug:(None|[0-9]+)"
                   r"\nbbboverallruntime:([0-9]+\.[0-9]+)(?=\n(?:\s*-|\|\|\|\|\|\|\|\|))")
SKIP = shutil.ignore_patterns("__pycache__", ".hypothesis", ".pytest_cache", ".mutmut-cache", "*.pyc")


def source_files(tree, paths_to_mutate, tests_dirs):
    """The .py files mutmut would mutate (python_source_files), in sorted order; the real order is searched later."""
    out = []
    for root, dirs, files in os.walk(os.path.join(tree, paths_to_mutate)):
        rel_root = os.path.relpath(root, tree)
        dirs[:] = [d for d in dirs if os.path.join(rel_root, d) not in tests_dirs]
        out += [os.path.join(rel_root, f) for f in files if f.endswith(".py")]
    return sorted(out)


def list_file_mutants(tree, rel):
    from mutmut import Context, list_mutations
    with open(os.path.join(tree, rel)) as f:
        source = f.read()
    return list_mutations(Context(source=source, filename=rel, dict_synonyms=[""]))


def printed_ids(project):
    with open(RAW_LOG.format(project=project)) as f:
        return [int(m.group(1)) for m in (re.match(r"^(\d+) :", line) for line in f) if m]


def candidate_mappings(counts, printed, wanted):
    """Every distinct id -> (file, local index) map for the ids in `wanted`, over file orders that reproduce
    the printed (filename, id) sort of `printed`. Files with no mutants cannot hold an id and are left out."""
    files = [f for f in sorted(counts) if counts[f]]
    found = {}
    for order in itertools.permutations(files):
        blocks, start = [], 1
        for f in order:
            blocks.append((f, start, start + counts[f] - 1))
            start += counts[f]

        def locate(i):
            for f, lo, hi in blocks:
                if lo <= i <= hi:
                    return f, i - lo
            return None

        where = [locate(i) for i in printed]
        if None in where:
            continue
        keyed = [(w[0], i) for w, i in zip(where, printed)]
        if sorted(keyed) != keyed:
            continue
        mapping = tuple((i, locate(i)) for i in sorted(wanted))
        if any(m is None for _, m in mapping):
            continue
        found.setdefault(mapping, []).append(order)
    return [{"mapping": dict(m), "orders": orders} for m, orders in sorted(found.items())]


def mutated_source(tree, rel, mutation_id):
    """Source of `rel` with one mutmut mutation applied; raises if mutmut reports no change."""
    from mutmut import Context, mutate
    with open(os.path.join(tree, rel)) as f:
        source = f.read()
    ctx = Context(source=source, filename=rel, mutation_id=mutation_id, dict_synonyms=[""])
    new, n = mutate(ctx)
    if n != 1 or new == source:
        raise RuntimeError(f"mutation {mutation_id} of {rel} applied {n} times")
    return new


def parse_stats(stdout):
    """Per-test (totalcalls, validcount, foundidx, seconds) from the forked Hypothesis statistics block."""
    out = {}
    for node, total, valid, first, secs in STATS.findall(stdout):
        node = node.strip().splitlines()[-1].strip()
        out[node] = {"totalcalls": int(total), "validcount": int(valid),
                     "foundidx": None if first == "None" else int(first), "time": float(secs)}
    return out


def session_seed(project, mutation, run):
    """Hypothesis seed for one (project, mutation, run) session: fixed, distinct, and independent of the order run."""
    digest = hashlib.sha256(f"amendment-3:{project}:{mutation}:{run}".encode()).hexdigest()
    return int(digest[:12], 16)


def sweep_rows(project, path=SWEEP_CSV):
    with open(path, newline="") as f:
        return [r for r in csv.DictReader(f) if r["filename"] == project]


def sweep_ids(project, path=SWEEP_CSV):
    return sorted({int(r["mutation"]) for r in sweep_rows(project, path)})


def sweep_tests(project, path=SWEEP_CSV):
    return sorted({r["test"] for r in sweep_rows(project, path)})


def sweep_found_tests(project, path=SWEEP_CSV):
    """Released outcome per mutation id: the set of PBTs with a recorded first bug (foundidx not empty)."""
    out = {}
    for r in sweep_rows(project, path):
        out.setdefault(int(r["mutation"]), set())
        if r["foundidx"] not in ("", "None", "nan"):
            out[int(r["mutation"])].add(r["test"])
    return out


def file_counts(project):
    cfg = PROJECTS[project]
    return {f: len(list_file_mutants(cfg["tree"], f)) for f in source_files(cfg["tree"], cfg["paths_to_mutate"], cfg["tests_dirs"])}


def project_mappings(project):
    return candidate_mappings(file_counts(project), printed_ids(project), sweep_ids(project))


def tree_sha256(tree):
    """One digest over every file path and its bytes, sorted, build caches left out."""
    h = hashlib.sha256()
    for root, dirs, files in os.walk(tree):
        dirs[:] = sorted(d for d in dirs if d not in ("__pycache__", ".hypothesis", ".pytest_cache", ".git"))
        for name in sorted(files):
            if name.endswith(".pyc"):
                continue
            full = os.path.join(root, name)
            h.update(os.path.relpath(full, tree).encode() + b"\0")
            with open(full, "rb") as f:
                h.update(hashlib.sha256(f.read()).digest())
    return h.hexdigest()


def make_workdir(project, dest):
    shutil.copytree(PROJECTS[project]["tree"], dest, ignore=SKIP)
    return dest


def session_cmd(nodeids, seed):
    return [VENV_PY, "-B", "-m", "pytest", "-p", "a3_profile", "-p", "no:cacheprovider", "-q", "-o", "addopts=",
            "--hypothesis-show-statistics", f"--hypothesis-seed={seed}", *nodeids]


def session_env(project, workdir):
    return {"PATH": "/usr/bin:/bin", "HOME": workdir, "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8",
            "PYTHONPATH": os.pathsep.join([os.path.join(workdir, PROJECTS[project]["pythonpath"]), PLUGIN_DIR]),
            "PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0", "PYTHONNOUSERSITE": "1"}


def found_at(tests):
    """Inputs to the first find for one session: min over tests of foundidx + 1, or None when no PBT found it."""
    hits = [t["foundidx"] + 1 for t in tests.values() if t and t.get("foundidx") is not None]
    return min(hits) if hits else None


def score_mappings(mappings, outcomes, released):
    """Agreement of each candidate mapping with the released outcome: ids whose candidate mutant gives the same
    set of finding PBTs in its identity session as the sweep recorded. outcomes: {(file, local): set of tests}."""
    scores = []
    for k, m in enumerate(mappings):
        agree = sum(1 for i, loc in m["mapping"].items() if outcomes.get(tuple(loc)) == released.get(i, set()))
        scores.append({"index": k, "agree": agree, "n": len(m["mapping"]), "orders": len(m["orders"])})
    return scores


def choose_mapping(scores, margin=IDENTITY_MARGIN):
    """Highest agreement wins (lowest index on a tie); confirmed only when it beats every other mapping by `margin` ids."""
    best = max(scores, key=lambda s: (s["agree"], -s["index"]))
    others = [s["agree"] for s in scores if s["index"] != best["index"]]
    lead = best["agree"] - max(others) if others else None
    return {"index": best["index"], "agree": best["agree"], "n": best["n"], "lead": lead,
            "confirmed": lead is None or lead >= margin}
