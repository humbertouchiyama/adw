---
description: "ADW entry point: intent (or a Trello/Linear card ref) → triage → human-approved unit cut → per-unit specs/plans → builds them. `approve` at the gate runs /adw:build in the same session; `specs only` stops after the specs. Usage: /adw:init [--hold] [--e2e] [--followup <slug>] [--design <path-or-url>] [--force-closed] <intent | card ref>"
argument-hint: "[--hold] [--e2e] [--followup <slug>] [--design <path-or-url>] [--force-closed] <intent | card ref>"
---

# /adw:init — from intent to contract, and on into the build

> **Phase 0 reads [`adw-core.md`](adw-core.md) first** — artifact paths (§1), spec-header
> schema (§2), depth ladder (§3), packaging rules (§4), approval-surface and handoff templates (§7), dispatch tier
> (§8 — binds every `Agent` call this file makes, the critical passes included), the contract
> source (§9). **Then the consuming repo's `<profile>`**, which holds every repo-specific
> path, branch, gate and trap domain this file cites as `repo-profile §N`. Design rationale: the
> design doc `repo-profile §2` names, §3. This file owns only the init-specific flow.
> Phase 0 also records the session's own tier as `ORCH_TIER` (adw-core §8 — read from this
> session's system prompt); above sonnet it prints on the approval surface as a `⚠` line and
> `/adw:build` carries it into every PR body.
>
> **This file ships in the ADW plugin, not in this repo** (adw-core §9). It is
> repo-agnostic: every value that could differ between repos is in the profile (`<profile>`, adw-core §9).

**Input:** `$ARGUMENTS` — the intent: free text, a bug list, a report excerpt, a Trello
ref or Linear issue ref (alone, it is read and becomes the intent: adw-core §10 Intake). Empty → ask for the intent and stop. Leading flags, in any order, are not intent text: strip
them before anything reads the intent.

- `--hold` → the intent gets `merge: hold` (adw-core §2) whatever triage proposes: the
  orchestrator applies it to triage's proposal before the first render, and the surface prints
  `merge   hold — --hold`.
- `--e2e` → the intent gets `e2e: hunt` (adw-core §2) whatever triage proposes, applied like `--hold`
  before the first render: the surface prints `e2e     hunt — --e2e`. In a repo whose `repo-profile
  §21` has no `Hunt` row it prints `e2e     hunt — this repo cannot hunt yet; the PR will wait for
  you`, and the spec headers still carry `e2e: hunt`.
- `--design <path-or-url>` (repeatable) → a design for the intent, card or free text (adw-core §10 Intake, step 4).
- `--force-closed` → run a card intent whose card is Done or Canceled (adw-core §10 Intake, step 2). With no card intent, drop it and print `⚠ --force-closed: no card intent — ignored`.
- `--followup <slug>` → a small follow-up to a merged intent (adw-core §1.1). `<slug>` must name a
  merged intent: a kebab-case slug, at least one adw PR of it merged into the default base
  (`repo-profile §3`), none open, and no unbuilt spec of it in the main tree. The four counts must
  read `1`, at least `1`, `0`, `0`:

  ```bash
  # <slug> literal; <default base> is repo-profile §3's value, <specs-dir> and <legacy-specs-dir> are §2's
  git fetch -q origin
  printf '%s\n' '<slug>' | grep -cE '^[a-z0-9]+(-[a-z0-9]+)*$'
  gh pr list --state merged --base <default base> --limit 5000 --json headRefName --jq '.[].headRefName' | grep -cE '^adw/<slug>(-u[0-9][0-9+u]*)?$'
  gh pr list --state open --limit 5000 --json headRefName --jq '.[].headRefName' | grep -cE '^adw/<slug>(-u[0-9][0-9+u]*)?$'
  git status --porcelain <specs-dir> <legacy-specs-dir> | grep '^??' | grep -cE -- '[0-9]{4}-[0-9]{2}-[0-9]{2}-<slug>(/|\.md$)'
  ```

  Any count wrong → drop the flag (`<slug>` is not intent text either), print `⚠ --followup
  <slug>: not a merged intent — the gate stays` on the approval surface, and run as a plain intent,
  Phase 0.5 included. An intent that merged into another base, or still has an open PR or an unbuilt
  spec, is live: it is extended, not followed up. Otherwise mint the intent's slug with this block,
  in one Bash call, and use the name it prints:

  ```bash
  # <slug> literal; <default base> is repo-profile §3's value, <specs-dir> and <legacy-specs-dir> are §2's
  max=$( { { gh pr list --state all --limit 5000 --json headRefName --jq '.[].headRefName'
             git ls-remote --heads origin 'adw/*' | sed 's|.*refs/heads/||'; } \
             | sed -nE 's#^adw/<slug>-f([0-9]+)(-u[0-9][0-9+u]*)?$#\1#p'
           { git ls-tree --name-only origin/<default base> -- <specs-dir>/ <legacy-specs-dir>/
             ls <specs-dir> <legacy-specs-dir>; } 2>/dev/null | sed 's|.*/||' \
             | sed -nE 's#^[0-9]{4}-[0-9]{2}-[0-9]{2}-<slug>-f([0-9]+)(\.md)?$#\1#p'; } | sort -n | tail -1 )
  R="$(git rev-parse --path-format=absolute --git-common-dir)/adw-followups"; mkdir -p "$R"
  k=$(( ${max:-0} + 1 )); until mkdir "$R/<slug>-f$k" 2>/dev/null; do k=$((k + 1)); done
  echo "<slug>-f$k"
  ```

  `<k>` is one more than the highest `-f<k>` of `<slug>` among PR branches, remote branches and spec
  names, on origin and in the main tree. The `mkdir` reserves the number, so two follow-ups started
  at once never share one; a reserved number a run abandons is skipped, not reused. The weekly
  reader finds a merged PR that got a follow-up by that suffix, so a follow-up slug is never minted
  any other way. Phase 0.5 skips its live-intent search, triage gets the follow-up paragraph with
  the merged specs (Phase 1), and Phase 2 decides whether the gate is skipped.

**Hard rules**
- **Phases 0–5 are documents only.** No code edits, no branches, no worktrees — every
  phase in this file runs in the main tree, where all skills exist. **This rule ends at
  Phase 5 step 3**, which hands control to `/adw:build`; that file owns branches,
  worktrees and code, under its own rules. The boundary is the handoff, not the end of
  the session — do not read this rule as a reason to stop there. (It is stated this way
  because the v2.15 contract said "documents only" at the top and "continue into build"
  at the bottom, and the top won every time.)
- Nothing expensive runs before the human approves the cut (triage and the decide
  pass, one call at the first render plus one per `re-cut` or `new intent`, are the only pre-gate
  dispatches) — the
  per-unit fan-out can
  cost more than the implementation it produces; burning it on a mis-cut is the failure
  the gate exists to prevent. Since v2.16 the same approval also releases the build, so
  the cut is the only gate in front of the whole run: everything the human might act on
  is a `QN` or a `⚠` line, never `fyi` (adw-core §7). **So when nothing on the surface needs the owner,
  nothing waits:** Phase 2's skip test skips the gate, the surface still prints, and the intent
  the owner started is the approval.
- **After a compaction, re-read before the next action.** A context that opens with a summary has
  lost this file's text. Read again, from `<plugin>/commands/`, the phase you are in (from its
  `## Phase` heading) and adw-core §7, and the frozen proposal file when one exists (Phase 2). The
  `adw-compact` hook names them (README, "Install"); without it, this rule still binds. A summary
  line that conflicts with those files loses.
- Skill references allowed in produced artifacts and dispatched prompts: plugin skills
  (`superpowers:*`) and tracked commands only. Repo-local symlinked skills
  (`.claude/skills/*` → `.agents/`) are absent in worktrees — a spec or plan that
  references one hands `/adw:build` an unresolvable dependency.
- Specs/plans stay UNCOMMITTED in the main tree — `/adw:build` lands each unit's spec
  (and its plan file, D3 only) inside that unit's PR and then deletes the main-tree originals (adw-core §1,
  adw-build §3.1); init never commits them, and nothing lingers after a run.

## Phase 0.5 — new intent or extension? (before any dispatch)

**Intake first (adw-core §10 Intake), only when the whole intent text is one card ref.** Run it before
anything below. It reads the card once, builds the intent text, and keeps the ref it parsed. Every
step below, the live-intent search included, uses the built text, and Phase 3 writes the kept ref
as the `card:` (the built text need not hold it). Intake stops the run on its own refusals; a run
it let through skips the connection read below, because Intake already made it.

**Pin the contract first:** `CONTRACT_SHA=$(python3 "<plugin>/scripts/adw-contract.py" sha)` — the plugin
is already installed (adw-core §9). Substitute the value as a literal; it goes on the handoff and,
after `approve` or a skipped gate (Phase 2), is the value `/adw:build` carries. There is nothing to check.

**A `--followup` that passed Input's checks skips the rest of this phase:** the flag named the
intent, and a merged intent is not live.

**Then look for a live intent this belongs to** (adw-core §1.1) — the owner arrives with
"three more bugs I found testing", not with a slug, so detection is the pipeline's job:

```bash
# <specs-dir> and <legacy-specs-dir> are repo-profile §2's values
git status --porcelain <specs-dir> <legacy-specs-dir> | grep '^??'   # UNBUILT specs = in-flight
ls -d <specs-dir>/????-??-??-*/ <legacy-specs-dir>/????-??-??-*/ 2>/dev/null   # both roots
gh pr list --state all --limit 60 --json number,title,headRefName,state,baseRefName \
  --search "adw in:title"                                            # candidate slugs only
```

An intent is **live** while any adw PR for its slug is open, its spec folder still holds
untracked unit specs, or a **non-default** `base:` is unmerged (adw-core §1.1 — a merged
folder returns tracked at the next `git pull`, and the default base is never merged, so neither
bare existence nor a default base ever expires). For each live intent, compare its surface
against the new issues — same files (a registry path alone is not a match, adw-core §4.1), same
feature directory, same base. On a match, resolve
prior state before triage:

- **unit ids**: every id ever used, parsed from PR titles (`[adw <slug> u2+u3]`) plus any
  spec files present — re-enumerate for the matched slug with adw-core §5 resume's query,
  never off the capped `--search` listing above (it sorts by best match, so truncation is
  arbitrary; a low `max` reuses an id and breaks resume). New units start at `max + 1`.
- **`base:`** and packaging topology: from the specs (main tree, else
  `git show origin/<base>:<spec path>` — merged units' specs live in their merged PRs).
- **per-unit state**: merged · open PR (`#NNN`) · unbuilt. An open unit's spec is on its
  own branch only — `git show origin/adw/<slug>-uNN:<spec path>` (adw-core §1.1).
- **spec folder**: the existing dated folder — recover its name from **both roots**
  (`repo-profile §2`), and remember which one answered: an intent born before the artifact-root
  cutover keeps its legacy path for life (adw-core §1).
  ```bash
  for root in <specs-dir> <legacy-specs-dir>; do
    root=${root%/}
    git ls-tree -d --name-only "origin/<base>:$root" 2>/dev/null \
      | grep -E -- '^[0-9]{4}-[0-9]{2}-[0-9]{2}-<slug>$' | sed "s|^|$root/|"
  done
  ```
  Anchor the date — a bare `-<slug>$` also matches `<date>-<other>-<slug>`. `2>/dev/null`
  because `ls-tree` errors on a root that does not exist in that commit, which is the normal
  case for one of the two. **Zero hits and the folder is not in the main tree → it is a new
  intent, not an extension.** Two hits across the two roots is the same refusal as two dated
  folders in one root (adw-core §1.1): one slug lives in exactly one root. A flat-born intent
  has no folder: create one at its BIRTH date, **under the root that intent already uses**, and
  leave the flat spec in place. NEVER mint a second dated folder for one slug.

**Then the card (adw-core §10), only when the intent text names one.** Parse the ref here, and read nothing yet (Intake, above, already read it when the whole text was one ref).
Phase 3 starts by settling which ref the headers carry: a new intent takes the ref it parsed (the one Intake kept, for a card intent), an
extension takes the `card:` its existing specs carry (none if they carry none), and a different ref in
the new text is ignored with §10's `⚠ card <ref>: the intent has its own card` line. Then run §10's
connection read once on that ref and print its `⚠` line if it fails (skipped when Intake ran). The ref goes into every header
whether or not the tracker is connected: the header is a fact about the intent, and build checks the
connection again.

Extension is **proposed at the approval surface, never assumed** — the `extends` line states it and the verb
menu still governs: Phase 2's skip test never skips the gate in extend mode. A
different `base:`, or a different subject, is a new intent: say so in
one `fyi` line and cut fresh. When nothing matches, this phase is silent.

## Phase 0.7 — the ask rule (one prompt, at the approval surface)

Stamp **T0** here (`date +%s`, adw-core §7.1) — before the dispatch, so triage and the decide pass
count as machine time.

**The ask rule** — triage (Phase 1) and every decide pass (Phase 2) use it. A question goes to the owner
only when BOTH hold: (a) the answer needs knowledge only the owner has — goals, users, priorities,
scope, what "done" means — and the repo cannot settle it; (b) a reasonable owner could reject the
default. **Also `ask`, whatever (a) and (b) say:** the answer changes money, data or a public
contract, is hard to reverse, is the `base:` branch, reaches production, sends anything to people or
systems beyond the owner's repos and CI, or spends over $10 or an unknown amount (on a service it buys: the surface's
`cost` line, the run's own model use, never counts). Everything else is decided, with a reason.
A question about how to build it is never `ask`: which approach, which file, which library, whether
a refactor is in scope. Three worked pairs, examples of the rule (not measured cases), pasted with it
wherever the rule is pasted:

- `Refund the unused days when a seat is removed mid-month? default: no` → `ask` — it changes money,
  whatever (a) and (b) say.
- `Put the new export behind the existing CSV button, or a new menu item? default: the CSV button` →
  `decided: the CSV button — how to build it; the repo already routes exports there`.
- `Show the new error banner in the same red as the other banners? default: yes` → `decided: yes —
  no reasonable owner rejects matching the existing banners`.

Owner-reported, not measured: about 30% of gate questions went back because the run could
decide them better, and about 12% because the default was obvious — (a) catches the first, (b) the second.

There is no question round before triage. Triage lists the questions that pass this rule (Phase 1, item 6),
the decide pass settles the ones the run can settle (Phase 2), and the owner sees the rest once, on the
approval surface, with `approve`.

## Phase 1 — triage (one cheap agent)

**T0** was stamped in Phase 0.7. T1/T2 bracket the Phase 2 gate. **T3 is stamped at each `⏱ run` print, not
once per run** — on a chained `approve` the handoff's `⏱ run` is a PARTIAL (init only) and
the build's run report stamps its own T3 over the same continuing series (adw-core §7.1).
Only `specs only` makes the handoff's T3 the run's last.

Dispatch ONE read-only subagent (`subagent_type: Explore`; it must not write) with **`model:
sonnet`** — "cheap triage" is contract, not vibes: an unpinned dispatch inherits the
session's most expensive tier (run-1 spent 10.5 min of top-tier triage on a one-unit cut):

> Read the design doc named in `<profile>` §2, its §3.1–§3.2, and
> `<plugin>/commands/adw-core.md` §2–§4 (`<plugin>` written out as an absolute path). The
> plugin's contract is pinned for this run: do not update it. Read the profile files (`<profile>`: the paths listed here, written out from the `profile` lines you were given) first.
> Intent: `<intent verbatim>` (plus `designs:` — the list, one path or URL per line — when the intent has one). Explore the repo read-only. Propose:
> 1. the unit cut per §3.1 — vertical by behaviour; a layer cut only when one layer
>    contains the entire behaviour; the rule is symmetric (merge freely — five copy fixes
>    are one unit); sweep-shaped work may legitimately be ONE unit;
> 2. a depth per unit (D1–D3 per adw-core §3). When `<profile>` has a complete §20 (adw-core §2), cut
>    visual parity apart from behaviour and propose `shape: port` for the render-only units
>    (adw-core §3 Port shape) — an exception to item 1's vertical cut;
> 3. packaging per adw-core §4, with `after` edges — remember: a unit that reads another
>    unit's output is NOT independent, no matter how disjoint the file lists look. A port unit
>    never shares a PR or sub-PR (adw-core §3). List each unit's expected files, with its count of
>    production files. Classify every overlapping pair as registry or semantic by adw-core §4.1's
>    three steps (registry paths are `<profile>` §24's; none there → every overlap is
>    semantic; unsure → semantic). A registry overlap adds no `after` edge and is no reason to
>    share a PR; two units it would leave as independent PRs go on one chain level. Units that
>    share new code are ONE unit, not a chain; past adw-core §4.2's size guard, split it at its
>    seam: a producer unit, and consumer units that each take `after: [<producer>]`;
> 4. a `verify` COMMAND per unit (adw-core §2 rules — never a prose sentence);
> 5. spec criteria covered by no unit — mandatory, print `none` explicitly if none;
> 6. **three separate lists, split by you, not by the renderer** — questions, hazards, fyi.
>    A **question** is anything the owner must ANSWER (each becomes a numbered `QN` at the
>    approval surface, adw-core §7) and ships with a recommended default and its consequence in one
>    clause; check the repo before you list one — a question the code answers is not one, and
>    a question about how to build it is never one. The ask rule: <Phase 0.7's ask rule and its three worked pairs, pasted>; a
>    "confirm X before …" item is a question, never a hazard and never fyi. A **hazard**
>    is anything the owner might act on without being asked: files shared between units (a
>    registry overlap is fyi, not a hazard: it is settled at the merge),
>    scope=future / fan-out hazards, gate-visibility gaps, uncharted territory — these
>    become `⚠` lines and are the ONE thing that always prints, because the approval
>    surface is brief by default and `approve` builds (adw-core §7). Everything else is
>    **fyi**: decisions you already took with their default applied, underspecification
>    read-ins, boundary calls. When a line could be a hazard or fyi, it is a hazard;
> 7. gate coverage — for each unit, name the trustworthy gate that can see its
>    correctness (integration test, e2e spec, tsc/grep proof); a unit with none gets a
>    `⚠ no trustworthy gate sees <uN>` line, exactly that text (a unit with only a partial gate, for example compile-only, gets a differently worded `⚠` line instead) (design §2.2: rollout is scoped by gate coverage — the approval surface is
>    where the human decides that targeting, and they cannot decide it from a line the
>    brief surface hides);
> 8. depth rationale — one line per unit (`why-<word>`, the §3 depth word), naming which
>    D1 criteria (adw-core §3) hold or fail (a port unit: `why-port`, naming the trap-domain check
>    and §20's port surface instead). A single-unit intent meeting every D1
>    criterion is proposed `express` (D0) when D0 is active (adw-core §3 status line) —
>    then include the draft
>    flat spec (header + body per adw-core §2, its acceptance criteria numbered `AC 1`, `AC 2`, …) in the proposal itself; its code
>    snippets follow the repo comment rule (`repo-profile §2`): one terse line + spec ref,
>    never a multi-line rationale comment (D0 skips the fan-out, so this is the
>    draft's only exposure to that rule);
> 9. base — when the intent names or requires a branch other than the default
>    (`repo-profile §3`) — a feature/release/chain branch the broken code only exists on —
>    propose `base: <branch>`
>    (adw-core §2) after confirming it exists on origin; when the right base is itself
>    doubtful (e.g. forking off another intent's still-open chain), return it as a
>    question, not a `⚠` or `fyi` line. Beside it, propose `merge:` (adw-core §2):
>    `merge: auto` when the base is the default base and `repo-profile §3`'s `auto-merge
>    default` row says `on`, else `merge: hold` (no row is `hold`). One clause why.
>    Then, only when `repo-profile §21` has a `Hunt` row, propose the e2e level (adw-core §2):
>    `e2e: hunt` when the intent touches login or permissions, money, how data is written or
>    deleted, or is a chain that changes several screens; else `walk`. One clause why.
> Return the structured proposal, nothing else.

**Extend mode appends this to the prompt** (Phase 0.5 matched a live intent) — without it
the triage re-diagnoses shipped code and mints blind neighbours:

> You are EXTENDING intent `<slug>`, not starting one. Prior units: `<id → title → state
> (merged | open #NNN | unbuilt)>`. Their specs: `<paths — main tree for unbuilt,
> `git show origin/<base>:<path>` for merged, `git show origin/adw/<slug>-uNN:<path>` for
> open ones>`. Read them before proposing anything.
> `base:` is fixed at `<branch>`; new unit ids start at `u<max+1>`. Classify EACH new
> issue before cutting:
> (a) regression in a MERGED unit → new unit whose spec cites it and states what the
> original missed; (b) inside an UNBUILT unit's scope → do NOT mint a unit, return
> `amend: uNN` with the delta (that unit's spec gets revised — one fewer PR);
> (c) inside an OPEN-PR unit's scope → new unit with `after: [uNN]`; that PR is the
> owner's and is never amended by this run; (d) genuinely new → new unit.
> A unit's scope is its semantic overlap (adw-core §4.1): an issue that shares only registry
> paths with a prior unit is (d), with no `after` on that unit.
> Also report any semantic dependency between a new unit and an unbuilt/open prior unit —
> shared file (a registry path alone is not one), shared query, one's design assuming the
> other's absence. That class is invisible to every gate and is the whole reason extension
> beats a fresh slug.

**Follow-up mode appends this to the prompt** (a `--followup` that passed Input's checks), with the merged intent's
spec paths from `git ls-tree -r --name-only origin/<default base> -- <specs-dir> <legacy-specs-dir> |
grep -E -- '/[0-9]{4}-[0-9]{2}-[0-9]{2}-<slug>(/|\.md$)'` (`<default base>` is `repo-profile §3`'s;
Input checked that the intent merged there):

> This is a FOLLOW-UP to the merged intent `<slug>`, under the new slug `<slug>-f<k>`. Its specs:
> `<paths>`, read with `git show origin/<default base>:<path>`. Read them before proposing anything. Cut
> as for any intent. The owner asked for one small change: propose `express` (D0) when every D1
> criterion holds, and never shrink or stretch the cut to reach it.

Run the **decide pass** (first paragraph of Phase 2) on the proposal's questions, then Phase 2's
**skip test**, THEN render the **approval surface exactly** (adw-core §7) from the proposal, its `cost` line from
`python3 "<plugin>/scripts/adw-spend.py" estimate --units <units on the surface>` (adw-core §7.3), run before the skip test
writes `surface.txt` and again before a re-render that changes the number of units. When
the skip test fails, end the turn on the verb menu and do not proceed without an answer. When it
passes, the surface ends on the skipped-gate line instead and the run goes on (Phase 2 says how).

## Phase 2 — the human gate

**Decide pass — runs at the end of Phase 1, before the first render, not at the gate.** Measured
over 96 gates in 30 days (Plantoes-app, AXCMedApp): 42% came back as "critically decide" or "didn't
understand", 20% as bare `approve`, and only ~23% carried an owner decision. Every candidate question
from triage therefore goes through ONE read-only dispatch (`subagent_type: Explore`: it has no Edit or Write tool, though it keeps Bash) on `model: opus`
(`model: sonnet` when every unit is D0–D1) that gets the question list, the proposal (with the D0
draft spec when there is one) and the repo profile, and returns one line per question id:
`decided: <answer>`, `ask owner` or `ask knowledge`. Both kinds are `ask`,
and only the owner answers either; an orchestrator (`adw-orchestrate.md`) answers only `decided` rows. An
id it omits, or a reply it cannot parse, is `ask`.
**A question is `ask` only under Phase 0.7's ask rule**; every other question is `decided` (UX
taste, naming, which items or copy, how to build it, a default no reasonable owner rejects). The
code settles how-to-build questions, and the owner sends them back: 12 of the 64 gates after this
pass shipped were answered "critically decide". Every `ask` is rewritten in plain words: one
sentence, no identifiers the owner has to look up, the default and its consequence in a clause.
Triage's questions take ids `Q1`, `Q2`, … in order, and no id is ever renumbered, so `ask` rows can skip a number.
`decided` items print as ONE line under `needs you`
(`decided  Q2 cap refunds: yes · Q3 export: pick-lists only — reopen by number`), a few words of the
question then the answer; a skipped gate drops `— reopen by number` (adw-core §7). A `decided` answer goes to every unit author, who follows the ones that
touch its unit. `reopen Q<N>` turns a `decided` question back into an `ask` with its default;
on any other question it does nothing. Only `re-cut` and `new intent` rerun the pass, and only over
the questions triage marks `new` (none new, no dispatch): every other question keeps its id and its
status (`ask`, `decided`, answered at the gate, reopened), and new questions take ids after the
highest so far. `detail`, `reopen`, `regroup`, `depth` and `shape` never rerun it. (The `decide`
verb and Phase 5 each run it once more, over their own questions: below.)
When nothing is `ask`, `needs you  none` and `approve` builds straight through the gate; a
question raised later (Phase 3–4) stops the handoff only when Phase 5's decide pass leaves it
`ask` (Phase 5 step 1). An `ask`
row left blank at the gate takes its default when the owner types `approve` (adw-core §7,
`blank = defaults`): it was on the surface with that default, and it is recorded in the spec.

The orchestrator composes the pass's prompt from this text:

> Read-only: do not write (you are dispatched as `subagent_type: Explore`). Intent `<slug>`. First read the proposal, the D0 draft spec if any, and
> the profile files (`<profile>`: the paths listed here, written out from the `profile` lines you were given). For each question below return one line: `Q<N> | decided: <answer>`,
> `Q<N> | ask owner <kind>: <reason>` or `Q<N> | ask knowledge`. It is an ask only when <Phase 0.7's ask rule and its three worked pairs, pasted>; a question you cannot judge is `ask owner`.
> It is `ask owner` when the answer changes money, data or a public contract, is hard to reverse, is the `base:` branch, reaches production,
> sends anything to people or systems beyond the owner's repos and CI, or spends over $10 or an unknown amount (on a service it buys, never the run's own model use), or asks to go on past a run's spending limit (always `ask owner cost`); any other ask is `ask knowledge`. `<kind>` is one of `money`, `data`, `production`, `outside`, `cost`,
> `conflict` (it goes against the owner's earlier words), `base` or `contract` (a public contract, or hard to reverse).
> `<Q<N> — question — triage's default>`, one per line

**Owner risks.** The two ask kinds are both the owner's (`adw-orchestrate.md`). A paid step's question
states its estimated cost. A risk of the same `ask owner` kind that is no question (write access to money or
personal records, stored data deleted or hidden, production, anything sent outside) prints on the surface as
`⚠ owner: <reason>`, one line each. It does not block the skip test.

**Skip test — after the decide pass, before the first render.** It applies to every intent, a
`--followup` or not, at any unit count and any depth. **A script judges the four conditions, not this
session**: the session that would skip the gate is the session that then builds. The script is only
as honest as the files it is given, so they are the surface and the reply as they are, not a summary. Make one
directory, `D="$(mktemp -d)"; echo "$D"`, and write two files in it with the Write tool:
`decide.txt`, the decide pass's reply verbatim (empty when triage asked no question), and
`surface.txt`, the approval surface exactly as it would print (adw-core §7), every line above the
verb menu. Then one Bash call, with `<D>`, the ids and the base written out:

```bash
R="$(git rev-parse --show-toplevel)"; C="<plugin>/scripts/adw-gate.py"
python3 "$C" skip --profile "$R/.claude/adw/profile" --surface "<D>/surface.txt" --decide "<D>/decide.txt" --questions "<triage's ids: Q1 Q2 …, or none>" --base <the intent's base>
```

`skip` is the only line that skips the gate. `wait <n> <reason>`, `wait 0 error: …` or no line at
all → the gate waits: print the surface and end on the verb menu. The script reads the base from the
profile fresh and ignores lines inside a fenced block (a D0 draft). It checks that all four hold,
in this order:

1. no question is `ask`: every id has a `Q<N> | decided: <answer>` line (an id the reply omits, or a
   line that does not parse, is `ask`), and the surface reads `needs you  none`;
2. no **blocking** `⚠` line would print on the approval surface. Exactly two lines block, matched
   by their fixed text: `⚠ spec criteria covered by no unit: <list>` with anything but `none` after the colon, and
   `⚠ no trustworthy gate sees <uN>` (a unit with no gate at all). Every other `⚠` line (the tier line, a trap, a
   shared file, a partial gate gap such as "SwiftUI is compile only", a scope note) still prints and
   does not block: the owner cannot answer it, and `needs you  none` says nothing is theirs to decide;
3. the intent's base is the default base (`repo-profile §3`): the surface prints no `base` line.
   The `base:` branch waits for the owner (Phase 0.7, adw-core §7 rule 4);
4. Phase 0.5 matched no live intent: the surface prints no `extends` line. Extension is the owner's
   choice (adw-core §1.1), so extend mode keeps the gate, where `new intent` can drop it.

When the script prints `skip`, the gate is skipped:

- Render the approval surface exactly (adw-core §7) as for any intent: `surface.txt` as written,
  with the skipped-gate line in place of the verb menu. Print it as the text of the message whose tool call starts Phase 3: the
  first unit agent's dispatch, or, for a D0 unit, the write of its spec. A message that holds the
  surface and no tool call ends the turn, and the run with it.
- Nothing waits. Go on exactly as `approve` does: freeze the proposal, Phase 3, Phase 4, then
  Phase 5, which builds in the same session.
- The intent the owner started is the consent: a typed `/adw:init` line (`--followup` included), an
  `/adw:build <unknown slug>` routed to init, or an `/adw:dispatch` brief. It consents to build
  the proposed cut, to merge its sub-PRs into the integration branch, and to merge into `base:`
  under adw-build §3.7's gate when the intent is `merge: auto` (adw-core §6). The intent's `merge:`
  is triage's proposal, or `hold` under `--hold`, and the surface prints it, so the owner can still
  add `adw:hold` before the merge.
- There is no T1 or T2 stamp: the gate time is 0.

Any other case renders the approval surface as usual, ends on the verb menu and waits, and every
verb below works.

**Freeze the proposal** (`approve`, `specs only`, `decide`, which then does what `approve` does, or a skipped gate) means one
write, before the first Phase 3 dispatch: the approval surface as printed, then one line per `QN`
with its answer and where it came from (`decided`, the gate, or the `ask` default), with the Write
tool, to `<git-common-dir>/adw-runs/<slug>/proposal.md` (adw-core §1). Get the folder in one Bash
call: `D="$(git rev-parse --path-format=absolute --git-common-dir)/adw-runs/<slug>"; mkdir -p "$D"; echo "$D"`.
Phase 3's prompts and Phase 4's checks read that file, never a memory of the surface: a compaction
between the gate and Phase 4 keeps a summary of the cut, and the summary is not the cut. The file
ends with one line, `e2e header: hunt | walk | none`, the value the specs will carry: `hunt` when the
surface's `e2e` line reads `hunt`, `walk` only when the owner typed `e2e walk`, else `none`. In the same step, one Bash
call records the run for the spend check: `python3 "<plugin>/scripts/adw-spend.py" start --slug <slug> --t0 <T0> --built <units that already have a PR>` (adw-core §7.3). A write
that fails → print `⚠ proposal not frozen — <error>` on the surface and go on from the context.

- `approve` → freeze the proposal (units, depths, `shape`, packaging, `after`, `verify`, and every
  `QN` answer: `decided` ones, gate answers, `ask` defaults) → Phase 3,
  then Phase 5 prints the handoff and **continues straight into `/adw:build <slug>` in the
  same session, same turn** (Phase 5 step 3 — that step, not this sentence, is what
  executes it). Gated on a clean exit: a handoff carrying a non-empty `needs you` stops
  there exactly as `specs only` would — never auto-default a pending critical-pass
  question straight into build. **`build` or `go`, typed alone, is `approve`** (typed ten times
  in twelve days).
- `decide` → the owner hands the open questions back. Any answer that tells the run to choose is
  this verb for the questions it covers: "you decide", "critically decide", "use your judgment".
  ONE read-only dispatch (`subagent_type: Explore`), the decide pass's tier, with its brief below changed in one place: the
  `ask` sentence becomes "The owner delegated these to you. Decide every one:
  `Q<N> | decided: <answer> — <reason, one clause>`. Keep the default unless the code gives a
  reason to leave it." A question it omits takes its default. Then do what `approve` does. The
  settled questions print on the handoff's `decided` line (adw-core §7) and are recorded in the
  specs under their ids. "You decide" was typed 48 times in 30 sessions.
- `specs only` → as `approve`, minus the last step: Phase 5 prints the handoff and the run
  ends. This is the verb for reading the specs before any code exists.
- `detail` → re-render the approval surface with its `detail` and `fyi` blocks appended
  (adw-core §7). Not an exit — the gate stays open.
- `reopen Q<N>` → turn a `decided` question back into an `ask` with its default, re-render
  the approval surface.
- `re-cut "<instruction>"` → send the instruction to the SAME triage agent
  (SendMessage — context intact), adding: "Keep every question your change does not touch
  verbatim with its id; mark each new question `new`." Run the decide pass over the questions it
  marks `new` (first paragraph of this phase), re-render the approval surface.
- `regroup` / `depth` → apply mechanically, re-render the approval surface. `regroup` refuses to put
  a port unit in a shared PR or sub-PR, and to put another unit in a port unit's.
- `shape "u4→port"` / `shape "u4→none"` → set or clear a unit's `shape: port` (adw-core §3 Port
  shape). `port` also sets `depth: D1`, refuses when the profile has no complete §20 (adw-core §2),
  and first chains the unit out of a shared PR or sub-PR; `none` leaves the depth at D1 until a
  `depth` verb moves it. Re-render the approval surface. `depth` never takes `port`, and refuses a
  `shape: port` unit: clear the shape first.
- `merge auto` / `merge hold` → set the intent's `merge:` (adw-core §2) and re-render the approval
  surface. `merge auto` refuses when the base is the production branch (`repo-profile §3`), and
  overrides `--hold`. Every spec of the intent carries the value before the build starts: Phase
  3's preamble writes it, and a D0 draft carries it in its header. `approve` on a surface that prints `merge   auto` is the owner's consent for that
  intent's merges once the merge gate passes (adw-core §6, §7), and so is the intent the owner
  started when the skip test skips the gate on such a surface.
- `e2e hunt` / `e2e walk` → set the intent's `e2e:` (adw-core §2) and re-render the approval surface.
  Either overrides `--e2e`. Offered only when the surface prints an `e2e` line. Only this verb ever
  writes `e2e: walk`: a walk that triage proposed writes no header.
- `new intent` (extend mode only) → drop the extension, cut a fresh slug, run the decide pass over
  its questions (first paragraph of this phase), re-render the approval surface.

Any number of rounds. Only `approve` / `decide` / `specs only` exits the gate. A gate the skip test
skipped never opens, so it has no rounds.

**`approve` was the stopping verb until v2.16 and is now the building one.** The rename is
deliberate: the round-trip existed so the human could read specs, and in practice they
approved a cut and then had to type a second command that the handoff's own `Next:` line
told them to type — a step no one skipped on purpose. The consent that moved with it is
real, so the approval surface names it (`approve → cut + build`) and every hazard is a
`⚠` line the brief surface still prints. The merge carve-out (adw-core §6) does not move.

Stamp **T1** immediately before each approval-surface print that waits and **T2** on each answer
(adw-core §7.1); a surface printed under the skip test waits for nothing and gets neither;
across re-cut rounds the gate total accumulates and the re-render itself is machine time.

## Phase 3 — fan-out (parallel, one subagent per unit)

Dispatch all unit agents in a single message (they are independent — documents only, main
tree, distinct files), except port units, which run one at a time: they render in the shared main
tree, and §20's `verify` template deletes the previous renders first. The first port unit's agent goes
in that message and each later one is dispatched when the previous one returns.
Each prompt is composed from the frozen proposal, read from its file (Phase 2):

**Pin each unit agent by the unit's own `depth:` (adw-core §8):** `model: opus` at D3,
`model: sonnet` at D0–D2. Depth is per unit, not per intent — a mixed intent dispatches
mixed tiers in the same message, which is correct and not a mistake to tidy up. Whichever
tier a unit drew, its spec still goes through the same critical passes below.

**No wave barrier.** If the fan-out is wider than the harness will start at once, dispatch
each remaining unit the moment ANY slot frees — never wait for the whole batch to return.
Run-7 dispatched 4 of 6, then held u5+u6 until the LAST of the four came back: two slots
sat idle from 22:22 to 23:19 waiting on an 82-minute straggler, and the spec phase took
136 min instead of ~85. The straggler is unpredictable by construction (it is the unit
with the most to discover), so blocking on it is a pure loss every time.

**Common preamble (every unit):**

> You are producing the contract for unit `uNN` of intent `<slug>`.
> Intent: `<intent verbatim>`.
> This unit, from triage's proposal, verbatim: `<its row of the cut, its expected files, and any file:line evidence and hazards triage gave for it, or none>`.
> `⚠` lines that name this unit: `<each one, verbatim, or none>`.
> Start from that evidence: re-check it, do not re-derive it from nothing. When the intent has `designs:`, cite the ones this unit covers in the spec; a port unit takes them as its visual reference. Write documents only —
> never code, never a branch. Spec path: `<exact path per adw-core §1>`. The spec MUST
> open with the exact header block (adw-core §2):
> `unit / intent / depth / packaging / after / verify` — values as approved, plus `shape: port`
> when the unit was approved as `port`, `base:` when the intent overrides it, `merge: <auto | hold>` as
> the gate printed it, `e2e: <hunt | walk>` only when the frozen proposal's `e2e header:` line names
> one of the two, and `card: <ref>` when the intent names a card (adw-core §10; `<ref>` is the ref
> Phase 3 settled). `designs:` for this intent, one path or URL per line, verbatim (absent when the
> intent has none). Approved answers for this intent, one per line as
> `QN — <question>: <answer>`: `<list>`. Follow each one that touches this unit and
> record it in the spec under its `QN` id. The spec body
> states: the problem, the change, acceptance criteria numbered `AC 1`, `AC 2`, … (adw-build §3.5's
> `Checks` line cites them), and (bugs) root cause with
> evidence. When the profile files (`<profile>`: the paths listed here, written out by the orchestrator) have a §23 and the intent has `designs:`, the spec also
> carries a `## Visual scope` table in the shape of `/adw:build` §3.2a (read it in
> `<plugin>/commands/adw-build-visual.md`, `<plugin>` written out as an absolute path): one `V` row for each state and area that the change
> alters, one `G` row for each area next to the change that must not alter, each crop measured on
> the design image as `repo-profile §23` Size says (never guessed), each `limit` from §23
> Limits, and in `check` one plain sentence of what the owner should see in that area
> (`The title reads MERCADOR`, no `|` in it, filled on every row of a screen that has several), which the sign-off pack shows above the zoomed areas. A unit that changes no rendered area writes one line instead: `Visual scope: none —
> <why>`. A port unit writes neither. Reference only plugin skills (`superpowers:*`) or tracked commands.
> Code snippets in the spec/plan MUST follow the repo comment rule (`repo-profile §2`): one
> terse line + spec ref, never a multi-line rationale comment — the implementer copies
> snippets verbatim, so a violating snippet ships a forbidden pattern and buys a review
> round-trip (run-1's only review finding was deleting a plan-dictated comment block).

**Extend mode:** an `amend: uNN` item is not a new unit — dispatch its agent against the
EXISTING spec (unbuilt by construction, so the main-tree file is there) to fold the delta
in, keeping the unit id, header and any plan, and give it the preamble's approved-answers line. New
units get the normal preamble plus the prior-unit table, so their specs can cite what shipped.

**By depth:**
- **Port (`shape: port`, adw-core §3) — replaces the D1 bullet below for this unit:** "Write
  `shape: port` in the header. Render the reference for every screen, and the current app for every
  screen it can show, with `repo-profile §20`'s commands in GATE mode, each run through the wait
  below. Write the `## Screens` table with the columns adw-core §3 lists (snapshot names only
  `[A-Za-z0-9_-]`), each baseline mismatch measured. A row that cannot render gets §20's Score
  threshold as its ceiling and a baseline of `deferred — <the state an `after:` unit defines>`, or,
  when its render passed §20's Gate mode minutes and was killed, `deferred — render timed out`. Do
  not judge a baseline you did not render. The approved `verify` is §20's template as triage
  instantiated it: repeat every per-row part of it for each row you wrote, drop those of a row you
  did not write, and change nothing else. Keep the spec near 200 lines (guard rail; hard stop 400).
  Write the spec and stop: no `## Implementation`, no plan." The orchestrator pastes after that
  prompt adw-build §3.1's gate-mode wait (both commands and the paragraph after them, read from
  `<plugin>/commands/adw-build-loop.md`) and `repo-profile §20`'s Gate mode row (read from
  `<profile>`); for the author, the block's `return gate-mode build exceeded <n> min`
  means: write `deferred — render timed out` for the rows that render covers, and go on. An `amend:`
  that adds a row gets the same render for that row. Render output is disposable state
  (`repo-profile §18`). A `deferred — render timed out` row is one owner question in Phase 5's
  `needs you`. No critical pass.
- **D0 (adw-core §3):** no fan-out — the triage agent's draft IS the spec. First apply every
  approved `QN` answer that touches it to the draft and record it under its `QN` id, then write it
  to the flat path and go straight to Phase 4. Its header takes the frozen proposal's `e2e header:`
  value as the other units' do. No plan, no critical pass.
- **D1 (bug):** "Use superpowers:systematic-debugging to reach a reproduced root cause —
  no fix without a failing observation; your diagnosis is load-bearing, the spec goes
  straight to build. Then write the spec."
- **D2:** "Bug → superpowers:systematic-debugging; feature → superpowers:brainstorming.
  Write the spec. It MUST close with a `## Implementation` section (adw-core §3) — a
  numbered table of exact files, exact changes and exact commands, following
  superpowers:writing-plans' discipline (bite-sized steps, no placeholders) but written
  into the spec, NOT a second file. Do not create a plan file at D2."
- **D3:** "superpowers:brainstorming first; record the chosen direction and rejected
  options as a Design section in the spec. Then the spec. Then a separate plan file at
  `<exact plan path per adw-core §1>` following superpowers:writing-plans (bite-sized
  steps, exact files, exact commands, no placeholders). D3 is the only depth that gets
  its own plan file."

**Two `superpowers` defaults ADW overrides — state both in the D2/D3 prompts, because the
skill text asserts them and the skill text is what the agent has at the cursor:**

- **Path.** `writing-plans` saves to `docs/superpowers/plans/YYYY-MM-DD-<feature-name>.md` —
  wrong root AND wrong filename shape.
  ADW's path is adw-core §1's, with the intent slug and unit id. Its own text grants this
  ("user preferences for plan location override this default"), but say it explicitly.
- **The `REQUIRED SUB-SKILL` header.** `writing-plans` mandates a plan header telling the
  reader to execute it with `superpowers:subagent-driven-development` or
  `executing-plans`. **ADW uses neither** — adw-build §3.1 dispatches its own implementer
  and keeps it across fix cycles. So the header is a false instruction that ships into a
  PR and merges: **186 of 230 plan files on disk carry it.** Replace that line with
  `> **Executed by:** /adw:build §3.1 implementer.` and keep the rest of the header
  (Goal / Architecture / Tech Stack / Spec), which is useful.

**`brainstorming`'s `<HARD-GATE>` cannot be satisfied inside the fan-out** — it forbids
implementation until "your human partner has approved", and a unit agent has no human. That
approval already happened, at the approval surface (adw-core §7), or in the intent the owner
started when Phase 2's skip test skipped the gate, which is why the fan-out runs at all. Say so in the prompt: "the human gate for this unit is already passed; produce
the artifact and stop — do not ask for approval, and do not write code." Also pin the path:
brainstorming classifies spike/bounded/architectural on its own, which is a second depth
ladder that can disagree with §3's. **§3's depth wins; the unit's `depth:` is not
re-litigated by the authoring agent.**

**Artifact budget (D2/D3, append to the prompt) — proportional first, capped second:**
"Artifacts scale with the change, not with the form. **Every artifact this unit produces
must together be shorter than the diff they produce** — measured against your own estimate
of that diff (nothing upstream records one; adw-build §3.5 measures the real thing at PR
open). At D3, additionally: the spec shorter than the plan. That ratio is the real bound.
Behind it sits a flat ceiling — an **advisory guard rail** against a wrong estimate, never a
target to fill:

| Depth | Artifacts | Guard rail | Hard stop (2×) |
|---|---|---|---|
| D0/D1 | spec | ≤200 | >400 |
| D2 | spec incl. `## Implementation` | ≤250 | >500 |
| D3 | spec + plan | ≤200 / ≤300 | >400 / >600 |

Clearing a guard rail by a margin is reported, not paid for, and nothing load-bearing is
ever cut to reach it. At a **hard stop** the unit is mis-cut rather than merely dense: report
it as ONE `needs you` split question instead of writing past it. Its default is a split at a
seam (adw-core §4.2): one new symbol, helper, wording or field, a producer unit that holds its
definition and tests, and consumer units that hold only its uses; name the seam in the question.
Count the artifact you will
COMMIT, not a draft — critical-pass revisions land after the count. Check the ratio and your
`wc -l` **once**, last, on the final text; re-counting while you draft is the tell that the
number has become the target this paragraph just said it is not. Write the artifact, then
count it. writing-plans' no-placeholder rule binds decisions, interfaces, ACs and the
genuinely tricky diffs — NOT full-code transcription: the build-side implementer re-derives
routine code from ACs cheaply, so transcribing the implementation pays for the code twice."

**Why the ratio leads and the constant follows.** A constant fires on size, and size is
exactly what a hard unit legitimately has — it flagged a genuine routing change while
passing 451 doc lines written for a one-line CSS diff (design §10 v2.12 + v2.12.2). The ratio
scales itself and needs no calibrated number. **Every constant in the table above is
inherited, not derived** — 200/300 came in with the original contract, and D2's 250/500 is
that pair collapsed on the reasoning that a merged artifact drops the second file's
restatement of problem, ACs and context. Retune from run evidence, and until then treat a
guard-rail breach as one `⚠ over-guard-rail` line and nothing else.

**Critical passes** (D2: spec; D3: design + spec + plan; none for a port unit) — for each artifact, dispatch a
FRESH subagent, `subagent_type: Explore` (it has no Edit or Write tool to change the artifact it attacks), **pinned `model: sonnet`**. A refute pass finds and reports; the orchestrator
adjudicates. That makes it a finder, not an author, which is adw-core §8's line. All 12
critical passes of the `team-active-seat-model` run were unpinned and so inherited Opus,
costing 13% of that whole run's subagent spend for the same job the same run handed to 33
sonnet agents on code. The prompt:

> Refute this <artifact> at `<path>`. Intent: `<intent verbatim>`. The owner already settled
> these; do not attack them: `<the approved QN answers, one per line>`, and the cut itself.
> Attack: wrong premises (`premise`), missing units of work (`missing unit`), acceptance
> criteria no command can check (`uncheckable AC`), a `verify` that passes vacuously
> (`vacuous verify`), a `verify` blind to production files the plan touches (`blind verify`;
> narrow ≠ vacuous — run-2's verify covered 1 of 7 files and passed every check), redundancy
> past the artifact budget (`redundancy`: plan restating spec; full-code transcription). Also
> name every trap domain this change touches that no acceptance criterion mentions
> (`trap domain`) — every domain the profile files (`<profile>`: the paths listed here, written out by the orchestrator) §11 declare, plus the
> date-only-vs-timestamp distinction inside the date/TZ one. Report findings only — do not edit.
> Return one line per finding and nothing else: `<category> | <artifact path:line> | <evidence:
> the file:line, command or AC that shows it> | <fix, one sentence>`, with the category from the
> words in brackets above. No finding → the single line `none`.

**The bar.** Accept a finding only when it cites an artifact line and shows one of: a wrong premise
(with the `file:line` that contradicts it), a missed unit of work, an `AC` no command can check, a
`verify` that is vacuous or blind to a production file the artifact names, redundancy that puts the
artifact past its guard rail, or a trap domain no `AC` covers. Reject wording, style, a preference
that names no failing check, a line with no artifact `path:line` (for a `trap domain`, the line of the
acceptance criteria section it is missing from), and anything that reopens an
approved `QN` answer or the cut (that is the owner's, through `reopen` or `re-cut` only). A reply
that is not in the line format is read for findings once, and each kept one must still clear the bar.
Cross-unit packaging is not this pass's job: one artifact cannot show it, and Phase 4 checks it
across the written specs.

Send accepted findings to the unit's authoring agent (SendMessage) to revise in place.
A finding only the owner can settle gets ONE plain-language question with a recommended
default, carried to Phase 5's `needs you` — never buried in the artifact.

**Relay budget:** while unit agents author and revise, surface ONE line per unit event
(`u3 revised — 8 findings fixed, 0 questions`) — never per-finding lists. Full reports
live in the task outputs; the specs and the handoff carry everything that matters. Run-6's five
~15-line relays buried the surfaces between them — design v2.8.

## Phase 4 — validate the contract (mechanical, before exit)

Read the frozen proposal file first (Phase 2): the units, depths and answers below are the ones it
holds. Fix in place on any failure, except where a bullet says it only reports:
- every approved unit has a spec at its expected path, opening with all six required
  header fields (`base:` optional — when the intent overrides it, every unit carries the
  same value, adw-core §2); `card:` likewise: the same value on every spec, or on none
  (adw-core §2, §10);
- `intent:` equals the slug everywhere; `unit:` ids are unique **against every id the
  intent has ever used**, merged units included (extend mode: re-check `max` from the PR
  titles — a reused id collides in a PR title and breaks resume); `after:` references only
  existing units — prior units of the intent are legal targets — and is acyclic;
- extend mode: exactly ONE dated spec folder for the slug (adw-core §1) and every new
  spec carries the intent's `base:`;
- every spec of the intent carries the same `merge:` line, `auto` or `hold`, with the value the
  gate printed; extend mode writes it into the prior units' specs too. `auto` with a base that
  is the production branch is a failure: set `hold`;
- every spec of the intent carries the same `e2e:` line, or none does, matching the frozen
  proposal's `e2e header:` value. Extend mode: with that value `none`, a prior unit's line holds and
  the new specs take it; any other value is written into the prior units' specs too;
- every `verify:` is a non-empty command whose first token is on `repo-profile §5`'s allowlist;
  any other tool wraps in `bash -c '…'`;
- **every D3 unit has a plan file; D0/D1/D2 units have none** — a plan file next to a D2
  spec is a contract violation, not a bonus (adw-core §3);
- **every unit approved as `port` is D1, carries `shape: port` in its header, shares no PR or
  sub-PR with another unit, and the profile has a complete §20 (adw-core §2); its spec carries one
  `## Screens` table** whose rows each have a measured baseline (`deferred — <state>` only for a row
  an `after:` unit's state defines, otherwise `deferred — render timed out`; a `render timed out`
  row adds one owner question to `needs you`, whoever wrote it), and whose `verify` scores every row:
  split the `verify:` value on `&&`, and each snapshot name must appear as a whole token (the
  characters on both sides are outside `[A-Za-z0-9_-]`; `login` does not count inside `login-error`)
  in a segment that contains §20's Score command (the render and delete segments do not). A
  `verify` that misses a row goes back to its authoring agent once, to repeat the template's
  per-row parts; a second miss is one owner question in `needs you`; no other edit to an approved
  `verify`;
- **every D2 spec carries a `## Implementation` section** — `grep -c '^## Implementation'`
  returns 1. A D2 spec without it has no build input and goes back to its authoring agent;
- in a repo whose profile has a §23, **every spec of an intent with `designs:`, except a port
  unit's and a D0 draft (it has no fan-out), carries one `## Visual scope` table with at least one
  row, or one `Visual scope: none — <why>` line** (adw-build §3.2a). Each row has an id `V<n>` or `G<n>`, a state, a crop of four
  whole numbers, a design image (`base` for a `G` row) and a limit (a number or `baseline`). A miss
  goes back to its authoring agent once; a second miss is one owner question in `needs you`;
- `wc -l` every **D2/D3** spec and plan, and every port spec (D0/D1 row), against the artifact
  budget table (Phase 3) — the
  guard rail, then the hard stop, and at D3 also spec < plan (ratio). The artifact-vs-diff
  ratio cannot be checked here (no diff yet); adw-build §3.5 measures it. Only a **ratio
  inversion or a hard-stop breach** goes back to its OWN authoring agent to fit — never trim
  it yourself from the orchestrator: the author holds the context that decides what is
  load-bearing, and a trim done here re-reads the artifact into the main loop for nothing. A
  guard-rail breach between the two is carried to the handoff as one
  `⚠ over-guard-rail: uNN <spec>L[/<plan>L]` line and nothing else: no refit, no prose ruling.
  It stays advisory here because this check runs on a draft; adw-build §3.5 re-counts the
  committed artifact (design §10 v2.12.2);
- every repo path the spec/plan cites resolves — these artifacts are committed inside the unit's
  PR (adw-build §3.1), so a dead citation never becomes code and no downstream gate ever sees it.
  Collect tokens from **both** the backticked spans rooted at one of `repo-profile §2`'s source
  roots (no space inside; no `[MODIFY]`/`[NEW]` markers — those are the hand-authored umbrellas'
  convention, not `/adw:init`'s) **and** the `verify:` frontmatter value, where they sit unquoted —
  those are the ones that become the executable gate command. Then, per token: skip any containing
  `*`, `?`, `…` or `{` (a glob, not a citation) · strip a trailing `:` line-spec — `:NN`,
  `:NN-NN`, `:NN–NN` (en dash, and it is live in the corpus), comma lists like
  `factories.ts:20,69,189`, and any mix of those — plus trailing `).,;:"'` · skip what
  `git check-ignore -q` matches (gitignored build output is never committed) ·
  resolve with **`test -e`**, not `test -f` (directories get cited too), retrying under each of
  `repo-profile §2`'s subproject roots (specs cite subproject-relative paths, e.g. a test-runner
  arg after a `cd`) and with each of its code extensions appended
  (an extensionless `…/someModule` resolves once `.ts` is appended). **Report the survivors as a list; this check does not
  block** — most of them are files the unit is about to create, which is why the old "exempt a path
  the artifact names as CREATED" clause never executed mechanically. Skipping any of the
  normalisation steps buries the real hits: unnormalised, the corpus yields far more false
  positives than true ones;
- every `<standards doc> §N` citation resolves to a real heading. `repo-profile §2` lists the docs
  and the heading level each numbers at; check with `grep -nE '^#{2,4} <N>\.' <file>`. Report
  **every** match, never just the first — a doc that skips a number or reuses one makes a citation
  ambiguous and the author has to say which (`repo-profile §2` names the live instance). Fix a
  merely-wrong citation in place. A heading citation you cannot fix carries
  to the handoff `needs you` — never a silent pass; unresolved **paths** are reported only, per the
  bullet above;
- `grep -l 'superpowers:'` is fine; a reference to any repo-local symlinked skill name is
  a failure;
- **the cut still holds once the files are known** (adw-core §4.1 "after the fan-out"). For every
  pair of units that share no PR or sub-PR, run §4.1's three steps over their written file lists:
  the paths in each spec's `## Implementation` table, or in the plan; a spec with neither counts the
  repo paths its body cites. A **semantic** overlap the cut did not have is one `needs you` question
  (Phase 5), its default the §4.1 cut: one unit, or a producer and its consumers with `after:`. A
  **registry** overlap between two independent PRs is one `⚠ shared-file hazard: uA uB — <paths>`
  line, its default one chain level for the two. The question takes the next free `QN` id and prints
  in Phase 5's `needs you`. This bullet reports; it never re-cuts on its own.

## Phase 5 — handoff, then build

**This phase is where the run ends, so the decision to keep going is made HERE.** It was
stated only in Phase 2 for one version and never executed once: a run printed the handoff,
wrote "Continuing into the build.", and ended the turn — because the two instructions at
the cursor (`the report is the whole message`, and the handoff's own
`Next: /adw:build <slug>`) both say stop, and a rule 180 lines up does not beat them.
Three ordered steps, no discretion:

1. **Decide the exit first, before printing anything.** First put every question bound for
   `needs you` (Phases 3–4) through the decide pass: Phase 2's dispatch, same tier, same
   criteria, same brief. No question, no dispatch. A `decided` one is sent to the unit's
   authoring agent (SendMessage; a D0 spec is edited here) to record under its id, and prints on
   the handoff's `decided` line only after the spec is read back and shows the answer (when the
   resume fails, edit the spec here, or keep the question in `needs you`); only an `ask` stays in `needs you`. Of 12 handoff stops in twelve
   days, 8 were answered with the default. Then: build unless either holds:
   the gate verb was `specs only`, **or** `needs you` is non-empty. Either → stopping exit. A gate
   Phase 2's skip test skipped counts as `approve`.
2. **Print the handoff exactly** (adw-core §7) in the variant step 1 chose — `Next: nothing
   — building <units>` for the building exit, `Next: /adw:build <slug>` for the stopping
   one. **On the building exit the handoff is not a message of its own:** print it as the text
   of the message whose tool call invokes `/adw:build <slug>` (step 3). A message that holds the
   handoff and no tool call ends the turn, and the run with it. **On the stopping exit**, delete the
   run's state folder first, in one Bash call: `rm -rf "<the folder Phase 2 printed>"`, and
   run `python3 "<plugin>/scripts/adw-spend.py" check --slug <slug> --units <n> --started <k> --end` (adw-core §7.3: it stops the count, and prints nothing for the handoff). A later
   `/adw:build` reads the specs, not the proposal, and a folder left behind would tell every later
   compaction in this repo that a run is in progress. Rest of the surface is identical: specs line · plans line · `⏱ run` · `asks` (adw-core §7) · `needs you`
   items aggregated from Phase 3 (or `none`). The report is the whole text of the message: **no text
   follows the last line — no summary of what the critical passes found, no explanation of
   a question already printed, no announcement of what you are about to do.** A run that
   narrates after this block has violated adw-core §7 rule 2 no matter how good the
   narration is; the same material belongs in the spec, where the build reads it.
3. **Building exit only: invoke `/adw:build <slug>` now**, in this turn, in the same message as
   the handoff (step 2). Not "next I will run" — run it. **Enter build with the spec
   bodies OUT of context:** do not re-read, quote or summarise them at the boundary, and
   drop the Phase 3 agents' returned text. Build's Phase 0 resolves every spec from disk
   itself, and the whole cost of collapsing the round-trip is that build no longer starts
   on a fresh window — the `subscription-locks` run compacted 8 times, and every compaction
   drops the contract text the run needs next. A compaction no longer leaves a `ready` sub-PR
   to the owner: its `verified` row lets the resumed run merge it (adw-build §3.7). Carrying
   init's spec text into build buys nothing and pays that cost directly.

Unanswered `needs you` items on the handoff ship with the recommended default, recorded in the
spec — but note that an unanswered item is exactly what step 1 stops on, so this applies to a later
`/adw:build` the human starts after reading them.
Extend mode: the `specs` line counts only the units THIS run added or amended, and names
the intent's total (`3 new · u1–u5 prior`) — `/adw:build` skips the merged ones anyway.
