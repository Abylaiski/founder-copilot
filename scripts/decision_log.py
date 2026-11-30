#!/usr/bin/env python3
"""Журнал решений с датами review dueа. Хранится в CSV: открывается в любой таблице, экспорт в Markdown.

Команды:
  decision_log.py add    --file <журнал.csv> --decision "..." --context "..." --lever price \
                          --expected "P50 +120K/год" --review 2027-02-01 [--options "A; B"]
  decision_log.py due    --file <журнал.csv> [--on 2026-11-23]     # решения, пора review dueеть
  decision_log.py close  --file <журнал.csv> --id 3 --outcome "..." --verdict worked|failed|mixed
  decision_log.py export --file <журнал.csv> [--format md|json]     # в stdout

Журнал по умолчанию: `.agent/DECISIONS.csv`. Запись не удаляет строки: решения только закрываются.
"""
import argparse
import csv
import json
import os
import sys
from datetime import date

FIELDS = ["id", "date", "decision", "context", "options", "lever", "expected_effect",
          "review_date", "status", "outcome", "verdict", "closed_on"]
LEVERS = {"price", "volume", "mix", "variable_cost", "fixed_cost", "capital_turns", "time_to_cash"}
VERDICTS = {"worked", "failed", "mixed"}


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
    rows = load(a.file)
    if a.lever not in LEVERS:
        raise SystemExit(f"Ошибка: рычаг должен быть одним из {sorted(LEVERS)}")
    review = parse_date(a.review, "дата review dueа")
    if review <= date.today() and not a.allow_past:
        raise SystemExit("Ошибка: дата review dueа уже прошла. Укажите будущую дату или --allow-past.")
    new_id = max([int(r["id"]) for r in rows] or [0]) + 1
    rows.append({"id": str(new_id), "date": date.today().isoformat(), "decision": a.decision,
                 "context": a.context, "options": a.options or "", "lever": a.lever,
                 "expected_effect": a.expected, "review_date": review.isoformat(),
                 "status": "open", "outcome": "", "verdict": "", "closed_on": ""})
    save(a.file, rows)
    print(f"Decision recorded #{new_id}, review due {review.isoformat()}.")


def cmd_due(a):
    on = parse_date(a.on, "дата") if a.on else date.today()
    due = [r for r in load(a.file) if r["status"] == "open" and parse_date(r["review_date"], "review_date") <= on]
    if not due:
        print("Решений к review dueу нет.")
        return
    for r in sorted(due, key=lambda r: r["review_date"]):
        print(f"#{r['id']} [{r['review_date']}] {r['decision']} → ожидалось: {r['expected_effect']}")


def cmd_close(a):
    rows = load(a.file)
    hit = [r for r in rows if r["id"] == str(a.id)]
    if not hit:
        raise SystemExit(f"Ошибка: решения #{a.id} нет в журнале.")
    if hit[0]["status"] == "closed":
        raise SystemExit(f"Decision #{a.id} уже закрыто; новые итоги добавляются отдельным решением.")
    if a.verdict not in VERDICTS:
        raise SystemExit(f"Ошибка: вердикт должен быть одним из {sorted(VERDICTS)}")
    hit[0].update(status="closed", outcome=a.outcome, verdict=a.verdict, closed_on=date.today().isoformat())
    save(a.file, rows)
    print(f"Decision #{a.id} closed: {a.verdict}.")


def cmd_export(a):
    rows = load(a.file)
    if a.format == "json":
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return
    lines = ["# Журнал решений", ""]
    for r in rows:
        lines += [f"## #{r['id']} · {r['date']} · {r['decision']}", "",
                  f"- **Контекст:** {r['context']}",
                  f"- **Варианты:** {r['options'] or 'не записаны'}",
                  f"- **Рычаг:** {r['lever']}; **ожидаемый эффект:** {r['expected_effect']}",
                  f"- **Пересмотр:** {r['review_date']}; **статус:** {r['status']}"]
        if r["status"] == "closed":
            lines.append(f"- **Итог ({r['closed_on']}):** {r['verdict']}. {r['outcome']}")
        lines.append("")
    print("\n".join(lines))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Журнал решений с датами review dueа")
    ap.add_argument("--file", default=os.path.join(".agent", "DECISIONS.csv"))
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("add")
    p.add_argument("--decision", required=True)
    p.add_argument("--context", required=True)
    p.add_argument("--options", default="")
    p.add_argument("--lever", required=True)
    p.add_argument("--expected", required=True)
    p.add_argument("--review", required=True)
    p.add_argument("--allow-past", action="store_true")
    p.set_defaults(fn=cmd_add)
    p = sub.add_parser("due")
    p.add_argument("--on", default="")
    p.set_defaults(fn=cmd_due)
    p = sub.add_parser("close")
    p.add_argument("--id", type=int, required=True)
    p.add_argument("--outcome", required=True)
    p.add_argument("--verdict", required=True)
    p.set_defaults(fn=cmd_close)
    p = sub.add_parser("export")
    p.add_argument("--format", choices=["md", "json"], default="md")
    p.set_defaults(fn=cmd_export)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
