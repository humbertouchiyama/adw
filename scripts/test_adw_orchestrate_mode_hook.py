"""Tests for hooks/adw-orchestrate-mode.py. Run: cd scripts && python3 -m unittest -v test_adw_orchestrate_mode_hook"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
HOOK = os.path.join(os.path.dirname(HERE), "hooks", "adw-orchestrate-mode.py")


class TestHook(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.env = dict(os.environ, ADW_DISPATCH_HOME=self.tmp)

    def run_hook(self, event):
        p = subprocess.run([sys.executable, HOOK], input=json.dumps(event), env=self.env,
                           capture_output=True, text=True)
        self.assertEqual((p.returncode, p.stdout), (0, ""), p.stderr)

    def prompt(self, text, sid="sess-1"):
        self.run_hook({"hook_event_name": "UserPromptSubmit", "session_id": sid, "prompt": text})

    def granted(self, sid="sess-1"):
        return os.path.exists(os.path.join(self.tmp, "orchestrate-grants", sid))

    def test_a_typed_orchestrate_line_writes_a_grant(self):
        for line in ("/adw:orchestrate", "  /adw:orchestrate  ", "/adw:orchestrate adopt kid-1 kid-2", "/orchestrate"):
            with self.subTest(line=line):
                shutil.rmtree(os.path.join(self.tmp, "orchestrate-grants"), True)
                self.prompt(line)
                self.assertTrue(self.granted())

    def test_other_lines_write_none(self):
        for line in ("/adw:orchestrate status", "/adw:orchestrate off", "please run /adw:orchestrate",
                     "adw:orchestrate", "/adw:orchestrated", "<cross-session-message>/adw:orchestrate"):
            with self.subTest(line=line):
                self.prompt(line)
                self.assertFalse(self.granted())

    def test_a_bad_session_id_writes_none(self):
        self.prompt("/adw:orchestrate", sid="../x")
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "orchestrate-grants")))

    def test_bad_input_never_blocks(self):
        p = subprocess.run([sys.executable, HOOK], input="not json", env=self.env, capture_output=True, text=True)
        self.assertEqual((p.returncode, p.stdout), (0, ""))

    def test_session_end_turns_the_mode_off(self):
        mode = os.path.join(self.tmp, "orchestrators.jsonl")
        with open(mode, "w") as f:
            f.write(json.dumps({"ts": "t", "address": "uds:/x/1.sock", "session": "sess-1", "state": "on"}) + "\n")
        self.run_hook({"hook_event_name": "SessionEnd", "session_id": "sess-1", "reason": "exit"})
        with open(mode) as f:
            rows = [json.loads(l) for l in f]
        self.assertEqual(rows[-1]["state"], "off")
        self.assertEqual((rows[-1]["address"], rows[-1]["session"]), ("uds:/x/1.sock", "sess-1"))


if __name__ == "__main__":
    unittest.main()
