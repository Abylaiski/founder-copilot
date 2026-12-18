import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import investor_dd as idd


class InvestorDDTests(unittest.TestCase):
    def test_clean_deal_returns_and_score(self):
        res = idd.audit_deal(idd.EXAMPLE_DEAL)
        self.assertEqual(res["dd_score"], 100)
        self.assertEqual(res["verdict"], "INVESTABLE")
        self.assertAlmostEqual(res["returns"]["tvpi"], 3.5, places=2)
        self.assertAlmostEqual(res["returns"]["dpi"], 0.25, places=2)
        self.assertIsNotNone(res["returns"]["irr"])
        self.assertGreater(res["returns"]["irr"], 0.30)

    def test_red_flag_deal_penalized(self):
        bad = {
            "deal_name": "Potemkin AI Corp",
            "invested_capital": 1000000,
            "distributed_cash": 0,
            "residual_nav": 1000000,
            "cashflows": [-1000000, 0, 1000000],
            "metrics": {
                "services_revenue_share": 0.35,
                "top1_customer_share": 0.40,
                "nrr": 0.80,
                "net_burn_multiple": 3.1,
                "dead_equity_share": 0.22,
                "tech_verified_live": False,
                "backchannel_refs_done": False,
            },
        }
        res = idd.audit_deal(bad)
        self.assertLess(res["dd_score"], 50)
        self.assertEqual(res["verdict"], "PASS / HIGH RISK")
        codes = {f["code"] for f in res["red_flags"]}
        self.assertIn("POTEMKIN_TECH_RISK", codes)
        self.assertIn("SINGLE_CUSTOMER_CLIFF", codes)
        self.assertIn("SERVICES_AS_ARR", codes)
        self.assertAlmostEqual(res["returns"]["irr"], 0.0, places=3)

    def test_cli_example_and_input(self):
        script = os.path.join(ROOT, "scripts", "investor_dd.py")
        ex = subprocess.run([sys.executable, script, "--example"], check=True, capture_output=True, text=True)
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "deal.json")
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(ex.stdout)
            out = subprocess.run([sys.executable, script, "--input", p, "--json"], check=True, capture_output=True, text=True)
            payload = json.loads(out.stdout)
            self.assertEqual(payload["verdict"], "INVESTABLE")


if __name__ == "__main__":
    unittest.main()
