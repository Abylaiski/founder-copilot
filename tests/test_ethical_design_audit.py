import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
SCRIPT = os.path.join(ROOT, "scripts", "ethical_design_audit.py")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import ethical_design_audit as eda  # noqa: E402


class EthicalDesignAuditTests(unittest.TestCase):
    def test_example_passes(self):
        with open(os.path.join(ROOT, "assets", "ethical-design-example.json"), encoding="utf-8") as fh:
            self.assertEqual(eda.audit(json.load(fh)), [])

    def test_detects_coercion_and_hidden_price(self):
        data = {"signup_steps": 2, "journeys": [{
            "id": "x", "action": "Оплата", "primary_cta": "Оплатить", "alternative": "Нет",
            "financial": True, "price": {"shown_before_commit": False, "total_includes_fees": False},
            "consent": {"opt_in": True, "prechecked": True, "decline_penalty": True},
            "urgency": {"claimed": True, "evidence": ""}, "cancellation": {"steps": 5},
        }]}
        codes = {x["code"] for x in eda.audit(data)}
        self.assertTrue({"PRICE_NOT_TRANSPARENT", "PRECHECKED_CONSENT", "CONSENT_PENALTY", "UNSUBSTANTIATED_URGENCY", "ASYMMETRIC_CANCELLATION"}.issubset(codes))

    def test_cli_returns_nonzero_for_finding(self):
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".json", delete=False) as fh:
            json.dump({"signup_steps": 1, "journeys": []}, fh)
            path = fh.name
        try:
            p = subprocess.run([sys.executable, "-I", SCRIPT, "--input", path], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
