import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
SCRIPT = os.path.join(ROOT, "scripts", "gap_audit.py")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import gap_audit as ga  # noqa: E402


class SelfAuditTests(unittest.TestCase):
    def test_real_skill_has_no_errors(self):
        errors, _ = ga.audit(ROOT)
        self.assertEqual(errors, [], errors)

    def test_cli_exit_code_zero_on_real_skill(self):
        p = subprocess.run([sys.executable, "-I", SCRIPT, "--root", ROOT], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout)

    def test_detects_broken_copy(self):
        with tempfile.TemporaryDirectory() as d:
            skill = os.path.join(d, "wrong-name")
            shutil.copytree(ROOT, skill, ignore=shutil.ignore_patterns("__pycache__"))
            with open(os.path.join(skill, "SKILL.md"), "a", encoding="utf-8") as fh:
                fh.write("\nСсылка: `scripts/missing_tool.py`, метод E999, старое имя apex-profit-command.\n")
            with open(os.path.join(skill, "AGENTS.md"), "a", encoding="utf-8") as fh:
                fh.write("\nПривязка: SendUserFile.\n")
            errors, warnings = ga.audit(skill)
            text = "\n".join(errors)
            self.assertIn("не совпадает с name", text)          # папка wrong-name, name founder-copilot
            self.assertIn("scripts/missing_tool.py", text)
            self.assertIn("E999", text)
            self.assertIn("старое название", text)
            self.assertTrue(any("SendUserFile" in w for w in warnings))

    def test_author_is_credited_in_docs(self):
        for doc in ("SKILL.md", "AGENTS.md", "CHANGELOG.md"):
            with open(os.path.join(ROOT, doc), encoding="utf-8") as fh:
                self.assertIn("https://github.com/Abylaiski", fh.read(), doc)

    def test_version_mismatch_detected(self):
        with tempfile.TemporaryDirectory() as d:
            skill = os.path.join(d, "profit-command")
            shutil.copytree(ROOT, skill, ignore=shutil.ignore_patterns("__pycache__"))
            with open(os.path.join(skill, "CHANGELOG.md"), "w", encoding="utf-8") as fh:
                fh.write("# CHANGELOG\n\n## 1.0\n\n- старт\n")
            errors, _ = ga.audit(skill)
            self.assertTrue(any("не совпадает с CHANGELOG" in e for e in errors), errors)


if __name__ == "__main__":
    unittest.main()
