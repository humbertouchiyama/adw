"""Tests for adw-e2e-pane.py against a fake `herdr` on PATH.
Run: cd scripts && python3 -m unittest -v test_adw_e2e_pane"""
from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "adw-e2e-pane.py")

FAKE_HERDR = r'''#!/usr/bin/env python3
import json, os, sys
fx = json.load(open(os.environ["FAKE_HERDR_FIXTURE"]))
args = sys.argv[1:]
with open(os.environ["FAKE_HERDR_LOG"], "a") as f:
    f.write(json.dumps(args) + "\n")
if args[:2] == ["agent", "list"]:
    if fx.get("list_fail"):
        sys.stderr.write("cannot reach the herdr server\n"); sys.exit(1)
    sys.stdout.write(fx.get("list_raw") or json.dumps({"result": {"agents": fx["agents"]}})); sys.exit(0)
if args[:2] == ["pane", "close"]:
    if fx.get("close_fail"):
        sys.stderr.write("no such pane\n"); sys.exit(1)
    sys.exit(0)
sys.stderr.write("fake herdr: unhandled %r\n" % args); sys.exit(1)
'''


class Close(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.bin = os.path.join(self.tmp, "bin")
        self.empty = os.path.join(self.tmp, "empty")
        os.mkdir(self.bin)
        os.mkdir(self.empty)
        herdr = os.path.join(self.bin, "herdr")
        with open(herdr, "w") as f:
            f.write(FAKE_HERDR)
        os.chmod(herdr, os.stat(herdr).st_mode | stat.S_IEXEC)
        self.fixture = os.path.join(self.tmp, "fx.json")
        self.log = os.path.join(self.tmp, "herdr.log")

    def run_close(self, name, agents=(), path_without_herdr=False, **fx):
        rows = [dict({"pane_id": pane}, **({} if agent is None else {"name": agent})) for agent, pane in agents]
        with open(self.fixture, "w") as f:
            json.dump(dict(fx, agents=rows), f)
        path = self.empty if path_without_herdr else self.bin + os.pathsep + os.environ["PATH"]
        env = dict(os.environ, PATH=path, FAKE_HERDR_FIXTURE=self.fixture, FAKE_HERDR_LOG=self.log)
        p = subprocess.run([sys.executable, SCRIPT, "close", "--agent", name], env=env, capture_output=True, text=True)
        return p.returncode, p.stdout.strip()

    def closed(self):
        if not os.path.exists(self.log):
            return []
        with open(self.log) as f:
            calls = [json.loads(line) for line in f]
        return [c[2] for c in calls if c[:2] == ["pane", "close"]]

    def test_closes_only_the_exact_name(self):
        out = self.run_close("e2e-shifts", agents=[("e2e-shifts", "w1:p9"), ("e2e-shifts-hunt", "w1:p8"), (None, "w1:p1")])
        self.assertEqual(out, (0, "closed w1:p9"))
        self.assertEqual(self.closed(), ["w1:p9"])

    def test_no_such_agent(self):
        self.assertEqual(self.run_close("e2e-shifts", agents=[(None, "w1:p1")]), (0, "no pane"))
        self.assertEqual(self.closed(), [])

    def test_two_agents_with_the_name_closes_neither(self):
        out = self.run_close("e2e-x", agents=[("e2e-x", "w1:p2"), ("e2e-x", "w1:p3")])
        self.assertEqual(out, (0, "not closed: 2 agents are named e2e-x"))
        self.assertEqual(self.closed(), [])

    def test_refuses_a_non_e2e_name(self):
        rc, _ = self.run_close("adw-orchestrator", agents=[("adw-orchestrator", "w1:p2")])
        self.assertEqual(rc, 2)
        self.assertEqual(self.closed(), [])
        self.assertFalse(os.path.exists(self.log), "herdr was called")

    def test_no_herdr(self):
        self.assertEqual(self.run_close("e2e-x", path_without_herdr=True), (0, "not closed: herdr not found"))

    def test_a_name_herdr_cannot_hold_says_so_and_calls_nothing(self):
        for name in ("e2e-" + "a" * 29, "e2e-Fix.Login"):
            with self.subTest(name=name):
                rc, out = self.run_close(name)
                self.assertEqual(rc, 0)
                self.assertTrue(out.startswith("not closed: %s is not a herdr agent name" % name), out)
                self.assertFalse(os.path.exists(self.log), "herdr was called")

    def test_a_32_character_name_is_looked_up(self):
        name = "e2e-" + "a" * 28
        self.assertEqual(self.run_close(name, agents=[(name, "w1:p2")]), (0, "closed w1:p2"))

    def test_a_failed_list_is_reported_and_is_not_an_error(self):
        out = self.run_close("e2e-x", list_fail=True)
        self.assertEqual(out, (0, "not closed: cannot reach the herdr server"))

    def test_output_that_is_not_the_list_is_reported(self):
        rc, out = self.run_close("e2e-x", list_raw="not json")
        self.assertEqual(rc, 0)
        self.assertTrue(out.startswith("not closed: "), out)

    def test_a_failed_close_is_reported_and_is_not_an_error(self):
        out = self.run_close("e2e-x", agents=[("e2e-x", "w1:p2")], close_fail=True)
        self.assertEqual(out, (0, "not closed: no such pane"))


if __name__ == "__main__":
    unittest.main()
