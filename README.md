# Founder Copilot (v7.2)

### -95.8% tokens vs smart `grep+top-3` (-99.8% vs raw scan). 5/5 recall. 27 Python stdlib tools.

[![CI](https://github.com/Abylaiski/founder-copilot/actions/workflows/ci.yml/badge.svg)](https://github.com/Abylaiski/founder-copilot/actions/workflows/ci.yml)
[![Tests: 87 passing](https://img.shields.io/badge/Tests-87%20passing-brightgreen.svg)](tests/)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-0%20(Python%20stdlib)-brightgreen.svg)]()
[![Skills.sh Compatible](https://img.shields.io/badge/Skills.sh-compatible-success.svg)](https://www.skills.sh/abylaiski/founder-copilot/founder-copilot)
[![Release: v7.2.0](https://img.shields.io/badge/Release-v7.2.0-blueviolet.svg)](https://github.com/Abylaiski/founder-copilot/releases/tag/v7.2.0)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

![Founder Copilot v7.2 Live Reproducible Benchmark and Token Savings](assets/benchmark-demo.svg)

---

## Why I Built This

I audited popular AI agent skills on GitHub and kept seeing the same failure modes: prompt packs that burned **7x-11x more tokens** on simple questions, bloated catalogs that injected hundreds of descriptions into every turn, mental math hallucinations in finance, and robotic corporate memos inside Telegram replies.

So I built a **zero-dependency Fractional C-Suite & Engineering OS in pure Python 3 stdlib**. It routes every task through a **Shallow Hierarchical DAG** (`cfo` / `cto` / `cpo` / `cmo` / `clo` / `ops` plus 1-hop cross-edges, adding zero always-on tokens), budgets context *before* the model reads files via a local BM25 + PageRank 2nd Brain, runs **27 deterministic calculators**, and catches AI artifacts across RU/EN prose, work chats, and frontend UI. Zero `pip install`, zero API keys, zero telemetry.

---

## Quick Install

```bash
# Install via skills.sh (root package)
npx skills add Abylaiski/founder-copilot -y

# Or clone directly into your global orchestrator folder
git clone https://github.com/Abylaiski/founder-copilot.git ~/.agents/skills/founder-copilot

# Measure real monthly token & USD savings on YOUR own repo
python3 scripts/savings.py --repo . --turns-per-day 40 --model claude-opus
```

Seven focused entry workflows live inside `skills/` (`fc-ceo-review`, `fc-arch-review`, `fc-unit-econ`, `fc-gtm-pricing`, `fc-anti-slop`, `fc-brain`, `fc-investor-dd`). Plugin manifests are included at `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json`.

> Note on `skills.sh` indexing: the root package (`abylaiski/founder-copilot@founder-copilot`) is live in `npx skills find`. Newly added `fc-*` sub-skills can be loaded directly from a cloned repo or after `skills.sh` re-indexes.

---

## Quick Start by Role

| Role | First Command | What You Get in Seconds |
|---|---|---|
| **Founder / CEO** | `python3 scripts/skill_router.py dispatch --q "roadmap pricing runway"` | Primary domain + cross-edge + exact scripts/playbook section |
| **CFO / Finance** | `python3 scripts/burn_rate_calculator.py --help` | Runway, dilution, cohorts, segment unit economics, pricing traps |
| **CTO / Staff Eng** | `python3 scripts/security_audit.py --root . && python3 scripts/code_health.py --root .` | Secret/SQL/exec scan, AST complexity, cycles, SLO revenue-at-risk |
| **CPO / PM** | `python3 scripts/market_size.py --config assets/market-model-example.json` | Monte Carlo P10/P50/P90 TAM/SAM/SOM, scored bets, ethical UX audit |
| **CMO / Comms** | `python3 scripts/anti_slop_audit.py --text "<draft>" --profile chat --fix` | Strips AI Unicode, robo openers, ticket IDs, dates, and parens in DMs |
| **CLO / Legal** | `python3 scripts/term_sheet_analyzer.py --help` | 0-100 founder-friendliness score and hostile clause flags |
| **Investor / DD** | `python3 scripts/investor_dd.py --help` | MOIC/TVPI/DPI/RVPI/IRR (Newton-Raphson) + 9 red-flag checks |

---

## Reproducible Benchmark (`benchmarks/run_benchmark.py`)

Run locally on this **real 65-file repository** in `< 0.5 seconds` with zero API keys:

| Check | Live Measured Result | Why It Matters |
|---|---|---|
| **2nd Brain vs Smart `grep + top-3`** (5 real queries, 5/5 recall) | **-95.8% tokens** (`8,380 -> 356`) | Fair baseline against grep-equipped agents (no strawman) |
| **2nd Brain vs `grep + read all matches`** | **-97.6% tokens** (`15,098 -> 356`) | Stops dumping every file sharing a common keyword |
| **2nd Brain vs Raw Full-Repo Scan** (65 files) | **-99.8% tokens** (`150,539 -> 356`) | Worst-case ceiling comparison |
| **CFO / DD Math Accuracy** | **IRR 0.2256 (exact), 9 red flags** in `0.1ms` | Eliminates LLM arithmetic hallucinations |
| **Anti-Slop (RU / EN / Chat / UI)** | **6/6 (100.0%)** in `2.0ms` | Catches Unicode slop, robo chat tone, ticket IDs, UI gradients |
| **DAG Dispatch (RU / EN)** | **4/4 (6 domains, 22 leaves)** in `1.91ms` | Scales to new capabilities with 0 always-on tokens |
| **Security Audit Scan** | **48 files, C=0 H=0 M=0 L=0** in `114.4ms` | Local pre-push guard against leaked keys and unsafe calls |
| **Core Prompt Footprint** | `SKILL.md`: **59 lines** \| `AGENTS.md`: **163 lines** | 3-Tier Router prevents bloat on fast tasks |

---

## How `founder-copilot` Compares

| Capability | `founder-copilot` (v7.2) | `gstack` | `ponytail` | `graphify` | `ECC` / mega-packs |
|---|---|---|---|---|---|
| **Business + Engineering OS** | **27 stdlib scripts** (CFO/CTO/CLO/DD/SLO/Sec) | Review prompts only | Coding only | Code graph only | Prompt packs / Node deps |
| **Zero External Dependencies** | **100% Python stdlib** | Bun + Node.js | Node + Band hooks | `tree-sitter` + `uvx` | Heavy `node_modules` |
| **Routing Architecture** | **Shallow DAG (6 domains, 22 leaves, 0 base tokens)** | Manual commands | Hook-based | Graph-guided | Large catalog load |
| **2nd Brain Knowledge Graph** | **BM25 + PageRank + AST `capsule` + `dream`** | None | None | Code AST + PDF | Session hooks |
| **Anti-Slop (RU / EN / Chat / UI)** | **Deterministic linter + `--fix`** | None | Code brevity only | None | None |

---

## Try It Right Away

```bash
# 1. Dispatch a cross-domain question to the right playbook section + scripts
python3 scripts/skill_router.py dispatch --q "postgres migration cloud cost before fundraising"

# 2. Measure real monthly token & USD savings on your repo
python3 scripts/savings.py --repo . --model claude-opus

# 3. Run security + code health checks before opening a PR
python3 scripts/security_audit.py --root .
python3 scripts/code_health.py --root . --top 5

# 4. Calculate SLO error budget and revenue at risk per hour of downtime
python3 scripts/slo_budget.py --slo 99.9 --downtime-min 18 --monthly-revenue 120000

# 5. Audit & clean a Telegram/Slack DM draft before sending
python3 scripts/anti_slop_audit.py --text "По DS-613 делаем фото (17.12) — ок?" --profile chat --fix
```

---

## Included Tooling (27 Zero-Dependency Scripts)

| Script | Purpose | Command |
|---|---|---|
| `skill_router.py` | Shallow DAG `dispatch` (6 domains, 22 leaves, cross-edges), BM25 tool router, description-bloat audit | `python3 scripts/skill_router.py dispatch --q "<task>"` |
| `skill_installer.py` | Safe `npx skills` wrapper (`find`, project-only `install -p -y` with `--approve` + auto security scan, `remove`) | `python3 scripts/skill_installer.py find --q "pricing"` |
| `memory_graph.py` | Agent 2nd Brain: BM25 + PageRank, AST `capsule`, offline `dream`, `affected`, `path`, stdlib `ingest` | `python3 scripts/memory_graph.py helicopter` |
| `savings.py` | Token & API cost savings calculator on any local repo vs `smart grep+top-3` | `python3 scripts/savings.py --repo .` |
| `security_audit.py` | Static scanner for hardcoded secrets, `eval`/`exec`/`shell=True`/`pickle`, unsafe SQL, `.gitignore` hygiene | `python3 scripts/security_audit.py --root .` |
| `code_health.py` | Python AST LOC hotspots, cyclomatic complexity, circular imports, `TODO`/`FIXME`/`shortcut:` markers | `python3 scripts/code_health.py --root .` |
| `slo_budget.py` | SLO error budgets, burn-rate alerts, MTTR, and downtime revenue-at-risk (CTO-CFO bridge) | `python3 scripts/slo_budget.py --slo 99.9 --downtime-min 18` |
| `pricing_sensitivity.py` | Discount trap & price-hike breakeven volume/gross-profit matrix (CFO-CMO bridge) | `python3 scripts/pricing_sensitivity.py --price 100 --cogs 25` |
| `anti_slop_audit.py` | Anti-Slop linter for RU/EN prose, Work Chat/DM (ticket IDs, parens, inline dates, robo tone), docs, and UI | `python3 scripts/anti_slop_audit.py --file <path>` |
| `skill_eval.py` | Closed-loop Cognitive Integrity evaluator (0-100 score for strategic docs) | `python3 scripts/skill_eval.py --doc <memo.md>` |
| `market_size.py` | TAM/SAM/SOM Monte Carlo model with P10/P50/P90 bands and capacity caps | `python3 scripts/market_size.py --config <model.json>` |
| `cohort_analysis.py` | Transaction-level logo & net revenue retention, payback period | `python3 scripts/cohort_analysis.py --input <tx.csv>` |
| `segment_economics.py` | Unit economics, CAC, LTV, and profit share by customer segment | `python3 scripts/segment_economics.py --input <customers.csv>` |
| `opportunity_score.py` | Multi-criteria scoring with hard gates and rank stability | `python3 scripts/opportunity_score.py --input <opps.json>` |
| `burn_rate_calculator.py` | Base/bull/bear runway, hiring-plan burn, and zero-cash date | `python3 scripts/burn_rate_calculator.py --help` |
| `fundraising_model.py` | Cap table dilution, multi-round scenarios, option pool shuffle | `python3 scripts/fundraising_model.py --help` |
| `term_sheet_analyzer.py` | 0-100 founder-friendliness score and hostile clause flags | `python3 scripts/term_sheet_analyzer.py --help` |
| `investor_dd.py` | Investor Red-Flag Due Diligence (0-100 score) & MOIC/TVPI/DPI/IRR | `python3 scripts/investor_dd.py --input <deal.json>` |
| `ai_cost_economics.py` | LLM API vs self-hosted GPU breakeven economics | `python3 scripts/ai_cost_economics.py --help` |
| `tech_debt_analyzer.py` | Tech debt velocity drag & refactoring ROI prioritization | `python3 scripts/tech_debt_analyzer.py --help` |
| `ethical_design_audit.py` | Customer journey audit against dark patterns & drip pricing | `python3 scripts/ethical_design_audit.py --input <journey.json>` |
| `build_team_registry.py` | Maps 68 C-Suite & specialist roles to installed skills | `python3 scripts/build_team_registry.py --skills-dir ~/.agents/skills` |
| `decision_log.py` | Immutable CSV decision log with review triggers | `python3 scripts/decision_log.py add ...` |
| `ledger.py` | Source-of-truth claim & metrics registry with freshness checks | `python3 scripts/ledger.py check` |
| `weekly_review.py` | One-page weekly executive review from decisions & ledger | `python3 scripts/weekly_review.py` |
| `gap_audit.py` | Integrity audit verifying paths, versions, plugin manifests, DAG edges, and script counts | `python3 scripts/gap_audit.py --root .` |
| `scratch_cleanup.py` | Safe temporary scratchpad cleanup utility | `python3 scripts/scratch_cleanup.py --root <dir> --apply` |

---

## Verification & Testing

```bash
python3 -m unittest discover -s tests -v
python3 scripts/gap_audit.py --root .
python3 scripts/security_audit.py --root .
python3 benchmarks/run_benchmark.py
```

All 87 unit tests run in ~5 seconds with zero external dependencies.

---

## Author & License

* **Author:** Abylai B. ([GitHub](https://github.com/Abylaiski) | [LinkedIn](https://www.linkedin.com/in/abylaibakhtiyarov/))
* **License:** MIT - see [LICENSE](LICENSE). If `founder-copilot` saved you tokens or caught a bad decision, consider starring the repo.
