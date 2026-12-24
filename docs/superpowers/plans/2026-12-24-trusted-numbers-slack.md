# Trusted numbers and Slack Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax.

**Goal:** Piece 1 of the spec: reachable verdicts, trusted numbers, a ranked waste table, a Slack message.

**Architecture:** Changes stay inside `scripts/adw_analyze/` and `scripts/adw-analyze-weekly.sh`. No new module except where a task says.

**Tech Stack:** Python 3 stdlib, bash, `unittest` (`cd scripts && python3 -m unittest test_adw_analyze*`).

**Spec:** `docs/specs/2026-12-24-adw-loop-proposes-design.md`

## Global Constraints

- Public repo: no report value, spend, app-repo name or PR number, local path or webhook in any file or commit.
- A changed definition is a new id (`version=2`); the v1 id stays registered.
- Output carries counts, ids and enum-shaped keys only; never transcript text.
- Tests never reach the real webhook, `gh` or `claude`.

## Review Focus

- A report committed before this change (no `confounders`, no `environment`) is still read without error.
- A transcript record with a missing `version`, `message` or `permissionDecision` is counted, not crashed on.
- No webhook file: the run succeeds and logs one line.
- A first run with no previous report prints no environment changes, not "everything changed".
- A waste table with no events prints "None.", and Slack still sends.

---

### Task 1: Reachable verdicts (merge before the next scheduled run)

**Files:** `verdicts.py`, `report.py`; tests `test_adw_analyze_verdicts.py`
**Produces:** `Verdict.confounders: list[str]`; `metrics.json` verdict entries carry `confounders`.

- [ ] Change `test_confounded_by_overlap` and `test_confounded_by_watch_path` to expect `worked`/`failed` with `confounders == ["overlaps #N"]` / `["watch path changed in app"]`.
- [ ] Add `test_lines_of_one_pr_do_not_confound` (two predictions, same `pr`, same metric: `confounders == []`).
- [ ] Run, see them fail.
- [ ] `overlapping(p, others, start) -> list[Prediction]`, skipping `o.pr == p.pr`; `judge` collects all causes into `confounders` and judges. `confounded` is no longer produced; old records still print.
- [ ] Report note and each delete candidate list the confounders. Run, pass, commit.

### Task 2: Denial causes, tool errors, record types

**Files:** `transcripts.py`, `metrics.py`; tests `test_adw_analyze_transcripts.py`, `test_adw_analyze_metrics.py`
**Produces:** denial sources `hook_rewrite`, `hook_rewrite_collateral`; `friction.tool_errors_per_1k_calls.v2`.

- [ ] Take the two marker substrings from a real denied result (a hook changed the call's input; another call in the same response was changed). Copy only the harness's fixed words.
- [ ] Tests: each marker maps to its source before `classifier_no_verdict`; an errored result with a denial source is not in the v2 errors; `call-started`, `session-owner`, `data-flow-records`, `data-flow-incomplete`, `api-request-route`, `derived-from`, `frame-link`, `continued-in` are not unknown; an unknown type with `message` or `usage` is counted in `unknown_types` under `"<type>-with-usage"`.
- [ ] Add `SessionFacts.tool_errors_only: Counter` (errors that are not denials) for v2. Pass, commit.

### Task 3: Environment changes

**Files:** `transcripts.py`, `report.py`, `cli.py`; tests `test_adw_analyze.py`
**Produces:** `metrics.json["environment"] = {"cc_versions": [...], "models": [...], "settings_hash": str | null}`.

- [ ] Tests: versions come from records' `version` (shape `\d+\.\d+\.\d+`), models from usage; `settings_hash` hashes only the `autoCompactWindow`, `model`, `hooks`, `modelOverrides` keys and the `env` entries whose name matches `COMPACT|MODEL` in the file given by `--settings` (default `~/.claude/settings.json`); a missing file gives null.
- [ ] Report section "Environment changes": compares with the newest committed report that has the key; "None." otherwise. Pass, commit.

### Task 4: Intent metrics v2

**Files:** `facts.py`, `metrics.py`, `verdicts.py`, `report.py`; tests `test_adw_analyze_metrics.py`
**Produces:** `Slice.cohort(age_days: int = 14) -> list[Intent]`; ids `owner.wait_hours_per_intent_median.v2`, `owner.prompts_per_intent_median.v2`, `time.intent_lead_hours_median.v2`, `cost.usd_per_intent_median.v2`, and `outcome.intents_finished_share.v1`.

- [ ] Tests: cohort = intents that STARTED in the slice, at least `age_days` before `until`, with a main session; finished = a merged PR to the repo's base within `age_days`; an unfinished intent is not dropped (lead counts as `age_days`, the other medians use its value so far); the finished-share breakdown counts `no_session`.
- [ ] A line `adw-dispatch.py` types into a pane is not a human prompt (read its marker from `scripts/adw-dispatch.py`; test it).
- [ ] A verdict whose metric has a v2 gets the confounder `v1 definition is biased`. Pass, commit.

### Task 5: Ranked waste table

**Files:** `metrics.py`, `report.py`; tests `test_adw_analyze.py`
**Produces:** `waste(sl) -> list[dict]` with keys `cause, events, hours, owner_action: bool`, sorted by `events` descending; `metrics.json["waste"]`.

- [ ] Causes: each denial source (`owner_action` true for `hook_rewrite*` and `classifier_no_verdict`), tool errors by tool (v2), limit compactions (`owner_action` true), foreground gate hours by gate (`hours` set), auto-merge holds by condition.
- [ ] Test ordering and the empty case. Report section "## Waste, ranked" above "## Metrics". Pass, commit.

### Task 6: Readable tables

**Files:** `report.py`; tests `test_adw_analyze.py`

- [ ] Tests: a `below minimum` cell prints `no data (n K < M)`; the value stays in `metrics.json`; the verdict table has a `for` column with path and `§section`. Pass, commit.

### Task 7: Slack message

**Files:** `report.py`, `scan.py`, `adw-analyze-weekly.sh`, `.claude/skills/adw-analyze/SKILL.md`, `README.md`; tests `test_adw_analyze_weekly.py`, `test_adw_analyze.py`
**Produces:** `<date>/slack.txt` written by `write_outputs`; variable `ADW_SLACK_WEBHOOK_FILE` (default `$HOME/.config/adw/slack-webhook`).

- [ ] Tests: `slack.txt` has at most 5 lines (top waste cause, first owner action, verdicts reached, delete candidates, report URL); `SECRETS` matches a `hooks.slack.com/services/` URL; after the push the file is posted byte for byte with a stubbed `curl`; a failed or missing webhook does not fail the run; the URL is not in `curl`'s arguments (use `--config -`); a dry run posts nothing; the failure post is `ADW analysis <date> failed at <step>` only.
- [ ] Implement with `curl --fail --silent --max-time 20`, JSON built with `json.dumps`. `--install` passes the variable into the plist.
- [ ] README: how to create the webhook and put it in the file, mode 600. Pass, commit.

## Outside this repo (the main session does these)

- Add the e2e walk transcript glob to the private `sources.json`.
- Add the Slack post to the reports repo's stale-report workflow, with an Actions secret.
