---
description: "Part of /adw:build: §3.9, the bug hunt. Read when adw-build.md says; not invoked directly."
---

# /adw:build — §3.9: bug hunt

> Part of the `/adw:build` contract; `adw-build.md` is its entry and its section map says when to read
> this file. Bare `§N` and `Phase N` here mean that contract's sections, whichever file holds them.

### 3.9 Bug hunt — independent and final PRs: one full sweep, check, fix

§3.8 walks the cases the run wrote itself, so it confirms what the run already thought of. A hunt is
the app runner's full sweep, every lane, with no cases: adversarial input, roles, edge states. It costs
more than a walk (a full web sweep takes over an hour), so only a PR that owes one
pays it, **once**.

**Who owes one is not this session's call.** `scripts/adw-merge-gate.py` decides, and §3.7's merge gate
decides again the same way (condition 11): the spec header's `e2e:` (adw-core §2), or, with none,
`repo-profile §21`'s `Hunt paths` against the PR's diff. One Bash call, the spec paths as the merge
gate takes them (§3.7, the merge gate step 1):

```bash
R="$(git rev-parse --show-toplevel)"; python3 "<plugin>/scripts/adw-merge-gate.py" owes --repo "$(gh repo view --json nameWithOwner --jq .nameWithOwner)" --pr <N> --profile "$R/.claude/adw/profile" --spec-path <spec path> [--spec-path <spec path> …]
```

`walk` → no hunt, and nothing prints. `hunt <why>` → go on. Anything else (`hold 11 …`, `error: …`,
no line) → call it once more; still neither → no hunt and no body section, the run-report line carries
`· ⚠ hunt not run — <that line>`, and the merge gate judges the PR on its own.

**It runs when all of these hold:**

- The PR is an independent PR or a final PR, never a sub-PR.
- Its 3.7 state is `ready`, with a verified head. A `blocked` or `failed` PR is not hunted.
- §3.8 is finished with no open `valid` row, or did not apply (`Smoke: none` is hunted too: a backend
  change can break a screen it does not edit).
- `owes` printed `hunt …`.
- The body has no `## Bug hunt` section with a `hunt at` line. A PR is hunted once. A section whose
  one line is `hunt not run — …` may be tried again by a later run, which replaces it. A section with
  a `hunt at` line and a `valid:` line, left by a run that died, goes straight to the fix step below.

**Nothing launches without a runner or a scratch database.** `repo-profile §21` has no `Hunt` row →
record `hunt not run — this repo cannot hunt yet`. Its Data row does not name a scratch database →
record `hunt not run — §21 Data names no scratch database`. A hunt that did not run is a reported gap,
never a pass: the merge gate holds the PR.

**Launch.** Dispatch one `model: sonnet` hunt relay (adw-core §8's Re-execute and relay row,
`subagent_type: general-purpose`), never beside a walk or another hunt. Its brief carries `<N>`,
`$VSHA` written out in full, `repo-profile §21` pasted whole, steps 1, 3, 4, 5 and 6 of §3.8's relay
pasted from `adw-build-smoke.md`, the substitutions below, and `review-core.md` §11's brief floor. The
relay and its runner edit no code, commit nothing, push nothing and post nothing on the PR.

- Before step 3, it checks that §21's Hunt, Hunt max minutes, Driver probe, Wait test, Result,
  Evidence, Audit, Abandon and Build floor rows each hold a value, and that Hunt max minutes is a
  whole number; otherwise it returns `hunt not run — §21 <row> is empty` and stops.
- The Hunt row is the launch line, in place of Launch, with `<N>` and `$VSHA`. No cases file, no
  `--screens`, no `--devices`: the runner takes its default lane cut.
- Hunt max minutes stands in place of Max minutes. The stall check of step 4 applies as it is: a Stall minutes that is not a
  whole number of 1 or more, or one with no Progress row, returns `hunt not run — §21 Stall minutes is not usable` before
  step 3. A hunt has no cases, so it never runs the Cases so far command.
- Every `smoke not run` and `smoke not runnable` return reads `hunt not run` instead.
- Step 5 returns the Result file's path, the evidence directory, the verdict line, every `D` and `G`
  row verbatim, the `Lanes:` line, the Audit's exit code and failing lines, and the minutes.

Driver probe, Wait test, Audit, Abandon, Build floor, Lock and the scratch-database rule are §21's as
they are.

**Not a pass.** An Audit exit other than `0`, no `Lanes:` line, or a `Lanes:` line whose failed-lane
count is not `0` → the result is `hunt not run — <reason>`. A sweep with a failed lane and no defect
has not looked.

**Check every row: `review-core.md` §9's refutation pass**, briefed as §3.8's check is (`model: opus`,
`subagent_type: adw-reader`, one agent, or two when there are more than 4 rows), with three
differences. The claims are every `D` row. A hunt row has no case and usually no spec sentence, so the
chain has four links: (1) the evidence reproduces the state; (2) a spec asks for another state, or a
user would lose data, see wrong information, see what they are not allowed to see, or be unable to
finish the task: anything else is taste; (3) the code at `<VSHA>` that makes the state, as
`file:line`, or `cause not found`; (4) `git diff <BASE>...<VSHA>` causes it (`<BASE>` is §3.2's). The
output is one line per row, `<id> | VALID, OLD, REFUTED or POLISH | <the four links>`:

| Word | Meaning | The record |
|---|---|---|
| `VALID` | real by link 2, and this PR's diff causes it | `valid: D<n> — <links>`, then fixed |
| `OLD` | real, and already there before this PR | `old: D<n> — <claim>`: not fixed, holds nothing |
| `REFUTED` | link 1 or 3 breaks | `refuted: D<n> — <the link that breaks>` |
| `POLISH` | taste | `polish: D<n> — <why>` |

A row with no verdict line goes to one more refuter dispatch; with still none it is `unchecked: D<n>`,
and the merge gate holds it.

**Record it before anything moves the head.** A `## Bug hunt` section in the PR body, right after
`## Smoke result`, or after the opening summary when there is none:

```
## Bug hunt
<verdict line> · hunt at <sha7> · audit <exit> · lanes <the lanes that ran> · <m>m
<the runner's D and G rows, as they came>
<one check line per D row, from the table above>
<the runner's Lanes: line>
evidence: <Result path>, on the machine that ran the build
```

A hunt with no result is the heading and the one line `hunt not run — <reason>`. Then
`gh pr view <N> --json body --jq .body | grep -c '^## Bug hunt' || true` must print `1`.

**Fix the `valid` rows** with §3.8's fix cycle (its steps 1 to 5 under "Fix the valid rows"), with a
count of its own: hunt fix cycle `<c>` is 1 or 2, its commits are `hunt-fix-<c>: <row id> <what>`, and
its red commits go to `hunt-red/<head branch>-<sha7>-<c>`.

- **A row a user can reach by steps on a screen** is appended to `## Smoke` as the next `### AC-<n>`
  case (§3.5), with its `## Screens` line. A `Smoke: none` line is replaced by the two sections. The
  fix line is `fixed: D<n> as AC-<k> in <sha7>, unconfirmed`. When the §3.8 re-walk passes its audit with
  no `valid` row, the orchestrator drops `, unconfirmed` from that line itself: §3.8's record step edits
  only `## Smoke result`.
- **A row no screen reaches** goes to the
  same fix agent with one more obligation: a regression test that fails before the fix and passes
  after it. Once §3.4's re-pass is green, its line is `fixed: D<n> by <test path> in <sha7>`. No such
  test possible → the row stays `valid`.

A `fixed:` line replaces that row's `valid:` line. After a cycle, §3.8 walks the PR again whenever
`## Smoke` has a case: the merge gate needs the last walk at the new head (condition 7). Those walks
count apart from §3.8's three, and a `valid` row one of them finds is §3.8's to fix.

**Code that lands after the hunt** (a hunt fix, an owner reply on a final PR) gets `## Smoke` cases
for what it changed (§3.5), and §3.8 walks them. It never starts a second hunt.

**The bound.** Cycle 3 never starts. A `valid` row that no cycle fixed makes the PR `blocked`, with
`hunt: <v> valid defects — <the first row's id and claim>` and `default: fix them on <head branch>,
then re-run /adw:pr-ready <N>`, laid out and labelled as §3.8's bound does it.

**Run report.** After the smoke flag, the first that applies: `· ⚠ hunt not run — <why>`,
`· hunt fixed <n>`, or `· hunt clean`. Each `old:` row also prints as a `note` line, so a bug that was
already there is not lost.

**Back to the loop:** §3.7 (`adw-build-loop.md`): the merge gate, or the PR stays open.
