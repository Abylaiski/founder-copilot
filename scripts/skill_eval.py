#!/usr/bin/env python3
"""Closed-Loop Cognitive Integrity Evaluator for Founder Copilot deliverables.

Audits any strategic memo, PRD, market brief, or product plan against AGENTS.md
Section 7 (Cognitive Integrity & Executive Closure Invariants) and outputs a
0-100 deterministic score + actionable findings.

Usage:
  skill_eval.py --doc <deliverable.md> [--min-score 75] [--json]
"""
import argparse
import json
import os
import re
import sys

CHECKS = [
    (
        "epistemic_tags",
        25,
        re.compile(r"\[(?:FACT|ESTIMATE|HYPOTHESIS|ФАКТ|ОЦЕНКА|ГИПОТЕЗА)\b", re.I),
        "Missing inline epistemic tags ([FACT]/[ESTIMATE]/[HYPOTHESIS] or RU equivalents).",
    ),
    (
        "net_economics",
        20,
        re.compile(r"\b(?:net\s+(?:profit|margin|burn)|margin|cac|payback|burn|cost|unit\s+economics|чист\w+\s+прибыл|марж|окупаемост|себестоимост|фот)\b", re.I),
        "No Net Economics / cost / margin / payback check found (risk of Gross-Only illusion).",
    ),
    (
        "risks_and_adversarial",
        20,
        re.compile(r"\b(?:risk|adversarial|red\s*team|abuse|substitute|status[- ]quo|риск|уязвимост|заменител|злоупотреб|конкурент)\b", re.I),
        "Missing risk, substitute benchmark, or adversarial/abuse analysis.",
    ),
    (
        "actionable_closure",
        20,
        re.compile(r"\b(?:next\s+step|monday|action|non[- ]goal|never|stop[- ]loss|kill\s+criteria|что\s+делать|не\s+делаем|следующ\w+\s+шаг|стоп[- ]лосс)\b", re.I),
        "Missing actionable next steps, kill-criteria, or explicit Non-Goals.",
    ),
    (
        "sources_or_assumptions",
        15,
        re.compile(r"\b(?:source|assumption|divergence|conservative|источник|допущен|расхожден|консерватив)\b", re.I),
        "Missing explicit source citations, assumption log, or conservative bound note.",
    ),
]

BLACK_BOX_RICE_RE = re.compile(r"\bRICE\b", re.I)
RICE_VARS_RE = re.compile(r"\b(?:Reach|Impact|Confidence|Effort|Охват|Влияние|Уверенность|Трудоёмкость)\b", re.I)


def evaluate_text(text):
    score = 0
    passed = []
    findings = []
    for name, weight, pattern, msg in CHECKS:
        if pattern.search(text):
            score += weight
            passed.append(name)
        else:
            findings.append({"check": name, "penalty": weight, "issue": msg})

    # Penalty for black-box RICE (mentions RICE without exposing underlying variables)
    if BLACK_BOX_RICE_RE.search(text) and len(set(m.group(0).lower() for m in RICE_VARS_RE.finditer(text))) < 3:
        penalty = 15
        score = max(0, score - penalty)
        findings.append({
            "check": "transparent_scoring",
            "penalty": penalty,
            "issue": "Mentions RICE scoring without exposing underlying variables (Reach/Impact/Confidence/Effort).",
        })

    return {
        "score": score,
        "max_score": 100,
        "passed": passed,
        "findings": findings,
        "grade": "PASS" if score >= 75 else ("WARN" if score >= 50 else "FAIL"),
    }


def main(argv=None):
    p = argparse.ArgumentParser(description="Founder Copilot Cognitive Integrity Evaluator")
    p.add_argument("--doc", required=True, help="Path to markdown deliverable to audit")
    p.add_argument("--min-score", type=int, default=75, help="Minimum passing score (exit 1 if below)")
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)

    if not os.path.isfile(a.doc):
        raise SystemExit(f"Error: file not found: {a.doc}")
    with open(a.doc, encoding="utf-8") as fh:
        text = fh.read()
    res = evaluate_text(text)
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"Cognitive Integrity Score: {res['score']}/100 ({res['grade']})")
        for f in res["findings"]:
            print(f"  [-{f['penalty']}] {f['check']}: {f['issue']}")
    if res["score"] < a.min_score:
        sys.exit(1)


if __name__ == "__main__":
    main()
