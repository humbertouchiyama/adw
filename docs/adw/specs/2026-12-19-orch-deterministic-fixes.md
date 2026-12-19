```yaml
unit: u1
intent: orch-deterministic-fixes
depth: D3
packaging: independent
after: []
verify: python3 -m unittest discover -s scripts -p 'test_*.py' && grep -q 'class TestDecideReader' scripts/test_adw_orchestrate.py && grep -q 'def test_mixed_reply_kinds' scripts/test_adw_orchestrate.py && grep -q 'def test_signal_never_retitles_the_pane' scripts/test_adw_orchestrate.py && grep -q 'def test_watch_closes_a_done_child_and_goes_on' scripts/test_adw_orchestrate.py && grep -q 'def test_launch_records_the_child_socket' scripts/test_adw_dispatch.py && grep -q 'def test_older_version_watch_is_stopped' scripts/test_adw_orchestrate.py && grep -q 'already <pid>' commands/adw-orchestrate.md && grep -q 'skips this check' commands/adw-dispatch.md && grep -q 'only the owner answers either' commands/adw-init.md && grep -q '"version": "2.11.0"' .claude-plugin/plugin.json
merge: hold
```
designs:
- docs/specs/2026-12-19-orchestrator-board-design.md

# Orchestrator 2.11.0: deterministic fixes

Delivery item 1 of the orchestrator-board design: F1, F4–F7, F9, §5 (no pane retitle), §6 (watch closes
finished panes). F8 is dropped (below). Built from `docs/plans/2026-12-19-orchestrator-2.11.0.md`, changed
only where a hazard or the code shows it wrong (plan, "Changes to the 2.11.0 plan").

## Answers

- **Q1** — publish the design and plan docs in the PR: **yes**, with app and feature names, the sample
  board's product questions, PR numbers of other repos and the feature-naming local path replaced by
  neutral words.

## Problem

1. **Decide reader (F1).** `open_questions` (`scripts/adw-orchestrate.py:431`) reads only `ask` lines.
   A question the decide reply marks `decided:` falls to kind `ask`, so `answer` refuses the orchestrator's
   own answer ("quotes neither the owner nor the owner's delegation"); and `ask knowledge` lets any source
   (`repo`, `default`) answer, though the design makes it the owner's. Root cause: the reader has no
   `decided` kind and no `decided` source (`LINE`, line 313), and `adw-gate.decided()` (`adw-gate.py:104`),
   which does read `decided:`, misses the tag form `Q1 (u4) | decided: …` (its `\W*` cannot skip `(u4)`).
   Evidence: 2026-12-19 round 6 of a run had only `Q<n> (tag) | decided:` rows and was refused.
2. **Pane names change (§5).** `cmd_signal` (line 670) calls `pane report-metadata --title`; the owner
   identifies panes by name.
3. **Finished panes stay open (§6).** Only an orchestrator turn runs `close`. `watch` counts only
   `dispatched|blocked|answered` children as running.
4. **Two watchers (F7).** Nothing stops a second `watch` for the same session, or one left by an older
   plugin version or by the session before `/clear`; both wake the orchestrator.
5. **An extra row per child (F6).** The child's address is recorded only by `seen`, on the first report,
   and `adw-dispatch.md` §6 asks the orchestrator for a ListAgents check.
6. **Contract drift (F4, F5, F9).** §4 keeps a draft agent whose checks the scripts now make; §3 lets a
   subscription be made twice for one report and ends an idle notice with no text; nothing forbids telling
   a child to leave decide.txt empty. `adw-init.md` Phase 2 says the ask kind tells an orchestrator who may
   answer, which is false after F1.

## Design

Chosen: the approved design's PR 1, as the plan cuts it, all script-checked:
- one decide reader, `adw-gate.decided()`, gains the tag form and is the only reader `answer` uses;
- `watch` closes a `done` child through a shared `close_child` that returns instead of exiting, and only
  a child whose **last ledger row is its own `finish`**: `finish` writes `finished`, and every orchestrator
  write (`record()`: answer, wait, a released wait, a `kept`) drops it. A child that waits again after
  `done` (an answer, a merge word, a restart after `ready`) is never closed by `watch`;
- one watcher per session through a **pid file per session address** (the design's F7 row), plus one `ps`
  pass at start for unrecorded watchers of this address (a 2.10.0 watch records nothing). A plain `ps`
  scan alone matched the watcher's `zsh -c` wrapper (H3), stopped newer watchers too (H4), and could not
  tell a watch left from before `/clear`;
- `launch` finds the child's socket from the pane's shell pid. `launch` prints only the pane id, so `seen`
  still runs on the first report: it is the `from` check, and writes no row when the address matches.

Rejected: a second, orchestrate-only `ask` scan beside `gate.decided()` (two readers drift); exit 4 for
the second-watch refusal (contract §4 makes exit 4 the owner's, H5) — it prints `already <pid>`, exit 0;
F8 as a ledger change (the second `dispatched` row is `seen`'s, and F6 removes that row).

## Change

- `adw-gate.py`: `TAG` moves here; `decided()` accepts `Q<n> (tag) | …`. adw-init's skip test changes
  with it: a reply of `Q1 (u4) | decided: …` lines now skips the gate where it waited (H7).
- `adw-orchestrate.py`: kinds `decided|owner|ask|undecided`; new source `decided`; `repo` and `default`
  answer no question (verb lines keep `default`) (H6); `pane_title`, `TITLE_MAX` and the
  `report-metadata` call go; `close_child`; `watch` closes; one watcher per session; `record()` drops
  `finished`; `seen` writes no row for the recorded address and refuses another.
- `adw-dispatch.py`: `finish` writes `finished`; `child_address(shell_pid)`; an orchestrated launch
  records `child_address`.
- Contract: `adw-orchestrate.md` §3–§7, `adw-dispatch.md` §6, `adw-init.md` Phase 2 (H1). Design log
  `docs/00-design.md`; version 2.11.0; the design and plan docs, neutralised (Q1).

## Acceptance criteria

- **AC 1** A decide reply mixing `decided:`, `ask owner`, `ask knowledge` and an omitted id gives each
  id its own kind: `decided`, `owner`, `owner`, `ask` (`TestDecideReader.test_mixed_reply_kinds`).
- **AC 2** A question marked `decided` is answered by source `decided` (or an owner quote); an
  `ask knowledge` question needs the owner's quote; source `decided` on any other question is refused,
  exit 4; `repo` and `default` on a `Q` line are refused, exit 4; an empty decide reply still gives the
  `decide.txt is empty` refusal first.
- **AC 3** A hand-built round-6-shaped surface (tagged rows `Q29 (u21, PR #41) —`, all `decided`) passes.
- **AC 4** `adw-gate.py skip` reads `Q1 (u4) | decided: …` as decided and `Q1 (u4) | ask owner` as ask.
- **AC 5** `signal` and `signal --clear` make no `pane report-metadata` call; outputs are unchanged.
- **AC 6** `watch` closes a `done` child with a `ref`, no `until` and a last row written by `finish`,
  after two idle samples; prints `closed <name>`, writes `closed`, and goes on to report another child.
  It never closes a child with `until`, with no `ref`, after one idle sample, after an `answer` or a
  released wait (no `finish` since), with an escalation `signal` recorded since its last answer, or whose
  `surface.txt` is newer than its `finish`. A `kept` refusal, a pane herdr no longer knows, or a failed
  `pane close` prints `kept <name>: …` once, records it, and does not end the watch.
- **AC 7** A `done` child whose agent herdr no longer knows is not live: `watch --timeout 600` with no
  other child prints `quiet` within 5 seconds (H2).
- **AC 8** A second `watch` from the same session and script path prints `already <pid>`, exit 0, and
  leaves the first running; one recorded from another script path or another session is stopped
  (`stopped an older watch (pid <n>, <why>)`) and the new one runs; an unrecorded watch of this address
  is stopped; a dead or reused pid is ignored. A process counts as a watch only when its argv[0] basename
  starts with `python` (any case, so `…/Python.app/Contents/MacOS/Python` counts) and its arguments hold
  `adw-orchestrate.py` then `watch`.
- **AC 9** An orchestrated `launch` writes `child_address: uds:<socks>/<pid>.sock` for the first
  descendant of the pane's shell with a socket, running `ps` again on each try for up to 10 s (tested
  with a `ps` that prints nothing on its first call); none found, no key; a launch without
  `--orchestrator` never looks.
- **AC 10** `seen` with the recorded address prints `(already recorded)` and writes no row; with
  another address when one is recorded, exit 4.
- **AC 11** The contract says: `decided` source and rule 8 (§4); the `delegated` paragraph also excludes
  `ask knowledge` and `decided` rows; the new answers-file refusals are fixed and sent again, not
  escalated; no Draft paragraph (F9); the decide-pass message as the only one about decide.txt (F4); one
  subscription per report and `—` for an idle notice with nothing new (F5); `seen` still runs on the first
  report as the `from` check (§3); no pane title (§5); `closed`/`kept`/`already` lines and when a watch
  runs again (§6, §7); no ListAgents check for an orchestrated launch; adw-init Phase 2 without the "who
  may answer" sentence. Each clause has a required or forbidden string (plan Task 7).
- **AC 12** `.claude-plugin/plugin.json` is 2.11.0; `docs/00-design.md` has the 2.11.0 entry. The design
  and plan docs, as Task 1 commits them, differ from `design/orchestrator-board` only in the lines it
  replaces and the note it appends (Task 7 then edits the design's F8 row), and a case-insensitive grep for the words only those replaced lines held, built at run time
  and written to no committed file, finds nothing.
- **AC 13** `check-anchors.py`, `check-version-bump.py` and the whole test suite pass against
  `origin/main`; the PR body carries README's `predicts` lines.
- **AC 14** Merge word paths: a `verb:` line with source `decided` exits 4; every merge-word test and
  `test_adw_merge_gate.py` pass unchanged in behaviour; `watch` never closes a `done` child that waits for
  the owner's merge word (a `merge <PR>` signal since its last answer, or a newer `surface.txt`).

## Known gaps

The tests fake herdr and processes: a real pane close is not tested. Panes renamed before 2.11.0 keep
their title (H10). A child whose `finish` ran from a pre-2.11.0 copy of `adw-dispatch.py` has no
`finished` mark, so `watch` never closes it: run `close` by hand. Open PR #70 touches the same version
and design files: the second to merge rebases.
