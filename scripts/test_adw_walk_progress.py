"""Tests for adw-walk-progress.py, and for the wait command of adw-build-smoke.md that calls it.
Run: cd scripts && python3 -m unittest -v test_adw_walk_progress"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "adw-walk-progress.py")
SMOKE = os.path.join(HERE, "..", "commands", "adw-build-smoke.md")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="adw walk ")
        self.addCleanup(self.tmp.cleanup)
        self.dir = os.path.join(self.tmp.name, "sweep")
        os.mkdir(self.dir)
        self.now = int(time.time())

    def put(self, name, minutes_old):
        path = os.path.join(self.dir, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write("x")
        os.utime(path, (self.now - minutes_old * 60,) * 2)


class Progress(Base):
    def run_it(self, start_min_ago, stall="20", folder=None):
        return subprocess.run([sys.executable, SCRIPT, "--start", str(self.now - start_min_ago * 60),
                               "--stall", stall, folder or self.dir], capture_output=True, text=True)

    def test_a_recent_file_at_any_depth_is_progress(self):
        self.put("BRIEF.md", 200)
        self.put("provision/build.log", 5)
        self.assertEqual(self.run_it(210).stdout, "running\n")

    def test_an_old_newest_file_is_a_stall_and_is_named(self):
        self.put("BRIEF.md", 200)
        self.put("screenshots/a-ipad.png", 25)
        self.assertEqual(self.run_it(210).stdout, "STALLED 25 screenshots/a-ipad.png\n")

    def test_the_window_never_starts_before_the_walk(self):
        self.put("old.md", 200)
        self.assertEqual(self.run_it(10).stdout, "running\n")

    def test_an_empty_folder_stalls_only_after_the_window(self):
        self.assertEqual(self.run_it(19).stdout, "running\n")
        self.assertEqual(self.run_it(21).stdout, "STALLED 21 no file\n")

    def test_a_folder_that_does_not_resolve_is_an_error_not_a_stall(self):
        for folder in (self.dir + "-none", "~/runs/x", "scripts", " "):
            p = self.run_it(60, folder=folder)
            self.assertEqual((p.returncode, p.stdout), (2, ""), folder)

    def test_finder_and_a_new_folder_are_not_progress(self):
        self.put("a.png", 25)
        self.put(".DS_Store", 0)
        os.mkdir(os.path.join(self.dir, "new"))
        self.assertTrue(self.run_it(60).stdout.startswith("STALLED 25 "))

    def test_a_bad_argument_prints_nothing_on_stdout(self):
        for stall in ("20m", "0"):
            p = self.run_it(60, stall=stall)
            self.assertEqual((p.returncode, p.stdout), (2, ""))


class WaitCommand(Base):
    """The command as the contract prints it, with its values written in and the 270 s cut to 0."""

    def wait(self, start_min_ago, test="false", n=240, progress=True, stall="20"):
        with open(SMOKE) as f:
            text = f.read()
        cmd = re.search(r"^ *(lim=.*)$", text, re.M).group(1)
        tail = re.search(r"^ *(else python3 .*adw-walk-progress\.py.*; fi)$", text, re.M).group(1)
        self.assertTrue(cmd.endswith("else echo running; fi"), cmd)
        if progress:
            cmd = cmd[:-len("else echo running; fi")] + tail
        for old, new in (("<start>", str(self.now - start_min_ago * 60)), ("<n>", str(n)), ("<test>", test),
                         ("+ 270", "+ 0"), ("<plugin>/scripts", HERE), ("<stall>", stall),
                         ("<progress folder>", self.dir)):
            self.assertTrue(old in cmd or not progress, old)
            cmd = cmd.replace(old, new)
        p = subprocess.run(["bash", "-c", cmd], capture_output=True, text=True, timeout=60)
        return (p.stdout + p.stderr).strip()

    def test_a_walk_past_two_hours_that_still_writes_goes_on(self):
        self.put("screenshots/a.png", 3)
        self.assertEqual(self.wait(125), "running")

    def test_a_quiet_walk_is_stalled(self):
        self.put("screenshots/a.png", 30)
        self.assertEqual(self.wait(125), "STALLED 30 screenshots/a.png")

    def test_the_hard_maximum_wins_over_progress(self):
        self.put("screenshots/a.png", 0)
        self.assertEqual(self.wait(241), "DEADLINE")

    def test_a_finished_walk_is_done_however_quiet(self):
        self.put("SUMMARY.md", 90)
        self.assertEqual(self.wait(125, test='[ -s "%s/SUMMARY.md" ] && true' % self.dir), "done")

    def test_without_the_stall_row_only_the_maximum_counts(self):
        self.put("screenshots/a.png", 90)
        self.assertEqual(self.wait(125, progress=False), "running")
        self.assertEqual(self.wait(125, n=120, progress=False), "DEADLINE")

    def test_a_broken_check_reads_as_running(self):
        self.put("screenshots/a.png", 90)
        self.assertEqual(self.wait(125, stall="soon"), "running")


if __name__ == "__main__":
    unittest.main()
