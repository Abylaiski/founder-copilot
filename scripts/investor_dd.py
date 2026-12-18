#!/usr/bin/env python3
"""Investor Due Diligence & Portfolio Return Calculator (VC / PE / Family Office).

Zero external dependencies (Python 3 stdlib only). Computes:
1. Portfolio / Deal Returns: MOIC, TVPI, DPI, RVPI, and exact IRR (Newton-Raphson).
2. Red-Flag Due Diligence Audit (0-100 Deal Quality Score): flags customer concentration,
   services disguised as ARR, NRR decay, high burn multiple, dead cap-table equity,
   and unverified tech/automation claims.

Usage:
  investor_dd.py --example > deal.json
  investor_dd.py --input deal.json [--json]
"""
import argparse
import json
import os
import sys

EXAMPLE_DEAL = {
    "deal_name": "Acme B2B SaaS Series A",
    "invested_capital": 2000000,
    "distributed_cash": 500000,
    "residual_nav": 6500000,
    "cashflows": [-2000000, 0, 200000, 300000, 6500000],
    "metrics": {
        "arr": 3000000,
        "services_revenue_share": 0.12,
        "top1_customer_share": 0.14,
        "top3_customer_share": 0.32,
        "gross_margin": 0.76,
        "nrr": 1.12,
        "net_burn_multiple": 1.2,
        "dead_equity_share": 0.04,
        "tech_verified_live": True,
        "backchannel_refs_done": True,
    },
}


def compute_irr(cashflows, guess=0.2, max_iter=100, tol=1e-7):
    """Compute exact periodic IRR via Newton-Raphson with bisection fallback."""
    if not cashflows or len(cashflows) < 2:
        return None
    if not (any(c < 0 for c in cashflows) and any(c > 0 for c in cashflows)):
        return None

    def npv(r):
        return sum(cf / ((1.0 + r) ** t) for t, cf in enumerate(cashflows))

    def d_npv(r):
        return sum(-t * cf / ((1.0 + r) ** (t + 1)) for t, cf in enumerate(cashflows) if t > 0)

    r = guess
    for _ in range(max_iter):
        if r <= -0.99:
            break
        val = npv(r)
        if abs(val) < tol:
            return round(r, 4)
        der = d_npv(r)
        if abs(der) < 1e-12:
            break
        r = r - val / der

    # Fallback bisection on [-0.95, 10.0]
    lo, hi = -0.95, 10.0
    v_lo, v_hi = npv(lo), npv(hi)
    if v_lo * v_hi > 0:
        return None
    for _ in range(80):
        mid = (lo + hi) / 2.0
        v_mid = npv(mid)
        if abs(v_mid) < tol:
            return round(mid, 4)
        if v_lo * v_mid <= 0:
            hi, v_hi = mid, v_mid
        else:
            lo, v_lo = mid, v_mid
    return round((lo + hi) / 2.0, 4)


def audit_deal(data):
    inv = float(data.get("invested_capital") or 0.0)
    dist = float(data.get("distributed_cash") or 0.0)
    nav = float(data.get("residual_nav") or 0.0)
    cfs = data.get("cashflows") or []

    dpi = round(dist / inv, 3) if inv > 0 else None
    rvpi = round(nav / inv, 3) if inv > 0 else None
    tvpi = round((dist + nav) / inv, 3) if inv > 0 else None
    moic = tvpi
    irr = compute_irr([float(x) for x in cfs]) if cfs else None

    m = data.get("metrics") or {}
    score = 100
    red_flags = []

    def flag(code, penalty, msg):
        nonlocal score
        score = max(0, score - penalty)
        red_flags.append({"code": code, "penalty": penalty, "detail": msg})

    svc = float(m.get("services_revenue_share", 0.0))
    if svc > 0.20:
        flag("SERVICES_AS_ARR", 18, f"Non-recurring/services share is {svc:.0%} (>20%): ARR multiple overstated.")

    top1 = float(m.get("top1_customer_share", 0.0))
    if top1 > 0.25:
        flag("SINGLE_CUSTOMER_CLIFF", 20, f"Top-1 customer is {top1:.0%} of revenue (>25% binary churn risk).")

    top3 = float(m.get("top3_customer_share", 0.0))
    if top3 > 0.50:
        flag("TOP3_CONCENTRATION", 12, f"Top-3 customers represent {top3:.0%} of revenue (>50%).")

    gm = float(m.get("gross_margin", 1.0))
    if gm < 0.60:
        flag("LOW_GROSS_MARGIN", 12, f"Gross margin is {gm:.0%} (<60% software benchmark; check hidden COGS).")

    nrr = float(m.get("nrr", 1.0))
    if nrr < 0.90:
        flag("NRR_DECAY", 20, f"Net Revenue Retention is {nrr:.0%} (<90% leaky bucket).")

    bm = float(m.get("net_burn_multiple", 0.0))
    if bm > 2.0:
        flag("HIGH_BURN_MULTIPLE", 15, f"Net Burn Multiple is {bm:.2f}x (>2.0x capital incineration).")

    dead = float(m.get("dead_equity_share", 0.0))
    if dead > 0.15:
        flag("DEAD_EQUITY", 12, f"Dead cap-table equity is {dead:.0%} (>15%).")

    if m.get("tech_verified_live") is False:
        flag("POTEMKIN_TECH_RISK", 20, "Live production pipeline/AI has NOT been verified (Potemkin tech risk).")

    if m.get("backchannel_refs_done") is False:
        flag("NO_BACKCHANNEL_REFS", 10, "No independent backchannel references completed.")

    verdict = "INVESTABLE" if score >= 75 else ("CONDITIONAL / REPRICE" if score >= 50 else "PASS / HIGH RISK")
    return {
        "deal_name": data.get("deal_name", "Unnamed Deal"),
        "returns": {"moic": moic, "tvpi": tvpi, "dpi": dpi, "rvpi": rvpi, "irr": irr},
        "dd_score": score,
        "verdict": verdict,
        "red_flags": red_flags,
    }


def main(argv=None):
    p = argparse.ArgumentParser(description="Investor Due Diligence & Portfolio Return Calculator")
    p.add_argument("--input", help="Path to deal JSON file")
    p.add_argument("--example", action="store_true", help="Print example deal JSON to stdout")
    p.add_argument("--json", action="store_true", help="Output JSON")
    a = p.parse_args(argv)

    if a.example:
        print(json.dumps(EXAMPLE_DEAL, indent=2))
        return
    if not a.input or not os.path.isfile(a.input):
        raise SystemExit("Error: pass --input <deal.json> or --example")

    with open(a.input, encoding="utf-8") as fh:
        data = json.load(fh)
    res = audit_deal(data)
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return
    r = res["returns"]
    irr_s = f"{r['irr'] * 100:.1f}%" if r["irr"] is not None else "n/a"
    print(f"# Investor DD: {res['deal_name']}")
    print(f"Returns: MOIC/TVPI={r['tvpi']}x | DPI={r['dpi']}x | RVPI={r['rvpi']}x | IRR={irr_s}")
    print(f"DD Score: {res['dd_score']}/100 -> {res['verdict']}")
    for f in res["red_flags"]:
        print(f"  [-{f['penalty']}] {f['code']}: {f['detail']}")


if __name__ == "__main__":
    main()
