"""Tests for adw-cleanup.py against scratch repos and a fake gh. Run: cd scripts && python3 -m unittest -v test_adw_cleanup"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "adw-cleanup.py")
PROFILE = "## §3 — Branches\n\n| Role | Value |\n|---|---|\n| **default base** | `develop` |\n| **production branch** | `main` |\n"
FAKE_GH = '#!/bin/bash\n[ -n "$FAKE_GH_FAIL" ] && { echo "gh: no network" >&2; exit 1; }\ncat "$FAKE_PRS"\n'
IDENTITY = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}


def child_env(**extra):
    e = dict(os.environ)
    e.update(IDENTITY)
    e.update(extra)
    return e


def sh(*args, cwd):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, check=True, env=child_env()).stdout.strip()


class Cleanup(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.origin = os.path.join(self.tmp, "origin.git")
        sh("git", "init", "-q", "--bare", "-b", "develop", self.origin, cwd=self.tmp)
        self.main = os.path.join(self.tmp, "app")
        sh("git", "clone", "-q", self.origin, self.main, cwd=self.tmp)
        sh("git", "commit", "-q", "--allow-empty", "-m", "base", cwd=self.main)
        sh("git", "push", "-q", "origin", "HEAD:develop", cwd=self.main)
        self.profile = os.path.join(self.tmp, "repo-profile.md")
        with open(self.profile, "w") as f:
            f.write(PROFILE)
        self.bin = os.path.join(self.tmp, "bin")
        os.mkdir(self.bin)
        with open(os.path.join(self.bin, "gh"), "w") as f:
            f.write(FAKE_GH)
        os.chmod(os.path.join(self.bin, "gh"), 0o755)
        self.prs = os.path.join(self.tmp, "prs.json")
        self.set_prs([])

    def set_prs(self, prs):
        with open(self.prs, "w") as f:
            json.dump(prs, f)

    def worktree(self, name, branch=None, commits=1, push=False):
        path = os.path.join(self.main, ".claude", "worktrees", name)
        if branch:
            sh("git", "worktree", "add", "-q", "-b", branch, path, "develop", cwd=self.main)
        else:
            sh("git", "worktree", "add", "-q", "--detach", path, "develop", cwd=self.main)
        for i in range(commits):
            sh("git", "commit", "-q", "--allow-empty", "-m", "%s %d" % (name, i), cwd=path)
        if push and branch:
            sh("git", "push", "-q", "-u", "origin", branch, cwd=path)
        return path, sh("git", "rev-parse", "HEAD", cwd=path)

    def run_it(self, *extra, plan=True, **env):
        if plan and "--execute" in extra:
            self.run_it("--save-plan", **env)
        e = child_env(PATH=self.bin + os.pathsep + os.environ.get("PATH", ""), FAKE_PRS=self.prs, **env)
        p = subprocess.run([sys.executable, SCRIPT, "--repo", self.main, "--profile", self.profile,
                            "--current", self.main, *extra], capture_output=True, text=True, env=e)
        return p.returncode, p.stdout

    def bucket(self, out, name):
        return next(l.split()[0] for l in out.splitlines() if " %s " % name in l and not l.startswith("note"))

    def test_merged_pr_with_nothing_after_is_removed_only_with_execute(self):
        path, head = self.worktree("w1", "feat/a")
        self.set_prs([{"number": 7, "state": "MERGED", "headRefName": "feat/a", "baseRefName": "develop", "headRefOid": head}])
        rc, out = self.run_it()
        self.assertEqual((rc, self.bucket(out, "w1")), (0, "remove"), out)
        self.assertTrue(os.path.isdir(path))
        rc, out = self.run_it("--execute")
        self.assertEqual(rc, 0, out)
        self.assertFalse(os.path.isdir(path))
        self.assertNotIn("feat/a", sh("git", "branch", cwd=self.main))

    def test_commits_after_the_merge_need_you(self):
        path, head = self.worktree("w1", "feat/a")
        sh("git", "commit", "-q", "--allow-empty", "-m", "later", cwd=path)
        self.set_prs([{"number": 7, "state": "MERGED", "headRefName": "feat/a", "baseRefName": "develop", "headRefOid": head}])
        rc, out = self.run_it("--execute")
        self.assertEqual(self.bucket(out, "w1"), "needs-you", out)
        self.assertTrue(os.path.isdir(path))

    def test_open_pr_and_dirty_worktree_are_skipped(self):
        p1, _ = self.worktree("w1", "feat/a")
        p2, h2 = self.worktree("w2", "feat/b")
        with open(os.path.join(p2, "x.txt"), "w") as f:
            f.write("x")
        self.set_prs([{"number": 1, "state": "OPEN", "headRefName": "feat/a", "baseRefName": "develop", "headRefOid": "x"},
                      {"number": 2, "state": "MERGED", "headRefName": "feat/b", "baseRefName": "develop", "headRefOid": h2}])
        rc, out = self.run_it("--execute")
        self.assertIn("skip      w1 [feat/a] — open PR: #1", out)
        self.assertIn("skip      w2 [feat/b] — dirty:", out)
        self.assertTrue(os.path.isdir(p1) and os.path.isdir(p2))

    def test_closed_pr_with_unique_commits_needs_you(self):
        self.worktree("w1", "feat/a")
        self.set_prs([{"number": 3, "state": "CLOSED", "headRefName": "feat/a", "baseRefName": "develop", "headRefOid": "x"}])
        rc, out = self.run_it()
        self.assertEqual(self.bucket(out, "w1"), "needs-you", out)

    def test_closed_pr_with_nothing_unique_is_removed(self):
        self.worktree("w1", "feat/a", commits=0)
        self.set_prs([{"number": 3, "state": "CLOSED", "headRefName": "feat/a", "baseRefName": "develop", "headRefOid": "x"}])
        rc, out = self.run_it()
        self.assertEqual(self.bucket(out, "w1"), "remove", out)

    def test_gone_remote_with_local_commits_needs_you(self):
        path, _ = self.worktree("w1", "feat/a", push=True)
        sh("git", "push", "-q", "origin", "--delete", "feat/a", cwd=self.main)
        sh("git", "commit", "-q", "--allow-empty", "-m", "local", cwd=path)
        rc, out = self.run_it()
        self.assertEqual(self.bucket(out, "w1"), "needs-you", out)

    def test_detached_at_a_base_commit_is_removed(self):
        path, _ = self.worktree("pr-9", commits=0)
        rc, out = self.run_it("--execute")
        self.assertEqual(self.bucket(out, "pr-9"), "remove", out)
        self.assertFalse(os.path.isdir(path))

    def test_protected_branch_is_skipped(self):
        sh("git", "branch", "main", cwd=self.main)
        rc, out = self.run_it("--execute")
        self.assertIn("skip      main [main] — protected", out)
        self.assertIn("main", sh("git", "branch", cwd=self.main))

    def test_branchless_merged_branch_is_removed(self):
        sh("git", "branch", "old", cwd=self.main)
        head = sh("git", "rev-parse", "old", cwd=self.main)
        self.set_prs([{"number": 4, "state": "MERGED", "headRefName": "old", "baseRefName": "develop", "headRefOid": head}])
        rc, out = self.run_it("--execute")
        self.assertIn("removed branch old", out)

    def test_exclude_keeps_an_item(self):
        path, head = self.worktree("w1", "feat/a")
        self.set_prs([{"number": 7, "state": "MERGED", "headRefName": "feat/a", "baseRefName": "develop", "headRefOid": head}])
        self.run_it("--execute", "--exclude", "w1")
        self.assertTrue(os.path.isdir(path))

    def test_gh_unreachable_never_removes_a_branch_with_commits(self):
        path, _ = self.worktree("w1", "feat/a")
        rc, out = self.run_it("--execute", FAKE_GH_FAIL="1")
        self.assertIn("note: gh unreachable", out)
        self.assertEqual(self.bucket(out, "w1"), "needs-you", out)
        self.assertTrue(os.path.isdir(path))

    def test_a_profile_with_no_default_base_exits_2(self):
        with open(self.profile, "w") as f:
            f.write("## §3\n\n| Role | Value |\n|---|---|\n| **default base** | develop |\n")
        rc, _ = self.run_it()
        self.assertEqual(rc, 2)

    def test_bad_inputs_exit_2(self):
        p = subprocess.run([sys.executable, SCRIPT, "--repo", self.tmp, "--profile", self.profile], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        p = subprocess.run([sys.executable, SCRIPT, "--repo", self.main, "--profile", "/nope"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)

    def test_execute_with_no_saved_plan_exits_2(self):
        path, _ = self.worktree("pr-9", commits=0)
        rc, _ = self.run_it("--execute", plan=False)
        self.assertEqual(rc, 2)
        self.assertTrue(os.path.isdir(path))

    def test_an_item_that_became_remove_after_the_plan_is_kept(self):
        path, head = self.worktree("w1", "feat/a")
        self.run_it("--save-plan")
        self.set_prs([{"number": 7, "state": "MERGED", "headRefName": "feat/a", "baseRefName": "develop", "headRefOid": head}])
        rc, out = self.run_it("--execute", plan=False)
        self.assertIn("kept w1 — it became remove after the plan was shown", out)
        self.assertTrue(os.path.isdir(path))

    def test_detached_pr_worktree_with_commits_past_the_merged_head_needs_you(self):
        path, head = self.worktree("pr-12")
        sh("git", "commit", "-q", "--allow-empty", "-m", "local", cwd=path)
        self.set_prs([{"number": 12, "state": "MERGED", "headRefName": "feat/x", "baseRefName": "develop", "headRefOid": head}])
        rc, out = self.run_it("--execute")
        self.assertEqual(self.bucket(out, "pr-12"), "needs-you", out)
        self.assertTrue(os.path.isdir(path))


if __name__ == "__main__":
    unittest.main()
