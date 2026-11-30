import os
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "scripts", "scratch_cleanup.py")
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import scratch_cleanup as sc  # noqa: E402


def touch(path, age_hours=0.0):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("x")
    t = time.time() - age_hours * 3600
    os.utime(path, (t, t))


class CleanupTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.join(self.tmp.name, "scratchpad")
        os.makedirs(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_refuses_folder_outside_allowed_segments(self):
        other = os.path.join(self.tmp.name, "project")
        os.makedirs(other)
        self.assertFalse(sc.inside_allowed(other))
        self.assertTrue(sc.inside_allowed(self.root))
        self.assertTrue(sc.inside_allowed(os.path.join(self.tmp.name, ".agent-tmp")))

    def test_plan_respects_age_and_keep(self):
        touch(os.path.join(self.root, "old.py"), age_hours=5)
        touch(os.path.join(self.root, "fresh.py"), age_hours=0)
        touch(os.path.join(self.root, "final.keep.csv"), age_hours=5)
        delete, kept = sc.plan(self.root, 2, ["*.keep.*"])
        names = sorted(os.path.basename(p) for p in delete)
        self.assertEqual(names, ["old.py"])
        self.assertIn("fresh.py", kept)
        self.assertIn("final.keep.csv", kept)

    def test_dry_run_deletes_nothing(self):
        touch(os.path.join(self.root, "a.py"), age_hours=10)
        p = subprocess.run([sys.executable, "-I", SCRIPT, "--root", self.root], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("ПЛАН", p.stdout)
        self.assertTrue(os.path.exists(os.path.join(self.root, "a.py")))

    def test_apply_deletes_old_files_and_empty_subfolders_but_not_root(self):
        touch(os.path.join(self.root, "sub", "deep", "b.py"), age_hours=10)
        p = subprocess.run([sys.executable, "-I", SCRIPT, "--root", self.root, "--apply"],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.root, "sub", "deep", "b.py")))
        self.assertFalse(os.path.exists(os.path.join(self.root, "sub")))
        self.assertTrue(os.path.isdir(self.root))

    def test_cli_refuses_project_folder(self):
        project = os.path.join(self.tmp.name, "project")
        os.makedirs(project)
        touch(os.path.join(project, "keep_me.md"), age_hours=100)
        p = subprocess.run([sys.executable, "-I", SCRIPT, "--root", project, "--apply"],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 3)
        self.assertTrue(os.path.exists(os.path.join(project, "keep_me.md")))


if __name__ == "__main__":
    unittest.main()
