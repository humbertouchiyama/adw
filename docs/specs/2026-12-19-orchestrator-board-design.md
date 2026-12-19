# Orchestrator: runs to the end, one board, one list of the owner's items

2026-12-19 · design · status: approved by the owner with Q1, revised after a critical review (same day)
Inputs: `~/.claude/adw-dispatch/reports/2026-12-19-orchestrator-analysis-2.md` (the second run analysis),
the owner's words in the orchestrator session (2026-12-19 14:12Z–14:24Z), this conversation, and a
refuting review of the first draft (4 Blocking, 7 Major findings, all taken; see "Review changes").

## Intent and why

The owner runs several dispatched runs at once from one orchestrator session, often from the phone over
Remote Control. Today the owner still does the orchestrator's work: answers questions that are not theirs,
types merge words for feature branches, asks "state?", and cannot tell which pane is which or which closed.
The owner's words: "you should merge and continue till completion of all parts"; "the run shouldn't stop
because of [money]"; "I need to see that information clearly"; "The names should not change because it's
the way I can identify which panes are which"; "if there are no open questions, and no blockers, it should
merge to develop itself. develop is staging. and same for merging into feature branches of course";
"the orchestrator might be working on something that doesn't need a feature branch so that flow should also
work"; "the list of open questions is not just related to money".

Success: work runs from the first unit to `develop` without the owner, except for the owner's items. The owner
opens one board and sees every run and one numbered list of everything that is theirs, each with a clear
`Money: yes/no` and `Blocks: yes/no`.

## Goals

1. **Chains do not stop.** A PR into a feature branch merges as soon as its gates and review pass, by the
   orchestrator, with no owner word. Owner items found on the way are carried, not waited on (chains O1).
2. **The orchestrator merges into `develop` itself** once no owner item for that PR or feature is unresolved and
   no blocker stands (owner's Q1). Work with no feature branch follows the same rule on its own PR.
3. **One list of the owner's items**, of every kind, numbered, each with kind, `Money: yes/no`,
   `Blocks: yes/no`, the question, the default, and what happens if the owner says nothing.
4. **A board**: one script renders runs plus the list; it refreshes in its own herdr pane, and the orchestrator
   posts it in chat when the list changes, so the phone sees it (board O1).
5. **Fixed pane names.**
6. **Finished panes close by themselves.**
7. **The valid findings of the second analysis are fixed**, by scripts wherever a step can be deterministic.

## Non-goals

- No web app, buttons or hosted page (O2 needs a new owner proof and a tunnel; O3 sends project data off the
  machine). The board's JSON leaves O2 possible later.
- Production does not change hands: a merge into the production branch stays the owner's typed
  `merge <OWNER/REPO>#<N>` (2.9.0).
- No change to how a child builds, reviews or gates its own work.

## Anti-goals (a failure even if it works)

- A money, data, production or outside decision taken silently: every such item reaches the board, gates the
  `develop` merge until answered, and is shown again at the production merge.
- The owner's own hold undone by the orchestrator or by `all defaults`.
- An item that exists only because the model remembered to write it.
- The orchestrator answering an owner item with words that do not answer it (the "Brother…" case).

## Constraints

- Prose contract plus Python in this repo, live everywhere on plugin update; review with
  `/reviewing-contract-prs`.
- herdr is the pane host. Remote Control shows only the session's chat.
- Project data stays on the machine.
- Item kinds follow `commands/adw-orchestrate.md` §4 items 1–9 and adw-init's `ask owner` / `ask knowledge`.

## Approaches

**Chains.** O1 (picked): finished parts merge into the feature branch at once; owner items travel to the final
PR. O2: each part builds on the open PR below; every change below forces rework above.

**Board.** O1 (picked): script-rendered text in a herdr pane, posted in chat; answers stay typed in the session.
O2: local web app with buttons (new owner proof, a tunnel). O3: hosted claude.ai page (data leaves). Dropped.

**Where items live.** (a) Per orchestrator session (first draft): lost on restart, so the gate could merge with
items open. Dropped. (b) Only on GitHub, as `carried #n` lines on the final PR (review's alternative): survives
restarts and is what adw-build-close already writes, but items exist before a final PR does, and single-PR work
has no `carried` lines. (c) Picked: a local store per repo and base, written by scripts, mirrored into the PR
body; the gate reads both and fails closed when they disagree.

## Design

### 1. The items store

- One file per repo and base: `~/.claude/adw-dispatch/items/<owner>~<repo>/<base>.jsonl`, appended under the
  ledger lock. The base is the feature branch, or for work with no feature branch the PR's head branch. Rows
  carry `orchestrator` and `session` as fields; `adopt` and a restart take them over. Nothing is keyed to a session.
- Row fields: `id` (number, unique per store, shown as `#7`, never changes), `run`, `pr`, `q`, `kind`
  (`money|data|production|outside|cost|knowledge|conflict|base|signoff|hold`), `money` (bool), `blocks` (see
  below), `text`, `default`, `if_silent`, `paths` (for kind `money`/`data`: the protected paths it covers),
  `state` (`open|answered|closed`), `answer`, `source`.
- **Unresolved** means `state: open`. An item the run went on past with its default is still `open` until the
  owner answers or it is closed by `all defaults` (where allowed). Only `answered` and `closed` are resolved.
- **Written by scripts only** (no model step):
  - `answer`, and a new `ingest <name> --round N` that `watch` runs on every `blocked` or `merge word ready`
    report, write one item per surface row the decide reply marks `ask owner` or `ask knowledge`, per undecided
    row, and per `⚠ owner:` line. Re-ingesting the same row is a no-op; a changed row is a new item.
  - The merge gate writes one item per hold it carries (§2), with every protected path hit.
  - `signal` only notifies (§5); it writes no item and sets no pane title.
- `kind`, `money` and `blocks` come from the decide reply, whose format gains them:
  `Q<n> | ask owner <kind>: <reason>` (adw-init Phase 2 decide prompt). A row the decide reply does not classify
  is `kind: knowledge`, `money: false`, unless a `⚠ owner:` line stands for it; then `answer` refuses (exit 4)
  and the child runs the decide pass again.
- **`blocks` means "gates an action", never "stops the chain".** Every unresolved item gates the `develop` merge
  of its base. On top of that:
  - `cost` (paid run above $10, or no estimate) stops its child before the spend.
  - `production`, `outside` and `data` gate the action they name (deploy, send, run on real data). They do not
    stop code from landing on a feature branch or `develop`.
  - `hold` (the owner's own hold) stops the merge of that PR (§2).
  The board shows `Blocks:` with what each item blocks.

### 2. Merges below production

- **Feature branches.** Generalise the gate's `--sub` mode: it accepts a base that the ledger records as an
  orchestrator feature (`feature open`, §3) or adw-build's own `adw/<slug>`. The orchestrator merges a child's
  PR into it when gates, review and checks pass.
  - Holds that are decisions become items, and do not stop the merge: hold 1 only for "no `merge:` line"; hold 4
    (money, protected paths); holds 7–9 (walk, screenshots, smoke); hold 10 (design sign-off).
  - Holds that stay hard stops: the owner's own holds (`adw:hold` label, spec `merge: hold`, profile auto-merge
    `off`), which become `kind: hold` items; and the failure holds 2 (base), 3 (verified head), 5 (checks),
    6 (base trial).
  - **Hold 4 reports every hit.** `paths()` collects all protected paths and money lines instead of stopping at
    the first; each becomes part of one carried item's `paths`.
- The orchestrator's briefs stop writing "do not merge" / `merge: hold` for work below production. An owner's
  own `/adw:init --hold` still writes it.
- **The default base (`develop`).** New gate mode `merge --orchestrator --clear`. It merges a PR into the default
  base only when, all read fresh:
  - no item in the store for that base is `open`;
  - every `carried #n` line on the PR body matches a resolved item (fail closed on a line with none);
  - hold 4 re-run on the final diff: every hit is in the `paths` of a resolved item;
  - holds 2, 3, 5, 6 pass, and no owner hold stands;
  - holds 7–9 pass, or an item about them is resolved, or today's `--release` cause rule applies.
  Work with no feature branch uses the same mode on its single PR.
- **One owner of carried answers.** For a final PR that adw-build-close Phase 4 opened (`adw:blocked`, `carried`
  lines), its own run keeps applying answers and re-verifying, as today; the store mirrors its `carried` lines and
  the orchestrator sends the owner's answers to that run as an answer round. `--clear` acts only after that run has
  removed `adw:blocked`. When no run owns the PR any more (closed pane) and an answer differs from the default, the
  orchestrator dispatches one fix run on the base with the owner's answer quoted.

### 3. Features

- `python3 "$ORCH" feature open <OWNER/REPO> <branch>` records an orchestrator feature in the ledger (base for
  `--sub`, key for the store). Briefs for that feature name it as their base.
- `feature finish <OWNER/REPO> <branch>` dispatches one closing run that opens the final PR into the default base,
  renders `## Owner items` from the store into its body, runs `/adw:pr-ready`, and writes the evidence block the
  gate needs (`verified` row, `--spec-path` list from the feature's runs). The orchestrator runs it when every
  child of the feature is `done` or `closed`, or when the owner asks.

### 4. Owner answers

- The owner answers by number, one per line: `#7 yes`, `#7 no`, `#7 default`, or `#7 <text>`; or `all defaults`.
- The orchestrate hook records a typed line that starts `#<id>` (or is `all defaults`) as a grant, as it records
  `merge <PR>`. The answer value comes from the grant text, never from the model's file. An item is resolved only
  by such a grant, or, for kind `knowledge`, by an `owner` quote that passes F2.
- `all defaults` resolves only `knowledge` items and echoes the ids it closed. Money, data, production, outside,
  cost, conflict, base, signoff and hold items each need their own line.
- Before relying on grants, the builder tests whether UserPromptSubmit fires for a prompt queued while the session
  is busy and for one sent over Remote Control. If it does not, the board tells the owner to retype the line when
  the session is idle; a missed hook fails closed.

### 5. Fixed pane names

- Delete `signal`'s `report-metadata --title` call (`scripts/adw-orchestrate.py` ~672). `launch` already names the
  pane, the agent and the Claude session. `signal` keeps its once-an-hour notification only.

### 6. Panes close by themselves

- `watch` treats a `done` child that is not `closed` as live. When its pane is idle on two samples, `watch` runs
  the `close` code, writes `closed`, prints a line to its log, and keeps looping (no exit, no orchestrator turn).
- `watch` never closes a child at `merge word ready`, `blocked`, `answered`, or waiting for a PR.

### 7. The board

- `python3 "$ORCH" board` renders from the ledger, the stores and the surfaces:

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

- `board --watch` reprints on every ledger or store change; `on` starts it once in a herdr pane named `board`.
- The orchestrator posts `board` output in a code block, verbatim, when the YOURS list changes and on "state".
  It writes no other summary of state.
- `board --json` writes `~/.claude/adw-dispatch/board/<orchestrator>.json`.
- **Production list.** Items of kind money, data or production stay under "goes to production" after they are
  resolved, until a merge into the production branch includes them; the production merge ask prints them.

### 8. Fixes from the second analysis

| # | Fix | Kind |
|---|---|---|
| F1 | Decide reader: `decided` lines let the orchestrator answer (new source `decided`); `ask owner` and `ask knowledge` both need the owner. Share `adw-gate.py`'s `decided()` reader. | script |
| F2 | An `owner` quote must answer its item: it holds `yes`, `no`, `default`, `approve`, the `#id`/`Q<n>`, or the option text. A delegation is accepted only as `delegated`, only for items not on §4's always-owner list. | script |
| F3 | A merge ask exists only for the production branch; it prints the exact line, alone, in a code block, with `OWNER/REPO#N`, plus the production list (§7). | contract + board |
| F4 | The orchestrator never tells a child to leave decide.txt empty; the only allowed message is "run the decide pass". | contract |
| F5 | An idle notice with nothing new ends the turn with the text `—`; subscribe once per child per report. | contract |
| F6 | `launch` records the child's address from its pane (`seen` stays as the `from` check and writes no row); the orchestrator skips the ListAgents check. | script |
| F7 | `watch` refuses to start when another `watch` runs for the same address, and stops an older-version watcher of the same session; pid file per session. | script |
| F8 | Dropped: the second row is `seen`'s; F6 removes it. | — |
| F9 | Drop the draft agent from §4: F1, F2 and the store make the checks it was meant to make. | contract |

## Delivery: four PRs, in order

1. **2.11.0, deterministic fixes.** F1, F4–F9; §5 (no pane retitle); §6 (watch closes panes and keeps looping).
   Low risk. Ships first.
2. **2.12.0, items and board.** §1 store with script-only writes and `ingest`; §4 `#id` grants bound to their
   value (with the queued and Remote Control hook test); F2; §7 board, `--watch`, `--json`, production list; F3.
3. **2.13.0, feature merges.** §3 `feature open`; §2 generalised `--sub`, every-hit hold 4, owner holds as hard
   stops, briefs without "do not merge".
4. **2.14.0, `develop` merges.** §2 `--clear`; §3 `feature finish`; the carried-answers owner rule. Never before PR 2.

## Left to the builder

- Exact herdr calls for the board pane; how `watch` reuses its two-sample idle logic for closing.
- Store migration: today's open signals and open `carried` lines become items on the first `board` run.
- Version bumps, tests in `scripts/test_*.py`, `docs/00-design.md` decision entries (§17), README for the lines the
  owner types (`#7 yes`, `all defaults`) and `feature open|finish`.

## Review changes (first draft → this one)

B1 unresolved = `open` until answered; "carried" is no state. B2 store per repo and base, not per session. B3 owner
holds stay hard stops. B4 items written by scripts from surfaces and gate holds; `--clear` reads the PR's `carried`
lines fresh. M1 one owner of carried answers: the run that opened the final PR. M2 hold 4 reports every hit and is
re-run at `--clear`. M3 production list. M4 `blocks` gates an action, not the chain. M5 grants bind the value; hook
test for queued and Remote Control prompts; one item per line. M6 `all defaults` = knowledge only. M7 `feature open`
and `feature finish`. Minor: §5 reduced to deleting one call; watch keeps looping; board posted verbatim.
Build: F8 dropped; F7 by pid file; watch closes only after the child's own `finish`.

## My calls (owner may reverse)

- Holds that carry vs stop (§2). Owner holds stay hard stops.
- `blocks` gates an action, never the chain; only `cost` stops a child.
- `all defaults` covers knowledge items only.
- A non-default answer after the owning run is gone goes to one fix run.
- Delivery in four PRs; `--clear` never ships before the items store.
