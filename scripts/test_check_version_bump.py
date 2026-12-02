"""Tests for check-version-bump.py. Run: cd scripts && python3 -m unittest -v test_check_version_bump"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "check-version-bump.py")
ENV = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")


class Bump(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.git("init", "-q", "-b", "main")
        self.write(".claude-plugin/plugin.json", json.dumps({"name": "adw", "version": "1.0.0"}))
        self.write(".claude-plugin/marketplace.json", json.dumps({"name": "adw", "plugins": [{"name": "adw", "source": "./"}]}))
        self.write("hooks/a.py", "1")
        self.git("add", "-A")
        self.git("commit", "-qm", "base")
        self.git("switch", "-qc", "pr")

    def git(self, *a):
        return subprocess.run(["git", *a], cwd=self.tmp, capture_output=True, text=True, env=ENV, check=True).stdout

    def write(self, path, text):
        p = os.path.join(self.tmp, path)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f:
            f.write(text)

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "change")

    def check(self):
        p = subprocess.run([sys.executable, SCRIPT, "main", "pr"], cwd=self.tmp, capture_output=True, text=True)
        return p.returncode, p.stdout + p.stderr

    def test_nothing_shipped_changed_needs_no_bump(self):
        self.write("README.md", "x")
        self.commit()
        self.assertEqual(self.check()[0], 0)

    def test_a_test_file_or_docs_needs_no_bump(self):
        self.write("scripts/test_x.py", "x")
        self.write("docs/a.md", "x")
        self.commit()
        self.assertEqual(self.check()[0], 0)

    def test_a_shipped_change_without_a_bump_fails(self):
        self.write("hooks/a.py", "2")
        self.commit()
        rc, out = self.check()
        self.assertEqual(rc, 1)
        self.assertIn("hooks/a.py", out)

    def test_a_shipped_change_with_a_bump_passes(self):
        self.write("hooks/a.py", "2")
        self.write(".claude-plugin/plugin.json", json.dumps({"name": "adw", "version": "1.0.1"}))
        self.commit()
        self.assertEqual(self.check()[0], 0)

    def test_a_lower_version_fails(self):
        self.write("commands/x.md", "x")
        self.write(".claude-plugin/plugin.json", json.dumps({"name": "adw", "version": "0.9.0"}))
        self.commit()
        self.assertEqual(self.check()[0], 1)

    def test_a_second_version_in_the_marketplace_fails(self):
        self.write(".claude-plugin/marketplace.json", json.dumps({"name": "adw", "plugins": [{"name": "adw", "source": "./", "version": "1.0.0"}]}))
        self.commit()
        self.assertEqual(self.check()[0], 1)

    def test_an_unreadable_ref_exits_2(self):
        p = subprocess.run([sys.executable, SCRIPT, "nope", "pr"], cwd=self.tmp, capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)


if __name__ == "__main__":
    unittest.main()
