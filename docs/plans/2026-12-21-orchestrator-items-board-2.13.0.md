# Orchestrator 2.13.0: items store and board

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans. Steps use `- [ ]`.

**Goal:** one numbered list of everything that is the owner's, written by scripts, shown on one board, answered
by number.

**Architecture:** a new `scripts/adw-items.py` owns the store and the board text. `adw-orchestrate.py` loads it
and gets `ingest`, `resolve` and `board`. The orchestrate hook turns the owner's typed `#<id>` lines into grants.

**Tech stack:** Python 3 standard library, `unittest`, herdr, `gh`.

**Spec:** `docs/specs/2026-12-19-orchestrator-board-design.md` §1, §4, §7, F2, F3. This is its delivery item 2.
Releases 2.12.x were used by other work, so the design's 2.12.0 to 2.14.0 become 2.13.0 to 2.15.0.

**Base:** `main` once #76, #77 and #78 are merged. Merge `main` in before the first code commit.

## Global constraints

- The answer value of an item comes from the owner's grant text, never from a file the model writes.
- Items are written by scripts only. Re-reading the same surface adds nothing.
- Every check fails closed. A missed hook leaves the item `open`.
- `all defaults` resolves `knowledge` items only.
- Exit codes of `adw-orchestrate.py`: 0 ok · 1 bad state or input · 2 bad flag · 4 refused by policy.
- Version `2.13.0` in `.claude-plugin/plugin.json`.

## Where this plan differs from the design

- **One store file, not one per repo and base:** `~/.claude/adw-dispatch/items/items.jsonl`, each row with `repo`
  and `base`. The board numbers items across repos, so ids must be unique on the machine.
- **No features yet** (`feature open` is 2.14.0): `base` is the ledger row's `feature`, else `run/<name>`.
- **Gate holds write no items yet** (2.14.0, with the gate changes).
- **Migration covers open signals only.** `carried` lines are read by the gate in 2.15.0.

## Review focus

1. A queued or Remote Control prompt that fires no hook: the item stays `open`, the board says retype it.
2. The same `Q1` in two runs: two items, two ids.
3. A surface re-rendered with a changed question text: a new item, the old one `closed`.
4. `#7 yes` for an id that does not exist or is already answered: refused, nothing written.
5. A torn or hand-edited store line: `board` says so and lists nothing as resolved.

---

### Task 1: the decide reply names a kind

**Files:** `scripts/adw-gate.py` (`decided`), `commands/adw-init.md` (lines 323, 346-358, the decide prompt),
`scripts/test_adw_gate.py`.

**Produces:** `decided(reply) -> (set, set)` unchanged. New `ask_kinds(reply) -> dict[str, str]`, id to one of
`money data production outside cost conflict base knowledge`.

- [ ] Tests: `Q1 | ask owner money: a fee changes` is in the ask set with kind `money`; plain `Q2 | ask owner` and
  `Q3 | ask` are asks with kind `knowledge`; `Q4 | ask owner banana: x` is an ask with kind `knowledge`.
- [ ] See them fail. Widen the regex, add `ask_kinds`, change the decide prompt to
  `Q<n> | ask owner <kind>: <reason>`.
- [ ] All tests pass. Commit.

### Task 2: the store

**Files:** create `scripts/adw-items.py`, `scripts/test_adw_items.py`.

**Produces:**
- `add(row: dict) -> dict`: under the ledger lock; assigns `id`; returns the existing row when `run`, `pr`, `q`,
  `text` match; closes an `open` row of the same `run` and `q` whose `text` differs.
- `items(state=None) -> list[dict]` (last row per id).
- `settle(id: int, state: str, answer: str, source: str) -> dict`; raises on unknown id or a row not `open`.
- Row fields: `id run pr q repo base kind money blocks text default if_silent evidence state answer source
  orchestrator session`. `money` is `kind == "money"`. `blocks`: `spend` for `cost`, `deploy` for `production`,
  `send` for `outside`, `real data` for `data`, `merge` for `hold`, else `develop`.

- [ ] Tests: ids rise; second identical `add` returns the same id; changed text closes the old row; `settle`
  twice raises; a torn line makes `items()` raise.
- [ ] See them fail. Implement. Pass. Commit.

### Task 3: ingest

**Files:** `scripts/adw-orchestrate.py`, `scripts/test_adw_orchestrate.py`, `commands/adw-orchestrate.md` §3, §6.

**Produces:** `ingest <name> [--pr OWNER/REPO#N] [--result PATH]` (identity is the question text, so no round). Reads the child's `surface.txt` and
`decide.txt`. One item per ask or undecided question row and per `⚠ owner:` line. Prints `item #<id> …` per item.
Fills `evidence` from the flags and the PR's `<!-- adw-screens ` comment (`none` when absent or `gh` fails).

- [ ] Tests: two asks and one decided row give two items; running it twice gives the same ids; `gh` failing still
  writes the item; a child of another orchestrator exits 4.
- [ ] See them fail. Implement. `answer` and `watch` (on a `blocked` report) call the same function. Pass. Commit.

### Task 4: the owner answers by number

**Files:** `hooks/adw-orchestrate-mode.py`, `scripts/adw-orchestrate.py`, both test files,
`commands/adw-orchestrate.md` §4, §5, `README.md`.

**Produces:**
- Hook: each line `#<id> <text>` or `all defaults` of an owner prompt (same wrapped-message rule as
  `merge_lines`) writes `item-grants/<session>/<id|all>` with the line and time.
- `resolve`: spends this session's grants younger than 30 minutes and settles the items. `default` settles with
  the item's default. `hold`, `money`, `data`, `production`, `outside`, `cost`, `conflict`, `base`, `signoff`
  are never settled by `all`.
- New answer source `item #<id>`: `answer` accepts it for question `q` of that run when the item is `answered`,
  and writes the store's answer into the answers file.

- [ ] Tests: `#7 yes` settles 7; `all defaults` settles only knowledge items and prints their ids; a wrapped
  prompt writes no grant; `item #7` for an `open` item exits 4; a spent grant cannot be spent again.
- [ ] See them fail. Implement. Pass. Commit.

### Task 5: an owner quote must answer its question (F2)

**Files:** `scripts/adw-orchestrate.py`, its tests, contract §4.

- [ ] Tests: quote `"Brother, what do you think?"` for `Q2` exits 4; `"yes"`, `"#7 default"`, `"Q2: only the
  admin"` and a quote that is part of the question's option text pass.
- [ ] See them fail. Implement in `answer`, for `Q<n>` keys with an `owner` source only. Pass. Commit.

### Task 6: the board

**Files:** `scripts/adw-items.py`, `scripts/adw-orchestrate.py`, tests, contract §1, §5, §8.

**Produces:**
- `render(orchestrator, children, items, now) -> str`, the layout of design §7: header counts, `RUNS`, `YOURS`
  (each item: `#id  Money: yes|no  Blocks: <what>  <repo> <base>`, the text, the default, one `evidence:` line),
  `GOES TO PRODUCTION WITH THE NEXT main MERGE` (resolved money, data and production items).
- `board [--watch] [--json]`. `--json` writes `board/<orchestrator>.json`. `--watch` reprints when the ledger or
  the store changes.
- First run migrates open signals to items.

- [ ] Tests: a fixed ledger and store render the exact expected text; no items prints `YOURS  none`; a torn store
  prints `store unreadable` and exits 1.
- [ ] See them fail. Implement. Pass. Commit.
- [ ] `on` opens one herdr pane named `board` in the `runs` tab running `board --watch`, and none when a pane of
  that name exists. Reuse the pane calls of `adw-dispatch.py` `runs_slot`. Test with the fake herdr. Commit.

### Task 7: the contract, the merge ask, the version

**Files:** `commands/adw-orchestrate.md`, `docs/00-design.md`, `README.md`, `.claude-plugin/plugin.json`.

- [ ] Contract: post `board` verbatim in a code block when YOURS changes and on "state"; write no other summary.
  A merge ask exists only for the production branch: the exact line `merge <OWNER/REPO>#<N>` alone in a code
  block, followed by the production list (F3).
- [ ] Design entry in `docs/00-design.md` with the four differences above and its `predicts` line. README: `#7 yes`
  and `all defaults`.
- [ ] Version `2.13.0`. Full test run. Commit.

### Task 8: prove the hook with the owner

- [ ] Ask the owner to type `#1 yes` twice: once while the session is busy, once from the phone. Record in
  `docs/00-design.md` which of the two wrote a grant. When one did not, the board prints
  `answer not seen? type it again when the session is idle`.
