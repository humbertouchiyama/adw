# Orchestrator 2.11.0: deterministic fixes — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship PR 1 of the orchestrator-board design: the decide reader fix, fixed pane names, self-closing panes, one watcher per session, the child's address recorded at launch, and the matching contract lines.

**Architecture:** All behaviour changes live in `scripts/adw-orchestrate.py` and `scripts/adw-dispatch.py`, tested with the existing fake-herdr harness in `scripts/test_adw_orchestrate.py` / `scripts/test_adw_dispatch.py`. The prose contract (`commands/adw-orchestrate.md`, `commands/adw-dispatch.md`) is cut to match. No new files except tests' fixtures.

**Tech Stack:** Python 3 stdlib, `unittest`, herdr CLI (faked in tests), GitHub CLI (not touched here).

**Spec:** `docs/specs/2026-12-19-orchestrator-board-design.md` — §5, §6, §8 rows F1, F4, F5, F6, F7, F9; delivery item 1.

## Global Constraints

- Version: `.claude-plugin/plugin.json` `"version": "2.11.0"` (`scripts/check-version-bump.py` fails the PR otherwise).
- The ledger stays append-only; the last row per name wins (`dispatch.update_rows`). Never rewrite rows.
- Exit 4 = "refused, the message names what is the owner's"; exit 1/2 = errors. Keep that split.
- Contract changes follow README "Changing the contract": review with `/reviewing-contract-prs <PR>`.
- Decisions go to `docs/00-design.md` (§17 doc routing); README only if a line the owner types changes (none here).
- F8 (one `dispatched` row) is dropped: the second row is `seen`'s, by design. Task 4 makes `seen` write no row for the recorded address, which removes that row in practice. Record this in the design doc's "Review changes".

## Review Focus

1. A decide reply that mixes `decided`, `ask owner`, `ask knowledge` and an omitted id for the same surface: each id gets its own kind (Task 1 test `test_mixed_reply_kinds`).
2. A `decided` source on a question the decide reply marks `ask owner`: refused, exit 4 (Task 1 test `test_decided_source_refused_for_ask_owner`).
3. A `done` child whose pane is still `working` (its turn has not ended): `watch` does not close it until two idle samples (Task 3 test `test_watch_waits_for_two_idle_samples`).
4. A `done` child with an `until` wait or no `ref`: never closed by `watch` (Task 3 test `test_watch_keeps_waiting_or_resultless_child`).
5. Two `watch` runs for one session, one from an older plugin path: the older one is stopped, a same-version one is refused (Task 5 tests).

---

### Task 1: Decide reader (F1)

**Files:**
- Modify: `scripts/adw-orchestrate.py:313-314` (LINE), `:330-372` (`parse_answers`), `:431-457` (`open_questions`), `:519-560` (`cmd_answer`)
- Modify: `scripts/adw-gate.py:104-112` (`decided` gains the TAG form `Q12 (tag) |`, shared)
- Test: `scripts/test_adw_orchestrate.py` (new class `TestDecideReader`), `scripts/test_adw_gate.py`

**Interfaces:**
- Produces: `open_questions(lines, reply) -> dict[str, str]` with values `"decided" | "owner" | "ask" | "undecided"`. `"owner"` = the reply says `ask`, `ask owner` or `ask knowledge`. `"ask"` = the reply omits the id. `"decided"` = a `Q<n> | decided: …` line and no ask line for it.
- Produces: answer source `decided` (LINE accepts `| decided`).
- Consumes: `adw-gate.decided(reply) -> (set done, set ask)` via the existing `gate` import.

- [ ] **Step 1: Write the failing tests** in `TestDecideReader` (surface with `needs you  3`, rows Q1–Q3; use the existing `answer()` helper shape):

```python
def test_decided_question_answered_by_decided_source(self):
    # decide: Q1 | decided: close it ; answers: Q1: close | decided
    self.ok(*self.answer("Q1: close | decided\nQ2: x | owner \"yes\"\nQ3: y | owner \"yes\"\nverb: approve | default\n",
                         decide="Q1 | decided: close it\nQ2 | ask owner\nQ3 | ask knowledge\n"))

def test_ask_knowledge_needs_the_owner(self):
    self.refused(4, "Q3 is the owner's", *self.answer("Q1: close | decided\nQ2: x | owner \"yes\"\nQ3: y | default\nverb: approve | default\n",
                 decide="Q1 | decided: close it\nQ2 | ask owner\nQ3 | ask knowledge\n"))

def test_decided_source_refused_for_ask_owner(self):
    self.refused(4, "Q2", *self.answer("Q1: close | decided\nQ2: x | decided\nQ3: y | owner \"yes\"\nverb: approve | default\n",
                 decide="Q1 | decided: close it\nQ2 | ask owner\nQ3 | ask knowledge\n"))

def test_mixed_reply_kinds(self):
    # load the module with importlib (as test_adw_gate loads adw-gate.py) and call it directly
    lines = orch.gate.surface_lines("needs you  4\n  Q1 — a\n  Q2 — b\n  Q3 — c\n  Q4 — d\n")
    kinds = orch.open_questions(lines, "Q1 | decided: yes\nQ2 | ask owner\nQ3 | ask knowledge\n")
    self.assertEqual(kinds, {"Q1": "decided", "Q2": "owner", "Q3": "owner", "Q4": "ask"})

def test_round6_files_pass(self):
    # the real 2026-12-19 round 6 shape: tags "Q29 (u21, PR #41) —", decide "Q29 | decided: close it, …"
    self.ok(*self.answer("Q29: close | decided\nQ30: close | decided\nverb: approve | default\n", surface=ROUND6, decide=ROUND6_DECIDE))
```

`ROUND6` / `ROUND6_DECIDE`: module constants built by hand in that shape (no project data).

- [ ] **Step 2: Run them, expect FAIL**

Run: `cd scripts && python3 -m unittest -v test_adw_orchestrate.TestDecideReader`
Expected: `test_decided_question_answered_by_decided_source` and `test_round6_files_pass` fail ("quotes neither the owner"), `test_ask_knowledge_needs_the_owner` fails (exit 0).

- [ ] **Step 3: Implement.** `open_questions` builds kinds from `gate.decided(reply)` plus its own `ask (owner|knowledge)?` scan (keep the TAG form). `cmd_answer`: `"decided"` accepts sources `decided` and `owner`; `"owner"` accepts only `owner`; `"ask"` accepts `owner` or `delegated`; source `decided` on any non-`decided` question → `die("refused: <Q> is not decided by the decide reply: the source decided does not answer it", 4)`. Update the docstring and the stale "Only a line that says knowledge leaves the owner out" comment.

- [ ] **Step 4: Run the whole suite**

Run: `cd scripts && python3 -m unittest -v test_adw_orchestrate test_adw_gate`
Expected: all PASS (fix older tests that relied on `ask knowledge` passing with `default`: they now quote the owner).

- [ ] **Step 5: Commit** `git commit -m "fix(orchestrate): decided lines answer, ask knowledge is the owner's (F1)"`

---

### Task 2: Fixed pane names (§5)

**Files:**
- Modify: `scripts/adw-orchestrate.py:581-609` (delete `pane_title`), `:670-673` (`cmd_signal`), `TITLE_MAX` line 52
- Test: `scripts/test_adw_orchestrate.py` (existing signal tests)

**Interfaces:** `cmd_signal` output unchanged (`signalled`, `cleared`, `not shown again`, `recorded no key`).

- [ ] **Step 1: Write the failing test** `test_signal_never_retitles_the_pane`: after `signal kid --text "kid Q1"` and `signal kid --clear`, `self.herdr_calls()` holds no call starting `["pane", "report-metadata"]`.
- [ ] **Step 2: Run, expect FAIL** (`cd scripts && python3 -m unittest -v test_adw_orchestrate -k retitle`).
- [ ] **Step 3: Delete the `report-metadata` call, `pane_title`, `TITLE_MAX`; delete or rewrite tests that asserted titles.** `--clear` still prints `cleared`.
- [ ] **Step 4: Run the suite, expect PASS.**
- [ ] **Step 5: Commit** `fix(orchestrate): signal keeps the pane's name`

---

### Task 3: `watch` closes finished panes and keeps looping (§6)

**Files:**
- Modify: `scripts/adw-orchestrate.py:681-698` (extract `close_child`), `:726-772` (`cmd_watch`)
- Test: `scripts/test_adw_orchestrate.py` (class with `closes()` helper, ~line 650)

**Interfaces:**
- Produces: `close_child(name: str, row: dict, wait: float, interval: float) -> str` — returns `"closed <name> (<pane>)"`, raises `SystemExit(4)` via `die` with today's `kept: …` messages. `cmd_close` becomes a thin caller.
- Produces: `watch` prints `closed <name>` lines and does **not** return on them.

- [ ] **Step 1: Write the failing tests:**

```python
def test_watch_closes_a_done_child_and_goes_on(self):
    # kid: status done, ref "PR 1"; other: dispatched, states other=["working","blocked","blocked"]
    # kid states ["idle","idle"]; expect stdout has "closed kid" then "blocked other"; one pane close for kid's pane;
    # last ledger row of kid has status "closed"
def test_watch_waits_for_two_idle_samples(self):
    # kid done, states ["working","idle","idle"]: no close after the first sample
def test_watch_keeps_waiting_or_resultless_child(self):
    # kid done with until="Org/App#3" -> not closed; kid2 done with ref "" -> not closed
def test_watch_with_only_done_children_is_not_quiet_until_closed(self):
    # only kid, done; states ["idle","idle"]; output "closed kid" then "quiet"
```

Use `--interval 0 --confirm 0 --timeout 5` so tests do not sleep.

- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement.** In the loop, `closable = {n: r for n, r in rows.items() if r.get("status") == "done" and r.get("ref") and not r.get("until")}`; count them as live for the `quiet` test; per closable child track two idle/done samples (reuse the `since` pattern, its own dict); on the second sample call `close_child(name, row, wait=0, interval=0)`, print its line with `flush=True`, and continue. A `kept:` refusal is printed once per child as `kept <name>: <why>` and not retried.
- [ ] **Step 4: Run the suite, expect PASS.**
- [ ] **Step 5: Commit** `feat(orchestrate): watch closes finished panes itself`

---

### Task 4: `launch` records the child's address (F6)

**Files:**
- Modify: `scripts/adw-dispatch.py:197-301` (`cmd_launch`), new helper `child_address(shell_pid: int) -> str | None`
- Modify: `scripts/adw-orchestrate.py:301-308` (`cmd_seen` accepts the same address again silently: `{name} {address} (already recorded)`)
- Test: `scripts/test_adw_dispatch.py`

**Interfaces:**
- Produces: the launch row gets `child_address: "uds:/tmp/cc-socks/<pid>.sock"` when found, else no key (today's `seen` route stays the fallback).
- `child_address` walks descendants of `process-info.shell_pid` breadth-first (`ps -A -o pid=,ppid=` once, parsed into a map) and returns the first with `os.path.exists(f"{SOCKS}/{pid}.sock")`. `SOCKS` comes from env `ADW_SOCKS_DIR`, default `/tmp/cc-socks` (same constant as adw-orchestrate.py; tests set the env var).

- [ ] **Step 1: Write the failing tests:** `test_launch_records_the_child_socket` (fake herdr `process-info` returns shell_pid 100; fake `ps` on PATH prints `100 1\n101 100\n102 101`; socket file `102.sock` in a temp `ADW_SOCKS_DIR`; the ledger row has `child_address` `uds:<tmp>/102.sock`), and `test_launch_without_a_socket_records_none`.
- [ ] **Step 2: Run, expect FAIL** (`cd scripts && python3 -m unittest -v test_adw_dispatch -k socket`).
- [ ] **Step 3: Implement** after the `agent rename` succeeds and before `append_row(row)`. Retry for up to 10 s (the socket appears after start).
- [ ] **Step 4: Run both suites, expect PASS.**
- [ ] **Step 5: Commit** `feat(dispatch): launch records the child's messaging address`

---

### Task 5: One watcher per session (F7)

**Files:**
- Modify: `scripts/adw-orchestrate.py` `cmd_watch` start, new `other_watchers(address) -> list[tuple[int, str]]`
- Test: `scripts/test_adw_orchestrate.py`

**Interfaces:**
- `other_watchers(address)` lists `(pid, script_path)` for processes whose command line runs `adw-orchestrate.py watch` (from `ps -A -o pid=,command=`), excluding this pid, whose `own_address(pid)` equals `address`.
- On start: a watcher with the same `script_path` as this one → `die(f"a watch already runs for this session (pid {pid})", 4)`. A watcher with another `script_path` (an older plugin version) → `os.kill(pid, SIGTERM)`, print `stopped an older watch (pid {pid}, {path})`, go on.

- [ ] **Step 1: Write the failing tests** `test_second_watch_is_refused` and `test_older_version_watch_is_stopped`, with a fake `ps` on PATH and `own_address` resolved through socket files in `ADW_SOCKS_DIR` (spawn a real `sleep 30` child to receive SIGTERM; assert it exits).
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run the suite, expect PASS.**
- [ ] **Step 5: Commit** `feat(orchestrate): one watch per session; an older one is stopped`

---

### Task 6: Contract, design notes, version (F4, F5, F9, §5, §6, F6, F7)

**Files:**
- Modify: `commands/adw-orchestrate.md` §3, §4, §5, §6, §7
- Modify: `commands/adw-dispatch.md` §6 (ListAgents check)
- Modify: `docs/00-design.md` (one decision entry per change), `docs/specs/2026-12-19-orchestrator-board-design.md` (F8 dropped)
- Modify: `.claude-plugin/plugin.json` → `2.11.0`

- [ ] **Step 1: Edit the contract.**
  - §3: `seen` still runs on a `ready` report as the `from` check, and writes no row when the `from` equals the ledger's `child_address`. Subscribe once per child per report (F5). An idle notice with nothing new: reply `—` and nothing else (F5).
  - §4: delete the **Draft** paragraph (F9). Answers file example gains `Q3: <answer> | decided`. Rule 8 reads: "A question the decide reply marks `ask`, `ask owner` or `ask knowledge` is the owner's. One it marks `decided` is yours: source `decided`. One it does not list is the owner's unless delegated." Add F4: "Never tell a child to leave decide.txt empty or to skip the decide pass; the only message about it is `adw orchestrator: run the decide pass, round <N>`."
  - §5: `signal` no longer titles the pane; remove the sentence "titles the pane with it (`Q2 Delete the log table?`), so the owner can pick the pane out of a list" and "the pane title keeps it in view".
  - §6: `watch` also closes finished children and prints `closed <name>`; it refuses a second watch and stops an older one.
  - §7: "`watch` closes a `done` child whose last row is its own `finish`. Run `close` only when the owner tells you to close that child."
  - adw-dispatch.md §6: an orchestrator (a launch with `--orchestrator`) skips the ListAgents check; the child's `ready` report proves the route.
- [ ] **Step 2: Bump the version; add `docs/00-design.md` entries; edit the design doc's Review changes and table row F8 ("dropped: the second row is `seen`'s; F6 removes the turn").**
- [ ] **Step 3: Run all checks**

Run: `cd scripts && python3 -m unittest discover -p 'test_*.py' && cd .. && python3 scripts/check-version-bump.py origin/main HEAD`
Expected: all tests OK; `version 2.10.0 → 2.11.0` line, exit 0.

- [ ] **Step 4: Commit** `docs(orchestrate): contract for 2.11.0`; push the branch, open the PR, run `/reviewing-contract-prs <PR>`.

---

## Plans 2–4

Each is written when the PR before it merges, from the same design, so it starts from merged code:
- `docs/plans/…-orchestrator-2.12.0.md` — items store, `ingest`, `#id` grants (with the queued and Remote Control hook test first), F2, board, production list, F3.
- `…-2.13.0.md` — `feature open`, generalised `--sub`, every-hit hold 4, owner holds as hard stops, briefs without "do not merge".
- `…-2.14.0.md` — `--clear`, `feature finish`, carried-answers owner rule.
> Built as `docs/adw/plans/2026-12-19-orch-deterministic-fixes-01-fixes.md`, which lists its changes to this plan.
