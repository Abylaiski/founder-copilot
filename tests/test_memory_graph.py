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

    def test_upsert_link_and_multihop_query(self):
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

        # 1-hop from pricing reaches enterprise-sla, not oncall-cost
        res1 = mg.query_subgraph(data, "pricing", hops=1)
        ids1 = {n["id"] for n in res1["nodes"]}
        self.assertEqual(ids1, {"pricing-v2", "enterprise-sla"})

        # 2-hop honeycomb traversal reaches oncall-cost and collects all 3 sources
        res2 = mg.query_subgraph(data, "pricing", hops=2)
        ids2 = {n["id"] for n in res2["nodes"]}
        self.assertEqual(ids2, {"pricing-v2", "enterprise-sla", "oncall-cost"})
        self.assertEqual(res2["sources"], ["docs/ops.md", "docs/pricing.md", "docs/sla.md"])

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

    def test_cli_end_to_end_and_mermaid_map(self):
        script = os.path.join(ROOT, "scripts", "memory_graph.py")
        subprocess.run([
            sys.executable, script, "--graph", self.graph_path, "add-node",
            "--id", "gtm", "--type", "goal", "--title", "GTM Plan",
            "--summary", "Target B2B mid-market", "--source", "docs/gtm.md", "--tags", "sales,b2b"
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

        with open(self.map_path, encoding="utf-8") as fh:
            content = fh.read()
        self.assertIn("Honeycomb Map", content)
        self.assertIn("```mermaid", content)
        self.assertIn("docs/gtm.md", content)

        out = subprocess.run([
            sys.executable, script, "--graph", self.graph_path, "query",
            "--q", "sales", "--hops", "1", "--json"
        ], check=True, capture_output=True, text=True)
        payload = json.loads(out.stdout)
        self.assertEqual({n["id"] for n in payload["nodes"]}, {"gtm", "cac-cap"})


if __name__ == "__main__":
    unittest.main()
