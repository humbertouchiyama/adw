---
description: "Part of /adw:build: §3.2a, visual verify and the design sign-off. Read when adw-build.md says; not invoked directly."
---

# /adw:build — §3.2a: visual verify

> Part of the `/adw:build` contract; `adw-build.md` is its entry and its section map says when to read
> this file. Bare `§N` and `Phase N` here mean that contract's sections, whichever file holds them.

### 3.2a Visual verify — render, compare, fix; the owner signs off once, after the last unit

**No gate in §3.2 looks at a rendered screen.** A layout file, a style sheet or a view can compile,
pass every test and still draw the wrong screen. This step compares the unit's renders with its
design before verification starts. It is the loop that `idle-hunt-rpg` ran by hand on its HUD
redesign (decision U519 there): render, read the numbers, open an image only where a number fails,
fix, repeat. Most of its cost is the images, so the rules below open an image only for a row that
needs one. **A TRIAL**: the `visual` evidence row (§3.4) records how many rows passed, failed and
stayed unscored.

**It runs when all three hold, and only then:**

- `repo-profile §23` exists. Absent → this section does not run, and nothing about it prints.
- The unit's spec has a `## Visual scope` table with at least one row. `Visual scope: none — <why>`
  → no compare.
- The unit is not a port unit: §20's render loop grades a port unit (§3.1).

**The scoped compare.** The spec names only the states and the areas that its change alters, and
the areas that its change must not alter. One row is one crop of one rendered state:

```
## Visual scope
| id | state | crop | design | limit | check |
|---|---|---|---|---|---|
| V1 | <the state, as repo-profile §23 Renders names its image> | <x>,<y>,<w>,<h> | <design image>[@<x>,<y>,<w>,<h>] | <RMSE, or baseline> | <what the owner sees there> |
| G1 | <the state> | <x>,<y>,<w>,<h> | base | <RMSE, or baseline> | <what the owner sees there> |
```

- A `V` row (compare) is an area that the change alters. Its crop of the render is compared with
  the same area of the design image. `@<x>,<y>,<w>,<h>` gives that area on the design when it is
  in a different place there (`repo-profile §23` Size).
- A `G` row (guard) is an area that the change must not alter. Its crop of the render is compared
  with the same crop of a render of `<BASE>`, made on the same machine (`repo-profile §23` Guard
  capture). A difference there is a regression, not a design question.
- `limit` is a number from `repo-profile §23` Limits, or `baseline` when §23 says that no limit is
  calibrated.
- `check` (optional) is one plain sentence that says what the owner should see in that area
  (`The title reads MERCADOR`). Only the sign-off pack reads it; no compare does. A table without
  the column, or every row of a screen with the cell empty, is valid: the pack then shows the unit's
  summary for that screen. One `check` on a screen shows alone, so fill it on every row of a screen
  that has several. Write no `|` in it: it splits the table cell.
- Every other area of every render is out of scope. No agent compares it, and no agent opens it.

`repo-profile §23` Compare gives one RMSE per row. The result is one table row per crop:
`id · state · crop · RMSE · limit · result`. The result is `pass` (the RMSE is at or below the
limit), `fail` (above the limit), `unscored` (the limit is `baseline`) or `no image` (the state did
not render, or for a `G` row its base render did not: a reported gap, never a pass).

**The implementer runs the loop.** Its brief carries `repo-profile §23`, pasted, and the spec's
table. The rows are the contract: no agent edits a crop, a design image or a limit. The one
exception is the limits commit of the owner's `ok` (below).

0. Before the first code edit, while the worktree holds no code change on `<BASE>`, render each
   state that a `G` row names, and keep those images outside the worktree, as §23 Guard capture
   says. This is the base render. No other worktree is made for it.
1. After §3.2's gates are green, render every state that the table names, with §23 Renders.
2. Compare every row with §23 Compare. Write the result table.
3. Only for a `fail` or an `unscored` row, make a side-by-side image (§23 Side by side) and open it.
   Never open a `pass` row. Never open an area that no row names.
4. Fix every cause that the images show. Go to step 1.

Stop when no row is `fail`, no `V` row is `no image`, and each `unscored` image matches its
design; or when the loop reaches §23 Max rounds. If the loop changed a file, run §3.2's gates
again before you return: a red there is an ordinary fix cycle (§3.2), and the loop runs again after
its fix. Commit. Return the result table, the side-by-side path of each row that is not `pass`, and
the number of rounds. A round is not a fix cycle and is not a §3 boundary. The mutation check
(§3.2) uses the unit's `verify` only, never the compare.

**Who judges what.** The implementer is the one agent that judges an image. Every later agent (the
§3.4 verifier, which the §3.4 or §3.6 driver briefs) runs §23's commands and relays the numbers. A row passes on its
number, never on a model's reading of a screen.

**The owner signs off once, after the last unit**, when `repo-profile §23` Sign-off is `end of run`.
A profile that still says `before verify` runs as `end of run`. The per-unit sign-off is retired:
it stopped each run at its first visual unit, so the owner was pulled back after every unit (three
runs of `idle-hunt-rpg`, 2026-11-20). Now nothing waits while the units build. Each unit runs this
loop, §3.4, §3.6 and §3.7 like any unit, and a chain merges its sub-PRs into `adw/<slug>`. What
waits is every merge of a unit's renders into a base: an independent PR of a unit with a `## Visual
scope` table, and the final PR of a chain that has one, hold until the owner's `ok` (§3.7's merge
gate, condition 10). No such PR reaches the intent's base before the owner signs off. A PR whose
units have no table does not wait.

- **A `fail` row after Max rounds waits for the sign-off.** The unit is not `blocked` for it. §3.4's
  verifier reports the row and does not count it as a red (§3.4). The pack shows it, and `ok` takes
  its measured RMSE as its limit.
- **The pack covers each PR that merges into a base**: an independent PR, and a chain's final PR. The
  §3.4 verifier of such a PR renders every state that its units' tables name, at the verified head
  and at the fork point, and keeps the images in the pack directory (§3.4). A sub-PR's verifier does
  not: the final PR's renders show what the chain ships.
- **The pack is built after the last unit**: every unit of the run has reached a §3.7 state or stays unbuilt at the spending limit (adw-core §7.3), and a
  chain's final PR has run Phase 4's loop and §3.8. Phase 5 builds it before the run report, and the
  run report asks the one question (adw-core §7). A run with no such PR (a chain that halted before
  its final PR) asks nothing: its report carries `note visual sign-off not asked — <why>`, and the
  re-run asks it.

**The pack.** The directory is `<main checkout>/.claude/adw/visual/<slug>/`, outside every worktree,
so Phase 5's cleanup does not remove it. Write a manifest from the PR bodies, never from memory: the
`## Visual result` section (§3.5) of each PR the pack covers, and the evidence block of each unit's
own PR (its sub-PR in a chain). Write it as `manifest.json` in the pack directory, then build the
page, in one Bash call:

```bash
R="$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")"   # the main checkout
K="$R/.claude/adw/visual/<slug>"; S="<plugin>/scripts/adw-visual-pack.py"
python3 "$S" --pack "$K" --manifest "$K/manifest.json"
```

The script's docstring gives the manifest's shape. Fill it this way:

- one `units` entry for each unit with a `## Visual scope` table, in unit order: its `title` from its
  spec; a `summary` of one or two plain sentences that say what the user now sees; and `checks`, the
  `gates`, `mutation`, `cycles` and `visual` rows of its own PR's evidence block, each prefixed with
  its PR number (`#98 gates …`), copied verbatim;
- its `rows` from the covered PR's `## Visual result`, the unit prefix dropped from the id: the
  state, the crop, `design_crop` from the spec's `design` cell (the part after `@`, or empty),
  `check` from the spec's `check` cell (or empty), the RMSE, the limit, the result, `graded` (the PR and pass that measured it) and the three image paths
  from its `image` line, a `none` copied as `none` (the page says why; it is not a missing image);
- `screens` (optional): a plain title for each `state`, as `"<state>": "<plain title>"`,
  written for a person who has not seen the test names; a state with no entry gets its test name in words;
- `prs`: one line for each PR the pack covers, `#<N> <title> · <state> · <its gates row>`;
- `round`: 1, and one more after each note; `note`: the owner's last note, verbatim, or empty.

The script prints `pack <path> · <u> units · <r> rows · <i> images · <m> missing`; `pack failed —
<why>` names the field to fix. Fix it and run the script again. When `<m>` counts images that the
PR bodies name but this machine does not have (the pack was made on another machine, or its folder
was deleted), the `sign-off` line says so (adw-core §7): the owner can answer from the "Numbers" fold of each screen, or
ask for the covered PR's §3.4 verify again on this machine, which renders them. Then put one line first in the
`## Visual result` of each PR the pack covers, one `gh pr edit` each: `pack <path> — on the machine
that made it`. A pack that does not build is not asked about: the run report carries the failed
line as a `note`, and its sign-off line reads `sign-off pack failed`.

**The question is on the run report** (adw-core §7): its `sign-off` line names the pack and the row
counts, and its `Next:` asks for the one answer, unless the spending question takes `Next:` (adw-core §7.3): then the `sign-off` line asks for it. Stamp `T1` just before the report and `T2` on the
answer (adw-core §7.1, run-level). The answer is for the whole run. It is the part of the owner's
reply about the design: an answer to a carried block (Phase 4) or a merge word in the same reply is
not a design note, and `ok` beside them is still `ok`:

- **`ok`** → the run writes the new limits. For each PR the pack covers, in its worktree (a chain's
  close worktree, or the unit worktree of an independent PR; Phase 5 removed it, so re-create it as
  Phase 5 says), each row that is not `pass` and not `no image` takes the RMSE the pack shows for it,
  times 1.05, at least 0.0001 and rounded up to 4 decimals, as the `limit` in its spec's `## Visual
  scope` (the 5% is headroom for render noise: the verifier renders again). A `no image` row keeps its
  limit, and it stays a reported gap. Commit only that change, one commit per branch, as
  `docs(spec): visual limits`, and push. That commit is docs-only: the PR needs §3.4's verify alone
  (its verify driver runs `/adw:pr-ready` §4 and §5 at the new head, with the next `PASS` id, and no review cycle), which writes
  its `visual` row with `sign-off <sha7>` and its `verified` row. Where §3.8 applies to that PR (its
  body has cases), run §3.8 again on the new head, with its screenshot relay: §3.7's gate checks the
  walk and the screens at the head (conditions 7 and 8). Its smoke fix count starts again at cycle 1.
  Then §3.7 for that PR: the merge gate, or the owner's merge. Then print the run report again: with
  no PR left at `sign-off pending`, it asks no sign-off.
- **Any other answer is a note.** It names the units it is for (`u4: …`); a note that names no unit
  is for every unit in the pack. For each named unit, one at a time, dispatch one implementer
  (`model:` by the unit's depth, adw-core §8) in the worktree of the PR the pack covers for it,
  re-created as above. Its brief carries the note, the manifest's `screens` map (a note line names a screen by its title there), the unit's spec and table, `repo-profile §23`, §3.1's Registry files rule written out (where the profile has §24), and
  this section. It applies the note, then runs this loop on the unit's `V` rows only (the worktree
  holds the unit's code, so it cannot render the base for a `G` row; the §3.4 verifier renders it)
  and §3.2's gates, and commits as `fix(design): <the note, in a few words>`. A note is not a fix cycle, and `fix(design):` counts in no cycle counter.
  A commit that changes code voids `ready`: the PR runs §3.4 and §3.6 again, with fresh review-cycle
  counters, and §3.8 again where it applies. Then build the pack again (`round` plus one, `note` the
  owner's words) and print the run report again: it asks again.

**The sign-off does not need this session.** Every fact it reads is durable: the `visual` row's
`sign-off pending`, each PR's `## Visual result` and the pack on disk. A new `/adw:build <slug>`
finds the covered PRs open (Phase 0 step 7), builds the pack again from their bodies, and its run
report asks again.

**With `Sign-off` `none`**, nothing waits and no pack is built. Each `unscored` or `no image` row is
reported: the PR line carries `· ⚠ visual: <u> unscored, <i> no image`.

**A `fail` row with no `ok` is not converged.** With `Sign-off` `none`, a `fail` row after Max
rounds makes the unit `blocked`: `visual not converged — <each fail row, with its RMSE and limit>;
default: look at the images in ## Visual result, then accept those limits, or re-run /adw:init to
extend this intent with a fix-up unit`. As for a port unit (§3.1), the unit still goes on through
3.4, 3.5 and 3.6. That red is never fed back as a fix cycle and never classified by §3.3, and the
unit lands `blocked` with this reason whatever the verifier and the driver return. With `end of
run`, the row waits for the sign-off instead (above).

The table goes into the PR body (§3.5) and into the `visual` evidence row (§3.4), and §3.4's
verifier grades every row again at the verified head.

**Back to the loop.** The unit goes on to §3.3 and §3.4 in `adw-build-loop.md`. Phase 5 comes back
to this file to build the pack.
