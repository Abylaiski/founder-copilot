#!/usr/bin/env python3
"""Zero-dependency static security & secret hygiene scanner (Python 3 stdlib only).

Scans a repository for:
- Hardcoded secrets/API keys/tokens (high-signal regexes + assignment checks)
- Dangerous Python calls (eval, exec, pickle.load, subprocess shell=True, yaml.load)
- Unsafe SQL string construction (f-strings / % / .format with SQL keywords)
- Missing basic .gitignore hygiene (.env, *.pem, *.key)

Exit codes: 0 no high/critical findings, 1 high/critical findings found, 2 invalid path.
Usage: security_audit.py --root . [--json] [--fail-on high|medium|low]
"""
import argparse
import json
import os
import re
import sys

SKIP_DIRS = {
    ".git", "__pycache__", "node_modules", ".venv", "venv", "dist", "build",
    ".mypy_cache", ".pytest_cache", ".tox", "target", ".next",
}
TEXT_EXTS = {
    ".py", ".js", ".ts", ".jsx", ".tsx", ".mjs", ".cjs", ".env", ".cfg",
    ".ini", ".toml", ".yaml", ".yml", ".json", ".sh", ".ps1", ".sql", ".go", ".rs",
}
MAX_FILE_BYTES = 512 * 1024

SECRET_RULES = [
    ("aws_access_key", "critical", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("github_pat", "critical", re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{36,}\b")),
    ("openai_key", "critical", re.compile(r"\bsk-[A-Za-z0-9_-]{32,}\b")),
    ("slack_token", "critical", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{20,}\b")),
    ("private_key_block", "critical", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----")),
    (
        "hardcoded_secret_assignment",
        "high",
        re.compile(
            r"""(?i)\b(?:api_?key|secret_?key|access_?token|auth_?token|password|passwd|db_password)\b\s*[:=]\s*["']([^"'\s]{12,})["']"""
        ),
    ),
]

DANGEROUS_PY_RULES = [
    ("py_eval", "high", re.compile(r"(?<![.\w])eval\s*\(")),
    ("py_exec", "high", re.compile(r"(?<![.\w])exec\s*\(")),
    ("py_shell_true", "high", re.compile(r"\bshell\s*=\s*True\b")),
    ("py_pickle_load", "high", re.compile(r"\bpickle\.(?:load|loads)\s*\(")),
    ("py_yaml_load", "medium", re.compile(r"\byaml\.load\s*\((?![^)]*SafeLoader)")),
    ("py_verify_false", "medium", re.compile(r"\bverify\s*=\s*False\b")),
    (
        "sql_string_interpolation",
        "high",
        re.compile(
            r"""(?i)\b(?:execute|executemany)\s*\(\s*(?:f["'][^"']*(?:SELECT|INSERT|UPDATE|DELETE)|["'][^"']*(?:SELECT|INSERT|UPDATE|DELETE)[^"']*["']\s*(?:%|\.format\s*\(|\+))"""
        ),
    ),
]

PLACEHOLDER_TOKENS = ("example", "placeholder", "your_", "dummy", "changeme", "xxx", "test_", "fake_")
SEVERITY_RANK = {"low": 1, "medium": 2, "high": 3, "critical": 4}


def is_placeholder(val):
    low = val.lower()
    return any(tok in low for tok in PLACEHOLDER_TOKENS) or low.startswith("${") or low.startswith("$")


def should_skip_file(rel_path):
    norm = rel_path.replace("\\", "/").lower()
    if norm.endswith("security_audit.py"):
        return True
    if "/tests/" in f"/{norm}" and re.search(r"test_(?:security_audit|v7_engineering)", norm):
        return True
    return False


def scan_text(rel_path, text):
    findings = []
    is_py = rel_path.lower().endswith(".py")
    lines = text.splitlines()
    for idx, line in enumerate(lines, 1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if "noqa: security" in stripped or "security-audit: ignore" in stripped:
            continue
        for rule_id, severity, pattern in SECRET_RULES:
            m = pattern.search(line)
            if not m:
                continue
            if rule_id == "hardcoded_secret_assignment" and is_placeholder(m.group(1)):
                continue
            findings.append({
                "rule": rule_id,
                "severity": severity,
                "file": rel_path.replace("\\", "/"),
                "line": idx,
                "snippet": stripped[:100],
            })
        if is_py:
            for rule_id, severity, pattern in DANGEROUS_PY_RULES:
                if pattern.search(line):
                    findings.append({
                        "rule": rule_id,
                        "severity": severity,
                        "file": rel_path.replace("\\", "/"),
                        "line": idx,
                        "snippet": stripped[:100],
                    })
    return findings


def check_gitignore(root):
    findings = []
    gi_path = os.path.join(root, ".gitignore")
    if not os.path.isfile(gi_path):
        findings.append({
            "rule": "missing_gitignore",
            "severity": "low",
            "file": ".gitignore",
            "line": 0,
            "snippet": "No .gitignore file found at repo root",
        })
        return findings
    try:
        with open(gi_path, encoding="utf-8", errors="replace") as fh:
            content = fh.read()
    except OSError:
        return findings
    required = [".env", "*.pem", "*.key"]
    for pat in required:
        if pat not in content:
            findings.append({
                "rule": "gitignore_missing_pattern",
                "severity": "low",
                "file": ".gitignore",
                "line": 0,
                "snippet": f"Consider ignoring '{pat}'",
            })
    return findings


def scan_repo(root, include_gitignore=True):
    findings = []
    files_scanned = 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for fn in sorted(filenames):
            ext = os.path.splitext(fn)[1].lower()
            if ext not in TEXT_EXTS and fn not in (".env", ".env.local"):
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, root)
            if should_skip_file(rel):
                continue
            try:
                if os.path.getsize(full) > MAX_FILE_BYTES:
                    continue
                with open(full, encoding="utf-8", errors="replace") as fh:
                    text = fh.read()
            except OSError:
                continue
            files_scanned += 1
            findings.extend(scan_text(rel, text))
    if include_gitignore:
        findings.extend(check_gitignore(root))
    counts = {k: 0 for k in ("critical", "high", "medium", "low")}
    for f in findings:
        counts[f["severity"]] = counts.get(f["severity"], 0) + 1
    findings.sort(key=lambda x: (-SEVERITY_RANK[x["severity"]], x["file"], x["line"]))
    return {
        "root": os.path.abspath(root),
        "files_scanned": files_scanned,
        "counts": counts,
        "findings": findings,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="Zero-dependency static security scanner")
    ap.add_argument("--root", default=".", help="Directory to scan")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    ap.add_argument("--fail-on", choices=("low", "medium", "high", "critical"), default="high")
    ap.add_argument("--skip-gitignore", action="store_true")
    args = ap.parse_args(argv)

    if not os.path.isdir(args.root):
        print(f"error: directory not found: {args.root}", file=sys.stderr)
        return 2

    res = scan_repo(args.root, include_gitignore=not args.skip_gitignore)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        c = res["counts"]
        print(
            f"security_audit: {res['files_scanned']} files | "
            f"critical={c['critical']} high={c['high']} medium={c['medium']} low={c['low']}"
        )
        for f in res["findings"][:40]:
            loc = f"{f['file']}:{f['line']}" if f["line"] else f["file"]
            print(f"  [{f['severity'].upper()}] {f['rule']} @ {loc} | {f['snippet']}")
        if len(res["findings"]) > 40:
            print(f"  ... ({len(res['findings']) - 40} more findings truncated)")

    thresh = SEVERITY_RANK[args.fail_on]
    has_blocking = any(SEVERITY_RANK[f["severity"]] >= thresh for f in res["findings"])
    return 1 if has_blocking else 0


if __name__ == "__main__":
    raise SystemExit(main())
