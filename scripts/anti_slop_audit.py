#!/usr/bin/env python3
"""Deterministic Anti-Slop Auditor for Text (RU/EN) and UI/Frontend Artifacts.

Measures concrete linguistic & visual markers of unedited LLM output ("AI slop"):
- Text mode (.md, .txt, .rst):
  1. RU & EN AI-cliche / puffery / vague-attribution density
  2. Sentence-length Burstiness (CV = std / mean; monotonous rhythm if CV < 0.30)
  3. Symmetrical bold-bullet list overload (`- **Header:** text`)
- UI mode (.html, .css, .jsx, .tsx, .vue, .svelte):
  1. Typography monoculture (Inter/Geist without display/serif/mono pairing)
  2. Purple/indigo decorative gradient crutch
  3. Uniform card syndrome (repeated identical rounded+shadow card shells)
  4. Happy-path trap (missing empty/loading/error state handling)

Outputs a 0-100 Slop Score (lower is better; 0 = clean). Exits 1 if score > --max-slop.

Usage:
  anti_slop_audit.py --file <path> [--mode auto|text|ui] [--max-slop 20] [--json]
"""
import argparse
import json
import math
import os
import re
import sys

UI_EXTS = {".html", ".htm", ".css", ".scss", ".jsx", ".tsx", ".vue", ".svelte"}

TEXT_CLICHES = [
    # English AI tells (WP:AISIGNS & stylometry)
    (re.compile(r"\bdelve\w*\b", re.I), "EN cliche: 'delve'"),
    (re.compile(r"\bit is important to note\b", re.I), "EN filler: 'it is important to note'"),
    (re.compile(r"\bin conclusion\b", re.I), "EN formulaic closer: 'in conclusion'"),
    (re.compile(r"\btestament to\b", re.I), "EN puffery: 'testament to'"),
    (re.compile(r"\bpivotal moment\b", re.I), "EN puffery: 'pivotal moment'"),
    (re.compile(r"\bparadigm shift\b", re.I), "EN puffery: 'paradigm shift'"),
    (re.compile(r"\bevolving landscape\b", re.I), "EN cliche: 'evolving landscape'"),
    (re.compile(r"\bnot just [^.!?\n]{2,40},?\s+but\b", re.I), "EN AI contrast: 'not just X, but Y'"),
    (re.compile(r"\bunlock the (?:full )?potential\b", re.I), "EN marketing slop: 'unlock potential'"),
    (re.compile(r"\bseamlessly\b", re.I), "EN buzzword: 'seamlessly'"),
    (re.compile(r"\bgame[- ]changer\b", re.I), "EN buzzword: 'game-changer'"),
    (re.compile(r"\b(?:experts say|critics argue|some experts believe)\b", re.I), "EN vague attribution"),
    # Russian AI tells
    (re.compile(r"\b(?:важно отметить|стоит отметить)\b", re.I), "RU filler: 'важно/стоит отметить'"),
    (re.compile(r"\bв заключение\b", re.I), "RU formulaic closer: 'в заключение'"),
    (re.compile(r"\bне просто [^.!?\n]{2,45},?\s+а\b", re.I), "RU AI contrast: 'не просто X, а Y'"),
    (re.compile(r"\bв современном мире\b", re.I), "RU cliche opener: 'в современном мире'"),
    (re.compile(r"\bдинамично развивающ\w+\b", re.I), "RU puffery: 'динамично развивающийся'"),
    (re.compile(r"\bраскрыть (?:весь )?потенциал\b", re.I), "RU marketing slop: 'раскрыть потенциал'"),
    (re.compile(r"\bбесшовн\w+\b", re.I), "RU calque buzzword: 'бесшовный'"),
    (re.compile(r"\b(?:эксперты считают|некоторые аналитики утверждают)\b", re.I), "RU vague attribution"),
    (re.compile(r"\bключевой поворотный момент\b", re.I), "RU puffery: 'ключевой поворотный момент'"),
]

BOLD_BULLET_RE = re.compile(r"^\s*[-*]\s+\*\*[^*]{2,80}(?:[:—-]\*\*|\*\*\s*[:—-])")
ANY_BULLET_RE = re.compile(r"^\s*[-*]\s+\S")


def strip_non_prose(md):
    text = re.sub(r"```.*?```", "", md, flags=re.S)
    lines = []
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or s.startswith("|") or s.startswith(">"):
            continue
        lines.append(s)
    return " ".join(lines)


def sentence_burstiness(md):
    prose = strip_non_prose(md)
    sentences = [s.strip() for s in re.split(r"[.!?]+", prose) if s.strip()]
    lengths = [len(re.findall(r"[A-Za-zА-Яа-яЁё0-9]+", s)) for s in sentences]
    lengths = [n for n in lengths if n >= 3]
    if len(lengths) < 5:
        return None, len(lengths)
    mean = sum(lengths) / len(lengths)
    var = sum((x - mean) ** 2 for x in lengths) / len(lengths)
    cv = math.sqrt(var) / mean if mean > 0 else 0.0
    return round(cv, 3), len(lengths)


def audit_text(text):
    score = 0
    findings = []

    # 1. Cliche / puffery / vague attribution scan
    for pattern, label in TEXT_CLICHES:
        matches = pattern.findall(text)
        if matches:
            pts = min(18, 6 * len(matches))
            score += pts
            findings.append({"rule": "cliche", "points": pts, "detail": f"{label} (x{len(matches)})"})

    # 2. Burstiness (sentence length variation)
    cv, n_sent = sentence_burstiness(text)
    if cv is not None and cv < 0.30:
        pts = 15
        score += pts
        findings.append({
            "rule": "low_burstiness",
            "points": pts,
            "detail": f"Monotonous sentence rhythm (CV={cv} < 0.30 across {n_sent} sentences).",
        })

    # 3. Symmetrical bold-bullet overload
    total_bullets = 0
    bold_bullets = 0
    for line in text.splitlines():
        if ANY_BULLET_RE.match(line):
            total_bullets += 1
            if BOLD_BULLET_RE.match(line):
                bold_bullets += 1
    if total_bullets >= 6 and (bold_bullets / total_bullets) >= 0.80:
        pts = 12
        score += pts
        findings.append({
            "rule": "bold_bullet_symmetry",
            "points": pts,
            "detail": f"{bold_bullets}/{total_bullets} bullets follow rigid '- **Header:** text' template.",
        })

    score = min(100, score)
    grade = "CLEAN" if score <= 15 else ("WARN" if score <= 35 else "SLOP")
    return {
        "mode": "text",
        "slop_score": score,
        "grade": grade,
        "burstiness_cv": cv,
        "findings": findings,
    }


def audit_ui(text):
    score = 0
    findings = []

    # 1. Typography monoculture (Inter/Geist without contrasting font pairing)
    uses_default_sans = bool(re.search(r"\b(?:Inter|Geist)\b", text))
    has_pairing = bool(re.search(
        r"(?:\b(?:Playfair|Fraunces|Instrument\s+Serif|Newsreader|Space\s+Grotesk|Syne|JetBrains\s+Mono|IBM\s+Plex|Clash\s+Display|Cabinet\s+Grotesk|Merriweather|Source\s+Serif|Mono)\b|(?<!sans-)\bserif\b)",
        text, re.I
    ))
    if uses_default_sans and not has_pairing:
        score += 18
        findings.append({
            "rule": "font_monoculture",
            "points": 18,
            "detail": "Default Inter/Geist monoculture detected without a contrasting display, serif, or mono pairing.",
        })

    # 2. Purple / indigo decorative gradient crutch
    purple_hits = re.findall(
        r"(?:from-purple|to-indigo|from-indigo|via-purple|#6366f1|#8b5cf6|#a855f7|rgba\(\s*139\s*,\s*92\s*,\s*246)",
        text, re.I
    )
    if purple_hits:
        pts = min(25, 12 + 4 * len(purple_hits))
        score += pts
        findings.append({
            "rule": "purple_gradient_slop",
            "points": pts,
            "detail": f"AI-default purple/indigo gradient or glow tokens found ({len(purple_hits)} hits).",
        })

    # 3. Uniform card syndrome
    card_shells = re.findall(r"rounded-(?:lg|xl|2xl)[^\"'\n]{0,60}shadow", text, re.I)
    if len(card_shells) >= 4:
        score += 15
        findings.append({
            "rule": "uniform_card_syndrome",
            "points": 15,
            "detail": f"{len(card_shells)} repeated rounded+shadow card shells; break grid symmetry and rely on whitespace.",
        })

    # 4. Happy-path trap (no loading/empty/error state in substantial UI file)
    line_count = len(text.splitlines())
    if line_count >= 40:
        has_states = bool(re.search(r"\b(?:isLoading|loading|empty|no\s+data|error|fallback|disabled|skeleton)\b", text, re.I))
        if not has_states:
            score += 15
            findings.append({
                "rule": "happy_path_only",
                "points": 15,
                "detail": "No loading, empty, error, or disabled state markers found in UI file.",
            })

    # 5. Animation without reduced-motion guard
    if re.search(r"(?:@keyframes|animate-(?:pulse|bounce|spin|ping))", text, re.I) and "prefers-reduced-motion" not in text and "motion-reduce" not in text:
        score += 10
        findings.append({
            "rule": "missing_reduced_motion",
            "points": 10,
            "detail": "Animations detected without prefers-reduced-motion / motion-reduce fallback.",
        })

    score = min(100, score)
    grade = "CLEAN" if score <= 15 else ("WARN" if score <= 35 else "SLOP")
    return {
        "mode": "ui",
        "slop_score": score,
        "grade": grade,
        "findings": findings,
    }


def detect_mode(path, requested):
    if requested in ("text", "ui"):
        return requested
    _, ext = os.path.splitext(path.lower())
    return "ui" if ext in UI_EXTS else "text"


def main(argv=None):
    p = argparse.ArgumentParser(description="Deterministic Anti-Slop Auditor (Text & UI)")
    p.add_argument("--file", required=True, help="Path to text/markdown or HTML/CSS/JSX/TSX file")
    p.add_argument("--mode", choices=["auto", "text", "ui"], default="auto")
    p.add_argument("--max-slop", type=int, default=20, help="Maximum allowed slop score (exit 1 if exceeded)")
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)

    if not os.path.isfile(a.file):
        raise SystemExit(f"Error: file not found: {a.file}")
    with open(a.file, encoding="utf-8") as fh:
        content = fh.read()

    mode = detect_mode(a.file, a.mode)
    res = audit_ui(content) if mode == "ui" else audit_text(content)
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        cv_str = f" · burstiness CV={res['burstiness_cv']}" if res.get("burstiness_cv") is not None else ""
        print(f"Anti-Slop Audit ({res['mode']}): score={res['slop_score']}/100 ({res['grade']}){cv_str}")
        for f in res["findings"]:
            print(f"  [+{f['points']}] {f['rule']}: {f['detail']}")
    if res["slop_score"] > a.max_slop:
        sys.exit(1)


if __name__ == "__main__":
    main()
