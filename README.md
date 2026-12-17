# Founder Copilot (v5.10)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Tests: 59 passing](https://img.shields.io/badge/Tests-59%20passing-brightgreen.svg)]()
[![Skills.sh Compatible](https://img.shields.io/badge/Skills.sh-compatible-success.svg)](https://www.skills.sh/abylaiski/founder-copilot/founder-copilot)
[![Release: v5.10.0](https://img.shields.io/badge/Release-v5.10.0-blueviolet.svg)](https://github.com/Abylaiski/founder-copilot/releases)

> **Universal Executive AI Copilot & Fractional Operating System** for founders, executives, and builders. Designed to transform any AI agent into a high-conviction strategic advisor, full-spectrum fractional C-suite, and technical co-founder - built to operate across **any industry, business model, or regulatory environment**.

---

## ⚡ Quick Installation

Install directly into your agent via `npx skills`:

```bash
npx skills add Abylaiski/founder-copilot
```

Or clone into your local skills directory:

```bash
git clone https://github.com/Abylaiski/founder-copilot.git ~/.agents/skills/founder-copilot
```

---

## 🧠 Core Philosophy: The 5 Universal Filters

Unlike narrow SaaS calculators, **Founder Copilot** activates top-tier executive meta-thinking through five universal cognitive filters applied to every task, bug, or feature:

1. **Goal Filter (Why?):** Ruthlessly validates the objective function. Uncovers the real system bottleneck before writing code.
2. **Reality Filter (Physical Environment):** Adapts to operational constraints - low-latency browsers, offline field environments (IndexedDB / Local-first), high-contrast sunlight UIs, or strict compliance standards.
3. **Ergonomic Simplicity (Occam's Razor):** Enforces extreme usability (1-click invariant, zero-entry UI). Eliminates manual inputs when sensors, camera, GPS, or logs can automate them.
4. **Resilience & Governance (3 Steps Ahead):** Assesses second- and third-order consequences, veto-players, and regulatory audit-trails.
5. **Executive Initiative (Solutions Over Confusion):** The agent never asks aimless questions; it diagnoses the root cause and presents a concrete recommendation with risk-weighted alternatives.

---

## 🛠️ Tooling & Scripts Included

| Script | Purpose | Command |
|---|---|---|
| `market_size.py` | TAM/SAM/SOM Monte Carlo model with sensitivity & capacity caps | `python3 scripts/market_size.py --config <model.json>` |
| `cohort_analysis.py` | Transaction-level logo & net revenue retention, payback period | `python3 scripts/cohort_analysis.py --input <tx.csv>` |
| `segment_economics.py` | Unit economics, CAC, LTV, and profit share by customer segment | `python3 scripts/segment_economics.py --input <customers.csv>` |
| `opportunity_score.py` | Multi-criteria scoring with strict gates and weight sensitivity | `python3 scripts/opportunity_score.py --input <opps.json>` |
| `ethical_design_audit.py` | Customer journey compliance: audits against deceptive patterns & drip pricing | `python3 scripts/ethical_design_audit.py --input <journey.json>` |
| `decision_log.py` | Immutable decision log with review triggers in CSV | `python3 scripts/decision_log.py add ...` |
| `ledger.py` | Source-of-truth claim & metrics registry with freshness verification | `python3 scripts/ledger.py add ...` |
| `scratch_cleanup.py` | Safe temporary scratchpad cleanup utility | `python3 scripts/scratch_cleanup.py --root <dir> --apply` |
| `gap_audit.py` | Self-audit integrity suite verifying skill paths and references | `python3 scripts/gap_audit.py --root .` |
| `burn_rate_calculator.py` | Base/bull/bear runway, hiring-plan burn, and zero-cash date (CFO) | `python3 scripts/burn_rate_calculator.py --help` |
| `fundraising_model.py` | Cap table dilution, multi-round scenarios, option pool shuffle (CFO) | `python3 scripts/fundraising_model.py --help` |
| `term_sheet_analyzer.py` | 0-100 founder-friendliness score & hostile clause flags (CLO) | `python3 scripts/term_sheet_analyzer.py --help` |
| `ai_cost_economics.py` | LLM API vs self-hosted GPU breakeven economics (CAIO) | `python3 scripts/ai_cost_economics.py --help` |
| `tech_debt_analyzer.py` | Tech debt velocity drag & refactoring ROI prioritization (CTO) | `python3 scripts/tech_debt_analyzer.py --help` |
| `memory_graph.py` | Agent 2nd Brain (v2): BM25 + PageRank honeycomb graph & SHA-256 staleness guard | `python3 scripts/memory_graph.py query --q "<topic>"` |
| `skill_eval.py` | Closed-loop Cognitive Integrity evaluator (0-100 score for strategic docs) | `python3 scripts/skill_eval.py --doc <memo.md>` |
| `anti_slop_audit.py` | Deterministic Anti-Slop auditor for RU/EN text (burstiness, cliches) & UI code | `python3 scripts/anti_slop_audit.py --file <path>` |
| `skill_router.py` | 2-stage BM25 skill & tool orchestrator with collision guard & token budget | `python3 scripts/skill_router.py route --q "<task>"` |

---

## 🧩 Companion Plugins (Optional Ecosystem)

`founder-copilot` stays cross-platform and zero-dependency by design. For OS-specific execution, pair it with optional standalone MCP plugins:

* **[windows-desktop-mcp](https://github.com/Abylaiski/windows-desktop-mcp)** — Local Windows desktop control MCP server & plugin (cached UIA, hardware scan-code input, batched GUI actions, and live visual overlay) for delegating real-time desktop automation from the orchestrator.

---

## 🧪 Verification & Testing

Every script is thoroughly unit-tested. To run the full verification suite:

```bash
python3 -m unittest discover -s tests -v
python3 scripts/gap_audit.py --root .
```

---

## 👤 Author & Connect

* **Author:** Abylai Bakhtiyarov
* **GitHub:** [https://github.com/Abylaiski](https://github.com/Abylaiski)
* **LinkedIn:** [https://www.linkedin.com/in/abylaibakhtiyarov/](https://www.linkedin.com/in/abylaibakhtiyarov/)

---

## 📄 License

MIT License. Open for solo founders, startups, and engineering teams worldwide.
