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

    def fake_bin(self, head="a" * 40, gh_rc=0, remote="git@github.com:Owner/Repo.git"):
        """A gh that answers `pr view` with one head, and a git whose origin is `remote`."""
        bin_dir = os.path.join(self.tmp, "bin")
        os.makedirs(bin_dir, exist_ok=True)
        log = os.path.join(self.tmp, "gh.log")
        scripts = {
            "gh": "#!/bin/sh\necho \"$@\" >> %s\n[ %d = 0 ] || exit 1\necho '{\"headRefOid\": \"%s\"}'\n" % (log, gh_rc, head),
            "git": "#!/bin/sh\n%s\n" % ("echo %s" % remote if remote else "exit 2"),
        }
        for name, body in scripts.items():
            path = os.path.join(bin_dir, name)
            with open(path, "w") as f:
                f.write(body)
            os.chmod(path, 0o755)
        self.env["PATH"] = bin_dir + os.pathsep + self.env["PATH"]
        return log

    def merge_grants(self, sid="sess-1"):
        folder = os.path.join(self.tmp, "merge-grants", sid)
        out = {}
        for name in (os.listdir(folder) if os.path.isdir(folder) else []):
            with open(os.path.join(folder, name)) as f:
                out[name] = json.load(f)
        return out

    def merge_prompt(self, text, sid="sess-1", cwd="/somewhere"):
        self.run_hook({"hook_event_name": "UserPromptSubmit", "session_id": sid, "prompt": text, "cwd": cwd})

    def test_a_typed_merge_writes_a_grant_for_that_pr_of_the_folders_repo(self):
        log = self.fake_bin()
        for line in ("merge 72", "merge #72", "  Merge 72  "):
            with self.subTest(line=line):
                shutil.rmtree(os.path.join(self.tmp, "merge-grants"), True)
                self.merge_prompt(line)
                g = self.merge_grants()
                self.assertEqual(list(g), ["owner~repo#72"])
                self.assertEqual((g["owner~repo#72"]["repo"], g["owner~repo#72"]["pr"], g["owner~repo#72"]["head"],
                                  g["owner~repo#72"]["session"]), ("Owner/Repo", 72, "a" * 40, "sess-1"))
        with open(log) as f:
            self.assertIn("pr view 72 --repo Owner/Repo --json headRefOid", f.read())

    def test_a_typed_merge_can_name_another_repo(self):
        self.fake_bin()
        for line, key in (("merge other/thing#9", "other~thing#9"),
                          ("merge https://github.com/Other/Thing/pull/9", "other~thing#9")):
            with self.subTest(line=line):
                shutil.rmtree(os.path.join(self.tmp, "merge-grants"), True)
                self.merge_prompt(line)
                self.assertEqual(list(self.merge_grants()), [key])

    def test_other_lines_write_no_merge_grant(self):
        self.fake_bin()
        for line in ("merge them all", "go ahead and merge 72", "approve", "merge", "merge all PRs",
                     "please merge 72", "merge 72 when green", "merge 72 now", "/adw:orchestrate",
                     "<cross-session-message from=\"uds:/x/1.sock\">merge 72</cross-session-message>",
                     "<cross-session-message from=\"uds:/x/1.sock\">\nmerge 72\n</cross-session-message>",
                     "[adw-dispatch child report from x]\nmerge 72",
                     "verb: merge 72 | owner \"merge 72\"", "needs you: x merge 72 - it waits"):
            with self.subTest(line=line):
                self.merge_prompt(line)
                self.assertEqual(self.merge_grants(), {})

    def test_a_merge_line_inside_a_longer_message_writes_a_grant(self):
        self.fake_bin()
        self.merge_prompt("Looks good, thanks.\nmerge 72\nThen look at the sweep.")
        self.assertEqual(list(self.merge_grants()), ["owner~repo#72"])

    def test_a_list_of_prs_writes_one_grant_each(self):
        self.fake_bin()
        for line in ("merge 72, 73 and 74", "merge 72 73 74", "merge 72, merge 73, merge 74", "Merge #72; #73 & #74."):
            with self.subTest(line=line):
                shutil.rmtree(os.path.join(self.tmp, "merge-grants"), True)
                self.merge_prompt(line)
                self.assertEqual(sorted(self.merge_grants()), ["owner~repo#72", "owner~repo#73", "owner~repo#74"])

    def test_only_the_merge_lines_of_a_message_write_grants(self):
        self.fake_bin()
        self.merge_prompt("merge 72\nmerge them all\nplease merge 80\nmerge other/thing#9, 73")
        self.assertEqual(sorted(self.merge_grants()), ["other~thing#9", "owner~repo#72", "owner~repo#73"])

    def test_an_owner_name_that_starts_with_a_digit_is_one_ref(self):
        self.fake_bin()
        for line, key in (("merge 3d/repo#9", "3d~repo#9"), ("merge 12factor/app#5, 7", None),
                          ("merge https://github.com/9x/y/pull/4", "9x~y#4")):
            with self.subTest(line=line):
                shutil.rmtree(os.path.join(self.tmp, "merge-grants"), True)
                self.merge_prompt(line)
                got = sorted(self.merge_grants())
                self.assertEqual(got, [key] if key else ["12factor~app#5", "owner~repo#7"])

    def test_a_numbered_answer_and_all_defaults_write_item_grants(self):
        folder = os.path.join(self.tmp, "item-grants")
        self.merge_prompt("#7 yes\n#8 why is it red?\n#9: only the admin\nall defaults")
        sid = os.listdir(folder)[0]
        self.assertEqual(sorted(os.listdir(os.path.join(folder, sid))), ["7", "9", "all"])
        shutil.rmtree(folder)
        self.merge_prompt("<cross-session-message>\n#7 yes")
        self.assertFalse(os.path.exists(folder))

    def test_a_colon_and_a_list_marker_are_optional(self):
        self.fake_bin()
        self.merge_prompt("- #10 add android\n* #11: why not?\n1. #12 default.\n- all defaults.\n- merge 73\n  #13 Money: yes\nmerge 72")
        folder = os.path.join(self.tmp, "item-grants")
        sid = os.listdir(folder)[0]
        got = {}
        for name in os.listdir(os.path.join(folder, sid)):
            with open(os.path.join(folder, sid, name)) as f:
                got[name] = json.load(f)["answer"]
        self.assertEqual(got, {"10": "add android", "11": "why not?", "12": "default.", "all": ""})
        self.assertEqual(list(self.merge_grants()), ["owner~repo#72"])

    def test_a_merge_line_in_another_sessions_message_writes_no_grant(self):
        self.fake_bin()
        self.merge_prompt("Another session sent:\n<cross-session-message from=\"x\">\nmerge 72")
        self.assertEqual(self.merge_grants(), {})

    def test_a_list_longer_than_twelve_prs_writes_none(self):
        self.fake_bin()
        self.merge_prompt("merge " + ", ".join(str(n) for n in range(1, 14)))
        self.assertEqual(self.merge_grants(), {})

    def test_a_bare_number_outside_a_github_repo_writes_a_grant_the_gate_refuses(self):
        self.fake_bin(remote=None)
        self.merge_prompt("merge 72")
        g = self.merge_grants()
        self.assertEqual(list(g), ["unknown#72"])
        self.assertIsNone(g["unknown#72"]["head"])

    def test_a_failed_gh_read_writes_no_head(self):
        self.fake_bin(gh_rc=1)
        self.merge_prompt("merge 72")
        self.assertIsNone(self.merge_grants()["owner~repo#72"]["head"])

    def test_a_hanging_gh_still_writes_a_grant_with_no_head(self):
        self.fake_bin()
        with open(os.path.join(self.tmp, "bin", "gh"), "w") as f:
            f.write("#!/bin/sh\nsleep 30\n")
        self.merge_prompt("merge 72")
        self.assertIsNone(self.merge_grants()["owner~repo#72"]["head"])

    def test_a_merge_grant_belongs_to_its_session(self):
        self.fake_bin()
        self.merge_prompt("merge 72", sid="sess-2")
        self.assertEqual(self.merge_grants(), {})
        self.assertEqual(list(self.merge_grants("sess-2")), ["owner~repo#72"])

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
