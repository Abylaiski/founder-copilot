---
name: fc-gtm-pricing
description: >-
  Focused GTM, pricing, discount trap, and margin sensitivity workflow powered by Founder Copilot zero-dependency Python stdlib calculators and anti-slop outbound copy checks.
---

# Founder Copilot: GTM & Pricing (`fc-gtm-pricing`)

Thin entry skill into `founder-copilot`. Match the user's prompt language for all replies and generated docs.

## Tools (Python 3 stdlib, 0 dependencies)
- **Price / Discount / Margin Sensitivity:** `python3 ../../scripts/pricing_sensitivity.py --price 100 --cogs 25 --customers 200`
- **Unit Economics by Segment:** `python3 ../../scripts/segment_economics.py`
- **Market Sizing (Monte Carlo):** `python3 ../../scripts/market_size.py`
- **Outbound Copy Anti-Slop Audit:** `python3 ../../scripts/anti_slop_audit.py --text "<draft>" --profile human --fix`

## Workflow
1. Never offer a discount without running `pricing_sensitivity.py` to expose the exact breakeven volume lift required.
2. Tie pricing tiers to the active value metric and Constraint Ladder bottleneck (`../../references/profit-playbook.md`).
3. Pass Reality & Friction Gate and `anti_slop_audit.py` before publishing positioning or outreach.
