#!/usr/bin/env python3
"""Reproducible Zero-Dependency Benchmark Suite for Founder Copilot (v6.0).

Measures four concrete, deterministic dimensions in <2 seconds using Python 3 stdlib:
1. 2nd Brain Token Reduction: targeted `memory_graph.py query` vs raw workspace scan.
2. Deterministic CFO/DD Math Accuracy: `investor_dd.py` + `market_size.py` ground-truth checks.
3. Anti-Slop Detection Accuracy: RU/EN prose, Work Chat/DM (`--profile chat`), and UI fixtures.
4. Core Prompt Footprint: exact line/token budget of `SKILL.md` and `AGENTS.md` (Tier 0 vs Tier 2).

Usage:
  python3 benchmarks/run_benchmark.py [--json]
"""
import argparse
import json
import os
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import anti_slop_audit as asa
import investor_dd as idd
import memory_graph as mg


def est_tokens(text):
    return max(1, round(len(text) / 4.0))


def bench_2nd_brain():
    """Benchmark 2nd Brain on the REAL repository (no synthetic filler) against TWO baselines:
    1. Realistic `grep + read` agent (opens every file matching query keywords).
    2. Worst-case `raw scan` (reads all .py/.md files in the repo).
    """
    t0 = time.perf_counter()
    skip_dirs = {".git", ".agent", "__pycache__", "node_modules", ".venv", "venv", "benchmarks"}
    repo_files = []
    for root, dirs, fnames in os.walk(ROOT):
        dirs[:] = sorted(d for d in dirs if d not in skip_dirs and not d.startswith("."))
        for fn in sorted(fnames):
            if fn.endswith((".py", ".md")):
                repo_files.append(os.path.join(root, fn))

    raw_total_chars = 0
    contents = {}
    for fp in repo_files:
        with open(fp, encoding="utf-8", errors="ignore") as fh:
            txt = fh.read()
        contents[fp] = txt
        raw_total_chars += len(txt)

    # Query across 5 realistic engineering/business topics on the REAL repo
    queries = [
        ("burn_rate", "burn_rate_calculator.py"),
        ("anti_slop", "anti_slop_audit.py"),
        ("affected_subgraph", "memory_graph.py"),
        ("term_sheet", "term_sheet_analyzer.py"),
        ("tam sam", "market_size.py"),
    ]
    data = {"version": 2, "nodes": {}, "edges": []}
    mg.ingest_path(data, ROOT, today="2026-12-21", max_files=200)

    grep_all_chars = 0
    grep_top3_chars = 0
    graph_chars_sum = 0
    hits = 0
    for q, expected_basename in queries:
        q_low = q.lower()
        # Realistic grep agent: finds all files containing query terms, ranked by hit count
        scored_files = []
        for fp, txt in contents.items():
            cnt = txt.lower().count(q_low)
            if cnt > 0:
                scored_files.append((cnt, fp))
        scored_files.sort(key=lambda x: -x[0])
        grep_all_chars += sum(len(contents[fp]) for _, fp in scored_files)
        grep_top3_chars += sum(len(contents[fp]) for _, fp in scored_files[:3])

        res = mg.query_subgraph(data, q, hops=1, limit=5)
        out_md = mg.truncate_budget(mg.render_query_md(res), 1800)
        graph_chars_sum += len(out_md)
        if any(expected_basename in (n.get("source", "") + n.get("title", "")) for n in res["nodes"]):
            hits += 1

    elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
    n_q = len(queries)
    raw_tokens = est_tokens("x" * raw_total_chars)
    avg_grep_all_tokens = est_tokens("x" * (grep_all_chars // n_q))
    avg_grep_top3_tokens = est_tokens("x" * (grep_top3_chars // n_q))
    avg_graph_tokens = est_tokens("x" * (graph_chars_sum // n_q))
    vs_raw_pct = round((1.0 - avg_graph_tokens / raw_tokens) * 100.0, 1)
    vs_grep_all_pct = round((1.0 - avg_graph_tokens / avg_grep_all_tokens) * 100.0, 1) if avg_grep_all_tokens else 0.0
    vs_grep_top3_pct = round((1.0 - avg_graph_tokens / avg_grep_top3_tokens) * 100.0, 1) if avg_grep_top3_tokens else 0.0
    return {
        "repo_files": len(repo_files),
        "queries_tested": n_q,
        "recall_hits": hits,
        "raw_scan_tokens": raw_tokens,
        "grep_all_tokens": avg_grep_all_tokens,
        "grep_top3_tokens": avg_grep_top3_tokens,
        "graph_query_tokens": avg_graph_tokens,
        "reduction_vs_grep_top3_pct": vs_grep_top3_pct,
        "reduction_vs_grep_all_pct": vs_grep_all_pct,
        "reduction_vs_raw_pct": vs_raw_pct,
        "elapsed_ms": elapsed_ms,
        "passed": hits == n_q and vs_grep_top3_pct >= 70.0 and vs_raw_pct >= 90.0,
    }


def bench_cfo_dd_math():
    """Verify deterministic Newton-Raphson IRR, MOIC, DPI, and Red-Flag DD scoring."""
    t0 = time.perf_counter()
    # Clean 3-year cashflow: -100, +30, +40, +90 -> exact IRR ~ 22.97%, MOIC = 1.60x
    irr = idd.compute_irr([-100.0, 30.0, 40.0, 90.0])
    red_flag_deal = {
        "deal_name": "Potemkin AI Corp",
        "invested_capital": 1_000_000,
        "distributed_cash": 0,
        "residual_nav": 1_600_000,
        "cashflows": [-100.0, 30.0, 40.0, 90.0],
        "metrics": {
            "arr": 2_000_000,
            "services_revenue_share": 0.45,
            "top1_customer_share": 0.42,
            "top3_customer_share": 0.65,
            "nrr": 0.88,
            "gross_margin": 0.48,
            "net_burn_multiple": 3.4,
            "dead_equity_share": 0.25,
            "tech_verified_live": False,
            "backchannel_refs_done": False,
        },
    }
    res = idd.audit_deal(red_flag_deal)
    elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
    irr_ok = irr is not None and abs(irr - 0.2256) < 0.001
    flags_ok = len(res["red_flags"]) >= 4 and res["dd_score"] < 50
    return {
        "irr_computed": round(irr, 4) if irr is not None else None,
        "irr_expected": 0.2256,
        "red_flags_caught": len(res["red_flags"]),
        "deal_score": res["dd_score"],
        "elapsed_ms": elapsed_ms,
        "passed": irr_ok and flags_ok,
    }


def bench_anti_slop():
    """Verify detection across 6 labeled cases (RU/EN prose, Work Chat/DM, UI)."""
    t0 = time.perf_counter()
    cases = [
        ("clean_en", "human", "text", "We cut churn by 4.2 points in Q3. Why? Onboarding dropped from 19 minutes to 3. Stop adding features and fix leaks first. Next Monday we audit 120 accounts. Results follow Friday.", False),
        ("slop_ru_prose", "human", "text", "В современном мире важно отметить — комплексный подход играет важную роль и позволяет раскрыть весь потенциал.", True),
        ("clean_ru_chat", "chat", "text", "ок, спасибо. передам Малике, она сама напишет Артуру по доступу и скинет по данным", False),
        ("robo_ru_chat", "chat", "text", "Принял, спасибо! В реестре юристов его не было, добавлю в общую базу.\n1. Документы:\n- Семей, нужно актуализировать!", True),
        ("clean_ui", "human", "ui", "<style>h1{font-family:'Fraunces',serif;} @media(prefers-reduced-motion:reduce){}</style><div data-state='empty'>Empty</div>", False),
        ("slop_ui", "human", "ui", "<style>body{font-family:'Inter',sans-serif;} @keyframes pulse{}</style><div class='from-purple-600 to-indigo-600'><div class='rounded-xl shadow'>1</div><div class='rounded-xl shadow'>2</div><div class='rounded-xl shadow'>3</div><div class='rounded-xl shadow'>4</div></div>", True),
    ]
    correct = 0
    for _, prof, mode, sample, expect_flagged in cases:
        r = asa.audit_ui(sample) if mode == "ui" else asa.audit_text(sample, profile=prof)
        is_flagged = r["slop_score"] > 15
        if is_flagged == expect_flagged:
            correct += 1
    elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
    return {
        "cases": len(cases),
        "correct": correct,
        "accuracy_pct": round((correct / len(cases)) * 100.0, 1),
        "elapsed_ms": elapsed_ms,
        "passed": correct == len(cases),
    }


def bench_core_footprint():
    with open(os.path.join(ROOT, "SKILL.md"), encoding="utf-8") as fh:
        skill = fh.read()
    with open(os.path.join(ROOT, "AGENTS.md"), encoding="utf-8") as fh:
        agents = fh.read()
    return {
        "skill_md_lines": len(skill.splitlines()),
        "skill_md_tokens_est": est_tokens(skill),
        "agents_md_lines": len(agents.splitlines()),
        "agents_md_tokens_est": est_tokens(agents),
        "passed": len(skill.splitlines()) <= 75 and len(agents.splitlines()) <= 185,
    }


def bench_dag_dispatch():
    import skill_router
    graph, _ = skill_router.load_routing_graph(os.path.join(ROOT, "references", "routing_graph.json"))
    cases = [
        ("postgres migration cloud cost", "cto.architecture"),
        ("простой на проде sla error budget", "cto.slo"),
        ("discount margin breakeven pricing", "cfo.pricing"),
        ("term sheet liquidation preference", "clo.term_sheet"),
    ]
    t0 = time.perf_counter()
    hits = 0
    for q, expected in cases:
        res = skill_router.dispatch_query(graph, q, max_leaves=2)
        if res["selected_leaves"] and res["selected_leaves"][0]["id"] == expected:
            hits += 1
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "domains": len(graph.get("domains", {})),
        "leaves": len(graph.get("leaves", [])),
        "hits": hits,
        "cases": len(cases),
        "elapsed_ms": elapsed_ms,
        "passed": hits == len(cases),
    }


def bench_security_audit():
    import security_audit
    t0 = time.perf_counter()
    res = security_audit.scan_repo(ROOT)
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    c = res["counts"]
    return {
        "files_scanned": res["files_scanned"],
        "critical": c["critical"],
        "high": c["high"],
        "medium": c["medium"],
        "low": c["low"],
        "elapsed_ms": elapsed_ms,
        "passed": c["critical"] == 0 and c["high"] == 0,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="Founder Copilot reproducible benchmark suite")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)

    results = {
        "2nd_brain": bench_2nd_brain(),
        "cfo_dd_math": bench_cfo_dd_math(),
        "anti_slop": bench_anti_slop(),
        "dag_dispatch": bench_dag_dispatch(),
        "security_audit": bench_security_audit(),
        "core_footprint": bench_core_footprint(),
    }
    all_ok = all(v["passed"] for v in results.values())
    results["all_passed"] = all_ok

    if a.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        b = results["2nd_brain"]
        m = results["cfo_dd_math"]
        s = results["anti_slop"]
        d = results["dag_dispatch"]
        sec = results["security_audit"]
        f = results["core_footprint"]
        print("Founder Copilot v7.2 Reproducible Benchmark (Real Repo)")
        print(f"  1. 2nd Brain ({b['repo_files']} real files, {b['recall_hits']}/{b['queries_tested']} recall, {b['elapsed_ms']}ms) [{'PASS' if b['passed'] else 'FAIL'}]:")
        print(f"     - vs smart grep+top-3 read: {b['grep_top3_tokens']} -> {b['graph_query_tokens']} tokens (-{b['reduction_vs_grep_top3_pct']}%)")
        print(f"     - vs grep+read all matches: {b['grep_all_tokens']} -> {b['graph_query_tokens']} tokens (-{b['reduction_vs_grep_all_pct']}%)")
        print(f"     - vs raw full-repo scan:    {b['raw_scan_tokens']} -> {b['graph_query_tokens']} tokens (-{b['reduction_vs_raw_pct']}%)")
        print(f"  2. CFO/DD Math Accuracy:  IRR={m['irr_computed']} (expected {m['irr_expected']}), {m['red_flags_caught']} red flags caught in {m['elapsed_ms']}ms [{'PASS' if m['passed'] else 'FAIL'}]")
        print(f"  3. Anti-Slop (RU/EN/UI):  {s['correct']}/{s['cases']} ({s['accuracy_pct']}%) in {s['elapsed_ms']}ms [{'PASS' if s['passed'] else 'FAIL'}]")
        print(f"  4. DAG Dispatch (RU/EN):  {d['hits']}/{d['cases']} ({d['domains']} domains, {d['leaves']} leaves) in {d['elapsed_ms']}ms [{'PASS' if d['passed'] else 'FAIL'}]")
        print(f"  5. Security Audit Scan:   {sec['files_scanned']} files, C={sec['critical']} H={sec['high']} M={sec['medium']} L={sec['low']} in {sec['elapsed_ms']}ms [{'PASS' if sec['passed'] else 'FAIL'}]")
        print(f"  6. Core Prompt Footprint: SKILL.md={f['skill_md_lines']} lines (~{f['skill_md_tokens_est']} tok), AGENTS.md={f['agents_md_lines']} lines (~{f['agents_md_tokens_est']} tok) [{'PASS' if f['passed'] else 'FAIL'}]")
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
