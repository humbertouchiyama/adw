"""Tests for adw-spend.py. Run: cd scripts && python3 -m unittest -v test_adw_spend"""
import importlib.util
import json
import os
import subprocess
import sys
import time
import unittest
from datetime import datetime, timezone

from adw_analyze import pricing
from adw_analyze.config import Repo
from adw_analyze.facts import Intent, assemble
from adw_analyze.github import PR
from adw_analyze.testkit import SCRIPTS, TmpCase, assistant, tool_use, usage, user_prompt, write_session, write_subagent
from adw_analyze.transcripts import read_session

CLI = os.path.join(SCRIPTS, "adw-spend.py")
_spec = importlib.util.spec_from_file_location("adw_spend", CLI)
spend = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(spend)
NOW = time.time()
OPUS = "claude-opus-5-6"   # $20 per million output tokens


def ts(ago: float) -> str:
    return datetime.fromtimestamp(NOW - ago, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def dollars(ago: float, n: float, mid: str, model: str = OPUS, **kw) -> dict:
    return assistant(ts(ago), mid, model=model, usage_=usage(input_tokens=0, output_tokens=int(n * 50_000)), **kw)


class Spend(TmpCase):
    def setUp(self):
        super().setUp()
        self.home = self.mkdir("home")
        self.projects = os.path.join(self.home, ".claude", "projects")
        self.dir = os.path.join(self.home, ".claude", "adw-dispatch")
        self.repo = self.git_repo("my app")
        self.base()

    def base(self, **over):
        b = {"schema": 1, "written": NOW, "per_unit": 10.0, "intents": 40, "prices_as_of": pricing.PRICES_AS_OF}
        self.write_json(os.path.join(self.dir, "spend-base.json"), {**b, **over})

    def run_spend(self, *args, sid="s1", cwd=None):
        env = {**os.environ, "HOME": self.home}
        env.pop("CLAUDE_CODE_SESSION_ID", None)
        if sid:
            env["CLAUDE_CODE_SESSION_ID"] = sid
        r = subprocess.run([sys.executable, CLI, *map(str, args)], capture_output=True, text=True, env=env, cwd=cwd or self.repo)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stderr, "")
        self.assertEqual(r.stdout.count("\n"), 1, r.stdout)
        return r.stdout.strip()

    def session(self, sid, *records):
        write_session(self.projects, "-app", sid, list(records))

    def start(self, ago=1000, slug="alpha", sid="s1"):
        return self.run_spend("start", "--slug", slug, "--t0", int(NOW - ago), sid=sid)

    def check(self, *extra, units=1, slug="alpha", sid="s1"):
        return self.run_spend("check", "--slug", slug, "--units", units, *extra, sid=sid)

    def test_estimate(self):
        self.assertEqual(self.run_spend("estimate", "--units", 3), "cost    about $30 at API prices · 3 units · walks not included")
        self.assertIn("1 unit ·", self.run_spend("estimate", "--units", 1))
        self.assertTrue(self.run_spend("estimate", "--units", 0).startswith("unknown — "))

    def test_every_reason_for_no_baseline(self):
        for over, why in (({"intents": 19}, "19 intents"), ({"written": NOW - 61 * 86400}, "older than 60 days"),
                          ({"prices_as_of": "2020-01-01"}, "another price table"), ({"per_unit": 0}, "is 0"),
                          ({"per_unit": "x"}, "not readable")):
            self.base(**over)
            got = self.run_spend("estimate", "--units", 1)
            self.assertTrue(got.startswith("unknown — ") and why in got, got)
        os.remove(os.path.join(self.dir, "spend-base.json"))
        self.assertIn("no baseline yet", self.run_spend("estimate", "--units", 1))

    def test_counts_from_t0_with_subagents_and_each_message_once(self):
        self.session("s1", dollars(2000, 100, "before"), dollars(900, 4, "a"), dollars(900, 4, "a"))
        write_subagent(self.projects, "-app", "s1", "x", [dollars(800, 5, "b")], "t0")
        write_subagent(self.projects, "-app", "s1", "y", [dollars(800, 5, "b")], "t1")
        self.assertEqual(self.start(), "started")
        self.assertEqual(self.check(), "ok 0.9× expected · $9 of about $10 · walks not included")

    def test_each_side_of_the_goal_and_told_once(self):
        self.start()
        self.session("s1", dollars(900, 19.9, "a"))
        self.assertTrue(self.check().startswith("ok 2.0×"))
        self.session("s1", dollars(900, 20, "a"))
        self.assertTrue(self.check().startswith("goal 2.0×"))
        self.assertTrue(self.check().startswith("ok 2.0×"))

    def test_each_side_of_the_limit_and_only_before_a_unit(self):
        self.start()
        self.session("s1", dollars(900, 39.9, "a"))
        self.assertTrue(self.check("--before-unit").startswith("goal"))
        self.session("s1", dollars(900, 40, "a"))
        self.assertTrue(self.check().startswith("ok 4.0×"))
        self.assertTrue(self.check("--before-unit").startswith("limit 4.0×"))
        self.assertTrue(self.check("--before-unit").startswith("limit 4.0×"))   # it stays until the owner says go on

    def test_raise_adds_to_what_is_spent(self):
        self.start()
        self.session("s1", dollars(900, 70, "a"))
        self.assertTrue(self.check("--before-unit").startswith("limit 7.0×"))
        self.assertEqual(self.run_spend("raise", "--slug", "alpha", "--units", 1), "raised to 9× expected")
        self.assertTrue(self.check("--before-unit").startswith("ok 7.0×"))
        self.session("s1", dollars(900, 90, "a"))
        self.assertTrue(self.check("--before-unit").startswith("limit 9.0×"))

    def test_a_resumed_run_keeps_the_earlier_session(self):
        self.session("s1", dollars(900, 12, "a"))
        self.session("s2", dollars(300, 9, "b"))
        self.start()
        self.start(ago=400, sid="s2")
        self.assertTrue(self.check(sid="s2").startswith("goal 2.1×"))

    def test_an_extended_intent_divides_by_every_unit(self):
        self.session("s1", dollars(900, 30, "a"))
        self.start()
        self.assertTrue(self.check(units=3).startswith("ok 1.0×"))

    def test_a_second_intent_in_one_session_starts_at_its_own_t0(self):
        self.session("s1", dollars(900, 15, "a"), dollars(300, 3, "b"))
        self.start()
        self.start(ago=400, slug="beta")
        self.assertTrue(self.check(slug="beta").startswith("ok 0.3×"))
        self.assertIn("no `start` row", self.check())   # alpha's span is closed: this session left it
        self.start(ago=100)
        self.assertTrue(self.check().startswith("ok 1.5×"))   # and beta's spend is not alpha's

    def test_start_twice_keeps_the_first_t0(self):
        self.session("s1", dollars(900, 5, "a"))
        self.start()
        self.start(ago=100)
        self.assertTrue(self.check().startswith("ok 0.5×"))

    def test_the_repo_is_part_of_the_key_and_a_worktree_shares_it(self):
        self.session("s1", dollars(900, 5, "a"))
        self.git("commit", "-q", "--allow-empty", "-m", "c", cwd=self.repo)
        wt = os.path.join(self.tmp, "wt")
        self.git("worktree", "add", "-q", wt, cwd=self.repo)
        self.start()
        self.assertTrue(self.run_spend("check", "--slug", "alpha", "--units", 1, cwd=wt).startswith("ok"))
        self.assertIn("no `start` row", self.run_spend("check", "--slug", "alpha", "--units", 1, cwd=self.git_repo("other")))

    def test_unknown_never_fails_the_run(self):
        self.assertIn("no `start` row", self.check())
        self.start()
        self.assertIn("no transcript", self.check())
        self.session("s1", dollars(900, 1, "a", model="claude-opus-5-7"))
        self.assertIn("no published price here for claude-opus-5-7", self.check())
        self.assertIn("no session id", self.check(sid=None))
        self.assertIn("bad slug", self.check(slug="../x"))
        self.assertIn("not in a git checkout", self.run_spend("check", "--slug", "alpha", "--units", 1, cwd=self.home))
        self.assertIn("not a recent", self.run_spend("start", "--slug", "alpha", "--t0", 5))
        self.assertTrue(self.run_spend("check", "--slug", "alpha").startswith("unknown — "))
        self.assertTrue(self.run_spend("nonsense").startswith("unknown — "))
        for text in ("{", "[]", '{"spans": [{}]}'):
            with open(os.path.join(self.dir, "spend", "my-app--alpha.json"), "w") as f:
                f.write(text)
            self.assertTrue(self.check().startswith("unknown — "))

    def test_an_unknown_model_before_t0_does_not_matter(self):
        self.session("s1", dollars(2000, 1, "z", model="claude-opus-5-7"), dollars(900, 1, "a"))
        self.start()
        self.assertTrue(self.check().startswith("ok"))

    def test_state_and_baseline_are_private_files(self):
        self.start()
        p = os.path.join(self.dir, "spend", "my-app--alpha.json")
        self.assertEqual(os.stat(p).st_mode & 0o777, 0o600)
        with open(p) as f:
            self.assertEqual(json.load(f)["limit"], 4.0)


PR_REST = dict(unit=None, adw=True, state="MERGED", created=ts(200), closed=None, last_edited=None, base="develop", merge_sha=None)


class Baseline(TmpCase):
    def test_counts_as_check_counts(self):
        projects = self.mkdir("projects")
        run = [assistant(ts(5000), "r", model=OPUS, usage_=usage(input_tokens=0, output_tokens=0),
                         tools=[tool_use("k", "Skill", skill="adw:init", args="x")])]
        paths = [write_session(projects, "-app", "m1", [dollars(9000, 50, "chat"), *run, dollars(4000, 6, "a")]),
                 write_subagent(projects, "-app", "m1", "s", [dollars(3900, 2, "b")], "t"),
                 write_session(projects, "-app", "m2", [dollars(4000, 99, "c")]),   # never ran init or build: a walk
                 write_session(projects, "-app", "m3", [*run, dollars(4000, 9, "d", model="claude-opus-5-7")])]
        ss = [read_session(p, {}) for p in paths]

        def pr(slug, title, merged):
            return PR(repo="app", number=1, title=title, slug=slug, **{**PR_REST, "merged": merged, "head": "adw/" + slug})
        facts = assemble([Repo(name="app", slug="o/app")], {"app": []}, [], [], ts(0))
        facts.sessions = ss
        facts.intents = [Intent("app", "alpha", [pr("alpha", "[adw alpha u1+u2] x", ts(100))], ss[:3]),
                         Intent("app", "beta", [pr("beta", "[adw beta u1] x", ts(100))], ss[3:]),   # no price of its own
                         Intent("app", "old", [pr("old", "[adw old u1] x", ts(57 * 86400))], ss[:1])]
        per_unit, n = spend.baseline(facts, NOW)
        self.assertEqual(n, 1)
        self.assertAlmostEqual(per_unit, 4.0, places=2)

    def test_a_typed_command_is_a_run_start_and_a_mention_is_not(self):
        p = write_session(self.mkdir("projects"), "-app", "m", [
            user_prompt(ts(50), "try /adw:init later"),
            user_prompt(ts(40), "<command-message>x</command-message>\n<command-name>/adw:build</command-name>"),
            assistant(ts(30), "a", tools=[tool_use("k", "Skill", skill="adw:code-review")])])
        self.assertEqual(read_session(p, {}).run_starts, [ts(40)])


if __name__ == "__main__":
    unittest.main()
