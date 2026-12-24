"""End-to-end tests for scripts/adw-analyze.py, and the leak test. Run: cd scripts && python3 -m unittest -v test_adw_analyze"""
import json
import os
import unittest

from adw_analyze.cli import lookback_since

from adw_analyze.metrics import REGISTRY
from adw_analyze.testkit import (TmpCase, assistant, pr_node, tool_result, tool_use, user_prompt, write_session,
                                 write_subagent)

UNTIL = "2026-10-29"
HEADINGS = ["## Verdicts", "## Delete candidates", "## Environment changes", "## Waste, ranked",
            "## Metrics", "## Self-report trust", "## The loop",
            "## Legacy verdicts (information only)", "## Rejected predicts lines", "## NOT MEASURED", "## Critical pass"]
KEY = "-----BEGIN PRIVATE KEY-----MIIEvQIBADANBgkqhkiG9w0BAQEFAASC"
MARKER = "the owner said the staging password lives in the shared drive under ops"


class Fixture(TmpCase):
    def setUp(self):
        super().setUp()
        self.projects = self.mkdir("projects")
        self.adw = self.git_repo("adw")
        os.makedirs(os.path.join(self.adw, "commands"))
        with open(os.path.join(self.adw, "commands", "adw-build.md"), "w") as f:
            f.write("contract\n")
        self.git("add", ".", cwd=self.adw)
        self.git("commit", "-q", "-m", "c", cwd=self.adw)
        self.merge = self.git("rev-parse", "HEAD", cwd=self.adw)
        self.reports = self.git_repo("reports", remote="git@github.com:o/adw-analysis.git")
        self.write_json(os.path.join(self.reports, "sources.json"), {"schema": 1, "repos": [
            {"name": "app", "slug": "o/app", "checkout": self.mkdir("app"), "transcripts": ["-app"],
             "gates": {"gate 4": "gradlew"}},
            {"name": "adw", "slug": "o/adw", "role": "contract", "checkout": self.adw}]})
        self.write_json(os.path.join(self.reports, "legacy-verdicts.json"),
                        [{"pr": 12, "for": "commands/adw-init.md handoff decide pass", "verdict": "failed", "note": "16 of 22 still stopped"}])
        recs = [user_prompt("2026-10-20T08:00:00Z", "/adw:build alpha " + MARKER, gitBranch="adw/alpha")]
        for i in range(25):
            recs.append(assistant(f"2026-10-20T08:{i:02d}:30Z", f"m{i}", text=MARKER,
                                  tools=[tool_use(f"t{i}", "Bash", command="cd .claude/worktrees/adw-alpha-u01 && ./gradlew test")]))
            recs.append(tool_result(f"2026-10-20T08:{i:02d}:40Z", f"t{i}", KEY + "\n" + MARKER))
        write_session(self.projects, "-app", "m1", recs)
        write_subagent(self.projects, "-app", "m1", "a1", [assistant("2026-10-20T09:00:00Z", "x1", text=MARKER)], "t0")
        write_session(self.projects, "-app", "m9", [assistant("2026-10-21T08:00:00Z", "y1", tools=[
            tool_use("u1", "Bash", command="python3 scripts/adw-analyze.py --reports r")])])
        self.gh.set(visibility={"o/adw-analysis": "PRIVATE"}, open={"o/app": []}, prs={
            "o/app": [pr_node(1, "[adw alpha u01] a", created="2026-10-20T10:00:00Z",
                              body="```\ncontract   abcdef1\ncycles     fix 0/3 progress-conditions none fired\n```")],
            "o/adw": [pr_node(9, "adw-build: x", created="2026-10-09T10:00:00Z", merge_oid=self.merge,
                              files=["commands/adw-build.md"],
                              body="predicts  outcome.fix_cycles_per_pr.v1 down 30% by 2026-11-20 for commands/adw-build.md\n"
                                   "predicts  cost.total_usd.v1 down 10% by 2026-11-20 for commands/adw-build.md")]})

    def run_reader(self, *extra, **env):
        settings = os.path.join(self.tmp, "settings.json")
        return self.run_cli("--reports", self.reports, "--until", UNTIL, "--projects", self.projects,
                            "--settings", settings, *extra, **env)

    def out(self, name):
        with open(os.path.join(self.reports, UNTIL, name)) as f:
            return f.read()


class E2E(Fixture):
    def test_end_to_end(self):
        r = self.run_reader()
        self.assertEqual(r.returncode, 0, r.stderr)
        report = self.out("report.md")
        for h in HEADINGS:
            self.assertIn(h, report)
        self.assertIn("critical pass: pending", report)
        self.assertIn("#12", report)
        self.assertIn("metric not predictable", report)
        m = json.loads(self.out("metrics.json"))
        self.assertEqual(m["schema"], 1)
        self.assertEqual(set(m["metrics"]), set(REGISTRY))
        self.assertEqual(m["window"], ["2026-10-01T00:00:00Z", "2026-10-29T00:00:00Z"])
        [v] = m["verdicts"].values()
        self.assertEqual(v["verdict"], "too early")
        self.assertIn("leak scan: pending", self.out("issue.md"))
        halts = next(line for line in report.splitlines() if "owner.halts_per_merged_pr.v1" in line)
        self.assertNotIn("%", halts)

    def test_a_record_whose_line_changed_still_prints(self):
        self.write_json(os.path.join(self.reports, "2026-10-20", "metrics.json"), {"verdicts": {"7:deadbeef": {
            "verdict": "failed", "of_record": True, "pr": 7, "metric": "outcome.fix_cycles_per_pr.v1",
            "for_path": "commands/adw-init.md", "section": "4", "line": "predicts  …"}}})
        self.git("add", ".", cwd=self.reports)
        self.git("commit", "-q", "-m", "old report", cwd=self.reports)
        self.assertEqual(self.run_reader().returncode, 0)
        report = self.out("report.md")
        verdicts = report.split("## Verdicts")[1].split("## Delete candidates")[0]
        deletes = report.split("## Delete candidates")[1].split("## Metrics")[0]
        self.assertIn("#7", verdicts)
        self.assertIn("record stands", verdicts)
        self.assertIn("#7 `commands/adw-init.md` §4", deletes)
        self.assertIn("critical pass: pending", self.out("issue.md"))

    def test_delete_candidates_list_their_confounders(self):
        self.write_json(os.path.join(self.reports, "2026-10-20", "metrics.json"), {"verdicts": {"7:deadbeef": {
            "verdict": "failed", "of_record": True, "pr": 7, "metric": "outcome.fix_cycles_per_pr.v1",
            "for_path": "commands/adw-init.md", "section": "4", "confounders": ["overlaps #8"]}}})
        self.git("add", ".", cwd=self.reports)
        self.git("commit", "-q", "-m", "old report", cwd=self.reports)
        self.assertEqual(self.run_reader().returncode, 0)
        deletes = self.out("report.md").split("## Delete candidates")[1].split("\n## ")[0]
        self.assertIn("overlaps #8", deletes)
        issue = self.out("issue.md").split("Delete candidates:")[1]
        self.assertIn("(confounders: overlaps #8)", issue)
        self.assertIn("(overlaps #8)", self.out("slack.txt"))
        self.assertLessEqual(len(self.out("slack.txt").splitlines()), 5)

    def test_waste_is_above_the_metrics(self):
        write_session(self.projects, "-app", "w1", [
            assistant("2026-10-20T08:00:00Z", "w", tools=[tool_use("g1", "Bash", command="./gradlew test")]),
            tool_result("2026-10-20T08:00:30Z", "g1", "Exit code 1", is_error=True)])
        self.assertEqual(self.run_reader().returncode, 0)
        report = self.out("report.md")
        self.assertLess(report.index("## Waste, ranked"), report.index("## Metrics"))
        rows = {r["cause"]: r["events"] for r in json.loads(self.out("metrics.json"))["waste"]}
        self.assertEqual(rows, {"tool error: Bash": 1, "gate: gate 4": 1})
        self.assertIn("| gate: gate 4 | 1 |", report.split("## Waste, ranked")[1].split("## Metrics")[0])

    def test_a_contract_pr_without_predicts_is_named(self):
        prs = self.gh.data["prs"]
        prs["o/adw"].append(pr_node(11, "adw-init: y", created="2026-10-12T10:00:00Z", merge_oid=self.merge,
                                    files=["commands/adw-init.md"]))
        self.gh.set(prs=prs)
        self.assertEqual(self.run_reader().returncode, 0)
        line = next(x for x in self.out("report.md").splitlines() if "with no predicts line" in x)
        self.assertTrue(line.endswith(": #11"), line)

    def test_transcript_dirs_for_the_critical_pass(self):
        r = self.run_cli("--reports", self.reports, "--projects", self.projects, "--transcript-dirs")
        self.assertEqual((r.returncode, r.stdout.splitlines()), (0, [os.path.join(self.projects, "-app")]))

    def test_transcripts_complete_since_blanks_earlier_transcript_metrics(self):
        with open(os.path.join(self.reports, "sources.json")) as f:
            src = json.load(f)
        self.write_json(os.path.join(self.reports, "sources.json"), {**src, "transcripts_complete_since": "2026-10-15"})
        self.assertEqual(self.run_reader().returncode, 0)
        m = json.loads(self.out("metrics.json"))
        self.assertEqual(m["transcripts_since"], "2026-10-15T00:00:00Z")
        self.assertEqual(m["metrics"]["cost.total_usd.v1"]["status_window"], "no data")
        self.assertEqual(m["metrics"]["outcome.prs_opened.v1"]["window"], 1)
        self.assertIn("complete transcripts start 2026-10-15", self.out("report.md"))

    def test_same_date_twice_exits_2(self):
        self.assertEqual(self.run_reader().returncode, 0)
        before = self.out("report.md")
        r = self.run_reader()
        self.assertEqual(r.returncode, 2)
        self.assertEqual(self.out("report.md"), before)

    def test_gh_failure_leaves_nothing(self):
        r = self.run_reader(FAKE_GH_FAIL="api")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(sorted(x for x in os.listdir(self.reports) if not x.startswith(".git")),
                         ["legacy-verdicts.json", "sources.json"])

    def test_missing_transcripts_exit_1(self):
        os.rename(os.path.join(self.projects, "-app"), os.path.join(self.projects, "-gone"))
        r = self.run_reader()
        self.assertEqual(r.returncode, 1)
        self.assertIn("app", r.stderr)

    def test_analyzer_sessions_excluded(self):
        self.run_reader()
        self.assertEqual(json.loads(self.out("metrics.json"))["excluded_sessions"], 1)

    def test_no_data_prints_no_data(self):
        self.run_reader()
        m = json.loads(self.out("metrics.json"))["metrics"]["evidence.review0_with_fixreview_rate.v1"]
        self.assertEqual((m["window"], m["status_window"]), (None, "no data"))
        row = next(line for line in self.out("report.md").splitlines() if "evidence.review0_with_fixreview_rate.v1" in line)
        self.assertIn("no data", row)


class EnvironmentOnVerdicts(Fixture):
    def test_a_changed_settings_hash_marks_the_verdicts(self):
        self.write_json(os.path.join(self.reports, "2026-10-20", "metrics.json"),
                        {"environment": {"cc_versions": [], "models": [], "settings_hash": "0" * 12}})
        self.git("add", ".", cwd=self.reports)
        self.git("commit", "-q", "-m", "old", cwd=self.reports)
        self.write_json(os.path.join(self.tmp, "settings.json"), {"model": "opus"})
        prs = self.gh.data["prs"]
        prs["o/adw"][0]["body"] = "predicts  outcome.fix_cycles_per_pr.v1 down 30% by 2026-10-20 for commands/adw-build.md"
        self.gh.set(prs=prs)
        self.assertEqual(self.run_reader().returncode, 0)
        [v] = json.loads(self.out("metrics.json"))["verdicts"].values()
        self.assertIn("environment changed: settings", v["confounders"])


class Waste(unittest.TestCase):
    def slice(self, sessions, prs=()):
        from adw_analyze import facts as F
        from adw_analyze.config import Repo
        facts = F.assemble([Repo(name="app", slug="o/app", base="develop")], {"app": sessions}, list(prs), [],
                           until="2026-10-29T00:00:00Z")
        return F.Slice(facts, "2026-10-01T00:00:00Z", "2026-10-29T00:00:00Z")

    def session(self):
        from collections import Counter
        from adw_analyze.transcripts import SessionFacts
        ts = "2026-10-05T08:00:00Z"
        return SessionFacts(path="/p/a.jsonl", project_dir="-app", session_id="a", first_ts=ts, last_ts=ts,
                            denials=Counter({"hook_rewrite": 2, "classifier_no_verdict": 3, "user_rejected": 1,
                                             "hook_rewrite_collateral": 7}),
                            tool_errors_only=Counter({"Bash": 5}), tool_errors=Counter({"Bash": 18}),
                            compactions=[(ts, "limit"), (ts, "limit"), (ts, "idle")],
                            gate_calls=[("gate 4", ts, 1800.0, True), ("gate 4", ts, 1800.0, True), ("gate 4", ts, 1800.0, True),
                                        ("gate 4", ts, 1800.0, True), ("gate 4", ts, 1800.0, False),
                                        ("gate 5", ts, 1800.0, False)])

    def test_ranked_by_events(self):
        from adw_analyze.metrics import waste
        from adw_analyze.testkit import make_pr
        held = make_pr(1, "[adw a] x", "2026-10-05T10:00:00Z", block="contract   abcdef1\nmerge      hold 5")
        rows = waste(self.slice([self.session()], [held]))
        self.assertEqual([(r["cause"], r["events"]) for r in rows], [
            ("denial: hook_rewrite_collateral", 7), ("tool error: Bash", 5), ("gate: gate 4", 4),
            ("denial: classifier_no_verdict", 3), ("denial: hook_rewrite", 2), ("limit compaction", 2),
            ("auto-merge hold: 5 · GitHub", 1), ("denial: user_rejected", 1)])
        self.assertEqual({r["cause"] for r in rows if r["owner_action"]},
                         {"denial: hook_rewrite_collateral", "denial: classifier_no_verdict", "denial: hook_rewrite",
                          "limit compaction"})
        self.assertEqual({r["cause"]: r["hours"] for r in rows if r["hours"] is not None}, {"gate: gate 4": 2.5})

    def test_no_events(self):
        from adw_analyze.metrics import waste
        self.assertEqual(waste(self.slice([])), [])


class Environment(Fixture):
    def settings(self, **data):
        self.write_json(os.path.join(self.tmp, "settings.json"), data)

    def environment(self):
        with open(os.path.join(self.reports, UNTIL, "metrics.json")) as f:
            return json.load(f)["environment"]

    def section(self):
        return self.out("report.md").split("## Environment changes")[1].split("\n## ")[0].strip()

    def versioned(self):
        write_session(self.projects, "-app", "v1", [
            user_prompt("2026-10-20T08:00:00Z", version="2.1.10"),
            assistant("2026-10-20T08:00:01Z", "v", model="claude-sonnet-5-5", version="2.1.9"),
            user_prompt("2026-10-20T08:00:02Z", version="not a version"), user_prompt("2026-10-20T08:00:03Z", version=None)])

    def hash_of(self, **data):
        from adw_analyze.transcripts import settings_hash
        self.settings(**data)
        return settings_hash(os.path.join(self.tmp, "settings.json"))

    def test_versions_models_and_hash_are_recorded(self):
        self.versioned()
        self.settings(model="opus")
        self.assertEqual(self.run_reader().returncode, 0)
        e = self.environment()
        self.assertEqual(e["cc_versions"], ["2.1.9", "2.1.10"])
        self.assertEqual(e["models"], ["claude-opus-5-5", "claude-sonnet-5-5"])
        self.assertRegex(e["settings_hash"], r"^[0-9a-f]{12}$")

    def test_hash_covers_only_compaction_model_and_hook_settings(self):
        base = self.hash_of(model="opus", env={"A_TOKEN": "x"})
        self.assertEqual(base, self.hash_of(model="opus", env={"A_TOKEN": "y"}, theme="dark", permissions={}))
        for change in ({"autoCompactWindow": 1}, {"hooks": {"Stop": []}}, {"modelOverrides": {"a": "b"}},
                       {"env": {"CLAUDE_AUTOCOMPACT_PCT": "1"}}, {"env": {"ANTHROPIC_MODEL": "x"}}):
            self.assertNotEqual(base, self.hash_of(**{"model": "opus", **change}), change)

    def test_missing_or_broken_settings_hash_to_null(self):
        from adw_analyze.transcripts import settings_hash
        path = os.path.join(self.tmp, "nope.json")
        self.assertIsNone(settings_hash(path))
        with open(path, "w") as f:
            f.write("{")
        self.assertIsNone(settings_hash(path))

    def old_report(self, date, environment=None):
        data = {"verdicts": {}}
        if environment:
            data["environment"] = environment
        self.write_json(os.path.join(self.reports, date, "metrics.json"), data)
        self.git("add", ".", cwd=self.reports)
        self.git("commit", "-q", "-m", date, cwd=self.reports)

    def test_first_run_prints_no_changes(self):
        self.old_report("2026-10-15")   # committed before this change: no environment key
        self.versioned()
        self.assertEqual(self.run_reader().returncode, 0)
        self.assertEqual(self.section(), "None.")

    def test_changes_against_the_newest_report_that_has_the_key(self):
        self.old_report("2026-10-01", {"cc_versions": ["1.0.0"], "models": [], "settings_hash": None})
        self.old_report("2026-10-08", {"cc_versions": ["2.1.9"], "models": ["claude-opus-5-5"], "settings_hash": "0" * 12})
        self.old_report("2026-10-15")
        self.versioned()
        self.settings(model="opus")
        self.assertEqual(self.run_reader().returncode, 0)
        text = self.section()
        self.assertIn("2026-10-08", text)
        self.assertIn("- Claude Code versions added: 2.1.10", text)
        self.assertIn("- models added: claude-sonnet-5-5", text)
        self.assertIn("- compaction, model or hook settings changed", text)
        self.assertNotIn("1.0.0", text)


class Leak(Fixture):
    def outputs(self):
        d = os.path.join(self.reports, UNTIL)
        return {n: open(os.path.join(d, n)).read() for n in os.listdir(d)}

    def scan(self):
        return self.run_cli("--reports", self.reports, "--projects", self.projects, "--scan", "--date", UNTIL)

    def plant(self, text):
        with open(os.path.join(self.reports, UNTIL, "report.md"), "a") as f:
            f.write("\n" + text + "\n")

    def test_reader_never_emits_text(self):
        self.assertEqual(self.run_reader().returncode, 0)
        for name, text in self.outputs().items():
            self.assertNotIn("BEGIN PRIVATE KEY", text, name)
            self.assertNotIn("staging password", text, name)

    def test_scan_catches_planted_key(self):
        self.run_reader()
        self.plant("Found this: " + KEY)
        r = self.scan()
        self.assertEqual(r.returncode, 4)
        self.assertRegex(r.stdout, r"report\.md:\d+ secret")
        self.assertNotIn("PRIVATE KEY", r.stdout + r.stderr)

    def test_scan_catches_planted_quote(self):
        self.run_reader()
        self.plant("As the transcript put it, " + MARKER[5:65] + ", which matters.")
        r = self.scan()
        self.assertEqual(r.returncode, 4)
        self.assertRegex(r.stdout, r"report\.md:\d+ transcript")
        self.assertNotIn("staging", r.stdout + r.stderr)

    def test_scan_catches_a_quote_beside_the_word_predicts(self):
        self.run_reader()
        self.plant("#9 predicts a drop, but the session says " + MARKER[5:65])
        self.assertEqual(self.scan().returncode, 4)

    def test_scan_reads_every_string_of_a_record(self):
        hidden = "this sentence lives only in a tool use result and nowhere in the message itself ok"
        write_session(self.projects, "-app", "m5", [{"type": "user", "timestamp": "2026-10-21T08:00:00Z",
                      "message": {"content": [{"type": "tool_result", "tool_use_id": "z", "content": "short"}]},
                      "toolUseResult": {"originalFile": hidden}}])
        self.run_reader()
        self.plant("quote: " + hidden)
        self.assertEqual(self.scan().returncode, 4)

    def test_clean_report_passes(self):
        self.run_reader()
        r = self.scan()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_scan_needs_an_existing_date(self):
        self.assertEqual(self.scan().returncode, 2)


class Lookback(unittest.TestCase):
    def test_reaches_back_to_the_oldest_baseline_but_not_past_retention(self):
        from types import SimpleNamespace as P
        until = "2026-12-01T00:00:00Z"
        self.assertEqual(lookback_since(until, 28, []), "2026-10-06T00:00:00Z")
        old = P(merged="2026-10-01T00:00:00Z", by="2026-11-19")      # baseline from 09-03
        self.assertEqual(lookback_since(until, 28, [old]), "2026-09-03T00:00:00Z")
        older = P(merged="2026-08-01T00:00:00Z", by="2026-09-01")
        self.assertEqual(lookback_since(until, 28, [older]), "2026-09-02T00:00:00Z")   # until − 90 d


class ReportFixes(unittest.TestCase):
    def issue(self, mid, prior, window):
        from types import SimpleNamespace
        from adw_analyze.metrics import MetricValue
        from adw_analyze.report import issue_md
        win = {m: MetricValue(None, 0, "no data") for m in REGISTRY}
        pri = dict(win)
        win[mid], pri[mid] = MetricValue(*window, "ok"), MetricValue(*prior, "ok")
        run = SimpleNamespace(date=UNTIL, window=("2026-10-22", UNTIL), predictions=[], records={}, win=win, pri=pri)
        return issue_md(run, {})

    def test_one_event_move_is_not_listed(self):
        text = self.issue("outcome.failed_rate.v1", (1 / 387, 387), (0.0, 324))
        self.assertNotIn("outcome.failed_rate.v1", text)
        self.assertIn("- 1 more left out: under 5 events in both windows", text)
        self.assertNotIn("- none\n\nDelete", text)

    def test_twenty_to_forty_events_is_listed(self):
        text = self.issue("outcome.failed_rate.v1", (20 / 400, 400), (40 / 400, 400))
        self.assertIn("outcome.failed_rate.v1", text)
        self.assertNotIn("left out", text)

    def test_the_floor_is_under_5_in_both_windows(self):
        mid = "outcome.failed_rate.v1"
        self.assertNotIn(mid, self.issue(mid, (4 / 400, 400), (3 / 400, 400)))
        self.assertIn(mid, self.issue(mid, (5 / 400, 400), (6 / 400, 400)))
        self.assertIn(mid, self.issue(mid, (2 / 400, 400), (40 / 400, 400)))

    def test_a_count_ratio_is_filtered(self):
        mid = "owner.halts_per_merged_pr.v1"
        self.assertNotIn(mid, self.issue(mid, (2 / 10, 10), (1 / 10, 10)))

    def test_medians_shares_and_dollars_are_not_filtered(self):
        for mid, prior, window in (("cost.usd_per_intent_median.v1", (0.2, 8), (0.5, 8)),
                                   ("owner.wait_share.v1", (0.10, 11), (0.30, 12)),
                                   ("cost.usd_per_merged_pr.v1", (0.30, 10), (0.20, 10)),
                                   ("time.gate_fg_hours_per_merged_pr.v1", (0.1, 15), (0.2, 20))):
            with self.subTest(mid):
                self.assertIn(mid, self.issue(mid, prior, window))

    def test_per1k_events_use_the_thousand_divisor(self):
        mid = "friction.denials_per_1k_calls.v1"
        self.assertNotIn(mid, self.issue(mid, (2.0, 1000), (1.0, 1000)))   # 2 and 1 events
        self.assertIn(mid, self.issue(mid, (20.0, 1000), (40.0, 1000)))


class ReadableTables(Fixture):
    def test_below_minimum_prints_no_data_and_json_keeps_the_value(self):
        self.assertEqual(self.run_reader().returncode, 0)
        mid = "outcome.fix_cycles_per_pr.v1"
        row = next(x for x in self.out("report.md").splitlines() if x.startswith(f"| `{mid}`"))
        self.assertEqual(row, f"| `{mid}` | no data (n 1 < 20) | no data | — | 1 |")
        e = json.loads(self.out("metrics.json"))["metrics"][mid]
        self.assertEqual((e["window"], e["status_window"]), (0.0, "below minimum"))

    def test_the_verdict_table_names_what_the_line_is_for_and_hides_small_samples(self):
        prs = self.gh.data["prs"]
        prs["o/adw"][0]["body"] = ("predicts  outcome.fix_cycles_per_pr.v1 down 30% by 2026-11-20 for "
                                   "commands/adw-build.md §3.4")
        prs["o/app"][0]["body"] = ""   # no contract sha: the PR falls on the after side by its date
        self.gh.set(prs=prs)
        self.assertEqual(self.run_reader().returncode, 0)
        table = self.out("report.md").split("## Verdicts")[1].split("## Delete candidates")[0]
        self.assertIn("| PR | for | metric |", table)
        row = next(x for x in table.splitlines() if x.startswith("| #9 "))
        self.assertIn("| `commands/adw-build.md` §3.4 |", row)
        self.assertIn("no data (n 1 < 20)", row)
        self.assertNotIn("0.00", row)


class SlackText(Fixture):
    def test_at_most_five_lines_ending_in_the_report_url(self):
        self.assertEqual(self.run_reader().returncode, 0)
        lines = self.out("slack.txt").splitlines()
        self.assertEqual(len(lines), 5)
        self.assertIn("Top waste: ", lines[0])
        self.assertTrue(lines[1].startswith("Owner action: "))
        self.assertEqual(lines[2], "Verdicts: none")
        self.assertEqual(lines[3], "Delete candidates: none")
        self.assertEqual(lines[4], f"https://github.com/o/adw-analysis/blob/HEAD/{UNTIL}/report.md")

    def test_owner_action_verdicts_and_candidates_are_named(self):
        from types import SimpleNamespace as N
        from adw_analyze.report import slack_txt
        waste = [{"cause": "tool error: Bash", "events": 9, "hours": None, "owner_action": False},
                 {"cause": "limit compaction", "events": 2, "hours": None, "owner_action": True}]
        preds = [N(key=str(n), pr=n, metric="outcome.fix_cycles_per_pr.v1", for_path="commands/adw-build.md",
                   section=None) for n in range(1, 8)]
        run = N(date=UNTIL, predictions=preds, records={}, report_url="u")
        verdicts = {p.key: {"of_record": True, "verdict": "failed", "confounders": []} for p in preds}
        verdicts["1"]["confounders"] = ["overlaps #8", "environment changed: models"]
        lines = slack_txt(run, verdicts, waste).splitlines()
        self.assertEqual(len(lines), 5)
        self.assertEqual(lines[0], f"ADW analysis {UNTIL}. Top waste: tool error: Bash (9 events)")
        self.assertEqual(lines[1], "Owner action: limit compaction (2 events)")
        self.assertIn("#1 failed", lines[2])
        self.assertIn("+4 more", lines[2])
        self.assertIn("#1 commands/adw-build.md (overlaps #8; environment changed: models)", lines[3])

    def test_no_waste_still_writes_the_message(self):
        from types import SimpleNamespace as N
        from adw_analyze.report import slack_txt
        text = slack_txt(N(date=UNTIL, predictions=[], records={}, report_url="u"), {}, [])
        self.assertEqual(text.splitlines()[:2], [f"ADW analysis {UNTIL}. Top waste: none", "Owner action: none"])

    def test_scan_flags_a_webhook_url_and_not_the_report_link(self):
        link = f"https://github.com/o/adw-analysis/blob/HEAD/{UNTIL}/report.md"
        write_session(self.projects, "-app", "m7", [user_prompt("2026-10-21T08:00:00Z", "see " + link)])
        self.assertEqual(self.run_reader().returncode, 0)
        args = ("--reports", self.reports, "--projects", self.projects, "--scan", "--date", UNTIL)
        r = self.run_cli(*args)
        self.assertEqual(r.returncode, 0, r.stdout)
        with open(os.path.join(self.reports, UNTIL, "slack.txt"), "a") as f:
            f.write("https://hooks.slack.com/" + "services/T000/B000/XXXX\n")
        r = self.run_cli(*args)
        self.assertEqual(r.returncode, 4)
        self.assertRegex(r.stdout, r"slack\.txt:\d+ secret")


class BreakdownsAndSupersededIds(Fixture):
    def test_a_below_minimum_metric_prints_no_breakdown(self):
        self.assertEqual(self.run_reader().returncode, 0)
        report = self.out("report.md")
        m = json.loads(self.out("metrics.json"))["metrics"]
        small = [k for k, v in m.items() if v["breakdown"] and v["status_window"] == "below minimum"]
        self.assertTrue(small)
        for mid in small:
            self.assertNotIn(f"- `{mid}`:", report)
        self.assertIn("- `cost.total_usd.v1`:", report)

    def test_superseded_ids_are_marked_in_the_metrics_table(self):
        self.assertEqual(self.run_reader().returncode, 0)
        rows = {x.split("`")[1]: x for x in self.out("report.md").splitlines() if x.startswith("| `")}
        self.assertIn("(superseded, do not predict)", rows["owner.prompts_per_intent_median.v1"])
        self.assertIn("(superseded, do not predict)", rows["friction.tool_errors_per_1k_calls.v1"])
        self.assertNotIn("superseded", rows["owner.prompts_per_intent_median.v2"])
        self.assertNotIn("superseded", rows["outcome.failed_rate.v1"])


class MetricsJsonMeaning(Fixture):
    def test_every_metric_has_its_meaning(self):
        r = self.run_reader()
        self.assertEqual(r.returncode, 0, r.stderr)
        ms = json.loads(self.out("metrics.json"))["metrics"]
        for mid, m in REGISTRY.items():
            e = ms[mid]
            self.assertEqual((e["definition"], e["kind"], e["min_n"]), (m.definition, m.kind, m.min_n))
        self.assertEqual(ms["cost.total_usd.v1"]["source"], "transcripts")
        self.assertEqual(ms["outcome.failed_rate.v1"]["source"], "github")


if __name__ == "__main__":
    unittest.main()
