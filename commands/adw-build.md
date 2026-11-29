---
description: "ADW do side: consume approved specs/plans → worktrees → gates → independent verification → PRs → /code-review loop → ready|blocked|failed. An unknown slug routes to /adw-init first. Usage: /adw-build <intent-slug>"
argument-hint: "[<intent-slug>]"
---

# /adw-build — from contract to PR

> **Phase 0 reads [`adw-core.md`](adw-core.md) first** — header schema (§2), chain
> conventions (§5), consent carve-out (§6), run-report and PR-body templates (§7), dispatch tier (§8 —
> binds every `Agent` call this file makes), the contract source (§9). **It also reads
> [`pr-ready.md`](pr-ready.md), [`review-core.md`](review-core.md) and the consuming repo's
> `.claude/repo-profile.md` end-to-end** — §3.4 and §3.6 delegate their
> bodies to the first two, the third holds every repo-specific path, branch, gate, trap domain and
> environment fault this file cites as `repo-profile §N`, and `.claude/commands/*.md` are prompt
> templates with **no auto-include** (`review-core.md` header), so an unread pointer leaves the
> verify/review contract loaded nowhere and the pass gets improvised. Design rationale and
> evidence: the design doc `repo-profile §2` names, §4.
>
> **This file lives in the `adw` repository and is fetched, not copied** (adw-core §9). It is
> repo-agnostic: every value that could differ between repos is in `repo-profile.md`.
>
> Orchestration runs in THIS session and cannot be
> delegated wholesale to a subagent — the Workflow tool is main-session-only (design
> §4.9), and cycle counting + worktree creation are the orchestrator's, never a
> subagent's (recorded incident: self-served EnterWorktree branched fresh off origin and
> stranded commits). Implementers, verifiers and the §3.6 review driver are subagents; the
> session runs `sonnet` (adw-core §8).

**Input:** `$ARGUMENTS` = intent-slug. Empty → list candidate intents by header
(`grep -rl '^intent: ' <specs-dir> <legacy-specs-dir> | xargs grep -h '^intent: ' | sort -u`;
`<specs-dir>` and `<legacy-specs-dir>` are `repo-profile §2`'s values, here and everywhere
below — a repo that declares no legacy root simply drops the second path) and stop.

**Unknown slug → route to `/adw-init`, do not stop.** A first-time user reaches for
`/adw-build` because it is the command that names the thing they want, and stopping with a
list of slugs they have never seen tells them nothing about the phase they skipped. Before
Phase 0, resolve the argument against **three** sources — all must come back empty:

```bash
git fetch origin --quiet                                       # REQUIRED: this runs
                                                               # BEFORE Phase 0's fetch
grep -rl "^intent: $SLUG\b" <specs-dir> <legacy-specs-dir>            # uncommitted, main tree
git grep -l "^intent: $SLUG\b" origin/<default base> -- <specs-dir> <legacy-specs-dir>   # committed
git ls-remote --heads origin "adw/$SLUG-*"                      # already building
```

The second and third are not optional. Specs stay uncommitted in the main tree until build
lands them (adw-core §1), so a `/adw-build` run from a worktree, or a resume after
build committed them to `adw/<slug>-u1`, sees an empty first grep and is NOT a new intent.
Then:

- **Any source non-empty** → the intent exists; continue to Phase 0 as today.
- **All empty, but a candidate slug is a near-match** (the argument is a prefix, suffix or
  edit-distance-1 of one) → print `did you mean <slug>?` and stop. Never init a typo.
- **All empty, no near-match** → print exactly one line —
  `no spec for \`<argument>\` — starting /adw-init first` — and invoke `/adw-init
  <argument>` with the argument verbatim as the intent. Init runs its OWN Phase 0; this
  file's Phase 0 does not run first and its `CONTRACT_SHA` is not pinned here. Where init goes next is init's Phase 5 decision, and
  a clean `approve`, or a gate init's skip test skipped, comes back through this file's Phase 0 by
  the normal route.

**Skill tier (design §4.9):** this loop and every artifact it consumes may reference
plugin skills (`superpowers:*`), tracked commands
(`.claude/commands/*.md`) and tracked skill dirs ONLY. Repo-local symlinked skills
(`.claude/skills/*` → `.agents/`) do not exist in worktrees — do not add such a
reference in a future edit of this file.

**The merge rests on durable facts (adw-core §6 corollary).** Never on what this session
remembers: the spec's `merge:` flag (adw-core §2), the evidence block's `verified` row (§3.4), the
`## Smoke result` walk line (§3.8) and the PR's labels. All four survive a compaction, a crash and
a fresh invocation, so any run building this slug may merge one of its PRs when they allow it: an
independent or final PR when §3.7's merge gate passes, a `ready` sub-PR, or a carried `blocked`
one, when its head equals its `verified` row (§3.7). A head that moved off its `verified` row
merges nowhere. A run never merges a PR of another slug. The owner who is testing a PR adds
`adw:hold`, and no run merges it. Long runs compact (the 10-unit `subscription-locks` run did, 8 times);
compaction is not schedulable from inside the loop, so the durable defences are the ones
that survive it — §3.4's evidence block in the PR body, the `fix-attempt-N`/`fix(review):`
prefixes step 7 recovers counts from, and re-deriving `$VSHA` and the base rather than
trusting a remembered value. One value is read, never re-derived: `PRIOR`'s `$VSHA` (§3.6) comes
from the evidence block's `pass` row (§3.4). Re-derived from the branch, it would equal the head,
and §3.6 would reuse a pass for a commit that pass never checked.

**After a compaction, re-read this file's Phase 3 (§3 to §3.8) before the next dispatch.** A
summary keeps what the run did and drops what the contract told it to do next. Of the PRs opened
after a compaction, 15 of 45 had no evidence block (§3.4); before one, 6 of 160. Four of the seven
runs that compacted mid-run never read this file again (2026-09-20 to 10-01).

**After a compaction, re-read before the next action**, as adw-init's hard rule says: this file's
section you are in and the ones it cites, from the contract cache, and adw-core §7. Run state is in
the PR bodies (Phase 0 step 7), never in the summary. The `adw-compact` hook names the files
(README, "Install"); without it, this rule still binds.

**Never:** `git stash` (repo-global, shared across worktrees) · draft PRs (permanently
review-ineligible) · merge into the production branch (`repo-profile §3`), or into the default
base without §3.7's merge gate · resolve a sync conflict unattended (one confined to registry
paths is not judgement work: §3.7's registry resolution settles it) · edit a
gate file to get green · let a subagent create its own worktree. Where the consuming repo installed
the `adw-guard` hook (README, "Installing it in a repo"), it denies `git stash`, a typed `gh pr
merge` and a subagent's EnterWorktree for the main session and every subagent alike; the brief floor
still carries the reason. A denied call is never re-shaped to get it through.

## Phase 0 — resolve the contract

1. `git fetch origin` — every diff-scoped step below breaks silently on stale refs.

   **Pin the contract.** The loader stub already fetched it before this file was read (adw-core
   §9), so there is nothing to check — only something to record:
   ```bash
   CONTRACT_SHA=$(git -C <cache> log -1 --format=%h)
   ```
   **Substitute the resulting value as a literal** wherever it is printed: shell variables do not
   survive between Bash tool calls. It goes on the run report's `note contract` line (adw-core §7)
   and in §3.4's evidence block, under that name, and it is the same value in both — one repository,
   one commit.

   **Record the session's own tier in the same step** — `ORCH_TIER`, read from this session's
   system prompt (`You are powered by the model named …`; adw-core §8). It is a literal on §3.4's
   evidence block `tier` line for every PR and on the run report's `note orchestrator` line when
   above sonnet. Nothing else in the run records it, and it is the largest single cost term.

   Do **not** re-fetch or re-compare it later in the run. A run starts on one contract version and
   finishes on it. The old contract-freshness check existed because each repo held its own copy and
   a copy could be stale; it ran after the skill text had loaded, could not self-correct, and
   shipped inside the file that might itself be stale. Two runs executed a superseded contract with
   it in place (design §10 v2.7, v2.12). Fetching before reading retires the whole class.

2. Labels: run the four idempotent creates from adw-core §5.
3. Locate specs: `<specs-dir>/????-??-??-<slug>/` (multi-unit) or
   `<specs-dir>/????-??-??-<slug>.md` (single-unit flat) — **and the same two shapes under
   `<legacy-specs-dir>`** for an intent born before that repo's artifact-root cutover
   (adw-core §1). One slug resolves in exactly ONE root; a slug found in both is the same
   refusal as two dated folders. Anchor the date, or
   a bare `*-<slug>` also matches `<date>-<other>-<slug>` and the refusal below fires on
   an unrelated run. **Two FOLDER matches for one slug → refuse the run** naming both
   paths: intents are append-only (adw-core §1), so a second folder means a later batch
   minted one instead of extending — picking the newest would silently drop the earlier
   units from the manifest. A folder AND a flat file for one slug is legal: that is an
   extended single-unit intent, the flat file being its first unit's spec (adw-core §1.1)
   — parse both into one manifest.
4. Parse every spec header (adw-core §2). Any missing required field, duplicate unit id,
   an `intent:` value that does not equal the slug, an `after` cycle, a `base:`
   present on some units but not all (or with differing values), a `merge:` present on some
   units but not all (or with differing values, or a value other than `auto` or `hold`), a
   `merge: auto` whose base is the production branch (`repo-profile §3`), or a `shape: port` unit
   whose depth is not D1, that shares a PR or sub-PR with another unit, or whose repo profile
   has no complete §20 (adw-core §2), or a `card:` present on some units but not all (or with
   differing values) → refuse the whole
   run, print what to fix, stop. No partial builds on a broken manifest.
5. **Base resolution:** `INTENT_BASE` = the intent's `base:` header value, default
   `repo-profile §3`'s default base; `git ls-remote --heads origin <INTENT_BASE>` must return it,
   else refuse. From here every `origin/<default base>` in this file — **and every bare mention of
   it as a branch point or PR base** — means `origin/<INTENT_BASE>`: chain open, unit branches,
   PR bases, stale-base checks, resume enumeration, final-PR target, and the
   default-base fallback of §3.4's audit anchor. §3.4's `<BASE>` is a DIFFERENT,
   per-PR-type placeholder — a sub-PR still audits against `adw/<slug>`; do not conflate
   the two names. EXCEPT the consent boundary
   (adw-core §6: PRs targeting the default base, the production branch, OR the intent's base
   branch all need the human), which always mean the literal branches: a PR into the intent's
   base or the default base may merge only when the intent's specs say `merge: auto` and §3.7's
   merge gate passes, and a PR into the production branch never. Non-default `INTENT_BASE`
   prints on the run report `note` row. Three straight runs needed a non-default base; run-5
   abandoned `/adw-build` for want of it — design v2.8.
6. Reconstruct topology: independent PRs (respecting grouped packaging) + chains ordered
   by `after`.
7. **Recover the cycle counts before anything else in this step** — they are the operative
   stop metric now (§3), and a session boundary must not reset them. For every unit being
   resumed, against **`origin/<unit-branch>`** and the unit's own `<BASE>` (sub-PR →
   `origin/adw/<slug>`, else `origin/<INTENT_BASE>`):
   ```bash
   # fix cycles: the HIGHEST N present, never the commit count
   git log --format=%s <BASE>..origin/<unit-branch> \
     | grep -oE 'fix-attempt-[0-9]+' | grep -oE '[0-9]+$' | sort -n | tail -1   # empty ⇒ 0
   # review cycles: an UPPER BOUND only — see below
   git log --oneline <BASE>..origin/<unit-branch> | grep -c 'fix(review):' || true
   ```
   (`|| true` because `grep -c` exits **1** on a legitimate count of `0`, which the harness
   reports as a failed call.)

   **Count cycles, not commits.** One cycle routinely lands several commits — §3.2 says a
   failed PR must be reviewable as `feat` + `fix-attempt-1..3` rather than one blob, and an
   implementer handed four findings writes four. On `team-active-seat-model` the commit count
   read **7 / 5 / 6** for u4 / u7 / u6 against true cycle counts of **2 / 1 / 1** — every one
   of them past the cap of 3, so resuming any of those units would have hard-stopped a unit
   that had cycles left. This is the `fix-attempt-4` incident (#829) inverted: that fix
   closed an undercount across a resume, and the naive counter it installed overcounts within
   one. `fix-attempt-N` carries its own cycle number, so take the max and the ambiguity is
   gone.

   `fix(review):` carries no number (`code-review.md` fixes the literal prefix, and a
   standalone `/code-review apply` has no ADW cycle to name), so its commit count is an
   **upper bound** — several commits sharing one cycle is allowed, and only a tripwire.
   The authoritative count is the **prior session's own evidence block**, which §3.4 wrote
   into the PR body and adw-core §7.2 keeps fetchable forever:
   ```bash
   gh pr view <N> --json body --jq '.body' \
     | sed -n 's/.*cycles .*· review \([0-9]*\)\/.*/\1/p' | head -1   # empty ⇒ no block
   ```
   **Not the PR's review submissions — there are none to count.** `/code-review` reports via
   `gh pr comment`, so `.reviews` is empty on every adw PR and a count of it reads `0` on a
   unit that has spent both cycles. §3.6's fetch is a different quantity in a different
   place: an existence *floor* dated against the code head, plus a grade of every `[Blocking]` a
   review lists under `🔧 To fix` (`/pr-ready` §5), and it runs
   later in this session's per-unit loop — at resume nothing has fetched it yet.
   No block (a PR predating §3.4's block, or a run that died before 3.5) → fall back to the
   `fix(review):` commit count as the upper bound and carry a `note` saying which was used.
   Never fail a unit on the commit count alone.

   **The `origin/` ref, never the local one** —
   `/cleanup` deletes local unit branches whose PR merged or whose upstream is `[gone]`, and
   a missing ref makes `git log` error, `grep -c` print `0`, and the counter silently reset:
   the exact failure this step exists to close. A ref that does not resolve is a **hard stop**
   (`blocked`, "cannot recover cycle counts for uNN"), never a `0`.
   Seed the orchestrator's counters and print `resumed-from N` in the PR-body evidence block
   (§3.4). A prior run shipped **`fix-attempt-4`** against a cap of 3 because the counter
   restarted across a 3-day, two-sync resume (retro 2026-08-01, #829). The prefixes are the
   durable record: `fix-attempt-N` is mandated by §3.2, `fix(review):` by §3.6 below.
   The last pass's sha is durable too: the evidence block's `pass` row (§3.4). A resumed or
   compacted run that dispatches §3.6 reads `PRIOR` from that row. A body with no `pass` row hands
   the driver no `PRIOR`, so its re-pass runs in full.

   Resume (adw-core §5): enumerate every adw PR for the slug — merged, open AND
   closed-unmerged, across BOTH bases (`adw/<slug>` and `<INTENT_BASE>`; independent units
   target `<INTENT_BASE>` and are invisible to a chain-only listing); map head branch + title
   (`+`-separated unit field) → unit ids. Merged units are skipped. **A still-OPEN adw
   PR for a unit of this intent (blocked/failed/ready from a prior session) goes through §3.7
   like any other**, read from its labels and its evidence block (The merge rests on durable
   facts, above): do not duplicate it. A `ready` one with a `verified` row equal to its head, or a
   `blocked` one §3.7 can carry, merges by §3.7. Any other — no `verified` row equal to its head,
   `failed`, a `blocked` one §3.7 cannot carry — halts its chain at that unit, and the run-report
   line says `blocked #N — pre-existing PR from a prior run; merge or close it, then re-run`. An open
   PR whose `visual` evidence row reads `sign-off pending` waits for the owner's design sign-off: the
   run builds no unit for it, §3.7's gate holds it (condition 10), and Phase 5 builds the pack again
   and asks (§3.2a). A CLOSED-unmerged adw PR is
   owner-decided: do not rebuild — its chain halts `blocked` at that unit (run report: `closed
   by owner — reopen or re-cut, then re-run`) unless the unit's spec changed after the
   close. A pre-existing unit branch with no PR and NO registered worktree is stale
   state: delete it (local AND any `origin/` leftover — a pushed branch whose
   `pr create` failed collides non-fast-forward on rebuild otherwise) and rebuild. A
   REGISTERED worktree for the unit (`git worktree list`) may be a concurrent session
   mid-build (two agents in one working tree lose changes): never delete it — refuse the run naming the
   worktree; same-intent concurrency is unsupported.
8. Gate-coverage note per unit (design §2.2 rollout rule): persistence unit with no
   integration test in `verify`, or UI unit with no e2e/unit-test coverage (`repo-profile §6`
   maps the layer to its gates) → the
   unit still builds — the human already saw the coverage concern at the init approval gate,
   which is the targeting decision point — but its PR body and run-report line carry
   `· ⚠ no trustworthy gate sees this unit's correctness`.
9. **Card (adw-core §10), last, after every refusal and halt above has passed.** When the headers carry
   `card:`, run §10's connection read, print its `⚠` line if it fails, and move the card to
   `repo-profile §22` `started` with its comment. A card already in `started`, `review` or `done` is not moved
   and gets no comment.

## Phase 1 — scheduling

- **Timing series (adw-core §7.1):** reached via `approve`, or via a gate
  adw-init Phase 2 skipped (both enter through adw-init Phase 5 step 3), continue init's T-series — do NOT restart it. Invoked fresh, stamp T0 here and report `your gate 0m`.
  Any mid-run halt for an owner answer stamps its own T1/T2 pair into the gate total.
- **Halt only where §6 binds, and batch what you halt for.** The run stops for exactly two
  things: a merge outside adw-core §6's consent carve-out, and an escalation the owner alone
  can settle (§3.6 → `blocked`). **In a chain neither one stops the run before the final PR:**
  a sub-PR merge is inside the carve-out and is never asked about, and a `blocked` sub-PR is
  merged as a carried block and answered on the final PR (adw-core §6, §3.7). §3.2a's design
  sign-off is not a halt either: where `repo-profile §23` asks for it, the owner answers it once, on
  the run report, after the last unit is built. **A progress
  report is not a halt** — print it and keep
  building; the owner reads the run report at the end. When two or more units are ready to ask something,
  ask once with every question numbered (adw-core's approval-surface shape): on
  `team-active-seat-model` one halt cost **90 minutes** and was answered `proceed with
  defaults`, which is a question that should have been carried on the run report rather than blocking a
  chain overnight.
- **Stamp `owner-wait` from T1/T2 pairs; never infer it from a gap in the transcript.** The
  same run shows why. Idle blocks with no orchestrator and no subagent activity totalled
  ~5.2h, and they are **indistinguishable post-hoc**: 1.7h were genuinely the owner, and
  3.45h were the machine — a backgrounded `git fetch` that foreground-timed-out at 15.7 min
  and only returned 2h later, plus the ~15-min turns a sleeping host produces. The single
  longest block (1h51m) looks exactly like an owner gate — it even opens with a status table
  posted while units were unbuilt — and ended with a `<task-notification>`, no human within
  two minutes either side. Charging that to the human libels the owner and hides a machine
  fault; charging the owner's real 90 minutes to the machine hides a schedulable halt. Only
  the stamps separate them, which is the whole reason adw-core §7.1 defines them.
- **Independent PRs build in parallel** — one worktree each; never two agents in one
  working tree — except port units, which build one at a time with each other (adw-core §3).
- **Chains build by DAG level, not in a line.** `after:` (adw-core §2) is a graph the init
  phase already validated acyclic — schedule against it. Units whose `after:` sets are all
  satisfied are **siblings** and build concurrently, one worktree and one unit branch each,
  all cut from `origin/adw/<slug>`. Three exclusions, checked before a level starts:
  - **Migration siblings serialize**, where the repo has migrations at all. Two units that both
    author one share whatever ordering key the migration runner reads — a shared high-water mark
    that must not be raced. Build the lower unit id
    first; the other joins the next level. `team-active-seat-model`'s u4 says this in its own
    spec — its `after: [u1]` is a *migration* dependency, nothing in it reads u1's column.
  - **Port siblings serialize** (adw-core §3), a TRIAL default: each render loop is a run of full
    builds. Build the lower unit id first; the other joins the next level.
  - **File-overlap siblings serialize.** `after:` declares a *logical* dependency; it does
    not promise disjoint files. Plans here are dense with `path:line` references, so
    intersect them:
    ```bash
    # roots and extensions are repo-profile §2's source roots and code extensions;
    # <globs> are repo-profile §24's Paths, each one quoted (no §24 → drop the outer comm)
    paths() { grep -ohE '(src|api|packages|scripts)/[A-Za-z0-9_./-]+\.(ts|tsx|sql|css|json)' "$1" | sort -u; }
    comm -23 <(comm -12 <(paths <plan-A>) <(paths <plan-B>)) <(git ls-files -- <globs> | sort -u)   # any output → serialize
    ```
    The outer `comm` drops registry paths: a registry overlap never serializes (adw-core §4.1),
    and the second sub-PR to merge settles it (§3.7's registry sync).
    **Rooted at a source directory and excluding `.md` on purpose** — the loose form
    (bare basenames, any extension) matches `CLAUDE.md`, the umbrella docs and every
    barrel file in the repo, and made all three of `team-active-seat-model`'s L1 siblings
    collide. That version of the rule is a no-op wearing a check's clothes. The rooted form
    on those same plans returns nothing for u2↔u3 and u3↔u4, and for u2↔u4 returns
    `billing.ts`, `PricingContent.tsx`, `TermosAssinatura.tsx` — which is right: u4's plan
    says in prose that the roster wording in `TermosAssinatura.tsx` is u2's, under a
    *Handoff* heading. The grep found a declared handoff on its own. Still coarse, and a
    false hit costs only the serial order the pipeline had anyway, so never tune it toward
    judgment.

  **Cap the level at 2 concurrent units** and serialize the gate stage inside a level
  (implement in parallel, gate one unit at a time) — `repo-profile §10` §Parallel-gate isolation
  states what this repo's worktrees do and do not share. Raise the cap only after a run reports no
  cross-unit gate flake.

  **The orchestrator is the lock.** Where `repo-profile §10` says a gate shares state between
  worktrees (and only there; the last sentence of this paragraph says what holds otherwise), at most one gate-running agent is in flight at a time **across the whole run** —
  independent units and chain siblings alike — and this session orders them by dispatch. Every
  implementer brief written while another unit of the run is in flight says `implement, commit,
  then return before you run any gate`, and there the unit's `verify` counts as a gate too (it
  builds): an implementer without the slot only reads and writes code. The orchestrator then resumes
  one implementer at a time (SendMessage: `run the gates now`), and it does not dispatch a 3.4
  verifier or a 3.6 driver while another unit's implementer, verifier or driver is still running
  gates. A §3.8 smoke relay counts as a gate-running agent here:
  its runner builds the app. So does a §3.8 smoke fix agent: it runs the gates. Where §10 says the gates isolate themselves per
  worktree, nothing is serialised.

  **Who gets the slot next.** First a unit that another unit's `after:` names and that has not
  merged (a producer: its merge starts the next level), then the agents in the order they became
  ready to run gates. An agent holds the slot from its dispatch or resume to its return; its next
  gate run (a fix cycle) queues again, last. **Shared build state** — a build tool's cache lock, a
  derived-data directory, a simulator, whatever `repo-profile §10` names — is safe because one
  slot means one build: the run adds nothing else. A §10 remedy that resets such a resource
  (stopping a build daemon, deleting a derived-data directory) runs only while no agent holds the
  slot, never under another agent's gate. Phase 5's cleanup removes what this run's worktrees left.

  **Never a lock file, a lock script, `flock` or a wait-for-lock
  loop**, in this session or in any brief. The rule above named no mechanism, so each run wrote
  its own: 581 lock commands across 9 sessions, four permission denials and 12 hours of owner time
  on one PR, and a three-hour stall on another when a verifier died holding the lock. The ban does
  not reach the lock `repo-profile §21`'s Lock row names: the repo's runner owns it, and a run waits
  on it only where §3.7's merge gate and §3.8 say.

  **A sibling that merges first leaves its twin behind, and that is fine — do not rebase
  it.** Both branched from the same `origin/adw/<slug>`; when the first merges, the second is
  simply behind its base, which is the ordinary sub-PR shape. §3.7's merge assertion still
  holds (`baseRefName` unchanged, `headRefOid == $VSHA`) and Phase 4 replays the three-way
  merge for every file both parents touched at chain close. Rebasing mid-level would break
  §3.7's `--match-head-commit` and re-open the verified head for no gain. The one thing that
  must NOT happen is the second sibling silently inheriting the first's work: its verify base
  is derived (`git merge-base adw/<slug> <unit-branch>`, adw-core §5), which stays correct
  because it is derived at use, not stored. One exception, at the second sibling's merge: when the
  two overlap in registry paths only (adw-core §4.1), §3.7's registry sync merges `adw/<slug>` into
  the second sibling first. That is a merge, not a rebase, and a new pass re-earns its `verified`
  row.

  Measured across two intents, a level schedule beats the serial one by roughly a quarter of
  wall-clock (14.29h → 10.87h on `team-active-seat-model`), and both figures are lower
  bounds. Nothing in the pipeline was choosing this: 12 of 14 implementer dispatches over
  four intents never overlapped another implementer at all (design §10 v2.15).
- **Chain open:** `git branch adw/<slug> origin/<INTENT_BASE> && git push -u origin adw/<slug>`.
  From here on `origin/adw/<slug>` is the ONLY source of truth for the chain — sub-PR
  merges advance origin alone, the local ref goes stale immediately, and every chain
  read below keys on the origin ref. A pre-existing branch (resumed chain) is NOT
  required to contain current `origin/<INTENT_BASE>` — divergence is normal, the sync happens
  once at chain close (Phase 4). On resume, report the lag
  (`git rev-list --count origin/adw/<slug>..origin/<INTENT_BASE>`) in the run report `note` row and
  continue.
- **Parallel-gate caution: `repo-profile §10` §Parallel-gate isolation owns this.** It states
  which gates isolate themselves per worktree, which share state, and which env flag defeats the
  isolation (never set inside a run). Read it before scheduling two units on one level. A shared
  stateful gate is what produces reds that look unit-caused and that §3.3's connection-refused
  classifier will not intercept. If stateless gates still flake each other, serialize the whole
  gate stage: implement in parallel, gate one PR at a time.

## Phase 2 — worktree provisioning (orchestrator, before any gate)

Run as **one Bash invocation** — cwd resets between calls in this harness, and a
half-provisioned worktree symlinks into (or runs gates against) the MAIN repo:

```bash
MAIN="$(git rev-parse --show-toplevel)"
WT="$MAIN/.claude/worktrees/adw-<slug>-uNN"
git branch adw/<slug>-uNN origin/adw/<slug>   # chain — origin ref, the local one is stale after any sub-PR merge; independent units: git branch adw/<slug>-uNN origin/<INTENT_BASE> (same naming)
git worktree add "$WT" adw/<slug>-uNN
# Per-repo dependency + env provisioning. `.claude/repo-profile.md` §4 owns the exact
# commands and the traps. Never improvise this step: a hand-rolled symlink is the
# documented way to corrupt the MAIN checkout.
```

Conditional provisioning — these are setup, not fix cycles:
- every diff-triggered block `repo-profile §4` declares, per `review-core.md` §1.2, which owns
  them for every worktree this contract stands up. One copy; do not restate;
- stale-base check at unit start: independent units
  `git merge-base --is-ancestor origin/<INTENT_BASE> HEAD`; sub-PR units
  `git merge-base --is-ancestor origin/adw/<slug> HEAD` (origin ref; load-bearing on
  resume with a leftover unit branch — the branched-far-behind incident class).

## Phase 3 — the per-PR loop

```
implement ⟲ gates → verify → open PR → /code-review ⟲ → re-verify → ready | blocked | failed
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
R="$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")"; S="$R/.claude/adw/cache/scripts/adw-state.py"; test -f "$S" || S="$R/scripts/adw-state.py"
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
   verdict stands as `/pr-ready` §3 returns it: `ready` when its report-only closure check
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
   *supposed* to sit still — `verify` commits nothing, and `/code-review` with an empty
   `toFix` applies, commits and pushes nothing (it posts its clean review comment, which
   moves none of the three) — so an unscoped condition 5 fires on the
   **clean happy path** (gates→verify unchanged, then review→re-verify unchanged) and
   ships the ideal run as `failed`. Nothing else in the six is this easy to invert.
6. **Boundary cap: 16 boundary crossings for one PR** → `blocked` (not `failed` — the work
   is gate-green, just unconverged), `default: re-run /adw-build <slug>`. This is the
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
- **It never runs `/code-review` or `/pr-ready` in its own window.** 3.6 dispatches a driver.
  The stretch from the 3.4 dispatch to the verdict was 31–62% of orchestrator cost on the
  four runs with a per-turn attribution, and the three review contracts it loads (~100k
  bytes) then rode along on every later turn.

**Every `Agent` call this loop makes declares `model:` — adw-core §8 owns the table.** Do
not restate it here and do not reason about the tier per dispatch: look it up. The rule
exists because an omitted `model:` is invisible everywhere except the bill (37 unpinned
dispatches were 91% of the `team-active-seat-model` run's subagent cost), and because two
narrower pin rules had already been written and neither generalised.

### 3.1 Implement

One implementer subagent per PR, working in the provisioned worktree, **pinned by the
unit's `depth:` per adw-core §8** — `model: opus` at D3, `model: sonnet` at D0–D2. Its brief
carries the same wait line as 3.6's driver brief ("wait for every agent you dispatch by
`review-core.md` §10, never by polling") and the **absolute path** of `review-core.md` in the main
checkout's `.claude/adw/cache/commands/`, since the implementer works from its worktree. It ends,
like every brief this file dispatches, with `review-core.md` §11's brief floor, pasted (adw-core §8). A
grouped sub-PR takes the tier of its deepest unit. D3 → follow the plan file; D2 → follow
the spec's `## Implementation` section (adw-core §3); D0/D1 → implement from the spec. A unit whose
spec has a `## Visual scope` table also gets §3.2a's loop, its table and `repo-profile §23` in the
brief.
Units sharing a sub-PR: **one commit each, dependency order**. Keep the SAME implementer across fix cycles via SendMessage — the ORCHESTRATOR
counts cycles (caps enforced by prose drift; counted caps do not). A fix cycle re-uses that
implementer at the tier it was dispatched on; never re-dispatch a cycle at a higher tier to
"try harder" — a second consecutive genuine regression is §3's stop condition, not a tier
signal.

**Registry files (`repo-profile §24`).** Where the profile has §24, the brief carries its Paths and
its Regenerate command, and this rule, which wins over any spec or plan step that says otherwise:
never write by hand a count that Regenerate writes. After the last edit and before each gate run,
run Regenerate in the worktree, and commit what it changed with the work it follows (in a fix cycle,
in that cycle's commit). Regenerate only reads and writes files, so it is not a gate and needs no
slot (Phase 1). This is what lets two units that share a registry file build in parallel: neither
one holds a hand-picked number that the other's merge would have to argue with.

The unit's spec/plan live UNCOMMITTED in the MAIN repo tree (`/adw-init` writes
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
`depth escalation — diff touched <path>; re-run /adw-init at plan`. "Looks trivial" is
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
/adw-init to extend this intent with a fix-up unit for those screens`, an owner decision, not a fix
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
(its brief is the orchestrator's on the v1 pass and the §3.6 driver's on v2) and `/adw-init`'s port
author — pastes these commands and §20's Gate mode row, and needs no other file for it.

### 3.2 Gates (cheapest first, run in the worktree by the implementer)

The gate list and its ordering live in `repo-profile §5`; which gates a given diff obligates lives
in `§6`; the single-test invocation traps in `§12`; the environment-fault list in `§10`; worktree
provisioning in `§4`. Read them before the first gate — they are the contract. `<BASE>` is
`adw/<slug>` for a sub-PR, otherwise the chain's origin base.

**The implementer runs them** — the list, the order, the obligation rule, the `[slow]` rule below and, when `repo-profile §5` names a gate script, review-core §4's gate-script rule go in its brief —
and returns the exit-code vector with the tail of each red. The orchestrator classifies (3.3),
counts, and feeds back; it does not re-run a gate to check the report. Independence is 3.4's
job, and it is the point of 3.4: a re-run in this window is neither independent nor cheap
(§3 discipline). The mutation check below is the implementer's too; 3.4's verifier repeats it.

**A gate `repo-profile §5` marks `[slow]` belongs to 3.4's verifier, not to the implementer.** The
implementer runs every other gate the diff obligates. It returns each marked gate as
`<gate> skipped: slow` in its vector, and that slot counts as `not-run` for §3's conditions. The
unit's `verify` is what the implementer iterates on meanwhile (adw-core §2). 3.4's verifier runs
the marked gate (`/pr-ready` §4.3). **One exception:** in a fix cycle that a marked gate's genuine
red started, the implementer runs that gate after its fix, to confirm the fix. A red that starts no
fix cycle starts no such run: a port unit's render red (§3.1), `/pr-ready` §4.2's clean-checkout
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
  `git stash` is not the fix: it is already banned above ("**Never:** `git stash`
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
§3.4 verifier, which the §3.6 driver briefs) runs §23's commands and relays the numbers. A row passes on its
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
- **The pack is built after the last unit**: every unit of the run has reached a §3.7 state, and a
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
K="$R/.claude/adw/visual/<slug>"; S="$R/.claude/adw/cache/scripts/adw-visual-pack.py"; test -f "$S" || S="$(git rev-parse --show-toplevel)/scripts/adw-visual-pack.py"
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
counts, and its `Next:` asks for the one answer. Stamp `T1` just before the report and `T2` on the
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
  (`/pr-ready` §4 and §5 at the new head, with the next `PASS` id, and no review cycle), which writes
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
`sign-off pending`, each PR's `## Visual result` and the pack on disk. A new `/adw-build <slug>`
finds the covered PRs open (Phase 0 step 7), builds the pack again from their bodies, and its run
report asks again.

**With `Sign-off` `none`**, nothing waits and no pack is built. Each `unscored` or `no image` row is
reported: the PR line carries `· ⚠ visual: <u> unscored, <i> no image`.

**A `fail` row with no `ok` is not converged.** With `Sign-off` `none`, a `fail` row after Max
rounds makes the unit `blocked`: `visual not converged — <each fail row, with its RMSE and limit>;
default: look at the images in ## Visual result, then accept those limits, or re-run /adw-init to
extend this intent with a fix-up unit`. As for a port unit (§3.1), the unit still goes on through
3.4, 3.5 and 3.6. That red is never fed back as a fix cycle and never classified by §3.3, and the
unit lands `blocked` with this reason whatever the verifier and the driver return. With `end of
run`, the row waits for the sign-off instead (above).

The table goes into the PR body (§3.5) and into the `visual` evidence row (§3.4), and §3.4's
verifier grades every row again at the verified head.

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
into every later brief that runs gates (implementer, 3.4 verifier, 3.6 driver), so no agent proves
it again. A verifier's `baseline red` row (`/pr-ready` §4.3) is the same proof: the verifier ran
the gate at `<BASE>` and every id matched. Paste its line the same way, so the next pass of the
unit does not run that gate at `<BASE>` again. After a sub-PR merges, `<BASE>` is the new integration tip: run the relay again for
any gate on the list before pasting, and drop the line for a gate that is green there. The same condition used to end three ways — `ready` on one PR, `blocked` on four, and the
`failed` this section prescribed on none — and eight sessions re-proved one red (2026-09-20 to
10-01).

These wear a test-failure disguise — connection-refused output reads like a red test.
The classifier is the orchestrator's job, not the implementer's.

### 3.4 Verify — re-execution, never a second opinion

**Runs `/pr-ready` §4 — the independence pass.** That file owns the mechanism: resolution
of the verified head **`$VSHA`** (`git fetch origin` → `git rev-parse
origin/<unit-branch>`; the reviewer pushes to origin and the local unit branch never
advances — `$VSHA` is the symbol 3.6 and 3.7 both key on), the gate-file tripwire and its
`clean-checkout evidence` fallback — on a hit that is the **A/B pair**, the PR's own gate
files and base's restored, never one run — the detached fresh checkout and its gate-file
restore, the sonnet-pinned relay verifier, the per-gate evidence table, and the rule
that a report missing an obligated gate's row is a red, never a green. Do not restate any
of it here — one copy, and this file is the caller.

A tripwire hit still routes to `blocked` (3.7) whichever way A and B land; what the pair
changes is the PR body, which must say **which** run disagreed, or that both were green
and the PR therefore needs a signature rather than a fix.

**The verifier runs every gate the diff obligates, including the ones `repo-profile §5` marks
`[slow]`** (`/pr-ready` §4.3). This pass is where those gates run (§3.2). A report missing an
obligated gate's row is the verifier's red. The implementer's `skipped: slow` slot (§3.2) is not
one.

adw-build supplies the parameters `/pr-ready` §1 declares, and adds what only the
pipeline knows:

- **`BASE`** — independent → `origin/<INTENT_BASE>` head · sub-PR →
  `git merge-base origin/adw/<slug> <unit-branch>` · final PR → `origin/<INTENT_BASE>` head
  with the full-branch diff (`git diff origin/<INTENT_BASE>...origin/adw/<slug>`). This is the
  per-PR-type placeholder Phase 0 step 5 warns not to conflate with `INTENT_BASE`; it is
  why `/pr-ready` takes `BASE` as an override rather than always deriving it from
  `baseRefName`.
- **`PASS`** — `v1`, `v2` for the post-review re-pass, `v3+` for a void re-pass (3.6).
- **`REF`** — `<slug>-uNN` (grouped: `<slug>-uNN+uMM`); for a chain's final PR (Phase 4),
  `<slug>-close`. This pass runs BEFORE 3.5 opens the
  PR, so `/pr-ready` §1's default `<N>` does not exist yet; §4.3 names the worktree and §8
  sweeps it, both off `$REF`. Pass the same value to every `PASS` of the same unit. Phase 5's
  cleanup finds a verify worktree, and its DerivedData, only by these two shapes.
- **The mutation check.** The verifier's report must ALSO carry §3.2's red-then-restored
  pair, plus the per-file iteration where §3.2 makes it mandatory, and for a port unit the mode
  the check ran in (`fast` or `gate`; `gate` means the per-file sweep was skipped). It stays here rather
  than in `/pr-ready` because it is keyed on the unit's declared `verify` command — a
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

  A re-pass that `/pr-ready` §4.0 reused writes `reverify reused <PASS id>` in place of
  `reverify <N>m` in `phases`, and keeps the reused pass's `gates` and `mutation` rows.

  A PR that §3.8 applies to gets one more row after each walk, written by one more `gh pr edit`
  and replaced by the next walk's: `smoke      walk <k> · <d> defects (<b> blocking) · <g> gaps ·
  valid <v> · refuted <r> · fixed <f> (<u> unconfirmed) · cases <passed>/<total> · audit <exit> · <m>m`, or
  `smoke      not runnable: <reason> · fixed <f>`, or `smoke      not run — <reason> · fixed <f>`. The counts
  are the last walk's, except `fixed`, which counts every row a smoke fix cycle fixed (`<u>` of them
  with a `fixed:` line still ending `, unconfirmed`, §3.8), and `<m>`,
  the minutes of every walk. No other PR carries the row.

  One row from the first body on: `pass       <PASS id> <40-char sha>`, the last pass that ran its
  gates and the `$VSHA` it checked. 3.5 writes it with the body, from the `$VSHA` that `/pr-ready`
  §4.1 resolved for 3.4's pass. Each later pass that runs replaces it by one `gh pr edit`: a 3.4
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
  intent; a build not reached through adw-init Phase 5 step 3 (`approve`, or a gate adw-init Phase 2 skipped) writes `asks n/a — fresh /adw-build`, and one whose handoff is no longer in context writes `asks n/a — handoff not in context`. Never rebuild the line.
  `open-findings` is `/pr-ready` §5's result: `none — read <n> comments`, or one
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
- **Verdict routing.** `/pr-ready`'s `blocked` maps to adw `blocked` (3.7). A red gate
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
  `/code-review` handle the moved base at its end (design §4.8). Abort to `blocked` only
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
  on the body it reads back: `S="$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")/.claude/adw/cache/scripts/adw-state.py"; test -f "$S" || S="$(git rev-parse --show-toplevel)/scripts/adw-state.py"; python3 "$S" evidence --pr <N> --row <name> --value "<the row's
  text after its name>"`, in one Bash call, must print `evidence <name> written`. This holds for
  every row edit this file names below as "one more `gh pr edit`" (the `smoke`, `visual`,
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

**Dispatch ONE `model: sonnet` review driver per PR** (adw-core §8's Drive row). Its brief
carries "wait for every agent you dispatch by `review-core.md` §10, never by polling, and end every
brief you write with `review-core.md` §11's lines" (for a port
unit also §3.1's wait block and `repo-profile §20`'s Gate mode row, which the driver pastes into the
verifier's brief for its gate-mode `verify`; for a unit with a `## Visual scope` table also
`repo-profile §23`, that table, the unit's last result table and §3.4's `fail`-row exception, which
the driver pastes into the verifier's brief for its visual rows, and the pack's image step on a PR
the pack covers, §3.4), and:
run `/pr-ready <N> apply` with `BASE`, `PASS=v2` (the next `PASS` id when 3.4 already used `v2`) and `REF` set to 3.4's values, carrying the
unit's `verify` command and 3.2's mutation obligation for the §4 re-pass inside it, and `PRIOR`
(`/pr-ready` §1) set to this unit's last pass. Its `PASS` id and its 40-character `$VSHA` come
from the evidence block's `pass` row (§3.4), never from the branch and never from memory:

```bash
gh pr view <N> --json body --jq .body | grep -m1 -oE '^[[:space:]]*pass[[:space:]]+v[0-9]+[[:space:]]+[0-9a-f]{40}' || echo "no pass row"
```

`no pass row` → hand the driver no `PRIOR`; its re-pass runs in full. Its rows are copied from the
PR body: the per-gate table (on a `/pr-ready` §4.2 tripwire hit, both A/B tables under their
`clean-checkout evidence — NOT verifier-green` header), the mutation row, a port unit's
render-grade row, and a unit's visual table (§3.4). Return
**Layer 2 only, plus the open-findings lines below** (`/pr-ready` §7 — suppress Layer 1 in the
brief): the `ready|blocked` machine
line with `verified <sha7>`, the review cycle count and tier, the per-gate table and mutation
row (and a unit's visual table, with its `image` lines) from the re-pass (or the reused ones, with `/pr-ready` §7's `pass: reused <PASS id> at <sha7>`
line), the §5 review-evidence count, the `/pr-ready` §5 open-findings lines
(`closed:` / `open:`, or `open-findings: none` / `fetch failed` / `NOT RUN`), the §8 cleanup line,
and on `blocked` the question with its default. The brief also asks the driver one question before
`/pr-ready`: **does the PR body's `## Screens` list every screen that a changed file under
`repo-profile §3`'s `UI paths` renders?** A screen it misses is a finding like any other: the driver
adds its line to `## Screens`, its devices as §21 Devices tokens (§3.5), and, when a case can reach it, a step that reaches it to that case
(`gh pr edit <N> --body-file`), and
returns `screens: +<n> <SCREEN ids>`, `screens: complete`, or `screens: no UI paths row`. **A `ready` return without the open-findings lines
has not returned:** the PR is `blocked` with `default: run /pr-ready <N>` — not `/adw-build <slug>`,
which halts at Phase 0 on the still-open PR. A `blocked` decided before `/pr-ready` §5 (a red gate,
an escalation, a count of `0`) carries no lines and needs none. **`ready` needs `open-findings:
none`, or `closed:` lines only:** any `open:`, `fetch failed` or `NOT RUN` beside a `ready` line is
`blocked`. The orchestrator copies the `closed:` lines into the evidence block's `open-findings`
field, so a human can audit each guard. **Plus the boundary log**, one row per boundary the driver crossed
(each review cycle's end, the §4 re-pass's end): `date +%s` at the crossing,
`git rev-parse origin/<unit-branch>` after it, the gate exit-code vector, and `gh pr view
--json state`. The orchestrator evaluates §3's conditions 5 and 6 over those rows **on return**
— the boundaries are recorded inside the driver and judged outside it, never lost — and fills
the evidence block's `review` / `reverify` durations from the stamps. Inside the driver the
live bounds are `/pr-ready` §3's 2-cycle cap and `review-core.md` §7's stops; a driver that
returns without the log has not returned, and the PR is `blocked` with
`default: re-run /adw-build <slug>`. The driver runs `/pr-ready` §2, §3, §4, §5, §6, §7 and §8
in the main checkout; `/code-review`, its lanes, §4's relay verifier and §5's grader all nest under the
driver's window — a subagent can invoke skills and dispatch agents (`Skill` and `Agent` calls
from inside subagents are routine in the measured transcripts, `docs/adw/run-log.md`
2026-09-13), and every one of those dispatches is pinned by adw-core §8 as it would be here.
`review-core.md` §2's `TaskCreate` ledger has **never** been used from a subagent in those
transcripts — the brief tells the driver to keep the phase ledger as a printed checklist
instead, and a driver that cannot invoke a skill at all returns that as its first line so the
orchestrator falls back to running §3.6 inline for that PR, with `note review #NNN — driver
could not run /pr-ready` on the run report. The first run under this contract is the
end-to-end proof; until then the nesting is measured, not proven.

`/pr-ready` owns the mechanism (and, through it, `repo-profile §7`'s gate-file list and `§9`'s
CI coverage): tier scoring from the code-only diff, the 2-cycle cap, the `since:<sha>` delta
scope that makes cycle 2 grade only the fix (and therefore able to converge at all), the
unconverged → not-`ready` rule, the fetched review-evidence gate (with the `submittedAt` /
UTC-normalisation facts it depends on) and its open-findings grade, the `$VSHA` void rule, and the
post-review re-pass.
One copy; do not restate, and do not run any of it here.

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

**`/code-review <N> <tier> apply` IS the review. Dispatching your own review subagents is
not a substitute for it, and not a supplement to it.** `/code-review` carries the §3.1
adjudication bar, the `.agent/review-calibration.md` loop, the §7 safety stops and the
`fix(review):` commit discipline the cycle counter is recovered from; a hand-authored fan-out
of review agents returns findings and none of that, while every downstream surface still
reads "reviewed". On one run `/code-review` ran on 3 of 7 PRs and the other four took 25
review-fix commits that never passed the adjudication bar, with nothing on any surface
saying so (design §10 v2.12.2) — which is why adw-core §7's `note review #NNN` line exists:
if a PR's review did not run `/code-review`, say so on the report. Prefer fixing the tier or
the scope over hand-rolling a replacement — and if a
diff genuinely needs a lens `/code-review` lacks, that belongs in `code-review.md`, where the
next run inherits it.

adw-build always passes `apply` — the recorded push-consent carve-out, and NEVER merge
consent — and adds:

- **Cycle cap only.** Review cycle 2 is bounded by `/pr-ready` §3's cap and by §3's five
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
  driver, as `/pr-ready` §4 and §5 with `PASS=v2` (the next id on a re-run), which is why the brief carries the unit's `verify`
  and the mutation obligation. `/code-review apply` verifies in its own worktree — not the
  clean checkout with gate files restored — so without this re-pass a reviewer edit to
  `package.json` would be the one unchecked path into `ready`. **A head equal to `PRIOR`'s
  `$VSHA` reuses that pass** (`/pr-ready` §4.0): no commit landed after it, so the tree is the
  one that pass checked, and §5 still runs. A head that moved by any commit gets a full pass. **The orchestrator asserts the
  returned `verified <sha7>` against `git rev-parse origin/<unit-branch>` before printing
  anything** — one `rev-parse`, the single check this session does run itself, and the
  `$VSHA` 3.7 keys on is the returned value, never a fresh derivation.
- **A void the session cannot re-earn** — the review cap is spent, the boundary cap (§3
  condition 6) fired, or the run is ending — lands `blocked`, never `failed`. (Conditions
  1–5 route to `failed` per §3; this bullet covers only the gate-green-but-unconverged
  shapes, where `failed` would libel a correct PR.) The line:
  `blocked  #NNN  <unit> — amended post-review (head ≠ reviewed <sha>); default: re-run
  /adw-build <slug> · ⏱ <N>m`. `failed` would libel a gate-green PR, and `blocked` is
  terminal, so Phase 3's not-terminal abort stops applying to it. (Run-2: an amendment
  pushed after review+verify closed the session as "reviewed clean · ready"; the PR then
  collected two more review rounds.) Commits landing after the session ends move the head
  off its `verified` row, so no run merges that PR (§3.7).
- **The `blocked` default line names adw**, not `/pr-ready`:
  `default: run /code-review <N> <tier> apply, then re-run /adw-build <slug>`. **One exception:**
  when `/pr-ready`'s reason is one of §5's open-findings reasons (`open:`, `fetch failed`,
  `NOT RUN`), keep its own default (`fix <finding> on <headRefName>, then re-run /pr-ready <N>`, or
  `re-run /pr-ready <N>`). `/adw-build <slug>` halts at Phase 0 on the still-open PR, so it cannot
  re-grade the finding.

### 3.7 Terminal states

| State | Action |
|---|---|
| **ready** | write the `verified` row (§3.4) from `$VSHA`. Independent/final PR: after §3.8 and its screenshot relay, the merge gate below; it merges on `pass`, else the PR stays open and the human reviews, previews, merges. A PR that waits for §3.2a's sign-off holds `10` until the owner's `ok`. Sub-PR: merge it now, without asking (adw-core §6) — the merge procedure below, with the `verified` row as the head |
| **blocked** | label `adw:blocked`, PR body, and the `verified` row (§3.4) when the driver returned `verified <sha7>`. Independent/final PR: leave open. Sub-PR → **carried**: merge it by the procedure below and build the next unit on its recommended default; the final PR answers for it (Phase 4). Sub-PR that cannot be carried (below) → chain halts; the halting PR's body lists every unbuilt unit of its chain |
| **failed** | label `adw:failed`, PR body with the last red gate output, non-draft. Sub-PR → chain halts, same bookkeeping |

**A `blocked` or `failed` PR wears its label, checked.** One call adds and reads it back:
`S="$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")/.claude/adw/cache/scripts/adw-state.py"; test -f "$S" || S="$(git rev-parse --show-toplevel)/scripts/adw-state.py"; python3 "$S" label --pr <n> --label adw:<blocked|failed>`, in one Bash call (shell variables do not outlive a call), must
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
1. The merge, by the merge gate script (`scripts/adw-merge-gate.py` in the contract cache), alone in
   its own Bash call, with the sha written out as a literal: the evidence block's `verified` row
   (§3.4), which a run wrote from `$VSHA`.
   ```bash
   R="$(git rev-parse --show-toplevel)"; C="$R/.claude/adw/cache/scripts/adw-merge-gate.py"; test -f "$C" || C="$R/scripts/adw-merge-gate.py"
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

**A typed `gh pr merge` is never the merge.** Every merge this file makes goes through the script,
which runs `gh pr merge` itself after its own checks. Where the consuming repo installed the
`adw-guard` hook (README, "Installing it in a repo"), a `gh pr merge` the model types is denied, and
that denial is not a merge failure: run the script instead. A permission denial of the script call
→ the chain halts `blocked` with `default: run ! gh pr merge <n> --squash --match-head-commit <full
sha>, then re-run /adw-build <slug>`. Never re-shape the command to get a denied merge through.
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
left, an escalated finding, a gate-file diff, open findings `/pr-ready` §5 could not close: all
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
     [ ! -e "$S" ] || git -C "$R" worktree remove "$S" || { echo "stop $S is left with changes; /cleanup it"; exit 1; }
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
   adw/<slug> into <head branch>, settle the conflict, then /pr-ready <PR number>, then re-run /adw-build <slug>`. A `kept` line
   goes on a run-report `note` line for `/cleanup`.

After `synced`, the head is no longer the `verified` row, and the merge brought code into it: the PR
runs §3.4 and §3.6 again at the pushed head, with the next `PASS` id and fresh review-cycle and
boundary counters (`/pr-ready` §6), as §3.8 step 5 does after a smoke fix. Every gate run on that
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
final PR, after §3.8 and its screenshot relay, on every PR of the intent whatever its flag: the gate
reads the flag itself (condition 1). Never on a sub-PR, never on a `blocked` or `failed` PR. The
script is `scripts/adw-merge-gate.py` in the contract cache. Every step below writes the result as
the evidence block's `merge` row (§3.4) with one `gh pr edit`, and a `hold` ends the gate: the PR
stays open, the run-report line ends `· held <n>: <reason>` (adw-core §7), and the run goes on to
its next unit. No label is added for a hold.

1. **Check**, in one Bash call with `timeout: 600000` (the script stops polling after 7 minutes),
   naming as a repo path the spec of every unit this PR carries: its title's unit field, and for a
   final PR every unit of its chain. Phase 0 step 4 already refused a mixed `merge:` across the
   intent. Every later call of this gate starts with this block's first line again: shell
   variables do not survive between Bash calls.
   ```bash
   R="$(git rev-parse --show-toplevel)"; C="$R/.claude/adw/cache/scripts/adw-merge-gate.py"; test -f "$C" || C="$R/scripts/adw-merge-gate.py"
   python3 "$C" check --repo "$(gh repo view --json nameWithOwner --jq .nameWithOwner)" --pr <N> --profile "$R/.claude/repo-profile.md" --spec-path <spec path> [--spec-path <spec path> …]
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
   tree (through the gate script, when `repo-profile §5` names one: review-core §4), writes every output under a `mktemp -d` directory outside the tree, edits nothing, and
   returns one line per gate: `<gate> <exit code>`. Any non-zero exit, or a gate with no line →
   `hold 6 gate <name> red`. Then, gates green or red, run step 1's first line, then `python3 "$C"
   discard --checkout "$R" --tree <path>`, in one Bash call. Exit 1 leaves the tree for `/cleanup`;
   print it on a `note` line, and it does not change the result. A later trial of the same PR
   removes a leftover tree that is clean, and holds `0` on one that is not. Gates red → write the row and stop. Green → step 4, and the row will end
   `· base trial ok at <base sha7>` (after a registry overlap, `· registry overlap ok at <base sha7>`).
4. **The merge, one Bash call**: step 1's first line, then the script's `merge`, alone, with the sha
   written out as a literal (the `verified` row's):
   ```bash
   python3 "$C" merge --repo "$(gh repo view --json nameWithOwner --jq .nameWithOwner)" --pr <N> --head <full sha> --base <INTENT_BASE> --profile "$R/.claude/repo-profile.md" --spec-path <spec path> [--spec-path <spec path> …]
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
5. **After `merged`**: `S="$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")/.claude/adw/cache/scripts/adw-state.py"; test -f "$S" || S="$(git rev-parse --show-toplevel)/scripts/adw-state.py"; python3 "$S" label --pr <N> --label adw:auto-merged`, in one Bash call (§3.5), and write `merge      merged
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
moves the head off its `verified` row and voids `ready` (`/pr-ready` §6), so it costs a full pass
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
  `review-core.md` §9's quoted prompt block, its first sentence naming the tree in place of the
  review worktree, and the claim as `POSITIVE | <file:line> | <consequence>`. Then `discard`. All
  gates green and no `Blocking` left after the refuter → (e). Otherwise → (f). Where the profile
  has `repo-profile §24`, run the overlap test (the registry sync, above) first: a file it prints as
  `registry` leaves the review's file list, since the gates, with §24's Check gate added, prove it.
  When no file is left, no review agent is dispatched.
- **(c2)** Any other trial line (`hold 0 gate error: …`, `hold 6 lock held by <s>`, `hold 2`,
  `hold 3`, or no line) → no merge. Print `not merged #<N> — <the line>; default: say merge again
  when the cause is gone, or /pr-ready <N>`. The same holds for those lines at any later call of
  the gate's steps in (b) and (e).
- **(d)** `hold 6 conflict: <files>`, or `conflict` from (c) → no merge. A conflict needs a
  resolution commit on the head branch, and that commit voids `ready`. Print `not merged #<N> —
  conflict in <files>; default: resolve it on <head branch>, then /pr-ready <N>`. When every file
  in the conflict is a registry path (`repo-profile §24`), the default names the mechanical fix:
  `default: merge <INTENT_BASE> into <head branch> and run repo-profile §24's Regenerate, then
  /pr-ready <N>`.
- **(e)** The merge: the gate's step 4 call with `--owner` in place of the check's inputs, and the
  `verified` row's sha, alone in its own Bash call:
  `python3 "$C" merge --owner --repo "$(gh repo view --json nameWithOwner --jq .nameWithOwner)" --pr <N> --head <full sha> --base <INTENT_BASE> --profile "$R/.claude/repo-profile.md"`.
  It runs no check and no label test (the owner's word is the consent), and it still refuses the
  production branch, a moved base and a moved head. `merged <sha7>` → write the `merge` row as the
  gate's step 5 does, without its label, and with `owner-merged` in place of `merged`; after (c) it
  ends `· overlap re-reviewed at <base sha7>`, or `· registry overlap ok at <base sha7>` when no
  file was left to review. Any other line → print `not merged #<N> — <the line>; default: say merge
  again when the cause is gone, or /pr-ready <N>`.
- **(f)** No merge. Print `not merged #<N> — <the red gate, or the Blocking with its file:line>;
  default: fix it on <head branch>, then /pr-ready <N>`.

No overlap means no new review: each side's files were reviewed on their own PRs, and the gates
check the merge result. A `discard` that exits 1 leaves the tree for `/cleanup`, as in the gate's
step 3.

### 3.8 App smoke — independent and final PRs: walk, check, fix

**No gate looks at the running app.** On AXCMedApp #580 (units #577, #579) every gate, both
verifier passes and a full review were green. A simulator walk the owner asked for afterwards found
three defects: a button floating mid-screen on one tab, a control missing on a sibling tab, and a
button on the wrong side of another screen. The PR body's own `Smoke` list named all three screens,
and nobody walked it. This step walks it with `repo-profile §21`'s runner, checks each defect the
walk reports, and fixes the ones that hold up. Rework that began at the owner's own device check
cost about 52 agent hours in 2026-10-02..22, and each fix there was ordered by hand. **A TRIAL**
(design §4.2): each PR's `smoke` evidence row records how many rows the check found `valid` and how
many it `refuted`, the measure this step has not had.

**It runs when all four hold, and only then:**

- `repo-profile §21` exists. Absent → this section does not run, and nothing about it prints.
- The PR is an independent PR or a final PR. **Never a sub-PR:** a sub-PR merges unseen, nothing acts
  on its result before the final PR, and the final PR's cases include every unit's (§3.5). A chain of
  N units pays for one smoke.
- Its 3.7 state is `ready`, or `blocked` with a `verified <sha7>` from its driver. A `failed` PR, or a
  `blocked` one with no verified head (Phase 4's unsynced final PR is one), is not smoked: its
  run-report line carries `· ⚠ smoke not run — no verified head`.
- Its body's `## Smoke` section has at least one `### AC-<n>` case. `Smoke: none — <why>` → no
  smoke and no flag.

**A walk costs tens of minutes, and past an hour on a long case list:** one app build, then every
case on every device. `repo-profile §21`'s Max minutes is the ceiling of one walk. A PR walks at
most three times (on a final PR, three per code-changing owner reply: Phase 4): once, then once
after each of at most two smoke fix cycles, and each cycle also pays
for a 3.4 verify and a 3.6 review. It is machine time: it counts in the PR's `⏱`, and the run report
prints after the last walk returns.

**A walk changes nothing by itself.** A smoke that could not run is a reported gap
(`review-core.md` §4), never a pass. A defect row changes the PR only through the check and the fix
cycle below: a row the check confirms is fixed, and one still there at the bound makes the PR
`blocked`. A smoke is never `failed` and never §3.3's environment fault. The walk and the check run
on a terminal PR, so §3's progress conditions do not count them; a smoke fix cycle re-enters the loop, and
its own boundaries count from zero (step 5 below).

**A device that reads but cannot act is the silent pass, so the runner proves a tap first.** On
2026-10-19 one long-running iPadOS 27.0 simulator let the UI driver launch the app and read the
screen, and refused every tap; fresh simulators of the same runtime and model, and of iOS 18.3 and
26.5, tapped normally. A walk on that device asserts what it can read and fails nothing it cannot
reach. So before the walk, §21's Driver probe runs on every device the smoke uses: one tap that must
change the screen, then a read that proves it did. A read alone (an assert, a hierarchy dump) proves
nothing about taps. A probe that fails, or a driver the runner reports lost mid-walk, ends the smoke
as `smoke not runnable: <reason>`: a reported gap, never a pass and never a defect. §21's Devices row
names the runtimes the runner is valid on.

**Check the `## Screens` devices before each walk.** One listed device the walk does not run spends a
whole walk: a case word (`iPhone` for `iphone17`), or a token no case walks. The runner names each
image by its token and walks only the devices the cases name, the Audit finds no image for the rest,
and §3.7's gate holds the walk as unaudited. Two Bash calls, with `<N>` written in. First, the walk's
devices:
```bash
gh pr view <N> --json body --jq .body | tr -d '\r' | awk '/^## Smoke[[:space:]]*$/ {f=1; next} f && (/^## / || /^<!-- \/smoke -->/) {exit} f && /^### AC-[0-9]+/ {if (id != "") print id ": " (d == "" ? "none" : d); id = $2; d = ""} f && /^- \*\*Device\*\*:/ {sub(/^- \*\*Device\*\*:[ \t]*/, ""); d = $0} END {if (id != "") print id ": " (d == "" ? "none" : d)}'
```
It prints `AC-<n>: <its Device line>` for each case, and `none` for a case with no `Device` line. The
walk's devices are the tokens §21's Devices row maps those words to, each once; `none` takes the
row's set for a case with no `Device` line. Second, with one `-e '<token>'` for each walk device:
```bash
gh pr view <N> --json body --jq .body | tr -d '\r' | awk '/^## Screens[[:space:]]*$/ {f=1; next} f && /^## / {exit} f && /^- SCREEN-[0-9]+ · /' | awk -F' · ' '{n = split($NF, d, ","); for (i = 1; i <= n; i++) {gsub(/^[ \t]+|[ \t]+$/, "", d[i]); if (d[i] != "") print d[i]}}' | grep -vxF -e '<token>' -e '<token>' | sort -u
```
It prints each listed device the walk does not run. Nothing printed → dispatch the relay. A printed
word that §21's Devices row maps for a case's `Device` line → replace it on the `- SCREEN-` rows with
the tokens it maps to that the walk runs (`all` takes every walk device), each token once per row, in
one `gh pr edit <N> --body-file`, then run the second call again. Any other device (a word that maps
to no walk device, a token no case walks, a word the row does not map), or one the second run still
prints → dispatch no relay: the walk's return is `smoke not run — screens: '<device>' is not a device
this walk runs`, recorded as below.

**Dispatch one `model: sonnet` smoke relay** (adw-core §8's Re-execute and relay row,
`subagent_type: general-purpose`: §21's Launch can invoke a skill, dispatch its own runner and write
run folders, which `adw-reader` forbids), and never two smokes at once: a runner owns its devices. Its
brief carries the PR number `<N>`, `$VSHA` written out in full, the walk's devices from the check
above, `repo-profile §21` pasted whole,
steps 1 to 5 below pasted, and `review-core.md` §11's brief floor. The relay and its runner edit no
code, commit nothing, push nothing and post nothing on the PR. The relay:

1. Checks the head: `gh pr view <N> --json headRefOid --jq .headRefOid` must print `$VSHA`. If it
   does not, return `smoke not run — head moved` and stop.
2. Extracts the cases, in one Bash call that prints the directory, and copies that path as a literal
   into every later call:
   ```bash
   D="$(mktemp -d)"; gh pr view <N> --json body --jq .body | tr -d '\r' > "$D/body.md"; awk '/^## Smoke[[:space:]]*$/ {f=1; next} f && (/^## / || /^<!-- \/smoke -->/) {exit} f' "$D/body.md" > "$D/cases.md"; awk '/^## Screens[[:space:]]*$/ {f=1; print; next} f && /^## / {exit} f' "$D/body.md" > "$D/screens.md"; [ -s "$D/screens.md" ] || grep -m1 '^Screens: none — ' "$D/body.md" > "$D/screens.md"; echo "$D"
   ```
   `<D>/screens.md` holds the PR's `## Screens` list (§3.5), or its `Screens: none` line, or nothing.
   Before it runs anything from §21, it checks §21's Cases check, Devices, Launch, Driver probe, Wait
   test, Result, Evidence, Audit, Max minutes, Abandon and Build floor rows (the Lock, Second
   account and Renders rows are optional): a row that is missing or empty →
   return `smoke not run — §21 <row> is empty` and stop; a Max minutes that is not a whole number →
   return `smoke not run — §21 Max minutes is not a whole number` and stop. Nothing has launched, so
   there is nothing to abandon. Then it compares the case counts:
   `grep -c '^### AC-' "<D>/cases.md"` must equal the same `grep -c` on the whole body
   (`gh pr view <N> --json body --jq .body`); unequal → return `smoke not run — cases: the section
   is cut short` and stop. Then it runs §21's Cases check on `<D>/cases.md`. A non-zero exit →
   return `smoke not run — cases: <the check's message>` and stop.
3. Runs §21's Build floor, after `date +%s` printed once. Exit 0 → go on. Non-zero → wait as step 4
   does, with Build floor as `<test>`, `sleep 60` in place of `sleep 5`, that epoch as `<start>`
   and Max minutes as `<n>`. `DEADLINE` → run Build floor once more and return `smoke not run — build
   floor: <what it printed>` and stop; nothing has launched. Two of six walks died of a host that could not
   finish the build. Then it starts §21's Launch with `<N>`, `$VSHA`, `<D>/cases.md`,
   `--screens <D>/screens.md` when that file is not empty, and the walk's devices its brief names (the
   tokens §21's Devices row maps the cases' `Device` lines to), and keeps every value §21's Wait test, Result, Evidence, Audit and
   Abandon rows name, as literals. **`<start>`** is the `<epoch>` of the runner's `adw-lock: taken
   <epoch>` line, so a walk that waited for the lock does not spend its own Max minutes; a runner
   that prints no lock line takes `date +%s`, printed once just before Launch. **Queued:** a runner
   that prints `adw-lock: held by <s> since <e>` has not started its walk. Run §21's Abandon (it
   releases what this launch took; a lock this walk does not hold stays). With a §21 Lock row, wait
   as step 4 does, with `[ ! -e <the Lock row's file> ]` as `<test>`, `sleep 30`, `<e>` as `<start>`
   and Max minutes as `<n>`; on `done`, Launch once more. Held again, or `DEADLINE` → return
   `smoke not run — queued behind <s>` and stop. Without a Lock row → return `smoke not run — lock
   held` and stop. Any other launch that stops before the runner runs (its stack will not come up,
   the build fails, a Bash call of it is cut off at the 600000 ms limit) → run §21's Abandon, then
   return `smoke not run — <the runner's own reason>`, with what Abandon printed, and stop. A
   launch that stops leaves what it took (a lock, booted devices, a stack) held, and the next walk
   would find them. §21's Driver probe
   runs on each device at the point §21's Launch row names, before the walk; a non-zero exit →
   run §21's Abandon, return `smoke not runnable: <device> — <the probe's failing line>` and stop.
4. Waits, in one Bash call with `timeout: 600000`, re-issued only while it prints `running`. A call
   that prints anything else but `done` or `DEADLINE` (nothing, an error, a cut at the 600000 ms
   limit) is not re-issued: run §21's Abandon and return `smoke not run — the wait failed: <what it
   printed>`.
   `<test>` is §21's Wait test and `<n>` its Max minutes, both written in:
   ```bash
   lim=$(( <start> + <n> * 60 )); end=$(( $(date +%s) + 270 )); [ "$end" -gt "$lim" ] && end=$lim; until { <test>; } >/dev/null 2>&1 || [ "$(date +%s)" -ge "$end" ]; do sleep 5; done; if { <test>; } >/dev/null 2>&1; then echo done; elif [ "$(date +%s)" -ge "$lim" ]; then echo DEADLINE; else echo running; fi
   ```
   This is `review-core.md` §10's wait with §21's test in place of the file count, and the same
   270 s per call. The braces keep a test that holds `&&` or `||` in one piece, and only its exit status counts: a test
   that prints would otherwise turn `running` into another word and Abandon a healthy walk. Paste §21's test
   unchanged, a lock clause included: it reads a lock the runner itself takes and releases, which
   Phase 1's ban on lock files and wait-for-lock loops (locks a run writes to order its own agents)
   does not reach. Without that clause the wait ends before the runner lets go of its devices. On `DEADLINE`, it
   runs §21's Abandon and returns `smoke not run — exceeded <n> min`, with what Abandon printed.
5. Runs §21's Audit, then returns this and nothing else: the Result file's path; the directory §21's Evidence row's
   image paths are relative to; the `screens/` directory that row names for the listed screens, as an
   absolute path, or `none`; `<D>`; the devices passed to Launch; its verdict line;
   every row of its table, verbatim; the Audit's exit code and its failing lines; the case count as
   `<passed>/<total>`, `<passed>` counted as §21's Result row says and `<total>` the number of ids
   step 2's check printed; and the minutes from `<start>` to `done`. When §21's Result row says the
   file shows the driver lost mid-walk, the first line of the return is `smoke not runnable: <what
   the file says>`, and the rest follows it.

**Then the screenshot relay posts the images**, after the smoke relay returns and before the record
below is written. It runs when the walk ran (a Result exists), the return names a `screens/`
directory, and `<D>/screens.md` holds a `- SCREEN-` row; otherwise its line is `screens none — <the
condition that failed>`. **Images leave the machine only from a scratch database:** unless §21's
Data row says the walk runs on a scratch database, never on a copy of real data, no screenshot relay
runs, and its line is `screens none — §21 Data names no scratch database`. Otherwise dispatch one `model: sonnet` relay
(adw-core §8's Re-execute and relay row, `subagent_type: general-purpose`: its script pushes and posts, so it is not an `adw-reader`). Its brief carries `<N>`,
`$VSHA` in full, the walk number `<k>`, the command below with every value written in, and
`review-core.md` §11's brief floor. It runs the command once, in one Bash call, and returns the line
the command printed and its exit code. This relay alone pushes to the screens ref; the smoke relay
still posts nothing.

```bash
R="$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")"   # the main checkout
test -f "$R/.claude/adw/cache/scripts/adw-screens.py" || R="$(git rev-parse --show-toplevel)"
python3 "$R/.claude/adw/cache/scripts/adw-screens.py" --repo "$(gh repo view --json nameWithOwner --jq .nameWithOwner)" --checkout "$R" --pr <N> --head <VSHA> --walk <k> --screens "<D>/screens.md" --dir "<the screens/ directory>" --ref refs/adw-screens
```

It prints `screens <comment url> · <n> images` or `screens none — <why>`, and exits 0. Any other exit
(1: the push or the comment failed after one retry) makes the line `screens not posted — <the last
line it printed>`. The
images go to `refs/adw-screens`, a ref a default `git fetch` does not download, and the comment
links each one by its commit, so it never changes under the owner. A walk with no images is a
reported gap, never a pass.

**Which rows can lead to a fix.** Only rows of a walk that ran and passed its audit. A `smoke not
run` or `smoke not runnable` return, or an Audit exit other than `0`, has no defect anyone can
check: it fixes nothing and changes no state. In a walk that passed:

| row | what happens |
|---|---|
| `D<n>`, severity `blocking` or `worth-fixing` | checked (below); a `valid` row is fixed |
| `D<n>`, severity `polish` | reported only: no spec criterion asks for it, and a fix would re-open a verified head for taste |
| `G<n>` | reported only: the runner could not walk that case, so no row says the app is wrong |
| `S`, `P`, `I` | neither, as §21's Result row says |

A row reported here and not fixed can still hold the merge: a `G<n>` that names an `AC-<n>` or a
device a case needs, any row the walk called `blocking`, whatever the check finds, and a `D<n>` that
is not `polish` with no `refuted:` or `polish:` line (§3.7's merge gate, condition 7).

**A `pass` needs the changed code to run.** A case passes only when its walked devices ran the code
the PR changed for it (§3.5). The runner runs the command of §21's Renders row before the walk: it
prints each changed file it cannot show a walked device runs, and a run that fails clears no file.
With no such row, the runner judges from the diff. A case whose change is only in such files is
`blocked`, and its `G<n>` names its `AC-<n>`, so condition 7 holds the PR (design C20). A listed
screen whose change is only in such files gets no image and a `G<n>` that names its `SCREEN-<n>`, so
condition 8 holds. A `G` row is never checked or fixed, so neither row reaches the refuter below.

**Check each row before anyone fixes it: `review-core.md` §9's refutation pass.** The walk's
verdict is a model reading a simulator screen, and no run has measured how often its `blocking` rows
hold up. A second walk by the same runner is the same reading again. So when a walk has rows to
check, dispatch a refuter: `model: opus` (adw-core §8's Clear a `Blocking` row),
`subagent_type: adw-reader`, one agent, or two with the rows split evenly when there are more
than 4. Its brief is §9's quoted prompt block, not §9's dispatch rules, with four changes:

- The sentence "Your cwd is the review worktree at the PR head" becomes: "Read-only: edit, push
  and post nothing. Read code and specs at `<VSHA>` with `git show <VSHA>:<path>` and
  `git grep <pattern> <VSHA>`. The cases are the `### AC-<n>` sections under `## Smoke` in
  `gh pr view <N> --json body --jq .body`."
- The claims are the rows to check, one per line, each as the relay returned it:
  `POSITIVE | <row id> | <the row>`. Add `$VSHA` in full, `<N>`, the Result path, `repo-profile
  §21`'s Evidence row pasted, the evidence directory the relay returned, and the spec path of every unit in the PR. Nothing else from the
  relay's return.
- The chain to rebuild for a row has three links. (1) The evidence §21's Evidence row locates for
  it shows the state the row states: open each image with the Read tool and judge from it. A row
  with no image is judged from the code alone. (2) The spec criterion its case's `Checks` line
  names asks for a different state. (3) The code at `<VSHA>` that renders that state, as
  `file:line`, or `cause not found`. A `REFUTED` names the link that breaks: the evidence does not
  show it; the spec does not ask for the expected state (the case is wrong, not the app); or the
  state is a run artefact, named (a keyboard over the control, an animation, missing data, the
  driver).
- The output: "One line per row id: `<id> | CONFIRMED, OVERSTATED or REFUTED | <the three links>`.
  An `OVERSTATED` line also names the severity the row should have: `worth-fixing` or `polish`."

Then its brief ends with `review-core.md` §11's brief floor. A row is **`valid`** when it is
`CONFIRMED`, or `OVERSTATED` to `worth-fixing`. `OVERSTATED` to `polish` is reported only. A
`REFUTED` row is not fixed and never dropped: the body prints it. A row with no verdict line goes to
one more refuter dispatch with the other missing ids; with still none, it is `unchecked`: reported,
never fixed.

**The orchestrator records the walk and the check; it reads nothing else.** It writes the body
section and the evidence row before anything moves the head (smoke fix cycle step 1).

- **PR body:** a `## Smoke result` section. On a `ready` PR it goes right after the PR's opening
  summary. On a `blocked` PR it goes right after the reason line, above the `<details>` fold: the
  owner decides the merge on it. Its first line is `<verdict line> · walk <k> at <sha7> · devices
  <token>,<token> · <m>m`, the devices passed to Launch, with `· unaudited: <failing check>` appended
  when the Audit exit is not `0`. Then the returned
  rows, as they came. Then one line per checked row: `valid: <id> — <the three links>`,
  `refuted: <id> — <the link that breaks>`, `polish: <id> — overstated` (an `OVERSTATED` to
  `polish`) or `unchecked: <id>`. Every `D` row that is not `polish` needs one of these lines: §3.7's
  gate holds a `D` row with no `refuted:` or `polish:` line, so a lost line never reads as cleared. Then one `fixed: <id> (walk <k>)
  in <sha7>, unconfirmed` line per row a smoke fix cycle fixed, `<sha7>` being the head that cycle
  pushed; a later walk that passes its audit and leaves no `valid` row drops `, unconfirmed` from
  every such line. Then `smoke fix cycle <c> running — the head moves past <sha7>` while a cycle
  runs. Then `evidence: <Result path>, on the machine that ran the build · <the screenshot relay's
  line>`. A
  `smoke not run` or `smoke not runnable` return with no Result writes the section with that one
  line, plus any `fixed:` lines; one with a Result puts that line first. A later walk of the same
  PR replaces the section, never adds one, and keeps every `fixed:` line.
- **Evidence block:** the `smoke` row (§3.4), counted from the rows by §21's Result row.
- **Run-report PR line:** the last walk has no defect rows, no gap rows, Audit `0`, no `not
  runnable` line, `<passed>` equal to `<total>`, and a screenshot relay line that does not start
  `screens not posted` → `· smoke clean` after `review clean` (a `blocked` line has none:
  after its default).
  Otherwise one trailing flag, the first that applies: `· ⚠ smoke not runnable: <reason>`,
  `· ⚠ smoke not run — <reason>`, `· ⚠ smoke unaudited — <failing check>`, or `· ⚠ smoke: <d>
  defects (<b> blocking, <v> valid), <g> gaps, cases <passed>/<total>`. A screenshot relay line
  `screens not posted — <reason>` adds `· ⚠ screens not posted — <reason>` after that flag, or alone
  when no other flag applies. Either form ends
  `· fixed <f>` when smoke fix cycles fixed `<f>` rows, and `· fixed <f>, <u> unconfirmed` when `<u>`
  of those `fixed:` lines still end `, unconfirmed`. A PR §3.7's merge gate then merges prints on
  the `merged` row instead (adw-core §7), with `walk clean` in place of `smoke clean`.

After each edit, check it, as §3.5 checks the evidence block:
`gh pr view <N> --json body --jq .body | grep -c '^## Smoke result' || true` must print `1`.

**Fix the valid rows.** A smoke fix cycle `<c>` (1 or 2) runs when the walk has a `valid` row and
the PR's state is `ready`, or `blocked` with no gate red on its pushed head (a §3.3 baseline red is
not red). One cycle:

1. The record above is written, with its `smoke fix cycle <c> running` line. A session that dies
   inside the cycle leaves a body that says the head moved past what was verified.
2. Bring the PR's worktree to `$VSHA`: Phase 2's worktree for an independent PR, Phase 4's close
   worktree for a final PR (after Phase 5 removed it, re-create it first, as Phase 5 says). One
   Bash call, the path and the full sha written out:
   ```bash
   git -C "<worktree>" fetch origin && git -C "<worktree>" merge --ff-only <VSHA> && [ "$(git -C "<worktree>" rev-parse HEAD)" = "<VSHA>" ]
   ```
   The last test is not redundant: a branch with a local commit on top of `<VSHA>` passes
   `merge --ff-only` as "Already up to date". A non-zero exit → no cycle; the PR is `blocked` by
   the bound below, with `smoke fix not run — <worktree> is not at <sha7>`.
3. Dispatch one fix agent: `model: sonnet` (adw-core §8's Apply a diagnosed finding row),
   `subagent_type: general-purpose`. Its brief carries the worktree path and the head branch,
   written out; `<BASE>` (§3.2); each `valid` row with its three links; the gate list, order and
   obligation rule §3.2 puts in an implementer's brief, without its `[slow]` skip; every `known baseline red` line (§3.3); for
   a port unit, §3.1's wait block and `repo-profile §20`'s Gate mode row; where the profile has §24,
   §3.1's Registry files rule, written out; and `review-core.md` §11's
   brief floor. The agent fixes the app, never the spec and never the case, and edits no gate file.
   One commit per row: `smoke-fix-<c>: <row id> <what>`. Then it runs every gate §3.2 obligates for
   `git diff --name-only <BASE>...HEAD`, including the ones `repo-profile §5` marks `[slow]` (§3.2's
   skip is the implementer's alone), and returns the exit-code vector with each red's tail. Only
   when every obligated gate is green does it push (`git -C "<worktree>" push origin <head branch>`)
   and return the pushed sha.
4. A red goes to §3.3's classifier. A genuine red goes back to the same agent once, by SendMessage;
   its fix is one more `smoke-fix-<c>:` commit, then the gates again. A second red, or an
   environment fault: nothing is pushed, and the PR is `blocked` by the bound below, with `smoke fix
   red: <gate>; its commits are on smoke-red/<head branch>-<sha7>-<c>`. Move them off the head branch
   first, in one Bash call, so that no later push from this worktree (Phase 4's answer commit is
   one) carries them:
   ```bash
   git -C "<worktree>" branch "smoke-red/<head branch>-<sha7>-<c>" && git -C "<worktree>" reset --keep <VSHA> && [ "$(git -C "<worktree>" rev-parse HEAD)" = "<VSHA>" ]
   ```
   `<sha7>` is `$VSHA`'s first seven characters: a final PR restarts `<c>` at 1 on each code-changing
   owner reply, and each reply's head is a new `$VSHA`, so the name is new each time.
   `--keep`, not `--hard`: it refuses, rather than discards, an uncommitted edit. A non-zero exit
   adds `; <worktree> is not back at <sha7>` to the reason.
5. After the push, `ready` no longer holds: a code commit voids it (`/pr-ready` §6). So the
   cycle's pushed head takes Phase 4's rule for an answer commit that changes code, once per cycle,
   on an independent PR too: 3.4 verify at the new head with the next `PASS` id, then 3.6's review,
   with fresh review-cycle and boundary counters. §3.7 then decides the state again, from that
   re-pass, and `$VSHA` is the head that re-pass verified (§3.6's assertion). The re-pass's body edits keep the `## Smoke result` section. When the re-pass ends `failed` or with
   no verified head, no walk follows and the bound may not fire: write the cycle's `fixed: …,
   unconfirmed` lines and replace its `running` line then. A PR that was
   `blocked` before the cycle stays `blocked`, with its earlier reason and label, whatever the
   re-pass returns; a reason the re-pass adds goes below it. The cycle fixed a screen, not the
   question that blocked the PR. Then the next walk, when this
   section's four conditions still hold.

**The bound.** Smoke fix cycle 3 never starts. A `valid` row that no smoke fix cycle fixed makes the PR
`blocked`: one still in the walk after the second cycle, one whose cycle did not start (step 2) or
went red (step 4), and one on a PR whose state allows no cycle. `blocked`, never `failed`: the code
is gate-green and reviewed, and a person must look at the screen. The reason is `smoke: <v> valid
defects — <the first row's id and claim>` (plus the step 2 or step 4 text when that applies), with
`default: fix them on <head branch>, then re-run /pr-ready <N>`. A PR already `blocked` keeps its
own reason and adds this one as a second line. The body write that records the bound replaces the
`smoke fix cycle <c> running` line, since the head did not move, and writes the `fixed: …,
unconfirmed` line of every row a pushed cycle fixed: when the re-pass ended `failed` or with no
verified head, no walk follows to write it. A PR the bound turns from `ready`
to `blocked` gets §3.7's label, checked as §3.7 checks it, and its body re-laid in the `blocked`
layout (§3.4, §3.5): the reason line and its default first, `## Smoke result` right after it, and
the per-gate table and evidence block inside the `<details>` fold.

## Phase 4 — chain close

All units merged → sync the integration branch with `origin/<INTENT_BASE>` in a dedicated
close worktree. The LOCAL ref MUST be refreshed from origin first — sub-PR merges
advanced origin only, and rebasing the stale local ref would force-erase every merged
sub-PR:

**Do not re-check the contract here.** Until the extraction this was the one point in a run far
enough from Phase 0 for the contract to have moved under it, and a re-compare lived here. The
contract now comes from its own repository and is fetched once, before this file is read
(adw-core §9): the run finishes on the version it started on, and the `CONTRACT_SHA` pinned at
Phase 0 is still the right answer at Phase 4.

**Everything below is ONE Bash call.** `$MAIN`, `$CW` and `$N` are all set here and used
here: a variable set in an earlier call is gone, and the failure is silent — an unset `$N`
makes `[ "$N" -le 5 ]` pick a branch by accident of shell (empty coerces to `0` under zsh →
always rebase; exit 2 under bash → always merge), and an unset `$MAIN` writes the close
worktree to `/.claude/worktrees/…` at filesystem root. Neither consults anything real.

```bash
MAIN="$(git rev-parse --show-toplevel)"
CW="$MAIN/.claude/worktrees/adw-close-<slug>"
git fetch origin
git branch -f adw/<slug> origin/adw/<slug>    # refresh stale local ref (refuses if checked out — it must not be)
git worktree add "$CW" adw/<slug>
N=$(git rev-list --count origin/<INTENT_BASE>..origin/adw/<slug>)   # all squash commits — clean count
if [ "$N" -le 5 ]; then
  git -C "$CW" rebase origin/<INTENT_BASE> && git -C "$CW" push --force-with-lease origin adw/<slug>
else
  git -C "$CW" merge origin/<INTENT_BASE> && git -C "$CW" push origin adw/<slug>
fi
```

`&&`, never `||`: a **conflicting** rebase exits non-zero, and `A && B || C` would run `C`
— auto-attempting the very `git merge` the next paragraph mandates aborting. `N ≤ 5` is the
rebase side and `N = 5` is inside it — a five-commit chain closed with a merge commit at
exactly that boundary (retro 2026-08-01, `0c7a82c6`), which is what comparing by eye does
to an inclusive bound. Let the shell take the branch.

**A conflict in registry paths alone is not judgement work** (adw-core §4.1). Where the profile has
`repo-profile §24`, a conflicting sync first goes this way: abort it (`git rebase --abort` / `git
merge --abort`), then run `git -C "<close worktree>" merge --no-commit --no-ff -q
origin/<INTENT_BASE>` in one Bash call, with the close worktree's path written out, then §3.7's
registry resolution with `<tree>` = that path and `<B>` = `<INTENT_BASE>`. `resolved` → `git -C
"<close worktree>" push origin adw/<slug>`, and go on as after a clean sync: the final PR's full
loop below verifies and reviews the result, runs §24's Check gate whether or not §3.2 obligates it,
and its composition read sees the resolution. `stop` →
the resolution aborted its merge, and the paragraph below applies.

A conflicting sync is **judgement work, never resolved unattended**: abort the sync
(`git rebase --abort` / `git merge --abort`), then **still open the final PR** from the
unsynced integration branch, non-draft, labelled `adw:blocked`, PR body naming the
conflict and listing every carried block as below — the abandoned-integration-branch shape is the most expensive abandonment and
must not have the weakest reporting channel (a terminal line nobody reads). "Unattended"
means *without the owner*, not *without care*: a correct resolution is still a breach, and
the one recorded instance resolved a conflict in repasse-share logic — trap-domain money
code — catching a real auto-merge defect on the way, with no escalation raised (retro
2026-08-01, `d210ca5`). It came out right; the rule exists for the run where it does not.

Otherwise the final PR (`adw/<slug>` → `<INTENT_BASE>`) runs the FULL Phase 3 loop on the
composition — gates, 3.4 verify against `origin/<INTENT_BASE>`, **and 3.6's review** — and
lands `ready`. Its gates stage leaves the gates `repo-profile §5` marks `[slow]` to its 3.4 verify,
as §3.2 does on any PR. With `merge: auto`, §3.7's merge gate then merges it once §3.8 is done; with
`merge: hold`, or a gate that holds, it waits for the one human consent. Its body's `## Screens` and `## For your check` join its
units' lists (§3.5), and its `## Visual result` joins its units' tables. Its 3.4 verify grades
their `V` rows again (§3.4). It does not grade their `G` rows: each was graded on its own sub-PR,
and another unit of the chain can alter that area on purpose. With `repo-profile §23` Sign-off
`end of run`, its verify also renders the states of every row for the pack (§3.4), and the owner's
design sign-off (§3.2a) is asked after its loop and §3.8, on the run report, beside the carried
blocks.
After the carried blocks below are listed, it runs §3.8's
app smoke on its verified head, with its smoke fix cycles: the one smoke of the chain. A smoke fix
cycle's commits land on the integration branch from the close worktree, and its pushed head takes
the rule below for an answer commit that changes code, once per cycle (§3.8 step 5).

**Carried blocks are answered here, and only here.** After the loop, list them:

```bash
gh pr list --state merged --base adw/<slug> --label adw:blocked --json number,title
```

A non-empty list → the final PR is `blocked`, never `ready`, whatever its own loop returned.
Add `adw:blocked` to it, and put one line per carried sub-PR at the top of its body and on its
run-report line: `carried #<n> <unit> — <the one-sentence reason>; default: <default>`. This is
the chain's one stop: the owner answers every carried block, signs off the design (§3.2a) and gives
the merge consent in the same place. A `blocked` final PR never meets §3.7's merge gate, whatever the flag: a carried block
always waits for the owner. When the owner answers a carried block, apply the answer on the integration branch
as its own commit (a default the owner accepts needs none), from the close worktree: Phase 5
removed it when it was clean, so re-create it first, as Phase 5 says. An answer commit that changes
code moves the head the final PR's `ready` was earned at, so the Phase 3 loop (3.4 verify
against `origin/<INTENT_BASE>` and 3.6's review) runs again on the new head before the next
step, once per answer commit, with fresh review-cycle and boundary counters. A docs-only answer
commit needs the 3.4 verify alone, §4 and §5 at the new head with the next `PASS` id, and no review cycle (`/pr-ready` §6: any commit voids `ready`). §3.8 runs again once per owner reply whose answer commits change code, after the last of them is verified, and that reply starts its smoke fix count again at cycle 1; a docs-only reply keeps the smoke result, whose `walk <k> at <sha7>` names the head it walked. If a re-pass ends `blocked`, the final PR stays `blocked` with that
reason on its body and the owner decides; the carried lines stay. Then
`gh pr edit <n> --remove-label adw:blocked` on that sub-PR; the final PR leaves `blocked` when
the list is empty, its own loop, at the current head, is `ready`, and §3.8 left no `valid` row
unfixed. The escalation rate
(design §5.1) counts `carried #<n>` lines on final PRs, not labels still on. Of 13 owner stops
for a sub-PR merge, 8 were a `blocked` sub-PR and the owner answered every one "merge"
(adw-core §6).

**The composition review is not waivable, and "every unit was already reviewed" is not a
reason — it is the reason it is mandatory.** Chain close is the only place code exists that
no unit ever contained: conflict resolutions, and cross-unit type errors that surface only
once both sides share a tree. One final PR merged unreviewed carried a hand-applied
conflict resolution that was invisible to tsc, lint and `audit.sh` alike and rendered a
wrong mobile gutter with nothing going red (design §10 v2.12.1). Composition code is the
least reviewed and most integration-shaped code in the whole run.

**Derive the merge-created set from `git show --cc`, then read the body against it.** The
body explains a resolution; only git delimits it. #853 is the worked example of the trap:
its second item names the *error* (`TS2352`, reported on the `as StageEntry` cast at the
call site) where the merge-created thing is the *fix* (`bodyInset: 'self'`) — and that cast
pre-dates the merge in parent `49b28f61`. Grep the body's nouns and you land on a ` +` line
and conclude nothing was invented. The `++` lines are the record.

**Bound the review to that set, and prove the set is complete.** "The composition" is not
the final PR's whole diff. Only files **both** parents touched ever needed a three-way
merge — for #853 that is 9 of the 48 it changed, and replaying those 9 leaves exactly one
file to read; the other 8 are byte-identical to the clean auto-merge and were already
reviewed in their sub-PRs. Run this in the close worktree to get the surface and the proof:

```bash
MERGE=<merge-sha>
P1=$(git log -1 --format=%P $MERGE | awk '{print $1}')
P2=$(git log -1 --format=%P $MERGE | awk '{print $2}')
BASE=$(git merge-base $P1 $P2)

git show --cc $MERGE     # lines prefixed "++" are in NEITHER parent — the review surface

# Proof the set is complete: replay the three-way merge for every file BOTH parents touched.
# git merge-file needs seekable FILES — not blob SHAs, and not process substitution.
D=$(mktemp -d)
comm -12 <(git diff --name-only $BASE $P1 | sort) <(git diff --name-only $BASE $P2 | sort) |
while read -r F; do
  git cat-file blob $P1:"$F"    > "$D/a"
  git cat-file blob $BASE:"$F"  > "$D/o"
  git cat-file blob $P2:"$F"    > "$D/b"
  git cat-file blob $MERGE:"$F" > "$D/m"
  git merge-file -p "$D/a" "$D/o" "$D/b" > "$D/r" 2>/dev/null
  cmp -s "$D/r" "$D/m" || echo "HAND-EDITED: $F"   # any output → read that file too
done
```

A rule that reads as "re-review 48 already-reviewed files" is the shape a run rationalizes
past — the same failure as §6's re-verify. The bounded read takes minutes and covers the
whole class; the unbounded one is what gets skipped.

So gate the consent request on the mechanism, not on intent — **print `/pr-ready` §5's
count for the final PR on the run-report line; `0` → `blocked`, never `ready`,** with
`default: run /code-review <N> <tier> apply on the composition, then re-run /adw-build <slug>`.
The final PR is reviewed through §3.6's driver, so its return carries §5's open-findings lines:
any `open:`, `fetch failed` or `NOT RUN` → `blocked` the same way, with `/pr-ready`'s own default
(§3.6's exception).

**§5's count, not a fresh one.** §5 filters on `(.createdAt // .submittedAt) > "$CODE_TS"`;
an unfiltered `gh pr view --json comments,reviews | length` is a *different, weaker* number
that any comment of any age satisfies — including one this run posted itself. One number,
one owner. The rationalization this closes is specific and sounds correct: *"§3.6 already
ran `/pr-ready`, which ran §5 and returned ≥1."* It did — **for a unit PR**. The final PR is
a different PR and has its own count.

`repo-profile §9` states what `gh pr view --json reviews` is worth in this repo — where
`/code-review` posts an issue comment rather than a GitHub review object, that field reads `0` on
every pipeline PR and keying on it scores every PR unreviewed.

**A red repo status check is a note, not a gate — but it is never silent.** `gh pr checks <N>` may
be red for reasons that are not the code; `repo-profile §9` names any such standing condition and
how to confirm it (`gh pr checks` returns only the rollup and cannot tell you — `gh run view <id>
--json jobs` can). Then name it on the run report: the standing-condition wording **only when the
run actually shows that shape**, else `note  CI red — verify before merge`. #853 merged over a
`FAILURE` rollup with nothing recorded either way, and "red because of the standing condition" and
"red because broken" are indistinguishable at a glance — which is the problem.

## Phase 5 — run report

**First, remove what this run left on disk, and nothing else.** A unit worktree holds 1 to 3 GB
of build output, and an IDE build can leave a cache directory outside the worktree (Xcode does,
one per worktree). No step of the run removed either, so they stayed until the owner ran `/cleanup`.
One Bash call with `timeout` 600000 (it deletes several GB), with the slug, one `--pr` per PR this run opened (the final PR included), and one
`--provisioned` per path on the `Provisioned files` line of `repo-profile §18` (no line, or
`none`: no flag):

```bash
R="$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")"   # the main checkout, wherever the shell is
test -f "$R/.claude/adw/cache/scripts/adw-run-clean.py" || R="$(git rev-parse --show-toplevel)"
python3 "$R/.claude/adw/cache/scripts/adw-run-clean.py" --repo "$R" --slug <slug> --pr <N> --pr <M> --provisioned <path>
```

The script's scope is the names this run gives what it creates, and the run's own state folder
`<git-common-dir>/adw-runs/<slug>/` (adw-core §1), which it deletes and names in a `removed run
state` line: `adw-<slug>-uNN` (Phase 2),
`adw-close-<slug>` (Phase 4), `pr-ready-<slug>-uNN-v<k>` and `pr-ready-<slug>-close-v<k>`
(§3.4's `REF`, `/pr-ready` §4.3) and `pr-<N>` for each `--pr` (review-core §1.1), plus the build
cache each of them that is gone left outside itself (the script knows Xcode's DerivedData). It keeps a
worktree, and prints `kept <name> <why>`, when a process works in it, when its HEAD is on no
remote ref and is no PR's head, when it is a unit or close worktree whose branch has no PR, or
when it holds any change but a provisioned file. A verify worktree is reset first, as
`/pr-ready` §4.3 does. It never uses `--force` and never deletes a branch. Put its last line
and each `kept` line on the run report as `note` lines, verbatim. Any non-zero exit (1: not a
git checkout; 2: a bad flag, or `python3` found no script) → the one note is
`run-clean failed — <the last line it printed>`.

The cleanup runs here, before the owner tests, on purpose: the wait for the owner's test and merge
is the longest idle time of a run, often a night, and other runs fill the disk during it. Work after
the report that needs a worktree the script removed re-creates it first, then provisions it
(`repo-profile §4`). That work is Phase 4's answer commit on a final PR, the §3.8 smoke fix cycle
that follows it, §3.2a's work on the owner's sign-off answer, and a fix the owner asks for after
testing a PR. One Bash call:
`git fetch origin && git branch -f <branch> origin/<branch> && git worktree add "<path>" <branch>`.
If `git branch -f` refuses because another checkout holds the branch (the owner's, to test it), run
`git worktree add --detach "<path>" origin/<branch>` instead and push with `git push origin HEAD:<branch>`.
Take Phase 4's `$CW` and `adw/<slug>` for the close worktree, and Phase 2's `$WT` and unit branch
for a unit. The cost is the provisioning and one cold build. When that work has pushed and
reported the PR's new state, run the cleanup call above again with the same flags, and print its
last line and each `kept` line as `note` lines at the end of that report, not as a second run report: it removes the re-created worktree and the verify and review
worktrees the fix made.

**Then the design pack (§3.2a)**, when `repo-profile §23` Sign-off is `end of run` and a PR of this
intent that the pack covers (one this run built, or one Phase 0 step 7 found open) has a `visual`
row that reads `sign-off pending`: build it as §3.2a says,
and link it from those PRs' bodies. The run report then asks the sign-off (adw-core §7). It is built
after the cleanup on purpose: its images are in the pack directory, which the cleanup does not
touch, and the report is the owner's longest wait.

**Card first (adw-core §10).** When the headers carry `card:`, run §10's connection read again (do not
rely on Phase 0's result: the context may have been compacted since). When the tracker is on, move the
card to `repo-profile §22` `done` when every PR of the run is `merged`, else to `review` if at least one
PR is `ready` or (some PR `merged` and another `blocked`), and post or skip the comment as adw-core
§10's skip rule says. Blocked-only or failed with nothing merged: comment, no move. Then print the report. A `note card` line goes on the
report only for an off tracker or a failed call.

Print the **run report exactly** (adw-core §7): one line per PR, merged → ready → blocked → failed →
unbuilt; `Next:` asks the design sign-off when the pack was built (§3.2a), else names the merge order, or, when every PR merged, `Next: when you test, gh pr list
--state merged --label adw:auto-merged`. The report is the whole message — nothing else is printed, except that second cleanup's `note` lines.
