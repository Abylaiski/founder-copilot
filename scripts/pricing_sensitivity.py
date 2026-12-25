#!/usr/bin/env python3
"""Zero-dependency Pricing, Discount & Margin Sensitivity Simulator (stdlib only).

Computes exact break-even volume/conversion changes and monthly gross profit delta
when changing price or offering discounts:
- Discount trap: how much extra volume you MUST sell to preserve gross profit dollars
- Price-hike tolerance: how much customer churn you can absorb without losing gross profit
- Scenario matrix across price deltas (-20% to +30%)

Usage:
  pricing_sensitivity.py --price 100 --cogs 25 --customers 200 [--deltas -20,-10,0,10,20] [--json]
"""
import argparse
import json
import sys


def compute_sensitivity(price, cogs, customers, deltas_pct, monthly_churn_pct=0.0):
    if price <= 0 or customers < 0 or cogs < 0:
        raise ValueError("price must be > 0; cogs and customers must be >= 0")
    if price <= cogs:
        raise ValueError("price must exceed cogs for positive baseline unit contribution")

    base_cm = price - cogs
    base_gm_pct = (base_cm / price) * 100.0
    base_rev = price * customers
    base_gp = base_cm * customers

    rows = []
    for d in deltas_pct:
        new_price = price * (1.0 + d / 100.0)
        new_cm = new_price - cogs
        if new_cm <= 0:
            rows.append({
                "price_delta_pct": d,
                "new_price": round(new_price, 2),
                "new_gm_pct": round((new_cm / new_price) * 100.0, 2) if new_price > 0 else None,
                "unit_margin": round(new_cm, 2),
                "breakeven_volume_delta_pct": None,
                "gp_at_flat_volume": round(new_cm * customers, 2),
                "gp_delta_pct_flat": -100.0,
                "note": "NEGATIVE_CONTRIBUTION",
            })
            continue
        needed_customers = base_gp / new_cm
        vol_delta_pct = ((needed_customers / customers) - 1.0) * 100.0 if customers > 0 else 0.0
        gp_flat = new_cm * customers
        gp_delta_pct = ((gp_flat / base_gp) - 1.0) * 100.0 if base_gp > 0 else 0.0
        rows.append({
            "price_delta_pct": d,
            "new_price": round(new_price, 2),
            "new_gm_pct": round((new_cm / new_price) * 100.0, 2),
            "unit_margin": round(new_cm, 2),
            "breakeven_volume_delta_pct": round(vol_delta_pct, 2),
            "gp_at_flat_volume": round(gp_flat, 2),
            "gp_delta_pct_flat": round(gp_delta_pct, 2),
            "note": "OK",
        })

    return {
        "baseline": {
            "price": round(price, 2),
            "cogs": round(cogs, 2),
            "unit_margin": round(base_cm, 2),
            "gross_margin_pct": round(base_gm_pct, 2),
            "customers": customers,
            "revenue": round(base_rev, 2),
            "gross_profit": round(base_gp, 2),
            "monthly_churn_pct": round(monthly_churn_pct, 2),
        },
        "scenarios": rows,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="Pricing, discount & gross profit sensitivity matrix")
    ap.add_argument("--price", type=float, required=True, help="Current unit price")
    ap.add_argument("--cogs", type=float, required=True, help="Variable cost per unit")
    ap.add_argument("--customers", type=float, default=100.0, help="Current active customers/units")
    ap.add_argument("--deltas", default="-20,-10,0,10,20,30", help="Comma-separated price %% deltas")
    ap.add_argument("--churn-pct", type=float, default=0.0, help="Baseline monthly churn %% (reference)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    try:
        deltas = [float(x.strip()) for x in args.deltas.split(",") if x.strip()]
        res = compute_sensitivity(
            price=args.price,
            cogs=args.cogs,
            customers=args.customers,
            deltas_pct=deltas,
            monthly_churn_pct=args.churn_pct,
        )
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        b = res["baseline"]
        print(
            f"baseline: price={b['price']} cogs={b['cogs']} GM={b['gross_margin_pct']}% | "
            f"units={b['customers']} rev={b['revenue']} GP={b['gross_profit']}"
        )
        print("  delta% | new_price | GM%    | breakeven_vol% | GP_flat    | GP_delta%")
        for r in res["scenarios"]:
            bv = "IMPOSSIBLE" if r["breakeven_volume_delta_pct"] is None else f"{r['breakeven_volume_delta_pct']:+.1f}%"
            gm = "N/A" if r["new_gm_pct"] is None else f"{r['new_gm_pct']:.1f}%"
            print(
                f"  {r['price_delta_pct']:+5.1f}% | {r['new_price']:9.2f} | {gm:>6} | "
                f"{bv:>14} | {r['gp_at_flat_volume']:10.2f} | {r['gp_delta_pct_flat']:+8.1f}%"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
