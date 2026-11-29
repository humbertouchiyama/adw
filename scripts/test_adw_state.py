"""Tests for adw-state.py: boundary against a scratch repo, evidence and label against a fake gh.
Run: cd scripts && python3 -m unittest -v test_adw_state"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "adw-state.py")
IDENTITY = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
FAKE_GH = r'''#!/usr/bin/env python3
import json, os, sys
state = json.load(open(os.environ["FAKE_STATE"]))
a = sys.argv[1:]
if a[:2] == ["pr", "view"] and "body" in a:
    print(state["body"])
elif a[:2] == ["pr", "view"] and "labels" in a:
    print("\n".join(state["labels"]))
elif a[:2] == ["pr", "edit"] and "--body-file" in a:
    if state.get("edit_fail"):
        sys.exit(1)
    body = open(a[a.index("--body-file") + 1]).read()
    if not state.get("drop_edit"):
        state["body"] = body
elif a[:2] == ["pr", "edit"] and "--add-label" in a:
    if not state.get("drop_label"):
        state["labels"].append(a[a.index("--add-label") + 1])
else:
    sys.exit(1)
json.dump(state, open(os.environ["FAKE_STATE"], "w"))
'''
BODY = "Summary\n\n```\ncontract   abc1234            depth D2       resumed-from 0\ncycles     fix 0/3 · review 0/2      progress-conditions none fired\npass       v1 x\n```\n"


def child_env(**extra):
    e = dict(os.environ)
    e.update(IDENTITY)
    e.update(extra)
    return e


def git(*args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True, env=child_env()).stdout.strip()


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.repo = os.path.join(self.tmp, "app")
        git("init", "-q", "-b", "develop", self.repo, cwd=self.tmp)
        self.commit("base", "a.txt", "0")
        git("switch", "-q", "-c", "adw/x-u1", cwd=self.repo)
        self.bin = os.path.join(self.tmp, "bin")
        os.mkdir(self.bin)
        with open(os.path.join(self.bin, "gh"), "w") as f:
            f.write(FAKE_GH)
        os.chmod(os.path.join(self.bin, "gh"), 0o755)
        self.state = os.path.join(self.tmp, "state.json")
        self.save({"body": BODY, "labels": []})

    def save(self, s):
        with open(self.state, "w") as f:
            json.dump(s, f)

    def load(self):
        with open(self.state) as f:
            return json.load(f)

    def commit(self, msg, name, text):
        with open(os.path.join(self.repo, name), "w") as f:
            f.write(text)
        git("add", "-A", cwd=self.repo)
        git("commit", "-q", "-m", msg, cwd=self.repo)

    def run_it(self, *args):
        p = subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True,
                           env=child_env(PATH=self.bin + os.pathsep + os.environ.get("PATH", ""), FAKE_STATE=self.state))
        return p.returncode, p.stdout.strip()

    def boundary(self, gates, *extra):
        return self.run_it("boundary", "--slug", "x", "--pr", "7", "--phase", "gates", "--gates", gates,
                           "--wt", self.repo, "--branch", "adw/x-u1", "--base", "develop", "--pr-state", "OPEN", *extra)


class Boundary(Base):
    def test_a_first_boundary_is_ok_and_writes_a_row(self):
        self.commit("feat: x", "a.txt", "1")
        rc, out = self.boundary("lint=green,unit=green")
        self.assertEqual((rc, out), (0, "ok boundary 1/16 · fix 0/3 · review 0/2"))
        rows = open(os.path.join(self.repo, ".git", "adw-runs", "x", "pr7.jsonl")).read().splitlines()
        self.assertEqual(len(rows), 1)

    def test_the_fix_cycle_is_the_highest_fix_attempt_on_the_branch(self):
        for n in (1, 2, 2, 4):
            self.commit("fix-attempt-%d: y" % n, "a.txt", "v%d%s" % (n, os.urandom(2).hex()))
        rc, out = self.boundary("unit=green")
        self.assertEqual(out, "fire 1 failed — fix cycle 4 started past the cap of 3")

    def test_review_and_smoke_caps(self):
        self.assertTrue(self.boundary("unit=green", "--review-cycle", "3")[1].startswith("fire 1 stop"))
        self.assertTrue(self.boundary("unit=green", "--smoke-cycle", "3")[1].startswith("fire 1 blocked"))

    def test_a_repeated_normalised_signature_fires_condition_2(self):
        self.commit("fix-attempt-1: y", "a.txt", "1")
        self.assertTrue(self.boundary("unit=red", "--red-cmd", "npm test", "--red-test", "spec/a.ts:3", "--red-message", "expected 3 to be 4")[1].startswith("ok"))
        self.commit("fix-attempt-2: y", "a.txt", "2")
        rc, out = self.boundary("unit=red", "--red-cmd", "npm test", "--red-test", "spec/a.ts:3", "--red-message", "expected 3 to be 5")
        self.assertTrue(out.startswith("fire 2 failed"), out)

    def test_a_different_test_id_is_progress(self):
        self.commit("fix-attempt-1: y", "a.txt", "1")
        self.boundary("unit=red", "--red-cmd", "npm test | tee x", "--red-test", "spec/a.ts:3", "--red-message", "a | b")
        self.commit("fix-attempt-2: y", "a.txt", "2")
        self.assertTrue(self.boundary("unit=red", "--red-cmd", "npm test | tee x", "--red-test", "spec/b.ts:9", "--red-message", "a | b")[1].startswith("ok"))

    def test_a_retried_call_is_not_a_new_boundary(self):
        self.commit("feat: x", "a.txt", "1")
        self.boundary("unit=green")
        self.commit("fix-attempt-1: y", "a.txt", "2")
        self.assertEqual(self.boundary("unit=green", "--repeat")[1].split(" · ")[0], "ok boundary 2/16")
        self.assertEqual(self.boundary("unit=green", "--repeat")[1].split(" · ")[0], "ok boundary 2/16")

    def test_two_units_before_their_prs_do_not_share_rows(self):
        git("switch", "-q", "-c", "adw/x-u2", "develop", cwd=self.repo)
        for _ in range(17):
            rc, out = self.run_it("boundary", "--slug", "x", "--pr", "0", "--phase", "gates", "--gates", "u=green",
                                  "--wt", self.repo, "--branch", "adw/x-u2", "--base", "develop",
                                  "--review-cycle", str(_))  # a distinct row each time
        git("switch", "-q", "adw/x-u1", cwd=self.repo)
        rc, out = self.run_it("boundary", "--slug", "x", "--pr", "0", "--phase", "gates", "--gates", "u=green",
                              "--wt", self.repo, "--branch", "adw/x-u1", "--base", "develop")
        self.assertEqual(out.split(" · ")[0], "ok boundary 1/16")

    def test_rows_before_the_pr_opened_carry_over(self):
        self.run_it("boundary", "--slug", "x", "--pr", "0", "--phase", "gates", "--gates", "unit=green",
                    "--wt", self.repo, "--branch", "adw/x-u1", "--base", "develop")
        self.commit("feat: x", "a.txt", "1")
        self.assertEqual(self.boundary("unit=green")[1].split(" · ")[0], "ok boundary 2/16")

    def test_two_consecutive_regressions_fire_condition_3_and_an_env_fault_does_not(self):
        self.commit("feat: x", "a.txt", "1")
        self.boundary("lint=green,unit=green")
        self.commit("fix-attempt-1: y", "a.txt", "2")
        self.assertTrue(self.boundary("lint=green,unit=red")[1].startswith("ok"))
        self.commit("fix-attempt-2: y", "a.txt", "3")
        self.assertTrue(self.boundary("lint=green,unit=green")[1].startswith("ok"))
        self.commit("fix-attempt-3: y", "a.txt", "4")
        self.assertTrue(self.boundary("lint=red,unit=green", "--env-fault")[1].startswith("ok"))

    def test_regression_twice_in_a_row(self):
        self.boundary("a=green,b=green,c=green")
        self.commit("fix-attempt-1: y", "a.txt", "2")
        self.boundary("a=red,b=green,c=green")
        self.commit("fix-attempt-2: y", "a.txt", "3")
        rc, out = self.boundary("a=red,b=red,c=green")
        self.assertTrue(out.startswith("fire 3 failed"), out)

    def test_not_run_to_red_is_no_regression(self):
        self.boundary("a=green,b=not-run")
        self.boundary("a=green,b=red")
        self.assertTrue(self.boundary("a=green,b=red,c=red")[1].startswith("ok"))

    def test_a_tree_the_branch_had_fires_condition_4(self):
        self.commit("feat: x", "a.txt", "1")
        self.commit("fix-attempt-1: y", "a.txt", "2")
        self.commit("fix-attempt-2: back", "a.txt", "1")
        rc, out = self.boundary("unit=green")
        self.assertTrue(out.startswith("fire 4 failed"), out)

    def test_a_stall_fires_only_on_a_repeat_boundary(self):
        self.commit("feat: x", "a.txt", "1")
        self.boundary("unit=green")
        self.assertTrue(self.boundary("unit=green")[1].startswith("ok"))
        rc, out = self.boundary("unit=green", "--repeat")
        self.assertTrue(out.startswith("fire 5 failed"), out)

    def test_the_seventeenth_boundary_is_blocked_and_a_smoke_restart_resets_it(self):
        for i in range(16):
            self.commit("feat: %d" % i, "a.txt", "n%d" % i)
            self.assertTrue(self.boundary("unit=green")[1].startswith("ok"))
        self.commit("feat: 17", "a.txt", "17")
        rc, out = self.boundary("unit=green")
        self.assertTrue(out.startswith("fire 6 blocked"), out)
        self.commit("feat: 18", "a.txt", "18")
        self.assertEqual(self.boundary("unit=green", "--smoke-restart")[1].split(" · ")[0], "ok boundary 1/16")

    def test_bad_input_exits_2(self):
        self.assertEqual(self.boundary("unit=blue"), (2, "boundary error — gate 'unit=blue': want <name>=green|red|not-run"))
        rc, out = self.run_it("boundary", "--slug", "x", "--pr", "7", "--phase", "g", "--gates", "a=green",
                              "--wt", self.tmp, "--branch", "b", "--base", "develop")
        self.assertEqual(rc, 2)


class Evidence(Base):
    def test_replaces_a_row_and_reads_it_back(self):
        rc, out = self.run_it("evidence", "--pr", "7", "--row", "cycles", "--value", "fix 1/3 · review 1/2      progress-conditions none fired")
        self.assertEqual((rc, out), (0, "evidence cycles written"))
        body = self.load()["body"]
        self.assertIn("cycles     fix 1/3 · review 1/2", body)
        self.assertEqual(body.count("cycles "), 1)

    def test_progress_conditions_is_written_on_the_cycles_line(self):
        self.run_it("evidence", "--pr", "7", "--row", "cycles", "--value", "fix 1/3 · review 1/2      progress-conditions none fired")
        rc, out = self.run_it("evidence", "--pr", "7", "--row", "progress-conditions", "--value", "2 failed — repeat")
        self.assertEqual(rc, 0, out)
        body = self.load()["body"]
        self.assertIn("cycles     fix 1/3 · review 1/2      progress-conditions 2 failed — repeat", body)
        self.assertEqual(body.count("progress-conditions"), 1)

    def test_adds_a_missing_row_before_the_fence(self):
        self.run_it("evidence", "--pr", "7", "--row", "smoke", "--value", "walk 1 · 0 defects")
        body = self.load()["body"]
        self.assertLess(body.index("smoke      walk 1"), body.rindex("```"))

    def test_no_block_or_a_lost_edit_is_an_error(self):
        self.save({"body": "no block here", "labels": []})
        rc, out = self.run_it("evidence", "--pr", "7", "--row", "cycles", "--value", "x")
        self.assertEqual(rc, 2)
        self.assertIn("no evidence block", out)
        self.save({"body": BODY, "labels": [], "drop_edit": True})
        rc, out = self.run_it("evidence", "--pr", "7", "--row", "cycles", "--value", "fix 2/3")
        self.assertEqual(rc, 2)
        self.assertIn("as written", out)


class Label(Base):
    def test_adds_and_verifies(self):
        self.assertEqual(self.run_it("label", "--pr", "7", "--label", "adw:blocked"), (0, "label adw:blocked on #7"))

    def test_a_label_that_did_not_land_is_an_error(self):
        self.save({"body": BODY, "labels": [], "drop_label": True})
        rc, out = self.run_it("label", "--pr", "7", "--label", "adw:blocked")
        self.assertEqual(rc, 2)
        self.assertIn("is not on #7", out)


if __name__ == "__main__":
    unittest.main()
