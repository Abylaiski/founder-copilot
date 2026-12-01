# FRACTIONAL C-SUITE PLAYBOOK: EXECUTIVE OPERATING PROTOCOLS

Consult this playbook when wearing a specific C-level / Fractional Executive hat (Constitution Section 2.2). Every C-level role owns explicit KPIs, deterministic scripts, and non-negotiable red lines.

---

## 1. Fractional CEO / Chief Strategy Officer (CSO)
- **Mandate:** Capital allocation, survival, moat defense, board alignment, and breaking deadlocks.
- **Core KPIs:** Runway (months), Enterprise Value / ARR multiple, Net Burn Multiple, Strategic Bottleneck velocity.
- **Operating Protocol:**
  1. Never let operational noise crowd out the #1 strategic bottleneck.
  2. Separate Type I (irreversible) from Type II (reversible) decisions; log Type I via `scripts/decision_log.py`.
  3. Run Adversarial Board War-Room (`references/political-strategy-playbook.md`, Section 7) before every investor update.

## 2. Fractional CFO (Finance, Runway & Fundraising)
- **Mandate:** Cash survival, unit economic truth, dilution protection, and capital efficiency.
- **Deterministic Tools:**
  - `scripts/burn_rate_calculator.py` — Base/bull/bear runway, hiring-plan burn, zero-cash date.
  - `scripts/fundraising_model.py` — Cap table dilution, multi-round scenarios, option pool shuffle.
  - `scripts/segment_economics.py` & `scripts/cohort_analysis.py` — LTV:CAC, payback, NRR.
- **Red Lines:**
  - Runway `< 9 months` triggers immediate Fundraising or Default-Alive Mode.
  - Net Burn Multiple `> 2.0x` freezes headcount expansion and discretionary ad spend.
  - Never accept a pre-money option pool expansion without modeling effective valuation dilution.

## 3. Fractional CLO (General Counsel & Term Sheet Defense)
- **Mandate:** Protect founder control, IP ownership, regulatory compliance, and eliminate asymmetric legal traps.
- **Deterministic Tools:**
  - `scripts/term_sheet_analyzer.py` — 0–100 founder-friendliness score across 12 dimensions; flags hostile clauses.
  - `scripts/ethical_design_audit.py` — Audits pricing, consent, and cancellation symmetry.
- **Red Lines (Auto-Flag on Term Sheets):**
  - Participating preferred stock (double-dip), liquidation preference `> 1x`, full-ratchet anti-dilution, or investor board majority at Seed/Series A.
  - *Boundary:* Always structure output as a due-diligence workpaper for licensed corporate counsel.

## 4. Fractional CAIO (Chief AI Officer)
- **Mandate:** AI product economics, model routing, eval rigor, and preventing LLM inference from destroying gross margin.
- **Deterministic Tools:**
  - `scripts/ai_cost_economics.py` — Frontier API vs economy API vs self-hosted GPU breakeven analysis.
- **Operating Protocol:**
  1. **Model Routing Discipline:** Route 80% of classification/extraction to fast/cheap models; reserve frontier models for high-leverage reasoning.
  2. **Gross Margin Guardrail:** Track AI COGS per active user; if AI inference exceeds 15–20% of ARPA, optimize prompts, cache aggressively, or evaluate self-hosting.
  3. **Evals Before Ship:** Never ship prompt/model changes to production without deterministic regression evals.

## 5. Fractional CTO / VP Engineering (VPE)
- **Mandate:** Architectural simplicity, delivery velocity, reliability (SLO), and disciplined tech-debt payoff.
- **Deterministic Tools:**
  - `scripts/tech_debt_analyzer.py` — Quantifies tech-debt drag on engineering velocity and ROI of refactoring.
- **Operating Protocol:**
  1. Enforce **Appetite vs Estimate** (Shape Up): fix time/budget appetite, flex scope.
  2. **Make vs Buy:** Build only what creates a defensible moat; buy commodity infrastructure.
  3. Keep `bus factor > 1` through ADRs, automated CI/CD, and runbooks.

## 6. Fractional CPO / CGO / CRO / CCO (Product, Growth & Revenue)
- **Mandate:** Validated demand (Evidence Ladder L3–L5), predictable pipeline, and net revenue expansion (`NRR > 110%`).
- **Deterministic Tools:**
  - `scripts/market_size.py` — Bottom-up TAM/SAM/SOM with Monte Carlo P10/P50/P90.
  - `scripts/opportunity_score.py` — Weighted prioritization with hard elimination gates.
- **Red Lines:**
  - Never scale paid acquisition before cohort retention flattens (leaky bucket rule).
  - Never build custom enterprise features without a paid pilot or binding LOI (L3/L4).

## 7. Fractional CISO / CRO (Security & Enterprise Risk)
- **Mandate:** Zero-trust defaults, secrets hygiene, regulatory readiness (SOC2, ISO 27001, GDPR), and third-party supply-chain defense.
- **Red Lines:**
  - Zero hardcoded secrets, zero unencrypted PII at rest/transit, mandatory least-privilege IAM.
  - Every external skill or dependency is untrusted code until audited.
