---
description: "Shared machinery for /adw:code-review and /spec-review. Read by each skill at its Phase 1 — not invoked directly."
---

# Review Core

Shared machinery for `/adw:code-review` and `/spec-review`. This file is **not a slash command** — it has no arguments and does nothing on its own. Both review skills **Read it at their Phase 1** and follow it (the `port-prototype-pr` → `references/` pattern).

**This file ships in the ADW plugin, not in this repo** (adw-core §9). It is repo-agnostic: every value that could differ between repos is in the consuming repo's profile (`<profile>`, adw-core §9). Every command,
path and gate it needs is declared per-repo in the consuming repo's `<profile>`,
cited below as `repo-profile §N`. Read that file at Phase 1 too — it is not auto-included either.

`.claude/commands/*.md` are prompt templates with **no auto-include**, so the mechanism is an explicit Phase-1 `Read`, not silent transclusion. Each skill quotes the one-line rule for a behavior and links here (`→ review-core §N`) for the detail.

**Section anchors are frozen** — the two skills cite `review-core §1`…`§11` by number. Do not renumber. Add new sections at the end.

| § | Section | Owns |
|---|---|---|
| §1 | Setup & worktree lifecycle | fetch, idempotent worktree, symlink, commit/push convention, cleanup |
| §2 | Phase ledger contract | TaskCreate-per-phase discipline |
| §3 | Adjudication principle | the single apply/escalate/reject decision; §3.1 escalation bar |
| §4 | Smart verification | verification branches on changed layers |
| §5 | Escalation surface | report/terminal gate (default) vs `AskUserQuestion` (opt-in) |
| §6 | Calibration loop | `.agent/review-calibration.md` — the skills learn from overrides |
| §7 | Blast-radius safety stops | union stop-list; when to fall back to comment-only |
| §8 | Local ship policy | commit/push/merge consent; apply≠merge; stage-only default vs declared auto-ship |
| §9 | Refutation pass | attack findings before acting; CONFIRMED/OVERSTATED/REFUTED; gated on the wide path alone — attacks negatives when there is no Blocking |
| §10 | Waiting for dispatched agents | report files + one blocking wait call, for subagents; a top-level session is exempt; a `NOT RUN` agent stops the run |
| §11 | The brief floor | the lines every dispatched brief ends with |

---

## §1 — Setup & worktree lifecycle

Machinery for standing up an isolated review workspace, committing into it, and tearing it down. Both skills run this at Phase 1 (PR mode). **spec-review file mode has no worktree** — reads/edits operate against the current working tree; skip the worktree/symlink/cleanup steps and treat "the worktree" below as "the repo root".

### §1.1 — Worktree (idempotent)

Each skill sets its own `$WT` path (`code-review`: `.claude/worktrees/pr-<N>`; `spec-review`: `.claude/worktrees/spec-review-<N>`).

```bash
git fetch origin <headRefName>
if git worktree list | grep -q "$WT"; then
  git -C "$WT" reset --hard origin/<headRefName>
else
  git worktree add "$WT" origin/<headRefName>
fi
```

All reads/writes **of the review target** (the PR's or spec's own files) use `git -C "$WT"` or absolute paths inside `$WT`. **One exception:** `.agent/review-calibration.md` is shared reviewer state, not part of the reviewed diff — it is read from and written to the **main-repo working tree**, never `$WT` (§6.1). **Never `cd` into the worktree** — `cd` triggers permission prompts and doesn't persist across Bash calls. (A `cd` inside a subshell `( … )` for a verification command is fine — it doesn't persist.)

### §1.2 — Provision the worktree

**`repo-profile §4` owns the exact commands and every trap.** Run them, in the order that file
gives, before any gate. Never improvise this step: in a workspace-style repo a hand-rolled symlink
is the documented way to corrupt the MAIN checkout, and the failure is silent and lands in a
directory nobody looks at.

This block owns provisioning for **every** worktree the review/build contract stands up, including
`/adw:build`'s implementer worktree (Phase 2) and `/adw:pr-ready`'s verify worktree (§4.3) — both point
here rather than carrying a copy.

Two properties hold in every repo, whatever `repo-profile §4` declares:

- **Provisioning runs from the MAIN checkout, never from `$WT`.** `$MAIN` sits on the base branch,
  so a PR that rewrites provisioning never provisions the checkout that grades it. That pin is what
  keeps the provisioning script off `/adw:pr-ready` §4.2's gate-file list; break it and the script
  belongs on that list. Exercising `$WT`'s copy as a *functional test* is fine and often the point —
  just never as the provisioning the gates then run against.
- **Conditional provisioning is setup, not a fix cycle.** `repo-profile §4` lists the diff-triggered
  blocks (a new dependency, a shared-package change). Each fault wears a test-failure disguise —
  an unresolved import reads as if the PR were broken. It is not the PR's defect.

### §1.3 — Commit + push convention (apply modes)

- **Stage exactly the files you touched** — never `git add .` / `git add -A` (worktree may hold stray symlinks or build output).
- **`.agent/review-calibration.md` is never staged alongside review fixes** — it is its own concern (§6).
- Commit with a Conventional-Commit subject and the trailer:
  ```
  Co-Authored-By: Claude Opus 5 (1M context) <noreply@anthropic.com>
  ```
- `git -C "$WT" push origin HEAD:<headRefName>`.
- **Never `--no-verify`.** Pre-commit hook failure → fix the underlying issue, create a **new** commit (do NOT amend).
- Never force-merge, never bypass branch protection. A `--force-with-lease` rejection (parallel session pushed) is a safety stop (§7).

### §1.4 — Cleanup

```bash
if [ -z "$(git -C "$WT" status --porcelain)" ]; then
  git worktree remove "$WT"
else
  echo "WARN: $WT has uncommitted changes; not removing. Inspect manually."
fi
```

Removal failure → warn in terminal, don't block. Never add `--force`: a clean tree does not need it,
and the owner's settings deny it. **File mode: nothing to clean up.**

---

## §2 — Phase ledger contract

**Mandatory for whoever runs the phases.** A skill that dispatches its pipeline into a driver
(code-review Phase 0) creates no ledger in the caller — it runs no phases — and the driver's own
ledger is invisible to the human, so that skill states what carries the result out instead. At
Phase 1, create one `TaskCreate` per phase the skill declares. Mark each `in_progress` before starting, `completed` immediately after. The ledger is the contract that **the run is incomplete until every task is `completed`** — forgetting a phase requires forgetting to update its task, which is visible to the user. Each skill lists its own phase set.

---

## §3 — Adjudication principle

The one cognitive move both skills make on every finding. Named once here; every triage bucket in either skill is a **routing label under this principle**, not a separate philosophy.

> **Every finding is adjudicated to exactly one of:**
> - **apply** — clear engineering answer (a bug, a stale/wrong fact, a convention violation, a security-correct fix, a doc-consistency gap; one correct resolution) → fix it + verify (§4). In review-only mode, surface as a recommended fix — *state the decision*, don't claim it done.
> - **escalate** — a genuine product / UX / business / operational / architectural call the human must own (feature scope, a user-facing tradeoff, a prod-ops action, DB-rollout coordination, a recommended-default flip) → **one plain-language sentence of what must be decided + a recommended default**. Never a raw open question.
> - **reject** — not worth it / already covered / out of scope → a terse reason.
>
> **Default when unsure: escalate a *decision*, reject a *convention/lesson candidate*.** A plain Warning that is neither a genuine decision nor a convention candidate defaults to **apply** when the fix is small and correct, else **reject** — it is never, by itself, an escalation.

**Most findings that first look like "your call" resolve to *apply* once assessed** — only true decisions survive as escalations. Lead every report with what you decided; then list the (usually few) genuine escalations. Do not hand the user a raw list to adjudicate — the judgment is made *here*. **Neither skill presents findings as a chooser/menu** — an `AskUserQuestion` "which should I fix?" or a numbered "pick one" list IS a raw list; adjudicate each finding yourself and surface only genuine escalations via §5.

The bucket names each skill uses (code-review `toFix`/`escalate`/`reject`; spec-review `mechanicalFix`/`proseRewrite` + `escalate`; convention verdicts `Insert`/`Enforce`/`Reject`) are routing labels under this principle. The phrases **"decide-or-escalate pass"**, **"self-assessed 6.2"**, and **"the lesson bar"** all resolve to this single principle by reference.

**This principle does NOT flatten spec-review's apply tiers.** In spec-review, **apply** stays two-tier: *mechanical* fixes land under `apply`; *prose* rewrites land only under `apply-all`. The conservative-by-default asymmetry is spec-review's own (it owns the implementation contract; the reviewer catches drift but doesn't flip a validated default). code-review has no such split — its `apply` fixes both.

### §3.1 — The escalation bar

**Both gates must hold, or it is not an escalation** — decide it yourself (*apply* or *reject*):

1. **Under-determined by the repo.** The answer needs a fact that exists only in the user's head — product intent, business tradeoff, ops timing, a user-facing behavior choice. If CLAUDE.md, the conventions docs, the spec, or the PR body answers it, it is *apply*. "I'd have to go read that doc" is not under-determined; go read it.
2. **Two defensible answers.** Two engineers with full repo knowledge could each *correctly* ship a different one. "I'm not sure which is cleaner" is not two defensible answers — it is one unfinished analysis: finish it, pick, and note the road not taken in the commit body.

Then, on what clears both gates, two resolution rules:

- **Cheap + reversible + you'd defend the default → just do it.** Report under Done with `— say "revert <x>" to undo`. The undo offer *is* the escalation; it costs the user a glance instead of a round-trip. (Applies only when you'd actually defend the default. If you wouldn't, you don't have one — that's a real escalation.)
- **Out of scope → reject, don't escalate.** A better idea for a follow-up is `reject: out of scope — file it`, not a decision handed back.

**Volume is a signal.** Most reviews escalate **zero** findings. More than ~2 almost always means the bar wasn't applied — re-adjudicate before reporting; the excess are `apply`s and `reject`s wearing a question mark. (This never licenses suppressing a `Blocking` finding — §6.6 binds.)

**The tell:** you are about to restate a finding with "should I…?" appended. If anyone who read the diff would answer it the same way, you already know the answer — write the fix, not the question.

**Convention / lesson candidates are a stricter sub-case.** A pattern worth documenting in a standards doc or `.agent/lessons.md` earns **apply** (an `Insert` verdict) only if it clears ALL of: *generic* · *detectable or review-teachable* · *recurrence-likely* · *not already covered* (grep the target doc first) · *worth its weight* · *not pure preference*. Miss one → **reject**, naming the failed criterion. On the fence → **reject** (a missed convention costs one repeated review comment; a bad one silently mis-flags correct code forever). **Learning-doc edits are never auto-applied even in an apply mode** — they steer every future PR/port and need human sign-off; surface `Insert` drafts + a terse `Reject` list for the user to land. (Calibration lines are the one reviewer-side exception — see §6.)

**An `Enforce` verdict is a separate sub-case with its own bar**, not a convention candidate: it adds a check for a rule that is **already written** in a standards or learning doc, so *not already covered* does not apply to it. It earns `Enforce` only if ALL hold: the rule is written · this PR broke it · `repo-profile §17.1` lists no check for it · the check is mechanical (no runtime state, no product intent) and stays green on correct code. Miss one → no verdict. Same sign-off as an `Insert`: never auto-applied.

---

## §4 — Smart verification

Verification **branches on the layers actually changed** (from the skill's scope/classification phase), never a fixed suite. Never emit a fake green.

**`repo-profile §6` is the layer map and `repo-profile §5` is the command for each gate.** Read them;
do not restate either here. `§5` also declares the review-side invocation of any audit-style gate:
a commit-range diff against the PR base for committed work, and a staged-mode run for a remediation
not yet committed — **stage the remediated files before running it**, or the index is empty and the
gate inspects nothing.

Four properties hold in every repo, whatever those sections declare:

- **The map is computed from the diff, never judged.** A gate the diff reaches is not optional
  because it looks unrelated to the change. **Mixed diff** → run every layer present.
- **A gate that inspected nothing is not a pass.** Where a gate can be handed an empty scope,
  `repo-profile §5` states how to opt in explicitly. Reaching for that opt-in to turn a real code
  change green reinstates the exact lie the exit code exists to close.
- Each gate run before a push must pass with **zero errors**. Any failure → safety stop (§7); never
  push partially-passing remediation.
- **A gate `repo-profile §5` marks `[slow]` runs in the independent pass.** `/adw:code-review apply`
  runs every other obligated gate before a push and lists each marked one as skipped
  (`code-review.md` 7a step 2). `/adw:pr-ready` §4's verifier runs the marked gates on every pass. Each
  other runner of this map runs them too: `adw-build` §3.2 names the one role there that leaves them
  to the pass.
- **A gate script runs the gates where `repo-profile §5` names one.** The obligation is computed as
  above (`§6`, the `[slow]` rule). Then every gate runner passes the names of the gates it must run
  to that script, and relays the table the script prints: one row per gate with its exit code, and
  the output tail of each red. The agent does not run the gate commands one by one. No script named
  → the agent runs each `§5` command, as above.
- **Docs-only is a first-class outcome.** A docs/prose/skill-only PR reports
  `verification: N/A — docs-only` and passes; it must never fabricate a green line for gates that
  never ran. `repo-profile §2` declares which paths are non-code, and `§6` declares which layers do
  **not** fall under that exemption despite carrying no compiler.
- **A gate the diff obligated and that could not run is a REPORTED GAP, not a green and not a
  footnote.** Where `repo-profile §6` obligates a gate and the environment cannot run it (no
  daemon, no database, no browser), say which gate, why, and what it covers — in the surface the
  human reads for *decisions*, never in the one they read for *reassurance*. The distinction is not
  cosmetic: an unrun obligated gate filed under "reviewed and green" is the honest report of a real
  gap rendered unreadable by placement, and it has survived three review cycles on one PR that way.
  Each skill states where that line goes in its own output contract.

---

## §5 — Escalation surface

How genuine **escalate** findings (§3) reach the human. Branches on run context, **defaulting to the non-blocking path**.

- **Default** (and whenever the context is unknown) → the **report section / terminal gate** the skills use today (a "Needs your decision" block; a `type '…'` merge gate). Never blocks — safe for async, scheduled, `review-and-merge`, and sub-agent runs.
- **Only on a positive interactive signal** → surface each genuine escalation as an `AskUserQuestion` option set, **recommended default first-listed**. The signal is an **explicit `interactive` flag** the skill parses in its arguments — **never inferred from `apply` / `apply-all`** (those say nothing about whether a human is watching), never guessed from anything else.

**Why opt-in, not inferred.** `AskUserQuestion` **blocks on user input**. In an async / CI / scheduled / sub-agent run it would hang the pipeline forever. There is no reliable interactive-vs-async signal intrinsic to a slash command, so this branch fires **only** on the explicit `interactive` flag; absent it, the run always takes the non-blocking default. When in doubt, non-blocking.

Convention/lesson `Insert` and `Enforce` verdicts and calibration echoes (§6) are **reported, never surfaced as blocking prompts** — they are drafts for the user to land, not decisions gating the run.

---

## §6 — Calibration loop

Make the skills **learn from the user's overrides** instead of re-litigating the same escalation every run. A distinct channel from `.agent/lessons.md` (which records *code* patterns) — this records *review judgment* (how aggressively to escalate a finding class).

### §6.1 — The file

`.agent/review-calibration.md` — append-only, one line per override.

- **Read + write target: the main-repo working tree** (`$MAIN_REPO/.agent/review-calibration.md`) — the **same** path for the triage read (§6.3) and the append; **never `$WT`** (a worktree copy is the stale PR-branch checkout and is force-removed at cleanup §1.4 → the line would be read stale or lost). Resolve the main repo **robustly**, not as `$PWD` (the skill is often invoked from a worktree — CLAUDE.md §8):
  ```bash
  MAIN_REPO=$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")
  ```
  `--git-common-dir` resolves to the **main** repo's `.git` from any linked worktree, so this is correct regardless of cwd. **Quote every expansion** (`"$MAIN_REPO/.agent/review-calibration.md"`) — this repo's path contains a space.
  > **Do NOT parse `git worktree list` with `awk '{print $2}'`.** Field-splitting truncates any path containing a space: a porcelain line like `worktree /Users/…/My Projects/the-repo` yields `/Users/…/My` — a path that does not exist. `$MAIN_REPO` then points nowhere and **§6.3's read silently returns empty**, so the calibration loop no-ops: every recorded line is ignored and the same class is re-escalated forever, with no error to notice. This is not hypothetical — it disabled the loop while two `apply`-direction lines (PR#739, PR#742) sat recorded and unread. If you must parse the porcelain, strip the prefix instead of splitting fields: `git worktree list --porcelain | head -1 | sed 's/^worktree //'`.
- **Its own concern:** never `git add`-ed alongside a review's staged fixes (§1.3). It reaches shared history **only** through the explicit commit gate below.

Line format:
```
<apply|escalate|reject> | <finding class> | <why the boundary should move> | <review ref>
```

### §6.2 — When a line is captured

When the user **overrides an adjudication**:
- reverses / rejects an auto-applied fix → `escalate | <class> | user did not want this auto-applied | <ref>`
- calls an escalation obvious ("just do it") → `apply | <class> | clear answer, stop escalating | <ref>`
- approves / rejects a convention or lesson verdict → tune that bar (`apply`/`reject` on the candidate class).

### §6.3 — Reading it at triage

At the skill's triage phase, **read `$MAIN_REPO/.agent/review-calibration.md`** (the main-repo path from §6.1 — **not** `$WT`, which holds a stale PR-branch copy). When a finding matches a recorded class, **bias the adjudication accordingly** and note `per calibration: …` in the log and report. A recorded line must visibly change the next run's adjudication for that class.

### §6.4 — Capture mode: automatic + echoed

The skill **infers** the override from the user's reply and appends the line **itself** — it does NOT wait for an explicit "remember this". **Every write is echoed in the report** — e.g. `Calibration recorded: apply | 404-vs-403 | 403 is correct, stop asking | PR#661` — so a mis-inferred line is one visible edit the user can delete. **A calibration line is never silently written.**

### §6.5 — Why auto-write is safe here (the sign-off bar, reconciled)

`.agent/lessons.md` and standards docs require human sign-off because they are *team-shipped code patterns* — once merged they steer every future implementation. Calibration is different in kind: it is *reviewer-side judgment*, it never mutates code or standards docs, and it is self-correcting (echoed, one deletable line, carries a review ref). So auto-write automates only the **drafting**, not the **persistence**: the line lands in the working tree automatically + echoed, but — exactly like a lesson — it reaches shared history only under the **explicit commit gate** (the user commits `.agent/review-calibration.md` themselves; the skill never commits it). The human sign-off moves from "author the line" to "confirm the commit"; only the transcription is automated.

### §6.6 — Hard guard (binds always)

An auto-drafted **`apply`-direction** line (escalate→apply, "stop escalating") may bias only **non-blast-radius** classes and **never suppresses a `Blocking` finding** — those always escalate/apply-and-verify regardless of calibration. Auditability alone is not prevention (a skimmed report hides a suppression), so this is a rule, not just a log line. See §7 for blast-radius paths.

**`Blocking` here means `originalSeverity`, not the live `severity`.** Every finding carries
`originalSeverity`, set once when the finding is created and never rewritten; only `severity` moves.
A finding that entered §9's refutation pass as `Blocking` and left it `OVERSTATED → Warning` still
reads `originalSeverity: "Blocking"` and is still protected here. Without that field the two
mechanisms compose into a suppression path — one `OVERSTATED` verdict plus one apply-direction
calibration line disposes of a finding the profile classified as silent data corruption, with each
step defensible alone. This guard is the reason the field exists; a pin stated only in §9 depends on
the same agent recalling §9 at the moment of suppression, a hundred lines later.

---

## §7 — Blast-radius safety stops

The **union** of both skills' high-blast-radius path lists. When applied remediation touched any of these, **fall back to comment-only** — do not push or merge — and document the stop reason in the report. (Each skill imposes the whole union; a path oriented to the other skill is a harmless safety net when this skill never touches it, and a correct stop on the rare occasion it does.)

**Stop and fall back to comment-only when applied remediation touched any path in
`repo-profile §8`.** That section is the per-repo list; it is not restated here. Two entries are
universal and every profile carries them, because they are properties of the pipeline rather than of
the stack:

- **`.claude/commands/*.md`, `.claude/skills/**`, `.claude/*.md`, `.claude/adw/profile/**`,
  `.claude/rules/adw-rules-*.md`** — every future agent run, this file included. The profile entries are what cover the
  profile files themselves (the root glob does not reach a nested folder), the per-repo gate and
  environment-fault contract read at runtime — same blast radius as a command file, and outside this
  list until PR #1175 pushed to it under no stop.
- **`.github/workflows/**` (or the repo's CI definition)** — ships to an environment. No gate reads
  these files, and the two failure modes are releasing broken code and stopping every release, both
  landing after review is over. `/adw:code-review` Phase 3 scores this class **+5**, above every other
  entry; a class argued to be the highest risk in the repo must not be the one that still
  auto-pushes.

The learning docs `repo-profile §2` names are also stops: edits are surfaced for sign-off, never
auto-landed (§3). A review-calibration append is drafting only (§6, auto-write + echo); it is never
included in a review's staged commit and never pushed as part of remediation.

**Also stop (independent of paths touched)** — these stop the *push* (fall back to comment-only), **except** a bullet that says otherwise: CI-failing stops only the *merge* (the remediation still commits + pushes; see 7a's two-tier split):
- Any `Blocking` finding could not be fixed automatically.
- A verification gate failed (§4). **This is the gate that guards the push** — never push remediation that doesn't build/lint/test clean locally.
- Browser verification was required and the skip was **not declared** (an *undeclared* gap). A **declared** inability to run a browser is NOT a stop: apply + unit-verify, then stage or push as the §8 policy dictates, and make human visual QA a **required pre-merge gate** (§8 merge consent) — browser-unavailability gates the merge, never the apply/stage/push.
- **CI checks failing — a *merge* stop, not a push stop.** Remote CI grades the PR's existing head; it says nothing about remediation that passed §4 locally, and the fixes may be what repairs it. Under a declared auto-ship policy (§8), red CI never blocks the commit+push — it blocks the merge gate, and the report's `Next:` line names the failing job.
- `--force-with-lease` rejected (parallel session pushed).

---

## §8 — Local ship policy (commit / push / merge consent)

An apply flag authorizes **editing the worktree**. Whether it also authorizes commit + push is the **local ship policy** (project config / CLAUDE.md / user memory / the invoking instructions / the skill's own declared policy). **Merge is never covered by any apply flag** — it always needs the explicit word (or, for `adw-build` §3.7's merge gate only, an approved `merge   auto` line or an intent the owner started whose gate adw-init Phase 2 skipped, below).

- **Default: stage-only (fail-safe)** — binds any skill that does not declare its own policy. After apply + verify (§4), **stage the touched files and STOP.** The staged diff is the deliverable; the human ships. Surface commit / push / merge via the §5 surface (default: terminal gate; `interactive`: `AskUserQuestion`) and report `Action: applied + staged — awaiting your commit/push/merge consent`; never a fabricated "pushed"/"merged".
  - A generic affirmation ("do it", "go ahead", "yes") is **not** commit/push/merge consent — it authorizes only the single act just named.
- **Declared auto-ship policy** — a skill may declare that its apply flag *is* the commit+push consent, because the user typed a word that names the deliverable ("apply the fixes to the PR"). Then, after verify (§4) passes green: commit + push per §1.3, no gate. **`/adw:code-review` declares this** (code-review.md, `apply` row). **`/spec-review` does not** — it stays stage-only.
  - **Push-consent ≠ merge-consent.** Auto-ship ends at `push`. The §5 merge gate still runs.
  - **§7 still binds.** A blast-radius path or a failed gate falls back to comment-only — an auto-ship policy never overrides a safety stop.
  - **Re-runs push again.** A second `apply` on the same PR is a **new** commit + push (never amend, §1.3) — iterating is expected, not an anomaly.
- **Merge needs explicit merge consent, always:** the word "merge" / "merge it" / "merge #<N>" from the owner (for a PR into the default base, also the owner's quoted word an orchestrator forwards, adw-core §6), or selecting the Merge option under `interactive`. It covers the production branch too, for the PR it names or the one just reported. Nothing weaker counts — not `apply`, not "do it", not "go ahead". One more form, and only for `adw-build` §3.7's merge gate: the owner's `approve` on an `/adw:init` approval surface that printed `merge   auto` (adw-core §6, §7), or the intent the owner started (a typed `/adw:init` line, an `/adw:build` route to init, or an `/adw:dispatch` brief) when adw-init Phase 2's skip test skipped the gate for a `merge: auto` intent. It covers that intent's PRs once the gate passes, and nothing else.

No apply flag ever implies merge. Every Phase-7 commit/push/merge step is read **through this section**.

---

## §9 — Refutation pass (attack the findings before acting on them)

**§3 routes a finding. It never asks whether the finding is true.** That gap has a price in both
directions: a false `Blocking` costs a whole fix-verify-push cycle, and a report the human learns to
discount costs the channel. Adjudication cannot close it — a reviewer re-reading its own claim
agrees with itself.

**When it runs.** Two rows, both computed, never judged:

| Run | Claims attacked |
|---|---|
| the widest review path — for code-review, `panelRan == true` | every positive **and** every negative (below). **Not** conditioned on findings existing |
| code-review `full`, no `since:`, at least one non-audit `Blocking` | the non-audit `Blocking` positives only. A single lane returns no verdict lines or check answers, so it has no negatives to hand over |

The `full` row exists because a false `Blocking` costs a whole fix-verify-push cycle, and `full`
has no other false-positive filter since the third-party plugin and its confidence cutoff were
removed (code-review 4b). A `full` run whose lane returns no `Blocking` is graded exactly as `light`.

**Audit findings are never claims.** An audit-gate failure (code-review 5.1) is deterministic and
has no reachable-input chain to rebuild: a refuter would return `REFUTED`, and the same gate would
red the §4 re-pass anyway. Every other finding — lane, rule-table (5.2), structural (5.3) — is a
claim on every row, because those come from an agent and can be wrong.

> **Why not "only when there is a `Blocking` to attack".** That gate is empty in exactly the case
> this pass exists for. The pass has two jobs — killing false claims *and* finding what the lanes
> missed — and on the run it was written from the second produced **7 of 7** new confirmed defects.
> Cheap lanes returning zero `Blocking` on a very large diff is not evidence the diff is clean; it is
> the original failure reproduced, and a findings-gated refuter goes quiet precisely then. Gate it on
> the path, which is already the expensive tier, not on the lanes having succeeded.

**With no `Blocking` to attack, it attacks the negatives instead** — and they are always present,
because the panel is required to produce them. The claims handed over become: each lane's `VERDICT:`
line, and every structural check a lane returned as `holds` or `not reachable here`. "This is safe"
and "that check does not apply here" are claims like any other, and the same three verdicts apply.
A lane returning `unsafe` / `should not ship as is` / `should be better` **with an empty findings
array** is an internal contradiction and is always attacked first.

**How it runs.** Dispatch **one** `adw-reader` agent (adw-core §8) on the **top tier in `adw-core §8`'s tier table** (two when
`Blocking` > 4, splitting the claims between them), and wait for it by §10 — it runs
inside a driver, which must not poll. Name that tier explicitly in the dispatch —
**never "the strongest available", and never inherit the caller's.** A cheap driver reads
"available" as its own tier and silently removes the one step this contract says must not follow the
cheap-tier policy, which is also the safety net for lane depth that has never been measured. This is the one step in the pipeline that is not checklist work:
it must rebuild a causal chain from code and decide whether it holds, so it does **not** follow the
cheap-tier policy the lanes do. Tier the step, not the pipeline.

> You are a REFUTATION reviewer on PR #<N>. Your cwd is the review worktree at the PR head.
> Base is `<baseRefName>`.
>
> The claims below came from a prior pass. **Your job is not to agree — it is to kill each one.** A
> claim survives only if you can name the exact `file:line`, the exact code path, and a concrete
> reachable input that produces the stated consequence. If any link is missing, guarded elsewhere,
> unreachable, or the consequence is smaller than stated, say so.
>
> For each claim output exactly one of — there is no fourth option:
> - `CONFIRMED` — you reproduced the chain by reading code. Give the `file:line` chain and the input.
> - `OVERSTATED` — the mechanism is real, the consequence smaller. State the real consequence.
> - `REFUTED` — the chain breaks. Name the guard, the line, or why it is unreachable.
>
> Read **whole files**. Read the **tests** — a test that pins the behaviour as intended changes the
> verdict from "bug" to "deliberate, argue it in review". Read the **spec or plan** if one covers
> this surface — a behaviour the spec mandates is a product decision, not a defect, and you must say
> so. Check `git log` / `git show` where history decides it.
>
> CLAIMS — attack every one. Some assert a defect; some assert its absence. Both are claims.
> <for each Blocking finding: `POSITIVE | <file:line> | <the stated consequence, one sentence>`>
> <for each lane verdict: `NEGATIVE | <lane/angle> | verdict "<the verdict line>"`>
> <for each structural check a lane answered `holds` or `not reachable here`:
>    `NEGATIVE | <check name> | <the lane's stated reason>`>

**Hand it the claim, never the argument.** Each claim reaches the refuter as `file:line` plus the
one-sentence consequence — **not** the originating lane's reasoning, evidence chain, confidence or
severity rationale. A refuter given the argument grades the argument; a refuter given a bare claim
has to rebuild the chain itself, which is the only thing that can actually falsify it. This is the
same failure as a lane prompt that contains its own answers: it returns agreement and reads as
verification.

**Polarity: what a verdict MEANS depends on what the claim asserted.** The three words describe what
happened to the chain, not whether the news is good. Read the table by claim type:

| | `CONFIRMED` | `OVERSTATED` | `REFUTED` |
|---|---|---|---|
| **POSITIVE** claim (a defect is asserted) | the defect is real | real, smaller consequence | no defect — the chain breaks |
| **NEGATIVE** claim (safety or non-applicability is asserted) | the assurance holds | the assurance holds only partly — **emit a `Warning`** | **the assurance is false — emit a finding**, at the severity `repo-profile §15` assigns it, `Blocking` if it names a class |

**A refuted NEGATIVE is a discovery, not a coverage note.** Killing a lane's `holds` *is* finding the
violation that lane missed — it must reach `findings[]` and Phase 6's triage like any other finding,
never the report's coverage block. Without this row the polarity inverts silently: the pass does its
most valuable work and files the result where nobody acts on it. The generic "new findings are real
findings" paragraph below is not enough, because a refuted negative does not look new — it looks like
a verdict on something already listed.

**What the verdicts do** (positive claims):

- `REFUTED` → the finding does not reach *apply* and is not carried as a live finding — **but a
  refuted `Blocking` is never silently dropped.** Each one prints in the report as one line:
  `refuted: <file:line> <one-clause claim> — <the named guard, its line, or why it is unreachable>`.
  This contract already states why (§6.6): *"Auditability alone is not prevention (a skimmed report
  hides a suppression), so this is a rule, not just a log line."* A pass that can delete a
  `Blocking` from the human's view on its own authority is a suppression channel, whatever the
  quality of its reasoning. Refuted `Warning`s may stay in the log.
- `OVERSTATED` → **re-severitise first, then adjudicate** (§3). A downgraded `Blocking` takes the
  Warning path for *routing* — but **§6.6 stays bound to the finding's original severity**: a
  finding that entered this pass as `Blocking` can never afterwards be suppressed by an
  apply-direction calibration line, and never bypasses the blast-radius guard. Without that pin the
  two mechanisms compose into a suppression path — one `OVERSTATED` verdict plus one calibration
  line silently disposes of a finding the profile classified as silent data corruption, which is the
  exact outcome §6.6 exists to make impossible. Carry the original severity alongside the new one.
- `CONFIRMED` → proceeds to §3 unchanged, now carrying the refuter's chain as its evidence.

**New findings surfaced during the attack are real findings.** A refuter reading whole files to kill
one claim routinely finds something else; that goes into `findings[]` and is adjudicated normally. It
is not out of scope because nobody asked for it — on the run this section was written from, the
attack killed 5 claims and produced 7 new confirmed defects.

**This pass never suppresses on its own authority.** A `REFUTED` verdict must name the guard, the
line, or the unreachability. "I could not reproduce it" is not a refutation — it is `CONFIRMED` with
weaker evidence, and it stays.

## §10 — Waiting for dispatched agents (subagents only)

**A top-level session — an `interactive` run included — skips this section.** It may end its turn,
and the notification wakes it. You are a subagent if an `Agent` call dispatched you: your first
message is a brief from a caller, not a human. Everything below is for a subagent.

**The `Agent` tool has no foreground mode.** Every dispatch returns `Async agent launched` at once,
and `run_in_background: false` does not change that: the two dispatches that passed it on
Plantoes-app on 2026-09-18 launched async (a stricter harness may reject the parameter instead). Do
not pass it. The result comes back as a hand-back message, and a subagent receives it only
when one of its own tool calls returns. It cannot end its turn to wait, because ending the turn *is*
returning to its caller. Left alone it spins: measured review drivers spent 154–282 turns of
`echo`/`true` on this, 65–77% of their cost (Plantoes-app `docs/adw/run-log.md`, 2026-09-18).

So every dispatcher below the top level — a driver, a verifier, a lane — does this:

1. Once per wave, one Bash call: `OUT="$(mktemp -d)"; echo "$OUT"`. Shell variables do not survive
   between Bash calls, so copy the printed path as a literal into every brief and into the wait
   call. (This `echo` prints a path. It is not a wait.)
2. Every brief ends with: *"As your LAST step, write your complete final report to `<OUT>/<name>.md`
   with the Write tool, then hand back the same text."* `<name>` is unique per agent. Nothing else
   is written into `<OUT>`. Dispatch with `subagent_type: adw-reader` when the agent changes nothing
   (adw-core §8), otherwise `general-purpose`: an `Explore` agent has no `Write` tool, so it writes
   no file.
3. Dispatch the whole wave in one message. Then make **one** Bash call with the tool parameter
   `timeout: 600000`, where `<N>` is the number of agents in the wave. **The deadline lives in the
   command**, so the call returns by itself and leaves nothing running (a call the tool moves to the
   background at its timeout keeps polling, and a subagent's report is held until it exits):
   ```bash
   end=$(( $(date +%s) + 270 )); until [ "$(find "<OUT>" -name '*.md' | wc -l)" -ge <N> ] || [ "$(date +%s)" -ge "$end" ]; do sleep 5; done; ls "<OUT>"
   ```
   Then Read each file. The file is the result; the hand-back carries the same text.
   **270 s, not 570.** A subagent's prompt cache lives 5 minutes, and a wait that returns after it
   expired pays to write the whole window again. Measured on 1,868 waits (2026-09-20 to 10-01): a
   wait over 6 minutes lost the cache 294 times of 297, a wait under 5 minutes 8 times of 1,571.
   Those re-writes were 13% of the spend of the runs measured.
4. Hand-backs queue while a call runs and reach you when it returns. If the call returns with fewer
   than `<N>` files, an agent whose hand-back arrived has reported: use it as that agent's result and
   stop waiting for its file. If some agent has neither a file nor a hand-back, issue the call
   again, with `<N>` cut to the files already present plus the agents that still have neither.
   Re-issue it at most 4 times: 5 calls, about 22 minutes. After the fifth miss, use what you have
   and record each agent with neither as `NOT RUN — no report after 22 min`.
   **The verifier is the exception to the 22 minutes.** Its gates can legitimately run ~90 minutes
   (`adw-build-loop.md` §3 sizes its single-phase ceiling at 4 hours). A verifier wave re-issues the call
   until its file or hand-back arrives, at most 54 calls; only then is it
   `NOT RUN — no report after 4 h`.
5. **A `NOT RUN` agent stops the run.** An agent recorded `NOT RUN`, or one whose hand-back is an
   error and not a report, never counts as "no findings". Do not triage, apply, push, post a comment
   or print a merge invite. Return only `REVIEW NOT COMPLETE — <agent> NOT RUN — <why: no report
   after <time>, an error, or findings block unparseable>`, then the reports the other agents did
   return. Print no `clean`, `no issues` or `ready`
   anywhere in it.

Never wait with `echo`, `true`, a bare `sleep` or `Monitor`.

## §11 — The brief floor (every brief, pasted)

Every brief a session or a subagent writes for another agent ends with the lines below, pasted as
they are. A dispatched agent has only its brief: each line is a rule that subagents broke in the
2,686 subagent transcripts of 2026-09-20 to 10-01, and none of them was in a brief.

> - Never `git stash`. It is shared by every worktree of this repo.
> - Never print, echo or paste a credential: an API key, a token, a password, a value from an env
>   file. Not in a command, not in a report, not in a PR. Name the variable.
> - Wait only with `review-core.md` §10's one blocking call. Never `sleep <n>; cat <file>`. Never
>   write a lock file or a lock script: when a gate must not run beside another, your caller
>   orders the runs.
> - Shell: quote every glob (`--include='<glob>'`). Write `"${B}:path"`, never `$B:path`. Never print
>   a line that starts with `=`. Do not call `timeout`. Give the Read tool the raw path, with no
>   backslash before a space.
> - Output that ends in a truncation notice (`+N more`, `see remaining`) is incomplete. Get the
>   rest the way the notice says before you conclude anything from it.

Counts behind each line: 11 `git stash` commands in 7 sessions; a tracker key and part of a service
key printed in two transcripts; 30 blocked `sleep N; cat` polls; 581 commands on hand-written gate
locks, which cost one run four permission denials and another a three-hour stall; about 250 shell
errors of the four kinds named; 1,211 truncated results.
