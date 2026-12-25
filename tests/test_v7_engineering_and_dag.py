import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import code_health
import pricing_sensitivity
import security_audit
import skill_router
import slo_budget


class TestSecurityAudit(unittest.TestCase):
    def test_detects_secrets_and_dangerous_calls(self):
        sample = "\n".join([
            'api_key = "super_real_secret_value_123456"',
            'placeholder_key = "your_api_key_placeholder"',
            'eval(user_input)',
            'subprocess.run(cmd, shell=True)',
            'cur.execute(f"SELECT * FROM users WHERE id={uid}")',
            'eval(safe_expr)  # noqa: security',
        ])
        findings = security_audit.scan_text("app.py", sample)
        rules = {f["rule"] for f in findings}
        self.assertIn("hardcoded_secret_assignment", rules)
        self.assertIn("py_eval", rules)
        self.assertIn("py_shell_true", rules)
        self.assertIn("sql_string_interpolation", rules)
        self.assertEqual(len([f for f in findings if f["rule"] == "py_eval"]), 1)
        self.assertEqual(len([f for f in findings if f["rule"] == "hardcoded_secret_assignment"]), 1)


class TestCodeHealth(unittest.TestCase):
    def test_detects_complexity_markers_and_cycles(self):
        with tempfile.TemporaryDirectory() as td:
            with open(os.path.join(td, "mod_a.py"), "w", encoding="utf-8") as fh:
                fh.write(
                    "import mod_b\n"
                    "# TODO: split handler\n"
                    "def gnarly(x):\n"
                    "    if x == 1 and x < 2:\n"
                    "        return 1\n"
                    "    elif x == 2 or x == 3:\n"
                    "        return 2\n"
                    "    for i in range(x):\n"
                    "        if i % 2 == 0:\n"
                    "            return i\n"
                    "    return 0\n"
                )
            with open(os.path.join(td, "mod_b.py"), "w", encoding="utf-8") as fh:
                fh.write("import mod_a\n# shortcut: quick hack\ndef ping():\n    return 1\n")

            res = code_health.analyze_repo(td, max_fn_lines=50, max_complexity=5)
            self.assertEqual(res["summary"]["python_files"], 2)
            self.assertEqual(res["summary"]["debt_markers"], 2)
            self.assertEqual(res["summary"]["circular_imports"], 1)
            self.assertEqual(res["hot_functions"][0]["function"], "gnarly")


class TestSloBudget(unittest.TestCase):
    def test_999_monthly_budget_and_policies(self):
        res = slo_budget.compute_slo(99.9, downtime_min=45.0, monthly_revenue=72000.0, sla_penalty_pct=10.0, avg_mttr_min=15.0)
        self.assertAlmostEqual(res["budget_minutes"]["month_30d"], 43.2, places=2)
        self.assertEqual(res["status"], "EXHAUSTED")
        self.assertTrue(res["revenue_exposure"]["sla_breach"])
        self.assertAlmostEqual(res["revenue_exposure"]["revenue_per_hour"], 100.0, places=2)
        self.assertAlmostEqual(res["revenue_exposure"]["sla_penalty_cost"], 7200.0, places=2)
        self.assertAlmostEqual(res["incidents_to_exhaust_month"], 2.88, places=2)

    def test_healthy_status(self):
        res = slo_budget.compute_slo(99.95, downtime_min=2.0)
        self.assertEqual(res["status"], "HEALTHY")
        self.assertLess(res["consumed_pct"], 20.0)


class TestPricingSensitivity(unittest.TestCase):
    def test_discount_trap_math(self):
        res = pricing_sensitivity.compute_sensitivity(price=100.0, cogs=60.0, customers=100.0, deltas_pct=[-20, 0, 20])
        disc = res["scenarios"][0]
        # Base unit margin = 40. At -20% price=80 -> unit margin=20 -> needs +100% volume to break even.
        self.assertAlmostEqual(disc["breakeven_volume_delta_pct"], 100.0, places=2)
        self.assertAlmostEqual(disc["gp_delta_pct_flat"], -50.0, places=2)
        hike = res["scenarios"][2]
        # At +20% price=120 -> unit margin=60 -> can lose 33.33% volume.
        self.assertAlmostEqual(hike["breakeven_volume_delta_pct"], -33.33, places=2)

    def test_negative_contribution_flag(self):
        res = pricing_sensitivity.compute_sensitivity(price=100.0, cogs=70.0, customers=10.0, deltas_pct=[-40])
        self.assertEqual(res["scenarios"][0]["note"], "NEGATIVE_CONTRIBUTION")
        self.assertIsNone(res["scenarios"][0]["breakeven_volume_delta_pct"])


class TestDagDispatch(unittest.TestCase):
    def test_real_routing_graph_valid(self):
        graph, _ = skill_router.load_routing_graph(os.path.join(ROOT, "references", "routing_graph.json"))
        errs = skill_router.validate_routing_graph(graph, ROOT)
        self.assertEqual(errs, [])

    def test_cross_domain_en_and_ru_dispatch(self):
        graph, _ = skill_router.load_routing_graph(os.path.join(ROOT, "references", "routing_graph.json"))
        r_en = skill_router.dispatch_query(graph, "postgres migration to cut cloud cost before fundraising", max_leaves=2)
        ids_en = [s["id"] for s in r_en["selected_leaves"]]
        self.assertIn("cto.architecture", ids_en)
        self.assertTrue(any(d in r_en["domains"] for d in ("cto", "cfo")))

        r_ru = skill_router.dispatch_query(graph, "простой и инцидент на проде, какой sla и error budget", max_leaves=2)
        self.assertEqual(r_ru["selected_leaves"][0]["id"], "cto.slo")
        self.assertIsNotNone(r_ru["cross_edge_hint"])
        self.assertEqual(r_ru["cross_edge_hint"]["domain"], "cfo")

    def test_broken_cross_edge_caught(self):
        bad = {
            "domains": {"cto": "tech"},
            "leaves": [{"id": "cto.x", "domain": "cto", "playbook": "references/engineering-playbook.md", "scripts": [], "cross_edges": ["cfo.missing"]}],
        }
        errs = skill_router.validate_routing_graph(bad, ROOT)
        self.assertTrue(any("broken cross_edge" in e for e in errs))


if __name__ == "__main__":
    unittest.main()
