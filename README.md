# Founder Copilot (v7.1)

### −95.4% tokens vs smart `grep+top-3` (−99.7% vs raw scan). 5/5 recall. 0 dependencies.

[![CI](https://github.com/Abylaiski/founder-copilot/actions/workflows/ci.yml/badge.svg)](https://github.com/Abylaiski/founder-copilot/actions/workflows/ci.yml)
[![Tests: 86 passing](https://img.shields.io/badge/Tests-86%20passing-brightgreen.svg)](tests/)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-0%20(Python%20stdlib)-brightgreen.svg)]()
[![Skills.sh Compatible](https://img.shields.io/badge/Skills.sh-compatible-success.svg)](https://www.skills.sh/abylaiski/founder-copilot/founder-copilot)
[![Release: v7.1.0](https://img.shields.io/badge/Release-v7.1.0-blueviolet.svg)](https://github.com/Abylaiski/founder-copilot/releases/tag/v7.1.0)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

![Founder Copilot v6.0 Reproducible Benchmark and Token Savings](assets/benchmark-hero.jpg)

---

## Why I Built This

I audited the top 10 AI agent skills on GitHub (300k+ stars). One famous YC framework burned **7.4x-11x more API tokens** on simple tasks; another dumped **346 skills** into context; meanwhile my own agent was hallucinating unit economics in prose and sending robotic corporate memos in Telegram.

So I built a **zero-dependency Fractional C-Suite & Engineering OS in pure Python 3 stdlib**: a Shallow Hierarchical DAG router (`cfo`/`cto`/`cpo`/`cmo`/`clo`/`ops` + 1-hop cross-edges, 0 always-on tokens), a local BM25 + PageRank 2nd Brain that budgets context *before* the LLM sees it, **27 deterministic calculators** (finance, pricing, cohorts, DD, IRR, security scan, AST code health, SLO error budgets, safe project skill installer, token savings), and a RU/EN/Chat/UI Anti-Slop linter. No `pip install`. No API keys. No telemetry.

---

## Quick Install (10 seconds)

```bash
# Install the full Fractional C-Suite OS via skills.sh
npx skills add Abylaiski/founder-copilot -y

# Measure how many tokens and $/month it saves on YOUR own repo
python3 scripts/savings.py --repo . --turns-per-day 40 --model claude-opus
```

Or install individual focused entry skills (`skills/`):

```bash
npx skills add Abylaiski/founder-copilot@fc-ceo-review -y
npx skills add Abylaiski/founder-copilot@fc-arch-review -y
npx skills add Abylaiski/founder-copilot@fc-unit-econ -y
npx skills add Abylaiski/founder-copilot@fc-gtm-pricing -y
npx skills add Abylaiski/founder-copilot@fc-anti-slop -y
npx skills add Abylaiski/founder-copilot@fc-brain -y
npx skills add Abylaiski/founder-copilot@fc-investor-dd -y
```

Or clone directly into your global orchestrator skills folder:

```bash
git clone https://github.com/Abylaiski/founder-copilot.git ~/.agents/skills/founder-copilot
```

Claude Code Marketplace manifests are included at `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json`.

---

## Reproducible Benchmark (`benchmarks/run_benchmark.py`)

Run locally on this **real 55-file repository** (overlapping vocabulary, zero synthetic filler) in `< 0.5 seconds` with zero API keys (`python3 benchmarks/run_benchmark.py`):

| Dimension | Measured Result | Why It Matters |
|---|---|---|
| **2nd Brain vs Smart `grep + top-3 files`** (5 real queries, 5/5 recall) | **-95.4% tokens** (`7,756 -> 356`) | Realistic comparison against modern grep-equipped agents (no strawman) |
| **2nd Brain vs `grep + read all matches`** | **-97.4% tokens** (`13,482 -> 356`) | Avoids dumping every file mentioning a shared keyword |
| **2nd Brain vs Raw Full-Repo Scan** (55 files) | **-99.7% tokens** (`129,406 -> 356`) | Worst-case ceiling comparison |
| **Deterministic CFO / DD Math** | **100% accuracy** (Newton-Raphson IRR + 9 Red Flags) | Zero LLM arithmetic hallucinations on TAM, cohorts, runway, or IRR |
| **Anti-Slop Precision** (RU / EN / Work Chat / UI) | **6/6 (100%)** labeled fixtures | Catches em-dashes, robo chat openers, memo-in-chat, and UI gradient slop |
| **Core Prompt Footprint** | `SKILL.md`: **57 lines** - `AGENTS.md`: **163 lines** | 3-Tier Router prevents 7-11x token bloat on simple tasks |

> Note: 2nd Brain savings come from **pre-context deterministic budgeting** (`--max-chars 1800` after local BM25 + PageRank retrieval) so the model receives exact file pointers + 1-line summaries before deciding which 1 file to open.

---

## How `founder-copilot` Compares

| Capability | `founder-copilot` (v7.0) | `gstack` | `ponytail` | `graphify` | `ECC` / mega-packs |
|---|---|---|---|---|---|
| **Fractional C-Suite & Engineering OS** | **27 stdlib calculators** (CFO/CTO/CLO/DD/SLO/Sec) | Review prompts only | Coding only | Code graph only | Prompt packs / Node deps |
| **Zero External Dependencies** | **100% Python stdlib** (0 telemetry) | Bun + Node.js | Node + Band hooks | `tree-sitter` + `uvx` | Heavy `node_modules` |
| **2nd Brain Knowledge Graph** | **Decisions + Code AST + SHA-256 + `affected`** | None | None | Code AST + PDF | Session hooks |
| **Anti-Slop (RU / EN / Chat / UI)** | **Deterministic linter + `--fix`** | None | Code brevity only | None | None |
| **Fast-Path Overhead Guard** | **3-Tier Router + 7-Step Decision Ladder** | Heavy (7-11x on simple tasks) | Strong | Graph-guided | High context load |

---

## Try It Right Away (CLI Examples)

```bash
# 1. Measure real monthly token & USD savings on your own repo
python3 scripts/savings.py --repo . --model claude-opus

# 2. Ingest a repo (Python AST + Markdown) and query your 2nd Brain with a strict char budget
python3 scripts/memory_graph.py ingest --path .
python3 scripts/memory_graph.py helicopter --max-chars 1800
python3 scripts/memory_graph.py affected --node pricing-v2 --hops 3

# 3. Run Monte Carlo TAM/SAM/SOM with P10/P50/P90 confidence bands
python3 scripts/market_size.py --config assets/market-model-example.json

# 4. Audit & auto-clean a Telegram/Slack DM draft before sending
python3 scripts/anti_slop_audit.py --text "Привет — вот «файл»" --profile chat --fix --json
```

---

## Included Tooling (27 Zero-Dependency Scripts)

| Script | Purpose | Command |
|---|---|---|
| `memory_graph.py` | Agent 2nd Brain v3.1: BM25 + PageRank, AST `capsule`, offline `dream`, God Nodes, provenance, `affected`, `path`, stdlib `ingest` | `python3 scripts/memory_graph.py helicopter` |
| `savings.py` | Token & API cost savings calculator on any local repo (`--repo .`) vs `smart grep+top-3` | `python3 scripts/savings.py --repo .` |
| `skill_router.py` | 2-stage BM25 skill & tool orchestrator with collision guard, description bloat audit & token budget | `python3 scripts/skill_router.py route --q "<task>"` |
| `anti_slop_audit.py` | Anti-Slop linter for RU/EN prose, Work Chat/DM (`--profile chat --fix`), office docs (`--profile doc`), and UI | `python3 scripts/anti_slop_audit.py --file <path>` |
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
| `gap_audit.py` | Skill integrity self-audit verifying paths, versions, script counts, and E-codes | `python3 scripts/gap_audit.py --root .` |
| `scratch_cleanup.py` | Safe temporary scratchpad cleanup utility | `python3 scripts/scratch_cleanup.py --root <dir> --apply` |

---

## Verification & Testing

```bash
python3 -m unittest discover -s tests -v
python3 scripts/gap_audit.py --root .
python3 benchmarks/run_benchmark.py
```

All 86 unit tests run in ~4 seconds with zero external dependencies.

---

## Author & License

* **Author:** Abylai B. ([GitHub](https://github.com/Abylaiski) | [LinkedIn](https://www.linkedin.com/in/abylaibakhtiyarov/))
* **License:** MIT - see [LICENSE](LICENSE). If `founder-copilot` saved you tokens or caught a bad decision, consider starring the repo.
