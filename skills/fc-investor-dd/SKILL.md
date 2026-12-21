---
name: fc-investor-dd
description: >-
  Investor red-flag Due Diligence (MOIC, TVPI, DPI, RVPI, Newton-Raphson IRR, 0-100 Deal Quality Score) and hostile Term Sheet clause analyzer powered by Founder Copilot zero-dependency Python stdlib scripts.
---

# Founder Copilot: Investor DD & Term Sheet Audit (`fc-investor-dd`)

Thin entry skill into `founder-copilot`. Read `../../references/power-scale-playbook.md` for red-flag diligence patterns and match the user's language.

## Tools (Python 3 stdlib, 0 dependencies)
- **Portfolio & Deal Quality Audit (MOIC/TVPI/DPI/RVPI/IRR + red flags):**
  `python3 ../../scripts/investor_dd.py`
- **Hostile Term Sheet Clause Analyzer (liquidation prefs, full-ratchet, participating pref):**
  `python3 ../../scripts/term_sheet_analyzer.py`
- **Cap Table & Dilution Stress Test:**
  `python3 ../../scripts/fundraising_model.py`

## Rules
- Never trust pitch claims or blended churn without raw cohort verification (`scripts/cohort_analysis.py`).
- Flag `SERVICES_AS_ARR`, `SINGLE_CUSTOMER_CLIFF`, `POTEMKIN_TECH_RISK`, `NRR_DECAY`, `HIGH_BURN_MULTIPLE`, and `DEAD_EQUITY` explicitly.
- Close with a Go / Pass / Re-price verdict and the top 3 diligence questions that could kill the deal.
