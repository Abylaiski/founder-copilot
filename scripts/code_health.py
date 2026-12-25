#!/usr/bin/env python3
"""Zero-dependency Python AST code-health & tech-debt scanner (stdlib only).

Measures real structural metrics before refactoring:
- File LOC hotspots
- Function length & cyclomatic complexity proxy
- Circular local imports (DFS cycle check)
- Debt markers: TODO, FIXME, HACK, XXX, shortcut:

Usage: code_health.py --root . [--top 10] [--max-fn-lines 60] [--max-complexity 12] [--json]
"""
import argparse
import ast
import json
import os
import re
import sys

SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv", "dist", "build", ".tox"}
MARKER_RE = re.compile(r"(?:#|//)\s*(TODO|FIXME|HACK|XXX|shortcut)(?::|\b)", re.I)
BRANCH_NODES = (
    ast.If, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler,
    ast.With, ast.AsyncWith, ast.IfExp, ast.Comprehension if hasattr(ast, "Comprehension") else ast.comprehension,
)


def calc_complexity(node):
    score = 1
    for child in ast.walk(node):
        if isinstance(child, BRANCH_NODES):
            score += 1
        elif isinstance(child, ast.BoolOp):
            score += max(0, len(child.values) - 1)
    return score


def extract_imports(tree):
    mods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                mods.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.module:
            mods.add(node.module.split(".")[0])
    return mods


def find_cycles(adj):
    cycles = []
    seen_sets = set()
    state = {}  # 0=visiting, 1=done
    stack = []

    def dfs(u):
        state[u] = 0
        stack.append(u)
        for v in sorted(adj.get(u, ())):
            if v not in adj:
                continue
            if state.get(v) == 0:
                idx = stack.index(v)
                cyc = stack[idx:] + [v]
                key = frozenset(stack[idx:])
                if key not in seen_sets:
                    seen_sets.add(key)
                    cycles.append(cyc)
            elif state.get(v) is None:
                dfs(v)
        stack.pop()
        state[u] = 1

    for node in sorted(adj.keys()):
        if state.get(node) is None:
            dfs(node)
    return cycles


def analyze_repo(root, top=10, max_fn_lines=60, max_complexity=12):
    files = []
    hot_fns = []
    markers = []
    module_imports = {}
    parse_errors = []

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for fn in sorted(filenames):
            if not fn.endswith(".py"):
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, root).replace("\\", "/")
            try:
                with open(full, encoding="utf-8", errors="replace") as fh:
                    src = fh.read()
            except OSError:
                continue
            loc = len(src.splitlines())
            files.append({"file": rel, "loc": loc})
            for idx, line in enumerate(src.splitlines(), 1):
                m = MARKER_RE.search(line)
                if m:
                    markers.append({
                        "file": rel,
                        "line": idx,
                        "tag": m.group(1).upper(),
                        "text": line.strip()[:100],
                    })
            try:
                tree = ast.parse(src, filename=rel)
            except SyntaxError as exc:
                parse_errors.append({"file": rel, "error": str(exc)})
                continue
            mod_name = os.path.splitext(fn)[0]
            if mod_name != "__init__":
                module_imports[mod_name] = extract_imports(tree)
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    end = getattr(node, "end_lineno", node.lineno)
                    length = max(1, end - node.lineno + 1)
                    cx = calc_complexity(node)
                    if length >= max_fn_lines or cx >= max_complexity:
                        hot_fns.append({
                            "file": rel,
                            "function": node.name,
                            "line": node.lineno,
                            "length": length,
                            "complexity": cx,
                        })

    files.sort(key=lambda x: (-x["loc"], x["file"]))
    hot_fns.sort(key=lambda x: (-x["complexity"], -x["length"], x["file"], x["line"]))
    local_adj = {
        m: {imp for imp in imps if imp in module_imports and imp != m}
        for m, imps in module_imports.items()
    }
    cycles = find_cycles(local_adj)
    total_loc = sum(f["loc"] for f in files)
    return {
        "root": os.path.abspath(root),
        "summary": {
            "python_files": len(files),
            "total_loc": total_loc,
            "hot_functions": len(hot_fns),
            "debt_markers": len(markers),
            "circular_imports": len(cycles),
            "parse_errors": len(parse_errors),
        },
        "top_files": files[:top],
        "hot_functions": hot_fns[:top],
        "circular_imports": cycles[:top],
        "debt_markers": markers[:top],
        "parse_errors": parse_errors,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="Zero-dependency Python AST code-health analyzer")
    ap.add_argument("--root", default=".")
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--max-fn-lines", type=int, default=60)
    ap.add_argument("--max-complexity", type=int, default=12)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    if not os.path.isdir(args.root):
        print(f"error: directory not found: {args.root}", file=sys.stderr)
        return 2

    res = analyze_repo(
        args.root,
        top=max(1, args.top),
        max_fn_lines=max(1, args.max_fn_lines),
        max_complexity=max(1, args.max_complexity),
    )
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        s = res["summary"]
        print(
            f"code_health: {s['python_files']} py files | {s['total_loc']} LOC | "
            f"hot_fns={s['hot_functions']} markers={s['debt_markers']} cycles={s['circular_imports']}"
        )
        if res["hot_functions"]:
            print("  Top complex/long functions:")
            for fn in res["hot_functions"][:5]:
                print(f"    {fn['file']}:{fn['line']} {fn['function']} (len={fn['length']}, cx={fn['complexity']})")
        if res["circular_imports"]:
            print("  Circular imports:")
            for c in res["circular_imports"][:5]:
                print("    " + " -> ".join(c))
        if res["top_files"]:
            print("  Largest files:")
            for f in res["top_files"][:5]:
                print(f"    {f['file']} ({f['loc']} LOC)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
