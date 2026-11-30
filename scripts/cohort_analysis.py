#!/usr/bin/env python3
"""Когортный анализ по транзакциям: удержание клиентов и выручки, накопленная маржа, окупаемость.

Вход: CSV с колонками  customer_id,date,revenue   (date в формате YYYY-MM-DD)
Когорта клиента = календарный месяц его первой транзакции. «Активен в месяце k» = есть
хотя бы одна транзакция в месяце (когорта + k). Последний неполный месяц отбрасывается:
ячейки, которые ещё не наступили, показываются как «·» (правая цензура), а не как нули.

Использование:
  cohort_analysis.py --input tx.csv [--max-months 12] [--margin 0.7] [--cac 120]
                     [--as-of 2026-06-30] [--min-cohort-size 30]
                     [--by segment] [--out-prefix out/cohort]
  Параметр --by берёт колонку CSV (например segment или channel); значение клиента
  определяется по его первой транзакции, и анализ выполняется отдельно по каждому значению.
"""
import argparse
import csv
import sys
from collections import defaultdict
from datetime import datetime, timedelta


def month_index(d):
    return d.year * 12 + d.month - 1


def fmt_month(i):
    y, m = divmod(i, 12)
    return f"{y}-{m + 1:02d}"


def parse_date(s):
    return datetime.strptime(s.strip()[:10], "%Y-%m-%d").date()


def last_complete_month(as_of):
    nxt = as_of + timedelta(days=1)
    return month_index(as_of) if nxt.month != as_of.month else month_index(as_of) - 1


def load(path, by=None):
    rows, bad = [], 0
    with open(path, encoding="utf-8-sig", newline="") as fh:
        rd = csv.DictReader(fh)
        need = {"customer_id", "date", "revenue"}
        if not rd.fieldnames or not need.issubset(set(rd.fieldnames)):
            raise ValueError(f"Нужны колонки {sorted(need)}; найдены {rd.fieldnames}")
        if by and by not in rd.fieldnames:
            raise ValueError(f"Колонка --by '{by}' не найдена среди {rd.fieldnames}")
        for r in rd:
            try:
                d = parse_date(r["date"])
                rev = float(r["revenue"]) if r["revenue"].strip() else 0.0
                cid = r["customer_id"].strip()
                if not cid:
                    raise ValueError
            except (ValueError, AttributeError):
                bad += 1
                continue
            rows.append((cid, d, rev, (r.get(by) or "").strip() if by else ""))
    return rows, bad


def analyse(rows, max_months, as_of):
    lcm = last_complete_month(as_of)
    first = {}
    for cid, d, _, _g in sorted(rows, key=lambda x: x[1]):
        if cid not in first:
            first[cid] = month_index(d)
    act = defaultdict(lambda: [0, 0.0])  # (cid, month) -> [count, revenue]
    for cid, d, rev, _ in rows:
        a = act[(cid, month_index(d))]
        a[0] += 1
        a[1] += rev
    cohorts = defaultdict(list)
    for cid, m in first.items():
        if m <= lcm:
            cohorts[m].append(cid)
    result = {}
    for c in sorted(cohorts):
        custs = cohorts[c]
        size = len(custs)
        rec = {"size": size, "active": [], "revenue": []}
        for k in range(max_months + 1):
            m = c + k
            if m > lcm:
                rec["active"].append(None)
                rec["revenue"].append(None)
                continue
            n_act = sum(1 for x in custs if (x, m) in act and act[(x, m)][0] > 0)
            rev = sum(act[(x, m)][1] for x in custs if (x, m) in act)
            rec["active"].append(n_act)
            rec["revenue"].append(rev)
        result[c] = rec
    return result, lcm


def pct(x):
    return "·" if x is None else f"{x * 100:.0f}%"


def money(x):
    return "·" if x is None else f"{x:,.1f}".replace(",", " ")


def table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def render(result, max_months, margin, cac, min_size, title=""):
    L = []
    if title:
        L += [f"## {title}", ""]
    if not result:
        return "\n".join(L + ["Нет завершённых когорт для анализа.", ""])
    hdr_k = [f"M{k}" for k in range(max_months + 1)]
    # размеры
    L += ["### Размеры когорт", "", table(["Когорта", "Клиентов"],
          [[fmt_month(c) + ("*" if r["size"] < min_size else ""), r["size"]] for c, r in result.items()]),
          "", f"`*` когорта меньше {min_size} клиентов: колебания могут быть случайными.", ""]
    # удержание клиентов
    rows, tot_a, tot_s = [], defaultdict(float), defaultdict(float)
    for c, r in result.items():
        row = [fmt_month(c)]
        for k in range(max_months + 1):
            a = r["active"][k]
            row.append(pct(None if a is None else a / r["size"]))
            if a is not None:
                tot_a[k] += a
                tot_s[k] += r["size"]
        rows.append(row)
    rows.append(["**Все (взвешенно)**"] + [pct(tot_a[k] / tot_s[k]) if tot_s[k] else "·" for k in range(max_months + 1)])
    L += ["### Удержание клиентов (доля когорты, активной в месяце k)", "", table(["Когорта"] + hdr_k, rows), ""]
    # удержание выручки
    rows, tot_r, tot_r0 = [], defaultdict(float), defaultdict(float)
    for c, r in result.items():
        r0 = r["revenue"][0] or 0
        row = [fmt_month(c)]
        for k in range(max_months + 1):
            v = r["revenue"][k]
            row.append(pct(None if (v is None or r0 == 0) else v / r0))
            if v is not None and r0:
                tot_r[k] += v
                tot_r0[k] += r0
        rows.append(row)
    rows.append(["**Все (взвешенно)**"] + [pct(tot_r[k] / tot_r0[k]) if tot_r0[k] else "·" for k in range(max_months + 1)])
    L += ["### Удержание выручки (выручка месяца k к выручке месяца 0; выше 100% означает расширение)", "",
          table(["Когорта"] + hdr_k, rows), ""]
    # накопленная маржа на клиента и окупаемость
    rows, pay_rows = [], []
    for c, r in result.items():
        cum, row, payback, reached = 0.0, [fmt_month(c)], None, 0
        for k in range(max_months + 1):
            v = r["revenue"][k]
            if v is None:
                row.append("·")
                continue
            cum += v * margin
            reached = k
            row.append(money(cum / r["size"]))
            if cac is not None and payback is None and cum / r["size"] >= cac:
                payback = k
        rows.append(row)
        if cac is not None:
            pay_rows.append([fmt_month(c), r["size"], f"M{payback}" if payback is not None else f"не окупилась (наблюдено {reached} мес.)",
                             money(cum / r["size"])])
    L += [f"### Накопленная маржа на клиента (валовая маржа {margin:.0%})", "", table(["Когорта"] + hdr_k, rows), ""]
    if cac is not None:
        L += [f"### Окупаемость привлечения (CAC = {cac:g} на клиента)", "",
              table(["Когорта", "Клиентов", "Срок окупаемости", "Накопленная маржа на клиента сейчас"], pay_rows), ""]
    return "\n".join(L)


def write_csvs(prefix, result, max_months):
    import os
    d = os.path.dirname(prefix)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(prefix + "_logo_retention.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["cohort", "size"] + [f"M{k}" for k in range(max_months + 1)])
        for c, r in result.items():
            w.writerow([fmt_month(c), r["size"]] + ["" if a is None else round(a / r["size"], 4) for a in r["active"]])
    with open(prefix + "_revenue.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["cohort", "size"] + [f"M{k}" for k in range(max_months + 1)])
        for c, r in result.items():
            w.writerow([fmt_month(c), r["size"]] + ["" if v is None else round(v, 2) for v in r["revenue"]])


def main():
    ap = argparse.ArgumentParser(description="Когортный анализ по транзакциям")
    ap.add_argument("--input", required=True)
    ap.add_argument("--max-months", type=int, default=12)
    ap.add_argument("--margin", type=float, default=1.0, help="валовая маржа, доля 0..1 (по умолчанию 1.0 = выручка)")
    ap.add_argument("--cac", type=float, help="стоимость привлечения клиента для расчёта окупаемости")
    ap.add_argument("--as-of", help="дата среза YYYY-MM-DD (по умолчанию последняя дата в данных)")
    ap.add_argument("--min-cohort-size", type=int, default=30)
    ap.add_argument("--by", help="колонка для разреза (segment, channel и т.п.)")
    ap.add_argument("--out-prefix", help="префикс для CSV-файлов с матрицами")
    a = ap.parse_args()
    if not (0 < a.margin <= 1):
        print("Ошибка: --margin должна быть в пределах (0, 1]", file=sys.stderr)
        return 2
    try:
        rows, bad = load(a.input, a.by)
    except (OSError, ValueError) as e:
        print(f"Ошибка: {e}", file=sys.stderr)
        return 2
    if not rows:
        print("Ошибка: нет корректных строк", file=sys.stderr)
        return 2
    as_of = parse_date(a.as_of) if a.as_of else max(r[1] for r in rows)
    out = [f"# Когортный анализ", "", f"Строк: {len(rows)}; пропущено некорректных: {bad}; срез на {as_of}; "
           f"учитываются месяцы до {fmt_month(last_complete_month(as_of))} включительно (неполный последний месяц исключён).", ""]
    # клиент относится к группе по значению в первой транзакции; фильтруем клиентов целиком
    first_g = {}
    for cid, d, _, gg in sorted(rows, key=lambda x: x[1]):
        first_g.setdefault(cid, gg)
    groups = sorted(set(first_g.values())) if a.by else [""]
    for g in groups:
        sub = [r for r in rows if first_g[r[0]] == g] if a.by else rows
        res, _ = analyse(sub, a.max_months, as_of)
        out.append(render(res, a.max_months, a.margin, a.cac, a.min_cohort_size, f"{a.by} = {g}" if a.by else ""))
        if a.out_prefix:
            write_csvs(a.out_prefix + (f"_{g}" if a.by else ""), res, a.max_months)
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
