"""Tests for adw-orchestrate.py. Run: cd scripts && python3 -m unittest -v test_adw_orchestrate"""
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "adw-orchestrate.py")

FAKE_HERDR = r'''#!/usr/bin/env python3
import json, os, sys
a = sys.argv[1:]
with open(os.environ["FAKE_LOG"], "a") as f:
    f.write(json.dumps(a) + "\n")
if a[:2] == ["agent", "get"]:
    states = json.loads(os.environ.get("FAKE_STATES", "{}"))
    if a[2] not in states:
        print(json.dumps({"error": {"message": "agent_not_found"}})); sys.exit(1)
    state = states[a[2]]
    if isinstance(state, list):  # a sequence: one state per call, the last one repeats
        path = os.environ["FAKE_LOG"] + "." + a[2]
        n = int(open(path).read()) if os.path.exists(path) else 0
        open(path, "w").write(str(n + 1))
        state = state[min(n, len(state) - 1)]
    print(json.dumps({"result": {"agent": {"agent_status": state, "pane_id": "w1:" + a[2]}}}))
elif a[:2] == ["notification", "show"] and os.environ.get("FAKE_NOTIFY_FAIL"):
    print(json.dumps({"error": {"message": "no notifier"}})); sys.exit(1)
else:
    print(json.dumps({"result": {"type": "ok"}}))
'''

SURFACE = """Intent: rebuild the assistant
merge   auto → develop, after a clean walk

needs you  2 — answer by number; blank = defaults
  Q1 — Delete the stored chat history? default: no, hide it
  Q2 — Run the paid model test, about $4? default: no
decided  Q3 new session: starts empty — reopen by number

cut     independent: u1 · u2
  u1   design  one engine

⚠ spec criteria covered by no unit: none
⚠ the phone app needs its own work
"""

DECIDE = """Q1 | ask owner
Q2 | ask knowledge
Q3 | decided: starts empty
"""

ANSWERS = """# answers
Q1: no, hide it | owner "never delete patient text"
Q2: yes | repo docs/testing.md
verb: approve | default
"""


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        bin_dir = os.path.join(self.tmp, "bin")
        os.mkdir(bin_dir)
        fake = os.path.join(bin_dir, "herdr")
        with open(fake, "w") as f:
            f.write(FAKE_HERDR)
        os.chmod(fake, os.stat(fake).st_mode | stat.S_IEXEC)
        self.home = os.path.join(self.tmp, "home")
        self.socks = os.path.join(self.tmp, "socks")
        os.mkdir(self.home)
        os.mkdir(self.socks)
        # The script walks up its process tree to the first pid with a socket: this test process.
        self.me = self.socket(os.getpid())
        self.env = dict(os.environ, ADW_DISPATCH_HOME=self.home, ADW_SOCKS_DIR=self.socks,
                        PATH=bin_dir + os.pathsep + os.environ["PATH"],
                        FAKE_LOG=os.path.join(self.tmp, "herdr.log"))

    def socket(self, pid):
        path = os.path.join(self.socks, "%d.sock" % pid)
        open(path, "w").close()
        return "uds:" + path

    def run_cli(self, *args, states=None):
        env = dict(self.env, FAKE_STATES=json.dumps(states or {}))
        p = subprocess.run([sys.executable, SCRIPT, *args], env=env, capture_output=True, text=True)
        return p.returncode, p.stdout.strip(), p.stderr.strip()

    def row(self, name, **extra):
        row = {"ts": "2026-12-10T10:00Z", "name": name, "repo": "r", "repo_path": "/r", "status": "dispatched",
               "brief": "/b.md", "ref": "", **extra}
        with open(os.path.join(self.home, "ledger.jsonl"), "a") as f:
            f.write(json.dumps(row) + "\n")

    def last(self, name):
        with open(os.path.join(self.home, "ledger.jsonl")) as f:
            return [r for r in map(json.loads, f) if r["name"] == name][-1]

    def herdr_calls(self):
        path = self.env["FAKE_LOG"]
        if not os.path.exists(path):
            return []
        with open(path) as f:
            return [json.loads(l) for l in f]

    def ok(self, *args, **kw):
        rc, out, err = self.run_cli(*args, **kw)
        self.assertEqual(rc, 0, out + err)
        return out

    def refused(self, code, needle, *args, **kw):
        rc, out, err = self.run_cli(*args, **kw)
        self.assertEqual(rc, code, out + err)
        self.assertIn(needle, err)


class TestMode(Base):
    def test_address_is_the_first_ancestor_with_a_socket(self):
        self.assertEqual(self.ok("address"), self.me)

    def test_no_socket_is_an_error(self):
        os.remove(self.me[4:])
        self.refused(1, "no messaging address", "address")

    def test_nothing_runs_before_the_mode_is_on(self):
        self.row("kid")
        self.refused(1, "orchestrator mode is off", "adopt", "kid")

    def test_off_turns_it_off(self):
        self.ok("on")
        self.ok("off")
        self.refused(1, "orchestrator mode is off", "status")

    def test_adopt_records_and_prints_the_line_for_the_child(self):
        self.row("kid")
        self.ok("on")
        out = self.ok("adopt", "kid")
        self.assertIn("adw orchestrator: " + self.me, out)
        self.assertIn(os.path.join(self.home, "surfaces", "kid"), out)  # the child learns where to write
        self.assertIn("| ready | adopted |", out)  # its first report lets `seen` record its address
        self.assertIn("round <N>", out)  # and the report and answer formats the brief would have given
        self.assertEqual(self.last("kid")["orchestrator"], self.me)

    def test_the_adopt_line_carries_the_whole_merge_word_rule(self):
        self.row("kid")
        self.ok("on")
        out = self.ok("adopt", "kid")
        for part in ("read fresh from GitHub", "the head is the one you checked", "run the owner merge",
                     "typed in your pane"):
            self.assertIn(part, out)

    def test_adopt_refuses_a_child_of_a_live_orchestrator(self):
        other = self.socket(os.getppid())
        self.row("kid", orchestrator=other)
        self.row("free")
        self.ok("on")
        self.refused(4, "kid", "adopt", "free", "kid")
        self.assertNotIn("orchestrator", self.last("free"))

    def test_adopt_takes_a_child_of_a_dead_orchestrator(self):
        self.row("kid", orchestrator="uds:%s/999999999.sock" % self.socks)
        self.ok("on")
        self.ok("adopt", "kid")
        self.assertEqual(self.last("kid")["orchestrator"], self.me)

    def test_seen_records_the_childs_address(self):
        self.row("kid", orchestrator=self.me)
        self.ok("on")
        self.ok("seen", "kid", "uds:/tmp/cc-socks/5.sock")
        self.assertEqual(self.last("kid")["child_address"], "uds:/tmp/cc-socks/5.sock")
        self.refused(1, "address", "seen", "kid", "some-name")

    def test_status_lists_only_my_children(self):
        self.row("kid", orchestrator=self.me)
        self.row("stranger")
        self.row("broke", orchestrator=self.me, status="failed", ref="pane is blocked\nLast lines:\n  more")
        self.ok("on")
        out = self.ok("status")
        self.assertEqual(len(out.splitlines()), 2, out)  # one line per child
        self.assertIn("kid", out)
        self.assertNotIn("stranger", out)


class TestAnswer(Base):
    def setUp(self):
        super().setUp()
        self.row("kid", orchestrator=self.me, child_address="uds:/tmp/cc-socks/5.sock")
        self.ok("on")

    def write(self, name, text):
        path = os.path.join(self.tmp, name)
        with open(path, "w") as f:
            f.write(text)
        return path

    def answer(self, answers=ANSWERS, surface=SURFACE, decide=DECIDE, round_="1", name="kid"):
        return ("answer", name, "--round", round_, "--surface", self.write("surface.txt", surface),
                "--decide", self.write("decide.txt", decide), "--answers", self.write("answers.md", answers))

    def audit(self, n=1):
        return os.path.join(self.home, "answers", "kid-%d.md" % n)

    def deny(self, needle, **kw):
        self.refused(4, needle, *self.answer(**kw))
        self.assertFalse(os.path.exists(self.audit()))

    def test_unit_tagged_questions_are_read(self):
        surface = SURFACE.replace("Q1 — ", "Q1 (u4) — ").replace("Q2 — ", "Q2 (u1) - ")
        decide = DECIDE.replace("Q1 | ask owner", "Q1 (u4) | ask owner")
        self.ok(*self.answer(surface=surface, decide=decide))

    def test_a_sound_answer_writes_the_audit_file_and_prints_the_message(self):
        out = self.ok(*self.answer())
        self.assertIn("send to: uds:/tmp/cc-socks/5.sock", out)
        self.assertIn("adw orchestrator answers: %s round 1" % self.audit(), out)
        with open(self.audit()) as f:
            text = f.read()
        self.assertIn('Q1: no, hide it | owner "never delete patient text"', text)
        self.assertIn(self.me, text)

    def test_an_owner_question_needs_the_owners_words(self):
        self.deny("Q1", answers=ANSWERS.replace('owner "never delete patient text"', "default").replace("no, hide it", "default"))

    def test_an_unclassed_question_is_the_owners(self):
        self.deny("Q2", decide=DECIDE.replace("Q2 | ask knowledge", "Q2 | ask"))
        self.deny("Q2", decide=DECIDE.replace("Q2 | ask knowledge\n", ""))

    def test_every_open_question_needs_an_answer(self):
        self.deny("Q2", answers=ANSWERS.replace("Q2: yes | repo docs/testing.md\n", ""))

    def test_a_question_the_surface_counts_but_does_not_show_refuses(self):
        self.deny("needs you", surface=SURFACE.replace("needs you  2", "needs you  3"))

    def test_a_surface_with_no_needs_you_line_refuses(self):
        self.deny("needs you", surface="cut u1\n")

    def test_a_line_that_is_not_understood_refuses(self):
        for bad in ("Q2: yes\n", "approve\n", 'Q2: yes | because I think so\n', "verb: decide | default\n",
                    "verb: merge it now | owner \"x\"\n"):
            self.deny("", answers=ANSWERS + bad)

    def test_default_as_a_source_means_the_default_was_taken(self):
        self.deny("Q2", answers=ANSWERS.replace("repo docs/testing.md", "default"))

    def test_approve_over_an_owner_risk_needs_the_owners_words(self):
        for line in ("⚠ owner: chat writes money records", "base    release/x", "extends  old · u1 merged",
                     "⚠ no trustworthy gate sees u1"):
            self.deny(line[:12], surface=SURFACE + line + "\n")
        self.deny("spec criteria", surface=SURFACE.replace("covered by no unit: none", "covered by no unit: AC 3"))

    def test_the_tier_line_is_no_owner_risk(self):
        self.ok(*self.answer(surface=SURFACE + "⚠ orchestrator on opus — x\n"))

    def test_approve_over_an_owner_risk_passes_with_the_owners_words(self):
        self.ok(*self.answer(surface=SURFACE + "⚠ owner: chat writes money records\n",
                             answers=ANSWERS.replace("verb: approve | default", 'verb: approve | owner "yes, go"')))

    def test_specs_only_is_allowed_over_an_owner_risk(self):
        self.ok(*self.answer(surface=SURFACE + "⚠ owner: chat writes money records\n",
                             answers=ANSWERS.replace("verb: approve", "verb: specs only")))

    def test_merge_auto_and_sign_off_are_the_owners(self):
        self.deny("merge auto", answers=ANSWERS + "verb: merge auto | default\n")
        self.deny("ok", answers="verb: ok | default\n")

    def test_the_owners_sign_off_needs_no_surface(self):
        self.ok("answer", "kid", "--round", "1", "--answers", self.write("a.md", 'verb: ok | owner "ok"\n'))

    def test_a_round_is_used_once_and_only_goes_up(self):
        self.ok(*self.answer(round_="2"))
        self.refused(4, "round", *self.answer(round_="2"))
        self.refused(4, "round", *self.answer(round_="1"))

    def test_another_orchestrators_child_is_refused(self):
        self.row("theirs", orchestrator="uds:/tmp/cc-socks/1.sock", child_address="uds:/tmp/cc-socks/2.sock")
        self.refused(4, "not your child", *self.answer(name="theirs"))

    def test_a_child_with_no_address_yet_is_an_error(self):
        self.row("new", orchestrator=self.me)
        self.refused(1, "seen", *self.answer(name="new"))


class TestMergeWord(Base):
    """The owner's `merge` for a PR into the default base travels through the orchestrator; never the production branch."""

    WORD = 'verb: merge 12 | owner "merge"\n'

    def setUp(self):
        super().setUp()
        self.row("kid", orchestrator=self.me, child_address="uds:/tmp/cc-socks/5.sock")
        self.ok("on")
        self.profile = os.path.join(self.tmp, "profile.md")
        self.set_profile("| **production branch** | `main` |\n| **default base** | `develop` |\n")

    def write(self, name, text):
        path = os.path.join(self.tmp, name)
        with open(path, "w") as f:
            f.write(text)
        return path

    def audit(self, n=1):
        return os.path.join(self.home, "answers", "kid-%d.md" % n)

    def set_profile(self, rows):
        with open(self.profile, "w") as f:
            f.write("## §3 Merge\n\n| Role | Value |\n|---|---|\n" + rows)

    def word(self, text=WORD, base="develop", profile=True, round_="1"):
        args = ["answer", "kid", "--round", round_, "--answers", self.write("word.md", text)]
        if base:
            args += ["--base", base]
        if profile:
            args += ["--profile", self.profile]
        return args

    def test_the_owners_merge_word_needs_no_surface_and_is_audited_with_its_base(self):
        out = self.ok(*self.word())
        self.assertIn("send to: uds:/tmp/cc-socks/5.sock", out)
        with open(self.audit()) as f:
            text = f.read()
        self.assertIn(self.WORD.strip(), text)
        self.assertIn("base develop", text)

    def test_it_is_refused_without_the_owners_words(self):
        self.refused(4, "owner's words", *self.word('verb: merge 12 | default\n'))
        self.refused(4, "owner's words", *self.word('verb: merge 12 | repo docs/x.md\n'))
        self.assertFalse(os.path.exists(self.audit()))

    def test_the_production_branch_is_never_forwarded(self):
        self.refused(4, "production branch", *self.word(base="main"))
        self.assertFalse(os.path.exists(self.audit()))

    def test_a_base_that_is_not_the_default_base_is_refused(self):
        self.refused(4, "default base", *self.word(base="feat/x"))

    def test_a_profile_that_cannot_clear_the_base_refuses(self):
        self.set_profile("| **default base** | `develop` |\n")
        self.refused(4, "production branch", *self.word())
        self.set_profile("| **production branch** | `main` |\n")
        self.refused(4, "default base", *self.word())
        self.refused(4, "cannot read", *self.word(), "--profile", os.path.join(self.tmp, "nothing-here"))

    def test_the_base_and_the_profile_are_needed(self):
        self.refused(2, "--base", *self.word(base=None))
        self.refused(2, "--profile", *self.word(profile=False))

    def test_a_merge_word_stands_alone(self):
        for bad in (self.WORD + 'verb: approve | default\n', self.WORD + 'verb: merge 13 | owner "merge"\n',
                    self.WORD + "Q1: default | default\n"):
            self.refused(4, "stands alone", *self.word(bad))
        self.ok(*self.word(self.WORD + 'verb: note "after the nightly" | owner "after the nightly"\n'))

    def test_a_merge_word_is_not_a_verb_without_a_number(self):
        self.refused(4, "not a verb", *self.word('verb: merge | owner "merge"\n'))
        self.refused(4, "not a verb", *self.word('verb: merge now | owner "merge"\n'))

    def test_a_merge_word_quotes_the_owners_merge(self):
        self.refused(4, "quote", *self.word('verb: merge 12 | owner "ok"\n'))
        self.ok(*self.word('verb: merge 12 | owner "Merge it"\n'))

    def test_a_merge_word_takes_the_number_alone(self):
        self.refused(4, "not a verb", *self.word('verb: merge #12 | owner "merge #12"\n'))


class TestPanes(Base):
    def setUp(self):
        super().setUp()
        self.ok("on")

    def closes(self):
        return [c for c in self.herdr_calls() if c[:2] == ["pane", "close"]]

    def test_close_closes_a_finished_child(self):
        self.row("kid", orchestrator=self.me, status="done", ref="https://x/pull/1")
        self.ok("close", "kid", states={"kid": "idle"})
        self.assertEqual(self.closes(), [["pane", "close", "w1:kid"]])

    def test_close_keeps_every_other_pane(self):
        self.row("busy", orchestrator=self.me, status="done", ref="r")
        self.row("asking", orchestrator=self.me, status="done", ref="r")
        self.row("noref", orchestrator=self.me, status="done")
        self.row("stuck", orchestrator=self.me, status="blocked", ref="r")
        self.row("theirs", orchestrator="uds:/tmp/cc-socks/1.sock", status="done", ref="r")
        states = {"busy": "working", "asking": "blocked", "noref": "idle", "stuck": "idle", "theirs": "idle"}
        for name in states:
            rc, out, err = self.run_cli("close", name, "--wait", "0", states=states)
            self.assertEqual(rc, 4, name + out + err)
        self.assertEqual(self.closes(), [])

    def test_close_waits_for_a_child_that_is_still_ending_its_turn(self):
        self.row("kid", orchestrator=self.me, status="done", ref="r")
        self.ok("close", "kid", "--interval", "0", states={"kid": ["working", "working", "idle"]})
        self.assertEqual(self.closes(), [["pane", "close", "w1:kid"]])

    def test_signal_says_when_the_notification_failed(self):
        self.row("kid", orchestrator=self.me)
        self.env["FAKE_NOTIFY_FAIL"] = "1"
        self.assertIn("notification failed", self.ok("signal", "kid", "--text", "kid Q1", states={"kid": "idle"}))

    def surface(self, text, name="kid"):
        folder = os.path.join(self.home, "surfaces", name)
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "surface.txt"), "w", encoding="utf-8") as f:
            f.write(text)

    def title(self, text, name="kid"):
        self.ok("signal", name, "--text", text, states={name: "idle"})
        meta = [c for c in self.herdr_calls() if c[:2] == ["pane", "report-metadata"]][-1]
        return meta[meta.index("--title") + 1]

    def test_signal_titles_the_pane_with_the_question(self):
        self.row("kid", orchestrator=self.me)
        self.surface("needs you  2\n  Q1 — Delete the log table? default: no\n  Q2 — Short or long? default: short\n")
        self.assertEqual(self.title("kid Q1"), "Q1 Delete the log table?")
        self.assertEqual(self.title("kid Q2"), "Q2 Short or long?")

    def test_a_unit_tagged_question_is_titled_with_the_question(self):
        self.row("kid", orchestrator=self.me)
        self.surface("needs you  2\n  Q1 (u4) \u2014 Delete the log table? default: no\n  Q2 (u1) - Short or long? default: short\n")
        self.assertEqual(self.title("kid Q1"), "Q1 Delete the log table?")
        self.assertEqual(self.title("kid Q2"), "Q2 Short or long?")

    def test_a_risk_row_with_column_padding_is_titled_with_one_space(self):
        self.row("kid", orchestrator=self.me)
        self.surface("needs you  none\nbase    develop \u2014 hotfix\n")
        self.assertEqual(self.title("kid approve"), "approve base develop \u2014 hotf\u2026")

    def test_signal_titles_an_item_9_pane_with_the_risk(self):
        self.row("kid", orchestrator=self.me)
        self.surface("needs you  none\n⚠ owner: chat writes money records\n")
        self.assertEqual(self.title("kid approve"), "approve chat writes money r…")

    def test_a_long_question_is_cut_and_a_title_has_only_printable_characters(self):
        self.row("kid", orchestrator=self.me)
        self.surface("needs you  1\n  Q1 — \x1b]0;boom\x07Delete everything in the stored chat history table? default: no\n")
        title = self.title("kid Q1")
        self.assertEqual(title, "Q1 ]0;boomDelete everything…")
        self.assertLessEqual(len(title), 28)
        self.assertTrue(title.isprintable())

    def test_a_pane_that_waits_for_a_merge_is_titled_with_the_pull_request(self):
        self.row("kid", orchestrator=self.me)
        self.assertEqual(self.title("kid merge 1638"), "merge PR 1638")

    def test_a_pane_with_no_readable_question_is_titled_with_the_child(self):
        self.row("kid", orchestrator=self.me)
        self.assertEqual(self.title("kid Q1"), "waits: kid")  # no surface file
        self.surface("needs you  1\n  Q2 — Another question?\n")
        self.assertEqual(self.title("kid Q1"), "waits: kid")  # no such question
        self.assertEqual(self.title("kid q one"), "waits: kid")  # text not in the form

    def test_signal_labels_the_pane_and_notifies(self):
        self.row("kid", orchestrator=self.me)
        self.ok("signal", "kid", "--text", "kid Q1 needs you", states={"kid": "idle"})
        calls = self.herdr_calls()
        self.assertTrue(any(c[:3] == ["pane", "report-metadata", "w1:kid"] and "waits: kid" in c for c in calls), calls)
        self.assertTrue(any(c[:2] == ["notification", "show"] and "kid Q1 needs you" in c for c in calls), calls)
        self.ok("signal", "kid", "--clear", states={"kid": "idle"})
        self.assertIn("--clear-title", self.herdr_calls()[-1])

    def test_watch_reports_a_blocked_child_once(self):
        self.row("kid", orchestrator=self.me)
        self.row("other", orchestrator=self.me)
        states = {"kid": "blocked", "other": "working"}
        self.assertEqual(self.ok("watch", "--timeout", "0", states=states), "blocked kid")
        self.assertEqual(self.ok("watch", "--timeout", "0", "--ignore", "kid", states=states), "quiet")

    def test_an_ignored_child_is_reported_again_after_it_left_the_dialog(self):
        self.row("kid", orchestrator=self.me)
        out = self.ok("watch", "--timeout", "30", "--interval", "0", "--ignore", "kid",
                      states={"kid": ["blocked", "working", "blocked"]})
        self.assertEqual(out, "blocked kid")

    def test_watch_ends_at_once_when_no_child_is_left(self):
        self.row("kid", orchestrator=self.me, status="done", ref="r")
        self.assertEqual(self.ok("watch", "--timeout", "600", states={}), "quiet")

    def test_watch_reports_a_lost_child(self):
        self.row("kid", orchestrator=self.me)
        self.assertEqual(self.ok("watch", "--timeout", "0", states={}), "lost kid")


if __name__ == "__main__":
    unittest.main()
