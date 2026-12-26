import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import skill_installer


class TestSkillInstaller(unittest.TestCase):
    def test_validation_rejects_flags_and_injection(self):
        self.assertEqual(skill_installer.validate_package("owner/repo@my-skill"), "owner/repo@my-skill")
        self.assertEqual(skill_installer.validate_package("owner/repo"), "owner/repo")
        for bad in ("-g", "owner/repo;rm -rf /", "http://evil.com/x", ""):
            with self.assertRaises(ValueError):
                skill_installer.validate_package(bad)
        for bad in ("--all", "a/b", "../x", ""):
            with self.assertRaises(ValueError):
                skill_installer.validate_skill_name(bad)

    def test_parse_find_output(self):
        raw = (
            "Install with npx skills add <source>\n\n"
            "\x1b[32mcoreyhaines31/marketingskills@pricing\x1b[0m 120.4K installs\n"
            "└ https://skills.sh/coreyhaines31/marketingskills/pricing\n"
        )
        rows = skill_installer.parse_find_output(raw, limit=5)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["package"], "coreyhaines31/marketingskills@pricing")
        self.assertEqual(rows[0]["installs"], "120.4K")
        self.assertTrue(rows[0]["url"].startswith("https://skills.sh/"))

    def test_install_requires_approve_and_uses_project_flag(self):
        with tempfile.TemporaryDirectory() as td:
            res = skill_installer.install_skill("owner/repo@demo", project_dir=td, approve=False)
            self.assertEqual(res["status"], "APPROVAL_REQUIRED")
            self.assertIn("-p -y", res["command"])
            self.assertNotIn("-g", res["command"])

    def test_install_approved_runs_scan_and_logs_decision(self):
        with tempfile.TemporaryDirectory() as td:
            sdir = os.path.join(td, ".agents", "skills", "demo")
            os.makedirs(sdir)
            with open(os.path.join(sdir, "helper.py"), "w", encoding="utf-8") as fh:
                fh.write("def ok():\n    return 1\n")

            fake = mock.Mock(return_value=subprocess.CompletedProcess(args=[], returncode=0, stdout="ok", stderr=""))
            with mock.patch.object(skill_installer, "check_npx_available", return_value=True):
                res = skill_installer.install_skill("owner/repo@demo", project_dir=td, approve=True, runner=fake)

            self.assertEqual(res["status"], "INSTALLED_CLEAN")
            called_cmd = fake.call_args[0][0]
            self.assertIn("-p", called_cmd)
            self.assertNotIn("-g", called_cmd)
            self.assertTrue(os.path.isfile(os.path.join(td, ".agent", "DECISIONS.csv")))

    def test_remove_dry_run_never_uses_global(self):
        res = skill_installer.remove_skill("demo", dry_run=True)
        self.assertEqual(res["status"], "DRY_RUN")
        self.assertNotIn("-g", res["command"])


if __name__ == "__main__":
    unittest.main()
