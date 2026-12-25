import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import memory_graph as mg


class MemoryGraphTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.graph_path = os.path.join(self.tmp.name, "graph.json")
        self.map_path = os.path.join(self.tmp.name, "MAP.md")

    def tearDown(self):
        self.tmp.cleanup()

    def test_upsert_link_and_multihop_bm25_ppr_query(self):
        data = mg.load_graph(self.graph_path)
        mg.upsert_node(data, "pricing-v2", "decision", "Tiered Pricing",
                       "3 tiers with enterprise SLA", source="docs/pricing.md",
                       tags=["pricing", "revenue"], today="2026-10-01")
        mg.upsert_node(data, "enterprise-sla", "constraint", "Enterprise SLA",
                       "99.9% uptime required for tier 3", source="docs/sla.md",
                       tags=["sla"], today="2026-10-01")
        mg.upsert_node(data, "oncall-cost", "risk", "On-call Burn",
                       "24/7 rotation adds $4k/mo fixed cost", source="docs/ops.md",
                       tags=["ops", "cost"], today="2026-10-01")
        mg.upsert_edge(data, "pricing-v2", "enterprise-sla", "depends_on", today="2026-10-01")
        mg.upsert_edge(data, "enterprise-sla", "oncall-cost", "informs", today="2026-10-01")

        res1 = mg.query_subgraph(data, "pricing", hops=1)
        self.assertEqual({n["id"] for n in res1["nodes"]}, {"pricing-v2", "enterprise-sla"})

        res2 = mg.query_subgraph(data, "pricing", hops=2)
        self.assertEqual({n["id"] for n in res2["nodes"]}, {"pricing-v2", "enterprise-sla", "oncall-cost"})
        self.assertEqual(res2["sources"], ["docs/ops.md", "docs/pricing.md", "docs/sla.md"])
        # PPR scores must be populated and positive
        self.assertTrue(all(n["rank_score"] > 0 for n in res2["nodes"]))

    def test_sha256_staleness_and_missing_source_detection(self):
        src_file = os.path.join(self.tmp.name, "spec.md")
        with open(src_file, "w", encoding="utf-8") as fh:
            fh.write("Version 1 specification\n")

        data = mg.load_graph(self.graph_path)
        node = mg.upsert_node(data, "spec-v1", "file", "Spec V1", "Initial spec", source=src_file, today="2026-12-01")
        self.assertTrue(node["source_sha256"])
        self.assertEqual(mg.check_source_freshness(node), "ok")

        # Modify source file -> must flip to 'stale'
        with open(src_file, "w", encoding="utf-8") as fh:
            fh.write("Version 2 specification with breaking changes\n")
        self.assertEqual(mg.check_source_freshness(node), "stale")
        rep = mg.verify_graph(data)
        self.assertEqual([s["id"] for s in rep["stale"]], ["spec-v1"])

        # Delete source file -> must flip to 'missing'
        os.remove(src_file)
        self.assertEqual(mg.check_source_freshness(node), "missing")
        rep2 = mg.verify_graph(data)
        self.assertEqual([m["id"] for m in rep2["missing"]], ["spec-v1"])

    def test_duplicate_node_detection(self):
        data = mg.load_graph(self.graph_path)
        mg.upsert_node(data, "pricing-model", "decision", "Enterprise Pricing Model",
                       "Annual subscription with custom SLA and onboarding", tags=["pricing", "sla"], today="2026-12-01")
        dups = mg.find_similar_nodes(
            data,
            title="Enterprise Pricing Model v2",
            summary="Annual subscription with custom SLA",
            tags=["pricing", "sla"],
            exclude_id="pricing-model-v2",
            threshold=0.45,
        )
        self.assertTrue(len(dups) >= 1)
        self.assertEqual(dups[0][1], "pricing-model")

    def test_duplicate_edge_and_node_weight_increment(self):
        data = mg.load_graph(self.graph_path)
        n1 = mg.upsert_node(data, "core-api", "file", "Core API", "Main entrypoint", today="2026-11-01")
        self.assertEqual(n1["weight"], 1)
        n2 = mg.upsert_node(data, "core-api", "file", "Core API", "Updated summary", tags=["backend"], today="2026-11-02")
        self.assertEqual(n2["weight"], 2)
        self.assertIn("backend", n2["tags"])

        mg.upsert_node(data, "auth", "concept", "Auth", "JWT verification", today="2026-11-01")
        mg.upsert_edge(data, "core-api", "auth", "depends_on", note="v1", today="2026-11-01")
        mg.upsert_edge(data, "core-api", "auth", "depends_on", note="v2", today="2026-11-02")
        self.assertEqual(len(data["edges"]), 1)
        self.assertEqual(data["edges"][0]["note"], "v2")

    def test_prune_archives_only_stale_low_centrality_nodes(self):
        data = mg.load_graph(self.graph_path)
        mg.upsert_node(data, "old-orphan", "insight", "Old Note", "One-off thought", today="2025-01-01")
        mg.upsert_node(data, "old-hub", "goal", "Core Goal", "Evergreen goal", weight=5, today="2025-01-01")
        mg.upsert_node(data, "fresh-node", "task", "Current Task", "Active work", today="2026-11-25")

        dry = mg.prune_graph(data, older_than_days=90, today="2026-12-01", apply=False)
        self.assertEqual(dry, ["old-orphan"])
        self.assertEqual(data["nodes"]["old-orphan"]["status"], "active")

        applied = mg.prune_graph(data, older_than_days=90, today="2026-12-01", apply=True)
        self.assertEqual(applied, ["old-orphan"])
        self.assertEqual(data["nodes"]["old-orphan"]["status"], "archived")
        self.assertEqual(data["nodes"]["old-hub"]["status"], "active")
        self.assertEqual(data["nodes"]["fresh-node"]["status"], "active")

    def test_cli_end_to_end_verify_strict_and_mermaid_map(self):
        script = os.path.join(ROOT, "scripts", "memory_graph.py")
        doc = os.path.join(self.tmp.name, "gtm.md")
        with open(doc, "w", encoding="utf-8") as fh:
            fh.write("GTM v1\n")

        subprocess.run([
            sys.executable, script, "--graph", self.graph_path, "add-node",
            "--id", "gtm", "--type", "goal", "--title", "GTM Plan",
            "--summary", "Target B2B mid-market", "--source", doc, "--tags", "sales,b2b"
        ], check=True, capture_output=True)
        subprocess.run([
            sys.executable, script, "--graph", self.graph_path, "add-node",
            "--id", "cac-cap", "--type", "constraint", "--title", "CAC Ceiling",
            "--summary", "Payback <= 6 months"
        ], check=True, capture_output=True)
        subprocess.run([
            sys.executable, script, "--graph", self.graph_path, "link",
            "--src", "gtm", "--dst", "cac-cap", "--rel", "depends_on"
        ], check=True, capture_output=True)
        subprocess.run([
            sys.executable, script, "--graph", self.graph_path, "map",
            "--out", self.map_path, "--mermaid"
        ], check=True, capture_output=True)

        # Strict verify passes while file is unchanged
        v_ok = subprocess.run([
            sys.executable, script, "--graph", self.graph_path, "verify", "--strict"
        ], capture_output=True, text=True)
        self.assertEqual(v_ok.returncode, 0)

        # Modify doc -> strict verify must fail with exit code 1
        with open(doc, "w", encoding="utf-8") as fh:
            fh.write("GTM v2 changed\n")
        v_stale = subprocess.run([
            sys.executable, script, "--graph", self.graph_path, "verify", "--strict"
        ], capture_output=True, text=True)
        self.assertEqual(v_stale.returncode, 1)
        self.assertIn("[STALE]", v_stale.stdout)

    def test_helicopter_view_surfaces_overlapping_tasks_and_blockers(self):
        data = mg.load_graph(self.graph_path)
        mg.upsert_node(data, "pricing-deck", "task", "Update Pricing Deck",
                       "Revise enterprise pricing tiers for Q1 sales", tags=["pricing", "sales"], today="2026-12-10")
        mg.upsert_node(data, "pricing-contract", "task", "Update Pricing Contract",
                       "Align enterprise pricing tiers in legal template", tags=["pricing", "sales"], today="2026-12-10")
        mg.upsert_node(data, "legal-review", "risk", "Legal Sign-Off Delay",
                       "Contract sign-off blocks Q1 launch", tags=["legal"], today="2026-12-10")
        mg.upsert_node(data, "clo-lead", "person", "CLO", "Legal approver", tags=["legal"], today="2026-12-10")
        mg.upsert_node(data, "sales-vp", "person", "VP Sales", "Commercial owner", tags=["sales"], today="2026-12-10")
        mg.upsert_edge(data, "legal-review", "pricing-contract", "blocks", note="waiting on CLO", today="2026-12-10")
        mg.upsert_edge(data, "pricing-contract", "clo-lead", "must_interact_with", note="align before sending", today="2026-12-10")
        mg.upsert_edge(data, "pricing-deck", "sales-vp", "interacted_with", note="reviewed draft", today="2026-12-10")

        hv = mg.build_helicopter_view(data)
        pairs = {(o["a"], o["b"]) for o in hv["overlapping_work"]}
        self.assertIn(("pricing-contract", "pricing-deck"), pairs)
        self.assertTrue(any("legal-review --blocks--> pricing-contract" in b for b in hv["blockers"]))
        self.assertTrue(any("clo-lead" in m for m in hv["must_interact"]))
        self.assertTrue(any("sales-vp" in it for it in hv["interacted"]))

        md = mg.render_helicopter_md(hv)
        self.assertIn("Overlapping Tasks", md)
        self.assertIn("[MUST INTERACT]", md)
        self.assertIn("[INTERACTED]", md)

    def test_v6_top_hubs_always_shown_with_goals_and_ambiguous_provenance(self):
        data = mg.load_graph(self.graph_path)
        mg.upsert_node(data, "g1", "goal", "Hit $1M ARR", "Primary revenue target", today="2026-12-21")
        mg.upsert_node(data, "d1", "decision", "Enterprise Tier", "Add $2k/mo tier", today="2026-12-21")
        mg.upsert_node(data, "r1", "risk", "Support Load", "Needs 24/7 SLA", today="2026-12-21")
        mg.upsert_edge(data, "d1", "g1", "informs", provenance="verified", confidence=0.95, today="2026-12-21")
        mg.upsert_edge(data, "r1", "d1", "blocks", provenance="ambiguous", confidence=0.4, note="unverified", today="2026-12-21")

        hv = mg.build_helicopter_view(data)
        md = mg.render_helicopter_md(hv)
        self.assertIn("## Active Goals", md)
        self.assertIn("## Top Hubs (God Nodes)", md)
        self.assertIn("## Ambiguous Links (Verify)", md)

    def test_v6_affected_shortest_path_exit_codes_and_stdlib_ingest(self):
        data = mg.load_graph(self.graph_path)
        mg.upsert_node(data, "base-api", "concept", "Base API", "Core contract", today="2026-12-21")
        mg.upsert_node(data, "pricing-v1", "decision", "Pricing V1", "Depends on API", today="2026-12-21")
        mg.upsert_node(data, "pricing-v2", "decision", "Pricing V2", "Alternative tier", today="2026-12-21")
        mg.upsert_node(data, "q4-goal", "goal", "Q4 Revenue", "Depends on pricing", today="2026-12-21")
        mg.upsert_edge(data, "pricing-v1", "base-api", "depends_on", today="2026-12-21")
        mg.upsert_edge(data, "q4-goal", "pricing-v1", "depends_on", today="2026-12-21")
        mg.save_graph(self.graph_path, data)

        aff = mg.affected_subgraph(data, "base-api", max_hops=3)
        self.assertEqual({n["id"] for n in aff["affected"]}, {"pricing-v1", "q4-goal"})

        sp = mg.shortest_path(data, "base-api", "q4-goal")
        self.assertEqual(sp["nodes"], ["base-api", "pricing-v1", "q4-goal"])

        script = os.path.join(ROOT, "scripts", "memory_graph.py")
        # Ambiguous prefix 'pricing' -> exit code 3
        p_amb = subprocess.run([sys.executable, script, "--graph", self.graph_path, "affected", "--node", "pricing"], capture_output=True, text=True)
        self.assertEqual(p_amb.returncode, 3)
        # Missing node -> exit code 4
        p_miss = subprocess.run([sys.executable, script, "--graph", self.graph_path, "affected", "--node", "nonexistent-xyz"], capture_output=True, text=True)
        self.assertEqual(p_miss.returncode, 4)

        # Stdlib ingest of Python + Markdown
        src_dir = os.path.join(self.tmp.name, "mini_repo")
        os.makedirs(src_dir)
        with open(os.path.join(src_dir, "helper.py"), "w", encoding="utf-8") as fh:
            fh.write('"""Helper module."""\ndef calc(): return 1\n')
        with open(os.path.join(src_dir, "main.py"), "w", encoding="utf-8") as fh:
            fh.write('"""Main app."""\nimport helper\ndef run(): return helper.calc()\n')
        with open(os.path.join(src_dir, "guide.md"), "w", encoding="utf-8") as fh:
            fh.write("# Guide\n## Setup\nSee [main](main.py)\n")
        rep = mg.ingest_path(data, src_dir, today="2026-12-21")
        self.assertEqual(rep["files_scanned"], 3)
        self.assertEqual(rep["nodes_upserted"], 3)
        self.assertGreaterEqual(rep["edges_upserted"], 1)

    def test_v61_ast_capsule_and_dream_consolidation(self):
        src_dir = os.path.join(self.tmp.name, "cap_repo")
        os.makedirs(src_dir)
        with open(os.path.join(src_dir, "core.py"), "w", encoding="utf-8") as fh:
            fh.write('import math\n\ndef compute_margin(rev, cost):\n    """Compute gross margin."""\n    return (rev - cost) / rev\n')
        with open(os.path.join(src_dir, "app.py"), "w", encoding="utf-8") as fh:
            fh.write('from core import compute_margin\nval = compute_margin(100, 30)\n')

        cap = mg.build_ast_capsule(src_dir, "compute_margin")
        self.assertEqual(len(cap["definitions"]), 1)
        self.assertEqual(cap["definitions"][0]["file"], "core.py")
        self.assertEqual(cap["total_callers"], 1)
        self.assertEqual(cap["callers"][0]["file"], "app.py")

        data = mg.load_graph(self.graph_path)
        n = mg.upsert_node(data, "core-node", "file", "Core", "Margin logic", source=os.path.join(src_dir, "core.py"), today="2026-12-26")
        n["source_sha256"] = ""
        mg.upsert_node(data, "goal-node", "goal", "Margin Goal", "Hit 75%", today="2026-12-26")
        mg.upsert_edge(data, "core-node", "goal-node", "informs", provenance="ambiguous", confidence=0.4, today="2026-12-26")
        rep = mg.dream_consolidate(data, apply=True)
        self.assertEqual(rep["rehashed_nodes"], ["core-node"])
        self.assertEqual(len(rep["ambiguous_edges"]), 1)


if __name__ == "__main__":
    unittest.main()
