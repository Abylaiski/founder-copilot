# Founder Copilot (v6.0)

[![GitHub Stars](https://img.shields.io/github/stars/Abylaiski/founder-copilot?style=social)](https://github.com/Abylaiski/founder-copilot/stargazers)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-0%20(Python%20stdlib)-brightgreen.svg)]()
[![Tests: 67 passing](https://img.shields.io/badge/Tests-67%20passing-brightgreen.svg)]()
[![Skills.sh Compatible](https://img.shields.io/badge/Skills.sh-compatible-success.svg)](https://www.skills.sh/abylaiski/founder-copilot/founder-copilot)
[![Release: v6.0.0](https://img.shields.io/badge/Release-v6.0.0-blueviolet.svg)](https://github.com/Abylaiski/founder-copilot/releases/tag/v6.0.0)

**Zero-dependency Fractional C-Suite OS and Agent 2nd Brain (`SKILL.md` + 21 Python stdlib tools).**  
Works out of the box with Claude Code, Cursor, Codex, Antigravity, and any `skills.sh`-compatible agent across SaaS, hardware, IoT, B2B/B2G, and regulated industries.

---

## Reproducible Benchmark (`benchmarks/run_benchmark.py`)

Run locally on this **real repository (53 files, overlapping vocabulary, zero synthetic filler)** in `< 0.5 seconds` with zero API keys (`python3 benchmarks/run_benchmark.py`):

| Dimension | Measured Result | Why It Matters |
|---|---|---|
| **2nd Brain vs Smart `grep + top-3 files`** (5 real queries, 5/5 recall) | **-95.4% tokens** (`7,755 -> 356`) | Realistic comparison against modern grep-equipped agents (no strawman) |
| **2nd Brain vs `grep + read all matches`** | **-97.4% tokens** (`13,566 -> 356`) | Avoids dumping every file mentioning a shared keyword |
| **2nd Brain vs Raw Full-Repo Scan** (53 files) | **-99.7% tokens** (`127,427 -> 356`) | Worst-case ceiling comparison |
| **Deterministic CFO / DD Math** | **100% accuracy** (Newton-Raphson IRR + 9 Red Flags) | Zero LLM arithmetic hallucinations on TAM, cohorts, runway, or IRR |
| **Anti-Slop Precision** (RU / EN / Work Chat / UI) | **6/6 (100%)** labeled fixtures | Catches em-dashes, robo chat openers, memo-in-chat, and UI gradient slop |
| **Core Prompt Footprint** | `SKILL.md`: **57 lines** · `AGENTS.md`: **163 lines** | 3-Tier Router prevents 7-11x token bloat on simple tasks |

> Note: 2nd Brain savings come from **pre-context deterministic budgeting** (`--max-chars 1800` after local BM25 + PageRank retrieval) so the model receives exact file pointers + 1-line summaries before deciding which 1 file to open.

---

## How `founder-copilot` Compares

| Capability | `founder-copilot` (v6.0) | `gstack` | `ponytail` | `graphify` | `ECC` / mega-packs |
|---|---|---|---|---|---|
| **Fractional C-Suite & Unit Economics** | **21 stdlib calculators** (CFO/CLO/CTO/DD) | Review prompts only | Coding only | Code graph only | Prompt packs / Node deps |
| **Zero External Dependencies** | **100% Python stdlib** (0 telemetry) | Bun + Node.js | Node + Band hooks | `tree-sitter` + `uvx` | Heavy `node_modules` |
| **2nd Brain Knowledge Graph** | **Decisions + Code AST + SHA-256 + `affected`** | None | None | Code AST + PDF | Session hooks |
| **Anti-Slop (RU / EN / Chat / UI)** | **Deterministic linter + `--fix`** | None | Code brevity only | None | None |
| **Fast-Path Overhead Guard** | **3-Tier Router + 7-Step Decision Ladder** | Heavy (7-11x on simple tasks) | Strong | Graph-guided | High context load |

---

## Quick Install (10 seconds)

Install via `skills.sh` CLI:

```bash
npx skills add Abylaiski/founder-copilot -y
```

Or install individual focused entry skills (`skills/`):

```bash
npx skills add Abylaiski/founder-copilot@fc-ceo-review -y
npx skills add Abylaiski/founder-copilot@fc-unit-econ -y
npx skills add Abylaiski/founder-copilot@fc-anti-slop -y
npx skills add Abylaiski/founder-copilot@fc-brain -y
npx skills add Abylaiski/founder-copilot@fc-investor-dd -y
```

Or clone directly into your global orchestrator skills folder:

```bash
git clone https://github.com/Abylaiski/founder-copilot.git ~/.agents/skills/founder-copilot
```

Claude Code Marketplace manifest included at `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json`. No `pip install`. No API keys. No telemetry.

---

## Try It Right Away (CLI Examples)

```bash
# 1. Ingest a repo (Python AST + Markdown) and query your 2nd Brain with a strict char budget
python3 scripts/memory_graph.py ingest --path .
python3 scripts/memory_graph.py helicopter --max-chars 1800
python3 scripts/memory_graph.py affected --node pricing-v2 --hops 3

# 2. Run Monte Carlo TAM/SAM/SOM with P10/P50/P90 confidence bands
python3 scripts/market_size.py --config assets/market-model-example.json

# 3. Audit & auto-clean a Telegram/Slack DM draft before sending
python3 scripts/anti_slop_audit.py --text "Привет — вот «файл»" --profile chat --fix --json

# 4. Run reproducible local benchmarks & self-audit
python3 benchmarks/run_benchmark.py
python3 scripts/gap_audit.py --root .
```

---

## Core Architecture

- **3-Tier Execution Router + 7-Step Anti-Bloat Ladder:** Tier 0 fast-path (`<= 2 turns`), Tier 1 decision (`3-8 turns`), Tier 2 strategic workflow with explicit **Scope Modes** (`EXPAND` / `SELECTIVE` / `HOLD` / `REDUCE`) and a 2-line **Skip Receipt**.
- **Fractional C-Suite (Departments A-I):** 68 executive and specialist roles mapped to local skills via `scripts/build_team_registry.py`.
- **Cognitive Integrity & Backbone (`AGENTS.md`):** Reality & Friction Gate, Burden-of-Proof (`E320`), Anti-Sycophancy, Pre-Send Communication Gate (with Work Chat/DM voice mirroring), Audit-Before-Mutate, and Hard Ethical/Hardware Stops.
- **Valid Lifecycle Hooks (`assets/hooks-example.json`):** Ready-to-wire `SessionStart` (`startup|resume|clear|compact`), `SubagentStart`, `PreToolUse` 2nd Brain hint, and `Stop` scratchpad cleanup.
- **Playbooks (`references/`):** Fractional C-Suite, Research, Profit & Asset-Light Growth, Solo Founder Companion, Political Strategy & Executive Soft Skills, Power/Investor DD & Large-Org Control, plus 326 methodologies in `arsenal.md` (loaded lazily via routers).

---

## Included Tooling (21 Zero-Dependency Scripts)

| Script | Purpose | Command |
|---|---|---|
| `memory_graph.py` | Agent 2nd Brain v3: BM25 + PageRank, God Nodes, edge provenance, `affected`, `path`, stdlib `ingest`, SHA-256 staleness | `python3 scripts/memory_graph.py helicopter` |
| `skill_router.py` | 2-stage BM25 skill & tool orchestrator with collision guard & token budget | `python3 scripts/skill_router.py route --q "<task>"` |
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

## Companion Plugins (Optional Ecosystem)

`founder-copilot` stays cross-platform and zero-dependency by design. For OS-specific execution, pair it with optional standalone MCP plugins:

* **[wdesk](https://github.com/Abylaiski/wdesk)** - Local Windows desktop control MCP server & CLI (cached UIA, `Windows.Media.Ocr`, scan-code `SendInput`, `USER_CONTROL` abort, and click-through border overlay).

---

## Verification & Testing

```bash
python3 -m unittest discover -s tests -v
python3 scripts/gap_audit.py --root .
python3 benchmarks/run_benchmark.py
```

All 67 unit tests run in ~3 seconds with zero external dependencies.

---

## Author & License

* **Author:** Abylai B. ([GitHub](https://github.com/Abylaiski) | [LinkedIn](https://www.linkedin.com/in/abylaibakhtiyarov/))
* **License:** MIT - see [LICENSE](LICENSE). If `founder-copilot` saved you tokens or caught a bad decision, consider starring the repo.
