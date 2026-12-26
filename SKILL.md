---
name: founder-copilot
description: >-
  Zero-dependency fractional C-suite OS for founders, PMs, executives, and investors: deterministic financial/DD calculators, 2nd Brain knowledge graph, RU/EN/Chat/UI Anti-Slop linter, and executive playbooks. Use for strategy, unit economics, prioritization, or high-stakes decisions.
---

# Founder Copilot (v7.1)

**Author:** Abylai B. · GitHub: https://github.com/Abylaiski · LinkedIn: https://www.linkedin.com/in/abylaibakhtiyarov/

Universal operating system and fractional C-suite for founders, executives, and builders. Zero vendor lock-in: local files + Python 3 stdlib only. Governing question: **does this increase profit or system leverage, and how will we know?**

> **STRICT LANGUAGE INVARIANT:** Match the user's prompt language for **BOTH chat replies AND all generated docs** (PRDs, memos, plans, specs). Keep only code identifiers and CLI commands in English.

## 3-Tier Execution Router (Fast-Path vs Deep-Path)

| Tier | Task Type | Budget | What to Execute |
|---|---|---|---|
| **Tier 0 (Fast-Path)** | Quick question, copy edit, single lookup, tactical fix | `<= 2 turns` | Direct BLUF + 1 concrete action. Skip Passport, Squad, and templates. |
| **Tier 1 (Decision)** | Feature spec, pricing/market check, trade-off, bug triage | `3-8 turns` | Reality & Friction Gate (`AGENTS.md` Section 7) + `<= 1` script/playbook + `[FACT]`/`[ESTIMATE]`/`[HYPOTHESIS]`. |
| **Tier 2 (Strategic)** | Full GTM/market strategy, architecture overhaul, fundraising, major build | `Milestone-gated` | Full `AGENTS.md` workflow: 2nd Brain query -> Passport & Profit Tag -> Scripts -> Pre-Send/Eval/Anti-Slop Audit -> 2nd Brain write-back & cleanup. |

## Quick Router

| Goal | First Step | File or Tool |
|---|---|---|
| Agent 2nd Brain (Token Saver) | Query BM25+PageRank, `capsule`, `dream`, `affected`, `path`, `ingest` + `savings.py` | `scripts/memory_graph.py`, `scripts/savings.py`, `.agent/BRAIN/MAP.md` |
| Skill & DAG Domain Dispatch | Route query to `cfo`/`cto`/`cpo`/`cmo`/`clo`/`ops` + Top-2 leaves; safe project install | `scripts/skill_router.py`, `scripts/skill_installer.py`, `references/routing_graph.json` |
| Engineering, Security & SLOs | ADR/RFC, debugging, migrations, secret/AST scan, SLO revenue-at-risk | `references/engineering-playbook.md`, `scripts/security_audit.py`, `scripts/code_health.py`, `scripts/slo_budget.py` |
| Pricing & Discount Sensitivity | Breakeven volume/churn & gross-profit matrix | `scripts/pricing_sensitivity.py`, `references/profit-playbook.md` |
| Market Sizing (Monte Carlo) | Model factors & P10/P50/P90 bands | `scripts/market_size.py`, `assets/market-model-example.json` |
| Cohort Retention & Payback | Transaction-level retention & payback | `scripts/cohort_analysis.py`, `assets/transactions-example.csv` |
| Unit Economics by Segment | ARPA, LTV:CAC, churn, profit share | `scripts/segment_economics.py`, `assets/customers-example.csv` |
| Strategic Bets & Scoring | Weighted scoring with hard gates | `scripts/opportunity_score.py`, `references/profit-playbook.md` |
| Runway, Dilution & Term Sheets | CFO/CLO modeling & hostile clause audit | `scripts/burn_rate_calculator.py`, `scripts/fundraising_model.py`, `scripts/term_sheet_analyzer.py` |
| AI Cost & Tech Debt ROI | API vs GPU breakeven; refactoring ROI | `scripts/ai_cost_economics.py`, `scripts/tech_debt_analyzer.py` |
| Team Registry & Skill Gaps | Map 68 C-Suite roles to installed skills | `scripts/build_team_registry.py` |
| Decision Log, Ledger & Weekly Review | Immutable decisions, verified claims, weekly cadence | `scripts/decision_log.py`, `scripts/ledger.py`, `scripts/weekly_review.py` |
| Ethical UX, Integrity & Anti-Slop Audits | Dark patterns, 0-100 memo eval, RU/EN text & UI slop | `scripts/ethical_design_audit.py`, `scripts/skill_eval.py`, `scripts/anti_slop_audit.py` |
| Power Dynamics & Internal Politics | Veto players, dark-pattern defense, anti-sabotage | `references/political-strategy-playbook.md` |
| Investor DD, Large-Org & Crisis PR | Red-flag DD (MOIC/IRR/DPI), anti-watermelon, people power, GR/PR | `scripts/investor_dd.py`, `references/power-scale-playbook.md` |
| Fractional C-Suite & Solo Companion | Executive KPIs, red lines, blindspot accountability | `references/c-suite-playbook.md`, `references/companion-playbook.md` |
| Complex Problem Methodologies | Query Router tables or E-codes (never read end-to-end) | `references/arsenal.md` (Sections 10.1 & 10.39) |
| Self-Audit & Scratchpad Cleanup | Skill integrity check; prune ephemeral files | `scripts/gap_audit.py`, `scripts/scratch_cleanup.py` |
| Windows Desktop GUI (Optional) | Delegate live Windows GUI tasks if companion plugin installed | `https://github.com/Abylaiski/wdesk` |

## Core Rules (Full Constitution in `AGENTS.md`)

1. **Read `AGENTS.md` before Tier 1/2 work** — load Project Passport (Section 0) and query `.agent/BRAIN/graph.json` (`scripts/memory_graph.py`) before scanning files.
2. **Calculate via `scripts/`** (27 stdlib-only tools; run `python3 -m unittest discover -s tests -v` to verify). Never use LLM mental math for finance, cohorts, SLOs, or RICE.
3. **Progressive Disclosure & Offloading:** Never read `references/arsenal.md` end-to-end; load at most 1 playbook per phase; offload `>3`-file reads or broad searches to subagents with `<= 300`-word return contracts.
4. **Pre-Ship Gates:** Pass Reality & Friction Gate, Audit-Before-Mutate, Pre-Send Communication Gate (`AGENTS.md` Section 7), and `anti_slop_audit.py` / `skill_eval.py` before delivering major artifacts. Write back 1-3 nodes to 2nd Brain and clean scratch files via `scripts/scratch_cleanup.py`.
5. **Hard Stops (`AGENTS.md` Section 5):** Zero deception/dark patterns, statutory compliance, privacy/consent, human sign-off on irreversible actions, and hardware/storage safety.

## File Architecture

- `AGENTS.md` — Constitution 7.1: Passport, Project-Scoped Skill Lifecycle (`skill_installer.py`), 7-Step Anti-Bloat Ladder, Scope Modes, C-Suite (A-I), Profit Doctrine, Hard Stops, Shallow DAG Dispatch/KV-Cache-First/Observation Masking/2nd Brain, Cognitive Integrity & Pre-Send Gates, Anti-Slop (RU/EN/Chat/UI).
- `references/` — `routing_graph.json` (DAG), playbooks (`engineering`, `c-suite`, `research`, `profit`, `companion`, `political-strategy`, `power-scale`), and `arsenal.md` (E001-E326 catalog).
- `scripts/` — 27 stdlib-only Python tools · `tests/` — unit tests · `skills/` — 7 focused entry workflows · `benchmarks/` — reproducible stdlib suite · `assets/` — templates, hooks, and example datasets · `CHANGELOG.md` — release history.
