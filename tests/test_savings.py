import json
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import savings as sv


class SavingsCalculatorTests(unittest.TestCase):
    def test_calculate_savings_math(self):
        res = sv.calculate_savings(
            file_count=50,
            grep_top3_tokens=6000,
            graph_query_tokens=360,
            turns_per_day=50,
            work_days_per_month=20,
            price_per_1m=10.0,
            retrieval_share=0.5,
        )
        # 50 * 20 * 0.5 = 500 retrieval turns/mo; saved/turn = 5640 -> 2,820,000 tokens -> $28.20/mo
        self.assertEqual(res["retrieval_turns_per_month"], 500)
        self.assertEqual(res["saved_tokens_per_month"], 2_820_000)
        self.assertEqual(res["saved_usd_per_month"], 28.2)
        self.assertEqual(res["token_reduction_pct"], 94.0)

    def test_cli_runs_on_real_repo_json_and_box(self):
        script = os.path.join(ROOT, "scripts", "savings.py")
        proc = subprocess.run(
            [sys.executable, script, "--repo", ROOT, "--model", "claude-opus", "--json"],
            check=True, capture_output=True, text=True,
        )
        data = json.loads(proc.stdout)
        self.assertGreater(data["files_scanned"], 20)
        self.assertGreater(data["token_reduction_pct"], 70.0)
        self.assertGreater(data["saved_usd_per_month"], 0.0)


if __name__ == "__main__":
    unittest.main()
