---
description: "Part of /adw:build: Phase 3, the per-PR loop (§3 to §3.7). Read when adw-build.md says; not invoked directly."
---

# /adw:build — Phase 3: the per-PR loop

> Part of the `/adw:build` contract; `adw-build.md` is its entry and its section map says when to read
> this file. Bare `§N` and `Phase N` here mean that contract's sections, whichever file holds them.

## Phase 3 — the per-PR loop

```
implement ⟲ gates → verify → open PR → /adw:code-review ⟲ → re-verify → ready | blocked | failed
     ↑________|                            ↑______|
     max 3 cycles                          max 2 cycles
```

A unit whose spec has a `## Visual scope` table runs §3.2a between its gates and verify: render,
compare and fix. The owner's sign-off, where `repo-profile §23` asks for it, comes once, after the
last unit (§3.2a).

An independent PR or a final PR then runs §3.8's app smoke on its verified head, after the state
above is decided, and never on a sub-PR. A defect the smoke's check confirms starts a smoke fix
cycle, at most two per PR (on a final PR, per code-changing owner reply: Phase 4), and each cycle
comes back through gates → verify → review.

**Progress, not elapsed time, terminates a loop** (v2.12; the 45-minute bound it replaces
is design §4.8). Record `date +%s` at **PR start = this loop's first implementer dispatch
(3.1)**, never `gh pr create` (3.5 runs after gates+verify — anchoring there would make
every `⏱` incomparable across runs). That number is **reported, never a trigger**.

Wall-clock cannot tell a slow serialized gate from a confused implementer: an integration suite
may be single-forked by config, a unit suite grows every week, and §3.2 obligates a D3 migration
unit to gates a D0 CSS unit never runs. Gate
cost tracks depth, so a flat budget in seconds binds hardest on the cheapest units — which
is backwards, and is why one unit skipped per-file mutation on **31 changed files** while
nothing enforced anything on a 26-hour run. Ten runs and 34 PRs produced **zero** `adw:failed`
and **zero** `adw:blocked` from the bound, and **zero** surviving `⏱` stamps — the
recalibration dataset §4.8 promised does not exist (retro 2026-08-01). Observed fix depths:
**19** (#828), **4** (#829, a counter reset across resume — Phase 0 step 7 closes that), **2**
elsewhere. So the caps are not a redundant second backstop that made the clock unnecessary;
they are the **only** backstop, they were breached once, and that is the argument for making
them countable rather than for trusting them.

**At every phase boundary (gates → verify → PR open → review → re-verify), evaluate the
six progress conditions, and stamp `date +%s` at each (the phase split the PR-body
evidence block reports is exactly these stamps; one stamp at PR start cannot produce it).
Any one fires → finish the phase in flight, then abort →
`failed` if the PR is not terminal** (or the verdict the script's line names, below)**:**

**`adw-state.py boundary` evaluates them, never a reading of this list.** At each boundary, one Bash
call, every value written out (the gate vector from the gates that ran: `green`, `red` or `not-run`
for each; `--red-cmd`, `--red-test` and `--red-message` the first red's gate command, test id or
`TSxxxx`, and assertion message, raw: the script normalises it; `--repeat` when the boundary closes a fix cycle or a review pass that
pushed; `--env-fault` when §3.3 called the red an environment fault; `--smoke-restart` at a §3.8
smoke fix cycle's first boundary; `--pr 0` before the PR opens):

```bash
R="$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")"; S="<plugin>/scripts/adw-state.py"
python3 "$S" boundary --slug <slug> --pr <N> --phase <gates|verify|pr-open|review|reverify> --gates <name=state,...> --wt "<worktree>" --branch <unit-branch> --base <BASE> --review-cycle <r> [--smoke-cycle <k>] [--repeat] [--red-cmd "<cmd>" --red-test "<test id>" --red-message "<message>"] [--env-fault] [--smoke-restart]
```

It reads the fix cycle from the branch's `fix-attempt-N` commits itself, keeps its rows in
`<git-common-dir>/adw-runs/<slug>/pr<N>.jsonl` (adw-core §1; before the PR opens, `--pr 0` rows are kept per unit
branch and move into it when the PR opens; the same call made twice adds no row), and prints one line. `ok boundary
<b>/16 · …` → go on. `fire <n> failed — <why>` → finish the phase in flight, then `failed`.
`fire <n> blocked — <why>` → `blocked`. `fire 1 stop — <why>` → the review cycle does not start,
and cycle 2's verdict stands (§3.4). The `<why>` is the evidence block's `progress-conditions`
value. `boundary error — <why>` (exit 2) → the boundary is unchecked: print it as a `note` line,
and evaluate the list below by hand at this one boundary, against the earlier rows of that file
(`cat` it). The list is what the script checks:

1. **No cycle beyond the caps.** Fix cycle **4 never starts** — cycle 3 runs, and its
   exhaustion is `failed` (§3.2). Review cycle **3 never starts** — cycle 2 runs, and its
   verdict stands as `/adw:pr-ready` §3 returns it: `ready` when its report-only closure check
   finds nothing to apply, otherwise **`blocked`**, not `failed` (§3.4 verdict routing). The
   closure check is not a cycle — it cannot push, so it crosses no boundary. Smoke fix cycle **3
   never starts** (§3.8): a `valid` smoke row left after cycle 2 is `blocked`. The caps permit the cycle they name; this condition stops the
   one after it.
2. **Repeated error signature.** The red at cycle N carries the same
   `(gate command, first failing test id or `TSxxxx`, NORMALISED assertion message)` as
   cycle N−1. Two consecutive matches is a loop, not progress; it fires *ahead* of the
   3-cap. **Normalise before comparing** — strip numeric and quoted-string literals, so
   `expected 3 to be 4` and `expected 3 to be 5` are the same signature. Comparing raw
   messages does not soften this condition, it disables it: test runners embed received values,
   so almost every attempt yields a distinct string. The test id must match too, which is
   what keeps a genuine two-part fix (different test, same gate) from tripping it.
3. **Gate regression.** A gate **green** at cycle N−1 is **red** at cycle N. Re-run that
   gate alone once first, then route the red through **§3.3's environment classifier like
   any other** — a shared-cache flake between worktrees is an environment fault (`repo-profile §10`)
   and costs no cycle, by §3.3's standing rule. Only a red §3.3 calls genuine consumes a fix
   cycle, and the condition terminates only on a *second consecutive* genuine regression.
   A single one is an ordinary fix cascade — widening a type to clear the type check reds the
   bundler — and killing a unit at cycle 2 of 3 for it would be this rule's version of the
   old clock's mistake. The vector is **three-valued** (`green | red | not-run`): §3.2 stops
   at the first red, so downstream gates are `not-run`, and `not-run → red` is not a
   regression. Only `green → red` is.
4. **Diff oscillation.** For any two `fix-attempt` commits on the unit branch,
   `git -C "$WT" diff <ci> <cj>` is empty — the branch has returned to a tree it already
   had. `git -C "$WT" log --format=%T <BASE>^..<unit-branch> | sort | uniq -d` is the cheap
   form and catches only an exact A→B→A; prefer the pairwise diff, because an implementer
   bundling a revert with its replacement produces a *new* tree every time. **`-C "$WT"`
   and the unit branch by name, never bare `HEAD`** — the orchestrator's own cwd is the main
   repo on `<INTENT_BASE>`, where `<BASE>..HEAD` is empty and the condition can never fire.
   `<BASE>^`, not `<BASE>`, so a revert all the way back to the base tree is visible.
   **Precautionary, not evidenced** — no run has ever tripped it (design §10 v2.12.1).
   Exempt a deliberate `git revert` of a reviewer-rejected fix and a mutation-check restore.
5. **Stall.** Two consecutive boundaries at which the triple
   `(git rev-parse HEAD, gate exit-code vector, gh PR state)` is unchanged (`not-run` slots
   count as unchanged). Nothing advanced and nothing will. Bookkeeping — a PR-body edit, a
   base assertion — is not advancement: it moves none of the three.
   **Evaluate this ONLY at a boundary closing a REPEAT cycle** — a fix cycle, or a review
   pass that pushed. It inherits the carve-out below: a first pass is a completion, and a
   completion legitimately changes nothing. On a green zero-finding unit the triple is
   *supposed* to sit still — `verify` commits nothing, and `/adw:code-review` with an empty
   `toFix` applies, commits and pushes nothing (it posts its clean review comment, which
   moves none of the three) — so an unscoped condition 5 fires on the
   **clean happy path** (gates→verify unchanged, then review→re-verify unchanged) and
   ships the ideal run as `failed`. Nothing else in the six is this easy to invert.
6. **Boundary cap: 16 boundary crossings for one PR** → `blocked` (not `failed` — the work
   is gate-green, just unconverged), `default: re-run /adw:build <slug>`. This is the
   backstop the other five do not provide, and it is deliberately the last resort. A unit
   that never reds a gate spends **zero** fix cycles, so conditions 1–3 never evaluate; if
   it also commits each pass (refactor → re-check → refactor) conditions 4 and 5 never fire
   either — a real shape, not a hypothetical (design §10 v2.12). Count boundaries, not
   minutes: it is the one quantity that
   rises monotonically no matter what the implementer does. **16, not 12:** a fully-loaded
   legitimate run is 5 base boundaries + 3 fix-cycle gate passes + 2 review boundaries = 10,
   and a §3.6 void re-pass adds more — a cap of 12 would trip on a run that did everything
   right. Size it above the legitimate maximum or it becomes the 45 again. A §3.8 smoke fix cycle
   starts the count again, as Phase 4's answer commit does: its fix gates, 3.4 verify and 3.6 review
   are boundaries counted from zero, and §3.8's walks and check are not boundaries. Condition 1's
   smoke cap bounds how many times the count restarts.

**The FIRST pass of a mandatory stage always runs, and no condition above suppresses it:**
the 3.4 verify, the single 3.6 review, **and Phase 4's composition review**. Each is a
completion, not a loop. Two runs shipped PRs unreviewed by reading the old clock literally
on a zero-fix-cycle run (design §10 v2.7 + v2.8); the count is three stages now, not two.

**One clock survives, sized not to bind: 4 hours inside a single phase with no boundary
crossed** → `failed`, classified as an environment fault under §3.3. Sized against the
largest legitimate single-phase run on record (31-file per-file mutation, ~90 min
projected) with ~2.7× margin. Never re-size it from per-PR totals; that is the error the
45 made.

**Be honest about what it can catch.** A subagent that never returns leaves the orchestrator
waiting for a hand-back that never arrives, and a wait has no timeout — so no check of any
kind runs, and this ceiling is evaluated at the *next* boundary, as a post-hoc `failed`
classification rather than a live trigger. It genuinely bounds a phase built of many
returning calls; it does **not** bound a true hang. A hung *gate* is already bounded — the
`Bash` timeout maxes at 600000 ms, and a port unit's backgrounded gate-mode build by its own
deadline (§3.1). If a live bound on subagent hangs is ever wanted, the
mechanism is a `Monitor` poll from this top-level session (`review-core.md` §10 exempts it), not
a number in this paragraph.
**Evidenced once:** five subagents were stopped as `stalled: no progress for 600s` on 2026-09-26,
and each was dispatched again. No run has yet needed the `Monitor` bound.

Every run-report PR line still carries `· ⏱ <N>m`, and §3.4 lands it in the **PR body** where it
survives the session (adw-core §7.2). Reported, not enforced.

**Reading discipline.** File reads are 23% of what enters this loop's window and dispatched
subagent reports are only 10% — dispatching is not what fills the window (design §10 v2.13).
So: a file read in order to **edit** it stays inline, you need the content; a file read to
**answer** something (does this symbol survive, which surfaces does this rename touch) is
what a subagent returns in ~2 KB. Check size first (`wc -c`/`wc -l`) and narrow with
`offset`/`limit` or `grep` — a small read stays inline, where a dispatch would cost more than
it saves and trades a `Bash` call bounded at 600 000 ms for an `Agent` call bounded by
nothing (§3). This governs the orchestrator's own reads; subagent-internal spend is ~4.3×
larger, which **adw-core §8** rules on by tier, not by volume (design §10 v2.15 — and when
measuring any of this, dedup by `message.id`; summing per transcript record multi-counts).
Those percentages describe what **enters** the window per turn; the discipline below is priced
on **re-reading** the accumulated window every turn. Both hold at once: a small read costs
little to add and then costs its size on every later turn of the run.

**Orchestrator discipline — dispatch, classify, count, record. Nothing else.** Three things
this session never does, each measured on five runs 2026-09-10..12 (Plantoes-app
`docs/adw/run-log.md`), where the orchestrator was 60–91% of run cost on a ~300k window:

- **It never runs a gate.** 3.2's gates are run by the implementer in its worktree and returned
  as an exit-code vector with output tails; 3.4's verifier re-executes them; 3.3's
  reproduce-at-base check goes to a `model: sonnet` relay. The orchestrator ran gates by hand
  18–63 times per unit on those runs, every one of which the verifier repeated.
- **It never reads the diff to second-guess a returned finding.** A finding names its file and
  line; if a fact is missing, a `model: haiku` look-up returns it in ~2 KB. `sed`/`grep` over
  the worktree from this session is the reading-discipline failure above, one level up.
  **Phase 4's composition read is the deliberate exception** — the `git show --cc` /
  `git merge-file` replay of a hand-resolved merge is the orchestrator's own act and is read
  by the one who did it (the #853 rule there); this bullet scopes per-PR findings only.
- **It never runs `/adw:code-review` or `/adw:pr-ready` in its own window, and never reads them** (a
  `repo-profile §25` review is the one exception: §3.6). 3.4 and
  3.6 each dispatch a driver. The stretch from the 3.4 dispatch to the verdict was 31–62% of
  orchestrator cost on the four runs with a per-turn attribution, and the three review contracts
  it loads (~100k bytes) then rode along on every later turn.

**Every `Agent` call this loop makes declares `model:` — adw-core §8 owns the table.** Do
not restate it here and do not reason about the tier per dispatch: look it up. The rule
exists because an omitted `model:` is invisible everywhere except the bill (37 unpinned
dispatches were 91% of the `team-active-seat-model` run's subagent cost), and because two
narrower pin rules had already been written and neither generalised.

### 3.1 Implement

**First the spend check**, before a unit's first implementer dispatch and never before a fix cycle's:
`python3 "<plugin>/scripts/adw-spend.py" check --slug <slug> --units <every unit of the intent, merged ones included> --started <how many of them were started before this one> --before-unit`. `ok`,
`goal`, `off` and `unknown` → dispatch. `limit` → this unit and every unit not yet started stay `unbuilt`; adw-core §7.3 says what finishes,
what stops and what the owner is asked. On one chain level, run it before each sibling.

One implementer subagent per PR, working in the provisioned worktree, **pinned by the
unit's `depth:` per adw-core §8** — `model: opus` at D3, `model: sonnet` at D0–D2. Its brief
carries the same wait line as 3.6's driver brief ("wait for every agent you dispatch by
`review-core.md` §10, never by polling") and the **absolute path** of `review-core.md` in the main
plugin's `commands/` folder (`<plugin>/commands/`, written out as an absolute path), since the implementer works from its worktree. It ends,
like every brief this contract dispatches, with `review-core.md` §11's brief floor, pasted (adw-core §8). A
grouped sub-PR takes the tier of its deepest unit. D3 → follow the plan file; D2 → follow
the spec's `## Implementation` section (adw-core §3); D0/D1 → implement from the spec. A unit whose
spec has a `## Visual scope` table also gets §3.2a's loop, its table and `repo-profile §23` in the
brief.
Units sharing a sub-PR: **one commit each, dependency order**. Keep the SAME implementer across fix cycles via SendMessage — the ORCHESTRATOR
counts cycles (caps enforced by prose drift; counted caps do not). A fix cycle re-uses that
implementer at the tier it was dispatched on; never re-dispatch a cycle at a higher tier to
"try harder" — a second consecutive genuine regression is §3's stop condition, not a tier
signal.

**The reviewer's list, in the implementer's brief.** Where the profile has §15, the brief carries its
`Weight above style polish` list and its Blocking severity classes, and this line: "Before your first gate
run, read your own diff against each item, and fix what it finds; the reviewer grades the same list." It
adds no gate and no dispatch: one read of the diff. Review finds real behaviour bugs in large PRs, so the
cheaper place to catch the repeating classes is before the PR opens. A fix cycle's `SendMessage` repeats nothing: the brief already
holds the list.

**Registry files (`repo-profile §24`).** Where the profile has §24, the brief carries its Paths and
its Regenerate command, and this rule, which wins over any spec or plan step that says otherwise:
never write by hand a count that Regenerate writes. After the last edit and before each gate run,
run Regenerate in the worktree, and commit what it changed with the work it follows (in a fix cycle,
in that cycle's commit). Regenerate only reads and writes files, so it is not a gate and needs no
slot (Phase 1). This is what lets two units that share a registry file build in parallel: neither
one holds a hand-picked number that the other's merge would have to argue with.

The unit's spec/plan live UNCOMMITTED in the MAIN repo tree (`/adw:init` writes
documents only): pass their absolute main-repo paths in the implementer prompt —
read-only access breaks no isolation. The implementer's FIRST commit copies the spec
(and its plan file, D3 only) into the worktree at the same repo-relative paths, so each PR lands its
own contract — adw-core §1's durable record becomes true at merge.

**Once that commit exists, the orchestrator DELETES the unit's main-tree originals**
(`rm` the exact spec/plan paths — untracked by contract, so no git surgery). The PR
branch is the carrier from here; a failed/blocked PR still holds them. Leftovers collide
with the merged paths at the next `git pull` — checkout refuses over untracked files
unless byte-identical, and any post-copy edit breaks identity (run-1). Resume is
unaffected: a unit with a PR is enumerated via Phase 0 step 7, not via its main-tree
spec — which is also why extending an intent (adw-core §1.1) reads merged units' specs
from git rather than the main tree.

**Depth-envelope check (D0/D1 units).** After implement, before gates: if the unit's
diff touches any trap domain from adw-core §3's D1 negative list (`repo-profile §11` — any path
prefixes plus the grep proxies, as pinned there), the depth promise is broken — halt `blocked`, PR body:
`depth escalation — diff touched <path>; re-run /adw:init at plan`. "Looks trivial" is
unfalsifiable at triage; the diff is not. A misclassified unit costs a bounce, never a
shipped trap. Count **production** files only, as adw-core §3 does. A diff exceeding the
≤4-production-file bound WITHOUT touching a trap domain
does not bounce — it carries `· ⚠ depth envelope: N source files (spec promised ≤4)` on
its run-report PR line (size is a proxy; the trap list is the risk).

**Port units (`shape: port`, adw-core §3).** This replaces the D0/D1 depth-envelope check above
for a port unit. The implementer's brief carries `repo-profile §20` and the spec's `## Screens`
table, and this loop: if the table has `deferred` rows, first one gate-mode run of §20's Renders
command and then its Score command on each of those rows (joined with `;`, never the fail-closed
`verify`, which stops at its first miss) measures each into the table (a row whose score is missing
from the log stays `deferred`, never a guessed number), committed on its own as
`docs(spec): baselines` after the spec-copy commit; then render
every screen in one fast-mode build, score them all, fix every independent cause the images show,
repeat until each screen passes, or §20's stop rule (which names a round cap) stops the loop; then
one gate-mode round, which is the grade. The implementer returns the number of rounds it ran across
all fix cycles, for the evidence block. **Every gate-mode run of a port unit** — the baseline measurement, the grade round's `verify`,
§3.2's mutation fallback (aggregate check) and §3.4's verifier run — goes through the gate-mode wait
below (`<the verify command>` there is whichever command that run is). A screen still over its ceiling after the grade round halts `blocked` — `port not
converged — <every screen over its ceiling, with its mismatch and ceiling>; default: re-run
/adw:init to extend this intent with a fix-up unit for those screens`, an owner decision, not a fix
cycle. **It does not skip the review.** The unit goes on through 3.4, 3.5 and 3.6 like any unit. Its
render gate is red by construction: that red is never fed back as a fix cycle and never classified
by 3.3, and the unit lands `blocked` with this reason whatever the verifier and the driver return.
Three such PRs merged with no review comment at all (2026-09-24), because the halt came before 3.6. To name every such screen, run §20's Score command on each row once more, joined with `;`
(the fail-closed `verify` stops at its first miss); a row whose score is missing from the log is
unmeasured, and the halt says so instead of guessing a number. The
envelope check swaps the file bound for §20's port surface: a production path outside it, or any
trap domain, halts `blocked` — `shape escalation — diff touched <path>; re-cut the behaviour as a D2 unit`.

**The gate-mode wait.** A gate-mode build can outlast the `Bash` timeout (600000 ms), so it runs in
the background and its exit code is read from a file. Launch, in one Bash call that prints the
directory, the pid and the start time — copy all three as literals into every later call, since shell
variables do not survive between calls:

```bash
D="$(mktemp -d)"; ( ( <the verify command> ); echo $? >"$D/exit.tmp" && mv "$D/exit.tmp" "$D/exit" ) >"$D/log" 2>&1 & echo "$D $! $(date +%s)"
```

Then wait, in one Bash call with `timeout: 600000`, re-issued until it prints `exit`, or `DEADLINE`
(one call ends within 270 s, as in `review-core.md` §10 step 3; `<n>` is §20's Gate mode maximum
minutes, written in as a number):

```bash
lim=$(( <start> + <n> * 60 )); end=$(( $(date +%s) + 270 )); [ "$end" -gt "$lim" ] && end=$lim; until [ -s "<D>/exit" ] || [ "$(date +%s)" -ge "$end" ]; do sleep 5; done; if [ -s "<D>/exit" ]; then echo "exit $(cat "<D>/exit")"; tail -n 60 "<D>/log"; elif [ "$(date +%s)" -ge "$lim" ]; then echo DEADLINE; else echo running; fi
```

`exit <code>` is the result (`mv` is atomic, so the file exists only once the build has finished), and
the scores are in the log tail; read more of `<D>/log` if a row is missing. On `DEADLINE`, kill the
whole tree, in one Bash call:

```bash
tree() { echo "$1"; for c in $(pgrep -P "$1"); do tree "$c"; done; }; kill $(tree <pid>) 2>/dev/null
```

and return `gate-mode build exceeded <n> min`: the orchestrator classifies it an environment fault
(§3.3), not a red. Never poll with `echo` calls: a subagent that polls spends most of its cost doing
it. The brief of every agent that runs a gate-mode build — the implementer, the §3.4 verifier
(its brief is written by the §3.4 verify driver, or by the §3.6 driver on the post-review pass,
each from the brief this session gave it) and `/adw:init`'s port
author — pastes these commands and §20's Gate mode row, and needs no other file for it.

### 3.2 Gates (cheapest first, run in the worktree by the implementer)

The gate list and its ordering live in `repo-profile §5`; which gates a given diff obligates lives
in `§6`; the single-test invocation traps in `§12`; the environment-fault list in `§10`; worktree
provisioning in `§4`. Read them before the first gate — they are the contract. `<BASE>` is
`adw/<slug>` for a sub-PR, otherwise the chain's origin base.

**The implementer runs them** — the list, the order, the obligation rule, the `[slow]` rule below and, when `repo-profile §5` names a gate script, review-core §4's gate-script rule (read that section alone, as the entry file says) go in its brief —
and returns the exit-code vector with the tail of each red. The orchestrator classifies (3.3),
counts, and feeds back; it does not re-run a gate to check the report. Independence is 3.4's
job, and it is the point of 3.4: a re-run in this window is neither independent nor cheap
(§3 discipline). The mutation check below is the implementer's too; 3.4's verifier repeats it.

**A gate `repo-profile §5` marks `[slow]` belongs to 3.4's verifier, not to the implementer.** The
implementer runs every other gate the diff obligates. It returns each marked gate as
`<gate> skipped: slow` in its vector, and that slot counts as `not-run` for §3's conditions. The
unit's `verify` is what the implementer iterates on meanwhile (adw-core §2). 3.4's verifier runs
the marked gate (`/adw:pr-ready` §4.3). **One exception:** in a fix cycle that a marked gate's genuine
red started, the implementer runs that gate after its fix, to confirm the fix. A red that starts no
fix cycle starts no such run: a port unit's render red (§3.1), `/adw:pr-ready` §4.2's clean-checkout
evidence, and a baseline red (§3.3). A `skipped: slow` slot is not "a report missing an obligated
gate's row". That rule is for the verifier's report (§3.4), not for the implementer's vector. A
`skipped: slow` slot does not hold back the mutation check below either: "the gates first go green"
means every gate the implementer runs.

Three properties hold in every repo, whatever that file declares:

- **Cheapest first.** Ordering is not cosmetic; a type error found in ten seconds must not cost a
  full test run.
- **Conditional gates are computed from `git diff --name-only <BASE>...HEAD`, never judged.** A gate
  the diff reaches is not optional because it looks unrelated to the change.
- **A gate that inspected nothing is not a pass.** Where a repo's audit-style gate can be handed an
  empty scope, `repo-profile §5` states how to opt in explicitly. Reaching for that opt-in to turn a
  real code change green reinstates the exact lie the exit code exists to close.
- **Mutation check (design §2.2(5)) — the unit's `verify` must be able to fail.**
  **Commit first — never neutralise uncommitted work.** The restore step
  below is `git checkout <unit-branch> -- <path>`, which replays a real commit; run
  it against a `<unit-branch>` that never received the WIP and it silently replays
  `<BASE>` instead, discarding the uncommitted edit with nothing left to recover.
  `git stash` is not the fix: it is already banned in `adw-build.md` ("**Never:** `git stash`
  (repo-global, shared across worktrees)"), and for a unit with no commit yet it
  also empties `git diff --name-status <BASE>...HEAD` below, which skips the check
  outright instead of protecting the WIP. Commit the unit's current state instead —
  a throwaway `wip:`-prefixed commit is fine (squash or amend it into the unit's
  implementation commit before §3.4 derives `$VSHA` — never after, or the rewrite
  mismatches the pinned head and the unit goes `blocked` at merge; the `wip:`
  prefix keeps it out of the `fix-attempt-N` / `fix(review):` counters). This has
  already cost a unit its own file: a one-commit-at-the-end port unit ran this
  check pre-commit, the bare checkout replayed `<BASE>`, and the file had to be
  rebuilt from memory and spec fragments rather than recovered (run-log 2026-09-22,
  native-assistant-redesign u7, `AssistantChatScreen.kt`). Once the gates first go
  green **and the unit's current state is committed**, neutralise the unit's
  changed PRODUCTION files (tests stay),
  scoped by `git diff --name-status <BASE>...HEAD`: `M`/`D` paths →
  `git checkout <BASE> -- <path>` · `A` paths → `git -C <worktree path> rm -qf -- <path>` (the file
  does not exist at `<BASE>`; a plain `checkout <BASE> --` pathspec-errors on it and can leave a
  partial revert). Re-run the unit's `verify` command — it MUST go red. Then restore the mirror
  image: `M`/`A` → `git checkout <unit-branch> -- <path>` (in a verify worktree:
  `$VSHA`) · `D` → `git -C <worktree path> rm -qf -- <path>` again. After the restore,
  `git -C <worktree path> status --porcelain` must print nothing. **Write the worktree path out as
  a literal, and never delete with `rm`:** `rm "$VAR/<path>"` is refused by a permission check
  whenever the variable is one it cannot resolve, which stopped this check 34 times in 16 sessions. (File-level neutralisation is deliberately coarser
  than design §2.2(5)'s line-scoped wording; for grouped same-file units it conflates
  the units' changes — accepted, the check asserts only that each verify CAN fail.)
  **A port unit runs this check, and the per-file sweep, with its `verify` in `repo-profile §20`'s
  fast mode**, so the sweep stays affordable. Run the fast-mode `verify` on the unneutralised code
  first: if it is not green there, a red after neutralising proves nothing — run the whole check in
  gate mode instead, aggregate check only: the per-file sweep is skipped and the PR line carries
  `· ⚠ sweep skipped (gate mode)`. §3.4's verifier repeats the check the same way and still runs the
  unit's `verify` once in gate mode. Each gate-mode run uses §3.1's wait.
  A verify still green against neutralised code is vacuous — feed it to the implementer
  as a genuine red (the test, not the code, is wrong; it counts as a fix cycle). Skip
  only for verify forms with no test to mutate (tsc/grep proofs — design §5.2's
  human-owned residue); the 3.4 verifier's re-run includes this check. This gate is
  what makes the thinner think-side depths (D0/D1) safe: it mechanizes the
  discriminating-verify property the D2+ critical pass provides by hand.
  **Then iterate per file** (skipped only in a port unit's gate-mode fallback, above): neutralise each changed production file ALONE and re-run
  `verify` — a file whose lone neutralisation leaves verify green is mutation-blind;
  carry `· ⚠ mutation-blind: <path>` on the PR/run-report line. Aggregate-green stays the hard
  red; per-file blindness is a flag, not a bounce — some files (a CSS rule, a type
  union) have no test that can see them, and the flag says so honestly. `mutation-blind`
  fires on roughly a quarter of pipeline PRs — the check earns its keep routinely
  (design §10 v2.12).
  Cost is `verify` × N files. **No clock may cut this check** (a port unit's gate-mode fallback is the one flagged carve-out) — the per-file sweep is N
  first passes on N distinct files, not loop iterations, and design §5.2 credits the mutation-proof
  as the *sole* system-level detector of a lying gate ("not via the verifier, which re-runs
  the same blind gates") for the exact failure class the design exists to prevent. Trading
  it for a costing proxy inverts the deliverable. **Bound it by file count instead: mandatory
  at D0/D1** (a port unit's gate-mode fallback excepted); above **2 changed production files** (the count, not the depth — §3.1 lets a
  D1 unit exceed its ≤4 promise without bouncing) iterate **8 files** and report what you covered —
  `· ⚠ mutation per-file 8/31` — so the signal degrades gracefully at every diff size
  instead of dropping to zero above a threshold. **Select those 8 by inverse test
  proximity, never by diff size:** changed production files with no sibling `__tests__`
  entry and no same-name `*.test.*` first, remaining slots by delta. Blindness correlates
  with untested surface, not with line count — a blind CSS rule is small by construction and
  would never rank in a largest-delta top 8. Ranking by delta
  spends the whole budget on the files most likely to already have tests.
  The covered/total ratio goes in the PR body's
  evidence block (§3.4), never terminal-only: "ran, unreported" and "never ran" must stay
  distinguishable.
- e2e narrowing is a standing practice, not a clock concession → **narrow the spec selection
  to the touched surfaces rather than dropping the gate** (design §4.2), and carry
  `· ⚠ e2e narrowed to <specs>` so a shrunk surface leaves a trace — the mutation skip has
  always been flagged and this one never was. Baseline-red e2e
  (the red reproduces at `<BASE>`, by §3.3's test) ⇒ skip the e2e gate for this unit and carry
  `· ⚠ no trustworthy gate sees this unit's correctness` beside §3.3's `· ⚠ baseline red` flag —
  the approval gate already approved
  the targeting (design §2.1/§2.2); a baseline-broken suite never terminates a unit.
- Gate commands with `cd` run as subshells against the worktree path — never a bare persistent
  `cd`. `repo-profile §5` writes each one in that form.
- Each red gate → Phase 3.3 classifier FIRST → if genuine, feed the output to the
  implementer → fix lands as its own commit `fix-attempt-N: <what>` (a failed PR must be
  reviewable as `feat` + `fix-attempt-1..3`, never one blob) → re-run from the failed
  gate. Third cycle exhausted → `failed`.

### 3.2a Visual verify — in `adw-build-visual.md`

Where `repo-profile §23` exists and a unit's spec has a `## Visual scope` table with at least one row,
§3.2a runs between this unit's gates and its verify. Its text is in `adw-build-visual.md`: read that
file in full before you write the unit's implementer brief (§3.1), which carries §3.2a's loop, unless
this session read it already and has not been compacted since. With no §23, or no such table, skip
§3.2a and read nothing.

### 3.3 Environment faults abort; they never consume a cycle

Classify every red BEFORE feeding it back — an implementer holding only red output and
its own diff WILL edit source. Abort as environment fault (`failed`, PR body names the
fault, no fix cycle spent):

- any fault in the per-repo list at `repo-profile §10` — dependency/link resolution failures, a
  database or service that is down, a missing env file, a served-build or port unavailable
- a port unit's gate-mode build that outlasts §20's Gate mode minutes (`gate-mode build exceeded <n>
  min`, §3.1)

**A baseline red is neither a fault nor a fix cycle: the unit goes on.** A gate is *baseline red*
when it is red at `<BASE>` too and the unit added nothing to it: every failing test id in the
unit's run (for a gate with no test ids, every error line, normalised as §3 condition 2
normalises) also fails at `<BASE>`. To know, a `model: sonnet` relay runs that one gate once
against a base checkout and returns its failing ids — the orchestrator runs no gate, §3. The relay
runs the gate whether or not `repo-profile §5` marks it `[slow]`. Then:

- every id also fails at `<BASE>` → skip that gate for this unit and carry
  `· ⚠ baseline red: <gate>` on the PR's run-report line and in its body. Never `failed`, never
  `blocked`, never a fix cycle;
- an id that does not fail at `<BASE>` is the unit's own: a genuine red, fed back as one.

Run that relay once per gate per `<BASE>`, and paste `known baseline red: <gate> — <failing ids>`
into every later brief that runs gates (implementer, 3.4 verify driver, 3.6 driver), so no agent proves
it again. A verifier's `baseline red` row (`/adw:pr-ready` §4.3) is the same proof: the verifier ran
the gate at `<BASE>` and every id matched. Paste its line the same way, so the next pass of the
unit does not run that gate at `<BASE>` again. After a sub-PR merges, `<BASE>` is the new integration tip: run the relay again for
any gate on the list before pasting, and drop the line for a gate that is green there. The same condition used to end three ways — `ready` on one PR, `blocked` on four, and the
`failed` this section prescribed on none — and eight sessions re-proved one red (2026-09-20 to
10-01).

These wear a test-failure disguise — connection-refused output reads like a red test.
The classifier is the orchestrator's job, not the implementer's.

### 3.4 Verify — re-execution, never a second opinion

**Runs `/adw:pr-ready` §4 — the independence pass.** That file owns the mechanism: resolution
of the verified head **`$VSHA`** (`git fetch origin` → `git rev-parse
origin/<unit-branch>`; the reviewer pushes to origin and the local unit branch never
advances — `$VSHA` is the symbol 3.6 and 3.7 both key on), the gate-file tripwire and its
`clean-checkout evidence` fallback — on a hit that is the **A/B pair**, the PR's own gate
files and base's restored, never one run — the detached fresh checkout and its gate-file
restore, the sonnet-pinned relay verifier, the per-gate evidence table, and the rule
that a report missing an obligated gate's row is a red, never a green. Do not restate any
of it here — one copy, and this file is the caller.

**Dispatched, never run in this session.** Every 3.4 pass is run by ONE verify driver,
`model: sonnet` (adw-core §8's Drive row), `subagent_type: general-purpose` (it dispatches the
verifier). That is the `v1` pass before 3.5 opens the PR, and every later pass this contract runs
with no review cycle (§3.2a's `ok`, Phase 4's docs-only answer commit). The pass after a review is
not this one: §3.6's driver runs it inside `/adw:pr-ready <N> apply`. This session reads neither
`pr-ready.md` nor `review-core.md` for it: the driver reads them in its own window, which closes
when it returns. Its brief carries:

- the absolute paths of `pr-ready.md` and `review-core.md` in the plugin's
  `commands/` folder (`<plugin>/commands/`, absolute), and of every profile file (the `profile` lines this session was given, written out as absolute paths), and this order: "Read
  `pr-ready.md` §1, §4 and §8, then `review-core.md` and the profile, as §1 says. Run §1's setup,
  §4 and §8 with the values below, and nothing else of that file. Before the PR exists there is no
  `<N>`: skip §1's `gh pr view` and its state check, and use the head branch as `<headRefName>`."
  On a pass after 3.5, the brief gives `<N>`, adds §5 to the list ("then §5, and print its
  open-findings lines"), and drops the sentence about a missing `<N>`;
- `BASE`, `PASS` and `REF` (below) and the head branch (the unit branch; `adw/<slug>` for a final
  PR), written out, and no `PRIOR`: a 3.4 pass
  runs in full;
- the unit's `verify` command and the three items below that the verifier's report must ALSO
  carry (the mutation check, a port unit's render grade, a unit's visual rows), written out with
  what each needs, for the driver to paste into its verifier's brief;
- every `known baseline red` line (§3.3);
- "Wait for every agent you dispatch by `review-core.md` §10, the verifier's long form, never by
  polling, and end every brief you write with `review-core.md` §11's lines. Print no Layer 1
  (`/adw:pr-ready` §7). Return exactly the block below, nothing around it.";
- the return block below, and `review-core.md` §11's brief floor, pasted (adw-core §8).

The return, in this order:

```
pass       <PASS id> <40-char $VSHA, from /adw:pr-ready §4.1>
verify     green | red — <first red gate> | blocked — <reason: the §4.2 tripwire with its files, or another>
<the per-gate table: command · exit code · output tail, one row per obligated gate; on a §4.2 hit, both A/B tables under their `clean-checkout evidence — NOT verifier-green` header>
<the mutation rows; a port unit's render-grade row; a unit's visual table and its `image` lines>
<each `baseline red` row with its failing ids>
<on a pass with §5: its open-findings lines>
<§8's line: cleanup clean | CLEANUP INCOMPLETE <paths>>
```

or one line, `VERIFY NOT COMPLETE — <why>`, when the verifier did not report (`review-core.md`
§10 step 5).

**Check the return, then use it.** It has its `pass`, `verify` and cleanup lines, and its sha
equals the pushed head: `git fetch origin && [ "<the sha>" = "$(git rev-parse origin/<head branch>)" ]`,
one Bash call, the sha and the head branch written out. A return that fails the check,
or reads `VERIFY NOT COMPLETE`, is a pass that did not run: dispatch the driver once more, with the
next `PASS` id. A second such return → the unit is `blocked`, `default: re-run /adw:build <slug>`.
The return's sha is `$VSHA` from here on. A `CLEANUP INCOMPLETE` line goes on a run-report `note`
line. Each red row goes to §3.3's classifier; this session never re-runs a gate to check one (§3).

A tripwire hit still routes to `blocked` (3.7) whichever way A and B land; what the pair
changes is the PR body, which must say **which** run disagreed, or that both were green
and the PR therefore needs a signature rather than a fix.

**The verifier runs every gate the diff obligates, including the ones `repo-profile §5` marks
`[slow]`** (`/adw:pr-ready` §4.3). This pass is where those gates run (§3.2). A report missing an
obligated gate's row is the verifier's red. The implementer's `skipped: slow` slot (§3.2) is not
one.

The driver's brief supplies the parameters `/adw:pr-ready` §1 declares, and adds what only the
pipeline knows. The list starts with those brief items; from "Where the evidence lands" on, it is
what this session does with the return:

- **`BASE`** — independent → `origin/<INTENT_BASE>` head · sub-PR →
  `git merge-base origin/adw/<slug> <unit-branch>` · final PR → `origin/<INTENT_BASE>` head
  with the full-branch diff (`git diff origin/<INTENT_BASE>...origin/adw/<slug>`). This is the
  per-PR-type placeholder Phase 0 step 5 warns not to conflate with `INTENT_BASE`; it is
  why `/adw:pr-ready` takes `BASE` as an override rather than always deriving it from
  `baseRefName`.
- **`PASS`** — `v1`, `v2` for the post-review re-pass, `v3+` for a void re-pass (3.6).
- **`REF`** — `<slug>-uNN` (grouped: `<slug>-uNN+uMM`); for a chain's final PR (Phase 4),
  `<slug>-close`. This pass runs BEFORE 3.5 opens the
  PR, so `/adw:pr-ready` §1's default `<N>` does not exist yet; §4.3 names the worktree and §8
  sweeps it, both off `$REF`. Pass the same value to every `PASS` of the same unit. Phase 5's
  cleanup finds a verify worktree, and its DerivedData, only by these two shapes.
- **The mutation check.** The verifier's report must ALSO carry §3.2's red-then-restored
  pair, plus the per-file iteration where §3.2 makes it mandatory, and for a port unit the mode
  the check ran in (`fast` or `gate`; `gate` means the per-file sweep was skipped). It stays here rather
  than in `/adw:pr-ready` because it is keyed on the unit's declared `verify` command — a
  contract field a generic PR does not have. A report missing it is a red, by the same
  rule as a missing gate row.
- **A port unit's render grade.** The verifier's report must ALSO carry the unit's `verify` run
  once in gate mode at `$VSHA`, with its exit code, waited on with §3.1's wait block and §20's Gate
  mode row, both pasted in its brief. A report missing it is a red, by the same rule as a missing
  gate row — except `gate-mode build exceeded <n> min`, which is an environment fault (§3.3).
- **A unit's visual rows (§3.2a).** The verifier's report must ALSO carry §3.2a's result table at
  `$VSHA`, one row per row of the spec's `## Visual scope`. Its brief carries `repo-profile §23` and
  that table, pasted (a final PR: its `V` rows only, Phase 4; with Sign-off `end of run`, every row,
  for the pack's images below). In `$VWT`, right after the gates at
  `$VSHA`, render the states with §23 Renders and copy each image to a directory outside `$VWT`
  (§23 Guard capture) at once: Renders writes to one path per state and the next render would
  overwrite it. Compare the `V` rows. Do the `G` rows last: after §3.2's mutation check and every
  other step that needs `$VWT` at `$VSHA`, run `git -C "$VWT" checkout --detach "$(git -C "$VWT"
  merge-base "$BASE" "$VSHA")"` (the fork point, the commit the implementer's base render used,
  not the base's tip), render the states of the `G` rows, copy those images outside `$VWT`, in the directory of §23 Guard capture
  under another name (a state that does not exist at the fork point: the `G` row is `no image`, as
  §23 Guard capture says), and compare each `G` row's crop of the head copy with its crop of the base copy.
  Then run `git -C "$VWT" checkout --detach "$VSHA"` again. The verifier opens no image. A `fail`
  row is a red, by the same rule as a red gate, except a row that §3.2a already landed `visual not
  converged`, and, under `repo-profile §23` Sign-off `end of run` (or `before verify`, which reads
  the same, §3.2a), a row that was already `fail` in the unit's last result table: it waits for the
  sign-off. The brief carries that table and this exception, in these words. An
  `unscored` or `no image` row is reported and is not a red. A report missing the table is a red, by the same
  rule as a missing gate row.

  **The pack's images (Sign-off `end of run`, on an independent PR or a final PR only).** This
  verifier also renders, at the fork point, the state of every row it did not render there yet (a
  final PR: the states of its units' `G` rows too, for the images only; it still grades its `V` rows
  only), and it copies every image it rendered, at `$VSHA` and at the fork point, into the pack, not
  into a scratch directory. Make the two directories in one Bash call, before the first render (the
  `.gitignore` keeps the pack out of `git status`):

  ```bash
  K="$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")/.claude/adw/visual/<slug>"; P="$K/renders/<REF>-<PASS>"; mkdir -p "$P/head" "$P/base" && printf '*\n' > "$K/.gitignore" && echo "$P"
  ```

  It returns, after its table, one line for each row of every unit's table: `image <id> · before
  <path or none> · after <path or none> · goal <design image path, or base>`, each path absolute
  (a state that does not exist at the fork point is `before none`). On a final PR, `<id>` carries its
  unit, as its table does (`image u2 V1 · …`).
- **Where the evidence lands: the PR body, not only a comment.** Copy the per-gate table
  and the mutation row into the PR body at 3.5 (re-pass → edit the body). A review comment
  is the wrong home for the one artifact that has to outlive the run: three PRs across two
  runs reported the mutation row in a comment on one PR and nowhere on the others, and
  nothing could tell afterwards whether the check ran and went unreported or never ran
  (retro 2026-08-01, #838/#841 vs #839). The body is fetchable by `gh pr view --json body`
  forever, survives a re-review that posts a fresh comment, and is where a human merging
  three days later actually looks.
- **The evidence block.** Alongside the table, the body carries one fenced block — the
  whole durable record of how this PR was built. Every field is already computed mid-run;
  cost is one `gh pr edit` per pass. This is what makes the §3 progress conditions
  auditable in the next retro, and it is why they are enforceable at all: a stop metric
  nothing preserves is the exact failure the 45-minute bound died of.

  ```
  contract   <CONTRACT_SHA>            depth D2       resumed-from 0
  tier       orchestrator sonnet · author sonnet · impl sonnet · level u2+u3
  cycles     fix 1/3 · review 1/2      progress-conditions none fired
  phases     implement 9m · gates 14m · verify 7m · review 21m · reverify 6m
  owner-wait 0m
  asks       shown 3: owner 1 · default 1 · delegated 1 · auto-decided 4
  gates      <one field per repo-profile §5 gate the diff obligated: name + exit code>
  mutation   aggregate red · per-file 4/4
  artifact   plan 260L / diff 71L = 3.66x
  open-findings none — read 4 comments
  pass       v1 <40-char sha>
  ```

  A port unit's block reads `depth D1 · shape port`, its `cycles` row adds `rounds N` (the unit's total across fix cycles), its
  `mutation` row ends `· fast` or `· gate` (the mode that graded discrimination; `gate` means the per-file sweep was skipped), and its `gates`
  field adds `render gate-mode <exit code>`, so the TRIAL (adw-core §3) leaves a record.

  A unit with a `## Visual scope` table (§3.2a) gets one more row, written from the last pass's
  table and the implementer's rounds (the orchestrator holds them from the implementer's return, and keeps the
  earlier `visual` row of the body as its record after a compaction), and replaced by each later pass: `visual     rows <n> · pass
  <p> · fail <f> · unscored <u> · no image <i> · rounds <r> · sign-off <state>`. `<state>` is `none`
  when `repo-profile §23` Sign-off is `none`. With `end of run` (§3.2a) it is `pending` on a PR the
  pack covers (an independent PR, a final PR) until the owner's `ok`, then the `<sha7>` of its
  `docs(spec): visual limits` commit; and `final` on a sub-PR, whose sign-off is its final PR's. §3.7's
  merge gate holds a PR whose row reads `sign-off pending` (condition 10). A final PR's row reads
  `rounds <sum of the units' rounds>`, and the units' own rows stay in their PR bodies.

  A re-pass that `/adw:pr-ready` §4.0 reused writes `reverify reused <PASS id>` in place of
  `reverify <N>m` in `phases`, and keeps the reused pass's `gates` and `mutation` rows.

  A PR that §3.8 applies to gets one more row after each walk, written by one more `gh pr edit`
  and replaced by the next walk's: `smoke      walk <k> · <d> defects (<b> blocking) · <g> gaps ·
  valid <v> · refuted <r> · fixed <f> (<u> unconfirmed) · cases <passed>/<total> · audit <exit> · <m>m`, or
  `smoke      not runnable: <reason> · fixed <f>`, or `smoke      not run — <reason> · fixed <f>`. The counts
  are the last walk's, except `fixed`, which counts every row a smoke fix cycle fixed (`<u>` of them
  with a `fixed:` line still ending `, unconfirmed`, §3.8), and `<m>`,
  the minutes of every walk. No other PR carries the row.

  One row from the first body on: `pass       <PASS id> <40-char sha>`, the last pass that ran its
  gates and the `$VSHA` it checked. 3.5 writes it with the body, from the `pass` line of 3.4's
  driver return. Each later pass that runs replaces it by one `gh pr edit`: a 3.4
  pass, and a 3.6 re-pass that returned no `pass: reused` line (from the 40-char head that §3.6's
  assertion matched). A reused pass leaves it. Never write it from a `git rev-parse` of the branch
  taken at any other time. §3.6 reads `PRIOR` from this row.

  Two more rows, each by one more `gh pr edit`, each replaced by the next write:
  - `verified   <40-char sha>`: written at §3.7 when the PR reaches `ready`, or `blocked` with a
    driver-returned `verified <sha7>`, from `$VSHA`, never from a fresh derivation. §3.7's merge
    gate and its sub-PR procedure compare the head against it.
  - `merge      merged <merge sha7> · base unmoved`, `· base trial ok at <base sha7>` or `· registry
    overlap ok at <base sha7>`, or
    `merge      hold <n> — <reason> · at <head sha7>`: written by §3.7's merge gate on an
    independent or final PR. `<n>` is the gate's condition number 1–10, or `call` for a denied or
    failed merge call. §3.7's owner-word merge writes `merge      owner-merged <merge sha7> ·
    base unmoved`, `· base trial ok at <base sha7>`, `· registry overlap ok at <base sha7>` or `·
    overlap re-reviewed at <base sha7>` instead: it is not an auto-merge, and `scripts/adw_analyze/metrics.py` must not count it as one
    (its `merged` match is anchored at the start of the row). It stays in the denominator of
    `outcome.auto_merged_share`: the gate was reached and the owner merged.

  `owner-wait` is the decisive one: it is the single bit that distinguishes a 21-hour
  owner gate from a 21-hour stalled pipeline. Git already exposes the *gap* via commit
  timestamps; only the attribution is missing, and three retros failed on exactly that
  (design §10 v2.12). **Measure it, do not default
  it to `0m`:** any halt that waits on the owner *while this PR is in flight* stamps its own
  `T1`/`T2` pair (adw-core §7.1's mechanism, charged to the unit rather than to the run) and
  `owner-wait = Σ(T2ᵢ − T1ᵢ)` over that PR's pairs; subtract it from the per-PR `⏱`. A field
  reported without being measured is the shape §4.8 just retired the clock over.
  `resumed-from` is the recovered cycle count, not `0` by default — see Phase 0 step 7.
  `asks` is the init handoff's `asks` line (adw-core §7), copied verbatim, the same in every PR of the
  intent; a build not reached through adw-init Phase 5 step 3 (`approve`, or a gate adw-init Phase 2 skipped) writes `asks n/a — fresh /adw:build`, and one whose handoff is no longer in context writes `asks n/a — handoff not in context`. Never rebuild the line.
  `open-findings` is `/adw:pr-ready` §5's result: `none — read <n> comments`, or one
  `closed: <file:line> — <guard>` per graded finding, copied verbatim from the driver's return.
  `tier` records the session's own tier (`ORCH_TIER`, Phase 0 — the one cost term no dispatch
  line carries) and the tiers adw-core §8's depth gate actually selected, and `level` the
  sibling units this one built alongside (Phase 1) — `level none` when it built alone. Both
  are dispatch-time facts that exist nowhere else once the session compacts, and both are
  the sample any later "did the cheaper tier / the concurrency cost us anything?" question
  has to be answered from. the run report's `note tier` / `note level` lines mirror these for the
  terminal; the body is the copy that survives.
  This block is **not** a run database: no file, no directory, nothing to maintain
  (design §5.1 forbids the file, not the PR body).
  On a `blocked`/`failed` PR the body is the PR body template — put the block inside the `<details>` fold,
  never above the decision line (adw-core §7's PR body template).
- **Verdict routing.** `/adw:pr-ready`'s `blocked` maps to adw `blocked` (3.7). A red gate
  goes to the 3.3 environment classifier FIRST; only a genuine red becomes a fix cycle.

Fork-point verification is the accepted bound: an independent/final PR is verified
against its fork point, never re-synced to a base that moved afterwards (3.5
declares that EXPECTED — design §4.8). With `merge: hold`, the human merge gate owns the
residual semantic-conflict risk. With `merge: auto`, the run owns it, through §3.7's trial
against the base (step 2 and 3 of the merge gate).

### 3.5 Open the PR (always non-draft)

- Sub-PR: base `adw/<slug>`, title `[adw <slug> uNN] <unit title>`.
  Independent: base `<INTENT_BASE>` (Phase 0 step 5), title
  `[adw <slug> uNN] <unit title>` (grouped:
  `[adw <slug> u2+u3] <title>`). Final PR: base `<INTENT_BASE>`, title
  `[adw <slug>] <intent title>`. Every adw PR carries the bracket prefix — resume
  (Phase 0 step 7) AND extend-mode's id/state recovery (adw-core §1.1) both parse it.
- **Assert the base you asked for is the base you got** — `gh pr create` silently defaults
  to the repo's default branch when `--base` is omitted or misspelled:
  ```bash
  gh pr view <N> --json baseRefName --jq .baseRefName    # must equal the base above
  gh pr edit <N> --base <the base above>                 # only if it does not
  ```
  A non-default `INTENT_BASE` is exactly when this drifts, and the failure is invisible in
  the PR list: an independent unit of a non-default-base intent opened against the
  **default base** 1h51m before that base was absorbed, so the unit shipped to a branch its
  own spec never targeted (design §10 v2.8). **If `INTENT_BASE` merged into the default base
  mid-run** — `git merge-base --is-ancestor origin/<INTENT_BASE> origin/<default base>` succeeds —
  retargeting the remaining PRs to the default base is correct, but it is a decision, not a
  default: name it on the run report `note` row so the topology stays readable afterwards.
- Stale-base recheck at open (the base moves under long runs):
  `git fetch origin`, then a moved `origin/<INTENT_BASE>` is EXPECTED — proceed and let
  `/adw:code-review` handle the moved base at its end (design §4.8). Abort to `blocked` only
  on the pathological case: the PR's target branch is no longer an ancestor of HEAD
  (`git merge-base --is-ancestor <target> HEAD` fails — someone force-moved the base).
- **Measure the artifact ratio at open** (the diff finally exists here, so this is the
  only place it is real): CODE diff lines = `git diff --shortstat <PR-BASE>...HEAD --
  <repo-profile §2 artifact exclusion pathspec>` added+deleted, where `<PR-BASE>` is the base this PR was just
  opened against (sub-PR → `origin/adw/<slug>` · else `<INTENT_BASE>`), NOT §3.4's
  `<BASE>`; artifact lines = `wc -l` of the unit's spec, **plus its plan when D3 has one**
  (D0–D2 units have no plan file — adw-core §3). `artifact_lines > code_lines` → carry
  `⚠ artifact-heavy: uNN <artifact>L docs / <code>L diff` onto the PR's run-report line.
  **Re-count the flat guard rail here too**, on the artifacts as COMMITTED in this PR:
  adw-init Phase 4 counted a draft and the critical-pass revisions land after it, so this is
  the only count taken on the final text. Over the depth's guard rail (adw-init Phase 3's
  budget table — D0/D1 spec 200 · D2 spec 250 · D3 spec 200 / plan 300) →
  `⚠ over-guard-rail: uNN <spec>L[/<plan>L]`; over the 2× hard stop → the same line plus a
  `needs you` note that the unit was mis-cut. Measure, never block — the code is already
  written and gate-green; failing here would burn a correct PR to punish a document. The
  flag is the denominator adw-init's authoring-time ratio has to estimate blind (design §10
  v2.12 + v2.14, run-11).
- `blocked`/`failed` PRs open too — labelled, PR body. Nothing dies silently in a
  worktree.
- **Every adw PR body carries §3.4's per-gate table and evidence block** — stated here
  because this is the section that enumerates what a body contains, and a rule defined only
  at 3.4 is a rule a reader of 3.5 never applies. On `blocked`/`failed` PRs both go inside
  the PR body `<details>` fold, never above the decision line.
  **Check it, do not remember it** — right after `gh pr create`, and again after the 3.6 driver
  returns and the block's `cycles` and `phases` rows are edited to what the driver reported:
  ```bash
  gh pr view <N> --json body --jq .body | grep -cE '^[[:space:]]*contract +[0-9a-f]{7}' || true   # must print 1
  ```
  Every later edit of one row of the block is one call, which rewrites the row and runs this check
  on the body it reads back: `S="<plugin>/scripts/adw-state.py"; python3 "$S" evidence --pr <N> --row <name> --value "<the row's
  text after its name>"`, in one Bash call, must print `evidence <name> written`. This holds for
  every row edit this contract names as "one more `gh pr edit`" (the `smoke`, `visual`,
  `verified` and `merge` rows): make it with this call.
  `evidence error — <why>` → the row is not written: write the body by hand once, then run the
  check above.
  `0` → write the block now, before any other step. 13 of 28 final PRs had no block, and 36 blocks
  still read `review 0/2` on PRs that carry `fix(review):` commits (2026-09-20 to 10-01).
- **Every adw PR body whose change a user can see or trigger carries a `## Smoke` section:** at least
  one case a person, or §3.8's runner, walks to see the change work, written from the spec's
  acceptance criteria; more than five only where `## Screens` needs it. Each case has this shape, and
  `## Screens` and `## For your check` follow the closing marker:
  ```
  ## Smoke
  ### AC-1 <screen> — <what the user sees>
  - **Checks**: <the spec criteria it covers, as `u1 AC 3`>
  - **Device**: <a device class repo-profile §21 names, or `all`; with no §21, the device a person would use>
  - **Entry point**: <the screen, and how a user reaches it>
  - **Preconditions**: <this intent's own data, by name: which records, in which state, seen by which account>
  - **Steps**:
    1. <action>
  - **Expected**:
    1. <result of step 1>
  <!-- /smoke -->

  ## Screens
  - SCREEN-1 · <screen title as the app shows it> · <§21 Devices token>, <§21 Devices token>

  ## For your check
  ### CHECK-1 <what to try>
  Checks: <the spec criteria it covers, as `u1 AC 3`> — <what only a person or a real device can judge>
  <steps, as a case writes them>
  ```
  In the body, drop this file's two-space indent: the `##` and `###` headings and the closing
  `<!-- /smoke -->` line start at column 0, because §3.8 finds the cases by them and stops at that
  line, so a section that is the last one in the body does not take the tables and the evidence block
  after it. The marker closes the whole section once, after the last case, never after each case;
  on a final PR it follows the last renumbered case, and a unit's own marker is dropped. Every acceptance criterion that only a look at the running
  app can check (it names a simulator, a device or a manual check, or says no gate covers it) has a
  case or a CHECK; a case, when no §21 device runs its change (below). **A case whose rule holds on more
  than one screen ends with a step that repeats the check on each of them, by name**
  (`On <screen>, <screen>: repeat step 2; expect the same`): a screen that differs from its siblings
  is the defect no gate sees. Name there only the screens that should match. A screen whose change
  differs from its siblings gets its own step and its own `Expected`. Preconditions name data, never "any record": §3.8's runner makes what
  its fixture lacks (`repo-profile §21`'s Data row). The final PR's cases are its units' cases, in
  unit order, renumbered `AC-1`, `AC-2`, … in one sequence, each with its `Checks` line. Its
  `## Screens` joins its units' lists: one line per screen, with the device tokens of every unit that lists
  it, renumbered `SCREEN-1`, `SCREEN-2`, …, and each case step that names a screen keeps naming it by
  title. Its `## For your check` joins its units' CHECKs, renumbered the same way. A unit
  with nothing to see says `Smoke: none — <why>`. A PR with cases that changes no screen writes
  `Screens: none — <why>` in place of the list. Gates were green on three fixes the owner then
  found still broken on the device, and the owner asked six runs for this list by hand. Then a list
  that named the three broken screens shipped unwalked on AXCMedApp #580, which is why §3.8 walks it.
- **`## Screens` lists every screen the change alters**, one line each: `SCREEN-<n>`, the screen's
  title as the app shows it, and the devices to see it on, as `repo-profile §21` Devices tokens (with
  no §21, the device a person would use). A token is the name §21's Devices row gives a runner device
  (`iphone17`, `phone-width`). It is never the word a case's `Device` line uses (`iPhone`, `phone`):
  §21 maps those words to tokens for the cases only, and the walk, its Audit and §3.7's gate read a
  `## Screens` device as a token. List only tokens a case's `Device` line walks: the walk runs no
  other device. §3.8 checks the list before each walk, and keeps an image of each
  listed screen on each listed device, passed
  or failed, and posts them on the PR. The walk captures a screen only where a case reaches it, so
  each listed screen a case can reach appears in a case's steps. A changed screen no case can reach
  (behind the camera, say) is still listed: it gets no image, and the PR waits for the owner. When `repo-profile §3` has a `UI paths` row, every
  changed file under it renders on at least one listed screen; a changed UI file no listed screen
  shows is a missing line, added before the PR opens.
- **`## For your check` holds what a walk cannot do**: a camera capture, a push notification, a real
  network, what a real AI answer looks like. Each is a `### CHECK-<n>` with its `Checks` line and its
  steps. A CHECK is not a case: §3.8 never reads it, and the owner finds it on the PR after the merge.
  **A CHECK does not excuse a changed screen:** the screen is still listed. A PR with nothing for the owner to check has no such section.
  Where `repo-profile §23` exists, `## For your check` also holds what its Blind spots row says a
  render cannot show, for the screens this PR changes.
- **A unit with a `## Visual scope` table (§3.2a) carries a `## Visual result` section** after
  `## For your check`: the last pass's result table, one row per crop, `| id | state | crop | RMSE |
  limit | result | graded on |`, where `graded on` is the PR and pass that measured the row (`#98 v2`).
  With `repo-profile §23` Sign-off `none`, the side-by-side path of each row that is not `pass`
  follows, on the machine that made it. With `end of run`, on a PR the pack covers (§3.2a), the
  verifier's `image` lines (§3.4) follow, verbatim, and the pack's path heads the section once the
  pack is built. A final PR joins its units' tables, each id prefixed with its unit (`u2 V1`): its
  `V` rows from its own verify, and its units' `G` rows from their sub-PRs, `graded on` that sub-PR.
- **Before the cases are final, read the code at the PR head** for every field, control and screen a
  step names. A case that names what the code does not have is rewritten. Code that lacks what its
  criterion asks for is a defect: fix it before the walk, back through §3.1. The walk never finds
  this out on its own.
- **A case checks code its devices run.** A walk sees only the code a §21 device runs. Some screens
  have two implementations, and a device runs only one of them (a Compose screen that iOS draws with
  a SwiftUI twin, say). When the PR changes only the other one, a walk sees the old screen and its
  `pass` proves nothing. So when §21 has a Renders row, run its command on the diff before the cases
  are final, in the form the row gives for a PR that is not open yet. It prints each changed file it
  cannot show a §21 device runs. A non-zero exit means a step failed and clears no file: run it again,
  or treat every changed file as printed. A criterion whose change is only in
  printed files still gets its case, with a §21 `Device` that shows its screen, and its screen stays
  on `## Screens`. The walk then marks that case `blocked`, with a gap row that names its `AC-<n>`, and
  takes no image of that screen, so the PR waits for the owner (§3.7's gate, conditions 7 and 8).
  Never give such a criterion only a CHECK, which holds nothing, and never write `Smoke: none` for it,
  which is for a change with nothing to see. Add a CHECK for the device that runs the change as well.
  With no Renders row, judge from the diff which device runs what.
- Every adw PR body carries one depth-conditional line, naming the spec/plan dirs
  (`repo-profile §2`) — D3:
  `<specs-dir>/<plans-dir> in this PR = the unit's contract, authored and critical-passed
  at init (design + spec + plan) — review surface is the code diff.` · D2 (one artifact,
  critical-passed whole — adw-core §3): `… = the unit's contract; the spec and its
  `## Implementation` were critical-passed at init — review surface is the code
  diff.` · D0/D1 (no critical pass runs at these
  depths): `… = the unit's contract, authored at init and
  approval-approved — review surface is the code diff; verify discrimination is carried by
  the mutation gate.` A port unit takes that line with "the mutation gate" replaced by "the
  render score, and the mutation check ran in `<fast|gate>` mode" (the mode its `mutation` row
  records). Never claim a critical pass a depth did
  not run. Without the line a
  reviewer treats already-reviewed contract text as findings fodder (design §10 v2.5).

### 3.6 Review loop — dispatched, never run in this session

**A repo with its own review (`repo-profile §25`).** One thing differs, for every PR this section
reviews, the final PR included. Before the driver, this session runs the review itself,
`<own> <N> post apply`, at the top level, because such a command may dispatch its own agents. Then
dispatch the driver below as written, with one line added to its brief: `REVIEW: <the report's first
line>`, or `REVIEW: incomplete` when the call gave no report. The driver's `/adw:pr-ready` reads that line
and runs no review (`pr-ready.md` §2). This session keeps what the driver cannot see. Before the call and
again after it, it runs `git fetch -q origin`, stamps `date +%s`, and runs §3's `adw-state.py boundary`
with `--phase review`, `--branch origin/<unit-branch>` (the review pushes from its own worktree, so the
local branch does not move), the last gate vector, `--review-cycle` set to this call's number, and, on
the second run only and only when the review pushed, `--repeat`. A `fire 1 stop` line on the first run
means no review call. One call is one review cycle (`review n/2`), the two stamps give the `review`
duration, and the tier is `own`. Wherever `/adw:build` names `/adw:code-review <N> <tier>
apply`, it names `<own> <N> post apply` in that repo.

**Dispatch ONE `model: sonnet` review driver per PR** (adw-core §8's Drive row). Its brief
carries "wait for every agent you dispatch by `review-core.md` §10, never by polling, and end every
brief you write with `review-core.md` §11's lines" (for a port
unit also §3.1's wait block and `repo-profile §20`'s Gate mode row, which the driver pastes into the
verifier's brief for its gate-mode `verify`; for a unit with a `## Visual scope` table also
`repo-profile §23`, that table, the unit's last result table and §3.4's `fail`-row exception, which
the driver pastes into the verifier's brief for its visual rows, and the pack's image step on a PR
the pack covers, §3.4), and:
run `/adw:pr-ready <N> apply` with `BASE`, `PASS=v2` (the next `PASS` id when 3.4 already used `v2`) and `REF` set to 3.4's values, carrying the
unit's `verify` command and 3.2's mutation obligation for the §4 re-pass inside it, and `PRIOR`
(`/adw:pr-ready` §1) set to this unit's last pass. Its `PASS` id and its 40-character `$VSHA` come
from the evidence block's `pass` row (§3.4), never from the branch and never from memory:

```bash
gh pr view <N> --json body --jq .body | grep -m1 -oE '^[[:space:]]*pass[[:space:]]+v[0-9]+[[:space:]]+[0-9a-f]{40}' || echo "no pass row"
```

`no pass row` → hand the driver no `PRIOR`; its re-pass runs in full. Its rows are copied from the
PR body: the per-gate table (on a `/adw:pr-ready` §4.2 tripwire hit, both A/B tables under their
`clean-checkout evidence — NOT verifier-green` header), the mutation row, a port unit's
render-grade row, and a unit's visual table (§3.4). Return
**Layer 2 only, plus the open-findings lines below** (`/adw:pr-ready` §7 — suppress Layer 1 in the
brief): the `ready|blocked` machine
line with `verified <sha7>`, the review cycle count and tier, the per-gate table and mutation
row (and a unit's visual table, with its `image` lines) from the re-pass (or the reused ones, with `/adw:pr-ready` §7's `pass: reused <PASS id> at <sha7>`
line), the §5 review-evidence count, the `/adw:pr-ready` §5 open-findings lines
(`closed:` / `open:`, or `open-findings: none` / `fetch failed` / `NOT RUN`), the §8 cleanup line,
and on `blocked` the question with its default. The brief also asks the driver one question before
`/adw:pr-ready`: **does the PR body's `## Screens` list every screen that a changed file under
`repo-profile §3`'s `UI paths` renders?** A screen it misses is a finding like any other: the driver
adds its line to `## Screens`, its devices as §21 Devices tokens (§3.5), and, when a case can reach it, a step that reaches it to that case
(`gh pr edit <N> --body-file`), and
returns `screens: +<n> <SCREEN ids>`, `screens: complete`, or `screens: no UI paths row`. **A `ready` return without the open-findings lines
has not returned:** the PR is `blocked` with `default: run /adw:pr-ready <N>` — not `/adw:build <slug>`,
which halts at Phase 0 on the still-open PR. A `blocked` decided before `/adw:pr-ready` §5 (a red gate,
an escalation, a count of `0`) carries no lines and needs none. **`ready` needs `open-findings:
none`, or `closed:` lines only:** any `open:`, `fetch failed` or `NOT RUN` beside a `ready` line is
`blocked`. The orchestrator copies the `closed:` lines into the evidence block's `open-findings`
field, so a human can audit each guard. **Plus the boundary log**, one row per boundary the driver crossed
(each review cycle's end, the §4 re-pass's end): `date +%s` at the crossing,
`git rev-parse origin/<unit-branch>` after it, the gate exit-code vector, and `gh pr view
--json state`. The orchestrator evaluates §3's conditions 5 and 6 over those rows **on return**
— the boundaries are recorded inside the driver and judged outside it, never lost — and fills
the evidence block's `review` / `reverify` durations from the stamps. Inside the driver the
live bounds are `/adw:pr-ready` §3's 2-cycle cap and `review-core.md` §7's stops; a driver that
returns without the log has not returned, and the PR is `blocked` with
`default: re-run /adw:build <slug>`. The driver runs `/adw:pr-ready` §2, §3, §4, §5, §6, §7 and §8
in the main checkout; `/adw:code-review`, its lanes, §4's relay verifier and §5's grader all nest under the
driver's window — a subagent can invoke skills and dispatch agents (`Skill` and `Agent` calls
from inside subagents are routine in the measured transcripts, `docs/adw/run-log.md`
2026-09-13), and every one of those dispatches is pinned by adw-core §8 as it would be here.
A driver that cannot invoke a skill at all returns that as its first line. Dispatch it
once more, its brief adding: "Read `pr-ready.md` from `<plugin>/commands/` (absolute path) and follow it as the
command, and `code-review.md` the same way where its §3 invokes `/adw:code-review`." Put `note review
#NNN — driver could not run /adw:pr-ready` on the run report. A second such return → the PR is
`blocked`, `default: run /adw:pr-ready <N> apply`. This session never runs §3.6 inline. The first run under this contract is the
end-to-end proof; until then the nesting is measured, not proven.

`/adw:pr-ready` owns the mechanism (and, through it, `repo-profile §7`'s gate-file list and `§9`'s
CI coverage): tier scoring from the code-only diff, the 2-cycle cap, the `since:<sha>` delta
scope that makes cycle 2 grade only the fix (and therefore able to converge at all), the
unconverged → not-`ready` rule, the fetched review-evidence gate (with the `submittedAt` /
UTC-normalisation facts it depends on) and its open-findings grade, the `$VSHA` void rule, and the
post-review re-pass.
One copy; do not restate, and do not run any of it here.

**When it returns, run the spend check again**, without `--before-unit` (adw-core §7.3): only `goal` asks anything of you.

**Why a driver.** On the four runs with a per-turn attribution (2026-09-10..12, Plantoes-app
`docs/adw/run-log.md`) the stretch from the 3.4 dispatch to the verdict was 31–62% of
orchestrator cost: the session read
`code-review.md`, `review-core.md` and `pr-ready.md` (~100k bytes) into a window that then
carried them on every later turn, dispatched the lanes, `sed`-read the diff to re-check
returned findings, ran gates by hand 18–63 times and edited bodies — each turn re-reading
~300k tokens. A fresh driver window starts near empty, drops the three contracts when it
returns, and never compacts the orchestrator (a compaction re-reads every contract file: one
run did it four times). What only this session knows — `BASE`/`PASS`/`REF`, the unit's
`verify`, the cycle counters, the evidence block, the chain — is what the brief carries in
and the return carries out.

**`/adw:code-review <N> <tier> apply` IS the review (in a `repo-profile §25` repo, `<own>` is, above).
Dispatching your own review subagents is not a substitute for it, and not a supplement to it.** `/adw:code-review` carries the §3.1
adjudication bar, the `.agent/review-calibration.md` loop, the §7 safety stops and the
`fix(review):` commit discipline the cycle counter is recovered from; a hand-authored fan-out
of review agents returns findings and none of that, while every downstream surface still
reads "reviewed". On one run `/adw:code-review` ran on 3 of 7 PRs and the other four took 25
review-fix commits that never passed the adjudication bar, with nothing on any surface
saying so (design §10 v2.12.2) — which is why adw-core §7's `note review #NNN` line exists:
if a PR's review did not run `/adw:code-review`, say so on the report. Prefer fixing the tier or
the scope over hand-rolling a replacement — and if a
diff genuinely needs a lens `/adw:code-review` lacks, that belongs in `code-review.md`, where the
next run inherits it.

adw-build always passes `apply` — the recorded push-consent carve-out, and NEVER merge
consent — and adds:

- **Cycle cap only.** Review cycle 2 is bounded by `/adw:pr-ready` §3's cap and by §3's five
  progress conditions — never by elapsed time. The single first review always runs
  regardless: it is a completion, not a loop. Code-only tier scoring still earns its keep,
  now on cost rather than on a deadline — a contract artifact alone can cross the >500-line
  `full` bar and buy a multi-agent pass over documents nobody needed re-reviewed.
- **Every review-driven fix lands as its own commit prefixed `fix(review):`** — no
  exceptions for copy, docs, or plan-card touch-ups. Phase 0 step 7 uses that prefix as the
  review-cycle tripwire, so an unprefixed remediation commit is remediation the next session
  cannot see. #854's review round pushed four commits and only two carried the prefix
  (`fix(copy):`, `docs(plan):` were the others) — a 50% undercount on the most recent run in
  the dataset. Several `fix(review):` commits in ONE cycle are fine and expected; the cycle
  count comes from the evidence block §3.4 writes into the PR body, not from counting these
  (Phase 0 step 7).
- **Escalation → `blocked`**: label, PR body carrying the question + recommended default.
  A blocked sub-PR is carried, not asked about: §3.7 merges it and the chain builds on the
  default.
- **After the review loop, 3.4 runs against the PUSHED head** — inside the
  driver, as `/adw:pr-ready` §4 and §5 with `PASS=v2` (the next id on a re-run), which is why the brief carries the unit's `verify`
  and the mutation obligation. `/adw:code-review apply` verifies in its own worktree — not the
  clean checkout with gate files restored — so without this re-pass a reviewer edit to
  `package.json` would be the one unchecked path into `ready`. **A head equal to `PRIOR`'s
  `$VSHA` reuses that pass** (`/adw:pr-ready` §4.0): no commit landed after it, so the tree is the
  one that pass checked, and §5 still runs. A head that moved by any commit gets a full pass. **The orchestrator asserts the
  returned `verified <sha7>` against `git rev-parse origin/<unit-branch>` before printing
  anything** — one `rev-parse`, the single check this session does run itself, and the
  `$VSHA` 3.7 keys on is the returned value, never a fresh derivation.
- **A void the session cannot re-earn** — the review cap is spent, the boundary cap (§3
  condition 6) fired, or the run is ending — lands `blocked`, never `failed`. (Conditions
  1–5 route to `failed` per §3; this bullet covers only the gate-green-but-unconverged
  shapes, where `failed` would libel a correct PR.) The line:
  `blocked  #NNN  <unit> — amended post-review (head ≠ reviewed <sha>); default: re-run
  /adw:build <slug> · ⏱ <N>m`. `failed` would libel a gate-green PR, and `blocked` is
  terminal, so Phase 3's not-terminal abort stops applying to it. (Run-2: an amendment
  pushed after review+verify closed the session as "reviewed clean · ready"; the PR then
  collected two more review rounds.) Commits landing after the session ends move the head
  off its `verified` row, so no run merges that PR (§3.7).
- **The `blocked` default line names adw**, not `/adw:pr-ready`:
  `default: run /adw:code-review <N> <tier> apply, then re-run /adw:build <slug>`. **One exception:**
  when `/adw:pr-ready`'s reason is one of §5's open-findings reasons (`open:`, `fetch failed`,
  `NOT RUN`), keep its own default (`fix <finding> on <headRefName>, then re-run /adw:pr-ready <N>`, or
  `re-run /adw:pr-ready <N>`). `/adw:build <slug>` halts at Phase 0 on the still-open PR, so it cannot
  re-grade the finding.

### 3.7 Terminal states

| State | Action |
|---|---|
| **ready** | write the `verified` row (§3.4) from `$VSHA`. Independent/final PR: after §3.8, its screenshot relay and §3.9, the merge gate below; it merges on `pass`, else the PR stays open and the human reviews, previews, merges (or an orchestrator releases a hold on 7, 8 or 9 with a cause: adw-core §6, `adw-orchestrate.md` §8). A PR that waits for §3.2a's sign-off holds `10` until the owner's `ok`. Sub-PR: merge it now, without asking (adw-core §6) — the merge procedure below, with the `verified` row as the head |
| **blocked** | label `adw:blocked`, PR body, and the `verified` row (§3.4) when the driver returned `verified <sha7>`. Independent/final PR: leave open. Sub-PR → **carried**: merge it by the procedure below and build the next unit on its recommended default; the final PR answers for it (Phase 4). Sub-PR that cannot be carried (below) → chain halts; the halting PR's body lists every unbuilt unit of its chain |
| **failed** | label `adw:failed`, PR body with the last red gate output, non-draft. Sub-PR → chain halts, same bookkeeping |

**A `blocked` or `failed` PR wears its label, checked.** One call adds and reads it back:
`S="<plugin>/scripts/adw-state.py"; python3 "$S" label --pr <n> --label adw:<blocked|failed>`, in one Bash call (shell variables do not outlive a call), must
print `label adw:<…> on #<n>`; `label error — <why>` → retry once, then put the line on the run
report. Five PRs
were reported `blocked` with no label (2026-09-20 to 10-01), and Phase 4 finds a carried block by
that label alone.

**Sub-PR merge procedure (adw-core §6 carve-out).** Step 0, then one Bash call:

0. Where the profile has `repo-profile §24`: the overlap test (the registry sync, below), with
   `<B>` = `adw/<slug>` and the `verified` row's sha. Only `registry` lines → the registry sync of a
   sub-PR first, then this procedure from step 0 again, at the `verified` row its re-pass wrote. No
   line, a `code` line or `test failed` → step 1: Phase 1 serialized siblings that share code, so a
   `code` line is a miss, and a conflict it causes fails step 1's merge (`hold call`) as any conflict does.
1. The merge, by the merge gate script (`<plugin>/scripts/adw-merge-gate.py`), alone in
   its own Bash call, with the sha written out as a literal: the evidence block's `verified` row
   (§3.4), which a run wrote from `$VSHA`.
   ```bash
   R="$(git rev-parse --show-toplevel)"; C="<plugin>/scripts/adw-merge-gate.py"
   python3 "$C" merge --sub --repo "$(gh repo view --json nameWithOwner --jq .nameWithOwner)" --pr <n> --slug <slug> --head <full sha>
   ```
   The script re-asserts provenance before it merges: the base is still `adw/<slug>`, and the head
   and the `verified` row both equal `<full sha>`. Then it squash-merges with
   `--match-head-commit <full sha>` and reads the PR back. It prints `merged <sha7>`, `hold <n>
   <reason>` (a provenance mismatch: nothing merged) or `hold call — <gh error>` (the merge call
   failed twice, the PR did not read `MERGED`, or it could not be read back: the PR body names the
   line, and nobody merges again before reading the PR). The row survives a compaction and a new session,
   so a resumed run merges a `ready` sub-PR, or carries a `blocked` one with a verified head, the
   same way. For a carried `blocked` sub-PR the driver must have returned `verified <sha7>` (a port
   unit that is `port not converged` returns one too). A `blocked` sub-PR whose driver returned no
   `verified <sha7>` (a void such as `REVIEW NOT COMPLETE`, a driver that returned without its log,
   a stale-base abort) has no sha to pass: it is not carried, the chain halts `blocked`, never
   merge. Any `hold` line → the chain halts `blocked`, never merge (PR body names the line). The
   call's `description` is `Squash-merge sub-PR #<n> into adw/<slug> (integration branch, not
   <INTENT_BASE>)`. The call has the same shape as the merge gate's `check` call (step 1 below),
   with every value but `$R` and `$C` written out. Before the script, 5 typed `gh pr merge` calls
   were denied in twelve days of runs, every one a chained line: a permission check reads a chained
   line as one unit, and its denial names no clause. A denial of this call is handled below.

**A typed `gh pr merge` is never the merge.** Every merge this contract makes goes through the script,
which runs `gh pr merge` itself after its own checks. Where the consuming repo installed the
`adw-guard` hook (README, "Installing it in a repo"), a `gh pr merge` the model types is denied, and
that denial is not a merge failure: run the script instead. A permission denial of the script call
→ the chain halts `blocked` with `default: run ! gh pr merge <n> --squash --match-head-commit <full
sha>, then re-run /adw:build <slug>`. Never re-shape the command to get a denied merge through.
After the merge,
`git fetch origin` — the chain continues from `origin/adw/<slug>` (the merge advanced origin
only; the local ref is never a source of truth). Squash (or `repo-profile §3`'s merge
convention) keeps the integration branch linear (Phase 4's ≤5-commit rebase rule counts
cleanly); the `feat` + `fix-attempt-N` commits stay reviewable inside the sub-PR itself.

**A carried block (adw-core §6).** A `blocked` sub-PR is merged, and the owner is not asked,
unless one of these holds — then the chain halts at it:

- its reason is a `depth escalation` or a `shape escalation` (§3.1): the default replaces the
  unit, so the next unit would build on code the default throws away;
- a gate is red on its pushed head. One exception: a port unit that is `port not converged`
  (§3.1) is carried for that unconverged parity result — its default is a fix-up unit, which
  builds on this one. Any other red gate on that unit still halts;
- the driver returned no `verified <sha7>`: there is no sha the merge can be pinned to.

After the merge, edit the sub-PR body's `Next:` line to the carried form (adw-core §7), so an
unmerged PR never claims it was merged, and keep the `adw:blocked` label: the label on a merged
sub-PR is the record Phase 4 reads. If the edit fails or the run ends before it, the label alone is the record. The run does
not print the block as a question and does not end its turn on it. Review cap with Warnings
left, an escalated finding, a gate-file diff, open findings `/adw:pr-ready` §5 could not close: all
carried. A carried gate-file diff is still in the final PR's diff, so §3.4's gate-file tripwire
fires on the final PR and the owner signs it there.

**The registry sync — a merge whose only overlap is registry paths (adw-core §4.1).** It needs
`repo-profile §24`; with none, no path is a registry path and nothing in this paragraph runs. Below,
`<B>` is the PR's base branch, `<head sha>` the 40-character sha of its `verified` row, `<globs>` §24's
Paths, each one quoted, `<x-globs>` the same globs, each written `':!<glob>'`, and `<Regenerate>`
§24's Regenerate command.

**The overlap test**, one Bash call, from the main checkout:

```bash
git fetch -q origin && F=$(git merge-base "origin/<B>" <head sha>) && RB=$(git diff --no-renames --name-only "$F" "origin/<B>" -- <globs>) && RH=$(git diff --no-renames --name-only "$F" <head sha> -- <globs>) && CB=$(git diff --no-renames --name-only "$F" "origin/<B>" -- . <x-globs>) && CH=$(git diff --no-renames --name-only "$F" <head sha> -- . <x-globs>) && { comm -12 <(printf '%s\n' "$RB" | sort) <(printf '%s\n' "$RH" | sort) | sed '/^$/d; s/^/registry /'; comm -12 <(printf '%s\n' "$CB" | sort) <(printf '%s\n' "$CH" | sort) | sed '/^$/d; s/^/code /'; } || echo "test failed"
```

No line: the base's new commits share no path with the PR. Only `registry` lines: a registry
overlap. Any `code` line, or `test failed`: not one. Each list is taken before any is compared, so a
`git diff` that fails (a bad glob, an unfetched sha) prints `test failed`, never a partial list.

**The registry resolution**, one Bash call, in a `<tree>` where a `git merge --no-commit` of
`origin/<B>` has stopped, with conflicts or without. Regenerate settles the conflicted registry
files and recounts; the block then proves that nothing else moved. It prints `resolved <sha>` (it
committed the merge) or `stop <reason>` (it aborted the merge):

```bash
( T="<tree>"; L="$(mktemp)"
  stop() { git -C "$T" merge --abort 2>/dev/null; echo "stop $*"; exit 1; }
  git -C "$T" rev-parse -q --verify MERGE_HEAD >/dev/null || { echo "stop no merge in progress"; exit 1; }
  [ -n "$(git -C "$T" ls-files -- <globs>)" ] || stop "no tracked file matches the registry globs"
  X=$(git -C "$T" diff --name-only --diff-filter=U | sort -u | comm -23 - <(git -C "$T" ls-files -- <globs> | sort -u))
  [ -z "$X" ] || stop "conflict outside registry paths: $(echo $X)"
  ( cd "$T" && <Regenerate> ) >"$L" 2>&1 || stop "Regenerate exit $?: $(tail -n 1 "$L")"
  git -C "$T" ls-files -z -- <globs> | git -C "$T" add -u --pathspec-from-file=- --pathspec-file-nul || stop "git add failed"
  X=$(git -C "$T" grep -l -E '^(<<<<<<<|>>>>>>>)( |$)' -- <globs>)
  [ -z "$X" ] || stop "conflict markers left: $(echo $X)"
  X=$(git -C "$T" status --porcelain --untracked-files=all | grep -v '^[MADRCT] ' | cut -c4-)
  [ -z "$X" ] || stop "changed outside registry paths: $(echo $X)"
  git -C "$T" commit -q -m "chore(registry): sync <B> at $(git -C "$T" rev-parse --short MERGE_HEAD)" || stop "commit failed"
  echo "resolved $(git -C "$T" rev-parse HEAD)" )
```

**The registry sync of a sub-PR** (step 0 above), three Bash calls. `<head branch>` is
`adw/<slug>-uNN`, `<N>` the sub-PR's number:

1. The tree, and the merge started in it. It prints `tree <path>` or `stop <reason>`:
   ```bash
   ( R="$(git rev-parse --show-toplevel)"; S="$R/.claude/worktrees/adw-trial-<slug>-pr<N>"
     git -C "$R" fetch -q origin || { echo "stop fetch failed"; exit 1; }
     [ "$(git -C "$R" rev-parse "origin/<head branch>")" = "<head sha>" ] || { echo "stop head moved"; exit 1; }
     [ ! -e "$S" ] || git -C "$R" worktree remove "$S" || { echo "stop $S is left with changes; /adw:cleanup it"; exit 1; }
     git -C "$R" worktree add -q --detach "$S" "<head sha>" || { echo "stop no tree"; exit 1; }
     git -C "$S" merge --no-commit --no-ff -q "origin/<B>" >/dev/null 2>&1; echo "tree $S" )
   ```
2. The registry resolution, with `<tree>` the printed path.
3. `resolved` → push it and remove the tree; this prints `synced <sha>`:
   ```bash
   ( R="$(git rev-parse --show-toplevel)"; S="<tree>"
     git -C "$S" push -q origin "HEAD:refs/heads/<head branch>" && echo "synced $(git -C "$S" rev-parse HEAD)" || echo "stop push failed"
     git -C "$R" worktree remove "$S" || echo "kept $S" )
   ```
   `stop` at any step → `git -C "<main checkout>" worktree remove "<tree>" || echo "kept <tree>"`
   when a tree was printed, and the chain halts `blocked`: `registry sync — <reason>; default: merge
   adw/<slug> into <head branch>, settle the conflict, then /adw:pr-ready <PR number>, then re-run /adw:build <slug>`. A `kept` line
   goes on a run-report `note` line for `/adw:cleanup`.

After `synced`, the head is no longer the `verified` row, and the merge brought code into it: the PR
runs §3.4 and §3.6 again at the pushed head, with the next `PASS` id and fresh review-cycle and
boundary counters (`/adw:pr-ready` §6), as §3.8 step 5 does after a smoke fix. Every gate run on that
head includes §24's Check gate, obligated or not. A fix cycle on that head first brings the unit's
worktree to it, in one Bash call: `git -C "<unit worktree>" fetch -q origin && git -C "<unit worktree>"
merge --ff-only origin/<head branch> && [ "$(git -C "<unit worktree>" rev-parse HEAD)" = "$(git -C
"<unit worktree>" rev-parse origin/<head branch>)" ]`. A non-zero exit starts no cycle: the chain
halts `blocked`, `registry sync — the unit worktree is not at the synced head`. A `blocked` sub-PR stays `blocked`, with its
earlier reason, whatever the re-pass returns, and is carried or halts by the rules above. A PR gets
at most two syncs: count them before each one with `git log --format=%s origin/adw/<slug>..origin/<head
branch> | grep -c '^chore(registry): sync' || true`, and at `2` the chain halts as on a `stop`.

An independent PR, and a final PR once it is open, is never synced by the run: its merge goes into a
base, and a moved head would also void the walk and its screenshots (§3.8). (Phase 4's close sync
runs before the final PR exists.) The merge gate below takes a registry
overlap that merges without a conflict. One that conflicts waits for the owner, which is why
adw-core §4.1 puts two such units on one chain level rather than in two independent PRs.

**The merge gate — independent and final PRs (adw-core §6).** It runs on a `ready` independent or
final PR, after §3.8, its screenshot relay and §3.9, on every PR of the intent whatever its flag: the gate
reads the flag itself (condition 1). Never on a sub-PR, never on a `blocked` or `failed` PR. The
script is `<plugin>/scripts/adw-merge-gate.py`. Every step below writes the result as
the evidence block's `merge` row (§3.4) with one `gh pr edit`, and a `hold` ends the gate: the PR
stays open, the run-report line ends `· held <n>: <reason>` (adw-core §7), and the run goes on to
its next unit. No label is added for a hold.

1. **Check**, in one Bash call with `timeout: 600000` (the script stops polling after 7 minutes),
   naming as a repo path the spec of every unit this PR carries: its title's unit field, and for a
   final PR every unit of its chain. Phase 0 step 4 already refused a mixed `merge:` across the
   intent. Every later call of this gate starts with this block's first line again: shell
   variables do not survive between Bash calls.
   ```bash
   R="$(git rev-parse --show-toplevel)"; C="<plugin>/scripts/adw-merge-gate.py"
   python3 "$C" check --repo "$(gh repo view --json nameWithOwner --jq .nameWithOwner)" --pr <N> --profile "$R/.claude/adw/profile" --spec-path <spec path> [--spec-path <spec path> …]
   ```
   One line comes back. `pass` → step 2. `hold <n> <reason>` → write `merge      hold <n> — <reason>
   · at <head sha7>` and stop. `hold 0 gate error: …` (exit 2) is a hold like any other, and so is
   no line at all (the call was cut off): `hold 0 gate error: no line`.
2. **Trial against the base**, one Bash call: step 1's first line, then `python3 "$C" trial
   --checkout "$R" --pr <N> --slug <slug> --base <INTENT_BASE> --head <the verified row's sha>`. `base unmoved` → step 4, and the
   row will end `· base unmoved`. `hold 6 overlap: <files>` and, where the profile has
   `repo-profile §24`, the overlap test (the registry sync, above, with `<B>` = `<INTENT_BASE>`)
   prints only `registry` lines → a registry overlap: make the merge-result tree with the block in
   (c) of "The owner's word on a base that moved" (below). Its `tree <path> base <sha>` → step 3 in
   that tree, and the row will end `· registry overlap ok at <base sha7>` instead of `· base trial
   ok`; its `conflict` → write the row as `hold 6 — overlap: <files> (registry conflict)` and
   stop; its `no tree` → (f) of that section, with the reason it gives there. Any other `hold 6 …` → write the row and stop. `tree <path> base <sha>` →
   step 3 in that tree.
3. **Gates in the trial tree.** On a repo whose §21 has a Lock row, take the lock first with the
   row's take command for `<slug>`, and release it with the row's release command when the gates
   end; a lock another walk holds is waited on as §3.8 step 3's Queued step waits, and still held
   at its deadline is `hold 6 lock held by <s>`. Provision the tree as `repo-profile §4` says, then
   dispatch ONE agent, `model: sonnet`, with the tree path, `origin/<INTENT_BASE>` as the base and
   the `repo-profile §5` gates the PR's diff obligates (`repo-profile §6`), including the ones §5
   marks `[slow]`: no pass has checked this tree. On a registry overlap (step 2), add §24's Check
   gate, obligated or not. It runs each gate in the
   tree (through the gate script, when `repo-profile §5` names one: review-core §4, that section
   read alone and pasted in the brief), writes every output under a `mktemp -d` directory outside the tree, edits nothing, and
   returns one line per gate: `<gate> <exit code>`. Any non-zero exit, or a gate with no line →
   `hold 6 gate <name> red`. Then, gates green or red, run step 1's first line, then `python3 "$C"
   discard --checkout "$R" --tree <path>`, in one Bash call. Exit 1 leaves the tree for `/adw:cleanup`;
   print it on a `note` line, and it does not change the result. A later trial of the same PR
   removes a leftover tree that is clean, and holds `0` on one that is not. Gates red → write the row and stop. Green → step 4, and the row will end
   `· base trial ok at <base sha7>` (after a registry overlap, `· registry overlap ok at <base sha7>`).
4. **The merge, one Bash call**: step 1's first line, then the script's `merge`, alone, with the sha
   written out as a literal (the `verified` row's):
   ```bash
   python3 "$C" merge --repo "$(gh repo view --json nameWithOwner --jq .nameWithOwner)" --pr <N> --head <full sha> --base <INTENT_BASE> --profile "$R/.claude/adw/profile" --spec-path <spec path> [--spec-path <spec path> …]
   ```
   with `timeout: 600000`, and the same `--spec-path` list as step 1. The script runs step 1's check
   again first: the trial can take long (a lock wait, a cold build, the gates), and the owner may
   have turned the switch `off`, added `adw:hold` or changed the profile meanwhile (design §4.1:
   `off` also stops a run already in flight). Then it re-reads the PR: the base must equal
   `<INTENT_BASE>` and must not be the production branch, the head must equal `<full sha>`, and no
   `adw:hold` label (`hold 2 base changed`, `hold 3 head moved`, `hold 1 the PR has the adw:hold
   label`). Only then does it run `gh pr merge <N> <flag> --match-head-commit <full sha>`, where
   `<flag>` is `repo-profile §3`'s merge convention (`squash` → `--squash`, `merge` → `--merge`,
   `rebase` → `--rebase`), with no `--auto` and no `--delete-branch`, and read the PR back: it
   must be `MERGED` (`gh pr merge`'s exit code is not reliable when a worktree holds the branch). A
   failed call is retried once. Its `description` is `Merge #<N> into <INTENT_BASE> (auto-merge
   gate passed)`. One line comes back: `merged <merge sha7>` → step 5. `hold <n> <reason>` → write
   the row as step 1 says and stop. `hold call — <the gh error>` → write `merge      hold call —
   <the gh error> · at <head sha7>` and stop. A `hold call` whose read-back failed may have merged:
   never call `merge` again before `gh pr view <N> --json state` shows the PR still open.
5. **After `merged`**: `S="<plugin>/scripts/adw-state.py"; python3 "$S" label --pr <N> --label adw:auto-merged`, in one Bash call (§3.5), and write `merge      merged
   <merge sha7> · base unmoved`, `· base trial ok at <base sha7>` or `· registry overlap ok at <base
   sha7>`, as step 2 or 3 said. The run-report line is `merged` (adw-core §7).

**A denied merge call** on an independent or final PR is a hold, not a block: write `merge      hold
call — denied · at <head sha7>`, add no `adw:blocked` label, and the run-report line names the
command for the owner to run: `held call: run ! gh pr merge <N> <flag> --match-head-commit <full
sha>`. The denied call is the script's. Never re-shape a denied merge call, and never type `gh pr
merge` in its place (above). Sub-PR denial text is unchanged (above).

**The owner's word on a base that moved.** When the owner says "merge" for an independent or final
PR that has a `verified` row (a `merge: hold` PR, or one the gate held), the head stays the verified
head. **Never merge or rebase the base into the head branch to bring it up to date:** that commit
moves the head off its `verified` row and voids `ready` (`/adw:pr-ready` §6), so it costs a full pass
and a review cycle. Test the merge result instead, without moving the head. "The gate" below is
the merge gate above, and every Bash call starts with the first line of the gate's step 1:

- **(a)** Run the trial of the gate's step 2, with the `verified` row's sha. `base unmoved` → (e).
- **(b)** `tree <path> base <sha>` (the base's new commits touch no file that the PR touches) → the
  gates of the gate's step 3 in that tree, then `discard`. All green → (e). A red → (f).
- **(c)** `hold 6 overlap: <files>` → only these files need a new review. The trial made no tree,
  so make the merge result at the trial's path, in one Bash call, with the `verified` sha and the PR
  number written out (a clean tree left there by an earlier trial: `discard` it first):
  ```bash
  T="$R/.claude/worktrees/adw-trial-<slug>-pr<N>"; git -C "$R" fetch -q origin && git -C "$R" worktree add -q --detach "$T" <verified sha> && { git -C "$T" merge --no-edit -q "origin/<INTENT_BASE>" && echo "tree $T base $(git -C "$R" rev-parse "origin/<INTENT_BASE>")" || { git -C "$T" merge --abort; git -C "$R" worktree remove "$T"; echo "conflict"; }; } || echo "no tree"
  ```
  The trial made no tree, so a leftover tree at `$T` that `discard` could not remove (it has
  uncommitted files) makes `worktree add` fail: the block prints `no tree`, and so does a failed
  `fetch`. `no tree` → (f), with the reason `no merge-result tree: <the git error>`. Never run the
  gates or the review in a tree that the block did not print as `tree`. `conflict` → (d). `tree
  <path> base <sha>` → run the gates of the gate's step 3 in that tree. Then re-review only
  the listed files: dispatch one `adw-reader` agent (adw-core §8), `model:` the `Lane tier` of `repo-profile §15`, else `sonnet` (adw-core §8's Find row),
  with the tree path, the fork point (`git merge-base <verified sha> <base sha>`), the base sha, the
  file list, `review-core.md` §11's brief floor, and this question: "Read each listed file whole in
  the tree, then `git diff <fork> <base sha> -- <file>` and `git diff <fork> <verified sha> --
  <file>`. Does the merged file still do what each side changed it to do? Return one line per
  defect: `Blocking or Warning | file:line | consequence | the input that shows it`." Send all the
  `Blocking` lines to one refuter, `model: opus` (adw-core §8's Clear a `Blocking` row), with
  `review-core.md` §9's quoted prompt block (read that section alone, as the entry file says), its
  first sentence naming the tree in place of the
  review worktree, and the claim as `POSITIVE | <file:line> | <consequence>`. Then `discard`. All
  gates green and no `Blocking` left after the refuter → (e). Otherwise → (f). Where the profile
  has `repo-profile §24`, run the overlap test (the registry sync, above) first: a file it prints as
  `registry` leaves the review's file list, since the gates, with §24's Check gate added, prove it.
  When no file is left, no review agent is dispatched.
- **(c2)** Any other trial line (`hold 0 gate error: …`, `hold 6 lock held by <s>`, `hold 2`,
  `hold 3`, or no line) → no merge. Print `not merged #<N> — <the line>; default: say merge again
  when the cause is gone, or /adw:pr-ready <N>`. A `hold 2` that names a typed `merge <PR>` (a session
  that was ever an orchestrator) takes `default: type the line the hold names` in place of that default. The same holds for those lines at any later call of
  the gate's steps in (b) and (e).
- **(d)** `hold 6 conflict: <files>`, or `conflict` from (c) → no merge. A conflict needs a
  resolution commit on the head branch, and that commit voids `ready`. Print `not merged #<N> —
  conflict in <files>; default: resolve it on <head branch>, then /adw:pr-ready <N>`. When every file
  in the conflict is a registry path (`repo-profile §24`), the default names the mechanical fix:
  `default: merge <INTENT_BASE> into <head branch> and run repo-profile §24's Regenerate, then
  /adw:pr-ready <N>`.
- **(e)** The merge: the gate's step 4 call with `--owner` in place of the check's inputs, and the
  `verified` row's sha, alone in its own Bash call:
  `python3 "$C" merge --owner --repo "$(gh repo view --json nameWithOwner --jq .nameWithOwner)" --pr <N> --head <full sha> --base <INTENT_BASE> --profile "$R/.claude/adw/profile"`.
  Where `<INTENT_BASE>` is the production branch, add `--flag <word>`, the word that
  `/adw:code-review` 7a's merge-convention check reads from the base's history.
  It runs no check and no label test (the owner's word is the consent), it merges into any base, the
  production branch included, and it still refuses a moved base and a moved head. `merged <sha7>` → write the `merge` row as the
  gate's step 5 does, without its label, and with `owner-merged` in place of `merged`; after (c) it
  ends `· overlap re-reviewed at <base sha7>`, or `· registry overlap ok at <base sha7>` when no
  file was left to review. Any other line → print `not merged #<N> — <the line>; default: say merge
  again when the cause is gone, or /adw:pr-ready <N>`.
- **(f)** No merge. Print `not merged #<N> — <the red gate, or the Blocking with its file:line>;
  default: fix it on <head branch>, then /adw:pr-ready <N>`.

No overlap means no new review: each side's files were reviewed on their own PRs, and the gates
check the merge result. A `discard` that exits 1 leaves the tree for `/adw:cleanup`, as in the gate's
step 3.

### 3.8 App smoke — in `adw-build-smoke.md`

Where `repo-profile §21` exists, an independent PR or a final PR runs §3.8 after its §3.7 state is
decided and before §3.7's merge gate. Its text is in `adw-build-smoke.md`: read that file in full
before §3.8 starts on the first such PR, unless this session read it already and has not been
compacted since. With no §21, skip §3.8 and read nothing.

### 3.9 Bug hunt — in `adw-build-hunt.md`

Where `repo-profile §21` has a `Hunt` row, or a spec of the intent says `e2e: hunt`, an independent PR
or a final PR runs §3.9 after §3.8 and before §3.7's merge gate. Its text is in `adw-build-hunt.md`:
read that file in full before §3.9 starts on the first such PR, unless this session read it already and
has not been compacted since. Otherwise skip §3.9 and read nothing.

**Next.** A chain whose units have all reached a §3.7 state goes to Phase 4; a run with no chain left
to close goes to Phase 5, and so does a chain with a unit left unbuilt at the spending limit (adw-core §7.3), once every
started unit has reached its state. Both are in `adw-build-close.md`: read it in full then.
