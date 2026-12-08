import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import skill_eval as se


class SkillEvalTests(unittest.TestCase):
    def test_compliant_memo_passes(self):
        memo = """
        # Pricing Memo
        - Market size is $50M [FACT — National Stats].
        - Net profit after team burn and CAC payback (5 months) is positive [ESTIMATE — formula].
        - Adversarial risk: competitors could undercut; substitute benchmark is spreadsheets.
        - Next steps for Monday: interview 5 buyers. Non-goals: no custom enterprise builds.
        - Sources & conservative assumptions logged.
        """
        res = se.evaluate_text(memo)
        self.assertEqual(res["score"], 100)
        self.assertEqual(res["grade"], "PASS")
        self.assertEqual(res["findings"], [])

    def test_flawed_memo_and_black_box_rice_penalized(self):
        bad_memo = """
        # Strategy
        We will make 100M revenue this year!
        Product A has RICE = 9.5, Product B has RICE = 4.2.
        """
        res = se.evaluate_text(bad_memo)
        self.assertEqual(res["score"], 0)
        self.assertEqual(res["grade"], "FAIL")
        checks = {f["check"] for f in res["findings"]}
        self.assertIn("epistemic_tags", checks)
        self.assertIn("transparent_scoring", checks)

    def test_cli_exit_codes(self):
        script = os.path.join(ROOT, "scripts", "skill_eval.py")
        with tempfile.TemporaryDirectory() as tmp:
            bad = os.path.join(tmp, "bad.md")
            with open(bad, "w", encoding="utf-8") as fh:
                fh.write("Just vibes and gross revenue.\n")
            proc = subprocess.run([sys.executable, script, "--doc", bad, "--min-score", "75"], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 1)
            self.assertIn("FAIL", proc.stdout)


if __name__ == "__main__":
    unittest.main()
