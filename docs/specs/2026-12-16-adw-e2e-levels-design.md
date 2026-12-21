# ADW e2e levels: a bug hunt in the pipeline

Date: 2026-12-16. Status: draft, waiting for the owner's approval. No plan, no code yet.

## 1. Intent

The owner wants a real e2e development pipeline: ADW runs the e2e sweep as part of the work, when the
work calls for it or when the owner asks for it with a flag, and shaped by what was built.

## 2. What exists today

- AXCMedApp has a tracked `e2e-sweep` skill (iOS simulators, lanes L1 to L6). Plantoes-app has a tracked
  `/e2e-sweep` command (browser, lanes L1 to L5).
- Both apps have a `repo-profile §21`. ADW runs it as §3.8 (`commands/adw-build-smoke.md`): on an
  independent or final PR with `## Smoke` cases it walks the cases, checks each defect with a refuter,
  fixes the valid ones in at most two cycles, and feeds §3.7's merge gate (conditions 7 and 8).
- Both §21 Launch rows pass `--cases … --lanes L1`. So ADW only confirms the cases it wrote itself.
  The hunting lanes (adversarial input, roles, edge states, backend agreement, offline and realtime on
  iOS) never run from ADW. No flag asks for them.

## 3. Goals

1. Each intent has an e2e level: `walk` (today) or `hunt` (today's walk, then one full sweep).
2. ADW picks the level from the work. The owner can force `hunt` with one flag.
3. The level is visible on the approval surface before the build, and the result is visible on the PR.
4. A hunt finding that this PR caused is fixed and re-proven before the PR can auto-merge.

## 4. Non-goals

- No new sweep runner. Both existing runners are reused.
- No change to how a `walk` PR behaves, or to a repo with no §21.
- No hunt on a sub-PR. No scheduled or whole-app sweep.
- No fixing of bugs the hunt finds that were already there before the PR.

## 5. Anti-goals

- A hunt that runs on every PR. A full web sweep has cost $14 to $33 and over an hour.
- A PR held forever by a bug it did not cause.
- A hunt that did not run reading as a hunt that found nothing.

## 6. Approaches

| | How | For | Against |
|---|---|---|---|
| **A, chosen** | A second launch of the same runner, without `--cases`, after the walk and its fix cycles are done | Hunts the code that will merge. The walk, its audit and merge gate condition 7 stay as they are | One more stack, and on iOS one more build (warm) |
| B | Turn the hunting lanes on inside the first walk | One launch | Mixes hunt rows into a result the merge gate parses; the web case mode refuses other lanes; code fixed after walk 1 is never hunted |
| C | Dispatch `/e2e-sweep` as a separate intent after the merge | Almost no ADW change | Finds the bug after it is on the base branch, which is not a pipeline |

The owner chose the behaviour (ADW picks the level, `--e2e` forces the top one) over a flag-only
version. A over B and C is the author's call.

## 7. Design

### 7.1 Choosing the level

`e2e: walk | hunt` in the spec header, optional, intent-wide like `merge:`. The header has three states:

| Header | Who wrote it | Effect |
|---|---|---|
| missing | nobody, or triage proposed `walk` | `walk`, raised to `hunt` for any PR whose diff matches `Hunt paths` |
| `e2e: hunt` | triage, `/adw:init --e2e`, or `e2e hunt` at the approval gate | every independent or final PR of the intent is hunted |
| `e2e: walk` | only the owner, with `e2e walk` at the approval gate | no hunt, `Hunt paths` included |

Triage proposes `hunt` only in a repo whose §21 has a `Hunt` row, and only when the intent touches login
or permissions, money, or how data is written or deleted, or when it is large (a chain of units that
changes several screens).

The raise by `Hunt paths` is per PR and is written nowhere. §3.8 and the merge gate each match the PR's
real diff against the row, as merge gate condition 4 matches money paths.

A repo with no `Hunt` row behaves as today: nothing is proposed, nothing is raised, nothing is held. One
exception: a typed `--e2e` in such a repo prints `e2e     hunt — this repo cannot hunt yet; the PR will
wait for you` on the approval surface, and that PR does not auto-merge.

The approval surface always prints one line in a repo with a `Hunt` row:

```
e2e     walk — copy change on one screen
e2e     hunt — touches who can see a team's shifts   (adds about 1h)
```

A dispatched child (`/adw:dispatch`) carries `--e2e` through to its `/adw:init` line.

### 7.2 Running the hunt

After §3.8's last walk of an independent or final PR, and before §3.7's merge gate. It runs once, when:
the level is `hunt`, §21 has a `Hunt` row, and the PR has a verified head with no open walk defect. A
PR that is already `blocked` for another reason is not hunted.

A `Smoke: none` PR with level `hunt` is still hunted: a backend change can break a screen it does not
edit.

The runner is launched on the PR at its verified head with its default lane cut, unattended, under the
same lock, probe, wait, abandon and scratch-database rules as the walk. §21 gains one optional row,
`Hunt`, with the launch line and its own max minutes, and one, `Hunt paths`.

### 7.3 What happens to a finding

A refuter checks each `D` row, as for walk rows, with a different bar: a hunt row has no case and
usually no spec sentence (a double submit that saves twice is in no spec). A row is **confirmed** when
the evidence reproduces it and either a spec asks for another state, or a user would lose data, see
wrong information, see what they are not allowed to see, or be unable to finish the task. Anything else
is taste and is treated as `polish`. A confirmed row then answers one more question: **does this PR's
diff cause it?**

| Finding | Result |
|---|---|
| Confirmed, caused by this PR, reproducible by steps on a screen | Becomes a new `AC-<n>` case on the PR, goes through the existing fix cycle, and the re-walk proves the fix |
| Confirmed, caused by this PR, not reachable from a screen (backend agreement, offline, realtime, source-only lanes) | Same fix cycle, and the fix carries a regression test that fails before it and passes after. No such test possible: not fixed, and the PR waits for the owner |
| Confirmed, was already there | Listed under `Found, not from this PR`. Not fixed. Does not hold the merge. Printed on the run report |
| Refuted, or `polish` | Listed with the reason. Nothing else |

### 7.4 On the PR and at the merge gate

The PR body gets a `## Bug hunt` section, separate from `## Smoke result`: verdict, the head it ran at,
lanes run and skipped, one line per finding, the evidence path. The run report line gets `· hunt clean`,
`· hunt fixed <n>` or `· ⚠ hunt not run — <why>`.

`scripts/adw-merge-gate.py` decides whether a PR owed a hunt (the spec header, or `Hunt paths` against
the diff; never the body), and holds a `merge: auto` PR that owed one when any of these is true:

- there is no `## Bug hunt` result, or the hunt did not run or failed its audit;
- a confirmed row caused by the PR is not fixed and re-proven.

A PR is hunted once. Code that lands after the hunt (its own fixes, an owner reply on a final PR) gets
cases for what it changed and a walk of them, which is the re-walk §3.8 already does. It never starts a
second hunt. Condition 7 already requires the last walk to be at the merge head. A PR that was `blocked` when its hunt was due and is unblocked outside
`/adw:build` waits for the owner.

A hunt that cannot run is a reported gap, never a pass.

### 7.5 Per-app work

- **AXCMedApp:** the `Hunt` and `Hunt paths` rows. The skill already runs all lanes; check that an
  unattended full launch provisions, finishes, audits and releases its lock.
- **Plantoes-app:** the same rows. The web full sweep does not take the walk lock today and both reset
  the same staging accounts, so it must take it. It must finish unattended with no Chrome profile open
  (its existing DEGRADED path, Playwright only) and pass `e2e-sweep-verify.sh --final`.

### 7.6 Sweep panes: named and closed

Today both runners name the herdr agent `e2e-<slug>` and never name the pane, and neither closes the
pane when a sweep finishes. Only §21's Abandon, the failure path, closes one.

- Every sweep pane is renamed at dispatch with `herdr pane rename`: `e2e walk #<PR>` or
  `e2e hunt #<PR>` (no PR: the slug in place of the number).
- A walk or hunt that ADW launched: §3.8 closes its pane after the result is read and recorded, on
  every outcome. The evidence is on disk, so nothing is lost. This is in the contract, so a new app
  gets it without writing it.
- A sweep the owner typed by hand: the runner closes its own pane as the last step of its Phase 7,
  after `SUMMARY.md` is written and the caller is notified. A sweep that stopped without a summary
  keeps its pane, so the owner can read why.
- A runner closes only the pane it opened.

## 8. Constraints

- ADW's contract is prose that ships to every repo at once. Version bump, `predicts` line and
  `/reviewing-contract-prs`, per README "Changing the contract". Decision goes in `docs/00-design.md`,
  the flag goes in `README.md`.
- Order: the adw PR first (inert until a profile has a `Hunt` row), then one PR per app.
- Screenshots and data rules are the walk's: scratch database only.

## 9. Left to the builder

- Exact section text, row formats and script flags.
- Whether §7.2 and §7.3 live in `adw-build-smoke.md` or in a new part file read only at level `hunt`.
- The first `Hunt paths` globs for each app. Start from each profile's `§14` risk rows for auth and
  data, and from the merge gate's money rule.
- Max minutes for each app's hunt, from one measured run.
