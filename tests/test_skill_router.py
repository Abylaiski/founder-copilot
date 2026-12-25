import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import skill_router as sr


class SkillRouterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.skills_dir = os.path.join(self.tmp.name, "skills")
        self.scripts_dir = os.path.join(self.tmp.name, "scripts")
        self.index_path = os.path.join(self.tmp.name, "skills_index.json")
        os.makedirs(self.skills_dir)
        os.makedirs(self.scripts_dir)

        self._make_skill(
            "ui-audit-a",
            "Audit frontend UI design systems typography layout accessibility and visual polish.",
            "# UI Audit A\n" + ("details " * 100),
        )
        self._make_skill(
            "ui-audit-b",
            "Audit frontend UI design systems typography layout and visual polish for web apps.",
            "# UI Audit B\n" + ("details " * 100),
        )
        self._make_skill(
            "sql-postgres",
            "Optimize PostgreSQL queries indexes RLS policies schema migrations and explain plans.",
            "# Postgres\n" + ("sql " * 80),
        )
        with open(os.path.join(self.scripts_dir, "burn_rate.py"), "w", encoding="utf-8") as fh:
            fh.write('"""Calculate startup burn rate, cash runway, and zero-cash date."""\n')

    def tearDown(self):
        self.tmp.cleanup()

    def _make_skill(self, name, desc, body):
        d = os.path.join(self.skills_dir, name)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "SKILL.md"), "w", encoding="utf-8") as fh:
            fh.write(f"---\nname: {name}\ndescription: >-\n  {desc}\n---\n\n{body}\n")

    def test_index_detects_collisions_and_route_suppresses_duplicate(self):
        idx = sr.build_index([self.skills_dir], scripts_dir=self.scripts_dir)
        self.assertEqual(len(idx["skills"]), 3)
        self.assertEqual(len(idx["tools"]), 1)
        # ui-audit-a and ui-audit-b must be flagged as colliding
        pairs = {(c["a"], c["b"]) for c in idx["collisions"]}
        self.assertIn(("ui-audit-a", "ui-audit-b"), pairs)

        res = sr.route_query(idx, "audit frontend UI typography layout", top=2, max_tokens=4000)
        selected_names = [s["name"] for s in res["selected_skills"]]
        suppressed_names = [s["name"] for s in res["suppressed_skills"]]
        # Only ONE of the colliding UI skills may be selected; the other must be suppressed
        self.assertEqual(len(selected_names), 1)
        self.assertEqual(len(suppressed_names), 1)

    def test_token_budget_caps_second_skill(self):
        idx = sr.build_index([self.skills_dir], scripts_dir=self.scripts_dir)
        res = sr.route_query(idx, "frontend UI typography postgres sql", top=2, max_tokens=250)
        self.assertEqual(len(res["selected_skills"]), 1)
        self.assertTrue(any("budget" in s["reason"] for s in res["suppressed_skills"]))

    def test_cli_index_route_and_audit(self):
        script = os.path.join(ROOT, "scripts", "skill_router.py")
        subprocess.run([
            sys.executable, script, "index",
            "--skills-dir", self.skills_dir,
            "--scripts-dir", self.scripts_dir,
            "--out", self.index_path,
        ], check=True, capture_output=True)

        out_route = subprocess.run([
            sys.executable, script, "route",
            "--q", "burn rate cash runway",
            "--index", self.index_path,
            "--json",
        ], check=True, capture_output=True, text=True)
        payload = json.loads(out_route.stdout)
        self.assertEqual([t["name"] for t in payload["selected_tools"]], ["burn_rate.py"])

        out_audit = subprocess.run([
            sys.executable, script, "audit",
            "--index", self.index_path,
            "--json",
        ], check=True, capture_output=True, text=True)
        audit = json.loads(out_audit.stdout)
        self.assertEqual(audit["total_skills"], 3)
        self.assertGreaterEqual(len(audit["collision_pairs"]), 1)

    def test_audit_flags_bloated_description(self):
        self._make_skill("bloated-skill", " ".join(["verbose"] * 75), "# Bloated\n")
        script = os.path.join(ROOT, "scripts", "skill_router.py")
        subprocess.run([
            sys.executable, script, "index",
            "--skills-dir", self.skills_dir,
            "--out", self.index_path,
        ], check=True, capture_output=True)
        out = subprocess.run([
            sys.executable, script, "audit",
            "--index", self.index_path,
            "--max-desc-words", "60",
            "--json",
        ], check=True, capture_output=True, text=True)
        audit = json.loads(out.stdout)
        self.assertEqual([b["name"] for b in audit["bloated_descriptions"]], ["bloated-skill"])


if __name__ == "__main__":
    unittest.main()
