#!/usr/bin/env python3
"""Сканирует папки скиллов и строит реестр команды .agent/TEAM.md.

Скилл = папка с SKILL.md. Для каждого скилла берутся name и description из frontmatter.
Роли департаментов A–I сопоставляются со скиллами по ключевым словам (только целые слова).
Пути в --skills-dir могут содержать %VAR% (Windows), $VAR / ${VAR} и ~.

Использование:
  build_team_registry.py [--skills-dir PATH ...] [--out .agent/TEAM.md]
По умолчанию ищет %USERPROFILE%\\.agents\\skills и ./.agents/skills.
"""
import argparse
import os
import re
import sys

DEFAULT_DIRS = ["~/.agents/skills", "./.agents/skills"]

# (департамент, роль, назначение, ключевые слова)
ROLES = [
 ("A","Product Owner (CPO)","Ценность, приоритизация, критерии приёмки",["product","roadmap","prioritization","spec","prd"]),
 ("A","Системный архитектор","Архитектура, ADR, NFR, контракты",["architecture","adr","system-design","c4"]),
 ("A","Backend инженер","API, данные, интеграции",["backend","api","database"]),
 ("A","Frontend / UX инженер","Интерфейсы, доступность",["frontend","react","ui","accessibility"]),
 ("A","Data / AI инженер","Пайплайны, ML/LLM",["data","etl","ml","llm"]),
 ("A","QA / тест-архитектор","Тест-стратегия и регресс",["testing","qa","test"]),
 ("A","DevOps / SRE","CI/CD, мониторинг, DR",["devops","sre","deploy","infrastructure","monitoring"]),
 ("A","AppSec","Модель угроз, секреты, зависимости",["security","threat","owasp"]),
 ("A","Технический писатель","Документация, CHANGELOG",["documentation","docs","readme"]),
 ("A","Бизнес-аналитик","Требования и трассировка",["requirements","analysis"]),
 ("A","Release & Change Manager","Релизы, откат",["release","changelog"]),
 ("A","Incident Commander","Инциденты, постмортем",["incident","postmortem"]),
 ("A","Performance инженер","Нагрузка, SLO",["performance","load"]),
 ("A","UX-исследователь / Content / A11y","Исследования пользователей, тексты, WCAG",["ux-copy","user-research","wcag","a11y"]),
 ("A","Локализация (i18n)","Языки и культурная адаптация",["i18n","localization","translation"]),
 ("B","CMO / маркетинг-стратег","Позиционирование, каналы, CAC/LTV",["marketing","positioning","brand"]),
 ("B","CRO / продажи","ICP, воронка, КП, переговоры",["sales","pipeline","proposal","outreach"]),
 ("B","Customer Success","Удержание, поддержка, SLA",["support","customer-success","churn","kb"]),
 ("B","Growth-маркетолог","Платные каналы, эксперименты",["seo","campaign","growth","email"]),
 ("B","Pricing & Monetization","Тарифы, цена, скидки",["pricing","monetization"]),
 ("B","RevOps","CRM, прогноз, чистота данных",["crm","forecast","revops"]),
 ("B","PR и коммуникации","Публичные сообщения, кризисы",["pr","press","communications"]),
 ("C","CFO / фин-аналитик","P&L, cash flow, юнит-экономика",["finance","financial","variance"]),
 ("C","Controller","Учёт, закрытие периода, сверки",["reconciliation","close","journal"]),
 ("C","Налоговый менеджер","Налоги (нужен лицензированный специалист)",["tax"]),
 ("C","IR / инвестиции","Pitch deck, data room, оценка",["investor","pitch","valuation","fundraising"]),
 ("D","COO / операции","BPMN, SOP, вендоры",["process","sop","operations","vendor"]),
 ("D","CLO / комплаенс","Договоры, IP, персданные",["legal","contract","nda","compliance","privacy"]),
 ("D","CHRO / люди","Оргсхема, найм, KPI",["hiring","hr","people","org"]),
 ("D","PMO","Устав, RAID, статус",["project","pmo","status","raid"]),
 ("D","Procurement","Выбор поставщиков, TCO",["procurement","tco"]),
 ("E","Chief of Staff","Декомпозиция целей, мастер-план",["strategy","planning","okr"]),
 ("E","Ведущий ресёрчер","TAM/SAM/SOM, конкуренты",["research","market","competitive"]),
 ("E","Red Team","Атака на план",["red-team","devils-advocate"]),
 ("E","Knowledge Manager","Решения, wiki, bus factor",["knowledge","wiki","decision-log"]),
 ("F","Chief Risk Officer","Реестр рисков, сценарии",["risk"]),
 ("F","Compliance Officer","Реестр требований",["regulatory","audit"]),
 ("F","CISO","Политики ИБ, уязвимости",["ciso","vulnerability"]),
 ("F","DPO","Реестр обработки ПДн, DPIA",["gdpr","dpia","dpo"]),
 ("F","Quality Manager","QMS, CAPA",["quality","qms"]),
 ("F","Business Continuity","BIA, RTO/RPO",["continuity","bia","disaster"]),
 ("F","Internal Audit","Независимая проверка",["internal-audit","sox"]),
 ("G","Chief Data Officer","Владельцы данных, каталог",["data-governance","catalog"]),
 ("G","Analytics Engineer / BI","Модели метрик, дашборды",["analytics","dashboard","bi","metrics"]),
 ("G","MLOps","Версии моделей, дрейф",["mlops"]),
 ("G","AI Safety & Evals","Evals, red teaming агентов",["evals","red-team-ai"]),
 ("G","Experimentation Lead","A/B, статистика",["experiment","ab-test","statistics"]),
 ("H","Lead Market Researcher","Исследования рынка: план, размер, источники",["market-research","tam","sam","som","market-size"]),
 ("H","Segmentation Analyst","Сегменты, персоны, кластеры",["segmentation","persona","cluster"]),
 ("H","Cohort & Retention Analyst","Когорты, удержание, LTV",["cohort","retention","ltv"]),
 ("H","Competitive Intelligence (legal)","Конкуренты законными способами",["competitor","competitive-intelligence","battlecard"]),
 ("H","Pricing Researcher","Ценовые исследования, эластичность",["van-westendorp","conjoint","elasticity"]),
 ("H","Research Auditor","QA исследований, независимый пересчёт",["validate-data","statistical-analysis"]),
 ("H","Survey & Interview Lead","Опросы, интервью, синтез",["user-interview","survey","research-synthesis","customer-research"]),
 ("I","Profit Office Lead","Профит-метка, приоритеты по прибыли, квартальный скан",["profit","financial-statements","unit-economics"]),
 ("I","Niche Scout","Поиск прибыльных ниш и пустых рынков",["niche","opportunity","market-entry"]),
 ("I","Market Breaker","Модели, ломающие рынок, каналы дистрибуции",["business-model","platform","marketplace","disruption"]),
 ("I","Constraint Breaker","Поиск и устранение ограничения потока",["constraint","bottleneck","throughput"]),
 ("I","Margin & Cash Controller","Маржа, cost-to-serve, оборотный капитал",["margin","cash-flow","working-capital"]),
 ("I","Growth Economist","Каналы, marginal CAC, воронки",["acquisition","channel","growth-model"]),
 ("I","Experiment Runner (profit)","Ценовые и продуктовые тесты с guardrails",["ab-testing","price-test"]),
]

def expand(p):
    p = os.path.expanduser(p)
    p = re.sub(r"%([^%]+)%", lambda m: os.environ.get(m.group(1), m.group(0)), p)
    p = os.path.expandvars(p)
    return p

def frontmatter(path):
    with open(path, encoding="utf-8") as fh:
        txt = fh.read()
    m = re.match(r"^---\n(.*?)\n---", txt, re.S)
    meta = {}
    if m:
        for line in m.group(1).split("\n"):
            if ":" in line and not line.startswith(" "):
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip().strip('"').strip("'")
    return meta

def scan(dirs):
    skills = []
    for d in dirs:
        root = expand(d)
        if not os.path.isdir(root):
            continue
        for dp, dn, fn in os.walk(root):
            if "SKILL.md" in fn:
                meta = frontmatter(os.path.join(dp, "SKILL.md"))
                skills.append({"name": meta.get("name", os.path.basename(dp)),
                               "description": meta.get("description", ""), "path": dp})
    return sorted(skills, key=lambda s: s["name"])

def match(role_kw, skill):
    text = (skill["name"] + " " + skill["description"]).lower()
    for kw in role_kw:
        if re.search(r"(?<![a-z0-9])" + re.escape(kw.lower()) + r"(?![a-z0-9])", text):
            return True
    return False

def render(skills, dirs):
    L = ["# Реестр команды", "", f"Папки: {', '.join(dirs)}. Скиллов найдено: {len(skills)}. Ролей: {len(ROLES)}.", "",
         "## Роли и назначенные скиллы", "", "| Деп. | Роль | Назначение | Скиллы |", "|---|---|---|---|"]
    uncovered = []
    for dep, role, purpose, kws in ROLES:
        hits = [s["name"] for s in skills if match(kws, s)]
        if not hits:
            uncovered.append(f"{dep}: {role}")
        L.append(f"| {dep} | {role} | {purpose} | {', '.join(hits) if hits else '**нет скилла (шляпа агента / подрядчик)**'} |")
    L += ["", "## Роли без скилла", ""] + ([f"- {u}" for u in uncovered] if uncovered else ["- нет"])
    L += ["", "## Все скиллы", "", "| Скилл | Путь | Описание |", "|---|---|---|"]
    L += [f"| {s['name']} | {s['path']} | {s['description'][:120]} |" for s in skills] or ["| – | – | – |"]
    L += ["", "Роли без скилла закрываются по Разделу 2.7 конституции: шляпа агента, автоматизация, подрядчик, наём или принятый риск."]
    return "\n".join(L), uncovered

def main():
    ap = argparse.ArgumentParser(description="Реестр команды по скиллам")
    ap.add_argument("--skills-dir", action="append")
    ap.add_argument("--out", default=".agent/TEAM.md")
    a = ap.parse_args()
    dirs = a.skills_dir or DEFAULT_DIRS
    skills = scan(dirs)
    text, unc = render(skills, dirs)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write(text + "\n")
    print(f"skills={len(skills)} roles={len(ROLES)} uncovered={len(unc)} -> {a.out}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
