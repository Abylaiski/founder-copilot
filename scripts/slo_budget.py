#!/usr/bin/env python3
"""Zero-dependency SLO Error Budget & Downtime Revenue-at-Risk Calculator (stdlib only).

Bridges CTO reliability targets and CFO revenue exposure:
- Allowed downtime per 30d month, 90d quarter, and 365d year
- Current error budget consumed / remaining & freeze-feature alert
- Burn-rate alert threshold (fast 14.4x / slow 6x)
- Revenue at risk per hour of outage and SLA breach cost

Usage:
  slo_budget.py --slo 99.9 --downtime-min 18 --monthly-revenue 120000 [--json]
"""
import argparse
import json
import sys

MIN_PER_MONTH = 30.0 * 24.0 * 60.0
MIN_PER_QUARTER = 90.0 * 24.0 * 60.0
MIN_PER_YEAR = 365.0 * 24.0 * 60.0


def compute_slo(slo_pct, downtime_min=0.0, monthly_revenue=0.0, sla_penalty_pct=0.0, avg_mttr_min=None):
    if not (0.0 < slo_pct < 100.0):
        raise ValueError("slo_pct must be strictly between 0 and 100")
    if downtime_min < 0 or monthly_revenue < 0 or sla_penalty_pct < 0:
        raise ValueError("downtime_min, monthly_revenue, and sla_penalty_pct must be non-negative")

    err_fraction = (100.0 - slo_pct) / 100.0
    budget_month_min = MIN_PER_MONTH * err_fraction
    budget_quarter_min = MIN_PER_QUARTER * err_fraction
    budget_year_min = MIN_PER_YEAR * err_fraction

    consumed_pct = (downtime_min / budget_month_min * 100.0) if budget_month_min > 0 else 0.0
    remaining_min = budget_month_min - downtime_min
    remaining_pct = max(0.0, 100.0 - consumed_pct)
    achieved_pct = (1.0 - downtime_min / MIN_PER_MONTH) * 100.0

    rev_per_hour = (monthly_revenue / (30.0 * 24.0)) if monthly_revenue > 0 else 0.0
    direct_rev_at_risk = rev_per_hour * (downtime_min / 60.0)
    sla_breach = downtime_min > budget_month_min
    sla_penalty_cost = (monthly_revenue * (sla_penalty_pct / 100.0)) if sla_breach else 0.0

    if consumed_pct >= 100.0:
        status = "EXHAUSTED"
        policy = "Freeze non-critical features; focus on reliability fixes and postmortem."
    elif consumed_pct >= 80.0:
        status = "CRITICAL"
        policy = "Remaining budget <20%; halt risky deploys and fix top failure mode."
    elif consumed_pct >= 50.0:
        status = "WATCH"
        policy = "Tighten canary rollouts and review recent error-rate trend."
    else:
        status = "HEALTHY"
        policy = "Error budget healthy; continue normal feature shipping velocity."

    incidents_to_burn = None
    if avg_mttr_min is not None and avg_mttr_min > 0:
        incidents_to_burn = round(budget_month_min / avg_mttr_min, 2)

    return {
        "slo_target_pct": round(slo_pct, 4),
        "achieved_pct_30d": round(achieved_pct, 4),
        "budget_minutes": {
            "month_30d": round(budget_month_min, 2),
            "quarter_90d": round(budget_quarter_min, 2),
            "year_365d": round(budget_year_min, 2),
        },
        "downtime_min_30d": round(downtime_min, 2),
        "remaining_min_30d": round(remaining_min, 2),
        "consumed_pct": round(consumed_pct, 2),
        "remaining_pct": round(remaining_pct, 2),
        "status": status,
        "policy": policy,
        "burn_rate_alerts": {
            "fast_1h_err_pct": round(err_fraction * 14.4 * 100.0, 4),
            "slow_6h_err_pct": round(err_fraction * 6.0 * 100.0, 4),
        },
        "incidents_to_exhaust_month": incidents_to_burn,
        "revenue_exposure": {
            "revenue_per_hour": round(rev_per_hour, 2),
            "direct_loss_est": round(direct_rev_at_risk, 2),
            "sla_breach": sla_breach,
            "sla_penalty_cost": round(sla_penalty_cost, 2),
            "total_exposure_est": round(direct_rev_at_risk + sla_penalty_cost, 2),
        },
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="SLO error budget & downtime revenue-at-risk calculator")
    ap.add_argument("--slo", type=float, required=True, help="Target uptime %% e.g. 99.9")
    ap.add_argument("--downtime-min", type=float, default=0.0, help="Downtime minutes in last 30d")
    ap.add_argument("--monthly-revenue", type=float, default=0.0, help="Monthly revenue at risk")
    ap.add_argument("--sla-penalty-pct", type=float, default=0.0, help="SLA credit %% on breach")
    ap.add_argument("--mttr-min", type=float, default=None, help="Average MTTR minutes per incident")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    try:
        res = compute_slo(
            slo_pct=args.slo,
            downtime_min=args.downtime_min,
            monthly_revenue=args.monthly_revenue,
            sla_penalty_pct=args.sla_penalty_pct,
            avg_mttr_min=args.mttr_min,
        )
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        b = res["budget_minutes"]
        rev = res["revenue_exposure"]
        print(
            f"SLO {res['slo_target_pct']}% | status={res['status']} | "
            f"budget_30d={b['month_30d']}m (90d={b['quarter_90d']}m, 365d={b['year_365d']}m)"
        )
        print(
            f"  consumed={res['consumed_pct']}% ({res['downtime_min_30d']}m used, "
            f"{res['remaining_min_30d']}m left) | achieved={res['achieved_pct_30d']}%"
        )
        if args.monthly_revenue > 0:
            print(
                f"  revenue/hr={rev['revenue_per_hour']} | direct_est={rev['direct_loss_est']} | "
                f"sla_penalty={rev['sla_penalty_cost']} | total={rev['total_exposure_est']}"
            )
        print(f"  policy: {res['policy']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
