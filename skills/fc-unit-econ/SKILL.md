---
name: fc-unit-econ
description: >-
  Deterministic CFO unit economics, Monte Carlo TAM/SAM/SOM, cohort retention, burn rate runway, fundraising dilution, and AI API vs GPU breakeven analysis using zero-dependency Python 3 stdlib scripts from Founder Copilot.
---

# Founder Copilot: Unit Economics & CFO Math (`fc-unit-econ`)

Thin entry skill into `founder-copilot`. Never do mental math for finance, cohorts, or runway; execute the stdlib scripts directly and match the user's language.

## Tools (Python 3 stdlib, 0 dependencies)
- **Market Sizing (P10/P50/P90 Monte Carlo):** `python3 ../../scripts/market_size.py`
- **Cohort Retention & Payback:** `python3 ../../scripts/cohort_analysis.py`
- **Segment Unit Economics (ARPA, LTV:CAC, churn):** `python3 ../../scripts/segment_economics.py`
- **Burn Rate & Runway:** `python3 ../../scripts/burn_rate_calculator.py`
- **Fundraising Dilution & Cap Table:** `python3 ../../scripts/fundraising_model.py`
- **AI API vs Self-Hosted GPU Breakeven:** `python3 ../../scripts/ai_cost_economics.py`

## Rules
- Tag every number inline as `[FACT - source]`, `[ESTIMATE - formula]`, or `[HYPOTHESIS]`.
- Always report **Net Economics** (revenue minus COGS, CAC, and delivery burn), never vanity GMV.
- Close with the #1 active bottleneck on the Constraint Ladder and 1 unverified assumption to test first.
