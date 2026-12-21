"""AMENDMENT-7 static reachability: a name-based call graph from one PBT over its project's source files.

Over-approximation on purpose: a referenced name (a Name load or an attribute name) reaches every function, method and
class with that name in the project or the test file; a reached class reaches all its methods and its base names. The
roots are every name referenced by the test function (decorators included), by the non-function statements of its
class and by the module-level statements of the test file. Standard library only; reads the unmutated tree.

A mutated line is classified by where it sits:
  body    inside a function body: reachable when that function is reached;
  header  on a def's decorator or signature lines (defaults): reachable when that function is reached;
  module  in a module-level or class-level statement: reachable when a name that statement binds is referenced by a
          reached function or by any module-level or class-level statement of the project (the second clause is
          conservative: module-level code can pass a value on at import).
A line the graph does not reach cannot run during the test through any call path the graph can see. Calls through
names the graph cannot see (getattr with a computed string, exec) are not modelled; the dynamic coverage phase is the
separate check.
"""
import ast
import os


def _refs(node):
    out = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
            out.add(n.id)
        elif isinstance(n, ast.Attribute):
            out.add(n.attr)
    return out


def _bound(stmt):
    out = set()
    for n in ast.walk(stmt):
        if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)):
            out.add(n.id)
        elif isinstance(n, ast.Attribute) and isinstance(n.ctx, ast.Store):
            out.add(n.attr)
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.add(n.name)
        elif isinstance(n, ast.alias):
            out.add((n.asname or n.name).split(".")[0])
    return out


class Index:
    """Functions and classes of a set of files, with the names each references."""

    def __init__(self, files):
        self.funcs = []
        self.classes = []
        self.module_refs = set()
        self.trees = {}
        for rel, path in files:
            with open(path, encoding="utf-8") as f:
                tree = ast.parse(f.read(), filename=rel)
            self.trees[rel] = tree
            self._walk(rel, tree, [], top=True)

    def _walk(self, rel, node, stack, top=False):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                first = min([d.lineno for d in child.decorator_list] + [child.lineno])
                self.funcs.append({"file": rel, "name": child.name, "qualname": ".".join(stack + [child.name]),
                                   "first": first, "body": child.body[0].lineno, "end": child.end_lineno,
                                   "refs": _refs(child), "cls": stack[-1] if stack and stack[-1] in
                                   {c["name"] for c in self.classes if c["file"] == rel} else None})
                self._walk(rel, child, stack + [child.name])
            elif isinstance(child, ast.ClassDef):
                self.classes.append({"file": rel, "name": child.name, "qualname": ".".join(stack + [child.name]),
                                     "bases": set().union(*[_refs(b) for b in child.bases]) if child.bases else set(),
                                     "stmt_refs": set().union(*[_refs(s) for s in child.body if not isinstance(
                                         s, (ast.FunctionDef, ast.AsyncFunctionDef))] or [set()])})
                self.module_refs |= self.classes[-1]["stmt_refs"] | self.classes[-1]["bases"]
                self._walk(rel, child, stack + [child.name])
            elif top and isinstance(child, ast.stmt):
                self.module_refs |= _refs(child)
                self._walk(rel, child, stack)
            elif isinstance(child, ast.stmt):
                self._walk(rel, child, stack)


def reachable(index, roots):
    """Fixed point of the name graph. Returns (reached function keys, reached class keys, every name seen)."""
    seen, todo = set(), list(roots)
    rf, rc = set(), set()
    while todo:
        name = todo.pop()
        if name in seen:
            continue
        seen.add(name)
        for i, fn in enumerate(index.funcs):
            if fn["name"] == name and i not in rf:
                rf.add(i)
                todo.extend(fn["refs"] - seen)
        for i, c in enumerate(index.classes):
            if c["name"] == name and i not in rc:
                rc.add(i)
                todo.extend((c["bases"] | c["stmt_refs"]) - seen)
                for j, fn in enumerate(index.funcs):
                    if fn["file"] == c["file"] and fn["qualname"].startswith(c["qualname"] + ".") and fn["cls"] == c["name"]:
                        todo.append(fn["name"])
    return rf, rc, seen


def test_roots(test_tree, cls_name, fn_name):
    roots = set()
    for stmt in test_tree.body:
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if isinstance(stmt, ast.ClassDef):
            roots |= set().union(*[_refs(b) for b in stmt.bases]) if stmt.bases else set()
            if stmt.name != cls_name:
                continue
            for s in stmt.body:
                if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    if s.name == fn_name:
                        roots |= _refs(s)
                else:
                    roots |= _refs(s)
            continue
        roots |= _refs(stmt)
    return roots


def _find_class(tree, name):
    for n in ast.walk(tree):
        if isinstance(n, ast.ClassDef) and n.name == name:
            return n
    return None


def classify(tree_root, src_pkg, nodeid, mutants):
    """mutants: list of {"mutation", "file", "line"}. Returns per-mutant static rows and the reached set summary."""
    test_file, *parts = nodeid.split("::")
    cls_name, fn_name = (parts[0], parts[-1]) if len(parts) > 1 else (None, parts[0])
    files = []
    for root, dirs, names in os.walk(os.path.join(tree_root, src_pkg)):
        dirs[:] = sorted(d for d in dirs if d not in ("test", "tests", "__pycache__"))
        files += [(os.path.relpath(os.path.join(root, n), tree_root), os.path.join(root, n)) for n in sorted(names) if n.endswith(".py")]
    files.append((test_file, os.path.join(tree_root, test_file)))
    index = Index(sorted(set(files)))
    test_tree = index.trees[test_file]
    if cls_name and _find_class(test_tree, cls_name) is None:
        raise RuntimeError(f"class {cls_name} not in {test_file}")
    roots = test_roots(test_tree, cls_name, fn_name)
    rf, rc, seen = reachable(index, roots)
    reached_refs = set().union(*[index.funcs[i]["refs"] for i in rf]) if rf else set()
    rows = []
    for m in mutants:
        rel, line = m["file"], m["line"]
        enclosing = [fn for fn in index.funcs if fn["file"] == rel and fn["first"] <= line <= fn["end"]]
        row = {"mutation": m["mutation"], "file": rel, "line": line}
        if enclosing:
            fn = max(enclosing, key=lambda f: f["first"])
            i = index.funcs.index(fn)
            row.update({"context": "body" if line >= fn["body"] else "header", "function": fn["qualname"],
                        "static_reachable": i in rf})
        else:
            tree = index.trees.get(rel)
            stmt = _top_stmt(tree, line) if tree else None
            names = sorted(_bound(stmt)) if stmt is not None else []
            via_fn = sorted(set(names) & reached_refs)
            via_mod = sorted(set(names) & index.module_refs - set(via_fn))
            row.update({"context": "module", "function": None, "bound_names": names, "referenced_by_reached_functions": via_fn,
                        "referenced_at_module_level": via_mod,
                        "static_reachable": bool(via_fn or via_mod) if names else True,
                        "note": None if names else "statement binds no name; counted reachable"})
        rows.append(row)
    summary = {"files": [f for f, _ in sorted(set(files))], "roots": sorted(roots), "functions": len(index.funcs),
               "functions_reached": len(rf), "classes_reached": sorted(index.classes[i]["qualname"] for i in rc)}
    return rows, summary


def _top_stmt(tree, line):
    """Innermost module-level or class-level statement (outside any def) that spans `line`."""
    best = None
    body = list(tree.body)
    while body:
        nxt = []
        for s in body:
            if s.lineno <= line <= (s.end_lineno or s.lineno):
                if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    return best
                best = s
                for c in ast.iter_child_nodes(s):
                    if isinstance(c, ast.stmt):
                        nxt.append(c)
                    elif isinstance(c, ast.ExceptHandler):
                        nxt.extend(c.body)
        body = nxt
    return best
