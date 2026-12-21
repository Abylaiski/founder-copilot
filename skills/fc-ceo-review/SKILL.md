---
name: fc-ceo-review
description: >-
  Focused CEO/CPO strategic plan and product review powered by Founder Copilot. Applies the Reality & Friction Gate, 4 Scope Modes (EXPAND/SELECTIVE/HOLD/REDUCE), 7-step Anti-Bloat Decision Ladder, and Net Economics check before committing engineering or capital.
---

# Founder Copilot: CEO / CPO Plan Review (`fc-ceo-review`)

Thin entry skill into `founder-copilot`. Match the user's prompt language for all replies and generated docs.

## Workflow
1. Read `../../AGENTS.md` Sections 3, 5, and 7 (Profit Doctrine, Hard Stops, Cognitive Integrity).
2. Select explicit **Scope Mode**: `EXPAND` (bet big on moat), `SELECTIVE` (core + 1-2 high-ROI bets), `HOLD` (lock scope, zero creep), or `REDUCE` (cut to minimal cash/learning path).
3. Run the **Reality & Friction Gate**:
   - Capability Truth (does the asset physically do what is claimed?).
   - Status-Quo Benchmark (price and switching friction vs. "good enough as-is").
   - Adversarial Abuse Test (how buyers, competitors, or regulators break it).
4. Score competing bets with `python3 ../../scripts/opportunity_score.py` (never black-box RICE).
5. Close with **Anti-Consensus BLUF**, **Next-Monday Actions**, **Hard Non-Goals**, and a 2-line **Skip Receipt** (what was deliberately cut + 1 unverified risk).
