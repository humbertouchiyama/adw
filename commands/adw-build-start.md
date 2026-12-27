---
description: "Part of /adw:build: Phase 0 to 2. Read when adw-build.md says; not invoked directly."
---

# /adw:build — Phase 0 to 2: contract, schedule, worktrees

> Part of the `/adw:build` contract; `adw-build.md` is its entry and its section map says when to read
> this file. Bare `§N` and `Phase N` here mean that contract's sections, whichever file holds them.

## Phase 0 — resolve the contract

1. `git fetch origin` — every diff-scoped step below breaks silently on stale refs.

   **Pin the contract.** The plugin is already installed (adw-core §9), so there is nothing to check —
   only something to record:
   ```bash
   CONTRACT_SHA=$(python3 "<plugin>/scripts/adw-contract.py" sha)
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
   units but not all (or with differing values, or a value other than `auto` or `hold`), an
   `e2e:` present on some units but not all (or with differing values, a value other than `walk` or
   `hunt`, or twice in one header), a
   `merge: auto` whose base is the production branch (`repo-profile §3`), or a `shape: port` unit
   whose depth is not D1, that shares a PR or sub-PR with another unit, or whose repo profile
   has no complete §20 (adw-core §2), or a `card:` present on some units but not all (or with
   differing values) → refuse the whole
   run, print what to fix, stop. No partial builds on a broken manifest.
5. **Base resolution:** `INTENT_BASE` = the intent's `base:` header value, default
   `repo-profile §3`'s default base; `git ls-remote --heads origin <INTENT_BASE>` must return it,
   else refuse. From here every `origin/<default base>` in this contract (all its files) — **and every bare mention of
   it as a branch point or PR base** — means `origin/<INTENT_BASE>`: chain open, unit branches,
   PR bases, stale-base checks, resume enumeration, final-PR target, and the
   default-base fallback of §3.4's audit anchor. §3.4's `<BASE>` is a DIFFERENT,
   per-PR-type placeholder — a sub-PR still audits against `adw/<slug>`; do not conflate
   the two names. EXCEPT the consent boundary
   (adw-core §6: PRs targeting the default base, the production branch, OR the intent's base
   branch all need the human), which always mean the literal branches: a PR into the intent's
   base or the default base may merge only when the intent's specs say `merge: auto` and §3.7's
   merge gate passes, and a PR into the production branch only on the owner's "merge" for it. Non-default `INTENT_BASE`
   prints on the run report `note` row. Three straight runs needed a non-default base; run-5
   abandoned `/adw:build` for want of it — design v2.8.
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
   standalone `/adw:code-review apply` has no ADW cycle to name), so its commit count is an
   **upper bound** — several commits sharing one cycle is allowed, and only a tripwire.
   The authoritative count is the **prior session's own evidence block**, which §3.4 wrote
   into the PR body and adw-core §7.2 keeps fetchable forever:
   ```bash
   gh pr view <N> --json body --jq '.body' \
     | sed -n 's/.*cycles .*· review \([0-9]*\)\/.*/\1/p' | head -1   # empty ⇒ no block
   ```
   **Not the PR's review submissions — there are none to count.** `/adw:code-review` reports via
   `gh pr comment`, so `.reviews` is empty on every adw PR and a count of it reads `0` on a
   unit that has spent both cycles. §3.6's fetch is a different quantity in a different
   place: an existence *floor* dated against the code head, plus a grade of every `[Blocking]` a
   review lists under `🔧 To fix` (`/adw:pr-ready` §5), and it runs
   later in this session's per-unit loop — at resume nothing has read it yet.
   No block (a PR predating §3.4's block, or a run that died before 3.5) → fall back to the
   `fix(review):` commit count as the upper bound and carry a `note` saying which was used.
   Never fail a unit on the commit count alone.

   **The `origin/` ref, never the local one** —
   `/adw:cleanup` deletes local unit branches whose PR merged or whose upstream is `[gone]`, and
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
   facts, in `adw-build.md`): do not duplicate it. §3.7 is in `adw-build-loop.md`: read that file in
   full before the first such PR goes through §3.7, unless this session read it already and has not
   been compacted since. A run that builds no unit reads it here or nowhere. A `ready` one with a `verified` row equal to its head, or a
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
  Either way, one Bash call before the first unit: `python3 "<plugin>/scripts/adw-spend.py" start --slug <slug> --t0 <T0> --built <units that already have a PR>`
  (adw-core §7.3). When a compaction dropped T0, pass `$(date +%s)`: a session already recorded keeps its first stamp.
  Any mid-run halt for an owner answer stamps its own T1/T2 pair into the gate total.
- **Halt only where §6 binds, and batch what you halt for.** The run stops for exactly two
  things: a merge outside adw-core §6's consent carve-out, and an escalation the owner alone
  can settle (§3.6 → `blocked`). **In a chain neither one stops the run before the final PR:**
  a sub-PR merge is inside the carve-out and is never asked about, and a `blocked` sub-PR is
  merged as a carried block and answered on the final PR (adw-core §6, §3.7). The spending limit holds no one either: it lets no new
  unit start, and the run goes to its report and asks there (adw-core §7.3). §3.2a's design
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
  verify driver or a 3.6 driver while another unit's implementer, verifier or driver is still running
  gates. A §3.8 smoke relay counts as a gate-running agent here:
  its runner builds the app. So does a §3.9 hunt relay, and so does a §3.8 smoke fix agent or a §3.9 hunt fix agent: each runs the gates. Where §10 says the gates isolate themselves per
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
# Per-repo dependency + env provisioning. `<profile>` §4 owns the exact
# commands and the traps. Never improvise this step: a hand-rolled symlink is the
# documented way to corrupt the MAIN checkout.
```

Conditional provisioning — these are setup, not fix cycles:
- every diff-triggered block `repo-profile §4` declares, per `review-core.md` §1.2, which owns
  them for every worktree this contract stands up. One copy; do not restate. Read that section
  alone before the first worktree of the run (the entry file says how);
- stale-base check at unit start: independent units
  `git merge-base --is-ancestor origin/<INTENT_BASE> HEAD`; sub-PR units
  `git merge-base --is-ancestor origin/adw/<slug> HEAD` (origin ref; load-bearing on
  resume with a leftover unit branch — the branched-far-behind incident class).

**Next: Phase 3.** Once the first unit's worktree is provisioned, read `adw-build-loop.md` from
`<plugin>/commands/`, in full, before its first implementer dispatch (§3.1), unless this session read it
already and has not been compacted since. Phase 2 runs again for each later unit, from this file.
