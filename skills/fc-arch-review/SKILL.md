---
name: fc-arch-review
description: >-
  Focused CTO and Staff Engineer review powered by Founder Copilot: ADR/RFC decisions, zero-downtime migrations, security/secret scans, AST code-health metrics, and SLO error budgets linked to revenue at risk.
---

# Founder Copilot: Architecture & Security Review (`fc-arch-review`)

Thin entry skill into `founder-copilot`. Read only the needed `#section` of `../../references/engineering-playbook.md` and match the user's language.

## Tools (Python 3 stdlib, 0 dependencies)
- **DAG Dispatch (auto-pick domain + cross-edge):** `python3 ../../scripts/skill_router.py dispatch --q "<task>"`
- **Security & Secret Hygiene Scan:** `python3 ../../scripts/security_audit.py --root .`
- **AST Code Health & Debt Hotspots:** `python3 ../../scripts/code_health.py --root .`
- **SLO Error Budget & Revenue at Risk:** `python3 ../../scripts/slo_budget.py --slo 99.9 --downtime-min 18 --monthly-revenue 120000`
- **Refactoring ROI:** `python3 ../../scripts/tech_debt_analyzer.py`

## Workflow
1. Check Type I vs Type II decision reversibility; write a 1-page ADR for Type I.
2. Run `security_audit.py` and `code_health.py` before proposing refactors or deploys.
3. Verify the Engineering Done-Contract (`engineering-playbook.md#done`): minimal diff, passing tests, rollback path, and 2-line Skip Receipt.
