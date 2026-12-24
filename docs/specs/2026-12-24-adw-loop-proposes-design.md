# The loop proposes, not only grades

Status: revised after a critical review; the owner said to proceed. Date: 2026-12-24.
Extends `2026-10-27-adw-self-improving-loop-design.md`.

## Intent

The weekly loop judges fixes already shipped. The owner wants it to make the pipeline
self-improving, and to see what it finds.

## Pieces, in order

Each gets its own plan. This document designs piece 1 and records the decisions for 2 and 3.

1. **Trusted numbers and a Slack message.**
2. **The loop opens PRs.** It picks the biggest waste or failure, opens a fix PR with a `predicts`
   line, and opens a removal PR for a failed verdict. The owner merges. A cause outside this repo
   (the owner's machine or settings) becomes an owner action, not a PR.
3. **Research scout.** Searches the web, mostly for answers to the biggest measured problem, filters,
   and suggests the top 3 valid ideas, including ways the owner works. It only writes suggestions.

## Decisions (owner, 2026-12-24)

- The loop opens PRs and never merges them. The 2026-10-27 non-goal stays.
- The scout is problem-driven and returns at most 3 filtered ideas.

## Piece 1

### Verdicts must be reachable

As built, lines that overlap each other or a watch-path change are all `confounded`, so nothing can
ever reach `failed`.

- Lines of one PR do not confound each other.
- Overlap and watch-path changes no longer erase the result: the verdict is `worked` or `failed`, with
  a `confounders` list. The owner decides on removal. This replaces §5.3's `confounded` verdict.
- Piece 2 opens no PR on a metric and repo that already has a live prediction.

### Numbers

- Denials with no classifier verdict are real: a hook changed the input after the permission review.
  Split them by cause (hook rewrite, and its collateral calls).
- The compaction classifier is correct. The missing part is environment change: record the harness
  versions, models and a hash of the compaction and hook settings per window, and list changes in the report.
  A verdict gets an `environment changed` confounder when the models seen in the after span differ
  from those in the baseline span, or the settings hash differs from the previous report's.
- Intent metrics, as new versioned ids: cohort by intent start; finished means a merged PR to the base
  branch; an unfinished intent counts as above the age limit; intents with no main session are
  excluded and counted (an intent exists only once it opened a PR); lines typed by dispatch are not
  human prompts. A verdict on an old id is
  printed as biased.
- Tool errors exclude denials (new id).
- Known record types are added; an unknown type that carries usage or a message still alarms.
- E2E walk sessions join the sources.
- The report ranks waste by cause (events and hours or cost), so piece 2 has something to pick from.
- A sample below `min_n` is not printed beside a baseline; `metrics.json` keeps it.
- Verdict rows carry their `for` file and section.

### Slack message

The script writes `slack.txt` (five lines or fewer: top waste, any owner action, verdicts, delete
candidates, report link) into the dated folder before the final leak scan, and posts it byte for byte
after the push, to the owner only. A failure post is static text: date and step name. A failed or
hung post is logged and never fails the run. The webhook URL is in a mode-600 file, never in argv,
and the leak scan matches webhook URLs. Tests cannot reach the real webhook. The reports repo's
dead-man check posts to Slack too. The GitHub issue stays.

**Approaches**

- **Incoming webhook (picked).** One `curl`, no model. The owner creates the webhook once; the URL
  lives in a local file outside both repos.
- `claude -p` with the Slack connector. No setup, but a model and a connector inside an unattended
  job, which can fail silently.
- Watch the reports repo. No code, but it is not a message and the owner asked for Slack.

## Non-goals

- Self-merging, or editing the contract without a PR.
- Report numbers, spend or app-repo details in this public repo, including in piece 2's PR bodies.

## Left to the builder

The message wording, the webhook file path, and how each number defect is fixed once its cause is found.
