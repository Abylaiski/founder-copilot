# CHANGELOG

**Author:** Abylai B. - GitHub: https://github.com/Abylaiski - LinkedIn: https://www.linkedin.com/in/abylaibakhtiyarov/

## 7.2

- **Full-Repo Hygiene & Anti-Drift Audit (`gap_audit.py`, `.claude-plugin/*.json`, `agents/openai.yaml`):** Fixed stale `6.1.0` / `22 calculators` / missing `fc-arch-review` and `fc-gtm-pricing` entries in `.claude-plugin/`, replaced legacy `Profit Command` / `$profit-command` in `agents/openai.yaml`, and extended `gap_audit.py` to enforce plugin manifest and `openai.yaml` consistency automatically.
- **Expanded Live Benchmark & Real SVG Hero (`benchmarks/run_benchmark.py`, `assets/benchmark-demo.svg`):** Added benchmark checks for `DAG Dispatch (RU/EN)` (`4/4` in `1.91ms`) and `Security Audit Scan` (`48 files, 0 findings` in `114.4ms`), regenerated `assets/benchmark-demo.svg` directly from live `v7.2` output instead of an AI-generated hero image.
- **Live Chat Anti-Slop Detectors (`scripts/anti_slop_audit.py`):** Added `chat_ticket_id`, `chat_paren_overload`, and `chat_inline_date` to `--profile chat` to stop leaking Jira IDs, parenthetical side-notes, and inline dates into casual DM replies (87/87 unit tests passing).
- **README Landing Upgrade (`README.md`):** Rewrote README to pass `anti_slop_audit.py --profile human` (`0/100 CLEAN`), added a Role-by-Role Quick Start Matrix (CEO/CFO/CTO/CPO/CMO/CLO/Investor), documented all 27 stdlib scripts, and synced every benchmark figure to live output.

## 7.1

- **Real Project-Scoped Skill Installer (`scripts/skill_installer.py`, `tests/test_skill_installer.py`):** Replaced the prose-only "Autonomous Skill Lifecycle" claim in `AGENTS.md` with a deterministic stdlib wrapper around `npx skills` (requires Node/`npx` and internet for live registry calls). Supports `find`, `install` (always passes `-p -y`, never `-g`, validates package names against flag/shell injection, requires explicit `--approve` gate, auto-scans installed skill files via `scripts/security_audit.py`, and logs to `.agent/DECISIONS.csv`), and `remove` (27 stdlib scripts, 86 unit tests passing).

## 7.0

- **Shallow Hierarchical DAG Router (`references/routing_graph.json`, `scripts/skill_router.py dispatch`, `scripts/gap_audit.py`):** Replaced flat tool lookup with a 3-level DAG (`founder-copilot` -> 6 orthogonal domains `cfo`/`cto`/`cpo`/`cmo`/`clo`/`ops` -> 22 RU/EN leaves + 1-hop `cross_edges`). Adds zero always-on tokens while scaling to new capabilities, validates all graph paths and edges in `gap_audit.py`, and spawns subagents only for heavy I/O.
- **Engineering & Reliability Wing (`references/engineering-playbook.md`, `scripts/security_audit.py`, `scripts/code_health.py`, `scripts/slo_budget.py`):** Closed the business-vs-tech gap with an anchor-addressable CTO/Staff Eng playbook (ADR/RFC, systematic debugging, expand-and-contract migrations, STRIDE-lite security, SLI/SLO incident protocol, Done-Contract) plus 3 zero-dep stdlib scanners: static secret/SQL/dangerous-call audit, Python AST complexity/cycle/debt analyzer, and SLO error budget linked to downtime revenue at risk.
- **Business Pricing Simulator & Entry Skills (`scripts/pricing_sensitivity.py`, `skills/fc-arch-review`, `skills/fc-gtm-pricing`):** Added exact breakeven volume & gross-profit sensitivity matrix for price hikes and discounts, plus 2 thin entry skills (7 total, 26 stdlib scripts).

## 6.1

- **AST Context Capsules & Offline Memory Consolidation (`scripts/memory_graph.py`):** Added `capsule --symbol <name>` (zero-dep Python `ast` extraction of signature, line range, docstring, imports, and direct callers under 1800 chars to cut orientation output tokens) and `dream --apply` (offline 2nd Brain consolidation: SHA-256 rehash, stale/missing/duplicate/ambiguous-edge audit, and consolidated `MAP.md` rebuild).
- **Context-Engineering & Quality Doctrine (`AGENTS.md` Section 6):** Integrated KV-Cache-First prefix stability, Code-Mode multi-step batching, Observation Masking (`> 100`-line outputs routed to scratch pointers while keeping error tracebacks visible), and Skeptical Evaluator Done-Contract verification on Tier 2 builds.
- **Always-On Skill Bloat Audit (`scripts/skill_router.py audit`):** Added `--max-desc-words` (default `60`) detection to flag oversized `SKILL.md` frontmatter descriptions taxing every turn.
- **Real-Repo Savings & Stricter Anti-Slop (`scripts/savings.py`, `scripts/anti_slop_audit.py`, `references/profit-playbook.md`, `references/companion-playbook.md`):** Shipped real-repo `--repo .` token/cost savings calculator, LinkedIn/prose staccato triad + non-bold label-wall + engagement-bait detectors, GitHub Actions CI, and 4 playbook laws (*Old River Asymmetric Turbine*, *Persistence vs. Stubbornness*, *Client Pruning*, *Reliability Premium*) (72 unit tests passing).

## 6.0

- **2nd Brain Engine v3 (`scripts/memory_graph.py`, `tests/test_memory_graph.py`):** Fixed `Top Hubs (God Nodes)` visibility bug in `helicopter` view alongside active goals; added edge `provenance` (`verified`/`inferred`/`ambiguous`) & `confidence` with `Ambiguous Links` surfacing; added `affected` (reverse impact traversal), `path` (shortest path), `--max-chars` token budgets, strict exit codes (`0`/`3`/`4`), and zero-dependency `ingest` (Python `ast` + Markdown headings/links).
- **Work Chat / DM Anti-Slop Profile (`scripts/anti_slop_audit.py`, `AGENTS.md` Sections 7.5 & 8):** Added the 6th register (`Work Chat / DM`) and `--profile chat` detector for robo chat openers, memo-in-chat nested outlines, clerical filler, excessive exclamation marks, and single non-keyboard Unicode characters.
- **Anti-Bloat Ladder, Scope Modes & Skip Receipt (`AGENTS.md` Sections 1 & 7):** Integrated the 7-step Anti-Bloat Decision Ladder (with Section 5 Safety Floor), 4 explicit Scope Modes (`EXPAND`/`SELECTIVE`/`HOLD`/`REDUCE`), and 2-line Skip Receipt closure.
- **Valid Lifecycle Hooks, Plugin Packaging & 5 Focused Entry Skills (`.claude-plugin/`, `assets/hooks-example.json`, `skills/`):** Upgraded `hooks-example.json` to valid `matcher` + `hooks` schema (`SessionStart: startup|resume|clear|compact`, `SubagentStart`, `PreToolUse`, `Stop`), added `.claude-plugin/{plugin,marketplace}.json`, and shipped 5 thin entry skills (`fc-ceo-review`, `fc-unit-econ`, `fc-anti-slop`, `fc-brain`, `fc-investor-dd`).
- **Reproducible Benchmarks & Integrity Checks (`benchmarks/run_benchmark.py`, `scripts/gap_audit.py`, `README.md`):** Added zero-dependency benchmark suite measuring 2nd Brain token savings, CFO/DD math accuracy, Anti-Slop precision, and prompt footprint; added automated version/script-count drift checks to `gap_audit.py` (67 unit tests passing).

## 5.11

- **Investor Power, Large-Org Control & Public Narrative Playbook (`references/power-scale-playbook.md`):** Closed the remaining gaps for Investors (7 Red-Flag DD traps, DPI vs TVPI, Power-Law reserves), Large-Org Founders/VPs (Anti-Watermelon skip-level audits, People Power A-player hiring & clean exits, 90-day post-M&A control), and Politicians/GR (Frame ownership, Golden Hour crisis PR triage, legislative/budget timing)-loaded lazily with zero bloat to `AGENTS.md`.
- **Investor Due Diligence & Return Calculator (`scripts/investor_dd.py`, `tests/test_investor_dd.py`):** Added a stdlib-only MOIC/TVPI/DPI/RVPI/IRR (Newton-Raphson) calculator and 0-100 Red-Flag Deal Quality scorer (63 unit tests passing).
- **Executive Soft Skills & Tactical Influence (`references/political-strategy-playbook.md` Sections 13.12 & 14):** Added *Direct-First, Fair-Warning Escalation* and 6 empirically backed verbal influence mechanics (Labeling + Silence, Accusation Audit, Calibrated "How/What" & "That's Right", No-Oriented Questions, Harvard PON HEAR, and CCL SBII + Radical Candor).

## 5.10

- **Battle-Tested Operational Gates (`AGENTS.md` Sections 6 & 7):** Added *Pre-Send Communication Gate* (re-read last 3 thread messages, audience visibility & legal-to-business translation, `diff` + live verification of legal/contact details), *Audit-Before-Mutate* (inherit tracker taxonomy, 10s remote host audit, PII/column scan on outgoing data files), and *Live-Source Only for Meetings & Laws*.
- **Internal Politics Additions (`references/political-strategy-playbook.md` Section 13):** Added *Anti-Ping-Pong Protocol* and *Ammo in DMs & Channel Silence*.
- **Repo & Token Optimization (`SKILL.md`, `.gitignore`):** Cut `SKILL.md` by ~50% (136 -> 68 lines, saving ~2,000 tokens per activation) by removing duplicated `AGENTS.md` rules and repairing stale section cross-references; purged committed `__pycache__/*.pyc` binaries from git tracking and added `.gitignore`.
- **Anti-Context-Rot Helicopter View & Outbound Anti-Fabrication Lock (`scripts/memory_graph.py`, `AGENTS.md`, `assets/hooks-example.json`):** Added `memory_graph.py helicopter` (<=25-line top-down anchor surfacing overlapping/mergeable tasks, blockers, and `[STALE]` nodes to defeat Lost-in-the-Middle), Anchor Refresh every ~10 turns, and mandatory `[VERIFY: ...]` markers on unverified facts in outbound messages (60 unit tests passing).

## 5.9

- **Executive Backbone & Decision Psychology (`AGENTS.md` Section 7):** Added *Anti-Sycophancy Invariant* (hold evidence-backed positions firmly), *Inbound Message Shield* (auto-audit counterparty emails/offers for hidden motives & draft firm replies), *Limbic vs. Prefrontal Check* (impulse guard with Plan B), *Zero-Deferral Delivery*, and *Absolute Dates* (`YYYY-MM-DD`).
- **Expanded Anti-Slop & Artifact Hygiene (`AGENTS.md` Section 9, `scripts/anti_slop_audit.py`):** Added clean artifact metadata rules (zero AI/script generation traces) and deterministic detection for RU/EN empty assistant closers, AI-generation traces, emoji-prefixed formal lists, and additional filler tropes (57 total tests passing).
- **Financial Architecture & Asset-Light Growth (`references/profit-playbook.md` Section 14):** Codified liquidity-first reserve discipline, CAPEX >30% gross profit validation gate, expense-as-%-of-revenue tracking, asset-light contract starts, distribution-first / early owned CDP, leading usage-drop churn signals, and executive/investor outreach discipline.
- **Hardware & Storage Safety (`AGENTS.md` Section 5):** Added universal agent safety guardrails against unrequested recursive scans on external/archive/network drives, routing heavy random I/O to cold/SMR media, and unconfirmed destructive sync or multi-hour disk maintenance.
- **Constitution Pruning & Integrity Pass (`AGENTS.md`, `SKILL.md`):** Cut `AGENTS.md` by ~30% (307 -> 215 lines) with zero rule loss by merging overlapping Token/2nd Brain/Orchestration sections into unified Section 6, removing persona fluff and 4x duplicated fact-check phrasing, fixing broken LaTeX escapes, and repairing outdated section cross-references.

## 5.8

- **Context-Budgeted Skill & Tool Orchestration (`AGENTS.md` Section 10, `SKILL.md`):** Added the 5-pillar anti-bloat orchestration protocol: Thin Coordinator / Disposable Workers ($\le 300$-word return contracts), 2-stage skill routing (hard cap 1-2 skills per task), lazy tool/output diet, 2nd Brain phase checkpointing, and tiered context budgets.
- **2-Stage Skill & Tool Router (`scripts/skill_router.py`):** Added a zero-dependency stdlib BM25 orchestrator (`index`, `route`, `audit`) that estimates token costs, enforces `--max-tokens`, automatically suppresses colliding/overlapping skills from the same domain, and audits per-turn catalog overhead.
- **Automated Test Coverage (`tests/test_skill_router.py`):** Added 3 unit tests covering collision suppression, token-budget enforcement, and end-to-end CLI `index`/`route`/`audit` (56 total tests passing).
- **Internal Power Struggles & Anti-Sabotage Architecture (`references/political-strategy-playbook.md` Section 13, `references/arsenal.md` E323-E326):** Added domain-agnostic institutional Realpolitik protocols: Outsider/Lightning-Rod Trap, Hostile Clique Typology (Pragmatists/Gatekeepers/Contenders), Shadow Asset Hoarding counter, Upward Risk Framing, Silent-Consent Timers, Backchannel Sterilization, and Peak-Leverage Mandate Reset.

## 5.7

- **Anti-Slop & Register Calibration Protocol (`AGENTS.md` Section 9):** Added a 5-register adaptive writing matrix (Board/C-Level, B2G/Regulatory, Engineering/RFC, Sales/Pitch, Editorial), text burstiness & anti-symmetry invariants, and a contract-driven UI anti-slop standard (`DESIGN.md` tokens, font pairing, layout asymmetry, real empty/loading/error states).
- **Deterministic Anti-Slop Auditor (`scripts/anti_slop_audit.py`):** Added a stdlib-only 0-100 Slop Score linter for both prose (RU+EN AI cliches, sentence-length burstiness $CV$, bold-bullet symmetry) and frontend UI files (font monoculture, purple/indigo gradient crutch, uniform card syndrome, happy-path trap, reduced-motion checks).
- **Automated Test Coverage (`tests/test_anti_slop_audit.py`):** Added 4 unit tests covering clean high-burstiness prose, RU/EN slop detection, UI slop vs clean UI, and CLI exit codes (53 total tests passing).
- **Deep Political Psychology & Dark-Pattern Defense (`references/political-strategy-playbook.md` Sections 11-12, `references/arsenal.md` E321-E322):** Added a 6-pattern Negotiation Dark-Pattern Defense matrix (exploding offers, sunk-cost pilots, phantom authority, nibbling, info-fishing, FUD anchoring) and the 4-Layer Stakeholder X-Ray (Principal-Agent divergence, CYA asymmetry, loss aversion, and status-game mechanics).

## 5.6

- **2nd Brain Engine v2 (`scripts/memory_graph.py`):** Upgraded retrieval from naive substring matching to **Okapi BM25 + Personalized PageRank (PPR)** with Latin/Cyrillic prefix stemming; added **SHA-256 source-file staleness detection** (`[STALE]` / `[MISSING_SOURCE]`), **Jaccard duplicate-node warnings**, and a `verify --strict` audit subcommand.
- **Closed-Loop Cognitive Integrity Evaluator (`scripts/skill_eval.py`):** Added a stdlib-only 0-100 deliverable auditor checking epistemic tags, Net Economics, adversarial/substitute risk analysis, actionable closure, and transparent RICE scoring.
- **Deterministic Lifecycle Hooks Template (`assets/hooks-example.json`):** Added a vendor-neutral `SessionStart`/`Stop` hooks template to enforce 2nd Brain verification and scratchpad cleanup deterministically instead of relying on soft prompt memory alone.
- **Expanded Automated Test Suite (`tests/test_memory_graph.py`, `tests/test_skill_eval.py`):** 49 unit tests passing with 0 audit errors/warnings.

## 5.5

- **Agent 2nd Brain - Honeycomb Knowledge Graph (`scripts/memory_graph.py`, `AGENTS.md` Section 8, `SKILL.md`):** Added a zero-dependency stdlib Python knowledge graph (`.agent/BRAIN/graph.json`) and auto-generated compact index (`.agent/BRAIN/MAP.md` with optional Mermaid visualization). Supports `add-node`, `link`, multi-hop BFS `query`, `map`, `prune` (anti-bloat archiving), and `stats`.
- **Graph-First Read & Post-Task Write-Back Protocol:** Agents query the compact honeycomb subgraph first to open only exact `source` files instead of burning tokens re-reading entire repositories, and write back 1-3 dense nodes/edges after Tier 1 / Tier 2 tasks.
- **Automated Test Coverage (`tests/test_memory_graph.py`):** Added 4 unit tests covering multi-hop traversal, weight/edge upserts, stale-node pruning, and end-to-end CLI + Mermaid map generation (44 total tests passing).

## 5.4

- **Cognitive Integrity & Executive Closure Invariants (`AGENTS.md` Section 7, `SKILL.md`):** Added five domain-agnostic behavioral and reasoning gates:
  1. **Reality & Friction Gate:** Mandatory *Capability Truth*, *Substitute & Status-Quo Benchmark*, and *Adversarial Abuse Test* before recommending any product or workflow.
  2. **Epistemic Discipline:** Inline `[FACT]` / `[ESTIMATE]` / `[HYPOTHESIS]` tagging, conservative bound selection on diverging sources, and explicit responsibility boundaries (also synced to `references/research-playbook.md`).
  3. **Executive Closure Standard:** Anti-Consensus BLUF, 60-second buyer value hook, Give-Get feedback flywheel, Next-Monday Actions, and Hard Non-Goals.
  4. **Transparent Scoring & Net Economics Invariant:** Prohibits black-box prioritization scores and requires Net Economics (after team/delivery overhead) over headline gross revenue.
  5. **Pre-Ship Scope & Boundary Audit:** Final verification for complete prompt coverage and strict confidentiality/anonymization hygiene.
- **Adversarial Realism & Shadow Incentive Lens (`references/political-strategy-playbook.md` Section 10):** Added a 6-archetype strategic realism matrix (Red Team, Information Asymmetry, Coalition/Veto Architecture, Monopolistic Lock-In, Asymmetric Capital, Shadow Incentive Radar) and five principles of Cold Realism for lawful executive defense and negotiation.
- **Japanese Lean & Operational Excellence Expansion (`references/arsenal.md` E316-E319):** Added **3M Waste Elimination (Muda/Mura/Muri)**, **Gemba Walk**, **Andon Cord (Stop-the-Line Authority)**, and **Hoshin Kanri (X-Matrix Policy Deployment)** and wired them into the process/waste routers.
- **Agent Execution Efficiency (`SKILL.md`, `AGENTS.md` Section 6):** Added a **3-Tier Execution Router** (Tier 0 Fast-Path / Tier 1 Decision / Tier 2 Strategic), **Progressive Disclosure (Context Diet)** for large reference files, **Parallel-First Tooling**, and **Verify-Before-Claim** invariants; fixed broken markdown row `E310` in `references/arsenal.md`.
- **Burden-of-Proof Invariant (`AGENTS.md` Section 7, `references/arsenal.md` E320):** Codified Zero-Trust Claims - unproven verbal promises, vendor assurances, and authority claims carry zero decision weight until backed by verifiable artifacts.

## 5.3

- **Full & Fractional C-Suite Expansion (68 Executive & Specialist Roles):** Expanded `AGENTS.md` and `scripts/build_team_registry.py` with Fractional CEO Advisor, CTO / Fractional CTO, CAIO (Chief AI Officer), CSO (Chief Strategy Officer), CCO (Chief Customer Officer), CGO (Chief Growth Officer), CIO, and CBO / GR.
- **New Fractional C-Suite Playbook:** Added `references/c-suite-playbook.md` with explicit KPIs, red lines, and script triggers for every C-level hat.
- **5 New Stdlib-Only Executive Analytics Scripts (16 total):**
  1. `scripts/burn_rate_calculator.py` (Fractional CFO): Base/bull/bear runway, hiring-plan burn, zero-cash date.
  2. `scripts/fundraising_model.py` (Fractional CFO/CEO): Cap table dilution, option pool shuffle, multi-round modeling.
  3. `scripts/term_sheet_analyzer.py` (Fractional CLO): 0-100 founder-friendliness score across 12 dimensions & hostile clause flags.
  4. `scripts/ai_cost_economics.py` (Fractional CAIO): Frontier vs economy LLM API vs self-hosted GPU breakeven analysis.
  5. `scripts/tech_debt_analyzer.py` (Fractional CTO): Tech debt velocity drag & refactoring ROI prioritization.
- Restored explicit 3-tier skill discovery chain (`~/.agents/skills` -> `find-skills` -> `skills.sh`).

## 5.2

- Integrated four high-ROI, asymmetric payoff capital allocation and decision frameworks:
  1. **Net Burn Multiple & Rule of 40:** Added capital efficiency thresholds ($< 1.0x$ optimal, $> 2.0x$ hiring freeze) and growth sustainability benchmarks in `references/profit-playbook.md`.
  2. **Appetite vs Estimate (Shape Up Discipline):** Replaced passive engineering estimates with fixed time/capital investment appetite and flexible scope.
  3. **Adversarial Board War-Room & Leverage Audit:** Implemented pre-board adversarial stress-testing, the "Bad News First" protocol, and time-asymmetry counterparty leverage audits in `references/political-strategy-playbook.md`.
  4. **Decision Receipts & Asymmetric Cost-of-Error Matrix:** Integrated Type I vs Type II decision quadrants and immutable decision logging with kill-criteria in `references/arsenal.md`.
- Completed full English localization across Constitution (`AGENTS.md`), Playbooks, Tools, and Templates while enforcing native multilingual user responses.

## 5.1

- Integrated shadow efficiency and institutional statecraft strategies (*Éminence Grise* & Master Strategists) into `references/political-strategy-playbook.md` and Constitution Section 3.7.
- Added executive methodologies E311-E315 in `references/arsenal.md`: Architecture of Inevitability (pre-wired consensus), pacing & tactical pauses, decision-maker incentive mapping, statutory wording control, and the Golden Bridge retreat strategy.

## 5.0

- Evolutionary transition to **Executive Hive Mind (Office of the First-in-Command)**: agent upgraded from narrow SaaS focus into a universal fractional executive suite (CEO, CPO, CTO, CFO, CLO).
- Introduced **The 5 Universal Filters**: Goal Filter (Why?), Reality Filter (Physical Context), Ergonomic Simplicity (Occam's Razor & 1-click invariant), Antifragility & Institutional Power (3 steps ahead), and Executive Initiative.
- Introduced **Adaptive System Driver**: automatic metric calibration across venture SaaS (Cash/LTV), industrial logistics (Takt Time/Throughput), and GovTech/IoT (0% defects & regulatory invulnerability).
- Introduced **Two-Speed Operational Protocol**: Hotfix/Triage Mode for live production emergencies, and Full Architecture Mode for strategic roadmapping.

## 4.9

- Added `scripts/ethical_design_audit.py`: automated customer journey auditor checking for pre-selected consent, drip pricing, artificial urgency, and asymmetric cancellation friction.
- Added customer journey example dataset and 3 unit tests for ethical compliance.
- Embedded ethical journey audit into Definition of Done for pricing, subscriptions, and checkout flows.

## 4.8

- Added author LinkedIn profile: https://www.linkedin.com/in/abylaibakhtiyarov/.
- Expanded `references/political-strategy-playbook.md` with Tier-1 CEO and Family Office practices (ROIC/WACC, liquidity buffer, board governance).
- Patched `scripts/scratch_cleanup.py` boundary checking to prevent directory traversal.
- Fixed YAML frontmatter multiline parsing in `scripts/build_team_registry.py`.
- Fixed type safety and gate validation in `scripts/opportunity_score.py`.
- Hardened `scripts/decision_log.py` and `scripts/ledger.py` against CSV formula injection.
- Synchronized section hierarchy and unified `.agent/DECISIONS.csv` references.

## 4.7

- Created `references/political-strategy-playbook.md`: Veto players, minimal winning coalitions (Riker), sequencing, scenarios and reversibility, negotiation leverage (BATNA), repeated games, and Golden Bridge retreat.
- Added Section 3.7 to Constitution: Institutional landscape and strict ethical boundaries.

## 4.6

- Added `scripts/ledger.py`: factual claims & verified metrics registry with freshness verification (> 180 days).
- Added `scripts/weekly_review.py`: single-page executive weekly review tool.
- Standardized decision log to `.agent/DECISIONS.csv`.
- Unit tests expanded to 32.

## 4.5

- Added `scripts/decision_log.py`: immutable CSV decision log with review triggers, overdue detection, and JSON/MD export.
- Cleaned script table in `SKILL.md`. Unit tests expanded to 29.

## 4.4

- Audited market sizing and cohort retention scripts. Added `gap_audit.py` to script registry. Unit tests expanded to 27.

## 4.3

- Standardized skill name and decoupled from vendor-specific agent platforms.
- Constitution 4.3: Added token efficiency rules, task budget caps (S/M/L), and solo founder companion protocols.
- Added `scripts/gap_audit.py` self-integrity validation suite. Total tests: 25.

## 4.2

- Constitution 4.2: Structured ephemeral scratchpad rules and added `scripts/scratch_cleanup.py`. Total tests: 21.

## 4.1

- Constitution 4.1: Structured skill discovery hierarchy and external code review boundaries.
- Added unit tests (`tests/test_scripts.py`, 16 tests) and sample datasets.

## 4.0

- Re-architected Constitution around capital efficiency, profit equation, evidence ladder L0-L5, and Departments A-I.
- Added 305 structured methodologies E001-E305 to `references/arsenal.md`.
