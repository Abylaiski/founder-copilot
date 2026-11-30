#!/usr/bin/env python3
"""Скоринг ниш и ставок с жёсткими фильтрами и проверкой устойчивости ранга.

Вход: JSON
{
  "weights": {"profit_pool": 20, ...},          # необязательно, иначе значения по умолчанию
  "opportunities": [
     {"name": "Ниша А",
      "scores": {"profit_pool": 4, "right_to_win": 3, ...},   # оценки 1..5, где 5 = ЛУЧШЕ для нас
      "gates": {"legal": true, "budget": true, "access": true}}   # false = жёсткий отказ
  ]
}
Критерии, где «меньше лучше» (капиталоёмкость, конкуренция, регуляторный риск), оценивай
инвертированно: низкая капиталоёмкость = 5.

Использование:
  opportunity_score.py --example > opp.json
  opportunity_score.py --input opp.json [--trials 2000] [--seed 7]
"""
import argparse
import json
import random
import sys

CRITERIA = {
    "profit_pool": ("Пул прибыли", 20),
    "right_to_win": ("Право на победу", 15),
    "speed_to_cash": ("Скорость до кэша", 15),
    "capital_light": ("Капиталоёмкость (5 = мало денег)", 10),
    "low_competition": ("Конкуренция (5 = слабая)", 10),
    "defensibility": ("Защищённость", 10),
    "demand_evidence": ("Доказательства спроса (L0..L5 -> 1..5)", 10),
    "low_regulatory_risk": ("Регуляторный риск (5 = низкий)", 5),
    "strategic_fit": ("Стратегическое соответствие", 5),
}
GATES = ("legal", "budget", "access")

EXAMPLE = {
    "weights": {k: v[1] for k, v in CRITERIA.items()},
    "opportunities": [
        {"name": "Вертикальный SaaS для автосервисов",
         "scores": {"profit_pool": 4, "right_to_win": 3, "speed_to_cash": 3, "capital_light": 4, "low_competition": 3,
                    "defensibility": 3, "demand_evidence": 2, "low_regulatory_risk": 5, "strategic_fit": 4},
         "gates": {"legal": True, "budget": True, "access": True}},
        {"name": "Маркетплейс запчастей",
         "scores": {"profit_pool": 5, "right_to_win": 2, "speed_to_cash": 2, "capital_light": 2, "low_competition": 2,
                    "defensibility": 4, "demand_evidence": 1, "low_regulatory_risk": 4, "strategic_fit": 3},
         "gates": {"legal": True, "budget": True, "access": True}},
        {"name": "Платные консультации по импорту (пилот)",
         "scores": {"profit_pool": 2, "right_to_win": 4, "speed_to_cash": 5, "capital_light": 5, "low_competition": 3,
                    "defensibility": 1, "demand_evidence": 4, "low_regulatory_risk": 3, "strategic_fit": 4},
         "gates": {"legal": True, "budget": True, "access": True}},
        {"name": "Услуга, требующая нелицензированной деятельности",
         "scores": {"profit_pool": 5, "right_to_win": 4, "speed_to_cash": 5, "capital_light": 5, "low_competition": 4,
                    "defensibility": 2, "demand_evidence": 3, "low_regulatory_risk": 1, "strategic_fit": 3},
         "gates": {"legal": False, "budget": True, "access": True}},
    ],
}


def score(scores, weights):
    tw = sum(weights.values())
    return 100.0 * sum(weights[k] * (scores[k] - 1) / 4.0 for k in weights) / tw if tw else 0.0


def validate(cfg):
    weights = {k: float(v) for k, v in (cfg.get("weights") or {k: v[1] for k, v in CRITERIA.items()}).items()}
    for k in weights:
        if k not in CRITERIA:
            raise ValueError(f"Неизвестный критерий '{k}'. Допустимы: {', '.join(CRITERIA)}")
        if weights[k] < 0:
            raise ValueError(f"Вес '{k}' отрицателен")
    if not weights or sum(weights.values()) <= 0:
        raise ValueError("Сумма весов должна быть положительной")
    opps = cfg.get("opportunities") or []
    if not opps:
        raise ValueError("Список opportunities пуст")
    names = set()
    for o in opps:
        n = o.get("name")
        if not n or n in names:
            raise ValueError(f"Нужно уникальное имя для каждой ниши (проблема: {n!r})")
        names.add(n)
        if "scores" not in o or not isinstance(o["scores"], dict):
            raise ValueError(f"[{n}] отсутствует словарь scores")
        for k in weights:
            v = o["scores"].get(k)
            try:
                fv = float(v)
            except (TypeError, ValueError):
                raise ValueError(f"[{n}] критерий '{k}': нужна оценка 1..5, получено {v!r}")
            if not (1 <= fv <= 5):
                raise ValueError(f"[{n}] критерий '{k}': нужна оценка 1..5, получено {v!r}")
            o["scores"][k] = fv
    return weights, opps


def run(cfg, trials=2000, seed=7):
    weights, opps = validate(cfg)
    rows = []
    for o in opps:
        gates = o.get("gates") or {}
        failed = [g for g in GATES if g in gates and (gates[g] is False or str(gates[g]).strip().lower() in ("false", "0", "no"))]
        rows.append({"name": o["name"], "score": score(o["scores"], weights), "failed_gates": failed, "scores": o["scores"]})
    eligible = [r for r in rows if not r["failed_gates"]]
    rng = random.Random(seed)
    first = {r["name"]: 0 for r in eligible}
    rank_sum = {r["name"]: 0.0 for r in eligible}
    if len(eligible) >= 1:
        for _ in range(trials):
            w = {k: v * rng.uniform(0.5, 1.5) for k, v in weights.items()}
            # Перемешивание перед сортировкой для исключения систематического смещения при равенстве
            shuffled = list(eligible)
            rng.shuffle(shuffled)
            ranked = sorted(shuffled, key=lambda r: score(r["scores"], w), reverse=True)
            first[ranked[0]["name"]] += 1
            for i, r in enumerate(ranked, 1):
                rank_sum[r["name"]] += i
    for r in rows:
        r["top1_share"] = first.get(r["name"]) / trials if r["name"] in first else None
        r["avg_rank"] = rank_sum.get(r["name"]) / trials if r["name"] in rank_sum else None
    rows.sort(key=lambda r: (bool(r["failed_gates"]), -r["score"]))
    # вклад критериев у лидера
    contrib = None
    if eligible:
        lead = max(eligible, key=lambda r: r["score"])
        tw = sum(weights.values())
        contrib = sorted(((CRITERIA[k][0], 100.0 * weights[k] * (lead["scores"][k] - 1) / 4.0 / tw) for k in weights),
                         key=lambda x: x[1], reverse=True)
        contrib = {"leader": lead["name"], "items": contrib}
    return {"weights": weights, "rows": rows, "contrib": contrib, "trials": trials}


def render(res):
    L = ["# Скоринг ниш", "", "Оценка 0–100: взвешенная сумма критериев (1..5 приведены к 0..1). "
         f"Устойчивость: доля из {res['trials']} прогонов со случайным сдвигом весов ±50%, где ниша заняла 1-е место.", "",
         "| Место | Ниша | Оценка | 1-е место при сдвиге весов | Средний ранг | Статус |", "|---|---|---|---|---|---|"]
    place = 0
    for r in res["rows"]:
        if r["failed_gates"]:
            L.append(f"| – | {r['name']} | {r['score']:.1f} | – | – | ОТКЛОНЕНА: не пройден фильтр ({', '.join(r['failed_gates'])}) |")
        else:
            place += 1
            L.append(f"| {place} | {r['name']} | {r['score']:.1f} | {r['top1_share']:.0%} | {r['avg_rank']:.2f} | допущена |")
    elig = [r for r in res["rows"] if not r["failed_gates"]]
    if len(elig) >= 2:
        gap = elig[0]["score"] - elig[1]["score"]
        stab = elig[0]["top1_share"]
        L += ["", f"Разрыв между 1-м и 2-м местом: {gap:.1f} балла. Лидер занимает 1-е место в {stab:.0%} прогонов."]
        if stab < 0.6 or gap < 5:
            L.append("ВНИМАНИЕ: различие между лидерами слабое. Не принимай решение по рейтингу: проведи дешёвый эксперимент (L2–L3) для топ-2.")
    if res["contrib"]:
        L += ["", f"## Из чего складывается оценка лидера ({res['contrib']['leader']})", "", "| Критерий | Баллы |", "|---|---|"]
        L += [f"| {n} | {v:.1f} |" for n, v in res["contrib"]["items"]]
    L += ["", "Рейтинг помогает отбирать гипотезы для проверки, а не заменяет проверку спроса (лестница L0–L5)."]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description="Скоринг ниш с фильтрами и проверкой устойчивости")
    ap.add_argument("--input")
    ap.add_argument("--example", action="store_true")
    ap.add_argument("--trials", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    if a.example:
        print(json.dumps(EXAMPLE, ensure_ascii=False, indent=2))
        return 0
    if not a.input:
        ap.error("нужен --input или --example")
    try:
        with open(a.input, encoding="utf-8") as fh:
            cfg = json.load(fh)
        res = run(cfg, a.trials, a.seed)
    except (OSError, ValueError, json.JSONDecodeError) as e:
        print(f"Ошибка: {e}", file=sys.stderr)
        return 2
    print(render(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
