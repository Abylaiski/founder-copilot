# Founder Copilot (v5.11)

[![GitHub Stars](https://img.shields.io/github/stars/Abylaiski/founder-copilot?style=social)](https://github.com/Abylaiski/founder-copilot/stargazers)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-0%20(Python%20stdlib)-brightgreen.svg)]()
[![Tests: 63 passing](https://img.shields.io/badge/Tests-63%20passing-brightgreen.svg)]()
[![Skills.sh Compatible](https://img.shields.io/badge/Skills.sh-compatible-success.svg)](https://www.skills.sh/abylaiski/founder-copilot/founder-copilot)
[![Release: v5.11.0](https://img.shields.io/badge/Release-v5.11.0-blueviolet.svg)](https://github.com/Abylaiski/founder-copilot/releases/tag/v5.11.0)

**A zero-dependency executive operating system and agent skill (`SKILL.md`) for founders, executives, and engineers.**  
Works out of the box with Claude Code, Cursor, Codex, Antigravity, and any `skills.sh`-compatible agent across any industry or regulatory environment.

---

## Why `founder-copilot`?

| Generic AI Prompting | `founder-copilot` (v5.10) |
|---|---|
| Re-reads 40 files every turn and blows up context limits | **Agent 2nd Brain (`memory_graph.py`)**: BM25 + Personalized PageRank knowledge graph with SHA-256 source-file staleness detection |
| Hallucinates TAM/SAM/SOM, burn rate, and RICE scores in prose | **20 deterministic Python stdlib scripts**: Monte Carlo market sizing, cohort retention, cap table dilution, term sheet audit, tech debt ROI |
| Produces sycophantic, generic LLM prose and cookie-cutter UI | **Deterministic Anti-Slop (`anti_slop_audit.py`) & Eval (`skill_eval.py`)**: catches RU/EN AI cliches, low burstiness, non-keyboard Unicode, and UI slop |
| Loads 50+ conflicting global skills into every chat | **2-Stage Skill Router (`skill_router.py`)**: BM25 routing with collision suppression, token budgets, and project-scoped `npx skills` lifecycle |

---

## Quick Install (10 seconds)

Install via `skills.sh` CLI:

```bash
npx skills add Abylaiski/founder-copilot -y
```

Or clone directly into your global orchestrator skills folder:

```bash
git clone https://github.com/Abylaiski/founder-copilot.git ~/.agents/skills/founder-copilot
```

No `pip install`. No API keys. No vendor lock-in. Runs on pure Python 3 standard library.

---

## Try It Right Away (CLI Examples)

```bash
# 1. Query your project's 2nd Brain before scanning files
python3 scripts/memory_graph.py query --q "pricing sla" --hops 2

# 2. Run Monte Carlo TAM/SAM/SOM with P10/P50/P90 confidence bands
python3 scripts/market_size.py --config assets/market-model-example.json

# 3. Audit any memo, post, or frontend file for AI slop (and auto-clean non-keyboard Unicode)
python3 scripts/anti_slop_audit.py --file draft.md --fix

# 4. Route a task to Top-2 non-overlapping skills within a strict token budget
python3 scripts/skill_router.py index --skills-dir ~/.agents/skills
python3 scripts/skill_router.py route --q "unit economics cohorts" --top 2
```

---

## Core Architecture

- **3-Tier Execution Router:** Tier 0 fast-path (`<= 2 turns`), Tier 1 decision (`3-8 turns`), Tier 2 strategic workflow - zero heavy ceremony on simple questions.
- **Fractional C-Suite (Departments A-I):** 68 executive and specialist roles mapped to local skills via `scripts/build_team_registry.py`.
- **Cognitive Integrity & Backbone (`AGENTS.md`):** Reality & Friction Gate, Burden-of-Proof (`E320`), Anti-Sycophancy, Pre-Send Communication Gate, Audit-Before-Mutate, and Hard Ethical/Hardware Stops.
- **Playbooks (`references/`):** Fractional C-Suite, Research, Profit & Asset-Light Growth, Solo Founder Companion, Political Strategy & Anti-Sabotage, plus 326 methodologies in `arsenal.md` (loaded lazily via routers).

---

## Included Tooling (21 Zero-Dependency Scripts)

| Script | Purpose | Command |
|---|---|---|
| `memory_graph.py` | Agent 2nd Brain: BM25 + PageRank honeycomb graph & SHA-256 staleness guard | `python3 scripts/memory_graph.py query --q "<topic>"` |
| `skill_router.py` | 2-stage BM25 skill & tool orchestrator with collision guard & token budget | `python3 scripts/skill_router.py route --q "<task>"` |
| `anti_slop_audit.py` | Anti-Slop linter for RU/EN prose (burstiness, cliches, keyboard Unicode `--fix`) & UI | `python3 scripts/anti_slop_audit.py --file <path>` |
| `skill_eval.py` | Closed-loop Cognitive Integrity evaluator (0-100 score for strategic docs) | `python3 scripts/skill_eval.py --doc <memo.md>` |
| `market_size.py` | TAM/SAM/SOM Monte Carlo model with sensitivity & capacity caps | `python3 scripts/market_size.py --config <model.json>` |
| `cohort_analysis.py` | Transaction-level logo & net revenue retention, payback period | `python3 scripts/cohort_analysis.py --input <tx.csv>` |
| `segment_economics.py` | Unit economics, CAC, LTV, and profit share by customer segment | `python3 scripts/segment_economics.py --input <customers.csv>` |
| `opportunity_score.py` | Multi-criteria scoring with hard gates and rank stability | `python3 scripts/opportunity_score.py --input <opps.json>` |
| `burn_rate_calculator.py` | Base/bull/bear runway, hiring-plan burn, and zero-cash date (CFO) | `python3 scripts/burn_rate_calculator.py --help` |
| `fundraising_model.py` | Cap table dilution, multi-round scenarios, option pool shuffle (CFO) | `python3 scripts/fundraising_model.py --help` |
| `term_sheet_analyzer.py` | 0-100 founder-friendliness score & hostile clause flags (CLO) | `python3 scripts/term_sheet_analyzer.py --help` |
| `investor_dd.py` | Investor Red-Flag Due Diligence (0-100 score) & MOIC/TVPI/DPI/IRR calculator | `python3 scripts/investor_dd.py --input deal.json` |
| `ai_cost_economics.py` | LLM API vs self-hosted GPU breakeven economics (CAIO) | `python3 scripts/ai_cost_economics.py --help` |
| `tech_debt_analyzer.py` | Tech debt velocity drag & refactoring ROI prioritization (CTO) | `python3 scripts/tech_debt_analyzer.py --help` |
| `ethical_design_audit.py` | Customer journey audit against dark patterns & drip pricing | `python3 scripts/ethical_design_audit.py --input <journey.json>` |
| `build_team_registry.py` | Maps 68 C-Suite & specialist roles to installed skills | `python3 scripts/build_team_registry.py --skills-dir ~/.agents/skills` |
| `decision_log.py` | Immutable CSV decision log with review triggers | `python3 scripts/decision_log.py add ...` |
| `ledger.py` | Source-of-truth claim & metrics registry with freshness checks | `python3 scripts/ledger.py check` |
| `weekly_review.py` | One-page weekly executive review from decisions & ledger | `python3 scripts/weekly_review.py` |
| `gap_audit.py` | Skill integrity self-audit verifying paths, versions, and E-codes | `python3 scripts/gap_audit.py --root .` |
| `scratch_cleanup.py` | Safe temporary scratchpad cleanup utility | `python3 scripts/scratch_cleanup.py --root <dir> --apply` |

---

## Companion Plugins (Optional Ecosystem)

`founder-copilot` stays cross-platform and zero-dependency by design. For OS-specific execution, pair it with optional standalone MCP plugins:

* **[windows-desktop-mcp](https://github.com/Abylaiski/windows-desktop-mcp)** - Local Windows desktop control MCP server & plugin (cached UIA, `Windows.Media.Ocr`, scan-code `SendInput`, `USER_CONTROL` abort, and click-through border overlay).

---

## Verification & Testing

```bash
python3 -m unittest discover -s tests -v
python3 scripts/gap_audit.py --root .
```

All 63 unit tests run in ~2.5 seconds with zero external dependencies.

---

## Author & License

* **Author:** Abylai B. ([GitHub](https://github.com/Abylaiski) | [LinkedIn](https://www.linkedin.com/in/abylaibakhtiyarov/))
* **License:** MIT - see [LICENSE](LICENSE). If `founder-copilot` saved you tokens or caught a bad decision, consider starring the repo.
