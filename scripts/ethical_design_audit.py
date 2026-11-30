#!/usr/bin/env python3
"""Проверяет customer journey на признаки принуждения и непрозрачности.

Вход: JSON с ключами signup_steps и journeys. Каждый элемент journeys содержит:
id, action, primary_cta, alternative, price, consent, urgency, cancellation.
Скрипт не заменяет юридическую проверку, но делает критерии аудита явными и
воспроизводимыми.
"""
import argparse
import json
import sys


REQUIRED = ("id", "action", "primary_cta", "alternative")


def add(findings, level, code, journey_id, message):
    findings.append({"level": level, "code": code, "journey_id": journey_id, "message": message})


def audit(data):
    findings = []
    signup_steps = data.get("signup_steps")
    if not isinstance(signup_steps, int) or signup_steps < 1:
        add(findings, "error", "INVALID_SIGNUP_STEPS", "global", "signup_steps должен быть целым числом не меньше 1")
        signup_steps = 1
    journeys = data.get("journeys")
    if not isinstance(journeys, list) or not journeys:
        add(findings, "error", "MISSING_JOURNEYS", "global", "journeys должен быть непустым массивом")
        return findings
    ids = set()
    for item in journeys:
        if not isinstance(item, dict):
            add(findings, "error", "INVALID_JOURNEY", "unknown", "элемент journeys должен быть объектом")
            continue
        journey_id = str(item.get("id", "unknown"))
        if journey_id in ids:
            add(findings, "error", "DUPLICATE_ID", journey_id, "id должен быть уникальным")
        ids.add(journey_id)
        for field in REQUIRED:
            if not isinstance(item.get(field), str) or not item[field].strip():
                add(findings, "error", "MISSING_FIELD", journey_id, f"обязательное поле {field} пусто")
        if item.get("financial") is True:
            price = item.get("price")
            if not isinstance(price, dict) or price.get("shown_before_commit") is not True or not price.get("total_includes_fees"):
                add(findings, "error", "PRICE_NOT_TRANSPARENT", journey_id, "до подтверждения нужна полная цена со всеми обязательными сборами")
        consent = item.get("consent")
        if consent is not None:
            if not isinstance(consent, dict):
                add(findings, "error", "INVALID_CONSENT", journey_id, "consent должен быть объектом")
            else:
                if consent.get("opt_in") is True and consent.get("prechecked") is True:
                    add(findings, "error", "PRECHECKED_CONSENT", journey_id, "добровольное согласие нельзя делать предустановленным")
                if consent.get("opt_in") is True and consent.get("decline_penalty") is True:
                    add(findings, "error", "CONSENT_PENALTY", journey_id, "отказ от необязательного согласия не должен ухудшать базовую услугу")
        urgency = item.get("urgency")
        if urgency is not None and (not isinstance(urgency, dict) or (urgency.get("claimed") is True and not urgency.get("evidence"))):
            add(findings, "error", "UNSUBSTANTIATED_URGENCY", journey_id, "срочность или дефицит допустимы только с проверяемым фактическим основанием")
        cancellation = item.get("cancellation")
        if cancellation is not None:
            if not isinstance(cancellation, dict) or not isinstance(cancellation.get("steps"), int):
                add(findings, "error", "INVALID_CANCELLATION", journey_id, "cancellation.steps должен быть целым числом")
            elif cancellation["steps"] > signup_steps + 1:
                add(findings, "error", "ASYMMETRIC_CANCELLATION", journey_id, "отмена не должна требовать существенно больше шагов, чем подключение")
    return findings


def main():
    parser = argparse.ArgumentParser(description="Аудит прозрачности и добровольности customer journey")
    parser.add_argument("--input", required=True, help="путь к JSON-модели journey")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args()
    try:
        with open(args.input, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ОШИБКА: не удалось прочитать JSON: {exc}", file=sys.stderr)
        return 2
    findings = audit(data)
    if args.format == "json":
        print(json.dumps({"findings": findings, "ok": not findings}, ensure_ascii=False, indent=2))
    elif findings:
        for finding in findings:
            print(f"ОШИБКА [{finding['code']}] {finding['journey_id']}: {finding['message']}")
    else:
        print("OK: критичных паттернов принуждения и непрозрачности не найдено.")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
