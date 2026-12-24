# The loop proposes, not only grades

Status: draft, awaiting the owner's approval. Date: 2026-12-24.
Extends `2026-10-27-adw-self-improving-loop-design.md`.

## Intent

The weekly loop judges fixes already shipped. The owner wants it to make the pipeline
self-improving, and to see what it finds.

## Pieces, in order

Each gets its own plan. This document designs piece 1 and records the decisions for 2 and 3.

1. **Trusted numbers and a Slack message.**
2. **The loop opens PRs.** It picks the biggest waste or failure, opens a fix PR with a `predicts`
   line, and opens a removal PR for a failed verdict. The owner merges.
3. **Research scout.** Searches the web, mostly for answers to the biggest measured problem, filters,
   and suggests the top 3 valid ideas, including ways the owner works. It only writes suggestions.

## Decisions (owner, 2026-12-24)

- The loop opens PRs and never merges them. The 2026-10-27 non-goal stays.
- The scout is problem-driven and returns at most 3 filtered ideas.

## Piece 1

### Numbers

A number piece 2 cannot trust becomes a wrong PR, so these come first:

- Compaction kinds: check `idle` against `limit` on current transcripts and fix the classifier.
- Unknown record types: find out whether a transcript format change hides or doubles records.
- Denials with no classifier verdict: confirm they are real denials, not a matched marker in other text.
- Intent medians: only finished intents count, so a short "after" span holds only fast ones. Compare
  intents of the same maximum age on both sides.
- A sample below `min_n` prints `no data`, not a value.
- Verdict rows carry their `for` file and section, so two rows are never identical.

A changed definition gets a new versioned metric id, as today.

### Slack message

After the report is committed, the weekly script posts five lines or fewer: verdicts reached, delete
candidates, the biggest movers, and the report link. A failed run posts the failed step. A failed
post never fails the run. It passes the same leak scan as the report.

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
