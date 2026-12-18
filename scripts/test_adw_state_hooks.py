"""Tests for hooks/adw-continue.py (Stop) and adw-compact.py (SessionStart compact).
Run: cd scripts && python3 -m unittest -v test_adw_state_hooks"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

HOOKS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hooks")
CONTINUE = os.path.join(HOOKS, "adw-continue.py")
COMPACT = os.path.join(HOOKS, "adw-compact.py")


# No hook test reads this machine's dispatch ledger or session sockets: an orchestrated session running the
# suite would otherwise get its own role note from adw-compact.py.
ISOLATED = tempfile.mkdtemp(prefix="adw-hooks-test-")


def run(hook, event, env=None):
    env = {**os.environ, "ADW_DISPATCH_HOME": ISOLATED, "ADW_SOCKS_DIR": ISOLATED, **(env or {})}
    p = subprocess.run([sys.executable, hook], input=json.dumps(event) if not isinstance(event, str) else event,
                       capture_output=True, text=True, env=env)
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout) if p.stdout.strip() else None


class Continue(unittest.TestCase):
    def test_blocks_once_on_a_building_handoff_with_no_tool_call(self):
        out = run(CONTINUE, {"last_assistant_message": "specs  3\nNext: nothing — building u1 · u3\n", "stop_hook_active": False})
        self.assertEqual(out["decision"], "block")
        self.assertIn("/adw:build", out["reason"])
        self.assertIsNone(run(CONTINUE, {"last_assistant_message": "Next: nothing — building u1", "stop_hook_active": True}))

    def test_blocks_on_a_skipped_gate(self):
        out = run(CONTINUE, {"last_assistant_message": "gate skipped — no question needs you", "stop_hook_active": False})
        self.assertIn("Phase 3", out["reason"])

    def test_lets_other_stops_through(self):
        for text in ("Next: /adw:build my-slug", "I said Next: nothing — building is wrong here", "", "done"):
            with self.subTest(text=text):
                self.assertIsNone(run(CONTINUE, {"last_assistant_message": text, "stop_hook_active": False}))
        self.assertIsNone(run(CONTINUE, "not json"))

    def test_reads_the_transcript_when_the_input_has_no_last_message(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        t = os.path.join(d, "t.jsonl")

        def write(*entries):
            with open(t, "w") as f:
                for e in entries:
                    f.write(json.dumps(e) + "\n")

        text = {"type": "assistant", "message": {"id": "m2", "content": [{"type": "text", "text": "Next: nothing — building u1"}]}}
        tool = {"type": "assistant", "message": {"id": "m2", "content": [{"type": "tool_use", "name": "Skill", "input": {}}]}}
        user = {"type": "user", "message": {"content": "go"}}
        write(user, text)
        self.assertEqual(run(CONTINUE, {"transcript_path": t})["decision"], "block")
        write(user, text, tool)
        self.assertIsNone(run(CONTINUE, {"transcript_path": t}))
        self.assertIsNone(run(CONTINUE, {"transcript_path": os.path.join(d, "missing.jsonl")}))


class Compact(unittest.TestCase):
    def setUp(self):
        self.repo = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.repo, True)
        subprocess.run(["git", "init", "-q", self.repo], check=True)

    def test_silent_without_a_run(self):
        self.assertIsNone(run(COMPACT, {"source": "compact", "cwd": self.repo}))
        self.assertIsNone(run(COMPACT, {"source": "compact", "cwd": tempfile.gettempdir() + "/no-such-dir-adw"}))

    def test_names_the_proposal_file_of_a_run(self):
        f = os.path.join(self.repo, ".git", "adw-runs", "billing-freeze", "proposal.md")
        os.makedirs(os.path.dirname(f))
        open(f, "w").close()
        ctx = run(COMPACT, {"source": "compact", "cwd": self.repo})["hookSpecificOutput"]
        self.assertEqual(ctx["hookEventName"], "SessionStart")
        self.assertIn("billing-freeze", ctx["additionalContext"])
        self.assertIn(f, ctx["additionalContext"])

    def test_a_stale_run_folder_is_not_a_run(self):
        d = os.path.join(self.repo, ".git", "adw-runs", "old")
        os.makedirs(d)
        f = os.path.join(d, "proposal.md")
        open(f, "w").close()
        old = time.time() - 3 * 24 * 3600
        os.utime(f, (old, old))
        os.utime(d, (old, old))
        self.assertIsNone(run(COMPACT, {"source": "compact", "cwd": self.repo}))

    def test_an_adw_worktree_alone_is_a_run(self):
        os.makedirs(os.path.join(self.repo, ".claude", "worktrees", "adw-billing-freeze-u02"))
        os.makedirs(os.path.join(self.repo, ".git", "worktrees", "adw-billing-freeze-u02", "logs"))
        open(os.path.join(self.repo, ".git", "worktrees", "adw-billing-freeze-u02", "logs", "HEAD"), "w").close()
        ctx = run(COMPACT, {"source": "compact", "cwd": self.repo})["hookSpecificOutput"]["additionalContext"]
        self.assertIn("(billing-freeze)", ctx)
        self.assertIn("adw-build.md", ctx)
        self.assertIn("adw-build-loop.md", ctx)  # the part file of Phase 3, not only the entry

    def test_other_sources_are_ignored(self):
        os.makedirs(os.path.join(self.repo, ".git", "adw-runs", "x"))
        self.assertIsNone(run(COMPACT, {"source": "startup", "cwd": self.repo}))


class CompactOrchestrator(unittest.TestCase):
    """The role survives a compaction: an orchestrator's mode, and an orchestrated child's one trusted sender."""

    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        path = os.path.join(self.tmp, "%d.sock" % os.getpid())
        open(path, "w").close()
        self.me = "uds:" + path
        self.env = {"ADW_DISPATCH_HOME": self.tmp, "ADW_SOCKS_DIR": self.tmp}

    def append(self, name, row):
        with open(os.path.join(self.tmp, name), "a") as f:
            f.write(json.dumps(row) + "\n")

    def context(self):
        out = run(COMPACT, {"source": "compact", "cwd": self.tmp, "session_id": "sess-1"}, self.env)
        return out and out["hookSpecificOutput"]["additionalContext"]

    def test_silent_for_an_ordinary_session(self):
        self.assertIsNone(self.context())

    def test_an_orchestrator_is_told_its_role_and_children(self):
        self.append("orchestrators.jsonl", {"address": self.me, "session": "sess-1", "state": "on"})
        self.append("ledger.jsonl", {"ts": "t", "name": "kid", "orchestrator": self.me, "status": "dispatched"})
        text = self.context()
        self.assertIn("adw-orchestrate.md", text)
        self.assertIn(self.me, text)
        self.assertIn("kid", text)

    def test_a_session_that_reuses_the_pid_is_not_told_it_orchestrates(self):
        self.append("orchestrators.jsonl", {"address": self.me, "session": "sess-old", "state": "on"})
        self.assertIsNone(self.context())

    def test_a_child_is_told_the_one_sender_it_trusts(self):
        self.append("ledger.jsonl", {"ts": "t", "name": "kid", "orchestrator": "uds:/tmp/cc-socks/1.sock",
                                     "child_address": self.me, "brief": "/b/kid.md", "status": "dispatched"})
        text = self.context()
        self.assertIn("Orchestrator: uds:/tmp/cc-socks/1.sock", text)
        self.assertIn("/b/kid.md", text)


if __name__ == "__main__":
    unittest.main()
