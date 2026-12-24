"""Tests for adw-orchestrate.py. Run: cd scripts && python3 -m unittest -v test_adw_orchestrate"""
import datetime
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from importlib import util as _u

for _name in ("HERDR_ENV", "HERDR_PANE_ID"):  # a test run from inside herdr never opens a real board pane
    os.environ.pop(_name, None)
HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "adw-orchestrate.py")

_spec = _u.spec_from_file_location("adw_orchestrate", SCRIPT)
orch = _u.module_from_spec(_spec)
_spec.loader.exec_module(orch)

FAKE_HERDR = r'''#!/usr/bin/env python3
import json, os, sys
a = sys.argv[1:]
with open(os.environ["FAKE_LOG"], "a") as f:
    f.write(json.dumps(a) + "\n")
with open(os.environ["FAKE_LOG"] + ".times", "a") as f:
    f.write(json.dumps([__import__("time").time(), a]) + "\n")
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
    if state is None:  # a failed call in a sequence
        print(json.dumps({"error": {"message": "socket busy"}})); sys.exit(1)
    agent = {"agent_status": state, "pane_id": "w1:" + a[2]}
    if os.environ.get("FAKE_SESSION"):
        agent["agent_session"] = {"agent": "claude", "kind": "id", "value": os.environ["FAKE_SESSION"]}
    print(json.dumps({"result": {"agent": agent}}))
elif a[:2] == ["pane", "close"] and os.environ.get("FAKE_CLOSE_FAIL"):
    print(json.dumps({"error": {"message": "pane busy"}})); sys.exit(1)
elif a[:2] == ["notification", "show"] and os.environ.get("FAKE_NOTIFY_FAIL"):
    print(json.dumps({"error": {"message": "no notifier"}})); sys.exit(1)
elif a[:2] == ["pane", "get"]:
    print(json.dumps({"result": {"pane": {"workspace_id": "w1"}}}))
elif a[:2] == ["tab", "list"]:
    print(json.dumps({"result": {"tabs": []}}))
elif a[:2] == ["tab", "create"]:
    print(json.dumps({"result": {"root_pane": {"pane_id": "w1:new"}}}))
elif a[:2] == ["pane", "read"]:
    print("$ ")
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
Q2 | decided: yes, run it
Q3 | decided: starts empty
"""

ANSWERS = """# answers
Q1: no, hide it | owner "no, never delete patient text"
Q2: yes | decided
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
                        FAKE_LOG=os.path.join(self.tmp, "herdr.log"), CLAUDE_CODE_SESSION_ID="sess-1",
                        FAKE_SESSION="sid-kid")

    def grant(self, sid="sess-1"):
        """What hooks/adw-orchestrate-mode.py writes when the owner types /adw:orchestrate."""
        folder = os.path.join(self.home, "orchestrate-grants")
        os.makedirs(folder, exist_ok=True)
        open(os.path.join(folder, sid), "w").close()

    def turn_on(self):
        self.grant()
        return self.ok("on")

    def signal(self, *keys, name="kid", epoch=None, session="sess-1"):
        """What `signal` records when it shows the owner an escalation (one row per key)."""
        with open(os.path.join(self.home, "signals.jsonl"), "a") as f:
            for key in keys:
                f.write(json.dumps({"ts": "x", "epoch": time.time() if epoch is None else epoch,
                                    "orchestrator": self.me, "session": session, "name": name,
                                    "key": key}) + "\n")

    @staticmethod
    def now():
        return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")

    def write(self, name, text, bind=True):
        """With bind, the older tests' answers pass the quote binding: every owner quote that names no time
        gets this minute, and everything it could answer was just shown to the owner."""
        if bind and name.endswith(".md"):
            text = re.sub(r'(owner\s+(?:"[^"]+"|“[^”]+”))(?=\s*$)', r"\1 @" + self.now(), text, flags=re.M)
            self.signal(*["Q%d" % n for n in range(1, 40)], "approve", "signoff",
                        *["merge %d" % n for n in range(1, 40)])
        path = os.path.join(self.tmp, name)
        with open(path, "w") as f:
            f.write(text)
        return path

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
        self.turn_on()
        self.ok("off")
        self.refused(1, "orchestrator mode is off", "status")

    def test_adopt_records_and_prints_the_line_for_the_child(self):
        self.row("kid")
        self.turn_on()
        out = self.ok("adopt", "kid")
        self.assertIn("adw orchestrator: " + self.me, out)
        self.assertIn(os.path.join(self.home, "surfaces", "kid"), out)  # the child learns where to write
        self.assertIn("| ready | adopted |", out)  # its first report lets `seen` record its address
        self.assertIn("round <N>", out)  # and the report and answer formats the brief would have given
        self.assertEqual(self.last("kid")["orchestrator"], self.me)

    def test_the_adopt_line_says_which_prs_finish_names(self):
        self.row("kid")
        self.turn_on()
        self.assertIn("names no PR", self.ok("adopt", "kid"))

    def test_the_adopt_line_carries_the_whole_merge_word_rule(self):
        self.row("kid")
        self.turn_on()
        out = self.ok("adopt", "kid")
        for part in ("read fresh from GitHub", "the head is the one you checked", "run the owner merge",
                     "typed in your pane"):
            self.assertIn(part, out)

    def mode_row(self, address, state="on", session="sess-other"):
        with open(os.path.join(self.home, "orchestrators.jsonl"), "a") as f:
            f.write(json.dumps({"ts": "t", "address": address, "session": session, "state": state}) + "\n")

    def test_on_without_the_owners_typed_line_is_refused(self):
        """A model that calls the skill itself submits no prompt, so the hook wrote no grant (B5)."""
        self.refused(4, "only a line the owner types", "on")
        self.refused(1, "orchestrator mode is off", "status")

    def test_a_grant_is_spent_once(self):
        self.turn_on()
        self.ok("off")
        self.refused(4, "only a line the owner types", "on")

    def test_on_while_on_needs_no_new_grant(self):
        self.turn_on()
        self.assertIn("orchestrator on", self.ok("on"))

    def test_a_grant_typed_while_on_is_spent_and_cannot_turn_it_on_later(self):
        self.turn_on()
        self.grant()  # the owner typed /adw:orchestrate adopt … while the mode was on
        self.ok("on")
        self.ok("off")
        self.refused(4, "only a line the owner types", "on")

    def test_a_stale_grant_is_refused(self):
        self.grant()
        path = os.path.join(self.home, "orchestrate-grants", "sess-1")
        old = time.time() - 31 * 60
        os.utime(path, (old, old))
        self.refused(4, "only a line the owner types", "on")
        self.assertFalse(os.path.exists(path))  # spent, also when refused

    def test_another_sessions_grant_does_not_turn_this_one_on(self):
        self.grant("sess-other")
        self.refused(4, "only a line the owner types", "on")

    def test_no_session_id_is_an_error(self):
        self.env.pop("CLAUDE_CODE_SESSION_ID")
        self.grant()
        self.refused(1, "no session id", "on")

    def test_a_reused_pid_does_not_inherit_the_mode(self):
        self.mode_row(self.me, session="sess-old")  # an earlier session with this pid never turned off
        self.refused(1, "orchestrator mode is off", "status")

    def test_a_row_from_before_session_ids_counts_as_off(self):
        self.mode_row(self.me, session=None)
        self.refused(1, "orchestrator mode is off", "status")

    def test_ended_turns_off_the_mode_of_that_session_only(self):
        other = self.socket(os.getppid())
        self.mode_row(other, session="sess-other")
        self.turn_on()
        self.assertIn(self.me, self.ok("ended", "--session", "sess-1"))
        self.refused(1, "orchestrator mode is off", "status")
        with open(os.path.join(self.home, "orchestrators.jsonl")) as f:
            rows = [json.loads(l) for l in f]
        self.assertEqual([r["state"] for r in rows if r["address"] == other], ["on"])

    def test_adopt_takes_a_child_of_an_orchestrator_whose_session_ended(self):
        other = self.socket(os.getppid())  # the pid lives (reused), but its session ended
        self.mode_row(other, session="sess-other")
        self.mode_row(other, state="off", session="sess-other")
        self.row("kid", orchestrator=other)
        self.turn_on()
        self.ok("adopt", "kid")
        self.assertEqual(self.last("kid")["orchestrator"], self.me)

    def test_adopt_refuses_a_child_of_a_live_orchestrator(self):
        other = self.socket(os.getppid())
        self.mode_row(other)
        self.row("kid", orchestrator=other)
        self.row("free")
        self.turn_on()
        self.refused(4, "kid", "adopt", "free", "kid")
        self.assertNotIn("orchestrator", self.last("free"))

    def test_adopt_takes_a_child_of_a_dead_orchestrator(self):
        self.row("kid", orchestrator="uds:%s/999999999.sock" % self.socks)
        self.turn_on()
        self.ok("adopt", "kid")
        self.assertEqual(self.last("kid")["orchestrator"], self.me)

    def test_seen_records_the_childs_address(self):
        self.row("kid", orchestrator=self.me)
        self.turn_on()
        self.ok("seen", "kid", "uds:/tmp/cc-socks/5.sock")
        self.assertEqual(self.last("kid")["child_address"], "uds:/tmp/cc-socks/5.sock")
        self.refused(1, "address", "seen", "kid", "some-name")

    def test_seen_twice_writes_one_row(self):
        self.row("kid", orchestrator=self.me, child_address="uds:/tmp/cc-socks/5.sock")  # `launch` recorded it
        self.turn_on()
        count = lambda: sum(1 for l in open(os.path.join(self.home, "ledger.jsonl")) if json.loads(l)["name"] == "kid")
        before = count()
        self.assertIn("(already recorded)", self.ok("seen", "kid", "uds:/tmp/cc-socks/5.sock"))
        self.assertIn("(already recorded)", self.ok("seen", "kid", "uds:/tmp/cc-socks/5.sock"))
        self.assertEqual(count(), before)

    def test_seen_refuses_another_address(self):
        self.row("kid", orchestrator=self.me, child_address="uds:/tmp/cc-socks/5.sock")
        self.turn_on()
        self.refused(4, "recorded", "seen", "kid", "uds:/tmp/cc-socks/6.sock")
        self.assertEqual(self.last("kid")["child_address"], "uds:/tmp/cc-socks/5.sock")

    def test_status_lists_only_my_children(self):
        self.row("kid", orchestrator=self.me)
        self.row("stranger")
        self.row("broke", orchestrator=self.me, status="failed", ref="pane is blocked\nLast lines:\n  more")
        self.turn_on()
        out = self.ok("status")
        self.assertEqual(len(out.splitlines()), 2, out)  # one line per child
        self.assertIn("kid", out)
        self.assertNotIn("stranger", out)


class TestAnswer(Base):
    def setUp(self):
        super().setUp()
        self.row("kid", orchestrator=self.me, child_address="uds:/tmp/cc-socks/5.sock")
        self.turn_on()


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
        self.assertIn('Q1: no, hide it | owner "no, never delete patient text"', text)
        self.assertIn(self.me, text)

    def test_an_owner_question_needs_the_owners_words(self):
        self.deny("Q1", answers=ANSWERS.replace('owner "no, never delete patient text"', "decided"))

    def test_an_unclassed_question_is_the_owners(self):
        self.deny("Q2", decide=DECIDE.replace("Q2 | decided: yes, run it", "Q2 | ask"))
        self.deny("Q2", decide=DECIDE.replace("Q2 | decided: yes, run it\n", ""))

    def test_every_open_question_needs_an_answer(self):
        self.deny("Q2", answers=ANSWERS.replace("Q2: yes | decided\n", ""))

    def test_a_question_the_surface_counts_but_does_not_show_refuses(self):
        self.deny("needs you", surface=SURFACE.replace("needs you  2", "needs you  3"))

    def test_a_surface_with_no_needs_you_line_refuses(self):
        self.deny("needs you", surface="cut u1\n")

    def test_a_line_that_is_not_understood_refuses(self):
        for bad in ("Q2: yes\n", "approve\n", 'Q2: yes | because I think so\n', "verb: decide | default\n",
                    "verb: merge it now | owner \"x\"\n"):
            self.deny("", answers=ANSWERS + bad)

    def test_default_and_repo_answer_no_question(self):
        self.deny("answers no question", answers=ANSWERS.replace("Q2: yes | decided", "Q2: yes | default"))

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


FAKE_GH = r'''#!/usr/bin/env python3
import json, os, sys
a = sys.argv[1:]
with open(os.environ["FAKE_GH_LOG"], "a") as f:
    f.write(json.dumps(a) + "\n")
if os.environ.get("FAKE_GH_FAIL"):
    print("HTTP 502", file=sys.stderr); sys.exit(1)
if a[:2] == ["pr", "view"] and "state" in a:
    print(json.dumps({"state": os.environ.get("FAKE_GH_STATE", "OPEN")}))
elif a[:2] == ["pr", "view"]:
    print(json.dumps({"baseRefName": os.environ["FAKE_GH_BASE"]}))
elif a[:2] == ["repo", "view"]:
    print(json.dumps({"defaultBranchRef": {"name": os.environ.get("FAKE_GH_DEFAULT", "")}}))
else:
    sys.exit(1)
'''


ROUND6 = "Build done: two PRs wait\nneeds you  2\n  Q29 (u21, PR #41) \u2014 Close the old PR? default: close it\n" \
         "  Q30 (u22, PR #42) - Close the second PR? default: close it\n"
ROUND6_DECIDE = "Q29 | decided: close it, the new PR replaces it\nQ30 (u22) | decided: close it\n"
THREE = "needs you  3\n  Q1 \u2014 a? default: x\n  Q2 \u2014 b? default: x\n  Q3 \u2014 c? default: x\n"
MIXED = "Q1 | decided: close it\nQ2 | ask owner\nQ3 | ask knowledge\n"
REST = 'Q2: x | owner "yes"\nQ3: y | owner "yes"\nverb: approve | default\n'


class TestDecideReader(Base):
    """F1: one reader, adw-gate's `decided()`. A `decided` row is the orchestrator's (source `decided`);
    `ask`, `ask owner` and `ask knowledge` are the owner's; `repo` and `default` answer no question."""

    def setUp(self):
        super().setUp()
        self.row("kid", orchestrator=self.me, child_address="uds:/tmp/cc-socks/5.sock")
        self.turn_on()

    answer, deny, audit = TestAnswer.answer, TestAnswer.deny, TestAnswer.audit

    def test_decided_question_answered_by_decided_source(self):
        self.ok(*self.answer("Q1: close | decided\n" + REST, THREE, MIXED))

    def test_ask_knowledge_needs_the_owner(self):
        self.deny("Q3", answers="Q1: close | decided\n" + REST.replace('Q3: y | owner "yes"', 'Q3: y | delegated "decide"'),
                  surface=THREE, decide=MIXED)

    def test_decided_source_refused_for_ask_owner(self):
        self.deny("Q2 is not decided by the decide reply",
                  answers="Q1: close | decided\n" + REST.replace('Q2: x | owner "yes"', "Q2: x | decided"),
                  surface=THREE, decide=MIXED)

    def test_decided_source_refused_for_an_omitted_id(self):
        self.deny("Q3 is not decided by the decide reply",
                  answers="Q1: close | decided\n" + REST.replace('Q3: y | owner "yes"', "Q3: y | decided"),
                  surface=THREE, decide="Q1 | decided: close it\nQ2 | ask owner\n")

    def test_decided_source_refused_for_an_id_the_surface_does_not_show(self):
        self.deny("Q9: the surface shows no such question",
                  answers="Q1: close | decided\nQ9: x | decided\n" + REST, surface=THREE,
                  decide=MIXED + "Q9 | decided: x\n")

    def test_a_decided_question_takes_no_delegation(self):
        self.deny("Q1", answers='Q1: close | delegated "decide"\n' + REST, surface=THREE, decide=MIXED)

    def test_repo_and_default_answer_no_question(self):
        for src in ("repo docs/x.md", "default"):
            self.deny("answers no question", answers=f"Q1: default | {src}\n" + REST, surface=THREE, decide=MIXED)

    def test_decided_is_no_verb_source(self):
        self.deny("decided answers only a question",
                  answers="Q1: close | decided\n" + REST.replace("approve | default", "approve | decided"),
                  surface=THREE, decide=MIXED)

    def test_an_empty_decide_reply_is_named_first(self):
        self.deny("decide.txt is empty", answers="Q1: close | decided\n" + REST, surface=THREE, decide="")

    def test_mixed_reply_kinds(self):
        lines = orch.gate.surface_lines("needs you  4\n  Q1 \u2014 a\n  Q2 \u2014 b\n  Q3 \u2014 c\n  Q4 \u2014 d\n")
        self.assertEqual(orch.open_questions(lines, MIXED), {"Q1": "decided", "Q2": "owner", "Q3": "owner", "Q4": "ask"})

    def test_round6_files_pass(self):
        self.ok(*self.answer("Q29: close | decided\nQ30: close | decided\nverb: approve | default\n", ROUND6, ROUND6_DECIDE))


class TestQuoteBinding(Base):
    """An owner quote answers only an escalation the owner was shown (B3); a delegation never answers an
    `ask owner` question, an owner risk or an owner verb (B4)."""

    def setUp(self):
        super().setUp()
        self.row("kid", orchestrator=self.me, child_address="uds:/tmp/cc-socks/5.sock")
        self.turn_on()

    def answer(self, answers, decide=DECIDE, surface=SURFACE, round_="1"):
        return ("answer", "kid", "--round", round_, "--surface", self.write("surface.txt", surface, bind=False),
                "--decide", self.write("decide.txt", decide, bind=False),
                "--answers", self.write("answers.md", answers, bind=False))

    def lines(self, q1, q2="Q2: yes | decided", verb="verb: approve | default"):
        return "\n".join([q1, q2, verb]) + "\n"

    def test_a_shown_question_with_a_later_quote_passes(self):
        self.signal("Q1")
        self.ok(*self.answer(self.lines('Q1: no | owner "no, hide it" @' + self.now())))

    def test_an_owner_quote_needs_a_time(self):
        self.signal("Q1")
        self.refused(4, "@YYYY-MM-DDTHH:MMZ", *self.answer(self.lines('Q1: no | owner "no, hide it"')))

    def test_a_question_never_shown_refuses_the_quote(self):
        self.signal("Q2")  # the owner saw Q2, and the quote is used for Q1
        self.refused(4, "Q1 quotes the owner, but it was never escalated",
                     *self.answer(self.lines('Q1: no | owner "approve" @' + self.now())))

    def test_a_quote_older_than_the_escalation_refuses(self):
        self.signal("Q1")
        self.refused(4, "older than the escalation",
                     *self.answer(self.lines('Q1: no | owner "no" @2020-01-01T00:00Z')))

    def test_a_quote_in_the_future_refuses(self):
        self.signal("Q1")
        self.refused(4, "in the future", *self.answer(self.lines('Q1: no | owner "no" @2999-01-01T00:00Z')))

    def test_an_escalation_from_an_earlier_round_does_not_count(self):
        self.signal("Q1")
        self.ok(*self.answer(self.lines('Q1: no | owner "no" @' + self.now())))
        time.sleep(0.05)  # the audit file of round 1 is newer than the Q1 signal
        self.refused(4, "never escalated", *self.answer(self.lines('Q1: no | owner "no" @' + self.now()), round_="2"))

    def test_another_sessions_escalation_does_not_count(self):
        self.signal("Q1", session="sess-other")
        self.refused(4, "never escalated", *self.answer(self.lines('Q1: no | owner "no" @' + self.now())))

    def test_a_delegation_does_not_answer_an_ask_owner_question(self):
        self.refused(4, "a delegation does not answer it",
                     *self.answer(self.lines('Q1: no | delegated "critically decide"')))

    def test_a_delegation_does_not_answer_a_bare_ask(self):
        self.signal("Q1")
        q1 = 'Q1: no | owner "no" @' + self.now()
        self.refused(4, "a delegation does not answer it",
                     *self.answer(self.lines(q1, q2='Q2: no | delegated "decide for me"'), decide="Q1 | ask owner\nQ2 | ask\n"))

    def test_a_delegation_answers_an_unclassed_question(self):
        self.signal("Q1")
        q1 = 'Q1: no | owner "no" @' + self.now()
        decide = "Q1 | ask owner\n"  # Q2 is not listed: the owner's, or the owner's delegation
        self.ok(*self.answer(self.lines(q1, q2='Q2: no | delegated "decide what you can"'), decide=decide))

    def test_an_unclassed_question_still_needs_a_source_from_the_owner(self):
        self.signal("Q1")
        q1 = 'Q1: no | owner "no" @' + self.now()
        self.refused(4, "Q2 is not decided", *self.answer(self.lines(q1, q2="Q2: default | decided"), decide="Q1 | ask owner\n"))

    def test_a_delegation_does_not_approve_past_an_owner_risk(self):
        self.signal("Q1")
        q1 = 'Q1: no | owner "no" @' + self.now()
        surface = SURFACE + "⚠ owner: rows already saved wrong stay wrong\n"
        self.refused(4, "approve needs the owner's words",
                     *self.answer(self.lines(q1, verb='verb: approve | delegated "decide for me"'), surface=surface))

    def test_an_owner_approve_past_a_risk_needs_the_approve_escalation(self):
        self.signal("Q1")
        q1 = 'Q1: no | owner "no" @' + self.now()
        surface = SURFACE + "⚠ owner: rows already saved wrong stay wrong\n"
        verb = 'verb: approve | owner "approve" @' + self.now()
        self.refused(4, "approve quotes the owner, but it was never escalated",
                     *self.answer(self.lines(q1, verb=verb), surface=surface))
        self.signal("approve")
        self.ok(*self.answer(self.lines(q1, verb=verb), surface=surface))

    def test_an_e2e_level_is_the_owners_words_on_the_approval_surface(self):
        self.signal("Q1")
        q1 = 'Q1: no | owner "no" @' + self.now()
        self.refused(4, "needs the owner's words", *self.answer(self.lines(q1, verb="verb: e2e hunt | default")))
        self.refused(4, "needs the owner's words",
                     *self.answer(self.lines(q1, verb='verb: e2e walk | delegated "decide for me"')))
        verb = 'verb: e2e hunt | owner "e2e hunt" @' + self.now()
        self.refused(4, "approve quotes the owner, but it was never escalated", *self.answer(self.lines(q1, verb=verb)))
        self.signal("approve")
        self.ok(*self.answer(self.lines(q1, verb=verb)))

    def test_an_e2e_level_quotes_the_level_the_owner_named(self):
        self.signal("Q1", "approve")
        q1 = 'Q1: no | owner "no" @' + self.now()
        self.refused(4, "must quote the owner's word walk",
                     *self.answer(self.lines(q1, verb='verb: e2e walk | owner "approve" @' + self.now())))
        self.ok(*self.answer(self.lines(q1, verb='verb: e2e walk | owner "ok, walk it" @' + self.now())))

    def test_e2e_hunt_and_walk_do_not_travel_together(self):
        self.signal("Q1", "approve")
        q1 = 'Q1: no | owner "no" @' + self.now()
        both = (self.lines(q1, verb='verb: e2e hunt | owner "hunt" @' + self.now())
                + 'verb: e2e walk | owner "walk" @' + self.now() + "\n")
        self.refused(4, "e2e hunt and e2e walk together", *self.answer(both))

    def test_a_delegation_is_no_owner_verb(self):
        self.refused(4, "needs the owner's words",
                     "answer", "kid", "--round", "1", "--answers",
                     self.write("answers.md", 'verb: ok | delegated "decide for me"\n', bind=False))

    def test_signal_records_what_the_owner_was_shown(self):
        self.ok("signal", "kid", "--text", "kid Q1")
        self.ok("signal", "kid", "--text", "kid merge 12")
        rc, _, err = self.run_cli("signal", "kid", "--text", "kid free text")  # shown, but it names no key
        self.assertEqual(rc, 0, err)
        self.assertIn("recorded no key", err)
        with open(os.path.join(self.home, "signals.jsonl")) as f:
            rows = [json.loads(l) for l in f]
        self.assertEqual([r["key"] for r in rows], ["Q1", "merge 12"])
        self.assertEqual({r["session"] for r in rows}, {"sess-1"})


class TestMergeWord(Base):
    """The owner's `merge` for a PR into the default base or a feature branch travels through the
    orchestrator; never the production branch, nor a base that reads like a release or deploy branch."""

    WORD = 'verb: merge 12 | owner "merge"\n'

    def setUp(self):
        super().setUp()
        self.repo = os.path.join(self.tmp, "repo")
        os.mkdir(self.repo)
        subprocess.run(["git", "init", "-q", self.repo], check=True)
        subprocess.run(["git", "-C", self.repo, "remote", "add", "origin", "git@github.com:Org/App.git"], check=True)
        self.row("kid", orchestrator=self.me, child_address="uds:/tmp/cc-socks/5.sock", repo_path=self.repo)
        self.turn_on()
        fake = os.path.join(self.tmp, "bin", "gh")
        with open(fake, "w") as f:
            f.write(FAKE_GH)
        os.chmod(fake, os.stat(fake).st_mode | stat.S_IEXEC)
        self.env.update(FAKE_GH_LOG=os.path.join(self.tmp, "gh.log"), FAKE_GH_DEFAULT="main")
        self.env.pop("FAKE_GH_FAIL", None)
        self.profile = os.path.join(self.repo, "profile.md")
        self.set_profile("| **production branch** | `main` |\n| **default base** | `develop` |\n")


    def audit(self, n=1):
        return os.path.join(self.home, "answers", "kid-%d.md" % n)

    def set_profile(self, rows):
        with open(self.profile, "w") as f:
            f.write("## §3 Merge\n\n| Role | Value |\n|---|---|\n" + rows)

    def word(self, text=WORD, base="develop", profile=True, round_="1", repo="Org/App", github=None):
        self.env["FAKE_GH_BASE"] = github or base or ""
        args = ["answer", "kid", "--round", round_, "--answers", self.write("word.md", text)]
        if base:
            args += ["--base", base]
        if profile:
            args += ["--profile", self.profile]
        if repo:
            args += ["--repo", repo]
        return args

    def gh_calls(self):
        path = self.env["FAKE_GH_LOG"]
        if not os.path.exists(path):
            return []
        with open(path) as f:
            return [json.loads(l) for l in f]

    def test_the_owners_merge_word_needs_no_surface_and_is_audited_with_its_base(self):
        out = self.ok(*self.word())
        self.assertIn("send to: uds:/tmp/cc-socks/5.sock", out)
        with open(self.audit()) as f:
            text = f.read()
        self.assertIn(self.WORD.strip(), text)
        self.assertIn("base develop", text)
        self.assertIn(["pr", "view", "12", "-R", "Org/App", "--json", "baseRefName"], self.gh_calls())

    def test_a_feature_branch_base_is_forwarded(self):
        out = self.ok(*self.word(base="feat/onboarding-repasse"))
        self.assertIn("send to: uds:/tmp/cc-socks/5.sock", out)
        with open(self.audit()) as f:
            self.assertIn("base feat/onboarding-repasse", f.read())
        self.assertIn(["repo", "view", "Org/App", "--json", "defaultBranchRef"], self.gh_calls())

    def test_it_is_refused_without_the_owners_words(self):
        self.refused(4, "owner's words", *self.word('verb: merge 12 | default\n'))
        self.refused(4, "owner's words", *self.word('verb: merge 12 | repo docs/x.md\n'))
        self.assertFalse(os.path.exists(self.audit()))

    def test_the_production_branch_is_never_forwarded(self):
        self.refused(4, "production branch", *self.word(base="main"))
        self.set_profile("| **production branch** | `prod` |\n| **default base** | `develop` |\n")
        self.refused(4, "production branch", *self.word(base="prod"))
        self.assertFalse(os.path.exists(self.audit()))

    def test_a_release_or_deploy_branch_is_never_forwarded(self):
        for base in ("release/2.1", "release-2.1", "release2", "releases/x", "deploy/eu", "staging", "staging2",
                     "hotfix/x", "hotfix-123", "hotfix_1", "master", "production-eu", "prod1", "Stable", "uat", "qa",
                     "prd", "rc/1.0"):
            self.refused(4, "release or deploy", *self.word(base=base))
        self.assertFalse(os.path.exists(self.audit()))

    def test_a_release_like_default_base_is_the_profiles_call(self):
        self.set_profile("| **production branch** | `main` |\n| **default base** | `staging` |\n")
        self.ok(*self.word(base="staging"))

    def test_githubs_default_branch_that_is_not_the_default_base_is_refused(self):
        self.env["FAKE_GH_DEFAULT"] = "feat/x"
        self.refused(4, "profile may be wrong", *self.word(base="feat/x"))
        self.env["FAKE_GH_DEFAULT"] = ""
        self.refused(4, "no default branch", *self.word(base="feat/x"))

    def test_the_base_is_read_fresh_from_github(self):
        self.refused(4, "on GitHub is main, not develop", *self.word(base="develop", github="main"))
        self.refused(4, "on GitHub is main", *self.word(base="feat/x", github="main"))
        self.env["FAKE_GH_FAIL"] = "1"
        self.refused(4, "HTTP 502", *self.word(base="feat/x"))
        self.assertFalse(os.path.exists(self.audit()))

    def test_the_repo_must_be_the_childs(self):
        self.refused(4, "not the child's repo", *self.word(repo="Org/Other"))
        self.refused(4, "not the child's repo", *self.word(repo="Org/Ap"))
        outside = self.write("profile.md", "## §3 Merge\n\n| Role | Value |\n|---|---|\n| **production branch** | `main` |\n"
                             "| **default base** | `develop` |\n")
        self.refused(4, "not in the child's repo", *self.word(), "--profile", outside)

    def test_a_profile_that_cannot_clear_the_base_refuses(self):
        self.set_profile("| **default base** | `develop` |\n")
        self.refused(4, "production branch", *self.word())
        self.set_profile("| **production branch** | `main` |\n")
        self.refused(4, "no default base", *self.word(base="feat/x"))
        self.refused(4, "cannot read", *self.word(), "--profile", os.path.join(self.repo, "nothing-here"))

    def test_the_base_the_profile_and_the_repo_are_needed(self):
        self.refused(2, "--base", *self.word(base=None))
        self.refused(2, "--profile", *self.word(profile=False))
        self.refused(2, "--repo", *self.word(repo=None))
        self.refused(2, "--repo", *self.word(repo="App"))

    def test_a_merge_word_stands_alone(self):
        for bad in (self.WORD + 'verb: approve | default\n', self.WORD + 'verb: merge 13 | owner "merge"\n',
                    self.WORD + "Q1: yes | decided\n"):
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
        self.turn_on()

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

    def test_signal_notifies(self):
        self.row("kid", orchestrator=self.me)
        self.assertEqual(self.ok("signal", "kid", "--text", "kid Q1 needs you", states={"kid": "idle"}), "signalled")
        calls = self.herdr_calls()
        self.assertTrue(any(c[:2] == ["notification", "show"] and "kid Q1 needs you" in c for c in calls), calls)
        self.assertEqual(self.ok("signal", "kid", "--text", "kid Q2", states={}), "signalled (no pane found)")

    def test_signal_never_retitles_the_pane(self):
        self.row("kid", orchestrator=self.me)
        self.ok("signal", "kid", "--text", "kid Q1", states={"kid": "idle"})
        self.assertEqual(self.ok("signal", "kid", "--clear", states={"kid": "idle"}), "cleared")
        self.assertEqual([c for c in self.herdr_calls() if c[:2] == ["pane", "report-metadata"]], [])

    def test_watch_reports_a_blocked_child_once(self):
        self.row("kid", orchestrator=self.me)
        self.row("other", orchestrator=self.me)
        states = {"kid": "blocked", "other": "working"}
        self.assertEqual(self.ok("watch", "--timeout", "30", "--interval", "0", "--confirm", "0", states=states),
                         "blocked kid")
        self.assertEqual(self.ok("watch", "--timeout", "0", "--ignore", "kid", states=states), "quiet")

    def test_an_ignored_child_is_reported_again_after_it_left_the_dialog(self):
        self.row("kid", orchestrator=self.me)
        out = self.ok("watch", "--timeout", "30", "--interval", "0", "--confirm", "0", "--ignore", "kid",
                      states={"kid": ["blocked", "working", "blocked"]})
        self.assertEqual(out, "blocked kid")

    def test_watch_ends_at_once_when_no_child_is_left(self):
        self.row("kid", orchestrator=self.me, status="done", ref="r", finished=1.0)
        start = time.monotonic()
        out = self.ok("watch", "--timeout", "600", states={})
        self.assertLess(time.monotonic() - start, 5)
        self.assertEqual(out.splitlines(), ["kept kid: its pane is gone", "quiet"])
        self.assertNotIn("finished", self.last("kid"))
        self.assertEqual(self.ok("watch", "--timeout", "600", states={}), "quiet")  # said once

    def test_one_failed_agent_get_keeps_no_child(self):
        self.row("kid", orchestrator=self.me, status="done", ref="r", finished=1.0)
        self.assertEqual(self.watch(states={"kid": [None, "idle", "idle"]}), ["closed kid", "quiet"])
        self.assertNotIn("kept", self.last("kid"))

    def test_a_second_agent_get_waits_also_when_another_child_closed(self):
        self.row("a", orchestrator=self.me, status="done", ref="r", finished=1.0)
        self.row("b", orchestrator=self.me, status="done", ref="r", finished=1.0)
        out = self.ok("watch", "--timeout", "10", "--interval", "1", "--confirm", "0",
                      states={"a": "idle", "b": ["idle", None, None]}).splitlines()
        self.assertEqual(out, ["closed a", "kept b: its pane is gone", "quiet"])
        with open(self.env["FAKE_LOG"] + ".times") as f:
            gets = [t for t, c in map(json.loads, f) if c == ["agent", "get", "b"]]
        self.assertGreaterEqual(gets[2] - gets[1], 0.9, gets)  # the miss in a's close pass is asked again later

    def watch(self, timeout="5", states=None):
        return self.ok("watch", "--timeout", timeout, "--interval", "0", "--confirm", "0", states=states).splitlines()

    def test_watch_closes_a_done_child_and_goes_on(self):
        self.row("kid", orchestrator=self.me, status="done", ref="r", finished=1.0)
        self.row("other", orchestrator=self.me)
        out = self.watch(states={"kid": ["idle", "idle"], "other": ["working", "blocked", "blocked"]})
        self.assertEqual(out, ["closed kid", "blocked other"])
        self.assertEqual(self.closes(), [["pane", "close", "w1:kid"]])
        self.assertEqual(self.last("kid")["status"], "closed")

    def test_watch_waits_for_two_idle_samples(self):
        self.row("kid", orchestrator=self.me, status="done", ref="r", finished=1.0)
        self.assertEqual(self.watch(states={"kid": ["idle", "working", "idle", "idle"]}), ["closed kid", "quiet"])
        calls = self.herdr_calls()
        before = calls[:calls.index(["pane", "close", "w1:kid"])]
        # four samples (idle, working, idle, idle), then close_child's check and its read of the session id
        self.assertEqual(before.count(["agent", "get", "kid"]), 6)

    def assert_kept(self, **row):
        """No pane is closed: many samples, all idle."""
        self.row("kid", **{"orchestrator": self.me, "status": "done", "ref": "r", "finished": 1.0, **row})
        self.assertEqual(self.watch("3", states={"kid": "idle"}), ["quiet"])
        self.assertEqual(self.closes(), [])

    def test_watch_keeps_a_child_with_no_ref(self):
        self.assert_kept(ref="")

    def test_watch_keeps_a_child_whose_last_row_is_not_its_finish(self):
        self.assert_kept(finished=None)

    def test_watch_keeps_a_child_that_waits_for_the_owners_merge_word(self):
        self.signal("merge 12")
        self.assert_kept()

    def test_watch_keeps_a_child_escalated_by_an_earlier_session(self):
        self.signal("Q1", session="sess-0")  # the orchestrator's session before /clear
        self.assert_kept()

    def test_watch_keeps_a_child_whose_surface_is_newer_than_its_finish(self):
        folder = os.path.join(self.home, "surfaces", "kid")
        os.makedirs(folder)
        open(os.path.join(folder, "surface.txt"), "w").close()  # mtime now, after finished=1.0
        self.assert_kept()

    def test_watch_keeps_a_child_answered_after_its_finish(self):
        os.makedirs(os.path.join(self.home, "answers"))
        open(os.path.join(self.home, "answers", "kid-1.md"), "w").close()
        self.assert_kept()

    def test_watch_survives_a_failed_close(self):
        self.env["FAKE_CLOSE_FAIL"] = "1"
        self.row("kid", orchestrator=self.me, status="done", ref="r", finished=1.0)
        self.row("other", orchestrator=self.me)
        out = self.watch(states={"kid": "idle", "other": ["working"] * 4 + ["blocked", "blocked"]})
        self.assertEqual(len(out), 2, out)
        self.assertTrue(out[0].startswith("kept kid: pane close"), out)
        self.assertEqual(out[1], "blocked other")
        self.assertIn("kept", self.last("kid"))
        self.assertNotIn("finished", self.last("kid"))

    def test_watch_reports_a_lost_child(self):
        self.row("kid", orchestrator=self.me)
        self.assertEqual(self.ok("watch", "--timeout", "0", states={}), "lost kid")


FAKE_PR = r'''#!/usr/bin/env python3
import json, os, sys
states = json.loads(os.environ.get("FAKE_PRS", "{}"))
a = sys.argv[1:]
key = a[a.index("-R") + 1] + "#" + a[2]
if key not in states:
    sys.exit(1)
print(json.dumps({"state": states[key]}))
'''


class TestFinishedByMerge(Base):
    """A child whose PRs are all merged is finished, and its session can be opened again."""

    URL = "https://github.com/Org/App/pull/12"

    def setUp(self):
        super().setUp()
        self.turn_on()
        fake = os.path.join(self.tmp, "bin", "gh")
        with open(fake, "w") as f:
            f.write(FAKE_PR)
        os.chmod(fake, os.stat(fake).st_mode | stat.S_IEXEC)
        self.env.update(HERDR_ENV="1", HERDR_PANE_ID="w1:me")
        self.prs({"Org/App#12": "MERGED"})

    def prs(self, states):
        self.env["FAKE_PRS"] = json.dumps(states)

    def closes(self):
        return [c for c in self.herdr_calls() if c[:2] == ["pane", "close"]]

    def kid(self, **extra):
        self.row("kid", **{"orchestrator": self.me, "status": "blocked", "ref": self.URL, "finished": 1.0, **extra})

    def watch(self, states=None):
        return self.ok("watch", "--timeout", "3", "--interval", "0", "--confirm", "0",
                       states=states or {"kid": "idle"}).splitlines()

    def test_close_closes_a_blocked_child_whose_prs_are_merged_and_keeps_its_session_id(self):
        self.kid()
        self.ok("close", "kid", states={"kid": "idle"})
        self.assertEqual(self.closes(), [["pane", "close", "w1:kid"]])
        self.assertEqual((self.last("kid")["status"], self.last("kid")["session_id"]), ("closed", "sid-kid"))

    def test_close_keeps_a_child_with_an_open_pr(self):
        self.kid(ref=self.URL + " https://github.com/Org/App/pull/13")
        self.prs({"Org/App#12": "MERGED", "Org/App#13": "OPEN"})
        self.refused(4, "has not finished", "close", "kid", states={"kid": "idle"})
        self.assertEqual(self.closes(), [])

    def test_close_keeps_a_child_when_github_does_not_answer(self):
        self.kid()
        self.prs({})
        self.refused(4, "has not finished", "close", "kid", states={"kid": "idle"})

    def test_close_takes_the_prs_the_orchestrator_names(self):
        self.kid(status="answered", ref="", finished=None)
        self.ok("close", "kid", "--pr", "Org/App#12", states={"kid": "idle"})
        self.assertEqual(self.last("kid")["prs"], ["Org/App#12"])

    def test_close_refuses_a_pr_in_another_form(self):
        self.kid()
        self.refused(2, "OWNER/REPO#N", "close", "kid", "--pr", "12", states={"kid": "idle"})

    def test_watch_closes_a_blocked_child_whose_prs_are_merged(self):
        self.kid()
        self.signal("merge 12")  # the owner merged it on GitHub instead
        self.assertEqual(self.watch(), ["closed kid", "quiet"])
        self.assertEqual(self.last("kid")["session_id"], "sid-kid")

    def test_watch_keeps_a_blocked_child_that_waits_for_more(self):
        for name, key in (("q", "Q1"), ("other-pr", "merge 13")):
            self.kid()
            self.signal(key)
            self.assertEqual(self.watch(), ["quiet"], name)
            os.remove(os.path.join(self.home, "signals.jsonl"))
        self.assertEqual(self.closes(), [])

    def test_watch_keeps_a_blocked_child_with_an_open_pr(self):
        self.kid()
        self.prs({"Org/App#12": "OPEN"})
        self.assertEqual(self.watch(), ["quiet"])
        self.assertEqual(self.closes(), [])

    def test_resume_opens_the_closed_childs_session_in_a_new_pane(self):
        repo = os.path.join(self.tmp, "repo")
        os.mkdir(repo)
        self.kid(status="closed", repo_path=repo, session_id="sid-kid", model="sonnet",
                 child_address="uds:/tmp/cc-socks/5.sock")
        out = self.ok("resume", "kid", states={"w1:new": "idle"})
        self.assertIn("resumed kid (w1:new)", out)
        run = [c for c in self.herdr_calls() if c[:2] == ["pane", "run"]]
        self.assertEqual(run, [["pane", "run", "w1:new", "claude --model sonnet --name kid --resume sid-kid"]])
        self.assertIn(["agent", "rename", "w1:new", "kid"], self.herdr_calls())
        row = self.last("kid")
        self.assertEqual((row["status"], row["child_address"], row.get("finished")), ("dispatched", "", None))

    def test_resume_refuses_a_child_that_is_not_closed_or_has_no_session(self):
        self.kid(session_id="sid-kid")
        self.refused(4, "not closed", "resume", "kid")
        self.kid(status="closed")
        self.refused(1, "no session id", "resume", "kid")

    def test_resume_that_does_not_start_leaves_the_row_closed(self):
        repo = os.path.join(self.tmp, "repo")
        os.mkdir(repo)
        self.kid(status="closed", repo_path=repo, session_id="sid-kid", model="sonnet")
        self.refused(3, "no agent", "resume", "kid", "--timeout-ms", "100", states={})
        self.assertEqual(self.last("kid")["status"], "closed")
        self.assertEqual(self.closes(), [["pane", "close", "w1:new"]])


    def test_a_resumed_child_is_not_closed_again_for_its_old_prs(self):
        repo = os.path.join(self.tmp, "repo")
        os.mkdir(repo)
        self.kid(status="closed", repo_path=repo, session_id="sid-kid", prs=["Org/App#12"])
        self.ok("resume", "kid", states={"w1:new": "idle"})
        self.assertEqual((self.last("kid")["ref"], self.last("kid")["prs"]), ("", []))
        self.refused(4, "has not finished", "close", "kid", states={"kid": "idle"})

    def test_finish_drops_the_prs_of_an_earlier_close(self):
        self.kid(prs=["Org/App#12"])
        subprocess.run([sys.executable, os.path.join(HERE, "adw-dispatch.py"), "finish", "kid", "blocked", "/r.md"],
                       env=self.env, check=True, capture_output=True)
        self.assertNotIn("prs", self.last("kid"))

    def test_resume_says_when_the_child_sits_at_a_prompt(self):
        repo = os.path.join(self.tmp, "repo")
        os.mkdir(repo)
        self.kid(status="closed", repo_path=repo, session_id="sid-kid")
        self.assertIn("at a prompt", self.ok("resume", "kid", states={"w1:new": "blocked"}))

    def test_answer_refuses_a_closed_child(self):
        self.kid(status="closed", child_address="uds:/tmp/cc-socks/5.sock")
        self.refused(1, "resume", "answer", "kid", "--round", "1", "--answers", "/nowhere")
        self.assertEqual(self.last("kid")["status"], "closed")

    def test_watch_says_when_a_closed_child_cannot_be_resumed(self):
        del self.env["FAKE_SESSION"]
        self.kid()
        self.assertIn("cannot be resumed", self.watch()[0])


class TestSurfaceShapes(Base):
    """Fix 5: a free-text tag, a surface written after the build with no needs you line, and an empty
    decide.txt, which means the decide pass did not run, never that every question is the owner's."""

    def setUp(self):
        super().setUp()
        self.row("kid", orchestrator=self.me, child_address="uds:/tmp/cc-socks/5.sock")
        self.turn_on()

    def answer(self, surface, decide, answers):
        return ("answer", "kid", "--round", "1", "--surface", self.write("surface.txt", surface),
                "--decide", self.write("decide.txt", decide), "--answers", self.write("answers.md", answers))

    def audit(self):
        return os.path.join(self.home, "answers", "kid-1.md")

    def test_a_free_text_tag_is_read(self):
        surface = SURFACE.replace("Q1 — ", "Q1 (procedures) — ").replace("Q2 — ", "Q2 (cancel by chat) - ")
        decide = DECIDE.replace("Q1 | ask owner", "Q1 (procedures) | ask owner")
        self.ok(*self.answer(surface, decide, ANSWERS))

    def test_a_surface_with_no_needs_you_line_counts_its_questions(self):
        surface = "Build done: PR 1695 waits\n  Q16 — Keep the retry? default: yes\n  Q17 — Log it? default: no\n"
        decide = "Q16 | decided: yes\nQ17 | decided: no\n"
        answers = "Q16: yes | decided\nQ17: no | decided\nverb: approve | default\n"
        self.ok(*self.answer(surface, decide, answers))
        self.refused(4, "Q17 has no answer", *self.answer(surface, decide, answers.replace("Q17: no | decided\n", "")))

    def test_a_surface_with_no_needs_you_line_and_no_question_is_refused(self):
        self.refused(4, "no needs you line and shows no question",
                     *self.answer("Build done\n", "", "verb: approve | default\n"))

    def test_an_empty_decide_file_asks_for_the_decide_pass(self):
        self.refused(4, "decide.txt is empty, but the surface shows Q1 Q2", *self.answer(SURFACE, " \n", ANSWERS))
        self.assertFalse(os.path.exists(self.audit()))

    def test_with_an_empty_decide_file_only_the_owners_words_answer(self):
        self.ok(*self.answer(SURFACE, "", 'Q1: no | owner "no"\nQ2: no | owner "no"\nverb: approve | default\n'))

    def test_a_question_row_it_cannot_read_is_refused_not_dropped(self):
        for row in ("  Q4 [u4] — Keep it? default: yes\n", "  **Q4** — Keep it? default: yes\n"):
            surface = "Build done\n  Q1 — Log it? default: no\n" + row
            self.refused(4, "a question row this cannot read",
                         *self.answer(surface, "Q1 | decided: no\n", "Q1: no | decided\nverb: approve | default\n"))

    def test_a_prose_line_that_starts_with_an_id_is_no_question_row(self):
        surface = "needs you  1\n  Q1 — Log it? default: no\nQ1 depends on the log table\nQ1: see above\n"
        self.ok(*self.answer(surface, "Q1 | decided: no\n", "Q1: no | decided\nverb: approve | default\n"))

    def test_an_empty_decide_file_is_fine_when_no_question_is_shown(self):
        surface = "needs you  none\n\n⚠ spec criteria covered by no unit: none\n"
        self.ok(*self.answer(surface, "", "verb: approve | default\n"))


class TestStatusTruth(Base):
    """Fix 7 and the ledger lock: `answer` and `close` write a row; `watch` reports a dialog only when it lasts."""

    def setUp(self):
        super().setUp()
        self.turn_on()

    def answer(self):
        return ("answer", "kid", "--round", "1", "--surface", self.write("surface.txt", SURFACE),
                "--decide", self.write("decide.txt", DECIDE), "--answers", self.write("answers.md", ANSWERS))

    def test_answer_writes_a_ledger_row(self):
        self.row("kid", orchestrator=self.me, child_address="uds:/tmp/cc-socks/5.sock", status="blocked")
        self.ok(*self.answer())
        last = self.last("kid")
        self.assertEqual((last["status"], last["round"]), ("answered", 1))
        self.assertEqual(last["child_address"], "uds:/tmp/cc-socks/5.sock")

    def test_an_answer_never_hides_the_childs_own_end(self):
        self.row("kid", orchestrator=self.me, child_address="uds:/tmp/cc-socks/5.sock", status="done", ref="r")
        self.ok(*self.answer())
        self.assertEqual(self.last("kid")["status"], "done")

    def test_close_writes_a_ledger_row(self):
        self.row("kid", orchestrator=self.me, status="done", ref="https://x/pull/1")
        self.ok("close", "kid", states={"kid": "idle"})
        last = self.last("kid")
        self.assertEqual((last["status"], last["ref"]), ("closed", "https://x/pull/1"))

    def test_a_dialog_that_clears_by_itself_is_not_reported(self):
        self.row("kid", orchestrator=self.me)
        out = self.ok("watch", "--timeout", "1", "--interval", "0", "--confirm", "0",
                      states={"kid": ["blocked", "working"]})
        self.assertEqual(out, "quiet")

    def test_a_dialog_is_reported_only_after_it_lasted(self):
        self.row("kid", orchestrator=self.me)
        start = time.time()
        out = self.ok("watch", "--timeout", "10", "--interval", "1", "--confirm", "1", states={"kid": "blocked"})
        self.assertEqual(out, "blocked kid")
        self.assertGreaterEqual(time.time() - start, 1)

    def test_an_answered_child_is_still_watched(self):
        self.row("kid", orchestrator=self.me, status="answered")
        self.assertEqual(self.ok("watch", "--timeout", "30", "--interval", "0", "--confirm", "0",
                                 states={"kid": "blocked"}), "blocked kid")

    def held(self, *args):
        """Run the CLI while this test holds the ledger lock: it must wait, then finish once it is released."""
        import fcntl
        fd = os.open(os.path.join(self.home, "ledger.jsonl"), os.O_RDWR | os.O_APPEND)
        fcntl.flock(fd, fcntl.LOCK_EX)
        p = subprocess.Popen([sys.executable, *args], env=dict(self.env, FAKE_STATES="{}"),
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        time.sleep(1)
        waited = p.poll() is None
        os.close(fd)
        out, err = p.communicate(timeout=30)
        self.assertTrue(waited, "it wrote without the ledger lock")
        self.assertEqual(p.returncode, 0, out + err)

    def test_adopt_and_finish_take_the_ledger_lock(self):
        self.row("kid")
        self.held(SCRIPT, "adopt", "kid")
        self.assertEqual(self.last("kid")["orchestrator"], self.me)
        self.held(os.path.join(HERE, "adw-dispatch.py"), "finish", "kid", "done", "https://x/pull/2")
        last = self.last("kid")
        self.assertEqual((last["status"], last["orchestrator"]), ("done", self.me))  # finish kept the adopt


class TestQuietSignal(Base):
    """Fix 6: a pending owner item is shown again at most once an hour."""

    def setUp(self):
        super().setUp()
        self.turn_on()
        self.row("kid", orchestrator=self.me)

    def notices(self):
        return [c for c in self.herdr_calls() if c[:2] == ["notification", "show"]]

    def test_a_second_signal_within_the_hour_shows_nothing(self):
        self.ok("signal", "kid", "--text", "kid Q1", states={"kid": "idle"})
        out = self.ok("signal", "kid", "--text", "kid Q1", states={"kid": "idle"})
        self.assertIn("not shown again", out)
        self.assertEqual(len(self.notices()), 1)
        self.ok("signal", "kid", "--text", "kid Q2", states={"kid": "idle"})  # another item is shown
        self.assertEqual(len(self.notices()), 2)

    def test_a_changed_question_with_the_same_id_is_shown_again(self):
        folder = os.path.join(self.home, "surfaces", "kid")
        os.makedirs(folder)
        path = os.path.join(folder, "surface.txt")
        with open(path, "w") as f:
            f.write("needs you  1\n  Q1 — Keep the log? default: yes\n")
        self.ok("signal", "kid", "--text", "kid Q1", states={"kid": "idle"})
        with open(path, "w") as f:
            f.write("needs you  1\n  Q1 — Delete the log? default: no\n")
        self.assertNotIn("not shown again", self.ok("signal", "kid", "--text", "kid Q1", states={"kid": "idle"}))
        self.assertEqual(len(self.notices()), 2)

    def test_a_signal_older_than_an_hour_is_shown_again(self):
        self.signal("Q1", epoch=time.time() - 2 * 3600)
        self.assertNotIn("not shown again", self.ok("signal", "kid", "--text", "kid Q1", states={"kid": "idle"}))
        self.assertEqual(len(self.notices()), 1)

    def test_an_answer_since_the_signal_lets_it_be_shown_again(self):
        self.signal("Q1", epoch=time.time() - 60)
        os.makedirs(os.path.join(self.home, "answers"))
        open(os.path.join(self.home, "answers", "kid-1.md"), "w").close()
        self.assertNotIn("not shown again", self.ok("signal", "kid", "--text", "kid Q1", states={"kid": "idle"}))


class TestWaitForPR(Base):
    """Fix 8: `wait` records the PR a child waits for; `watch` says when it merged."""

    def setUp(self):
        super().setUp()
        self.turn_on()
        self.row("kid", orchestrator=self.me, status="done", ref="r")
        fake = os.path.join(self.tmp, "bin", "gh")
        with open(fake, "w") as f:
            f.write(FAKE_GH)
        os.chmod(fake, os.stat(fake).st_mode | stat.S_IEXEC)
        self.env.update(FAKE_GH_LOG=os.path.join(self.tmp, "gh.log"))

    def watch(self, state=None, fail=False):
        self.env["FAKE_GH_STATE"] = state or "OPEN"
        if fail:
            self.env["FAKE_GH_FAIL"] = "1"
        return self.ok("watch", "--timeout", "0", states={})

    def test_wait_is_recorded_and_watch_says_ready_when_the_pr_merged(self):
        self.ok("wait", "kid", "--until-merged", "Org/App#12")
        self.assertEqual(self.last("kid")["until"], "Org/App#12")
        self.assertIn("until Org/App#12 merged", self.ok("status"))
        self.assertEqual(self.watch("OPEN"), "quiet")
        self.assertEqual(self.watch("MERGED"), "ready kid Org/App#12")

    def test_ready_and_unmerged_are_said_once_and_end_the_wait(self):
        self.ok("wait", "kid", "--until-merged", "Org/App#12")
        self.assertEqual(self.watch("MERGED"), "ready kid Org/App#12")
        self.assertEqual(self.last("kid")["until"], "")
        self.assertEqual(self.watch("MERGED"), "quiet")
        self.ok("wait", "kid", "--until-merged", "Org/App#13")
        self.assertEqual(self.watch("CLOSED"), "unmerged kid Org/App#13")
        self.assertEqual(self.watch("CLOSED"), "quiet")

    def test_a_silent_github_is_no_ready_and_is_said_once_after_three_tries(self):
        self.ok("wait", "kid", "--until-merged", "Org/App#12")
        self.env["FAKE_GH_FAIL"] = "1"
        self.assertEqual(self.ok("watch", "--timeout", "0", states={}), "quiet")
        self.assertEqual(self.ok("watch", "--timeout", "0", states={}), "quiet")
        self.assertEqual(self.ok("watch", "--timeout", "0", states={}), "unseen kid Org/App#12")
        self.assertEqual(self.ok("watch", "--timeout", "0", states={}), "quiet")
        self.assertEqual(self.last("kid")["unseen"], 3)  # no ledger row per poll past the third

    def test_a_waiting_child_is_not_closed_and_a_closed_child_cannot_wait(self):
        self.ok("wait", "kid", "--until-merged", "Org/App#12")
        self.refused(4, "waits until Org/App#12 merges", "close", "kid", "--wait", "0", states={"kid": "idle"})
        self.row("gone", orchestrator=self.me, status="closed", ref="r")
        self.refused(4, "no pane is left", "wait", "gone", "--until-merged", "Org/App#12")

    def test_watch_keeps_a_child_that_waits_for_a_pr(self):
        self.row("kid", orchestrator=self.me, status="done", ref="r", finished=1.0, until="Org/App#3")
        self.env["FAKE_GH_STATE"] = "OPEN"
        self.assertEqual(self.ok("watch", "--timeout", "3", "--interval", "0", states={"kid": "idle"}), "quiet")
        self.assertEqual([c for c in self.herdr_calls() if c[:2] == ["pane", "close"]], [])

    def test_an_answer_or_a_released_wait_unmarks_the_finish(self):
        self.row("kid", orchestrator=self.me, status="done", ref="r", finished=1.0,
                 child_address="uds:/tmp/cc-socks/5.sock")
        self.ok("answer", "kid", "--round", "1", "--answers", self.write("a.md", 'verb: ok | owner "ok"\n'))
        self.assertNotIn("finished", self.last("kid"))
        self.row("kid", orchestrator=self.me, status="done", ref="r", finished=time.time() + 5, until="Org/App#12")
        self.assertEqual(self.watch("MERGED"), "ready kid Org/App#12")
        self.assertNotIn("finished", self.last("kid"))
        self.assertEqual(self.ok("watch", "--timeout", "3", "--interval", "0", states={"kid": "idle"}), "quiet")
        self.assertEqual([c for c in self.herdr_calls() if c[:2] == ["pane", "close"]], [])

    def test_done_ends_the_wait(self):
        self.ok("wait", "kid", "--until-merged", "Org/App#12")
        self.ok("wait", "kid", "--done")
        self.assertEqual(self.watch("MERGED"), "quiet")
        self.assertFalse(os.path.exists(self.env["FAKE_GH_LOG"]))

    def test_wait_needs_a_pr_and_a_child_of_yours(self):
        self.refused(2, "not OWNER/REPO#N", "wait", "kid", "--until-merged", "12")
        self.row("theirs", orchestrator="uds:/tmp/cc-socks/1.sock")
        self.refused(4, "not your child", "wait", "theirs", "--until-merged", "Org/App#12")



class TestOneWatch(Base):
    """F7: one watch per session. Every process these tests stop is a child of this test process: its
    session address is this test's, so `claim_watch` never reaches another process of the machine."""

    def setUp(self):
        super().setUp()
        self.turn_on()

    def fake_watcher(self):
        fake = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)", "adw-orchestrate.py", "watch"])
        self.addCleanup(lambda: (fake.poll() is None and fake.kill(), fake.wait()))
        time.sleep(0.2)  # ps shows its arguments once it runs
        return fake

    def record_path(self):
        return os.path.join(self.home, "watch", "%d.json" % os.getpid())

    def record_watch(self, pid, script, session):
        os.makedirs(os.path.join(self.home, "watch"), exist_ok=True)
        with open(self.record_path(), "w") as f:
            json.dump({"pid": pid, "script": script, "session": session}, f)

    def watch(self):
        return self.ok("watch", "--timeout", "0", states={}).splitlines()

    def test_second_watch_is_refused(self):
        fake = self.fake_watcher()
        self.record_watch(fake.pid, os.path.realpath(SCRIPT), "sess-1")
        rc, out, err = self.run_cli("watch", "--timeout", "0")
        self.assertEqual((rc, out), (0, "already %d" % fake.pid), err)
        self.assertIsNone(fake.poll())

    def test_older_version_watch_is_stopped(self):
        fake = self.fake_watcher()
        self.record_watch(fake.pid, "/old/scripts/adw-orchestrate.py", "sess-1")
        out = self.watch()
        self.assertEqual(out[0], "stopped an older watch (pid %d, another plugin path)" % fake.pid)
        self.assertEqual(out[-1], "quiet")
        fake.wait(5)

    def test_other_session_watch_is_stopped(self):
        fake = self.fake_watcher()
        self.record_watch(fake.pid, os.path.realpath(SCRIPT), "sess-0")
        out = self.watch()
        self.assertEqual(out[0], "stopped an older watch (pid %d, another session)" % fake.pid)
        self.assertEqual(out[-1], "quiet")
        fake.wait(5)

    def test_an_unrecorded_watch_of_this_session_is_stopped(self):
        fake = self.fake_watcher()
        out = self.watch()
        self.assertEqual(out, ["stopped an older watch (pid %d, unrecorded)" % fake.pid, "quiet"])
        fake.wait(5)

    def test_a_dead_or_foreign_pid_is_ignored(self):
        dead = subprocess.Popen([sys.executable, "-c", "pass"])
        dead.wait()
        self.record_watch(dead.pid, os.path.realpath(SCRIPT), "sess-1")
        self.assertEqual(self.watch(), ["quiet"])
        sleeper = subprocess.Popen(["sleep", "30"])
        self.addCleanup(lambda: (sleeper.kill(), sleeper.wait()))
        self.record_watch(sleeper.pid, os.path.realpath(SCRIPT), "sess-1")
        self.assertEqual(self.watch(), ["quiet"])
        self.assertIsNone(sleeper.poll())

    def test_python_app_counts_as_python(self):
        for cmd in ("/Applications/X/Python.app/Contents/MacOS/Python /p/adw-orchestrate.py watch --timeout 5",
                    "/usr/bin/python3 /p/adw-orchestrate.py watch"):
            self.assertTrue(orch.is_watch_command(cmd), cmd)
        for cmd in ("zsh -c python3 /p/adw-orchestrate.py watch", "sleep 30", "/usr/bin/python3 /p/adw-orchestrate.py status",
                    "/usr/bin/python3 /p/adw-orchestrate.py", ""):
            self.assertFalse(orch.is_watch_command(cmd), cmd)

    def test_watch_removes_its_file(self):
        self.assertEqual(self.watch(), ["quiet"])
        self.assertFalse(os.path.exists(self.record_path()))

    def test_a_running_watch_holds_its_file(self):
        self.row("kid", orchestrator=self.me)  # a running child keeps it watching
        p = subprocess.Popen([sys.executable, SCRIPT, "watch", "--timeout", "30", "--interval", "1"],
                             env=dict(self.env, FAKE_STATES=json.dumps({"kid": "working"})), stdout=subprocess.PIPE,
                             text=True)
        self.addCleanup(lambda: (p.poll() is None and p.kill(), p.wait()))
        deadline = time.time() + 10
        while not os.path.exists(self.record_path()) and time.time() < deadline:
            time.sleep(0.1)
        with open(self.record_path()) as f:
            self.assertEqual(json.load(f)["pid"], p.pid)
        self.assertEqual(self.ok("watch", "--timeout", "0", states={}), "already %d" % p.pid)
        p.terminate()
        p.wait(5)
        self.assertFalse(os.path.exists(self.record_path()))  # SIGTERM still releases the record


class IngestBase(Base):
    SURFACE = ("needs you  2\n  Q1 — Who may edit a fee? default: only the admin\n  Q2 — Which name? default: fees\n"
               "  Q3 — Cap refunds? default: yes\n⚠ owner: writes money rows\n").replace("needs you  2", "needs you  3")
    DECIDE = "Q1 | ask owner money: a fee changes\nQ2 | ask owner\nQ3 | decided: yes\n"

    def setUp(self):
        super().setUp()
        self.row("kid", orchestrator=self.me, child_address="uds:/tmp/cc-socks/5.sock")
        self.turn_on()
        folder = os.path.join(self.home, "surfaces", "kid")
        os.makedirs(folder)
        for name, text in (("surface.txt", self.SURFACE), ("decide.txt", self.DECIDE)):
            with open(os.path.join(folder, name), "w") as f:
                f.write(text)

    def stored(self):
        with open(os.path.join(self.home, "items", "items.jsonl")) as f:
            return [json.loads(l) for l in f]


class TestIngest(IngestBase):
    def test_each_owner_question_and_risk_is_one_item_once(self):
        first = self.ok("ingest", "kid")
        self.assertEqual(self.ok("ingest", "kid"), first)
        self.assertEqual([(r["id"], r["q"], r["kind"], r["money"], r["default"]) for r in self.stored()],
                         [(1, "Q1", "money", True, "only the admin"), (2, "Q2", "unsorted", False, "fees"),
                          (3, "risk writes money rows", "risk", False, "")])

    def test_a_failing_gh_still_writes_the_item(self):
        self.ok("ingest", "kid", "--pr", "o/r#9", "--result", "/tmp/r.md")
        self.assertEqual(self.stored()[0]["evidence"],
                         "https://github.com/o/r/pull/9 · screens none · result /tmp/r.md")

    def test_another_orchestrators_child_is_refused(self):
        self.row("stranger")
        self.refused(4, "not your child", "ingest", "stranger")


class TestResolve(IngestBase):
    def setUp(self):
        super().setUp()
        self.ok("ingest", "kid")

    def type(self, key, answer="", at=None):
        folder = os.path.join(self.home, "item-grants", "sess-1")
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, key), "w") as f:
            json.dump({"id": key, "answer": answer, "at": at or time.time(), "line": "#%s %s" % (key, answer)}, f)

    def state(self):
        return {r["id"]: (r["state"], r["answer"]) for r in self.stored()}

    def test_a_typed_number_settles_that_item_once(self):
        self.type("1", "default")
        self.ok("resolve")
        self.assertEqual(self.state()[1], ("answered", "only the admin"))
        self.type("1", "no")
        self.refused(4, "no open item", "resolve")
        self.assertIn("nothing to resolve", self.ok("resolve"))

    def decide(self, text):
        with open(os.path.join(self.home, "surfaces", "kid", "decide.txt"), "w") as f:
            f.write(text)

    def test_all_defaults_settles_only_knowledge(self):
        self.type("all")
        self.ok("resolve")
        self.assertEqual({v[0] for v in self.state().values()}, {"open"})  # Q2 is unsorted: no kind was named
        self.decide(self.DECIDE.replace("Q2 | ask owner", "Q2 | ask knowledge"))
        self.ok("ingest", "kid")
        self.type("all")
        self.ok("resolve")
        self.assertEqual({k: v[0] for k, v in self.state().items()}, {1: "open", 2: "answered", 3: "open"})

    def test_another_orchestrators_item_is_not_settled(self):
        other = self.socket(os.getppid())
        with open(os.path.join(self.home, "orchestrators.jsonl"), "a") as f:
            f.write(json.dumps({"ts": "t", "address": other, "session": "sess-2", "state": "on"}) + "\n")
        self.row("kid", orchestrator=other)
        self.type("1", "yes")
        self.refused(4, "another orchestrator", "resolve")
        self.assertEqual(self.state()[1][0], "open")

    def test_a_merge_word_surface_writes_nothing(self):
        folder = os.path.join(self.home, "surfaces", "kid")
        os.remove(os.path.join(folder, "decide.txt"))
        with open(os.path.join(folder, "surface.txt"), "w") as f:
            f.write("PR 12 waits for merge: checks green\n")
        self.assertIn("no items", self.ok("ingest", "kid"))

    def test_an_old_line_settles_nothing(self):
        self.type("1", "yes", at=time.time() - 3600)
        self.refused(4, "older than 30 minutes", "resolve")
        self.assertEqual(self.state()[1][0], "open")

    def answered(self, q1):
        folder = os.path.join(self.home, "surfaces", "kid")
        path = self.write("answers.md", q1 + "\nQ2: fees | item #2\nQ3: yes | decided\nverb: specs only | default\n")
        return ("answer", "kid", "--round", "1", "--surface", os.path.join(folder, "surface.txt"), "--decide",
                os.path.join(folder, "decide.txt"), "--answers", path)

    def test_an_item_answer_carries_the_stored_words(self):
        self.refused(4, "not answered", *self.answered("Q1: anyone | item #1"))
        self.type("1", "only the admin")
        self.type("2", "fees")
        self.ok("resolve")
        self.refused(4, "is not this question", *self.answered("Q1: x | item #2"))
        self.ok(*self.answered("Q1: anyone | item #1"))
        with open(os.path.join(self.home, "answers", "kid-1.md")) as f:
            self.assertIn("Q1: only the admin | item #1", f.read())


class TestItemsClose(IngestBase):
    def states(self):
        rows = {r["id"]: r for r in self.stored()}
        return {i: r["state"] for i, r in sorted(rows.items())}

    def test_a_later_decided_row_closes_its_item(self):
        self.ok("ingest", "kid")
        with open(os.path.join(self.home, "surfaces", "kid", "decide.txt"), "w") as f:
            f.write(self.DECIDE.replace("Q2 | ask owner", "Q2 | decided: fees"))
        self.ok("ingest", "kid")
        self.assertEqual(self.states(), {1: "open", 2: "closed", 3: "open"})

    def decide(self, old, new):
        with open(os.path.join(self.home, "surfaces", "kid", "decide.txt"), "w") as f:
            f.write(self.DECIDE.replace(old, new))
        self.ok("ingest", "kid")

    def test_a_kinded_item_survives_a_decided_row(self):
        self.ok("ingest", "kid")
        self.decide("Q1 | ask owner money: a fee changes", "Q1 | decided: yes")
        self.assertEqual(self.states()[1], "open")

    def test_a_question_asked_again_is_listed_again(self):
        self.ok("ingest", "kid")
        self.decide("Q2 | ask owner", "Q2 | decided: fees")
        self.decide("", "")
        self.assertEqual(self.states(), {1: "open", 2: "closed", 3: "open", 4: "open"})


class TestQuoteAnswersTheQuestion(unittest.TestCase):
    ROW = "Q1 — Who may edit a fee? default: only the admin"

    def test_only_an_answer_answers(self):
        for quote, good in (("Brother, what do you think?", False), ("do it", False), ("yes", True),
                            ("#7 default", True), ("Q1: ask the lead", True), ("only the admin", True)):
            with self.subTest(quote=quote):
                self.assertEqual(orch.answers_question('owner "%s" @2026-01-01T00:00Z' % quote, self.ROW, {7}), good)
        self.assertFalse(orch.answers_question('owner "#1 default" @2026-01-01T00:00Z', self.ROW, {7}))


class TestBoard(Base):
    def test_the_board_lists_my_runs_and_a_torn_store_fails(self):
        self.row("kid", orchestrator=self.me)
        self.row("stranger")
        out = self.ok("board", "--orchestrator", self.me, "--json")
        self.assertIn("kid", out)
        self.assertNotIn("stranger", out)
        self.assertIn("YOURS  none", out)
        os.makedirs(os.path.join(self.home, "items"))
        with open(os.path.join(self.home, "items", "items.jsonl"), "w") as f:
            f.write("{torn")
        self.refused(1, "store unreadable", "board", "--orchestrator", self.me)

    def test_watch_reprints_and_ends_at_its_timeout(self):
        self.assertIn("YOURS  none", self.ok("board", "--orchestrator", self.me, "--watch", "--timeout", "0"))


class TestBoardPane(unittest.TestCase):
    def opened(self, labels):
        calls, old, env = [], orch.dispatch.herdr, dict(os.environ)

        def fake(*args):
            calls.append(args)
            if args[:2] == ("pane", "list"):
                return True, {"result": {"panes": [{"label": l} for l in labels]}}, ""
            return True, {"result": {"pane": {"pane_id": "w1:p9"}}}, ""

        def restore():
            orch.dispatch.herdr = old
            os.environ.clear()
            os.environ.update(env)
        orch.dispatch.herdr = fake
        os.environ.update(HERDR_ENV="1", HERDR_PANE_ID="w1:p1")
        self.addCleanup(restore)
        orch.open_board("uds:/tmp/x/42.sock")
        return calls

    def test_it_opens_one_pane_that_watches_this_orchestrator(self):
        calls = self.opened([])
        self.assertEqual([c[:2] for c in calls], [("pane", "list"), ("pane", "split"), ("pane", "rename"), ("pane", "run")])
        self.assertIn("board --watch --orchestrator uds:/tmp/x/42.sock", calls[-1][3])

    def test_a_board_that_is_there_is_not_opened_twice(self):
        self.assertEqual(len(self.opened(["board 42"])), 1)


if __name__ == "__main__":
    unittest.main()
