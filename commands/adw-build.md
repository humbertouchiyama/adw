---
description: "ADW do side: consume approved specs/plans → worktrees → gates → independent verification → PRs → /adw:code-review loop → ready|blocked|failed. An unknown slug routes to /adw:init first. Usage: /adw:build <intent-slug>"
argument-hint: "[<intent-slug>]"
---

# /adw:build — from contract to PR

> **Phase 0 reads [`adw-core.md`](adw-core.md) first** — header schema (§2), chain
> conventions (§5), consent carve-out (§6), run-report and PR-body templates (§7), dispatch tier (§8 —
> binds every `Agent` call this contract makes), the contract source (§9). **It also reads the
> consuming repo's `<profile>` end-to-end**: it holds every repo-specific path,
> branch, gate, trap domain and environment fault this contract cites as `repo-profile §N`, and
> `.claude/commands/*.md` are prompt templates with **no auto-include**, so an unread pointer is a
> rule loaded nowhere. Design rationale and evidence: the design doc `repo-profile §2` names, §4.
>
> **This session never reads `pr-ready.md` or `review-core.md` whole.** §3.4's verify and §3.6's
> review are run by dispatched drivers, and each driver reads them in its own window (a `repo-profile
> §25` review is run by this session, §3.6; its driver still does the rest). Where a step
> of this contract needs one section of `review-core.md` (its §1.2, §4, §9 or §11), it says so, and
> the session reads that section alone, at that step: `grep -n '^##* §<n> ' <plugin>/commands/review-core.md`,
> then Read from that line up to the next heading of the same level. The brief floor (§11) is read
> this way once per run (adw-core §8).
>
> **This file ships in the ADW plugin, not in this repo** (adw-core §9). It is
> repo-agnostic: every value that could differ between repos is in the profile (`<profile>`, adw-core §9).
>
> Orchestration runs in THIS session and cannot be
> delegated wholesale to a subagent — the Workflow tool is main-session-only (design
> §4.9), and cycle counting + worktree creation are the orchestrator's, never a
> subagent's (recorded incident: self-served EnterWorktree branched fresh off origin and
> stranded commits). Implementers, the §3.4 verify driver and the §3.6 review driver are
> subagents; the session runs `sonnet` (adw-core §8).

**This contract is seven files. Read each one when its phase starts, not before.** This file is the
entry: read it whole first. It holds the rules for every phase and the map below. The other six
are in the same folder (`<plugin>/commands/`, §9 of adw-core). At each step the last column names, read
that file in full, unless this session read it already and has not been compacted since. A
citation of `adw-build §<n>` or `adw-build Phase <n>`, here or in any other contract file, means
the section the list below places.

| Sections | File | Read it |
|---|---|---|
| Phase 0, Phase 1, Phase 2 | `adw-build-start.md` | after this file, before Phase 0 step 1 |
| Phase 3: §3 and §3.1 to §3.7 (all but §3.2a, §3.8 and §3.9) | `adw-build-loop.md` | at Phase 0 step 7 when an open PR of the intent goes through §3.7; else at the end of Phase 2, before the first implementer dispatch |
| §3.2a (visual verify, the design sign-off pack) | `adw-build-visual.md` | before the brief of a unit whose spec has a `## Visual scope` table, and before Phase 5 builds the pack; only where `repo-profile §23` exists |
| §3.8 (app smoke) | `adw-build-smoke.md` | before §3.8 runs on a PR; only where `repo-profile §21` exists |
| §3.9 (bug hunt) | `adw-build-hunt.md` | before §3.9 runs on a PR; only where `repo-profile §21` has a `Hunt` row or a spec says `e2e: hunt` |
| Phase 4, Phase 5 | `adw-build-close.md` | when every unit has reached a §3.7 state or stays unbuilt at the spending limit (adw-core §7.3): at Phase 4 for a chain, else at Phase 5 |

Each part file says at its end which file comes next. A run that never meets a condition in the
last column never reads that file.

Where each section is, by the id other files cite it with:

**Phase 0 — resolve the contract** · `adw-build-start.md`

**Phase 1 — scheduling** · `adw-build-start.md`

**Phase 2 — worktree provisioning** · `adw-build-start.md`

**Phase 3 — the per-PR loop** · `adw-build-loop.md`; §3 is its body before §3.1

**§3.1 Implement** · `adw-build-loop.md`

**§3.2 Gates** · `adw-build-loop.md`

**§3.2a Visual verify** · `adw-build-visual.md`

**§3.3 Environment faults** · `adw-build-loop.md`

**§3.4 Verify** · `adw-build-loop.md`

**§3.5 Open the PR** · `adw-build-loop.md`

**§3.6 Review loop** · `adw-build-loop.md`

**§3.7 Terminal states** · `adw-build-loop.md`

**§3.8 App smoke** · `adw-build-smoke.md`

**§3.9 Bug hunt** · `adw-build-hunt.md`

**Phase 4 — chain close** · `adw-build-close.md`

**Phase 5 — run report** · `adw-build-close.md`

**Input:** `$ARGUMENTS` = intent-slug. Empty → list candidate intents by header
(`grep -rl '^intent: ' <specs-dir> <legacy-specs-dir> | xargs grep -h '^intent: ' | sort -u`;
`<specs-dir>` and `<legacy-specs-dir>` are `repo-profile §2`'s values, here and everywhere
below — a repo that declares no legacy root simply drops the second path) and stop.

**Unknown slug → route to `/adw:init`, do not stop.** A first-time user reaches for
`/adw:build` because it is the command that names the thing they want, and stopping with a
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
lands them (adw-core §1), so a `/adw:build` run from a worktree, or a resume after
build committed them to `adw/<slug>-u1`, sees an empty first grep and is NOT a new intent.
Then:

- **Any source non-empty** → the intent exists; continue to Phase 0 as today.
- **All empty, but a candidate slug is a near-match** (the argument is a prefix, suffix or
  edit-distance-1 of one) → print `did you mean <slug>?` and stop. Never init a typo.
- **All empty, no near-match** → print exactly one line —
  `no spec for \`<argument>\` — starting /adw:init first` — and invoke `/adw:init
  <argument>` with the argument verbatim as the intent. Init runs its OWN Phase 0; this
  file's Phase 0 does not run first and its `CONTRACT_SHA` is not pinned here. Where init goes next is init's Phase 5 decision, and
  a clean `approve`, or a gate init's skip test skipped, comes back through Phase 0 by
  the normal route.

**Skill tier (design §4.9):** this loop and every artifact it consumes may reference
plugin skills (`superpowers:*`), tracked commands
(`.claude/commands/*.md`) and tracked skill dirs ONLY. Repo-local symlinked skills
(`.claude/skills/*` → `.agents/`) do not exist in worktrees — do not add such a
reference in a future edit of this contract.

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

**After a compaction, re-read before the next action**, as adw-init's hard rule says, from
`<plugin>/commands/`: this file, the part file of the phase you are in (the map above), the sections it
cites, and adw-core §7. In Phase 3 that is `adw-build-loop.md` whole, plus `adw-build-visual.md`,
`adw-build-smoke.md` or `adw-build-hunt.md` when a PR in flight is at a step they hold. A summary keeps what the run did
and drops what the contract told it to do next. Of the PRs opened after a compaction, 15 of 45 had
no evidence block (§3.4); before one, 6 of 160. Four of the seven runs that compacted mid-run never
read the contract again (2026-09-20 to 10-01). Run state is in the PR bodies (Phase 0 step 7),
never in the summary. The `adw-compact` hook names the files (README, "Install"); without it, this
rule still binds.

**Never:** `git stash` (repo-global, shared across worktrees) · draft PRs (permanently
review-ineligible) · merge into the production branch (`repo-profile §3`) without the owner's
"merge" for that PR, or into the default base without §3.7's merge gate or that word · resolve a sync conflict unattended (one confined to registry
paths is not judgement work: §3.7's registry resolution settles it) · edit a
gate file to get green · let a subagent create its own worktree. Where the consuming repo installed
the `adw-guard` hook (README, "Installing it in a repo"), it denies `git stash`, a typed `gh pr
merge` and a subagent's EnterWorktree for the main session and every subagent alike; the brief floor
still carries the reason. A denied call is never re-shaped to get it through.

**Next: Phase 0.** Once the slug resolves (Input, above), read `adw-build-start.md` from
`<plugin>/commands/`, in full, and run its Phase 0 from step 1.
