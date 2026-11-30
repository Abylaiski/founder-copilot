#!/usr/bin/env python3
"""Реестр цифр и источников (.agent/RESEARCH/ledger.csv). Каждая цифра в решении должна быть здесь.

Команды:
  ledger.py add    --file <ledger.csv> --claim "..." --value 1200 --unit USD/мес --base 2026 --currency USD \
                    --source "URL или документ" --location "стр. 4" --retrieved 2026-11-20 --kind market --confidence B --owner "имя"
  ledger.py check  --file <ledger.csv> [--today 2026-11-23] [--max-age-days 180]   # устаревшие и неполные записи
  ledger.py export --file <ledger.csv> [--format md|json]

Запись без источника или даты не принимается. Проверка возвращает код 1, если найдены проблемы.
"""
import argparse
import csv
import json
import os
import sys
from datetime import date

FIELDS = ["id", "claim", "value", "unit", "period_or_base_year", "currency", "source", "location",
          "retrieved", "kind", "confidence", "owner", "checked_by"]
REQUIRED = ["claim", "value", "source", "retrieved", "confidence"]
CONFIDENCE = {"A", "B", "C", "D"}


def load(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def save(path, rows):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            clean_r = {}
            for k in FIELDS:
                val = str(r.get(k, ""))
                if val and val[0] in ("=", "+", "-", "@", "\t", "\r"):
                    val = "'" + val
                clean_r[k] = val
            w.writerow(clean_r)
    os.replace(tmp, path)


def parse_date(s, name):
    try:
        return date.fromisoformat(s)
    except (TypeError, ValueError):
        raise SystemExit(f"Ошибка: {name} должна быть в формате ГГГГ-ММ-ДД, получено: {s!r}")


def cmd_add(a):
    if a.confidence not in CONFIDENCE:
        raise SystemExit(f"Ошибка: уверенность должна быть одной из {sorted(CONFIDENCE)} (A–D, Конституция 10.0)")
    try:
        float(a.value)
    except ValueError:
        raise SystemExit("Ошибка: значение должно быть числом")
    if not a.source.strip():
        raise SystemExit("Ошибка: без источника цифру не записываем")
    parse_date(a.retrieved, "дата получения")
    rows = load(a.file)
    new_id = max([int(r["id"]) for r in rows] or [0]) + 1
    rows.append({"id": str(new_id), "claim": a.claim, "value": a.value, "unit": a.unit,
                 "period_or_base_year": a.base, "currency": a.currency, "source": a.source,
                 "location": a.location, "retrieved": a.retrieved, "kind": a.kind,
                 "confidence": a.confidence, "owner": a.owner, "checked_by": ""})
    save(a.file, rows)
    print(f"Записано: ledger #{new_id}.")


def problems(rows, today, max_age):
    out = []
    for r in rows:
        missing = [k for k in REQUIRED if not (r.get(k) or "").strip()]
        if missing:
            out.append((r["id"], f"нет полей: {', '.join(missing)}"))
        if r.get("retrieved"):
            try:
                age = (today - date.fromisoformat(r["retrieved"])).days
                if age > max_age:
                    out.append((r["id"], f"источник старше {max_age} дн. ({age} дн.): проверить заново"))
            except ValueError:
                out.append((r["id"], f"некорректная дата: {r['retrieved']!r}"))
    return out


def cmd_check(a):
    today = parse_date(a.today, "today") if a.today else date.today()
    rows = load(a.file)
    found = problems(rows, today, a.max_age_days)
    if not found:
        print(f"Проблем нет. Записей: {len(rows)}.")
        return 0
    for rid, msg in found:
        print(f"#{rid}: {msg}")
    return 1


def cmd_export(a):
    rows = load(a.file)
    if a.format == "json":
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return 0
    lines = ["# Реестр цифр и источников", "", "| # | Утверждение | Значение | Ед. | База | Источник | Дата | Уверенность |",
             "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['id']} | {r['claim']} | {r['value']} | {r['unit']} | {r['period_or_base_year']} | "
                     f"{r['source']} {r['location']} | {r['retrieved']} | {r['confidence']} |")
    print("\n".join(lines))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Реестр цифр и источников")
    ap.add_argument("--file", default=os.path.join(".agent", "RESEARCH", "ledger.csv"))
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("add")
    for name in ["claim", "value", "source", "retrieved", "confidence"]:
        p.add_argument(f"--{name}", required=True)
    for name in ["unit", "base", "currency", "location", "kind", "owner"]:
        p.add_argument(f"--{name}", default="")
    p.set_defaults(fn=cmd_add)
    p = sub.add_parser("check")
    p.add_argument("--today", default="")
    p.add_argument("--max-age-days", type=int, default=180)
    p.set_defaults(fn=cmd_check)
    p = sub.add_parser("export")
    p.add_argument("--format", choices=["md", "json"], default="md")
    p.set_defaults(fn=cmd_export)
    a = ap.parse_args(argv)
    code = a.fn(a)
    sys.exit(code or 0)


if __name__ == "__main__":
    main()
