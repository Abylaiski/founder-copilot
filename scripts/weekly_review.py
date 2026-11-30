#!/usr/bin/env python3
"""Еженедельный обзор прибыли на одну страницу (Конституция, section 7).

Читает журнал решений и реестр цифр, выводит: решения к review dueу, открытые решения,
итоги закрытых решений, устаревшие цифры. Вход не меняется: скрипт только читает.

Использование:
  weekly_review.py [--decisions .agent/DECISIONS.csv] [--ledger .agent/RESEARCH/ledger.csv] [--today YYYY-MM-DD]
"""
import argparse
import os
import sys
from collections import Counter
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import decision_log as dl  # noqa: E402
import ledger as lg  # noqa: E402


def build(decisions, ledger_rows, today):
    due = [r for r in decisions if r["status"] == "open" and dl.parse_date(r["review_date"], "review_date") <= today]
    open_ = [r for r in decisions if r["status"] == "open"]
    closed = [r for r in decisions if r["status"] == "closed"]
    verdicts = Counter(r["verdict"] for r in closed)
    stale = lg.problems(ledger_rows, today, 180)
    L = [f"# Обзор прибыли · {today.isoformat()}", "",
         "## К review dueу сейчас", ""]
    L += [f"- #{r['id']} {r['decision']} → ожидалось: {r['expected_effect']}" for r in due] or ["- Нет."]
    L += ["", "## Решения", "",
          f"- Открыто: {len(open_)}. Закрыто: {len(closed)} "
          f"(сработало {verdicts.get('worked', 0)}, не сработало {verdicts.get('failed', 0)}, частично {verdicts.get('mixed', 0)})."]
    L += ["", "## Цифры, требующие внимания", ""]
    L += [f"- #{rid}: {msg}" for rid, msg in stale] or ["- Нет."]
    L += ["", "## Решения на неделю", "",
          "- Ответьте на вопросы выше: что review dueеть, что закрыть, какие цифры обновить.",
          "- Назначьте одно действие, которое двигает деньги или знание о клиенте."]
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Еженедельный обзор прибыли")
    ap.add_argument("--decisions", default=os.path.join(".agent", "DECISIONS.csv"))
    ap.add_argument("--ledger", default=os.path.join(".agent", "RESEARCH", "ledger.csv"))
    ap.add_argument("--today", default="")
    a = ap.parse_args(argv)
    today = dl.parse_date(a.today, "today") if a.today else date.today()
    print(build(dl.load(a.decisions), lg.load(a.ledger), today))


if __name__ == "__main__":
    main()
