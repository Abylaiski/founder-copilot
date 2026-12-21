#!/usr/bin/env python3
"""Token & API Cost Savings Calculator for Founder Copilot (2nd Brain).

Zero external dependencies (Python 3 stdlib only). Measures real token/cost savings
on ANY local repository (`--repo .`) or custom parameters, comparing a realistic
`smart grep + top-3 files` agent against Founder Copilot's pre-context budgeted
2nd Brain (`memory_graph.py --max-chars 1800`).

Usage:
  python3 scripts/savings.py --repo . --turns-per-day 40 --model claude-sonnet
  python3 scripts/savings.py --files 120 --avg-file-tokens 2200 --turns-per-day 60 --price-per-1m 15
"""
import argparse
import json
import os
import sys

# Indicative uncached input token prices ($ per 1M input tokens)
MODEL_PRICES = {
    "claude-opus": 15.0,
    "claude-sonnet": 3.0,
    "gpt-5": 5.0,
    "gemini-pro": 2.5,
    "custom": 3.0,
}

SKIP_DIRS = {".git", ".agent", "__pycache__", "node_modules", ".venv", "venv", "dist", "build"}


def scan_repo_tokens(repo_path, max_files=500):
    files = []
    for root, dirs, fnames in os.walk(repo_path):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("."))
        for fn in sorted(fnames):
            if fn.endswith((".py", ".md", ".ts", ".tsx", ".js", ".jsx", ".go", ".rs", ".java", ".json", ".yaml", ".yml")):
                fp = os.path.join(root, fn)
                try:
                    size = os.path.getsize(fp)
                except OSError:
                    continue
                if size > 0 and size <= 500_000:
                    files.append(max(1, round(size / 4.0)))
                    if len(files) >= max_files:
                        break
        if len(files) >= max_files:
            break
    if not files:
        return 0, 0, 0
    files.sort(reverse=True)
    total_tok = sum(files)
    avg_tok = round(total_tok / len(files))
    # Realistic smart grep+top-3 read opens ~3 representative files (use median-upper slice, not extreme outliers)
    mid_idx = max(0, len(files) // 4)
    sample = files[mid_idx:mid_idx + 3] or files[:3]
    grep_top3_tok = sum(sample)
    return len(files), avg_tok, grep_top3_tok


def calculate_savings(
    file_count,
    grep_top3_tokens,
    graph_query_tokens=360,
    turns_per_day=40,
    work_days_per_month=22,
    price_per_1m=3.0,
    retrieval_share=0.6,
):
    """Calculate monthly token and USD savings vs realistic smart grep+top-3 agent."""
    retrieval_turns_mo = max(1, round(turns_per_day * work_days_per_month * retrieval_share))
    saved_per_turn = max(0, grep_top3_tokens - graph_query_tokens)
    reduction_pct = round((saved_per_turn / grep_top3_tokens) * 100.0, 1) if grep_top3_tokens > 0 else 0.0

    baseline_tokens_mo = grep_top3_tokens * retrieval_turns_mo
    copilot_tokens_mo = graph_query_tokens * retrieval_turns_mo
    saved_tokens_mo = saved_per_turn * retrieval_turns_mo

    baseline_usd_mo = round((baseline_tokens_mo / 1_000_000.0) * price_per_1m, 2)
    copilot_usd_mo = round((copilot_tokens_mo / 1_000_000.0) * price_per_1m, 2)
    saved_usd_mo = round(baseline_usd_mo - copilot_usd_mo, 2)

    return {
        "files_scanned": file_count,
        "retrieval_turns_per_month": retrieval_turns_mo,
        "grep_top3_tokens_per_turn": grep_top3_tokens,
        "second_brain_tokens_per_turn": graph_query_tokens,
        "token_reduction_pct": reduction_pct,
        "baseline_tokens_per_month": baseline_tokens_mo,
        "second_brain_tokens_per_month": copilot_tokens_mo,
        "saved_tokens_per_month": saved_tokens_mo,
        "price_per_1m_usd": price_per_1m,
        "baseline_usd_per_month": baseline_usd_mo,
        "second_brain_usd_per_month": copilot_usd_mo,
        "saved_usd_per_month": saved_usd_mo,
        "saved_usd_per_year": round(saved_usd_mo * 12.0, 2),
    }


def render_box(res, model_label):
    lines = [
        "+------------------------------------------------------------------+",
        "|  FOUNDER COPILOT - 2ND BRAIN TOKEN & COST SAVINGS CALCULATOR     |",
        "+------------------------------------------------------------------+",
        f"|  Workspace scanned:      {res['files_scanned']:<6} code/doc files                    |",
        f"|  Retrieval turns / mo:   {res['retrieval_turns_per_month']:<6} turns ({model_label} @ ${res['price_per_1m_usd']:.2f}/1M)   |",
        "+------------------------------------------------------------------+",
        f"|  Smart grep+top-3 / turn: {res['grep_top3_tokens_per_turn']:>8,} tokens                         |",
        f"|  2nd Brain capped / turn: {res['second_brain_tokens_per_turn']:>8,} tokens (-{res['token_reduction_pct']:>4.1f}%)               |",
        "+------------------------------------------------------------------+",
        f"|  Tokens saved / month:   {res['saved_tokens_per_month']:>10,} tokens                       |",
        f"|  API cost saved / month: ${res['saved_usd_per_month']:>8.2f}  (${res['saved_usd_per_year']:>9.2f} / year)      |",
        "+------------------------------------------------------------------+",
    ]
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description="Compute real 2nd Brain token & API cost savings on your repo")
    p.add_argument("--repo", default="", help="Path to local repo to measure real file token sizes")
    p.add_argument("--files", type=int, default=50, help="Fallback file count if --repo is not passed")
    p.add_argument("--avg-file-tokens", type=int, default=2200, help="Fallback avg tokens/file if --repo is not passed")
    p.add_argument("--graph-tokens", type=int, default=360, help="2nd Brain capped query output tokens (default 360)")
    p.add_argument("--turns-per-day", type=int, default=40, help="Agent turns per workday (default 40)")
    p.add_argument("--work-days", type=int, default=22, help="Workdays per month (default 22)")
    p.add_argument("--model", choices=sorted(MODEL_PRICES.keys()), default="claude-sonnet")
    p.add_argument("--price-per-1m", type=float, default=None, help="Override input price ($ per 1M tokens)")
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)

    price = a.price_per_1m if a.price_per_1m is not None else MODEL_PRICES[a.model]
    if a.repo:
        if not os.path.isdir(a.repo):
            raise SystemExit(f"Error: repo directory not found: {a.repo}")
        fcount, _, grep_top3 = scan_repo_tokens(a.repo)
        if fcount == 0:
            raise SystemExit(f"Error: no supported code/doc files found in {a.repo}")
    else:
        fcount = a.files
        grep_top3 = a.avg_file_tokens * 3

    res = calculate_savings(
        file_count=fcount,
        grep_top3_tokens=grep_top3,
        graph_query_tokens=a.graph_tokens,
        turns_per_day=a.turns_per_day,
        work_days_per_month=a.work_days,
        price_per_1m=price,
    )
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        print(render_box(res, a.model))


if __name__ == "__main__":
    main()
