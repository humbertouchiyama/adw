# Orchestrator 2.11.0: deterministic fixes — Implementation Plan

> **Executed by:** /adw:build §3.1 implementer.

**Goal:** Ship PR 1 of the orchestrator-board design: the decide reader fix, fixed pane names, self-closing panes, one watcher per session, the child's address recorded at launch, and the matching contract lines.

**Architecture:** Behaviour lives in `scripts/adw-orchestrate.py`, `scripts/adw-dispatch.py` and `scripts/adw-gate.py`, tested with the fake-herdr harnesses in `scripts/test_adw_orchestrate.py`, `scripts/test_adw_dispatch.py` and `scripts/test_adw_gate.py`. The prose contract (`commands/adw-orchestrate.md`, `commands/adw-dispatch.md`, `commands/adw-init.md`) is cut to match. Built from `docs/plans/2026-12-19-orchestrator-2.11.0.md`; its changes are listed at the end.

**Tech Stack:** Python 3 stdlib, `unittest`, herdr CLI (faked in tests).

**Spec:** `docs/adw/specs/2026-12-19-orch-deterministic-fixes.md` (design: `docs/specs/2026-12-19-orchestrator-board-design.md` §5, §6, §8, delivery item 1).

## Global Constraints

- The branch forks `origin/main` (2.10.0). `.claude-plugin/plugin.json` `"version": "2.11.0"`.
- The ledger stays append-only; the last row per name wins (`dispatch.update_rows`).
- Exit 4 = refused, the message names what is the owner's; exit 1/2 = errors. `watch` keeps its stdout-line protocol.
- The repo is public: no app name, no local path, no other repo's PR number in any file or the PR body.
- Never cherry-pick or push the local `design/orchestrator-board` commits; copy file content only.
- Single test file: `python3 -m unittest discover -s scripts -p 'test_<name>.py'`. Whole suite: give the Bash call `timeout: 600000`.
- Watch tests that expect *no* close run `--timeout 3 --interval 0` (many samples), never `--timeout 0` (one sample cannot close anything). Before reusing a name's state list in a second run, delete `FAKE_LOG + "." + name` (the fake's per-name counter).

## Review Focus

1. A `done` child that waits again (answered, merge word, restarted after `ready`): never closed (Task 4).
2. A `pane close` failure or a gone pane inside `watch`: printed once, watch goes on (Task 4).
3. A watch left by the session before `/clear`, or by 2.10.0 (unrecorded): stopped (Task 6).
4. A mixed decide reply: each id gets its own kind (Task 2 `test_mixed_reply_kinds`).
5. An empty decide reply with a `decided` source: the `decide.txt is empty` refusal still comes first (Task 2).

---

### Task 1: The design and plan documents, neutralised (Q1)

**Files:** Create `docs/specs/2026-12-19-orchestrator-board-design.md`, `docs/plans/2026-12-19-orchestrator-2.11.0.md`

- [ ] **Step 1: Copy the content** (never `cherry-pick`): `git show design/orchestrator-board:docs/specs/2026-12-19-orchestrator-board-design.md > docs/specs/2026-12-19-orchestrator-board-design.md`, and the same for the plan.
- [ ] **Step 2: Neutralise the design.** Line 5: replace "in session `<name>` (2026-12-19 14:12Z–14:24Z)" with "in the orchestrator session (2026-12-19 14:12Z–14:24Z)". Replace lines 172–182 (the board sample, `ORCH` line to the last `#4` line) with:

```
ORCH orch-1 · 14:24Z · 3 running · 2 yours (1 blocks)
RUNS
  run-a                    building   u14–u41   feat/feature-a   12m
  run-b                    closed     PR 12 merged → feat/feature-a
YOURS   answer one per line: "#7 yes" "#7 no" "#7 default" · "all defaults" = knowledge items only
  #7  Money: yes  Blocks: develop        App feat/feature-a
      Who may change a record's price after an invite? default: only its owner
  #9  Money: no   Blocks: deploy         Server#45
      Deploy the server change before the first test build? default: no
GOES TO PRODUCTION WITH THE NEXT main MERGE
  #4  Money: yes  answered "default" 12-18   App#3
```

- [ ] **Step 3: Neutralise the old plan.** Line 67: the other repo's PR number inside the `Q29 (u21, PR …)` tag → `PR #41`. Line 71: replace the sentence with "`ROUND6` / `ROUND6_DECIDE`: module constants built by hand in that shape (no project data)." Append at the end: "> Built as `docs/adw/plans/2026-12-19-orch-deterministic-fixes-01-fixes.md`, which lists its changes to this plan."
- [ ] **Step 4: Check the diff.** `diff <(git show "design/orchestrator-board:$D") "$D" | grep -E '^[0-9]'` for `D` = the design → only `5c5` and `172,182c172,182`; for the plan → only `67c67`, `71c71` and one `a` line at the end.
- [ ] **Step 5: Check the names** (the list is built now, from the replaced lines, into a temp dir; it is never committed):

```bash
T=$(mktemp -d); B=design/orchestrator-board
D=docs/specs/2026-12-19-orchestrator-board-design.md; P=docs/plans/2026-12-19-orchestrator-2.11.0.md
words() { tr -cs 'A-Za-z0-9-' '\n' | tr 'A-Z' 'a-z' | awk 'length>=4' | sort -u; }
names() { git show "${B}:$1" | sed -n "$2" | words > "$T/old"; git show "${B}:$1" | sed "$3" | words > "$T/rest"
          sed -n "$2" "$1" | words > "$T/new"; comm -23 "$T/old" "$T/rest" | comm -23 - "$T/new"; }
{ names "$D" '5p;172,182p' '5d;172,182d'; names "$P" '67p;71p' '67d;71d'; } > "$T/names"
grep -niwFf "$T/names" "$D" "$P"; echo "exit $?"
```

  Expected: `exit 1` (no line). Then `grep -nE '/Users/|surfaces/[a-z]|#[0-9]{3,}' "$D" "$P" docs/adw/specs/2026-12-19-orch-deterministic-fixes.md` → no output.
- [ ] **Step 6: Commit** `docs: orchestrator-board design and the 2.11.0 plan`

---

### Task 2: Decide reader (F1)

**Files:**
- Modify: `scripts/adw-gate.py:104-112` (`TAG` defined here; `decided` reads `^\W*(Q\d+)` + `TAG` + `\W*\|…`)
- Modify: `scripts/adw-orchestrate.py:56` (`TAG = gate.TAG`), `:313` (`LINE` gains `|decided`), `:330-368` (`parse_answers`), `:431-457` (`open_questions`), `:519-570` (`cmd_answer`)
- Test: `scripts/test_adw_orchestrate.py`, `scripts/test_adw_gate.py`

**Interfaces:**
- Produces: `open_questions(lines, reply) -> dict[str, str]`, values `"decided" | "owner" | "ask" | "undecided"`, keys = shown ids ∪ ids the reply asks. Built only from `gate.decided(reply)`: `done` → `decided`; `ask` (bare, owner, knowledge) → `owner`; not listed → `ask`; empty reply with questions shown → all `undecided` (unchanged).
- Produces: answer source `decided`.

- [ ] **Step 1: Write the failing tests.** Load the module once at the top (`importlib.util.spec_from_file_location("adw_orchestrate", SCRIPT)`, as `test_adw_dispatch.py` does) as `orch`. Add:

```python
ROUND6 = "Build done: two PRs wait\nneeds you  2\n  Q29 (u21, PR #41) — Close the old PR? default: close it\n" \
         "  Q30 (u22, PR #42) - Close the second PR? default: close it\n"
ROUND6_DECIDE = "Q29 | decided: close it, the new PR replaces it\nQ30 (u22) | decided: close it\n"
THREE = "needs you  3\n  Q1 — a? default: x\n  Q2 — b? default: x\n  Q3 — c? default: x\n"
MIXED = "Q1 | decided: close it\nQ2 | ask owner\nQ3 | ask knowledge\n"
REST = 'Q2: x | owner "yes"\nQ3: y | owner "yes"\nverb: approve | default\n'

class TestDecideReader(Base):  # setUp as TestAnswer's (kid's row with an address, mode on)
    answer, deny, audit = TestAnswer.answer, TestAnswer.deny, TestAnswer.audit
    def test_decided_question_answered_by_decided_source(self):
        self.ok(*self.answer("Q1: close | decided\n" + REST, THREE, MIXED))
    def test_ask_knowledge_needs_the_owner(self):
        self.deny("Q3", answers="Q1: close | decided\n" + REST.replace('Q3: y | owner "yes"', 'Q3: y | delegated "decide"'), surface=THREE, decide=MIXED)
    def test_decided_source_refused_for_ask_owner(self):
        self.deny("Q2 is not decided by the decide reply", answers="Q1: close | decided\n" + REST.replace('Q2: x | owner "yes"', "Q2: x | decided"), surface=THREE, decide=MIXED)
    def test_repo_and_default_answer_no_question(self):
        for src in ("repo docs/x.md", "default"):
            self.deny("answers no question", answers=f"Q1: default | {src}\n" + REST, surface=THREE, decide=MIXED)
    def test_decided_is_no_verb_source(self):
        self.deny("decided answers only a question", answers="Q1: close | decided\n" + REST.replace("approve | default", "approve | decided"), surface=THREE, decide=MIXED)
    def test_mixed_reply_kinds(self):
        lines = orch.gate.surface_lines("needs you  4\n  Q1 — a\n  Q2 — b\n  Q3 — c\n  Q4 — d\n")
        self.assertEqual(orch.open_questions(lines, MIXED), {"Q1": "decided", "Q2": "owner", "Q3": "owner", "Q4": "ask"})
    def test_round6_files_pass(self):
        self.ok(*self.answer("Q29: close | decided\nQ30: close | decided\nverb: approve | default\n", ROUND6, ROUND6_DECIDE))
```

In `test_adw_gate.py` `Skip`: `test_a_tagged_decided_line_skips` (`decide="Q1 (u4) | decided: yes\nQ2 (u5) | decided: pick-lists\n"` → stdout `skip`, exit 0) and `test_a_tagged_ask_line_waits` (`Q1 (u4) | ask owner` → stdout starts `wait 1 Q1 is ask`).

- [ ] **Step 2: Run, expect FAIL.** `python3 -m unittest discover -s scripts -p 'test_adw_orchestrate.py' -k DecideReader`; `… -p 'test_adw_gate.py' -k tagged`. Expected: the decided-source tests fail with `line not understood`; the gate's tagged-decided test prints `wait 1 no decided line for Q1`.
- [ ] **Step 3: Implement.**
  - `parse_answers`: on a `Q` line, source `repo …` or `default` → `die(f"refused: {key}: the sources repo and default answer no question; a question the decide reply decided takes `decided`, any other the owner's words", 4)`; on the verb line, source `decided` → `die("refused: decided answers only a question", 4)`. Delete the now-dead `default` value check for `Q` lines.
  - `open_questions` as in Interfaces; delete its own `ask` scan and the docstring sentence "Only a line that says `knowledge` leaves the owner out".
  - `cmd_answer`, per question in this order: no answer; `undecided` (today's message, so an empty decide reply is named first); source `decided` on a kind other than `decided` → `die(f"refused: {q} is not decided by the decide reply: the source decided does not answer it", 4)`; kind `decided` takes `decided` or `owner`; `owner` and `ask` keep today's checks (the `owner` message says "ask, ask owner or ask knowledge").
- [ ] **Step 4: Update the old fixtures (H6).** `DECIDE` line 2 → `Q2 | decided: yes, run it`; `ANSWERS` line 2 → `Q2: yes | decided`. Then, exactly:
  - :328 `test_an_owner_question_needs_the_owners_words`: `.replace('owner "never delete patient text"', "decided")` (drop the second replace); needle `Q1`.
  - :331–332: replace strings become `"Q2 | decided: yes, run it"` → `"Q2 | ask"`, and `"Q2 | decided: yes, run it\n"` → `""`.
  - :335: `ANSWERS.replace("Q2: yes | decided\n", "")`.
  - :348 rename to `test_default_and_repo_answer_no_question`: `ANSWERS.replace("Q2: yes | decided", "Q2: yes | default")`, needle `answers no question`.
  - :421 `TestQuoteBinding.lines` default `q2="Q2: yes | decided"` (its `answer` writes with `bind=False`, so no owner-quote default).
  - :475: `q2="Q2: default | decided"`, needle `Q2 is not decided`.
  - :633 `test_a_merge_word_stands_alone`: `self.WORD + "Q1: yes | decided\n"` (still `stands alone`).
  - :791–792: `decide = "Q16 | decided: yes\nQ17 | decided: no\n"`, `answers = "Q16: yes | decided\nQ17: no | decided\nverb: approve | default\n"`; :794's replace string `"Q17: no | decided\n"`.
  - :811 and :815: decide `"Q1 | decided: no\n"`, answers `"Q1: no | decided\nverb: approve | default\n"`.
  - :801 (`decide.txt is empty`) unchanged: it passes through the Step 3 order.
  Check: `grep -nE 'Q[0-9]+: [^|]*\| (repo|default)' scripts/test_adw_orchestrate.py` → only lines inside the two new `answers no question` tests.
- [ ] **Step 5: Run both files, expect PASS.**
- [ ] **Step 6: Commit** `fix(orchestrate): decided lines answer, ask knowledge is the owner's (F1)`

---

### Task 3: Fixed pane names (§5)

**Files:** Modify `scripts/adw-orchestrate.py` (delete `TITLE_MAX` :52, `pane_title` :581-609, the `report-metadata` block in `cmd_signal` :670-673). Test: `TestPanes`.

- [ ] **Step 1: Write the failing test** `test_signal_never_retitles_the_pane`: `signal kid --text "kid Q1"` then `signal kid --clear` (states `{"kid": "idle"}`); no `herdr_calls()` entry starts `["pane", "report-metadata"]`; the second prints `cleared`.
- [ ] **Step 2: Run, expect FAIL** (`-k retitles`).
- [ ] **Step 3: Delete** the call, `pane_title`, `TITLE_MAX`. `cmd_signal` keeps the pane lookup for `signalled` vs `signalled (no pane found)`. Delete the title tests and the `title()` helper (lines 684–733); in `test_signal_labels_the_pane_and_notifies` drop the two title asserts and rename it `test_signal_notifies`.
- [ ] **Step 4: Run the file, expect PASS.** **Step 5: Commit** `fix(orchestrate): signal keeps the pane's name`

---

### Task 4: `watch` closes finished panes and goes on (§6)

**Files:** Modify `scripts/adw-dispatch.py:378-384` (`cmd_finish`), `scripts/adw-orchestrate.py:207-220` (`record`), `:681-698` (`close_child`), `:726-772` (`cmd_watch`). Test: `TestPanes`, `TestWaitForPR`, `TestStatusTruth`, `test_adw_dispatch.py` `FinishAndStatus`.

**Interfaces:**
- `finish` adds `finished: time.time()` to its row. `record()` drops `finished` from every row it writes, so the mark means "the last row is the child's own `finish`".
- `closable(name: str, row: dict, address: str) -> bool`: `status == "done"`, `ref`, no `until`, `finished`, no key in `shown(name, address)` (no escalation since the last answer), and `surfaces/<name>/surface.txt` absent or its mtime ≤ `finished`.
- `close_child(name: str, row: dict, wait: float, interval: float) -> tuple[int, str]`: `(0, "closed <name> (<pane>)")` after it writes `closed`; `(4, "kept: …")` with today's messages; `(1, "pane close <pane>: …")`. Never exits. `cmd_close` does `die(msg, code)` when `code`, else prints.

- [ ] **Step 1: Write the failing tests** (rows built with `finished=1.0` unless named otherwise; `--interval 0 --confirm 0`):
  - `test_watch_closes_a_done_child_and_goes_on`: `kid` done, ref `r`, states `["idle", "idle"]`; `other` dispatched, states `["working", "blocked", "blocked"]`; `--timeout 5`. Lines == `["closed kid", "blocked other"]`; `closes() == [["pane", "close", "w1:kid"]]`; `last("kid")["status"] == "closed"`.
  - `test_watch_waits_for_two_idle_samples`: states `["idle", "working", "idle", "idle"]`, `--timeout 5` → lines `["closed kid", "quiet"]`, and the herdr log holds four `agent get kid` calls before the close.
  - `test_watch_keeps_a_child_that_still_waits`: one run per case, `--timeout 3`, states idle, `closes() == []`, output `quiet`: `until="Org/App#3"` (fake `gh` from `TestWaitForPR`, so the test lives there), `ref=""`, no `finished`, `self.signal("merge 12")`, a `surface.txt` written after the row (mtime now > `finished=1.0`).
  - `test_an_answer_or_a_released_wait_unmarks_the_finish` (`TestWaitForPR`): after `answer` on a `done` row with `finished`, and after `watch` prints `ready`, `"finished" not in last("kid")`; a following `watch --timeout 3` with kid idle closes nothing.
  - `test_finish_marks_the_row` (`FinishAndStatus`): `finish kid done r` → row has a float `finished`.
  - `test_watch_survives_a_failed_close`: fake herdr fails `pane close` when `FAKE_CLOSE_FAIL` is set (add the branch); `kid` idle; `other` states `["working"] * 4 + ["blocked", "blocked"]`; `--timeout 5`. Lines == two: first starts `kept kid: pane close`, second `blocked other`; `last("kid")` has `kept` and no `finished`.
  - `test_watch_ends_at_once_when_no_child_is_left`: row gains `finished=1.0`; `states={}`, `--timeout 600`; lines == `["kept kid: its pane is gone", "quiet"]` and the run takes < 5 s (`time.monotonic()` around `ok`).
- [ ] **Step 2: Run, expect FAIL** (`-k watch`, `-k finish`).
- [ ] **Step 3: Implement.** In the loop: `closable_now = {n: r for n, r in rows.items() if closable(n, r, address)}`. Per name: `status, _ = agent(name)`; `None`/`"unknown"` → `kept` with "its pane is gone"; `idle`/`done` → `idle[name] += 1`, else `0`; at 2 → `close_child(name, row, 0, 0)`: code 0 → `print(f"closed {name}", flush=True)`; else `kept`. A `kept` prints `f"kept {name}: {why}"` (flush) and runs `record(name, address, kept=why)`, which drops `finished`, so no later watch tries it again. `quiet` only when `running`, `waiting` and `closable_now` are all empty.
- [ ] **Step 4: Run both files, expect PASS.** **Step 5: Commit** `feat(orchestrate): watch closes finished panes itself`

---

### Task 5: `launch` records the child's address (F6)

**Files:** Modify `scripts/adw-dispatch.py` (`SOCKS`, `child_address`, `cmd_launch` after `agent rename`), `scripts/adw-orchestrate.py:301-308` (`cmd_seen`). Test: `test_adw_dispatch.py`, `TestMode`.

**Interfaces:**
- `SOCKS = os.environ.get("ADW_SOCKS_DIR") or "/tmp/cc-socks"` in `adw-dispatch.py`.
- `child_address(shell_pid: int) -> str | None`: one `ps -A -o pid=,ppid=` call parsed into a children map; breadth-first from `shell_pid` (the shell excluded); first pid with `os.path.exists(f"{SOCKS}/{pid}.sock")` → `"uds:" + path`.
- Launch row key `child_address`, only with `--orchestrator`.

- [ ] **Step 1: Write the failing tests.** `Base.setUp`: `ADW_SOCKS_DIR=<tmp>/socks` (created), and a fake `ps` in `self.bin` that prints `FAKE_PS`, except that with `FAKE_PS_EMPTY_FIRST` set its first call (marker file beside `FAKE_LOG`) prints nothing.
  - `test_launch_records_the_child_socket` (`OrchestratedLaunch`): `FAKE_PS="400 1\n401 400\n402 401\n"`, file `<socks>/402.sock` → `rows()[0]["child_address"] == "uds:" + <socks>/402.sock`.
  - `test_launch_reads_ps_again`: the same with `FAKE_PS_EMPTY_FIRST=1` → the same address.
  - `test_launch_without_a_socket_records_none`: no socket → no key, exit 0.
  - `test_a_plain_launch_looks_for_no_address` (`Launch`): socket present, no `--orchestrator` → no key.
  - `TestMode.test_seen_twice_writes_one_row` (second `seen kid <same>` prints `(already recorded)`; kid's row count unchanged) and `test_seen_refuses_another_address` (row with `child_address` A; `seen kid <B>` → exit 4, needle `recorded`).
- [ ] **Step 2: Run, expect FAIL** (`-k socket`, `-k address`, `-k ps_again`, `-k seen`).
- [ ] **Step 3: Implement.** In `cmd_launch`, after `agent rename` succeeds and before `append_row(row)`, only with `a.orchestrator`: until a 10 s deadline, `time.sleep(0.5)` between tries; each try re-reads `pane process-info` when `shell` is not an int, and calls `child_address(shell)` (a new `ps`). `cmd_seen`: recorded == given → `print(f"{a.name} {a.address} (already recorded)")`, no row; recorded non-empty and different → `die(f"refused: {a.name}'s address was recorded at launch as {recorded}; a report from {a.address} is not its child's", 4)`. `adopt` still clears `child_address`.
- [ ] **Step 4: Run both files, expect PASS.** **Step 5: Commit** `feat(dispatch): launch records the child's messaging address`

---

### Task 6: One watcher per session (F7)

**Files:** Modify `scripts/adw-orchestrate.py` (`WATCHES = os.path.join(dispatch.HOME, "watch")`, `is_watch_command`, `claim_watch`; `cmd_watch` start and end). Test: new `TestOneWatch(Base)`.

**Interfaces:**
- `WATCHES/<address pid>.json` = `{"pid": os.getpid(), "script": os.path.realpath(__file__), "session": session()}`, written to a temp file then `os.replace`.
- `is_watch_command(cmd: str) -> bool`: `argv = cmd.split()`; `os.path.basename(argv[0]).lower().startswith("python")` and some `argv[i]` ends with `adw-orchestrate.py` with `argv[i + 1] == "watch"`. `pid_command(pid) -> str` = `ps -p <pid> -o command=` stdout.
- `claim_watch(address) -> str | None`: (1) the file's pid live and `is_watch_command(pid_command(pid))`: same `script` and `session` → return `f"already {pid}"`; else SIGTERM it and print `stopped an older watch (pid {pid}, another plugin path|another session)`. (2) one `ps -A -o pid=,command=` pass: every other pid (not this one, not the recorded one) with `is_watch_command` and `own_address(pid) == address` → SIGTERM, print `stopped an older watch (pid {pid}, unrecorded)`. (3) write the file; return `None`.
- `cmd_watch`: `msg = claim_watch(address)`; `if msg: return print(msg)` (exit 0, H5). The loop runs in `try/finally`; `finally` removes the file only while it still names this pid.

- [ ] **Step 1: Write the failing tests.** `fake_watcher()` = `subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)", "adw-orchestrate.py", "watch"])`, killed in `addCleanup` (its parent is the test process, so its address is `self.me`); `record_watch(pid, script, session)` writes `home/watch/<os.getpid()>.json`.
  - `test_second_watch_is_refused`: record (fake pid, `os.path.realpath(SCRIPT)`, `"sess-1"`); `watch --timeout 0` → `already <pid>`, exit 0, `fake.poll() is None`.
  - `test_older_version_watch_is_stopped`: script `/old/scripts/adw-orchestrate.py` → first line `stopped an older watch (pid <pid>, another plugin path)`, `fake.wait(5)` returns, last line `quiet`.
  - `test_other_session_watch_is_stopped`: same script, session `"sess-0"` → `another session`.
  - `test_an_unrecorded_watch_of_this_session_is_stopped`: no file → `unrecorded`, `fake.wait(5)` returns.
  - `test_a_dead_or_foreign_pid_is_ignored`: the pid of an exited process, then of a `sleep 30` → `quiet`; the `sleep` still runs.
  - `test_python_app_counts_as_python`: `orch.is_watch_command` is true for `/Applications/X/Python.app/Contents/MacOS/Python /p/adw-orchestrate.py watch --timeout 5` and `/usr/bin/python3 /p/adw-orchestrate.py watch`; false for `zsh -c python3 /p/adw-orchestrate.py watch`, `sleep 30` and `/usr/bin/python3 /p/adw-orchestrate.py status`.
  - `test_watch_removes_its_file`: after `quiet`, `home/watch/<os.getpid()>.json` does not exist.
- [ ] **Step 2: Run, expect FAIL** (`-k OneWatch`).
- [ ] **Step 3: Implement** as in Interfaces. **Step 4: Run the file, expect PASS.**
- [ ] **Step 5: Commit** `feat(orchestrate): one watch per session; an older one is stopped`

---

### Task 7: Contract, design log, version (F4, F5, F9, H1)

**Files:** Modify `commands/adw-orchestrate.md` §3–§7, `commands/adw-dispatch.md` §6, `commands/adw-init.md` Phase 2, `docs/00-design.md`, `docs/specs/2026-12-19-orchestrator-board-design.md`, `.claude-plugin/plugin.json`.

- [ ] **Step 1: `adw-orchestrate.md`.**
  - §3: keep `seen` on the first report (`launch` prints only the pane id): it is the `from` check; it prints `already recorded` and writes no row when `launch` recorded that address; its exit 4 (another address) means the report is not your child's: tell the owner, act on nothing. "Subscribe once per report that is not `done`, after the answer you send for it, never twice for one report." "An idle notice with nothing new: end the turn with the text `—` and no tool call."
  - §4 rule 8: "A question the decide reply marks `ask`, `ask owner` or `ask knowledge` is the owner's. One it marks `decided` is yours: source `decided`. One it does not list is the owner's unless the owner delegated it." Delete the **Draft** paragraph; keep its sentence "Words the owner wrote before you escalated an item are context, not its answer: escalate it (§5)." after the list. Answers example: drop the `repo <path>` and `default | default` lines, add `Q3: <answer> | decided`, and say `repo` and `default` answer no question (a verb line keeps `default`). `delegated` paragraph: "It never answers a question marked `ask`, `ask owner`, `ask knowledge` or `decided`, an item 9 `approve`, or an owner verb". Before "**Any other exit 4**": "**Exit 4 that says `answers no question`, `is not decided by the decide reply` or `decided answers only a question`**: your answers file is wrong. Fix it and send it again; escalate nothing." Add: "Never tell a child to leave decide.txt empty or to skip the decide pass; the only message about it is `adw orchestrator: run the decide pass, round <N>`."
  - §5 step 1: delete "and titles the pane with it (`Q2 Delete the log table?`), so the owner can pick the pane out of a list" and "and the pane title keeps it in view".
  - §6: outputs `closed <name>` (tell the owner in one line), `kept <name>: <why>` (tell the owner; `watch` does not try it again), `already <pid>` (a watch for this session runs: start none). `watch` closes a `done` child whose last row is its own `finish`, after two idle samples; it stops a watch of this session left by another plugin path, an earlier session, or 2.10.0. `quiet` line: run it again also while a child is `done` with a `ref`, no `until`, and no `kept` line.
  - §7: "`watch` closes a `done` child whose last row is its own `finish`. Run `close` only when the owner tells you to close that child."
- [ ] **Step 2: `adw-dispatch.md` §6**, after "Check the messaging route": "A launch with `--orchestrator` skips this check: the script records the child's address, and its `ready` report proves the route."
- [ ] **Step 3: `adw-init.md` Phase 2 (H1).** Lines 316–318: replace "Both kinds are `ask`; the kind only tells an orchestrator (`adw-orchestrate.md`) who may answer. An id it omits, or a reply it cannot parse, is `ask`, and an orchestrator reads it as `ask owner`." with "Both kinds are `ask`, and only the owner answers either; an orchestrator (`adw-orchestrate.md`) answers only `decided` rows. An id it omits, or a reply it cannot parse, is `ask`." Line 349: "The classes above are for an orchestrator" → "The two ask kinds".
- [ ] **Step 4: Check every clause** (each line exits 0):

```bash
O=commands/adw-orchestrate.md
for s in 'already recorded' 'with the text `—`' 'never twice for one report' 'One it marks `decided` is yours' \
  '| decided' '`ask owner`, `ask knowledge` or `decided`' 'your answers file is wrong' \
  'Never tell a child to leave decide.txt empty' 'closed <name>' 'kept <name>' 'already <pid>' \
  'only when the owner'; do grep -qF -- "$s" "$O" || echo "missing: $s"; done
for s in '**Draft**' 'titles the pane' 'pane title keeps' 'repo <path>'; do grep -qF -- "$s" "$O" && echo "left: $s"; done
grep -qF 'skips this check' commands/adw-dispatch.md || echo missing dispatch
grep -qF 'only the owner answers either' commands/adw-init.md || echo missing init
grep -qF 'who may answer' commands/adw-init.md && echo left init
```

  Expected: no output.
- [ ] **Step 5: Version and logs.** `plugin.json` → `2.11.0`. `docs/00-design.md`: append `### 2026-12-19 — orchestrator fixes: decided answers, fixed pane names, self-closing panes, one watch per session, the child's address at launch (plugin version 2.11.0)`, one bullet each for F1 (with the `repo`/`default` sources and the gate skip-test change, H7), §5 (panes already retitled keep that title, H10), §6 (the `finished` mark; pre-2.11.0 finishes are closed by hand), F6, F7 (pid file plus the unrecorded pass, `already` exit 0), F4/F5/F9, F8 dropped. Design doc: row F8 → "Dropped: the second row is `seen`'s; F6 removes it."; "Review changes" gains "Build: F8 dropped; F7 by pid file; watch closes only after the child's own `finish`."
- [ ] **Step 6: Commit** `docs(orchestrate): contract for 2.11.0`

---

### Task 8: Final gates and the PR body

- [ ] **Step 1: Gates, in profile §5 order**, after the last commit:
  `python3 .claude/skills/reviewing-contract-prs/check-anchors.py origin/main HEAD` → exit 0;
  `python3 scripts/check-version-bump.py origin/main HEAD` → `check-version-bump: ok (<n> shipped files, version raised)`, exit 0;
  `python3 -m unittest discover -s scripts -p 'test_*.py'` (`timeout: 600000`) → `OK`;
  the spec's `verify:` line (the suite again, then the named-test, contract and version greps) → exit 0.
- [ ] **Step 2: PR body predicts lines** (README "Changing the contract"), one per fix:

```
predicts  none — F1 decide reader: moves decided questions to the orchestrator and ask-knowledge questions to the owner; no metric splits the two
predicts  none — §5 fixed pane names: no metric reads pane titles
predicts  none — §6 watch closes panes: no metric reads the dispatch ledger
predicts  none — F6 address at launch: no metric counts orchestrator turns per child
predicts  none — F7 one watch per session: no recorded count of double watchers
predicts  none — F4, F5, F9 contract lines: no metric counts orchestrator turns per idle notice
```

  The body also names the spec's "Known gaps" and says the design and plan docs carry Q1's neutral words.

---

## Changes to the 2.11.0 plan

1. Task 1 added: the design and plan docs copied by content and neutralised (Q1), checked by a diff and a run-time name grep.
2. F1: the reader uses only `gate.decided()` with the tag form, no second scan; a `decided` verb source is refused.
3. F1: `repo` and `default` answer no question; every affected fixture is listed, and the default Q2 moves to `decided` (H6).
4. F1: the round-6 fixture is built by hand (H9); the gate's tagged lines are tested (H7).
5. Task 3: the title tests are deleted and the label test rewritten.
6. Task 4: `watch` closes only a child whose last row is its own `finish` (`finished` mark, dropped by `record()`), with no escalation since its last answer and no newer surface: the plan's rule closed children that wait at a merge word, after an answer, or after `ready`.
7. Task 4: `close_child` returns instead of exiting, and a gone pane, a `kept` or a failed `pane close` is printed once and recorded (H2); the no-close tests take many samples.
8. Task 5: an address is looked for only on an orchestrated launch, `ps` runs again on each try (tested), `ADW_SOCKS_DIR` is set in the dispatch test `Base`, and `seen` refuses a different address.
9. Task 6: a pid file per session address replaces the `ps` command-line scan (H3, H4, design F7 row), with one `ps` pass for unrecorded (2.10.0) watchers; a watch is a python argv[0] in any case; the refusal prints `already <pid>`, exit 0 (H5).
10. Task 7: `adw-init.md` Phase 2 (H1), the `delegated` paragraph, the no-escalation exit 4 sentence, `seen` kept as the `from` check, and a grep per contract clause.
11. Task 8 added: `check-anchors.py` among the final gates, the spec's `verify` line (whole suite plus named tests and contract strings), and the README `predicts` lines (H13).
12. Plans 2–4 section dropped: out of this unit.
