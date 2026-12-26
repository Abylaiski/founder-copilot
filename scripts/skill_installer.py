#!/usr/bin/env python3
"""Safe project-scoped skill installer wrapper around `npx skills` (stdlib only).

Makes the Skill Lifecycle claim real instead of prose-only:
- Searches via `npx --yes skills find <query>` and parses owner/repo@skill + installs
- Installs strictly at project scope (`-p -y`; NEVER `-g`/`--global`)
- Validates package/skill names against shell/flag injection
- Requires explicit `--approve` before installing third-party packages (dry-run otherwise)
- Automatically runs `scripts/security_audit.py` on the installed skill directory
- Optionally logs actions to `.agent/DECISIONS.csv`
- Removes one-off project skills cleanly via `npx --yes skills remove <skill> -y`

Requires Node.js/`npx` and internet access for live registry operations.
Usage:
  skill_installer.py find --q "pricing" [--limit 5] [--json]
  skill_installer.py install --package owner/repo@skill [--project-dir .] [--approve] [--json]
  skill_installer.py remove --skill my-skill [--project-dir .] [--dry-run] [--json]
"""
import argparse
import csv
import datetime
import json
import os
import re
import shutil
import subprocess
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import security_audit

PACKAGE_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:@[A-Za-z0-9_.-]+)?$")
SKILL_NAME_RE = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
RESULT_LINE_RE = re.compile(r"^([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:@[A-Za-z0-9_.-]+)?)\s+([0-9.]+[KMB]?)\s+installs?", re.I)


def strip_ansi(text):
    return re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", text or "")


def validate_package(pkg):
    if not pkg or pkg.startswith("-") or not PACKAGE_RE.fullmatch(pkg):
        raise ValueError(f"Invalid package specifier '{pkg}'. Expected owner/repo or owner/repo@skill.")
    return pkg


def validate_skill_name(name):
    if not name or name.startswith("-") or not SKILL_NAME_RE.fullmatch(name):
        raise ValueError(f"Invalid skill name '{name}'.")
    return name


def check_npx_available():
    return shutil.which("npx") is not None


def parse_find_output(raw_text, limit=10):
    clean = strip_ansi(raw_text)
    lines = [ln.strip() for ln in clean.splitlines() if ln.strip()]
    results = []
    for i, ln in enumerate(lines):
        m = RESULT_LINE_RE.match(ln)
        if not m:
            continue
        url = ""
        if i + 1 < len(lines) and "http" in lines[i + 1]:
            um = re.search(r"(https?://\S+)", lines[i + 1])
            if um:
                url = um.group(1)
        results.append({
            "package": m.group(1),
            "installs": m.group(2),
            "url": url,
        })
        if len(results) >= limit:
            break
    return results


def log_decision(project_dir, action, target, status, note=""):
    agent_dir = os.path.join(project_dir, ".agent")
    os.makedirs(agent_dir, exist_ok=True)
    csv_path = os.path.join(agent_dir, "DECISIONS.csv")
    exists = os.path.isfile(csv_path)
    today = datetime.date.today().isoformat()
    with open(csv_path, "a", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        if not exists:
            w.writerow(["date", "action", "target", "scope", "status", "note"])
        w.writerow([today, action, target, "project", status, note])
    return csv_path


def find_skills(query, limit=5, runner=subprocess.run):
    if not query or not query.strip():
        raise ValueError("Query must be non-empty.")
    if not check_npx_available():
        raise RuntimeError("npx not found on PATH (requires Node.js).")
    cmd = ["npx", "--yes", "skills", "find", query.strip()]
    proc = runner(cmd, capture_output=True, text=True, timeout=60, shell=(os.name == "nt"))
    if proc.returncode != 0:
        raise RuntimeError((proc.stderr or proc.stdout or "skills find failed").strip()[:400])
    return parse_find_output(proc.stdout, limit=limit)


def locate_installed_skill_dir(project_dir, package):
    skill_part = package.split("@", 1)[1] if "@" in package else package.split("/", 1)[1]
    candidates = [
        os.path.join(project_dir, ".agents", "skills", skill_part),
        os.path.join(project_dir, ".agent", "skills", skill_part),
        os.path.join(project_dir, ".claude", "skills", skill_part),
    ]
    for path in candidates:
        if os.path.isdir(path):
            return path
    return None


def install_skill(package, project_dir=".", approve=False, dry_run=False, scan=True, log=True, runner=subprocess.run):
    validate_package(package)
    project_dir = os.path.abspath(project_dir)
    cmd = ["npx", "--yes", "skills", "add", package, "-p", "-y"]

    if dry_run or not approve:
        return {
            "status": "DRY_RUN" if dry_run else "APPROVAL_REQUIRED",
            "package": package,
            "scope": "project",
            "project_dir": project_dir,
            "command": " ".join(cmd),
            "note": "Re-run with --approve to execute project-scoped install and automatic security scan.",
        }

    if not check_npx_available():
        raise RuntimeError("npx not found on PATH (requires Node.js).")

    proc = runner(cmd, cwd=project_dir, capture_output=True, text=True, timeout=120, shell=(os.name == "nt"))
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "skills add failed").strip()[:400]
        if log:
            log_decision(project_dir, "skill_install", package, "FAILED", err[:120])
        raise RuntimeError(err)

    scan_report = None
    skill_dir = locate_installed_skill_dir(project_dir, package)
    if scan and skill_dir:
        rep = security_audit.scan_repo(skill_dir, include_gitignore=False)
        scan_report = {
            "skill_dir": skill_dir,
            "files_scanned": rep["files_scanned"],
            "counts": rep["counts"],
            "findings": rep["findings"][:10],
        }
        status = "INSTALLED_WITH_WARNINGS" if (rep["counts"]["critical"] or rep["counts"]["high"]) else "INSTALLED_CLEAN"
    else:
        status = "INSTALLED_UNSCANNED"

    if log:
        note = f"sec={scan_report['counts']}" if scan_report else "skill_dir_not_located"
        log_decision(project_dir, "skill_install", package, status, note)

    return {
        "status": status,
        "package": package,
        "scope": "project",
        "project_dir": project_dir,
        "command": " ".join(cmd),
        "security_scan": scan_report,
    }


def remove_skill(skill_name, project_dir=".", dry_run=False, log=True, runner=subprocess.run):
    validate_skill_name(skill_name)
    project_dir = os.path.abspath(project_dir)
    cmd = ["npx", "--yes", "skills", "remove", skill_name, "-y"]
    if dry_run:
        return {"status": "DRY_RUN", "skill": skill_name, "scope": "project", "command": " ".join(cmd)}
    if not check_npx_available():
        raise RuntimeError("npx not found on PATH (requires Node.js).")
    proc = runner(cmd, cwd=project_dir, capture_output=True, text=True, timeout=60, shell=(os.name == "nt"))
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "skills remove failed").strip()[:400]
        if log:
            log_decision(project_dir, "skill_remove", skill_name, "FAILED", err[:120])
        raise RuntimeError(err)
    if log:
        log_decision(project_dir, "skill_remove", skill_name, "REMOVED", "")
    return {"status": "REMOVED", "skill": skill_name, "scope": "project", "command": " ".join(cmd)}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Safe project-scoped wrapper for npx skills")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_f = sub.add_parser("find", help="Search skills registry via npx skills find")
    p_f.add_argument("--q", required=True)
    p_f.add_argument("--limit", type=int, default=5)
    p_f.add_argument("--json", action="store_true")

    p_i = sub.add_parser("install", help="Install a skill strictly at project scope (-p -y)")
    p_i.add_argument("--package", required=True, help="owner/repo or owner/repo@skill")
    p_i.add_argument("--project-dir", default=".")
    p_i.add_argument("--approve", action="store_true", help="Explicitly confirm third-party install")
    p_i.add_argument("--dry-run", action="store_true")
    p_i.add_argument("--no-scan", action="store_true")
    p_i.add_argument("--no-log", action="store_true")
    p_i.add_argument("--json", action="store_true")

    p_r = sub.add_parser("remove", help="Remove a project-scoped skill")
    p_r.add_argument("--skill", required=True)
    p_r.add_argument("--project-dir", default=".")
    p_r.add_argument("--dry-run", action="store_true")
    p_r.add_argument("--no-log", action="store_true")
    p_r.add_argument("--json", action="store_true")

    args = ap.parse_args(argv)
    try:
        if args.cmd == "find":
            res = find_skills(args.q, limit=max(1, args.limit))
            if args.json:
                print(json.dumps(res, ensure_ascii=False, indent=2))
            else:
                for item in res:
                    print(f"- {item['package']} ({item['installs']} installs) {item['url']}")
            return 0
        if args.cmd == "install":
            res = install_skill(
                args.package,
                project_dir=args.project_dir,
                approve=args.approve,
                dry_run=args.dry_run,
                scan=not args.no_scan,
                log=not args.no_log,
            )
            if args.json:
                print(json.dumps(res, ensure_ascii=False, indent=2))
            else:
                print(f"[{res['status']}] {res['command']}")
                if res.get("security_scan"):
                    c = res["security_scan"]["counts"]
                    print(f"  security_scan: critical={c['critical']} high={c['high']} medium={c['medium']} low={c['low']}")
            return 0 if res["status"] != "INSTALLED_WITH_WARNINGS" else 1
        if args.cmd == "remove":
            res = remove_skill(
                args.skill,
                project_dir=args.project_dir,
                dry_run=args.dry_run,
                log=not args.no_log,
            )
            if args.json:
                print(json.dumps(res, ensure_ascii=False, indent=2))
            else:
                print(f"[{res['status']}] {res['command']}")
            return 0
    except (ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
