#!/usr/bin/env python3
"""Экономика сегментов клиентов: что реально приносит прибыль.

Вход: CSV с колонками
  customer_id, segment, months_active, revenue, cost_to_serve, acquisition_cost, churned
где revenue и cost_to_serve суммарные за период жизни клиента на сегодня,
months_active число месяцев с клиентом (может быть дробным), churned 1 если клиент ушёл, иначе 0.

Для каждого сегмента считаются:
  n, доля ушедших, ARPA в месяц, валовая маржа, отток в месяц (ушедшие / клиенто-месяцы,
  оценка при постоянной интенсивности оттока), CAC, LTV, LTV:CAC, окупаемость, вклад в прибыль.
LTV = ARPA × маржа × min(1/отток, горизонт). Горизонт ограничивает бесконечный LTV при нулевом оттоке.

Использование:
  segment_economics.py --input customers.csv [--horizon-months 60] [--min-n 30] [--csv-out seg.csv]
"""
import argparse
import csv
import sys
from collections import defaultdict


def fnum(x, default=0.0):
    x = (x or "").strip()
    return float(x) if x else default


def load(path):
    need = ["customer_id", "segment", "months_active", "revenue", "cost_to_serve", "acquisition_cost", "churned"]
    rows, bad = [], 0
    with open(path, encoding="utf-8-sig", newline="") as fh:
        rd = csv.DictReader(fh)
        missing = [c for c in need if c not in (rd.fieldnames or [])]
        if missing:
            raise ValueError(f"Нет колонок: {missing}; найдены {rd.fieldnames}")
        for r in rd:
            try:
                months = fnum(r["months_active"])
                if months <= 0:
                    raise ValueError
                churn_raw = r["churned"].strip().lower()
                if churn_raw not in ("0", "1", "true", "false", "yes", "no"):
                    raise ValueError
                rows.append({
                    "id": r["customer_id"].strip(), "seg": r["segment"].strip() or "(без сегмента)",
                    "months": months, "rev": fnum(r["revenue"]), "cost": fnum(r["cost_to_serve"]),
                    "cac": fnum(r["acquisition_cost"]), "churned": churn_raw in ("1", "true", "yes"),
                })
            except ValueError:
                bad += 1
    return rows, bad


def compute(rows, horizon, min_n):
    g = defaultdict(list)
    for r in rows:
        g[r["seg"]].append(r)
    out = []
    total_profit = sum(r["rev"] - r["cost"] - r["cac"] for r in rows)
    for seg, rs in g.items():
        n = len(rs)
        months = sum(r["months"] for r in rs)
        rev = sum(r["rev"] for r in rs)
        cost = sum(r["cost"] for r in rs)
        cac_total = sum(r["cac"] for r in rs)
        churned = sum(1 for r in rs if r["churned"])
        arpa = rev / months if months else 0.0
        gm = (rev - cost) / rev if rev else 0.0
        churn_m = churned / months if months else 0.0
        life = min(1.0 / churn_m, horizon) if churn_m > 0 else float(horizon)
        cac = cac_total / n
        ltv = arpa * gm * life
        monthly_margin = arpa * gm
        out.append({
            "segment": seg, "n": n, "churned_share": churned / n, "arpa_month": arpa, "gross_margin": gm,
            "churn_month": churn_m, "cac": cac, "ltv": ltv,
            "ltv_cac": (ltv / cac) if cac > 0 else None,
            "payback_months": (cac / monthly_margin) if monthly_margin > 0 else None,
            "profit_to_date": rev - cost - cac_total,
            "profit_share": ((rev - cost - cac_total) / total_profit) if total_profit > 0 else None,
            "small_sample": n < min_n,
        })
    out.sort(key=lambda x: x["profit_to_date"], reverse=True)
    return out


def f2(x, p=2):
    return "n/a" if x is None else f"{x:,.{p}f}".replace(",", " ")


def render(res, horizon, min_n):
    L = ["# Экономика сегментов", "",
         f"LTV ограничен горизонтом {horizon} мес. Отток оценён как ушедшие / клиенто-месяцы (постоянная интенсивность). "
         f"`*` в названии: меньше {min_n} клиентов, вывод ненадёжен.", "",
         "| Сегмент | Клиентов | Ушли | ARPA/мес | Вал. маржа | Отток/мес | CAC | LTV | LTV:CAC | Окупаемость, мес | Прибыль на сегодня | Доля прибыли |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in res:
        seg_clean = str(r["segment"]).replace("|", "&#124;")
        L.append("| {s}{star} | {n} | {ch:.0%} | {arpa} | {gm:.0%} | {chm:.1%} | {cac} | {ltv} | {lc} | {pb} | {pr} | {ps} |".format(
            s=seg_clean, star="*" if r["small_sample"] else "", n=r["n"], ch=r["churned_share"], arpa=f2(r["arpa_month"]),
            gm=r["gross_margin"], chm=r["churn_month"], cac=f2(r["cac"]), ltv=f2(r["ltv"]),
            lc=f2(r["ltv_cac"]), pb=f2(r["payback_months"], 1), pr=f2(r["profit_to_date"], 0),
            ps="n/a" if r["profit_share"] is None else f"{r['profit_share']:.0%}"))
    losers = [r["segment"] for r in res if r["profit_to_date"] < 0]
    weak = [r["segment"] for r in res if r["ltv_cac"] is not None and r["ltv_cac"] < 1]
    L += ["", "## Выводы для проверки"]
    L.append("- Убыточные на сегодня сегменты: " + (", ".join(losers) if losers else "нет") + ".")
    L.append("- Сегменты с LTV:CAC ниже 1 (привлечение не окупается за горизонт): " + (", ".join(weak) if weak else "нет") + ".")
    L.append("- Доля прибыли считается только при положительной суммарной прибыли; иначе n/a. Отрицательная доля означает убыточный сегмент в прибыльной компании.")
    L.append("- Ориентир LTV:CAC около 3 и окупаемость до 12 мес. это эвристика [C]; сверяй с кэш-ограничением из Паспорта.")
    L.append("- Проверь: не объясняется ли разница сегментов каналом или сезоном (парадокс Симпсона), и достаточно ли данных (см. `*`).")
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description="Экономика сегментов клиентов")
    ap.add_argument("--input", required=True)
    ap.add_argument("--horizon-months", type=float, default=60)
    ap.add_argument("--min-n", type=int, default=30)
    ap.add_argument("--csv-out")
    a = ap.parse_args()
    try:
        rows, bad = load(a.input)
    except (OSError, ValueError) as e:
        print(f"Ошибка: {e}", file=sys.stderr)
        return 2
    if not rows:
        print("Ошибка: нет корректных строк", file=sys.stderr)
        return 2
    res = compute(rows, a.horizon_months, a.min_n)
    print(render(res, a.horizon_months, a.min_n))
    if bad:
        print(f"\nПропущено некорректных строк: {bad}", file=sys.stderr)
    if a.csv_out:
        with open(a.csv_out, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(res[0].keys()))
            w.writeheader()
            for r in res:
                clean_r = {}
                for k, v in r.items():
                    val = str(v) if v is not None else ""
                    if val and val[0] in ("=", "+", "-", "@", "\t", "\r"):
                        val = "'" + val
                    clean_r[k] = val
                w.writerow(clean_r)
    return 0


if __name__ == "__main__":
    sys.exit(main())
