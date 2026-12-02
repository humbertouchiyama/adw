"""Tests for hooks/adw-version.py, the plugin's version check. Run: cd scripts && python3 -m unittest -v test_adw_version"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
HOOK = os.path.join(HERE, "..", "hooks", "adw-version.py")


class Version(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root = os.path.join(self.tmp, "plugin")
        os.makedirs(os.path.join(self.root, ".claude-plugin"))
        self.data = os.path.join(self.tmp, "data")
        self.latest = os.path.join(self.tmp, "latest.json")

    def put(self, path, version):
        with open(path, "w") as f:
            json.dump({"name": "adw", "version": version}, f)

    def run_hook(self, installed="1.0.0", latest="1.0.0", url=True, event=None, **env):
        if installed is not None:
            self.put(os.path.join(self.root, ".claude-plugin", "plugin.json"), installed)
        if latest is not None:
            self.put(self.latest, latest)
        e = dict(os.environ, CLAUDE_PLUGIN_ROOT=self.root, CLAUDE_PLUGIN_DATA=self.data)
        e.pop("ADW_VERSION_URL", None)
        if url:
            e["ADW_VERSION_URL"] = "file://" + self.latest
        e.update(env)
        p = subprocess.run([sys.executable, HOOK], input=json.dumps(event or {"source": "startup"}),
                           capture_output=True, text=True, env=e, timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout) if p.stdout.strip() else None

    def test_current_is_silent(self):
        out = self.run_hook("1.2.0", "1.2.0")
        self.assertNotIn("systemMessage", out)
        self.assertIn(self.root, out["hookSpecificOutput"]["additionalContext"])  # the plugin root is always given

    def test_ahead_is_silent(self):
        self.assertNotIn("systemMessage", self.run_hook("1.3.0", "1.2.9"))

    def test_behind_warns_the_user_and_the_model(self):
        out = self.run_hook("1.2.0", "1.10.0")
        self.assertEqual(out["systemMessage"], "⚠ ADW plugin 1.2.0 is behind 1.10.0: run /plugin marketplace update")
        self.assertIn(out["systemMessage"], out["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "SessionStart")

    def test_an_unreachable_origin_is_a_warning_not_an_error(self):
        out = self.run_hook("1.0.0", None, ADW_VERSION_URL="file://" + os.path.join(self.tmp, "nope.json"))
        self.assertEqual(out["systemMessage"], "⚠ ADW plugin 1.0.0: could not check for updates (no answer from origin)")

    def test_a_bad_latest_file_is_a_warning(self):
        with open(self.latest, "w") as f:
            f.write("not json")
        out = self.run_hook("1.0.0", None)
        self.assertIn("could not check", out["systemMessage"])

    def test_an_unreadable_installed_version_is_a_warning(self):
        out = self.run_hook(None, "1.0.0")
        self.assertIn("unreadable", out["systemMessage"])

    def test_a_compaction_repeats_the_cached_answer_and_makes_no_call(self):
        # nothing cached yet: silent, and the (reachable) origin is not asked
        self.assertNotIn("systemMessage", self.run_hook("1.0.0", "9.0.0", event={"source": "compact"}))
        self.assertFalse(os.path.exists(os.path.join(self.data, "latest-version.json")))
        # the session start cached "behind": the compaction repeats it, even when the cache is old
        self.run_hook("1.0.0", "9.0.0")
        with open(os.path.join(self.data, "latest-version.json"), "w") as f:
            json.dump({"at": 0, "version": "9.0.0"}, f)
        out = self.run_hook("1.0.0", "2.0.0", event={"source": "compact"})
        self.assertIn("behind 9.0.0", out["systemMessage"])

    def test_a_failing_gh_falls_back_to_the_public_raw_url(self):
        fake = os.path.join(self.tmp, "bin")
        os.makedirs(fake)
        with open(os.path.join(fake, "gh"), "w") as f:
            f.write("#!/bin/sh\necho 'gh: not logged in' >&2\nexit 1\n")
        os.chmod(os.path.join(fake, "gh"), 0o755)
        raw = os.path.join(self.tmp, "raw", "o", "r", "main", ".claude-plugin")
        os.makedirs(raw)
        self.put(os.path.join(raw, "plugin.json"), "3.0.0")
        out = self.run_hook("1.0.0", None, url=False, PATH=fake + os.pathsep + os.environ["PATH"],
                            ADW_RAW_BASE="file://" + os.path.join(self.tmp, "raw"), ADW_PLUGIN_REPO="o/r")
        self.assertIn("behind 3.0.0", out["systemMessage"])

    def test_a_failed_check_is_remembered_for_five_minutes(self):
        gone = "file://" + os.path.join(self.tmp, "nope.json")
        self.assertIn("could not check", self.run_hook("1.0.0", None, ADW_VERSION_URL=gone)["systemMessage"])
        # origin is back, but the failure is fresh: the same line, no new call
        self.assertIn("could not check", self.run_hook("1.0.0", "1.0.0")["systemMessage"])
        with open(os.path.join(self.data, "latest-version.json"), "w") as f:
            json.dump({"at": 0, "failed": True}, f)
        self.assertNotIn("systemMessage", self.run_hook("1.0.0", "1.0.0"))

    def test_a_fresh_answer_is_reused_and_a_stale_one_is_not(self):
        self.run_hook("1.0.0", "1.0.0")
        out = self.run_hook("1.0.0", "2.0.0")  # origin moved, but the cached answer is under 15 minutes old
        self.assertNotIn("systemMessage", out)
        with open(os.path.join(self.data, "latest-version.json"), "w") as f:
            json.dump({"at": 0, "version": "1.0.0"}, f)
        out = self.run_hook("1.0.0", "2.0.0")
        self.assertIn("behind 2.0.0", out["systemMessage"])

    def test_garbage_on_stdin_never_fails(self):
        e = dict(os.environ, CLAUDE_PLUGIN_ROOT=self.root, CLAUDE_PLUGIN_DATA=self.data)
        p = subprocess.run([sys.executable, HOOK], input="}{", capture_output=True, text=True, env=e, timeout=30)
        self.assertEqual(p.returncode, 0)


if __name__ == "__main__":
    unittest.main()
