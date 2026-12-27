---
description: "Shared ADW contract — spec headers, naming, depth ladder, packaging, surfaces. Read by /adw:init and /adw:build at Phase 0 — not invoked directly."
---

# ADW Core — shared contract

**This file ships in the ADW plugin, not in this repo** (§9). It is repo-agnostic:
every command, path, branch and gate it needs is declared per-repo in the consuming repo's
`<profile>`, cited throughout as `repo-profile §N` against frozen anchors §1–§18,
plus seven optional ones a profile may omit: §25 (own review, `pr-ready.md` §2), §19 (code-review lanes), §20 (visual port loop, §3),
§21 (app smoke and bug hunt, adw-build §3.8 and §3.9), §22 (card tracker, §10), §23 (visual verify, adw-build §3.2a) and
§24 (registry files, §4.1).
Both `/adw:init` and `/adw:build` read that file at their Phase 0 alongside this one — it is not
auto-included.

Rationale and evidence live in `docs/00-design.md` of this repository, cited throughout as
`design §N`. This file is the operational subset both commands parse and print. If the two
disagree, this file wins at runtime and the discrepancy is a bug — fix both in the same PR that
finds it.

## 1. Intent and artifacts

`<specs-dir>` and `<plans-dir>` below are `repo-profile §2`'s values.

- **intent-slug:** kebab-case, derived from the intent (e.g. `overnight-shifts`).
- **Specs:** `<specs-dir>/YYYY-MM-DD-<intent-slug>/NN-<unit-slug>.md`;
  a single-unit intent uses the flat file `<specs-dir>/YYYY-MM-DD-<intent-slug>.md`.
- **Plans** (D3 only — §3; a D2 plan lives inside the spec's `## Implementation`):
  `<plans-dir>/YYYY-MM-DD-<intent-slug>-NN-<unit-slug>.md`.
- **A profile may declare a legacy artifact root** — `<legacy-specs-dir>` /
  `<legacy-plans-dir>` (`repo-profile §2`): the directory that held specs and plans before
  the current one. It is **frozen, not forbidden**, and the difference is the whole rule:
  - **Nothing already in it is ever moved, renamed or rewritten.** At scale the old files are
    cited from other files and from merged PR bodies, so migrating would break every citation.
  - **No NEW intent is ever born there.** A brand-new intent always starts under `<specs-dir>`.
  - **An intent that already lives there keeps writing there for its whole life**, later units
    included, because one intent never straddles two roots. Extending a legacy-rooted intent
    writes its new sibling spec (and, at D3, its plan under `<legacy-plans-dir>`) beside the
    ones already in that root.

  So every read that resolves a spec by path — extend (§1.1), resume (§5), `/adw:build` Phase 0
  step 3 — checks **both roots**, the current one first, and remembers which one answered: that
  answer is where the unit's own artifacts get written. A repo that declares no legacy root has
  one root and drops the second path everywhere.
- Nothing else, with one disposable exception. No manifest, no new directories in the tree. The
  exception is `<git-common-dir>/adw-runs/<slug>/` (`git rev-parse --path-format=absolute
  --git-common-dir`): run state that must outlive a compaction (the frozen proposal, adw-build §3's boundary rows),
outside every worktree, which no
  human maintains, no later run reads as a record, and `/adw:build` Phase 5 deletes (adw-init
  Phase 2, "Freeze the proposal"). The durable record is
  the specs plus the merged PRs — made true by `/adw:build`: each unit PR commits its
  spec (and its plan file, D3 only) alongside the code, and the main-tree originals are deleted once the
  unit's first commit carries them (adw-build §3.1). Until a unit builds, its documents
  live uncommitted in the main tree; after a completed run, nothing lingers there.

**An intent is append-only and outlives one run.** The date in the folder name is the
intent's BIRTH date, never re-dated; later batches add `NN` files to the SAME folder with
unit ids continuing from the highest ever used (§1.1). One slug therefore has exactly one
spec folder — two dated folders for one slug is a bug, not a choice, and `/adw:build`
refuses the set rather than picking the newest.

### 1.1 Extending a live intent

Testing a built unit surfaces the next issues; they belong to the intent that produced
them. An intent is **live** while any of: an adw PR for the slug is open · its spec folder
still holds UNTRACKED unit specs · a **non-default** `base:` (§2) is still unmerged. Bare
folder existence is NOT liveness — §1's deletion removes only the uncommitted originals,
and the merged copies come back tracked at the next `git pull`, so "the folder exists"
never expires; likewise the default base (`repo-profile §3`) is never merged into anything, so a
default base would make every intent live forever. While live, `/adw:init` extends it instead of minting a
new slug (adw-init Phase 0.5).

- **Prior state is recoverable without a state file**: unit ids and packaging from the PR
  titles (`[adw <slug> u2+u3]` — §5 resume's per-slug enumeration, never a capped
  `--search` listing: best-match truncation lowers `max` and a reused id breaks resume),
  merged units' specs from git on the base branch (`git show origin/<base>:<spec path>`),
  OPEN-PR units' specs from their own branch
  (`git show origin/adw/<slug>-uNN:<spec path>` — §1 already deleted the main-tree copy
  and they have not reached `<base>`), unbuilt units' specs from the main tree.
- **New units continue the numbering** — `max(every unit id ever used for this slug) + 1`,
  merged units included. Ids are never reused, so a merged `u2` and a new `u6` cannot
  collide in a PR title.
- **A new issue inside an UNBUILT unit's scope amends that unit's spec** rather than
  minting a neighbour — one fewer PR, and the unit has not shipped yet. A new issue
  inside a MERGED or open-PR unit's scope becomes its own unit citing the original.
  An amend rewrites a spec the owner ALREADY approved, so it prints as its own approval-surface `cut`
  line marked `[amend — <delta>]` (§7) — never folded in silently.
- **A unit's scope is what overlaps it semantically (§4.1), never a registry path alone.** A new
  issue that shares only registry paths with a prior unit is not inside that unit's scope: it is a
  new unit with no `after:` on it, and it builds beside that unit's open PR. adw-build §3.7's
  registry sync is not an amend either: it changes no spec, and it runs only at a merge the run
  may already make (§6).
- **A flat single-unit intent extends without moving its spec** — new units go in
  `<date>-<slug>/NN-*.md` at the intent's birth date, and the flat `<date>-<slug>.md`
  stays put as that first unit's spec; `/adw:build` parses both into one manifest. Only
  two *folders* for one slug is the bug.
- **Extend is proposed, never automatic** — a different `base:`, or a different subject,
  is a new intent (run-7's per-team-module-toggles feature was correctly split out).
- **A merged intent is not live.** A later issue in it is a new intent. The owner names it with
  `/adw:init --followup <slug>`, which mints the slug `<slug>-f<k>` (adw-init Input). Its gate
  follows adw-init Phase 2's skip test, like any intent's.
- A merge rests on durable facts, never on the session (§6, adw-build §3.7): extending across
  sessions builds new units, and an earlier open PR of the intent goes through adw-build §3.7
  like any other. A PR whose head moved off its `verified` row stays the owner's.

Mapa cirúrgico ran as three disconnected intents across three sessions; the second
restarted ids at `u1` against a live `u1–u5` and had to reconstruct a cross-batch
dependency by hand — design v2.9.

## 2. Spec header — the manifest

Every spec opens with this block; the set of headers under one intent slug IS the manifest:

```yaml
unit: u3                          # uNN, unique within the intent
intent: overnight-shifts          # the slug groups the set
depth: D2                         # D0 | D1 | D2 | D3
packaging: chain A / sub-PR 2     # or: independent · grouped independents: independent / PR 1
after: [u1, u2]                   # in-chain ordering; [] when independent
verify: <a command per the rules below and repo-profile §5's allowlist>
base: <a branch that exists on origin>   # OPTIONAL — omitted = repo-profile §3's default base
shape: port                       # OPTIONAL — §3 Port shape; D1 only, needs a complete repo-profile §20 (below)
card: trello:dQV3tHEq             # OPTIONAL — the card or issue this intent keeps up to date (§10): trello:<id> | linear:<KEY>
merge: auto | hold                # OPTIONAL — omitted = hold
e2e: walk | hunt                  # OPTIONAL — omitted = walk, raised per PR by repo-profile §21 Hunt paths
```

Rules:
- **`verify` is a command, not a sentence** — output must distinguish done from not-done. A
  whole-tree type check is a complete proof for a rename; `grep -rn <deleted-symbol>` expecting 0
  hits proves a deletion. Where a real test can express it, emit the test. The first token must be
  on `repo-profile §5`'s allowlist, and `repo-profile §12`'s single-test traps bind the form.
  The implementer does not run a gate `repo-profile §5` marks `[slow]` (adw-build §3.2), so write
  `verify` to check the unit's behaviour without that gate: it is what the implementer iterates on.
- `after` names only units of the same intent; the graph must be acyclic. It names a unit whose
  output this unit uses, or a migration order. A registry overlap alone is never an `after:` edge
  (§4.1).
- **`base:` is optional** (so is `shape:`, below) — the branch the whole intent forks from and its
  PRs target. Omitted = `repo-profile §3`'s default base. Intent-wide: every spec of one intent
  carries the same value or none (`/adw:build` refuses a mixed set), and the branch must exist on
  origin. It substitutes for the default base throughout `/adw:build` (chain open, unit branches,
  PR bases, stale-base anchors, and the audit anchor's fallback — NOT a sub-PR's
  `adw/<slug>` anchor; adw-build Phase 0 step 5) — and never in §6's consent boundary. It has no
  bearing on the contract either way: the contract comes from its own repository (§9), not from any
  branch of this one. Three straight runs needed a non-default base; run-5 abandoned `/adw:build`
  for want of it — design §10 v2.8.
- **`shape:` is optional, and `port` is its only value** (§3 Port shape). `/adw:build` refuses a
  `shape: port` unit whose depth is not D1, that shares a PR or sub-PR with another unit (its
  `packaging:` value ends `/ PR N` or `/ sub-PR N` and another unit carries the same value), or in a
  repo whose profile has no **complete §20**: every row holds a value, not the EXAMPLE's description —
  a command in backticks (Renders, Score), a command or env var (Fast mode), a number of minutes
  (Gate mode), a path or command (References), path globs (Port surface), a number of rounds (Stop
  rule) — and the fail-closed `verify` template below the table.
- **`card:` is optional and intent-wide** like `base:`: every spec of one intent carries the same
  value or none (`/adw:build` refuses a mixed set). Its rules are §10. An unreachable tracker never blocks a run; a mixed set is refused, like `base:`.
- **`merge:` is optional, and `auto` or `hold` are its only values.** It says whether the intent's
  PRs merge without the owner after a clean walk (adw-build §3.7). Intent-wide, like `base:`: every
  spec of one intent carries the same value or none, and `/adw:build` refuses a mixed set.
  **Missing means `hold`**, and so does a repo profile with no `auto-merge default` row
  (`repo-profile §3`): no run infers `auto` from silence. `auto` is never valid when the base is
  the production branch (`repo-profile §3`); `/adw:build` refuses it (Phase 0 step 4). `/adw:init`'s
  triage proposes it (its item 9); the owner overrides it with `--hold` or at the approval gate
  (§7), and the spec header carries the value the gate printed.
- **`e2e:` is optional, intent-wide like `merge:`, and `walk` or `hunt` are its only values.** A
  walk runs the PR's own cases (adw-build §3.8); a hunt adds one full sweep of the app for bugs (§3.9 of
  adw-build). Three
  states. **Missing** (nobody wrote one, or triage proposed a walk) → `walk`, raised to `hunt` for any
  PR whose diff matches `repo-profile §21`'s `Hunt paths`. **`hunt`** (triage, `/adw:init --e2e`, or
  `e2e hunt` at the approval gate) → every independent or final PR of the intent owes a hunt.
  **`walk`** (only the owner, with `e2e walk` at the approval gate) → no hunt, `Hunt paths` included.
  A repo whose §21 has no `Hunt` row proposes, raises and holds nothing; only a written `e2e: hunt`
  still owes one there. `/adw:build` refuses a mixed set.
- No spec, no build: `/adw:build` refuses a unit whose header is missing any of the six
  required fields. `base:`, `shape:`, `merge:` and `e2e:` are optional and do not count among the six.

## 3. Depth ladder

| Code | Word | Stages | Typical unit |
|---|---|---|---|
| **D0** | `express` | triage drafts the flat spec in its one pass | single-unit intent meeting every D1 criterion; obvious mechanical fix |
| **D1** | `spec` | diagnose → spec | single reproducible bug, mechanical fix |
| **D2** | `plan` | diagnose/brainstorm → spec+critical (spec carries `## Implementation`) | bug with design surface; small feature |
| **D3** | `design` | brainstorm → design+critical → spec+critical → plan+critical | new behaviour, cross-cutting change, anything touching money/authz/migrations |

**A separate plan file is D3 only.** D2's plan is a mandatory `## Implementation` section
inside its own spec — the numbered table of exact files, exact changes and exact commands
that `superpowers:writing-plans` would have produced, written where the ACs it implements
already are. D2 keeps the word `plan` because it still produces one; what it stops
producing is a second document. Nothing is lost in review coverage: D2's critical pass
already read only the spec (§Critical passes), so the D2 plan was the one artifact in the
system no refute agent ever saw. What is saved is the second file's overhead — its own
header, its restatement of the problem, its restatement of the ACs, its restatement of the
context — which is most of its length. 225 plan files averaging ~380 lines were written in
one two-month window and the committed pairs ran ~2.4× spec-to-plan (design §3.6).

**The word is what rendered surfaces print; the code is what the contract and the spec
header carry.** Each word names the deepest artifact that depth produces. Every surface in
§7 prints the word (`u1  plan  <title>`), never the code. `depth: D2` stays the spec-header
value — 204 specs on disk carry it — and the criteria, envelope check and prose below stay
on codes, because those are machine rules, not things a human reads at a gate. The `depth`
verb accepts either form (`depth "u4→spec"` = `depth "u4→D1"`). This is not a new
convention: D0 has rendered as `express` since it went active.

Spec at every depth. Critical passes are FRESH subagents with an adversarial prompt
("refute this"), never self-review. A critical-pass finding only the owner can settle is
carried to the handoff `needs you` line — never buried in the artifact it reviewed.

**D1 criteria — all four, mechanically checkable at triage:** root cause reproduced with
file:line evidence · expected diff ≤4 **production** source files, tests excluded · **the
`verify` has a home** — a co-located test file exists **OR** the verify is a
self-contained mechanical assertion (grep, a type check, a CSS-rule match) that goes red on
revert · the surface touches NONE of the **trap domains `repo-profile §11` declares**. Any
uncertainty → D2. That same list is the build-side envelope check (adw-build §3.1): a D0/D1 diff
that touches one bounces to `blocked` instead of shipping. The check is mechanical on both sides —
`§11` gives any path prefixes matched as prefixes, and semantic domains matched by grep over the diff's
added/changed lines. Its patterns are deliberately coarse proxies: a false hit costs a bounce to D2
(the cheap direction); tune from run evidence, never toward judgment calls.

**A trap domain is a grep over the diff's added/changed lines, never a directory.** The list
itself is `repo-profile §11`. Two rules keep that list honest, and they live here because they
are what the list keeps getting wrong:

- **A directory name is not a risk class.** Two whole-layer directory prefixes sat in this list
  until v2.17 and they are why the ladder collapsed: on a full-stack monorepo almost every real
  unit touches a layer, so 208 of 245 specs landed D2 or D3 and `express` fired three times ever
  (design §3.6). A prefix that matches most units escalates most units. Name the risk the prefix
  was standing in for and grep for that instead — `repo-profile §11` records which prefixes were
  swapped for which greps in this repo. A prefix survives only where the directory IS the risk,
  as generated migrations are.
- **Measure a candidate row against real diffs before adding it, and prefer a gate that
  executes.** Soft delete is a real trap and is deliberately not a row: over the last 25 backend
  commits every candidate pattern fires on 36–44% of them, which is a tax rather than a
  discriminator, and its polarity is inverted — a grep for the soft-delete helper matches when
  the author **used** it, while the trap is **omitting** it, so the row fires loudest on the
  diffs that are already correct. What catches a missing filter is a gate that reads the rows
  back from the real database. Depth buys a spec and a refute agent; neither runs the
  query. Cover a trap with a gate that executes, not with a rung on this ladder.

The verify-home criterion reads OR, and the file bound is ≤4 rather than ≤2 in one directory,
because a full-stack unit is normally shared schema + handler + consumer and the old bound could
not express that (design §3.6; run-7 cut zero D0/D1 units out of six). The criterion exists so the
`verify` has a home, not so a *file type* does; red-on-revert is the property that matters, and the
build-side mutation gate (adw-build §3.4) already measures exactly it. A grep verify does NOT buy
relief from the file bound or the trap-domain list.

**The bound counts production files. Test files do not count against it.** The bound caps blast
radius, and a test file is not blast radius — it is where the verify lives, which the criterion
immediately above already requires, and whether it actually reds is measured separately by §3.4's
mutation gate. Counting it both obliges a test and charges for it, which is how a unit of three
production files with a co-located test each lands at six and can never be D1. That is not
hypothetical: `tour-flow-attribution` u1 was three production files and two tests, and the five
put it out of reach of a depth its risk profile fit. A repo whose test files are not obvious from
their names should say so in `repo-profile §2`.

**D0 (express) — status: ACTIVE · earned by PR #788 + PR #807, both mutation-clean.**
For a single-unit intent meeting every D1 criterion: the triage agent itself drafts the
flat spec in its one pass, the approval surface presents cut + spec together, and `approve` is the whole
contract approval (no fan-out, no critical-pass subagent — the mutation gate carries
the discriminating-verify property; AC completeness has no catcher but the approval glance —
accepted at this tier). When adw-init Phase 2's skip test skips the gate, the intent the owner started is
that approval, and the glance is at a surface that does not wait. The do-side never thins at any depth.

**Port shape (`shape: port`) — status: TRIAL, the first run under it is the proof.**
A unit whose acceptance is **pixel parity with a design reference**, graded by `repo-profile §20`'s
render loop. It exists because two costs came apart on one run (AXCMedApp `native-auth-flow`,
2026-09-18): the refute passes on its logic units caught three defects no screenshot can show — an
app-switcher privacy leak, a sign-up flag leaking to the next user, a double sign-in race — while
its one pure reskin (two screens, D2) spent over two hours in a one-edit-per-build pixel loop that
no refute finding changed by a pixel. Behaviour keeps the ladder. Pixels get this path.

- **Cut.** A screen with behaviour is two units: the port unit (the render) and a D2+ unit for
  state, actions, navigation and data. The port unit takes `after: [<behaviour unit>]`. A screen with
  no behaviour is a port unit alone. A port unit never shares a PR or sub-PR: its envelope is the port
  surface, which a neighbour's diff would break. Where §4's rules would group it with any unit, chain
  them instead, adding `after:` on that unit unless one of the two already orders them.
- **Depth.** Always `depth: D1` + `shape: port`, never D0 (D0 has no fan-out, and the fan-out is
  where baselines are rendered). Of the four D1 criteria, only the trap-domain one
  applies as written. The root-cause one does not apply (there is no bug). The ≤4-production-file
  bound is replaced by §20's **port surface**: the unit's production diff stays inside it. The
  verify-home criterion is met by §20's render-and-score command, whose red-on-revert the mutation
  check measures as for any verify. A port unit never escalates to D2 for failing the criteria this
  bullet replaces. There is no critical pass: a refute pass over prose cannot see pixels, and the
  check that does is the render. Surfaces print the word `port`, never `spec`.
- **Spec.** The problem, a `## Screens` table — snapshot name (only `[A-Za-z0-9_-]`) · reference
  route or state · test class · baseline mismatch · ceiling — the fixture source and any declared
  divergence. The baseline is **measured at init**, by rendering, never judged. A row that cannot render at init —
  its state is defined by an `after:` unit, or its render timed out — has baseline `deferred —
  <the state that unit defines>` or `deferred — render timed out`, and §20's Score threshold as its
  ceiling (never a guess); the implementer measures the baseline with one gate-mode run of §20's
  Renders and Score commands before its first edit. The spec follows adw-init Phase 3's D0/D1
  budget (guard rail 200, hard stop 400).
- **`verify`** renders every screen in the table in ONE gate-mode build, then `&&`-chains one
  fail-closed score per row (§20's template). A row the `verify` does not score is a Phase 4 failure.
  The approved `verify` is that template as triage instantiated it; the spec's author repeats every
  per-row part of it for each row it wrote (one score per row included), drops those of a row it
  did not write, and changes nothing else. The baseline in the table is measured in gate mode too, since
  that is what `verify` grades.
- **Build** (adw-build §3.1, §3.2): the implementer loops in §20's fast mode, every screen per
  build, then grades once in gate mode, which §20's Gate mode row bounds in minutes. The loop stops
  by §20's stop rule, which names a round cap. The
  mutation check, its per-file sweep and the §3.4 verifier's repeat of both run `verify` in fast
  mode; when the fast one is not green on the unneutralised code, the aggregate check runs in gate
  mode and the sweep is skipped. The verifier's own `verify` run is gate mode. Port units render one at a time. A diff that leaves the surface or
  touches a trap domain bounces `blocked` (`shape escalation`), the same way a D0/D1 depth
  envelope does.

## 4. Packaging

Two shapes: **independent** (unit or grouped units → one PR targeting the intent's base; grouped
units share `packaging: independent / PR N` and one title `[adw <slug> u2+u3] <title>`)
and **chain** (dependent units share integration branch `adw/<intent-slug>`; one final
PR).

Units MUST share a sub-PR (or PR) when any holds:
- they touch the same file or function, a registry path (§4.1) excepted;
- they share a root cause;
- one's correctness depends on the other landing in the same merge.

Units MAY be independent when each is independently correct, independently mergeable, and
independently revertible — no shared files (registry paths excepted, §4.1), no ordering hazard,
**no consumption of another unit's output** (disjoint file lists do NOT prove independence).

One exception: a port unit never shares a PR or sub-PR (§3 Port shape); it chains instead.

Default when it could go either way: **group**. A separate base-targeting PR is earned,
never chosen — each costs the owner +1 review, +1 local preview, and, for a `merge: hold`
intent, +1 merge consent (a `merge: auto` intent's PR merges behind adw-build §3.7's gate).

### 4.1 Overlap — registry or semantic

Two units **overlap** when their file lists share a path, or when one unit's change uses a name the
other's change creates or changes. A **registry path** is a path that `repo-profile §24` lists: a
manifest, ratchet or count file whose rows and counts a tool keeps in step with the sources, and
whose merge conflicts that profile's Regenerate command settles. A profile with no §24 has no
registry paths, and every overlap is semantic. Classify every overlapping pair before packaging:

| Overlap | Test | Cut and `after:` | Build |
|---|---|---|---|
| **registry** | every shared path is a registry path, and neither unit uses a name the other creates or changes | the overlap adds no `after:` edge and no reason to share a PR (§4's other rules still apply). Units that would be two independent PRs go on one chain level instead (two independent PRs whose registry files conflict wait for the owner at the second merge, adw-build §3.7) | in parallel. The merge that meets the overlap settles it: a sub-PR by adw-build §3.7's registry sync, a chain's close by adw-build Phase 4, an independent PR at adw-build §3.7's merge gate when the files merge without a conflict |
| **semantic** | anything else: a shared path that is not a registry path, or one unit uses a symbol, helper, wording (a user-facing string) or projection field that the other creates or changes | **one unit, not a chain** (two units that edit one existing file may still share a PR or sub-PR, as above). Past §4.2's size guard: a producer unit that creates the shared thing, and consumer units that each take `after: [<producer>]` and no `after:` on each other | the producer first; its consumers as siblings on the next chain level, in parallel (adw-build Phase 1) |

**Telling them apart from a file list.** (1) Intersect the two units' file lists: at triage, the
files each unit is expected to change; after the fan-out, the paths in the spec's `## Implementation`
table or the plan. (2) Drop every path one of §24's globs matches. (3) Nothing left, and no name that
one unit's change creates or changes appears in the other's → registry. Anything left, or such a
name → semantic. **When unsure, it is semantic**: a unit with no file list yet, a name that could be
either, one row of a registry file that both units may change. That costs parallelism, never a
broken merge. A registry overlap that was semantic after all surfaces at the merge, where
Regenerate refuses a conflict it does not own (one row changed on both sides) and the merge stops
as any conflicting merge does (adw-build §3.7 and Phase 4).

**Extend mode (§1.1).** A semantic overlap with an UNBUILT unit amends that unit: one unit. With an
OPEN-PR unit, whose PR is never amended, the new unit is its consumer: `after: [<that unit>]`. With a
MERGED unit, the new unit cites it; the merged code is on the base. A registry overlap with any of
them is a new unit with no `after:` on it.

### 4.2 Size guard — a merged unit stays verifiable

A unit cut as one under §4.1 stays one while both hold:

- it is expected to change at most **8 production files** (§3 counts them). adw-build §3.2's
  per-file mutation sweep checks at most 8, so past 8 some file loses its own red-on-revert check;
- its spec stays under its depth's **hard stop** (adw-init Phase 3, artifact budget).

Past the file bound, triage splits the unit at a seam. Past the hard stop, the author's one `needs
you` split question (adw-init Phase 3) proposes that split as its default. **A seam is one new thing — a symbol, a helper, a
wording, a projection field — whose definition and tests sit on one side and only its uses on the
other.** The definition side is the producer unit. Each set of uses with files of its own is a
consumer unit, `after: [<producer>]`. A cut at a seam leaves no path in two units except registry
paths. No seam (the parts edit the same functions) → the unit stays whole, and its size is reported
as for any unit (adw-init Phase 4). §3's criteria judge a merged unit whole: parts that were D1 each
make a D2 unit once together they pass 4 production files.

## 5. Chain conventions (contract, not style)

- **Integration branch:** `adw/<intent-slug>`, created from fresh `origin/<base>` (§2
  `base:`, default `repo-profile §3`), pushed to origin at chain open (a sub-PR cannot target a
  base that exists only locally).
- **Unit branches:** `adw/<intent-slug>-uNN` — dash, not slash (`adw/<slug>/uNN` is an
  invalid git ref while the integration branch exists).
- **Sub-PR titles:** `[adw <intent-slug> uNN] <unit title>` (grouped units:
  `[adw <intent-slug> u2+u3] <title>`). The unit id must be recoverable from `gh pr list` —
  unit ids are unpadded everywhere (`u2`, never `u02`); resume depends on title↔header
  equality.
- **Labels** (names are contract — they store the §5.1 metrics):

  ```bash
  gh label create adw:blocked --color D93F0B --description "ADW: escalated finding or gate-file diff — needs the owner" || true
  gh label create adw:failed  --color B60205 --description "ADW: fix cycles exhausted or environment fault" || true
  gh label create adw:hold    --color FBCA04 --description "ADW: the owner holds this PR — the run will not merge it" || true
  gh label create adw:auto-merged --color 0E8A16 --description "ADW: merged by the run after its gate passed" || true
  ```

  After the creates, `gh label list --search adw` MUST list all four — the `|| true`
  swallows a gh outage that otherwise resurfaces far from the cause as a failed
  `--add-label`.

- **Derived anchor, never stored:** a sub-PR's verify base = `git merge-base
  adw/<intent-slug> <unit-branch>`. (Design §4.1's "records the base SHA" is satisfied by
  derivation — valid because the integration branch is never rebased mid-chain; sync
  happens only at chain close.)
- **Resume:** enumerate every adw PR of the intent — BOTH bases (`adw/<intent-slug>`
  AND the intent's own base: independent units target that base and are invisible to a
  chain-only listing), states merged + open + closed:
  `gh pr list --state <s> --base <b> --json number,title,headRefName` — keep PRs whose
  `headRefName` is `adw/<intent-slug>` or matches `adw/<intent-slug>-u*`, then map the
  title's unit field back to unit ids. The field is `+`-separated (`u2+u3`): EVERY
  listed id maps to that PR's state. No state file.

## 6. Consent carve-out (exact)

The pipeline may merge ONLY:

- a sub-PR for a unit of the **current intent**, whose base is that intent's **integration
  branch**, whose loop reached **`ready`** or **`blocked`** (a blocked sub-PR merges as a
  *carried block*, below), and whose evidence block's `verified` row equals its head (adw-build
  §3.4, §3.7). Provenance is the authority — a PR that merely targets some `adw/*` branch does not
  qualify;
- an independent or final PR of the **current intent**, into the intent's `base:` or the default
  base, when the intent's specs say `merge: auto` (§2) and adw-build §3.7's merge gate passes.
  The owner's `approve` on a surface that printed `merge   auto` is the consent (§7). When
  adw-init Phase 2's skip test skipped the gate, the intent the owner started is: a typed
  `/adw:init` line, an `/adw:build <unknown slug>` routed to init, or an `/adw:dispatch` brief.

Provenance is durable, not the session's: the `merge:` flag, the `verified` row, the walk line
and the labels survive a compaction and a new session, so any run building that slug may merge
when they allow it. A run never merges a PR of another slug. A run never merges into the
production branch (`repo-profile §3`) on its own: no flag opens it. Only the owner's "merge" for
that PR does, through `adw-merge-gate.py merge --owner` (review-core §8). Any other PR targeting the default base or the
intent's `base:` branch (§2) requires explicit human consent, always — a `base:` override does not
open a consent side-door. One more path: the owner's "merge" for a PR into the default base or a feature branch may reach the
child through an orchestrator the owner turned on, quoted as the owner's words (`adw-orchestrate.md` §5);
for the production branch only a line typed in the child's pane counts. The orchestrator itself runs
`--owner`, into any base, the production branch included, only for the one PR the owner typed `merge <PR>`
for, as a line of its own, in the orchestrator's own pane (`adw-orchestrate.md` §8). And an orchestrator the owner turned on (`adw-orchestrate.md` §8)
may release the merge gate's hold on condition 7, 8 or 9 of a run's PR into the default base, with a
stated cause, through `adw-merge-gate.py merge --orchestrator`; every other condition still holds, and
the PR carries an `adw orchestrator released` comment.

**A chain asks the owner once, at the final PR.** The consent for every sub-PR merge of a chain
was given when the owner typed `approve` on a cut that shows the chain (§7), or started the intent
whose gate adw-init Phase 2 skipped on such a cut. So:

- **Never ask before a sub-PR merge.** "May I merge #N into `adw/<slug>`?" is not a question this
  contract has. Merge it (adw-build §3.7) and build the next unit.
- **A standing no-merge instruction does not reach a sub-PR.** A memory, a CLAUDE.md line or a
  brief that says "never merge without my word" or "do not merge anything" is about PRs into the
  intent's base, the default base and the production branch: the one consent this section keeps
  for the owner. It stops a sub-PR merge only when it names sub-PRs or the integration branch
  ("do not merge sub-PRs", "stop after each unit"). A session that writes a brief for another
  session never adds a no-merge line of its own. An approved `merge   auto` line, or an intent
  the owner started whose gate adw-init Phase 2 skipped for a `merge: auto` intent, is the owner's
  word for that intent, given after any standing line; a standing line still binds an intent whose flag is `hold`.
- **A `blocked` sub-PR does not stop the chain. It is carried.** The sub-PR keeps its
  `adw:blocked` label and its PR body, is merged into the integration branch, and the chain builds
  on its recommended default. The final PR then lands `blocked`, never `ready`, and lists every
  carried block with its default (adw-build §3.7, Phase 4). The owner answers them all there, once.
- **The design sign-off waits for the end, too.** Where `repo-profile §23` asks for it, the owner
  signs off every unit's renders once, after the last unit is built (adw-build §3.2a). Sub-PRs merge
  before it. No PR that carries a unit's `## Visual scope` table merges into a base before it:
  adw-build §3.7's merge gate holds it (condition 10).
- **What still stops a chain:** a `failed` sub-PR; a `blocked` sub-PR the next unit cannot build
  on (adw-build §3.7 names three cases: a `depth escalation` or `shape escalation`, whose
  default replaces the unit, a red gate on the pushed head (but a port unit that is `port not converged` is carried), and a driver that returned no
  `verified <sha7>`); a sub-PR whose head is not its `verified` row (adw-build §3.7); a
  registry sync that stops (adw-build §3.7); and a merge-time assertion mismatch (adw-build
  §3.7). Each of these is a line on the run report, not a question.

Thirteen sub-PR merge questions reached the owner in twelve days of runs (2026-09-20 to 10-01):
eight for a `blocked` sub-PR, two from a no-merge line a dispatching session wrote into a brief,
two from a permission denial, one from a session restart. All thirteen were answered "merge",
and the owner gave the standing order ten times ("build all the chain, don't stop at every unit
merge").

**A merge the owner gave the word for is the same bare call.** When the owner says "merge" for a PR
into a base, the merge is adw-build §3.7's step 2: one command, alone in its Bash call, the head
sha written out. For an independent or final PR with a `verified` row, adw-build §3.7's "owner's
word on a base that moved" runs first: it tests the merge result and never moves the head. A
chained line is refused by a permission check even after the word: the owner typed six merges by
hand for that reason in the same twelve days.

## 7. Surfaces — the format contract

Four surfaces, named for what they are. The `S<N>` codes are retired — they said nothing
and appeared in three files' cross-references:

| Surface | When | Old code |
|---|---|---|
| **approval** | `/adw:init`, interactive — the human gate | S1 |
| **handoff** | `/adw:init` exit | S2 |
| **run report** | `/adw:build` exit | S3 |
| **PR body** | a `blocked`/`failed` sub-PR | S4 |

Five rules (owner feedback, structural after prose failed twice):
1. Every surface has a **directive slot** — async surfaces open with a `Next:` first line;
   interactive prompts end on the verb menu at the cursor (an approval surface whose gate was
   skipped ends on its skipped-gate line instead).
2. **The report is the whole message.** No narration before or after. Each fenced template below
   ends with a `← nothing follows this block` annotation for this reason: stated only here,
   the rule loses to whatever instruction sits at the cursor when the surface is printed.
   A run that prints the handoff and then explains itself in three paragraphs has violated
   the contract, however good the paragraphs are.
3. **Decisions read plainly** — one sentence a non-engineer can act on, recommended
   default first. Engineering detail one level down (spec or `<details>` fold).
   **Never offer a bare id, or a label you made up, as the thing to choose or run.** `C1`, `u14`,
   `Q13`, "the seat-now line": the same sentence says what it is. This binds every question a run
   asks, the ones outside these four surfaces included. 17 owner replies in twelve days were a
   form of "what is this?" (2026-09-20 to 10-01).
4. **The ask rule binds every question as well** (adw-init Phase 0.7): mid-build, on the run report,
   and in the chat after it. A question that fails the rule is not asked. Decide it, act on it, and
   say what you decided in one line, so the owner can reverse it: a `note` row on the run report, or
   one line in the chat after it. This includes "say `rerun` and I start" and "C1 or C2?" with a
   recommendation a reasonable owner would not reject. Four things still wait for the owner: a merge
   (§6), going on past the spending limit (§7.3), the `base:` branch (adw-init Phase 0.7; a base other than the default keeps adw-init
   Phase 2's gate), and the `default:` printed after a stop: `blocked`,
   `failed`, or an adw-build §3 progress condition or backstop. That default is the owner's to take.
   A fifth waits only where `repo-profile §23` asks for it: adw-build §3.2a's design sign-off, asked
   once per run, on the run report, after the last unit is built, and again after each note.
   A run that re-runs itself after its own backstop has defeated the backstop. In 2026-10-02..10-21,
   where the outcome of such a choice was clear, the owner took the recommendation or delegated it 29
   times of 34: "when you recommend to accept, just do it and tell me in the end … if you stop the
   pipe is worse".
5. **Depth renders as its §3 word** — `express` / `spec` / `plan` / `design` — on every
   surface and in every `note` line. A `shape: port` unit renders as `port` instead of `spec`.
   `D<N>` is the contract's code and the spec header's
   value; it is never printed to a human.

### approval — the human gate (interactive, `/adw:init`)

```
Intent: <one line>
card    <ref> — <status>                   ← only when the intent came from a card (§10 Intake)
designs <n>                                ← only when the intent has `designs:`
base    <branch> — <one clause why>        ← only when not the default base (§2 base:)
merge   auto → <base>, after a clean walk  ← or: merge   hold — <why>; ALWAYS prints (§2 merge:)
e2e     walk — <why>                       ← or: e2e     hunt — <why>   (adds about <n>m); only where §21 has a `Hunt` row, or with `--e2e` (§2 e2e:)
cost    about $<n> at API prices (8 of 10 runs: $<lo>–$<hi>) · <u> units · walks not included   ← `adw-spend.py estimate`'s line, as printed (§7.3); no line when it printed `off` or `unknown`
extends <slug> · u1–u6: merged u1 u2 u3 u5 · open u4 (#820) · unbuilt u6   ← extend mode (§1.1)
followup <slug> → <slug>-f<k>              ← `--followup` only (adw-init Input)

needs you  2                               ← or: none — answer by number; blank = defaults
  Q1 (u4) — <one plain-language question>? default: <recommended default>
  Q2 — <question>? default: <recommended default>
decided  Q3 <few words>: <answer> · Q4 <few words>: <answer> — reopen by number   ← only when the decide pass settled any (adw-init Phase 2); a skipped gate prints it without `— reopen by number`

cut     chain A ── adw/<intent-slug>: u1 → u3 · independent: u4 · u5 · u6
  u1  plan     <unit title>
  u2  spec     <unit title>                [same sub-PR as u1 — <short reason>]
  u3  plan     <unit title>                [after u1+u2]
  u4  spec     <unit title>
  u5  spec     <unit title>                [same PR as u4 — <short reason>]
  u6  spec     <unit title>                [amend — <delta>; extend mode, no new PR]

⚠ spec criteria covered by no unit: <list | none>   ← ALWAYS prints, `none` included
⚠ owner: <reason>   ← only for an owner-only risk that is no question (adw-init Phase 2); never blocks the skip
⚠ orchestrator on <tier> — 60–91% of run cost is this window; restart with claude --model sonnet   ← only when above sonnet (§8); never blocks the skip
⚠ <one line each: gate-visibility gap (design §2.2 rollout rule), shared-file hazard,
   uncharted territory>                    ← these print only when they exist. A no-gate unit prints exactly `⚠ no trustworthy gate sees <uN>`; that line and a non-`none` coverage line block the gate skip, no other `⚠` does (adw-init Phase 2)

approve → cut + build · decide → you settle the open questions, then build · specs only → stop after specs ·
detail · re-cut "<instruction>" · regroup "u3→sub-PR 1" · depth "u4→spec" · shape "u4→port" · merge auto · merge hold · e2e hunt · e2e walk · reopen Q3   ← `merge auto` only when the base is not the production branch (§2 merge:); `e2e hunt` and `e2e walk` only when an `e2e` line prints; `decide` only when `needs you` is not `none`; `shape` only when repo-profile has a complete §20 (§2); `reopen` only when a `decided` line prints

                        ← nothing follows this block: no summary, no narration. A skipped gate ends otherwise: see the skipped-gate variant below
```

The surface is **brief by default**: everything above is all that prints. `detail` and
`fyi` do NOT render — the `detail` verb re-renders the whole surface with them appended:

```
detail — challenge anchors
  u1  why-plan: <one line naming which D1 criteria hold/fail> · verify: <command>
  u2  why-spec: <one line> · verify: <command>
  …
fyi
  · <one line each: decisions already taken, with their default applied>
```

Brief is the default because the surface is read by people who did not write the
pipeline, and the pre-v2.8 shape buried both the cut and the asks under rationale
(owner-reported, twice). Hard rules:

- **Hazards are `⚠` lines, never `fyi`.** `fyi` used to carry gate-visibility gaps,
  shared-file hazards and uncharted territory alongside settled decisions; brief mode
  would hide exactly those. The split is mechanical, decided when the line is written,
  not at render: anything a human might act on is `⚠` (always printed), anything already
  decided with its default applied is `fyi` (hidden) — except a triage question the decide
  pass settled, which prints on the `decided` line. `⚠` is the one zone that grew when
  `approve` started building — see the verb semantics below.
- **The cut line prints the depth WORD** (§3), never `D<N>`. `detail` prints `why-<word>:`
  to match (`why-port` for a port unit).
- **Anything that needs an answer is a numbered `QN`, never an fyi bullet.** A line
  containing "confirm", "your call", or a question mark inside `fyi` is a contract
  violation — run-6 buried its base-branch override there as concern #1 of ten. Q ids
  are run-wide and start at triage's list (some are settled by the decide pass, so `ask` rows can skip a
  number): the handoff continues after the highest id, and a question answered at the gate keeps its id
  and does not reprint.
- `why-<word>` and `verify` live only in `detail`, ONE line each — still the anchor the
  human is invited to challenge (run-1: an unchallenged D2 cost a 307-line plan for a
  24-line diff; run-7 stretched the one-liner to four lines). Brief-by-default does not
  make the anchor optional: it must be WRITTEN for every unit and held ready, so `detail`
  answers instantly and a re-cut round never re-derives it.
- `fyi` lines are one line each, context only — a decision already taken prints with its
  default applied, not as a pending item.
- **Extend mode: every `amend: uNN` gets its own `cut` line marked `[amend — <delta>]`,
  and the `extends` line names each prior unit's state including `unbuilt`.** An amend
  rewrites an already-approved spec (§1.1); leaving it off the scan zone hides the run's
  only spec mutation from the gate that exists to see it.

The `⚠ spec criteria covered by no unit:` line is mandatory even when `none` — omitting
the hard unit makes every metric look better, and this line is the one silent failure the
human gate catches for free.

**Verb semantics.** `approve` = freeze the cut, run the fan-out, print the handoff, then
continue straight into `/adw:build <slug>` **in the same session, in the same turn**.
`specs only` = everything except that last step; it is the old plain `approve`, kept for
reading the specs before any code exists. `decide` = the owner hands the open `ask` rows back:
the run settles each one (adw-init Phase 2), then does what `approve` does. Two consequences the
surface must own:

- **`approve` consents to code, not just to the cut.** Design §6 used to get that consent
  from the human invoking build; with the round-trip collapsed, nothing stands between
  this verb and an implementation subagent. That is why the menu spells out
  `approve → cut + build`, why every hazard is a `⚠` line the brief surface still prints,
  and why the `⚠` split above is not cosmetic. The merge carve-out (§6) does not move:
  sub-PRs still merge only into the intent's own integration branch, and the PR to
  `base:` still needs the owner's consent, which an approved `merge   auto` line gives: on
  that surface, `approve` is the owner's explicit consent for the intent's merges into
  `base:` once adw-build §3.7's merge gate passes (§6). On `merge   hold`, the owner merges
  the PR to `base:`. On a cut with a chain, `approve` is also the consent for every sub-PR
  merge of that chain (§6): the run does not ask again per sub-PR. When adw-init Phase 2's skip
  test skips the gate, the intent the owner started gives the same consent as `approve` on the surface
  it prints: nothing on that surface asked for the owner.
- **The `merge` line always prints**, `auto` or `hold`, with the base it names. `merge auto` and
  `merge hold` re-render the surface with the new value, and the run writes it to every spec of
  the intent before the build starts. `merge auto` is refused when the base is the production
  branch (§2 merge:).
- **The `e2e` line** prints in a repo whose `repo-profile §21` has a `Hunt` row, and in any repo
  under `--e2e`. `<n>` is that section's `Hunt max minutes`. With `--e2e` and no `Hunt` row it reads
  `e2e     hunt — this repo cannot hunt yet; the PR will wait for you`. `e2e hunt` and `e2e walk`
  re-render the surface with the new value (§2 e2e:).
- **The collapse is gated on a clean exit.** A non-empty `needs you` on the handoff stops
  there exactly as `specs only` would — a pending critical-pass question is the whole
  reason the round-trip existed, and auto-defaulting it sight-unseen would bake the answer
  into the implementation.

D0 (`express`) approval variant: the draft flat spec body renders as a fenced block
between the `⚠` lines and the verb menu — cut + spec are one approval surface, and the
prompt still ends on the verb menu, or on the skipped-gate line (rule 1). The body renders in brief mode too; it is
the artifact being approved, not detail.

**Skipped-gate variant.** When adw-init Phase 2's skip test passes, the surface prints as it does
at a gate that waits, with this one line in place of the verb menu:

```
gate skipped — no question needs you and no blocking ⚠ line, so this runs as if you typed approve

                        ← no TEXT follows this block, and the same message carries the tool call that starts adw-init Phase 3 (the first unit agent's dispatch, or a D0 spec's write)
```

That line is the directive slot (rule 1): it tells the owner that nothing waits. The run goes on in
the same turn: a message that holds the surface and no tool call ends the run. No verb is read on
this surface, so it offers none: the `decided` line drops `— reopen by number`.

### handoff — end of init (async; a run boundary, not always a stop)

```
Next: nothing — building u1 · u3          ← `approve` or a skipped gate, clean exit: build starts this turn
specs      <specs-dir>/YYYY-MM-DD-<intent-slug>/   N units
plans      u1 u3  ·  none: u2 u4 (below design — plan is in the spec)
⏱ run      machine 41m · your gate 3m                ← unconditional (§7.1)
asks       shown 3: owner 1 · default 1 · delegated 1 · auto-decided 4   ← unconditional (below)
needs you  none
decided    Q1 <few words>: <answer> · Q4 <few words>: <answer>   ← only what the `decide` verb or Phase 5's decide pass settled

                        ← no TEXT follows this block, and the same message carries the tool call that starts the build (adw-init Phase 5 step 3)
```

Stopping variant — `specs only`, or `approve` or a skipped gate with a non-empty `needs you`:

```
Next: /adw:build <intent-slug>
specs      <specs-dir>/YYYY-MM-DD-<intent-slug>/   N units
plans      u1 u3  ·  none: u2 u4 (below design — plan is in the spec)
⏱ run      machine 41m · your gate 3m                ← unconditional (§7.1)
asks       shown 3: owner 1 · default 1 · delegated 1 · auto-decided 4   ← unconditional (below)
needs you  2                     ← ids CONTINUE the approval surface's sequence:
  Q3 (u3) — <one plain-language question>? default: <recommended default>
  Q4 (u3) — <question>? default: <recommended default>
decided    Q5 <few words>: <answer>   ← only what Phase 5's decide pass settled

                        ← nothing follows this block: no summary, no narration
```

The first line is the directive slot (rule 1) and it is the run's state in one line: a
`Next:` naming a command means the human acts next; `Next: nothing` means the session
does. Never print `Next: /adw:build <slug>` and then build anyway — that line is what the
human reads to decide whether to walk away. **And never print `Next: nothing — building …` and
then stop:** a message that ends on that block with no tool call has ended the run. 3 of 9
building handoffs did exactly that (2026-09-20 to 10-01), and the owner came back to "why did you
stop when you don't need my input on anything?".

`needs you  none` when empty. **Items are numbered `Q1..QN` in ONE sequence across the
whole run — the sequence starts at the approval surface, and the handoff continues it, never restarting and never
labelling by bare unit id** — the owner answers by number (`1- …`, `Q3: no`), and
repeated unit labels give them nothing to reference (runs 3 and 6 both shipped
`u1 · / u1 · / u2 ·` shapes; both times the answers came back by guessed position).
The same `QN` ids carry into the specs where defaults are recorded.
Ids are given to every triage question before the decide pass (adw-init Phase 2) and never
renumbered: only `ask` items are rows under `needs you`, so a gate can show `Q1` and `Q4`, and the
handoff's new questions continue after the highest id. `decided` ones print on the approval
surface's `decided` line; the handoff's `decided` line carries only what was settled after that
surface printed (the `decide` verb, Phase 5's decide pass). A `decided` line is never counted in
`needs you N` or in the stopping test above.
**The `asks` line counts every question this run put to the owner** — approval-surface
`ask` rows — by how it settled: `owner` (answered by number), `default` (left blank), `delegated`
(`decide`, "critically decide", "you decide"). `auto-decided` counts the questions a decide pass settled
without showing them. When nothing was asked the line reads `shown 0: — · auto-decided <n>`. A question counts once, by how it last settled: a
`reopen`ed one counts by its new answer, and an `ask` row a `re-cut` removed counts nowhere. Keep one `QN → how` row per question in context; if compaction dropped them, the line reads `asks n/a — not recoverable`. On a stopping handoff, rows still unanswered count as `pending`. It is the measure of the ask rule (adw-init
Phase 0.7): **`delegated` above ~15% of `shown` means the rule lets through questions the run can
settle**, and `default` above ~50% means it asks what no owner disputes. Before this line, the
measurement took a 96-gate transcript sweep. It goes into the evidence block of every PR built in the same run (adw-build §3.4); a build started later writes `n/a`.
Unanswered items ship with the recommended default, recorded in the spec. A single-unit
(flat-file) intent prints its spec's flat path on the `specs` line instead of a folder.

### run report — build exit (async, end of `/adw:build`)

```
Next: review + preview + merge PR #NNN (<which>)   ← or, nothing left for the owner: Next: when you test, gh pr list --state merged --label adw:auto-merged
                                                   ← or, past the spending limit: the question of §7.3
                                                   ← or, with a pack: Next: sign off the design — open <pack>, then reply ok, or a note naming the unit
merged   #NNN  <desc> — <units> · walk clean · screens <url> · polish <p> · refuted <r> · ⏱ <N>m   ← merged by adw-build §3.7's gate
ready    #NNN  <desc> — <units> · gates green · review clean · ⏱ <N>m   ← a PR the gate held ends · held <n>: <reason>
blocked  #NNN  <unit> — <one sentence>; default: <recommended default> · ⏱ <N>m
failed   none
unbuilt  none
sign-off <pack> — <u> units · <r> rows: pass <p> · fail <f> · unscored <s> · no image <i>   ← only while a PR waits at sign-off pending (adw-build §3.2a); the page banner counts screens (one per state), this line counts rows; ends · <m> images missing when the script counted any
⏱ run    machine 2h38m · your gate 20h04m   ← unconditional (§7.1)
cost     <x>× expected by now · $<spent> of $<n> · walks not included   ← Phase 5's spend check, without its first word (§7.3); no line on `off` or `unknown`
note     contract <short-sha> · adw plugin <version>   ← unconditional, always the first note line
⚠ ADW plugin <installed> is behind <latest>: run /plugin marketplace update   ← only when the session context carries that line (the plugin's version hook), or the skill's identity output carries `⚠ ADW plugin: contract sha unknown …`: print it as it is, right after the contract note; the line `could not check for updates` is printed the same way
note     review #NNN — <what ran instead of /adw:code-review or the §25 command>   ← only when a PR skipped it
note     spend passed 2× expected                        ← only when a spend check of this run printed `goal` or `limit` (§7.3)
note     spend unknown — <why>                           ← only when Phase 5's spend check printed `unknown` (§7.3)
note     window <N>k — compact before resuming             ← only when ≥400k
note     tier <uNN> <word> author=<tier> impl=<tier>       ← only for units built below opus (§8)
⚠ agent type adw-reader missing — enable the plugin or copy agents/ (README)   ← only when a dispatch fell back (§8)
note     orchestrator <tier> — restart the next run with claude --model sonnet   ← only when the session ran above sonnet (§8)
note     level <uNN>+<uNN> built concurrently              ← only when a DAG level ran >1 unit
note     card <ref> — <what was not kept up to date, and why>   ← only when the tracker was off or a call failed (§10)
note     run-clean: 3 worktrees, 2 DerivedData dirs, freed 7.9 GB; kept 1   ← unconditional (adw-build Phase 5)
note     kept run state <path>                           ← only when run-clean could not delete adw-runs/<slug>/ (§1)
note     kept     adw-<slug>-u2  uncommitted: <paths>      ← one per item run-clean kept
note     <further run-level caveats — one line each, only when present>

                        ← nothing follows this block: no summary, no narration
```

`ready` and the words `review clean` may not be printed on evidence the runner asserts:
adw-build §3.6 (→ `/adw:pr-ready` §5) fetches the PR's comments and reviews and requires one
dated after the last production-code commit (NOT `$VSHA` — a docs-only amendment must not
demand a re-review the void rule exempts). None → the line is `blocked`; so is any `[Blocking]` a
review lists under `🔧 To fix` that `/adw:pr-ready` §5's grader cannot close, and so is a grade that did
not run (`fetch failed`, `NOT RUN`). One line per PR, ordered
merged → ready → blocked → failed → unbuilt. These five keywords are the
only PR states — a PR whose `ready` was voided by a post-review amendment (adw-build
§3.6) prints on the `blocked` row, never as a sixth state and never as `failed`. `merged` is
a PR adw-build §3.7's merge gate merged this run; `screens <url>` links its screenshots
comment, and `polish <p>` and `refuted <r>` count the walk's rows that print but do not stop a
merge. A `ready` PR the gate held ends `· held <n>: <reason>`, the evidence block's `merge`
row: the owner merges it, or clears the reason and re-runs. **When the spending limit stopped a unit, `Next:` is §7.3's
question, before every form below.** When every PR line is `merged` and no unit is unbuilt, `Next:` is `Next: when you test, gh pr list --state merged --label adw:auto-merged`.
Multiple `ready` PRs → the `Next:` line lists them in merge order. **While a PR of the run waits at
`sign-off pending` and adw-build §3.2a built the design pack, `Next:` is the sign-off, whatever the
PR states** (after a spending limit it is asked on the `sign-off` row instead: `ok`, or a note naming the unit): `Next: sign off the design — open
<pack>, then reply ok, or a note naming the unit`, with `<pack>` the absolute path of its
`index.html`. The `sign-off` line under the PR lines names the same path and the row counts of the
whole pack. It is the one design question of the run; the PRs it holds keep their own lines, and a
carried block keeps its own `default:`. A pack that did not build prints `sign-off pack failed` and
a `note` line with the script's `pack failed — <why>`. `· ⏱ <N>m` is
unconditional on every PR line — **net of owner wait**, exactly as §7.1 computes it
run-wide (`machine = (T3 − T0) − gate`): the per-PR number must not charge the human's
latency to the unit. It is **reported, never a trigger** — v2.12 replaced the wall-clock
bound with adw-build §3's progress conditions — and it is durable only because adw-build
§3.4 lands it in the PR body; the terminal line does not survive the session. A PR line may carry trailing `· ⚠ <flag>`
annotations (e.g. `· ⚠ no trustworthy gate sees this unit`, `· ⚠ baseline red: <gate>`); a final PR
landed `blocked` by a carry adds one line per carried sub-PR, `carried #<n> <unit> — <reason>;
default: <default>` (adw-build Phase 4); every user-visible PR body carries a `## Smoke` section
of cases (adw-build §3.5); an independent or final PR in a repo whose profile has a §21 adds
`· smoke clean` after `review clean` (a `blocked` line has none: after its default), or one `· ⚠ smoke …` flag, plus `· ⚠ screens not posted — <reason>` when the screenshot relay failed, either one ending `· fixed <f>`
(and `, <u> unconfirmed`) when smoke fix cycles fixed rows (adw-build §3.8): a smoke defect that its
refuter confirms is fixed, and one no smoke fix cycle fixed puts the PR on the `blocked` row; a PR
whose body says `Smoke: none — <why>` adds neither; a PR that owed a bug hunt (adw-build §3.9) adds,
after that, `· hunt clean`, `· hunt fixed <n>` or `· ⚠ hunt not run — <why>`, on the `merged` row too,
and each defect the hunt found that was there before the PR prints as a `note` line; the `note` row carries
run-level caveats (non-default `base:`, extend-mode's prior-unit summary, a
`· ⚠ mutation per-file <covered>/<total>` ratio). The first `note` line is
unconditional: `note  contract <short-sha> · adw plugin <version>` — the commit the loaded contract came from:
`python3 "<plugin>/scripts/adw-contract.py" sha` (§9). One repository, one commit, one sha, and it is the same
value `CONTRACT_SHA` carries in the evidence block. A tree sha, or a `%h` over a directory, is not
this stamp and must not be printed as one.

Before the extraction this line was harder than it needed to be. Each repo held its own copy of the
contract, so the stamp had to name a *file list* rather than a commit, and it had to be read in the
main tree because a unit worktree branched off fresh origin would stamp current while the loaded
text was stale. Two stamps existed — one for the contract the run loaded, one for the contract that
was available — because those two could differ. Keeping the file list in sync between them was its
own defect class: for one version the freshness check gained two files and the stamp did not, so a
`pr-ready.md`-only contract PR printed an unchanged stamp and the anchor reported the wrong
contract for exactly the files whose body had just moved (design §10 v2.11). None of that survives
one source. There is one stamp, and it cannot lag a rename because it names no files.

Four further `note` lines are conditional. The first two exist because both failures are
silent — the run looks identical on the run report whether or not they happened; the last two exist
because both decisions are invisible after the fact, and each is the labelled sample the
next run's analysis needs:

- **`note review #NNN — <what ran instead>`**, once per PR whose review did not go through
  `/adw:code-review`, or through the `repo-profile §25` command where the profile names one (adw-build §3.6). The review path is a contract with adjudication tiers, a
  calibration loop and §7 safety stops; a hand-rolled fan-out of review subagents produces
  findings but none of that, and it reads as "reviewed" on every other surface. On the
  `team-active-seat-model` run `/adw:code-review` was invoked on 3 of 7 PRs; the other 4 were
  reviewed by 18 orchestrator-authored lenses and nothing said so.
- **`note window <N>k — compact before resuming`** when the orchestrator's context window is
  **at or above 400,000 tokens** at run report. Compaction is not schedulable from inside the loop
  (design §10 v2.13 — and a checkpoint at a unit's verdict is *inverted*, since `ready` is
  exactly when an unmerged self-opened sub-PR exists), so the only correct move is to hand
  the owner the number at a boundary where compacting is safe. Read it from the session's own
  transcript per §7.1's recovery recipe — the last `usage` record's
  `input_tokens + cache_read_input_tokens + cache_creation_input_tokens`.

  **The threshold is absolute, not a percentage of the window, because the cost it controls
  is absolute.** Every call re-reads the whole window, so spend is the integral of window size
  over calls, independent of remaining headroom — a percentage rule fires too late on a 1M
  model and too early on a 200k one (design §10 v2.15). Report `<N>k`, not `<N>%`.
  Auto-compact (~92% of window) remains the backstop, not the target. Never compact
  unprompted mid-chain.
- **`note tier <uNN> <word> author=<tier> impl=<tier>`**, once per unit whose spec/plan
  author or implementer ran below `opus` (§8's depth gate). The tier a unit was built at is
  recoverable only from the dispatch itself, and dispatches do not survive a compaction —
  so without this line a later "did the cheaper tier hurt?" question has no sample to answer
  from, which is exactly how the u4 pilot ended up as an anecdote.
- **`note level <uNN>+<uNN> built concurrently`**, once per DAG level that ran more than one
  unit (Phase 1). Names what actually overlapped, so a gate flake or a merge conflict at
  chain close can be attributed to concurrency instead of re-diagnosed from scratch.
- **`note orchestrator <tier>`**, when `ORCH_TIER` (§8) is above sonnet. The session's tier
  is the largest single cost term in a run and the only one no dispatch line records — it is
  visible in the bill and nowhere else. The evidence block carries it per PR; this line is the
  run-level copy the owner reads before starting the next run.

One more `note` line is unconditional: **`note run-clean: …`**, the last line of adw-build
Phase 5's cleanup script, verbatim, and after it one `note kept …` line per item the script kept.
A kept item is disk this run did not free, with the reason it would not. The owner frees it by
hand: `/adw:cleanup` skips a dirty or unpushed worktree too. A non-zero exit prints
`note run-clean failed — <the script's last line>` instead.

Nothing else is printed, except the `note` lines of the cleanup that adw-build Phase 5 runs again after
post-report work.

### PR body — a `blocked`/`failed` sub-PR (async)

First line `Next:` (what to decide or fix) · then the one-sentence reason with recommended
default (`blocked`) or the last red gate output (`failed`) · then, when the PR halts a
chain (`failed`, or `blocked` and not merged: §6), the remaining unbuilt units and why the
chain stopped · everything else under a
`<details>` fold, never above the decision line. A `blocked` sub-PR that is carried (§6) says so
on its `Next:` line: `Next: answer on the final PR — merged into adw/<slug> as a carried block`.

### 7.1 The `⏱ run` line — machine time vs gate time

`machine` is wall-clock the pipeline spent working; `your gate` is wall-clock it spent
blocked on a human answer. Both surfaces carry the line unconditionally, `0m` included.

Take `date +%s` at these points: **T0** run start (before any dispatch) · a **T1/T2**
pair around every halt that waits on the owner — the approval surface, a re-cut round, a mid-build
question, the design sign-off (adw-build §3.2a: once per pack, run-level) — T1 immediately before the print, T2 on the
answer (a surface printed under adw-init Phase 2's skip test waits for nothing and gets no pair) ·
**T3** at every `⏱ run`
print, which on a chained run means twice: once for the handoff's partial, once for the
run report's total, over one continuing series.
**Tag every pair with the unit whose PR loop it interrupted** (`—` for a run-level halt
like the approval surface, which precedes every loop): without the tag the run total is derivable but the
per-PR `owner-wait` of adw-build §3.4's evidence block is not, and it defaults to a
`0m` nobody measured. Then
`gate = Σ(T2ᵢ − T1ᵢ)` over every pair and `machine = (T3 − T0) − gate`. Deriving machine
by subtraction rather than by summing work intervals is deliberate: a halt nobody
stamped inflates `machine`, which reads as the pipeline's own cost and gets
investigated — the failure direction that self-corrects. `/adw:build` reached through
`approve`, or through a gate adw-init Phase 2 skipped, continues the same T-series rather than restarting it — one invocation
the owner experiences as one run reports as one run. A build reached by a fresh
`/adw:build` starts its own series with `gate 0m`.

**This stores nothing** — the stamps are `date` output in the session transcript, which
is where every other free metric already lives (design §5.1's prohibition is on a run
database, not on reading your own transcript). Do not write a timing file. The one stamp a script keeps
is T0, for the spend check (§7.3).

**If a `T1`/`T2` pair is no longer in context at the run report, recover it before summing `gate` —
do not treat it as zero.** Compaction evicts stamps from the *window*; it does not delete
them. The session transcript persists on disk at
`~/.claude/projects/<project-dir-slug>/<session-uuid>.jsonl` (one JSON object per line;
the slug is the cwd with **every** non-alphanumeric → `-`, spaces and dots included, so
derive it — `pwd | tr -c 'A-Za-z0-9\n' '-'` — rather than swapping only `/`, which yields
a path that does not exist on any spaced path, this repo's among them; the current session
is the newest `.jsonl` by mtime that greps for this run's intent slug, since mtime alone
can land on a concurrent session in the same cwd — dispatched subagents' own transcripts
sit under the sibling `<session-uuid>/subagents/`),
and reading your own transcript is explicitly inside the prohibition's carve-out, above.
This matters because `machine` is derived by subtraction: an unrecovered pair does not
show up as a gap, it silently folds the owner's wait into the pipeline's own cost —
inverting the one distinction §7.1 exists to draw. A fresh `/adw:build` invocation is NOT
this case (it starts its own series at `gate 0m`); mid-run compaction is. If the pair
genuinely cannot be reconstructed, say so on a run-report `note` line rather than reporting a
number the transcript cannot back. Recovery is scoped to the stamps: a readable transcript
never re-establishes merge provenance, which §6 keys on the durable facts it names (the flag,
the `verified` row, the walk line, the labels), not on what else is legible from disk.

It exists because the two numbers were conflated in the only direction that matters:
run-7 read as a 24-hour run and was 2h38m of work behind a 20-hour approval gate. Without
the split, "the pipeline is slow" and "the pipeline is waiting for me" invite the same
wrong fix (design §10 v2.10). **A `machine` number that is genuinely large is the signal
that authorises trimming; `gate` never is.**

### 7.2 What survives the session

The run report surfaces above are **terminal output and nothing else**, and every number on
them dies with the session — ten runs produced zero surviving `⏱` stamps across 35 PR
bodies (design §10 v2.12).

So anything a **later** run or retro must read goes in the **PR body**, per unit
(adw-build §3.4's evidence block): contract sha, cycle counts and what they resumed from,
the phase split, `owner-wait`, the gate exit vector, the mutation coverage ratio, the
artifact ratio. `gh pr view --json body` fetches it forever, it survives a re-review that
posts a fresh comment, and it is where a human merging three days later looks.

This is **not** a narrowing of design §5.1, whose prohibition is on a run *database* — a
file or directory a human has to maintain. A PR body is neither. Do not write a timing file.

### 7.3 The spend check — an estimate, a goal, a limit

`<plugin>/scripts/adw-spend.py` compares what a run costs with what its units normally cost this owner. The weekly analysis
writes that normal cost on the owner's machine, for the repos it reads. Each call is one Bash call that prints one line:

| When | Call |
|---|---|
| Before the skip test writes `surface.txt`, and before a re-render that changes the number of units | `estimate --units <units on the surface: new and amended ones>` → its line is the surface's `cost` line |
| At adw-init's freeze, and at the start of every build | `start --slug <slug> --t0 <the run's T0> --built <b>` (repeated in one session, it changes nothing) |
| Before a unit's first implementer dispatch (adw-build §3.1) | `check --slug <slug> --units <n> --started <k> --before-unit` |
| When a §3.6 driver returns | `check --slug <slug> --units <n> --started <k>` |
| First thing in Phase 5, and at adw-init's stopping exit | `check --slug <slug> --units <n> --started <k> --end` |

`<n>` is every unit of the intent, merged ones included. `<k>` is how many of them had an implementer dispatched, in this run
or an earlier one; with `--before-unit` it leaves out the unit about to start. `<b>` is how many had a PR, open or merged, before this run
began (0 for a new intent). Only the main session runs these calls, never a dispatched agent.

- **`ok`** → go on. **`off — <why>`** (this machine has no baseline for this repo) → go on, and print nothing about it.
- **`goal`** (2× what was expected by now, printed once per intent) → go on, and change nothing in how the run works: no cheaper tier, no
  skipped gate or review. Call PushNotification with `<slug> passed 2× its expected cost and goes on`, except in a
  dispatched child. The run report carries its `note` line.
- **`limit`** (4×; before a unit, and never before the intent's first one) → that unit does not start, and no other unit starts in this
  run. Everything already started finishes by the normal rules: its gates, verify, review cycles, and its merge by adw-build
  §3.7. A chain with a unit that did not start ends there: no Phase 4, no final PR. A chain whose units all merged runs Phase 4, and an
  independent PR ends as it always does. Then Phase 5, whose `--end` check prints `limit` again, so a compaction in between loses nothing.
  Units that did not start print on the `unbuilt` row as `<units> — spending limit`. When the chain has a merged sub-PR, add one line to
  the last one's body: `Chain stopped at the spending limit; unbuilt: <units>`.
- **`unknown — <why>`** → go on. Never retry it and never repair its files.

When Phase 5's check prints `limit`, the run report's first line is this question, whatever the PR states and before a sign-off
question, and a dispatched child reports `blocked`:

```
Next: Q<n> go on past the spending limit? Spent <x>× what was expected by now; not built: <units>. default: stop here   ← a chain that stopped adds: The finished units are on adw/<slug>: not on <base> yet, and not walked.
```

Only the owner answers it: no orchestrator or child does. In a dispatched child the decide pass runs over it as over any question, and
its line is always `ask owner cost`. On `go on` (or any yes), run
`raise --slug <slug> --units <n> --started <k>`, which allows 2× more than is spent now, then invoke `/adw:build <slug>` in the same
turn: its resume skips what is merged. A no, or silence, leaves everything as it is. An answer to the `sign-off` row on the same report
(`ok`, or a note) is read as adw-build §3.2a says, whatever the answer to this question.

The amounts are for the owner's own screen: the surface, the run report, and a child's `surface.txt`. Never write one in a PR, a
commit, a card, an issue or a dispatched agent's brief. **The `cost` line is no "paid run":** it is the run's own model use, so adw-init
Phase 0.7's "spends over $10" and `adw-orchestrate.md` §4's "paid run above $10" do not read it, and it never makes a question
an `ask` or holds the gate.

## 8. Dispatch tier (every `Agent` call, no exceptions)

**Two uses of one word.** In this file and the run commands, the *orchestrator* is the session that runs one
ADW run. A session in *orchestrator mode* (`adw-orchestrate.md`) is another thing: it answers other runs'
approval surfaces.

**The orchestrator session runs `sonnet`.** Start an unattended run with
`claude --model sonnet`, an interactive one with `/model sonnet` before `/adw:init`. Phase 0 of
both commands reads the session's own tier from its system prompt (the line
`You are powered by the model named …`) and records it as `ORCH_TIER`, substituted as a literal
wherever it prints: the approval surface's `⚠ orchestrator on <tier>` line when above sonnet,
the evidence block's `tier` line always (adw-build §3.4), and the run report's
`note orchestrator` line when above sonnet (§7). Measure, never refuse — a run that started
on Opus finishes on it; the ⚠ exists so the next one does not. It is a cost note: it never holds the
approval gate (adw-init Phase 2).

Why: on five runs measured 2026-09-10..12 (Plantoes-app `docs/adw/run-log.md`) the orchestrator
was **60–91% of each run's price-weighted cost**, against 26% in August. Its subagents had moved
to sonnet under this table; the session had not. ~75% of that cost is cache reads — a ~300k
window re-read on every one of 95–347 turns at the Opus rate — and none of what the session does
between dispatches is authoring: it classifies a red, triages a returned finding against a
written bar, edits a PR body, counts cycles — Find and Look-up jobs by this table's own
classification. The Drive row is the other half of the same measurement: on the four runs
with a per-turn attribution, 31–62% of the orchestrator's turns were the review stretch it ran
by hand (adw-build §3.6).

**Tier order and fallback.** `haiku < sonnet < opus`; any other model name the prompt reports
(`fable`, `mythos`, a name this table has never seen) counts as **above sonnet** — the safe
reading, since the ⚠ costs one line and a silent Opus-class session costs the run. If the
prompt carries no such line, `ORCH_TIER` is `unknown`, which also prints the ⚠: an unrecorded
tier is the failure this field exists to close, not a pass.

**A subagent waits for its own dispatches with report files and one blocking call, never by
polling — `review-core.md` §10 is the procedure.** The `Agent` tool has no foreground mode, so
`run_in_background: false` buys nothing, and a subagent that polls spends most of its cost doing it
(measured in `review-core.md` §10). The top-level session is the exception: it may end its turn, and
the notification wakes it.

**A pane is not a subagent.** Use an `Agent` call when this session needs the result to
continue. Use `/adw:dispatch` when the work has its own human gate, outlives this task, belongs
to another repo, or the owner said he does not want it here: `adw-dispatch.md` §1. This table
governs `Agent` calls only; a dispatched pane's tier is `adw-dispatch.md` §3.

**Every brief ends with the brief floor: `review-core.md` §11, pasted.** It is about ten lines: no
`git stash`, no printed credential, no lock script, the wait rule, the shell traps. An orchestrator
that has not loaded `review-core.md` reads that one section once per run
(`grep -n '^## §11' <plugin>/commands/review-core.md`, then Read from that line) and pastes it into
every brief it writes. Those rules lived only in files the dispatched agent never reads.

**A role that changes nothing is dispatched as `subagent_type: adw-reader`** (agents/
`adw-reader.md`, copied to the consuming repo's `.claude/agents/`, or shipped by the ADW plugin, where
the Agent tool lists it as `adw:adw-reader`: use the name it lists; `adw-reader` below means either): a review lane, a refuter, a
grader, a relay that runs one fixed command that changes nothing. adw-build's smoke relay (§21's Launch takes
locks, writes run folders and can dispatch a runner) and its screenshot relay (its script pushes and
posts) are `general-purpose`. Its definition allows only Read, Grep, Glob, Bash and
Write (no Edit, no Agent, no web tools), and where the `adw-guard` hook is installed it also denies
that role `git commit`, `git push` and every `gh` write. Read-only becomes a property of the agent
type, not a line in its brief, which still carries the brief floor. An agent that writes code, edits
a PR body or dispatches agents of its own (an implementer, a driver, a fix agent) stays
`general-purpose`. Where the Agent call fails because the repo has no `adw-reader` definition,
dispatch the same brief as `general-purpose` once and print `⚠ agent type adw-reader missing — enable
the plugin or copy agents/ (README)` on the run report. An agent that only reads and returns text, with no
report file to write (adw-init's triage and decide passes, its spec refuters), is `subagent_type:
Explore`.

**Every dispatch declares `model:`. An omitted `model:` is a defect, not a default.** An
unpinned dispatch inherits the session's tier — so the omission is invisible in the prompt and
in the result, and whatever the session happens to run on becomes that agent's tier by
accident. On an Opus session that is a 2× multiplier on input and output tokens (Opus 5.5 against Sonnet 5.5, list price 2026-10-28); on a sonnet session it silently
demotes a D3 author.

Classify by **what the agent is asked to produce**, never by who dispatches it or how
important the unit is:

| The agent's job | Tier |
|---|---|
| **Find** — refute, review, audit, scan, check against a doc, run a fixed checklist | `sonnet`. Two kinds of review lane take `repo-profile §15`'s `Lane tier` when it names one: `/adw:code-review`'s lanes (`code-review.md` 4a, 4a-panel) and adw-build §3.7's overlap review |
| **Clear a `Blocking`** — grade whether an earlier finding still holds at the head (`pr-ready.md` §5), the refutation step of `review-core.md` §9, the check of the app smoke's and the bug hunt's defect rows (adw-build §3.8, §3.9) | `opus` — takes precedence over the Find row |
| **Re-execute and relay** — run gates, report exit codes and output tails, verify, relay the app smoke and its screenshots and the bug hunt (adw-build §3.8, §3.9) | `sonnet`. Where `repo-profile §5` names a gate script, the agent runs that script and relays its table (`review-core.md` §4): the script runs the gates, the agent drives it |
| **Look up** — read a file or a history and answer a bounded question | `haiku` |
| **Apply a diagnosed finding** — a *separately dispatched* remediation agent, handed findings that already name the defect and the file; the fix agent of the app smoke and the bug hunt (adw-build §3.8, §3.9) is one | `sonnet` |
| **Author** — write a spec, a plan, or production code | **keyed on the unit's `depth:`** — `opus` at D3, `sonnet` at D0–D2 |
| **Decide** — settle each gate question or hand it to the owner (`adw-init.md` Phase 2) | `opus`; `sonnet` when every unit is D0–D1. A wrong `decided` builds unseen |
| **Drive** — run `/adw:pr-ready <N> apply` end to end for one PR (tier, review cycles — in a `repo-profile §25` repo the caller ran them, `pr-ready.md` §2 —, the post-review re-pass or its reuse on an unchanged head, evidence, verdict, cleanup) and return its machine line; or run `/adw:pr-ready` §4 and §8 alone (with §5 once the PR exists) for adw-build §3.4's verify pass and return its block | `sonnet` |
| **Adjudicate** — triage a returned finding against `review-core.md` §3.1's bar (`code-review.md` Phase 6) | the tier of the session running `/adw:code-review` — the §3.6 driver, `sonnet`. It is a check against a written bar, a Find job. A finding the bar does not dispose of clears the escalation gate and goes to the **human** as `blocked` with a default; no tier is dispatched to decide it, and no rule in `code-review.md` or `review-core.md` dispatches one |

Write the tier out even where it equals the session's; **an omitted `model:` is a defect
regardless of which tier it would have inherited.** A *fix cycle* is not a new dispatch —
adw-build §3.1 keeps the same implementer, so it stays at the tier that unit's depth
selected; the remediation row above governs only a remediation agent dispatched on its own.

The split is *produce prose the run depends on* vs *return findings the orchestrator then
adjudicates*. A finder that is wrong is caught by the adjudicator downstream; an author
that is wrong ships. Adversarial quality does not need the top tier — it needs
independence and a hostile prompt, both of which are properties of the dispatch, not the
model.

**Author tier is keyed on depth because §3's ladder already IS the design-risk gradient**
— it is the same judgment, already made, at contract time. D3 is defined as "new behaviour,
cross-cutting change, anything touching money/authz/migrations" and is the only depth that
buys a brainstorm and a design stage; D2 and below are a scoped change against a reproduced
cause. Key on the unit's own `depth:`, never the intent's heaviest unit — a mixed intent
dispatches mixed tiers in one message, and that is correct. **Depth is a claim the pipeline
already checks**: §3's D1 criteria are mechanically checkable and adw-build §3.1's
trap-domain envelope bounces a D0/D1 diff that reaches any domain `repo-profile §11` declares —
so a unit mis-declared shallow to buy a cheaper tier is caught on the build side, at the cost of a
bounce.

**The gate is deliberately more conservative than the evidence** — the one unit ever built
below Opus was D3, the tier this rule keeps on Opus. That is an argument, not a measurement,
and `note tier` (§7) is what turns it into one: the run report names any unit whose author
or implementer ran below Opus, so the next run has a labelled sample instead of an anecdote.

**Pin because an unpinned dispatch is invisible in everything but the bill** — 37 of 83
dispatches on one run were unpinned and were 91% of its subagent cost (design §10 v2.14).
Do NOT claim a
per-unit saving for the pinning rule itself; what tracks per-unit cost is depth, and the
control that kills the tempting story is in design §10 v2.15. Compare tiers price-weighted and
normalized by diff churn, never on raw token counts — that error is what this section
exists to correct (design §10 v2.15; the Sonnet-implementer reading and its correction).

**This section is the only place the tier table lives.** `adw-init.md` and `adw-build.md`
reference it; they must not restate it. `pr-ready.md` §4 and §5 keep their own inline pins because
it is invocable standalone and must not depend on this file being loaded — those
duplications are deliberate. If the table changes, change §4 and §5 with it.

## 9. The contract source

**This file is not in the repo that runs it.** The contract ships as one Claude Code plugin, `adw`
(marketplace `adw`, repo `adw`). A consuming repo enables it in its committed `.claude/settings.json`
(`extraKnownMarketplaces`, `enabledPlugins`) and carries its own profile (`<profile>`, below). Nothing is
fetched or copied per run.

```
adw repo (the plugin)          what a run uses
  skills/<name>/SKILL.md         /adw:init, /adw:build, /adw:dispatch, /adw:cleanup, /adw:pr-ready,
                                 /adw:code-review: each prints the plugin identity and names the file below
  commands/adw-*.md, pr-ready.md, review-core.md, code-review.md, cleanup.md   the contract text
  scripts/                       the scripts the contract runs
  agents/adw-reader.md           the read-only role (§8), `adw:adw-reader`
  hooks/                         the guard, the Stop and compaction hooks, the version check
  docs/00-design.md              rationale (design §N)
consuming repo
  .claude/settings.json          the plugin's two entries
  .claude/adw/profile/*.md       the per-repo half, authored there (`<profile>`)
  .claude/rules/adw-rules-{project,conventions}.md   its §16 and §17, which every session of the repo then also loads
  docs/adw/{specs,plans}/        that repo's own artifacts
```

**`<plugin>` is the plugin's root folder, as an absolute path.** An entry skill prints it on its first
line (`plugin-root <path>`, from `scripts/adw-contract.py`), and the SessionStart hook puts it in
every session's context, so it survives a compaction. Wherever this contract says `<plugin>/…`, use
that path. A brief that sends an agent to read a contract file or run a script writes `<plugin>` out
as the absolute path: a subagent has not seen the line.

**`CONTRACT_SHA` is the `contract <sha7>` line of `python3 <plugin>/scripts/adw-contract.py`**: the
commit the installed plugin came from. It is pinned once at `/adw:init` Phase 0 or `/adw:build` Phase 0
and printed on the run report's `note contract` line (§7). The same run also prints `adw plugin
<version>` (the `plugin-version` line). A run that starts on one contract version finishes on it:
Claude Code updates a plugin only between sessions, so the files do not change under a run.

**The version check replaces the old fetch.** The SessionStart hook `hooks/adw-version.py` compares the
installed `version` with the one on the adw repo's default branch and, when the plugin is behind or
origin does not answer, puts one line in the session's context:
`⚠ ADW plugin <installed> is behind <latest>: run /plugin marketplace update`, or
`⚠ ADW plugin <installed>: could not check for updates (no answer from origin)`. When this session's
context carries such a line, the run report, the approval surface and the PR evidence block carry it
as it is. The run may proceed. A session whose context has no such line prints nothing.

**`<profile>` is the repo's profile, and a reader reads all of it.** It is the folder `.claude/adw/profile/`: every
`*.md` file in it (`shared.md`, `build.md`, `review.md`), each keeping its `## §N` headings, plus `§16` and `§17` in
`.claude/rules/adw-rules-project.md` and `adw-rules-conventions.md` (project rule tables and convention doc routing: Claude Code loads those rules in every
session of the repo, with no `paths:`, and a command still reads them by name). A repo not yet split has one file,
`.claude/repo-profile.md`, and that file is `<profile>`. The entry skill prints the files to read as `profile <path>` lines
(`python3 "<plugin>/scripts/adw_profile.py" list`); a brief that sends an agent to the profile pastes that list. A
citation `repo-profile §N` names the section whichever file holds it. Where each section lives:

| File | Sections |
|---|---|
| `shared.md` | the header, §1 identity and layout, §2 paths, §3 branches, §4 worktree provisioning, §8 blast-radius paths, §10 environment faults, §12 running a single test, §18 disposable state |
| `build.md` | §5 gates, §6 layer map, §7 gate files, §9 CI coverage, §11 trap domains, §20 visual port loop, §21 app smoke and bug hunt, §22 card tracker, §23 visual verify, §24 registry files |
| `review.md` | §13 review layers, §14 risk scoring, §15 review emphasis, §19 review angles, §25 own review |
| `.claude/rules/adw-rules-project.md`, `adw-rules-conventions.md` | §16 project rule tables, §17 convention doc routing |

**What is still per-repo.** The profile, authored in the consuming repo and never shipped by the plugin.
Every file above cites it as `repo-profile §N` with frozen anchors §1–§18 (§19, §20, §21, §22, §23, §24 and §25 optional). A contract file that
needs a value which could differ between two repos is wrong: the value belongs in the profile. The
failing test is always the same — could this exact sentence be true in a repo with a different
stack? If not, it names a value, and the value moves.

**A contract change is one PR in one repository** and is live in every consuming repo once its
plugin updates (a PR that changes a shipped file also raises `version` in `.claude-plugin/plugin.json`). That is the whole benefit and the whole risk: there is no per-repo staging step, so a
contract PR is a production change everywhere at once. Review it as one.

## 10. Card tracker (optional, never blocks)

An intent may name a Trello card or a Linear issue. The run then keeps that card's status up to date.
**No card named → this section does nothing and prints nothing.** A tracker problem is a warning, never a
stop (Intake, below, is the one exception): no retry, no question, the run goes on.

- **Ref.** Taken from the intent text, and only when the text says which tracker: a Trello URL
  (`trello.com/c/<id>/…`) or "Trello" followed by a shortlink/id, a `linear.app` issue URL or "Linear"
  followed by a key (`ABC-123`). A bare `ABC-123` is not a ref (`UTF-8` and `SHA-256` look the same).
  `/adw:init` writes it to every header as `card: trello:<id>` or
  `card: linear:<KEY>` (§2). A bare card number (`#167`) is not a ref: print
  `⚠ card #167: not a ref — status will not be kept up to date` and write no `card:`. Extend mode
  (§1.1) writes the `card:` the intent's existing specs carry, or none if they carry none; a ref in
  the new text is then ignored, with one `⚠ card <ref>: the intent has its own card` line.
- **Connected means a real read works.** Trello: a tool whose name ends `get_card` and one ending
  `get_lists`. Linear: a tool ending `get_issue` and one ending `list_issue_statuses`. Deferred tools
  are loaded first (`ToolSearch`); not found there = absent. Then read the card once. A tool that is
  absent, a call that errors, or a card that is not found turns the tracker **off for the run**, and
  the run prints ONE line, once per command (init Phase 0.5, build Phase 0 — build may start in a new
  session): `⚠ card <ref>: <trello|linear> MCP not connected — status will not be kept up to date`
  (or `card not found` in place of `MCP not connected`).
- **Intake: the intent is the card.** When the WHOLE intent text is one ref (a Trello URL or shortlink,
  a `linear.app` issue URL, `Linear <KEY>`), `/adw:init` builds the intent from the card; a ref inside
  longer text keeps the rules above. This is the one place a tracker problem stops the run, because
  there is no intent without the read: tracker off → `⚠ card <ref>: cannot read — paste the intent as
  text`, and stop.
  1. Read title, description, labels, status, comments and attachments. Intent text = title, description,
     then the comments that decide something. Attachments and links are listed, never followed. The
     approval surface's `Intent:` line summarises it and `detail` prints it in full.
  2. Card status is `repo-profile §22` `done` (§22 absent → this test is skipped), or the Linear state
     type is `canceled` or the state is `Duplicate` (a custom name such as "Won't do" is caught by its
     type), or the Trello card is archived →
     `⚠ card <ref>: already <status> — nothing to build`, and stop. `--force-closed` overrides and the
     surface prints `⚠ card <ref>: closed (<status>), run forced`.
  3. A product question in the card is not a separate stop: the built intent goes to triage, which
     raises it as a `needs you` row at the approval gate like any other intent.
  4. `--design <path-or-url>` (repeatable, also on a free-text intent) and, for a card, its image/Figma
     attachments become a `designs:` list in the intent. Triage and the specs cite them; a port unit (§20) takes them as its visual reference.
     `designs:` is not a header field; the header gets only `card:` (§2).
- **Status names are `repo-profile §22`.** The run never guesses a column or status name. §22 absent,
  or a name it holds that the card's board or team does not have →
  `⚠ card <ref>: repo-profile §22 has no status "<name>" — status will not be kept up to date`, and
  the tracker is off for the run.
- **Up to three moves, one comment each. A sub-PR never touches the card.**

  | When | Move to | Comment |
  |---|---|---|
  | `/adw:build` Phase 0 step 9, after every refusal and halt | `repo-profile §22` `started` | `adw <slug> started: <units>` |
  | `/adw:build` Phase 5, before the run report prints, when every PR of the run is `merged` and the spending limit left no unit unbuilt (`merge: auto`, §2) | `repo-profile §22` `done` | the PR numbers with their URLs |
  | the same point, when at least one PR is `ready`, or some PR is `merged` and another is `blocked` (not every PR `merged`) | `repo-profile §22` `review` | the PR numbers with their URLs and states |

  Blocked-only, or `failed`, with nothing merged: the comment, no move. The same when the spending limit left units unbuilt and
  every PR is `merged`: the comment names the unbuilt units. A run whose final PR the owner merges by hand
  (`merge: hold`) ends on `review`: the run cannot see that merge, and `done` is the owner's move.
- **Skip the move when it would not advance the card:** the card already sits in the target, or in
  `done`, or the target is `started` or `review` and the card sits in `done`, or the target is
  `started` and the card sits in `review`. A skipped `started` move skips its
  comment too; a skipped `review` move still posts its comment, because the PR list is new, unless the card sits in `done`. Move
  first, then comment; the two calls are independent.
- **Comment text** is one or two lines in the language of the card's own title; the table's wording
  says what to cover, not what to type. A run touches nothing
  else on the card: it never edits, creates, archives or deletes.
- **A failed move or comment** is one `note card <ref> — <what failed>` line on the run report, and the
  run goes on. A tracker that was off prints the same `note` line, naming the warning it printed.
