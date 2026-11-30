#!/usr/bin/env python3
"""Оценка рынка TAM/SAM/SOM с диапазонами и чувствительностью.

Модель задаётся списками факторов. Каждый фактор это либо константа {"name", "value"},
либо диапазон {"name", "low", "mode", "high"} (треугольное распределение).

Слои:
  tam          факторы перемножаются          -> TAM (например число клиентов x ARPA в год)
  sam_filters  доли 0..1, умножаются на TAM   -> SAM
  som_filters  доли 0..1, умножаются на SAM   -> SOM (до ограничения ёмкости)
  cap          (необязательно) факторы ёмкости каналов; SOM = min(SOM, cap)
  top_down     (необязательно) факторы для перекрёстной оценки SAM сверху вниз
  unit_margin  (необязательно) маржа вклада, доля 0..1, диапазон
  fixed_costs_per_year (необязательно) постоянные затраты в год, число

Использование:
  market_size.py --example > cfg.json      # пример конфигурации
  market_size.py --config cfg.json [--json-out out.json] [--iterations 20000] [--seed 42]
"""
import argparse
import json
import math
import random
import sys

EXAMPLE = {
    "name": "Пример: SaaS для малых логистических компаний",
    "currency": "USD",
    "tam": [
        {"name": "Число компаний в категории", "low": 18000, "mode": 25000, "high": 32000},
        {"name": "ARPA в год", "low": 900, "mode": 1500, "high": 2400},
    ],
    "sam_filters": [
        {"name": "Доля в целевых регионах", "low": 0.4, "mode": 0.55, "high": 0.7},
        {"name": "Доля с платящей потребностью", "low": 0.15, "mode": 0.3, "high": 0.45},
    ],
    "som_filters": [
        {"name": "Достижимая доля SAM за 3 года", "low": 0.02, "mode": 0.05, "high": 0.1}
    ],
    "cap": [
        {"name": "Лидов в месяц", "low": 150, "mode": 300, "high": 500},
        {"name": "Конверсия лид-оплата", "low": 0.03, "mode": 0.06, "high": 0.1},
        {"name": "Месяцев", "value": 36},
        {"name": "ARPA в год", "low": 900, "mode": 1500, "high": 2400},
    ],
    "top_down": [
        {"name": "Объём отрасли ПО для логистики, годовой", "low": 25000000, "mode": 35000000, "high": 45000000},
        {"name": "Доля сегмента малых компаний", "low": 0.15, "mode": 0.2, "high": 0.3},
        {"name": "Доля, адресуемая продуктом", "low": 0.3, "mode": 0.5, "high": 0.7},
    ],
    "unit_margin": {"low": 0.65, "mode": 0.75, "high": 0.82},
    "fixed_costs_per_year": 250000,
    "iterations": 20000,
    "seed": 42,
}


def parse_factor(f, layer, fraction=False):
    if "name" not in f:
        raise ValueError(f"[{layer}] у фактора нет поля name: {f}")
    name = f["name"]
    if "value" in f:
        lo = mo = hi = float(f["value"])
    else:
        for k in ("low", "high"):
            if k not in f:
                raise ValueError(f"[{layer}] {name}: нужно value или low/high")
        lo, hi = float(f["low"]), float(f["high"])
        mo = float(f.get("mode", (lo + hi) / 2))
    if not (lo <= mo <= hi):
        raise ValueError(f"[{layer}] {name}: требуется low <= mode <= high, получено {lo}, {mo}, {hi}")
    if fraction and not (0.0 <= lo and hi <= 1.0):
        raise ValueError(f"[{layer}] {name}: доля должна быть в пределах 0..1, получено {lo}..{hi}")
    if lo < 0:
        raise ValueError(f"[{layer}] {name}: отрицательные значения не поддерживаются")
    return {"key": f"{layer}:{name}", "name": name, "layer": layer, "low": lo, "mode": mo, "high": hi}


def load_model(cfg):
    m = {
        "tam": [parse_factor(f, "tam") for f in cfg.get("tam", [])],
        "sam": [parse_factor(f, "sam", True) for f in cfg.get("sam_filters", [])],
        "som": [parse_factor(f, "som", True) for f in cfg.get("som_filters", [])],
        "cap": [parse_factor(f, "cap") for f in cfg.get("cap", [])],
        "td": [parse_factor(f, "td") for f in cfg.get("top_down", [])],
        "margin": None,
        "fixed": float(cfg.get("fixed_costs_per_year", 0) or 0),
    }
    if not m["tam"]:
        raise ValueError("Список tam пуст: нужен хотя бы один фактор")
    if cfg.get("unit_margin"):
        m["margin"] = parse_factor({"name": "Маржа вклада", **cfg["unit_margin"]}, "margin", True)
    return m


def prod(vals):
    r = 1.0
    for v in vals:
        r *= v
    return r


def evaluate(model, v):
    """v: словарь key -> значение. Возвращает словарь результатов."""
    tam = prod(v[f["key"]] for f in model["tam"])
    sam = tam * prod(v[f["key"]] for f in model["sam"])
    som_raw = sam * prod(v[f["key"]] for f in model["som"])
    cap = prod(v[f["key"]] for f in model["cap"]) if model["cap"] else None
    som = min(som_raw, cap) if cap is not None else som_raw
    td = prod(v[f["key"]] for f in model["td"]) if model["td"] else None
    out = {"tam": tam, "sam": sam, "som_raw": som_raw, "cap": cap, "som": som, "td_sam": td}
    if model["margin"] is not None:
        out["profit"] = som * v[model["margin"]["key"]] - model["fixed"]
    elif model["fixed"]:
        out["profit"] = None
    return out


def all_factors(model):
    fs = model["tam"] + model["sam"] + model["som"] + model["cap"] + model["td"]
    if model["margin"] is not None:
        fs = fs + [model["margin"]]
    return fs


def sample_once(rng, factors):
    v = {}
    for f in factors:
        if f["low"] == f["high"]:
            v[f["key"]] = f["low"]
        else:
            v[f["key"]] = rng.triangular(f["low"], f["high"], f["mode"])
    return v


def percentile(sorted_vals, p):
    if not sorted_vals:
        return float("nan")
    k = (len(sorted_vals) - 1) * p
    lo, hi = math.floor(k), math.ceil(k)
    if lo == hi:
        return sorted_vals[int(k)]
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (k - lo)


def fmt(x):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "n/a"
    a = abs(x)
    for lim, suf in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if a >= lim:
            return f"{x / lim:.2f}{suf}"
    return f"{x:.2f}" if a < 10 else f"{x:.0f}"


def run(cfg, iterations=None, seed=None):
    model = load_model(cfg)
    factors = all_factors(model)
    n = int(iterations or cfg.get("iterations", 20000))
    rng = random.Random(seed if seed is not None else cfg.get("seed", 42))
    series = {k: [] for k in ("tam", "sam", "som", "td_sam", "profit")}
    for _ in range(n):
        r = evaluate(model, sample_once(rng, factors))
        series["tam"].append(r["tam"])
        series["sam"].append(r["sam"])
        series["som"].append(r["som"])
        if r["td_sam"] is not None:
            series["td_sam"].append(r["td_sam"])
        if r.get("profit") is not None:
            series["profit"].append(r["profit"])
    pct = {}
    for k, vals in series.items():
        if vals:
            s = sorted(vals)
            pct[k] = {"p10": percentile(s, 0.10), "p50": percentile(s, 0.50), "p90": percentile(s, 0.90)}
    if series["profit"]:
        pct["profit"]["prob_loss"] = sum(1 for x in series["profit"] if x < 0) / len(series["profit"])

    base = {f["key"]: f["mode"] for f in factors}
    base_res = evaluate(model, base)
    tornado = []
    for f in factors:
        if f["layer"] == "td" or f["low"] == f["high"]:
            continue
        lo_v, hi_v = dict(base), dict(base)
        lo_v[f["key"]], hi_v[f["key"]] = f["low"], f["high"]
        r_lo, r_hi = evaluate(model, lo_v), evaluate(model, hi_v)
        profit_swing = 0.0
        if r_lo.get("profit") is not None and r_hi.get("profit") is not None:
            profit_swing = abs(r_hi["profit"] - r_lo["profit"])
        tornado.append({
            "factor": f["name"], "layer": f["layer"],
            "som_at_low": r_lo["som"], "som_at_high": r_hi["som"],
            "swing": abs(r_hi["som"] - r_lo["som"]),
            "profit_swing": profit_swing,
        })
    tornado.sort(key=lambda t: t["swing"], reverse=True)

    cross = None
    if "td_sam" in pct:
        ratio = pct["sam"]["p50"] / pct["td_sam"]["p50"] if pct["td_sam"]["p50"] else float("inf")
        cross = {"bottom_up_sam_p50": pct["sam"]["p50"], "top_down_sam_p50": pct["td_sam"]["p50"], "ratio": ratio,
                 "warning": ratio > 3 or ratio < 1 / 3}
    cap_binding = None
    if model["cap"]:
        cap_binding = base_res["cap"] is not None and base_res["som_raw"] > base_res["cap"]
    return {"name": cfg.get("name", ""), "currency": cfg.get("currency", ""), "iterations": n,
            "percentiles": pct, "tornado": tornado, "cross_check": cross,
            "base_case": base_res, "cap_binding_at_mode": cap_binding}


def to_markdown(res):
    cur = res["currency"]
    L = [f"# Оценка рынка: {res['name']}", "",
         f"Валюта: {cur or 'не указана'}. Итераций Monte Carlo: {res['iterations']}. Диапазон P10–P90 это 80% правдоподобных исходов при заданных допущениях.", "",
         "| Показатель | P10 | P50 | P90 |", "|---|---|---|---|"]
    names = {"tam": "TAM (год)", "sam": "SAM (год)", "som": "SOM (год, с учётом ёмкости каналов)",
             "td_sam": "SAM сверху вниз (проверка)", "profit": "Прибыль в год (SOM × маржа − постоянные)"}
    for k in ("tam", "sam", "som", "td_sam", "profit"):
        if k in res["percentiles"]:
            p = res["percentiles"][k]
            L.append(f"| {names[k]} | {fmt(p['p10'])} | {fmt(p['p50'])} | {fmt(p['p90'])} |")
    if "profit" in res["percentiles"]:
        L += ["", f"Вероятность убытка при заданных допущениях: {res['percentiles']['profit']['prob_loss']:.0%}."]
    if res["cross_check"]:
        c = res["cross_check"]
        L += ["", "## Перекрёстная проверка (снизу вверх против сверху вниз)", "",
              f"SAM снизу вверх P50 = {fmt(c['bottom_up_sam_p50'])}; сверху вниз P50 = {fmt(c['top_down_sam_p50'])}; отношение = {c['ratio']:.2f}."]
        if c["warning"]:
            L.append("ВНИМАНИЕ: расхождение более чем в 3 раза. Проверь границы рынка, двойной счёт, ARPA, устаревшие данные.")
    if res["cap_binding_at_mode"] is not None:
        L += ["", "Ёмкость каналов " + ("ОГРАНИЧИВАЕТ SOM в базовом сценарии: узкое место в привлечении, а не в размере рынка."
                                     if res["cap_binding_at_mode"] else "не ограничивает SOM в базовом сценарии.")]
    L += ["", "## Чувствительность (какие допущения сильнее всего двигают SOM)", "",
          "| Фактор | Слой | SOM при нижней границе | SOM при верхней границе | Размах |", "|---|---|---|---|---|"]
    moving = [t for t in res["tornado"] if t["swing"] > 1e-9]
    for t in moving[:10]:
        L.append(f"| {t['factor']} | {t['layer']} | {fmt(t['som_at_low'])} | {fmt(t['som_at_high'])} | {fmt(t['swing'])} |")
    still = len(res["tornado"]) - len(moving)
    if still:
        L += ["", f"Факторов с нулевым размахом по SOM: {still}. Они не влияют на SOM при базовых допущениях "
                  "(например, маржа влияет на прибыль, а не на SOM; неактивная ёмкость не связывает результат)."]
    L += ["", "Первыми проверяй допущения с наибольшим размахом: исследование должно сузить именно их."]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description="TAM/SAM/SOM с диапазонами (Monte Carlo) и чувствительностью")
    ap.add_argument("--config", help="путь к JSON-конфигурации")
    ap.add_argument("--example", action="store_true", help="вывести пример конфигурации и выйти")
    ap.add_argument("--json-out", help="записать результаты в JSON")
    ap.add_argument("--iterations", type=int)
    ap.add_argument("--seed", type=int)
    a = ap.parse_args()
    if a.example:
        print(json.dumps(EXAMPLE, ensure_ascii=False, indent=2))
        return 0
    if not a.config:
        ap.error("нужен --config или --example")
    try:
        with open(a.config, encoding="utf-8") as fh:
            cfg = json.load(fh)
        res = run(cfg, a.iterations, a.seed)
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as e:
        print(f"Ошибка: {e}", file=sys.stderr)
        return 2
    print(to_markdown(res))
    if a.json_out:
        with open(a.json_out, "w", encoding="utf-8") as fh:
            json.dump(res, fh, ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
