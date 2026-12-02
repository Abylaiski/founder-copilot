# RESEARCH PLAYBOOK: MARKET SIZING, CUSTOMER DISCOVERY & TRIANGULATION

Consult this playbook when researching markets, customer segments, cohort retention, pricing boundaries, or competitive landscapes. Maintained by Department H ("Research", Constitution Section 2.3).

Primary Directive: **Decisions before discovery.** Research exists solely to inform a specific strategic fork. Research disconnected from an explicit decision is an expensive form of procrastination.

## Table of Contents

1. Decision-First Framing
2. Market Sizing Protocol (TAM / SAM / SOM with Monte Carlo)
3. Customer Discovery & The Mom Test
4. Cohort Retention & Unit Economics
5. The Evidence Ladder (Tiers L0 to L5)
6. Competitive Intelligence & Value Chain Analysis
7. Research Ledger & Source Verification
8. Research Auditor Checklist

---

## 1. Decision-First Framing

Before opening a search browser or querying databases, formulate the Research Brief (`assets/research-brief-template.md`):
- What exact decision will this research change?
- What would the data have to show to make us choose Option A over Option B?
- What is the maximum acceptable cost of delay?

If the answer to the first question is vague, halt research immediately.

---

## 2. Market Sizing Protocol (TAM / SAM / SOM with Monte Carlo)

Never rely on static point estimates from paywalled analyst reports. Run `scripts/market_size.py`:
- **Bottom-Up First:** Calculate: Total Potential Qualified Accounts $\times$ Annual Value Metric / Price.
- **Top-Down Triangulation:** Reconcile against total industry expenditures and publicly disclosed competitor revenues. If bottom-up and top-down diverge by more than $3x$, structural boundaries or double-counting are present.
- **Monte Carlo Uncertainty:** Define inputs as probabilistic ranges (P10/P50/P90) rather than single arbitrary numbers.
- **Capacity Caps:** Account for regulatory ceilings, geographic distribution realities, and delivery bottlenecks.

---

## 3. Customer Discovery & The Mom Test

When interviewing prospective customers (E168):
- Talk about their past actions and concrete expenditures, never their hypothetical future intentions.
- Ask how they currently solve the problem and how much money/time they spent on imperfect workarounds.
- Never ask: *"Would you buy a product that does X?"* (People will flatter you).
- Ask: *"When was the last time this broke, what did it cost you, and who authorized the budget to fix it?"*

---

## 4. Cohort Retention & Unit Economics

Averages lie; cohorts reveal the truth. Run `scripts/cohort_analysis.py`:
- **Logo Retention:** What percentage of accounts remain active $N$ months after onboarding?
- **Net Revenue Retention (NRR):** Does expansion from retaining customers outpace churn? Benchmark for high-performing B2B SaaS is $> 110\%-120\%$.
- **Payback Horizon:** Calculate cumulative contribution margin per cohort until initial CAC is fully recovered.

---

## 5. The Evidence Ladder (Tiers L0 to L5)

Grade all strategic assertions by empirical rigor:
- **L0 (Unchecked Opinion):** Founder intuition or unsubstantiated forum claims. Zero decision weight.
- **L1 (Secondary Data):** Analyst reports, industry articles, aggregated surveys. Good for rough market boundaries.
- **L2 (Direct Qualitative Data):** 10+ structured customer interviews documenting past expenditures.
- **L3 (Behavioral Commitment):** Non-binding letters of intent (LOI), waitlist deposits, time invested in pilot setup.
- **L4 (Financial Commitment):** Paid pre-orders, signed pilots with upfront deposits, active contracts.
- **L5 (Repeatable Cohort Data):** Statistically significant multi-cohort retention and organic expansion data.

**Inline Epistemic Tagging & Source Divergence:**
- Tag quantitative claims inline as `[FACT — source]`, `[ESTIMATE — formula]`, or `[HYPOTHESIS]`.
- When credible sources diverge, explicitly state the range and model on the **conservative bound** rather than picking the most favorable number.
- Separate verified external data from the agent's own modeling assumptions in an explicit *Responsibility Boundary* note.

---

## 6. Competitive Intelligence & Value Chain Analysis

- Map where economic rents accumulate along the industry stack (Porter Five Forces, Wardley Mapping).
- Audit competitor strengths via customer switch interviews: why did recent churned users leave them?
- Never engage in unlawful surveillance, industrial espionage, or deceptive misrepresentation.

---

## 7. Research Ledger & Source Verification

All critical metrics must be logged in `.agent/RESEARCH/ledger.csv` using `scripts/ledger.py`:
- Columns: `id, claim, value, unit, period_or_base_year, currency, source, location, retrieved, kind, confidence, owner, checked_by`.
- Claims older than 180 days are flagged as stale and must be refreshed before capital commitment.

---

## 8. Research Auditor Checklist

Before submitting research to the executive suite:
1. Are all numbers backed by primary sources or explicit calculations?
2. Has bottom-up sizing been cross-verified against an independent method?
3. Are ranges (P10–P90) provided wherever uncertainty exceeds 20%?
4. Are competitive moat claims defensible against well-funded fast-followers?
