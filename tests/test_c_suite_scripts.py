import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.abspath(os.path.join(HERE, "..", "scripts"))


class CSuiteScriptsTests(unittest.TestCase):
    def _run_help_or_compile(self, script_name, check_help=True):
        path = os.path.join(SCRIPTS, script_name)
        self.assertTrue(os.path.isfile(path), f"Missing script: {script_name}")
        if check_help:
            p = subprocess.run(
                [sys.executable, "-I", path, "--help"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(p.returncode, 0, p.stderr)
        else:
            p = subprocess.run(
                [sys.executable, "-I", "-m", "py_compile", path],
                capture_output=True,
                text=True,
            )
            self.assertEqual(p.returncode, 0, p.stderr)

    def test_burn_rate_calculator_cli(self):
        self._run_help_or_compile("burn_rate_calculator.py", check_help=True)

    def test_fundraising_model_cli(self):
        self._run_help_or_compile("fundraising_model.py", check_help=True)

    def test_term_sheet_analyzer_cli(self):
        self._run_help_or_compile("term_sheet_analyzer.py", check_help=True)

    def test_ai_cost_economics_cli(self):
        self._run_help_or_compile("ai_cost_economics.py", check_help=True)

    def test_tech_debt_analyzer_compiles_stdlib(self):
        self._run_help_or_compile("tech_debt_analyzer.py", check_help=False)


if __name__ == "__main__":
    unittest.main()
