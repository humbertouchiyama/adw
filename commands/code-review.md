---
description: "Code review PR against project conventions. Usage: /adw:code-review <PR_NUMBER> [light|full|panel] [apply] [interactive] [merge] [since:<sha>]"
argument-hint: "<PR> [light|full|panel] [apply] [interactive] [merge] [since:<sha>]"
---

# Code Review

> **Phase 1 reads [`review-core.md`](review-core.md) and
> the consuming repo's `<profile>` first.** This skill owns only its *unique* signal
> — arg parsing, the classification and scoring **procedure**, the review lanes,
> triage routing, the output contract. All shared machinery (setup/worktree, ledger, adjudication,
> verification, escalation, calibration, safety stops) lives in `review-core.md`; every repo-specific
> **value** — layer table, score rows, review emphasis, severity classes, rule tables, doc routing —
> lives in `repo-profile §13`–`§17`. This file quotes the one-line rule and links `→ review-core §N`
> or `→ repo-profile §N`.
>
> **This file ships in the ADW plugin, not in this repo** (adw-core §9). It is repo-agnostic: every value that could differ between repos is in the consuming repo's profile (`<profile>`, adw-core §9).

**Input**: `$ARGUMENTS` — first token is PR number; remaining tokens are optional flags in any order.

| Flag | Effect |
|---|---|
| (none) | auto-triage → light, full or panel (Phase 3) |
| `light` | force 1-agent path |
| `full` | force the 4a lane + project checks, with the refutation pass on its `Blocking` findings (review-core §9) |
| `panel` | force the widest path — 3 parallel angled lanes (4a-panel) + project checks, and the refutation pass over every lane claim (review-core §9). This is the human's "look harder at this one" lever; the auto-triage reaches it at score `>= 12` on its own |
| `apply` | terminal action becomes "fix → verify → **commit → push** → ask-merge" instead of "post review comment". **`apply` IS the commit+push consent** (code-review declares §8 auto-ship): §4 green → push to the PR branch, no further gate. Re-runs push again as new commits. **Merge stays gated on the word "merge"**; §7 stops still fall back to comment-only. |
| `interactive` | explicit signal that a human is watching → escalations surface via `AskUserQuestion` instead of the report/terminal gate (**review-core §5**). Never inferred from `apply`. |
| `since:<sha>` | scope the review to what changed **after** `<sha>` instead of the whole PR (Phase 2). For a re-review after fixes: `/adw:pr-ready` §3 passes cycle 1's head SHA so cycle 2 grades only the fix. Caller-supplied only — a run never narrows its own scope. |

Examples: `/adw:code-review 393`, `/adw:code-review 393 full`, `/adw:code-review 393 light apply`, `/adw:code-review 393 apply interactive`.

**Context**: `repo-profile §15` states this repo's stack and what a review weights above style
polish; `§2` names its standards docs. Reviews focus on **convention adherence, correctness, and
cross-boundary contract sync** — what those mean concretely is `§15`'s to say, not this file's.

---

## Pipeline (data flow)

Each phase produces a typed output the next phase consumes. `apply` selects which terminal action Phase 7 runs, but Phase 7 itself always runs.

```
0 Dispatch    → run as a driver, or become one   (Phase 0)
1 Setup       → {pr, $WT, mode, apply, interactive, ledger}   (review-core §1, §2)
2 Scope       → {changedFiles[], stats, layers[]}
3 Path        → "light" | "full" | "panel"
4 Review      → findings[] {…, severity, originalSeverity}   (light, full: 1 lane / panel: 3 angled lanes)
5 Project     → findings[] (appended)
6 Triage      → {toFix[], escalate[], conventionEdits[]}   (adjudication: review-core §3; calibration: §6)
7 Terminal    → comment posted | fixes committed + pushed + ask-merge (apply)   (§1.3, §4, §5, §7, §8)
8 Cleanup     → worktree removed   (review-core §1.4)
```

**No phase produces "advice that may or may not be acted on" — every output has a consumer.**

---

## Phase 0 — Driver dispatch

**This file plus `review-core.md` plus the consuming repo's profile files are ~100k bytes.**
Whatever window reads them carries them on every later turn and re-reads them in full after a
compaction. The review's own turns — reading the diff, adjudicating findings, drafting the comment —
land in that same window. On a measured review session the orchestrator side was **40% of the run's
price-weighted cost**, on the caller's tier. That is the single largest line in a review, and it is
avoidable: nothing in Phases 1–8 has to happen in the caller's window.

**So the first question is whether you are the driver.**

- **You were dispatched as a subagent by a caller that named this skill** (`/adw:build` §3.6's
  review driver, `/adw:pr-ready` §3, or an explicit "run `/adw:code-review` as a driver") → **you are the
  driver.** Skip to Phase 1 and run the whole pipeline here. Do not dispatch again; a driver that
  dispatches a driver is a loop.
- **Otherwise — a human or an orchestrator typed `/adw:code-review <args>` in this session** →
  **dispatch one driver and stop.** Launch a single Agent (`subagent_type: general-purpose`,
  `model: sonnet`) with:

  > You are the review driver for `/adw:code-review <the full argument string, verbatim>`.
  > Read `<plugin>/commands/code-review.md`, `<plugin>/commands/review-core.md` (`<plugin>` is the absolute plugin path, here and in every snippet below)
  > and the profile files **in full** (`<profile>`: the paths listed here, written out by the orchestrator from the `profile` lines it was given), then run Phases 1–8 of code-review yourself. You are
  > the driver — do not dispatch another driver. Return **only** the Phase-7 terminal report,
  > verbatim, and nothing else: no preamble, no summary of your own, no recap of what you read.
  > If Phase 1 exits at the eligibility gate, that exit note is the report — return it verbatim,
  > open-finding lines included, then `Phases: 1 — exited at the eligibility gate`.
  > The contract is the plugin's at `<CONTRACT_SHA>`; when this run carries an `⚠ ADW plugin` version line, the report
  > must carry it as it is.
  > Wait for every agent you dispatch by `review-core.md` §10 (one blocking call, re-issued per its step 4), never by polling;
  > end every brief you write with `review-core.md` §11's lines, pasted;
  > if §10 step 5 applies, return its `REVIEW NOT COMPLETE` text instead of the report.
  > End the report with one `Phases:` line — `Phases: 1-8 complete`, or naming every phase that did
  > not run and why (`Phases: 1-8 complete except 5.3 skipped — PR body empty`).

  The caller then **prints the driver's report as its own final message**, unchanged. It does not
  re-derive, re-check or re-summarise any of it — doing so reloads into the caller's window exactly
  what the dispatch removed.

**Sonnet, deliberately.** The driver reads files and works a declared checklist; `adw-core §8` puts
that tier on sonnet. The one step that is not checklist work is the refutation pass, and
**review-core §9 dispatches that on opus from inside the driver** — nested dispatch is routine
(`Skill` and `Agent` calls from inside subagents are counted in the thousands across a machine's
transcripts). Tier the step, not the pipeline.

**`interactive` runs inline — never dispatch it.** `AskUserQuestion` blocks on a human, and a
subagent has no path to one; a dispatched `interactive` run would degrade to the §5 non-blocking
default silently, which is the opposite of what the flag asks for. When `interactive` is set, run
Phases 1–8 in this window.

**The merge gate belongs to the caller, always.** Under a dispatch the driver ends at its report.
The report's `Next:` line invites "merge", and the user replies to the **caller**, which by then has
no driver, no worktree and no state. So the caller owns 7a steps 6–7 — CI check, merge convention,
mergeability, the merge — which need none of that state, and the report says so:
`merge gate is mine, not the driver's`.

**Two properties hold whatever the caller is.**

- **The driver is a window, not a reviewer.** It runs the same phases with the same rules and the
  same safety stops. Nothing about `apply`, §7's stops or §8's ship policy changes because the
  pipeline moved — `apply` still authorizes commit+push from inside the driver.
- **The phase ledger cannot survive the dispatch, so the report replaces it.** `review-core §2`
  makes the ledger mandatory because it is *visible to the user*; a ledger created inside a driver is
  visible to nobody, and across this machine's subagent transcripts `TaskCreate` and `TodoWrite` are
  called **zero** times against hundreds of `Agent` and `Skill` calls. The driver's `Phases:` line is
  the only ledger that reaches the human, so it is required, not optional.
- **A dispatch that fails is not a silent light run.** `Async agent launched` is the normal
  immediate result, not a failure: wait for the hand-back. A hand-back that is `REVIEW NOT COMPLETE`
  (review-core §10 step 5) is a report: print it unchanged and never re-run over it. If the Agent
  call errors, or the hand-back holds no report at all, run Phases 1–8 in this window and say so on
  the report: `driver dispatch unavailable — ran inline`. Never report a review that did not happen.

---

## Phase 1 — Setup

1. **Read [`review-core.md`](review-core.md) and the consuming repo's `<profile>`**
   end-to-end. The first governs the shared machinery this skill references by section; the second
   holds every repo-specific value it references as `repo-profile §N`. Neither is auto-included —
   `.claude/commands/*.md` are prompt templates with no transclusion, so an unread pointer is a rule
   loaded nowhere.

2. Parse `$ARGUMENTS`. Position 1 = PR number. All later tokens = flags (`light` | `full` | `panel` | `apply` | `interactive` | `merge` | `since:<sha>`), order-insensitive, case-insensitive. Conflict (more than one of `light` / `full` / `panel`) → error and stop. Duplicate of the same flag → no-op. Resolve `mode` (forced or auto), `apply` (bool), `interactive` (bool), `SCOPE_BASE` (`origin/<baseRefName>`, or `<sha>` when `since:` was given — Phase 2).

3. Fetch PR metadata:
   ```bash
   gh pr view <PR_NUMBER> --json headRefName,baseRefName,title,body,number,url,state,isDraft,headRefOid
   ```
   Eligibility gate — exit with terminal note if `state != OPEN` or `isDraft == true`. If a prior `### Code review` comment exists (`gh pr view <N> --json comments`) AND its body contains the current `headRefOid` short SHA → exit "already reviewed at this SHA", **and print every `[Blocking]` that any of the PR's `### Code review` comments lists under `🔧 To fix`**, verbatim, marked `listed, not graded — /adw:pr-ready <N> grades them`, or `none listed` when there are none. All comments, not only the matching one: a `— remediation` comment that carries the SHA may list none, and reading it alone would print `none listed` over an earlier comment's `Blocking`. A silent exit reads as "reviewed and clean" when the comments it defers to may say the opposite — on Plantoes-app PR #1264 (2026-09-18) a `since:` pass left two `Blocking` unpushed under a blast-radius stop, and the next run would have exited here on that SHA with neither on screen. Otherwise warn-only (re-running on a new SHA is legitimate). **A `since:` pass skips this check**: `/adw:pr-ready` §3's closure check runs at the head cycle 2 just pushed, and cycle 2's `— remediation` comment names that SHA. **So does a run that carries the word `merge`** (the merge-consent re-run after a clean `apply` run stamped this SHA): it skips this exit and goes to Phase 7 steps 6–7, because a clean `apply` run ends at the merge gate and the SHA it stamped would otherwise make that gate unreachable.

4. Store `headRefName`, `baseRefName`, `title`, `body`, `url`. Set `WT=.claude/worktrees/pr-<PR_NUMBER>`.

5. **Worktree + symlink deps → follow review-core §1.1–§1.2** (idempotent add / reset, `git -C "$WT"`, never `cd`).

6. **Phase ledger → follow review-core §2.** Create one TaskCreate per phase below; mark `in_progress` before, `completed` after:
   - `Phase 1 — Setup`  *(Phase 0 precedes the ledger. **The driver creates it; a caller that dispatched one does not** — it runs no phases. review-core §2's "mandatory" binds whoever runs Phases 1–8, and the driver's `Phases:` line is what carries the result out to the human, since a ledger inside a subagent reaches nobody.)*
   - `Phase 2 — Scope`
   - `Phase 3 — Path`
   - `Phase 4 — Review`
   - `Phase 5 — Project checks`
   - `Phase 6 — Triage + self-heal draft`
   - `Phase 7 — Terminal action` (subject: `Phase 7 — Apply remediation` if `apply` set)
   - `Phase 8 — Cleanup`

---

## Phase 2 — Scope

**Default — the whole PR.** `$SCOPE_BASE` is `origin/<baseRefName>`:

```bash
git -C "$WT" diff $SCOPE_BASE...HEAD --name-only
git -C "$WT" diff $SCOPE_BASE...HEAD --stat | tail -1
```

**With `since:<sha>` — the delta only.** `$SCOPE_BASE` becomes `<sha>`, so the review grades
what changed *after* that commit instead of re-grading the whole PR. Everything downstream that computes from the diff
(layers, path score, the 4a agent's diff command, Phase 5's changed-file list) reads
`$SCOPE_BASE`. The audit gate does not: it always diffs against the PR base (`repo-profile §5`). A `since:` pass takes the single 4a lane regardless of tier (4a states the
branch). Anything added downstream must be checked against `$SCOPE_BASE` explicitly; "reads the
diff" is not the same as "can be scoped".

Two rules make the narrowing safe:

- **Files, not hunks.** Whatever the diff reports as changed, the reviewer reads those
  files' **complete current contents** — Phase 4a step 3b already requires this for
  handlers/services; under `since:` it binds for **every** changed file. A fix can break
  code it did not edit (PR #751's H2: two locally-correct hunks ~30 lines apart, the second
  made unreachable by the first). Hunk-scoped reading is what misses that class.
- **Never self-selected.** `since:` is passed in by a caller that knows what it already
  reviewed (`/adw:pr-ready` §3 hands it cycle 1's head SHA). A run may not narrow its own scope
  because the diff looked repetitive — a first pass is always the full PR.

Why this exists: an unscoped second pass re-reviews code the first pass already cleared,
and because an LLM pass over identical code returns a different sample of findings, "still
finding things" measures reviewer variance rather than PR instability. The delta shrinks
each cycle; the full diff does not, so only the narrowed form can converge.

Classify changed files by layer **per `repo-profile §13`** — its table maps pattern → layer →
standards doc, and its ignore list says what produces no layer. Do not restate either here.

**`layers[]` is empty ⟺ the diff has no reviewable code** (docs / `.claude` / `.agent`-only, or
nothing but ignored files). Phase 4 and Phase 7 both branch on this, so the emptiness is a computed
result, never a judgement.

**Output**: `changedFiles[]`, `stats` (lines added/removed), `layers[]` (set of touched code-layer names).

---

## Phase 3 — Path

If `mode` was forced (`light`, `full` or `panel`), use it. Otherwise score the diff against
**`repo-profile §14`**. Each row scores at most once.

**`>= 12` → panel. `5`–`11` → full. `< 5` → light.** Three disjoint ranges — evaluate them in this
order and stop at the first match; every score lands in exactly one. The thresholds are the
contract's, not the profile's — a profile tunes which signals score and by how much, never where
the bars sit.

**Size floor: more than 15 changed source files → `panel`, whatever the score.** A source file is a
file of `changedFiles[]` that maps to a `layers[]` layer (Phase 2). `/adw:pr-ready` §2 applies the same
floor when it computes the tier it passes in. A `since:` pass is exempt: it takes the single 4a lane
whatever the path (4a). The profile's size rows add at
most a few points, so without this floor a large diff in an area the profile does not score gets
one lane reading the whole diff. A forced `mode` still wins. Log it as
`Triage: score=<N>, <M> source files → panel (size floor)` in place of the decision line below.
`panel` is a *strict superset* of `full`: everything `full` does still runs, and Phase 4a is the one
thing that changes shape.

> **Why a third rung, and why 12.** Two rungs gave a 3-file handler change and an 89-file,
> 7,000-line change the same instrument: one agent, reading the whole diff serially, hunting
> everything at once. Measured across 133 Phase-4a lanes on one consuming repo, that agent's median
> cost was **$2.07** — but **9% of lanes cost ≥$8, median $18.31, up to $98.32**, and the expensive
> ones are exactly the large diffs. On that tail, splitting the lane three ways is **cheaper** than
> not splitting it, and it finishes in roughly half the wall clock because the three run in
> parallel. On a median PR the split would *add* cost, which is what the threshold is for. `12` put
> 22% of one repo's recent merges above the bar; re-measure on yours and tune the number, never the
> rung count.

> **A `full` score does NOT imply reviewable code exists.** A docs / `.claude` / `.agent`-only PR
> can score into `full` on `.claude` + size points alone (`.claude/commands/` `+3` **plus**
> `>500 lines` `+2` = 5) while `layers[]` stays empty. (`.claude/commands/` `+3` on its own is
> `< 5` → light; it takes the size rows to reach `full`.) Such a diff is still read by the 4a
> lane, which judges prose against the standards docs.

> **Every profile has one class that no gate reads, and `§14` scores it above the bar unaided.**
> Which class that is differs per repo — `§14` names it and says why. The invariant: a file class
> whose defects are invisible to every compiler, linter and audit must not depend on the diff also
> happening to be large to earn a full review, because that class is typically a handful of lines.
> Its matching `§13` layer row is not optional — without a layer, `layers[]` stays empty and the
> class is graded as prose, so the score buys nothing.

Log decision:
```
Triage: score=<N> → <light|full|panel>
  <point breakdown>
```

**Output**: `path = "light" | "full" | "panel"`, and **`panelRan = false`** — initialised here, on
every path, because Phase 6.0 reads it unconditionally and only 4a-panel ever sets it true.

---

## Phase 4 — Review

Both branches produce a single typed output:
`findings[] = [{file, line, description, severity, originalSeverity}]`.

`originalSeverity` is set equal to `severity` when the finding is created and **never rewritten**.
Only `severity` moves — a `repo-profile §15` upgrade at triage, a review-core §9 `OVERSTATED`
downgrade. `review-core §6.6` reads `originalSeverity`, so a finding that was ever `Blocking` keeps
its protection from calibration suppression no matter what later reclassified it.

### 4a — Single lane (`light`, `full`, and every `since:` pass)

**On `path == "panel"` and no `since:`, go to 4a-panel below** — its three lanes run **instead of**
this single lane. `light` and `full` both run this lane. **Under `since:` this lane runs whatever
the tier says**: a delta is small by construction, and three lanes over it is three agents reading
the same small thing.

Launch 1 Agent (`subagent_type: adw-reader` (adw-core §8), `model:` the `Lane tier` that `repo-profile §15`
names, else `sonnet` — adw-core §8); wait by `review-core.md` §10
(its step 2 write line goes at the end of the brief below; under `since:` the 5.3 agent shares this
wave, so `<N>` is 2):

> Review PR #<number> on `<headRefName>` (base: `<baseRefName>`).
> Worktree: `$WT`.
>
> Context: `<paste repo-profile §15's stack context verbatim>`. Weight
> `<paste §15's "weight above style polish" list verbatim>` above style polish.
>
> 1. Read diff: `git -C $WT diff <SCOPE_BASE>...HEAD` (Phase 2 — the PR base by default, or the `since:` SHA on a delta pass; substitute the resolved value)
> 2. Read every standards doc `repo-profile §2` names, from the worktree root.
> 3. Check: bugs, logic errors, convention violations, and every emphasis item §15 listed.
> 3b. **Composition check — read whole files, not only hunks.** `<paste §15's composition-check paragraph verbatim>` Defects *between* hunks are invisible to a hunk-scoped read.
> 3c. **Stale comments.** A comment next to changed code must still describe it. A doc comment that now contradicts the code it sits on is a `Warning`.
> 4. Ignore: pre-existing code, style nitpicks, missing tests in code that has none today. **Do NOT assume any gate will catch something on your behalf — establish what actually ran before you skip anything.** `repo-profile §9` is the CI coverage table: it says which events trigger a hosted run, which gates that run executes, and which §6-obligated gates it never touches. In a repo with no CI, or on a PR whose shape §9 excludes, `gh pr checks` reports **no checks — absent, not red**, and re-deriving type or lint errors is the only evidence that will exist. Where a run does exist, confirm it actually executed: `gh run view <id> --json jobs` — a gated-off job reports `skipped` with an empty `steps` array, which looks like a failure and is neither.
> 5. Return findings as a single fenced JSON block (` ```json `): `[{"file": "...", "line": 42, "description": "...", "severity": "Blocking"}]`. Severity ∈ `Blocking|Warning` — apply `repo-profile §15`'s Blocking severity classes, the silent-data-corruption entries included. No prose outside the block — only the JSON array.
> 6. Empty list → return `` ```json\n[]\n``` ``.

The parent skill extracts the fenced JSON block via `awk '/^```json$/,/^```$/'` (or equivalent) and parses it into `findings[]`.

**A findings block that does not parse is a failed lane, never zero findings.** The lane is told to
return `[]` when it finds nothing, so a missing block is not an empty result. No fenced ```` ```json ````
block, two of them, or JSON that is not an array of objects each with `file`, `line`,
`description` and `severity` (`Blocking` or `Warning`) → dispatch that lane once more, as its own
wave (review-core §10), with its brief unchanged and this line added at the end: `Your last return
had no parseable findings block: <the parse error, one line>. End with exactly one fenced json
block, [] when you found nothing.` A second failure is `NOT RUN — findings block unparseable`, and
review-core §10 step 5 applies: the review stops `REVIEW NOT COMPLETE`. 4a-panel Step 4 and 5.2 apply
this rule to each lane they parse.

The lane **does not post a PR comment**. Comment (if any) is posted by Phase 7.

### 4a-panel — Panel path (3 lanes, parallel)

Used when `path == "panel"` and no `since:` (Phase 3). Its three lanes replace the single 4a lane.
Set `panelRan = true` before dispatching, so Phase 6.0 can see it.

**A panel is only as deep as what it is obliged to check.** A lane asked to "hunt failures" produces a
category sweep unless something tells it *which* failure to hunt. Two inputs do that, and the first is
mandatory:

#### Step 1 — Match the structural checks (mechanical, mandatory)

Take **every `repo-profile §16.4` check** and test its trigger against the diff — each check names
its own trigger ("for a replace-array endpoint", "for a model-output write path", …). Every check
whose trigger matches is **assigned to the lane that owns the matching files** (per `§19`) and pasted
into that lane's prompt verbatim. **A matched check is an obligation, not a hint**: the lane must
return a verdict on it. **Phase 5.3 still runs the full `§16.4` list on every tier, `panel` included —
that is the floor and it never narrows (see 5.3).** This assignment is the added depth on top of it:
each matched check also gets an owner reading whole files, instead of one agent sharing its attention
across all of them.

This step is what turns a `§15` severity class into a detection. A severity line only upgrades a
finding that something already produced; with no detector behind it, it has nothing to upgrade.
**`repo-profile §15` classes are expected to name the `§16` row or `§16.4` check that detects them**,
and a class that names none is a convention finding (Phase 6.2), not a class the panel can enforce.

#### Step 2 — Read the diff, then derive the questions (bounded)

The driver reads `git -C "$WT" diff $SCOPE_BASE...HEAD --stat` and the **diff hunks of the six
non-test source files with the most added lines** — not whole files; the lanes read those. From that,
write **3–5 numbered questions per lane** that each hypothesise one specific failure in *this* diff,
naming the file and the input. "Can a row inserted by the background path between mount and Save be
deleted by the PUT in `handlers/x.ts`?" is a question. "Check for bugs" is not. The questions
**supplement** the Step-1 checks; they never replace one.

**Never put a suspicion's answer in a question.** "Check whether X is broken — it probably is,
because Y" returns Y and reads as confirmation, while the lane's independent work proves nothing.

#### Step 3 — Dispatch

**Launch 3 Agents in ONE message** (`subagent_type: adw-reader`, `model:` the `Lane tier`
that `repo-profile §15` names, else `sonnet` — adw-core §8) so they run
in parallel, then wait for all three by `review-core.md` §10 (one blocking call, re-issued per its step 4) — each brief
ends with "write your final report to `<OUT>/<lane>.md`", and the wait is one Bash call with
`timeout: 600000` and its deadline inside the command (§10 step 3, with `-ge 3`). Every brief this
file dispatches, in any phase, ends with `review-core.md` §11's brief floor, pasted.
Never poll: measured drivers spent 154–282 turns (65–77% of their cost) on `echo` while lanes ran.

| Angle | Owns | Reads |
|---|---|---|
| **A — correctness & data integrity** | every changed file in the layer with the most added lines, plus its tests | that subsystem end to end |
| **B — authorization, persistence, concurrency** | the `layers[]` entries `repo-profile §19` maps to this angle | those files plus the convention docs `§2` names |
| **C — architecture, coupling, scope** | the whole diff, `git -C "$WT" log $SCOPE_BASE..HEAD --oneline`, and the PR `title` + `body` | structure, not hunks |

**Every `layers[]` entry must reach a lane that READS it.** Angle C reads structure, not hunks, so it
is not a reading owner. Compute the assignment, then check the cover: **any layer claimed by neither
A nor B goes to A**, whatever its size. Without that rule a frontend layer in a mixed diff is owned by
nobody who reads it, and `§15`'s frontend items (`ui_standards`, TanStack keys, SSE cleanup) reach no
lane — silently, because each lane's own scope looks complete. Same reason `§15`'s emphasis list is
pasted **whole** into every lane instead of filtered to "the items that apply to your layers": that
filter is a judgement made before anyone has read the code, and it drops precisely the items whose
layer was mis-assigned.

**`repo-profile §19` owns the layer→angle map and this repo's per-angle file patterns** — the table
above deliberately names no layers, because a copy here would be a drift pair with the profile and
no gate on either side. Where a repo carries no `§19`, derive: angle A takes the largest-added-lines
layer, angle B takes every `layers[]` entry `§13` maps to a backend/auth/schema standards doc, angle
C takes everything — **and carry `repo-profile §19 absent — lanes derived` into Phase 7's `👍 OK`
bucket**, so a missing map is visible rather than silently approximated.

Hand each agent this prompt, substituting its own row:

> You are reviewing PR #<number> on `<headRefName>` (base: `<baseRefName>`), in the worktree `$WT`.
> Context: `<paste repo-profile §15's stack context verbatim>`.
>
> **YOUR ANGLE — <angle name>.** You own: `<the owned file list>`. Other lanes own
> `<the other two angles, named>`; follow a call chain into their files when you need to, but do not
> review them. **Do not re-run grep-shaped or lint-shaped checks** — a separate pass greps the diff
> for those. Everything that needs *reading and reasoning* on your files is yours, including:
> `<paste repo-profile §15's "weight above style polish" list IN FULL — do not pre-filter it>`.
>
> **Structural checks assigned to you — each needs a verdict:**
> `<paste each matched §16.4 check verbatim, or "none matched">`
>
> **Questions for this diff:**
> `<paste this lane's 3–5 derived questions>`
>
> 1. `git -C $WT diff <SCOPE_BASE>...HEAD --stat`, then read the **whole current contents** of every
>    file you own — not hunks. Two locally-correct hunks in one file can break each other.
> 2. Read the standards docs `repo-profile §2` names, from the worktree root.
> 3. **Hunt a reachable failing input.** For each risk, name an input or sequence a real user or
>    client can produce, and follow it to the consequence. A risk you cannot reach is not a finding.
>    A comment next to changed code that no longer describes it is a `Warning`.
> 4. **Do NOT assume a gate covers anything.** `repo-profile §9` is the CI table; "no checks" is
>    absent, not green.
>
> Output, in this order and nothing else:
> A. `VERDICT:` one line — `<the angle's verdict vocabulary>` — plus 3–5 sentences a non-specialist
>    can follow. Pick one and defend it.
> B. `CHECKS:` one line per assigned structural check — `holds` · `violated: <file:line>` ·
>    `not reachable here: <why>`. Every assigned check gets a line. None assigned → `none`.
> C. `WHAT IT DOES WELL:` up to 4 bullets, each naming a file.
> D. `FINDINGS:` a single fenced ```json block — `[{"file","line","description","severity"}]`,
>    severity ∈ `Blocking|Warning` per `repo-profile §15`'s Blocking classes. Every `violated` check
>    is also a finding here. Empty array if none. No prose outside the block.
> E. `SCOPE:` diff regions the PR body never accounts for, or `none`. (Angle C only.)
>
> Cite `file:line` for every claim. Do not pad. Do not run gates.

**Verdict vocabularies** (three values, no middle): A — `safe to ship unreviewed` / `risky but
bounded` / `should not ship as is`. B — `sound` / `has a gap` / `unsafe`. C — `good` / `acceptable` /
`should be better`.

#### Step 4 — Parse

- Extract each lane's fenced JSON from its `FINDINGS:` block (4a's rule for a block that does not
  parse: one re-dispatch with the parse error, then `NOT RUN`) and concatenate into `findings[]`. **Dedupe on `(file, line,
  rule-class)` with the HIGHER severity winning** — the same rule Phase 5.2 states for its own
  dedupe. The lanes overlap at the edges by design, so this is exactly the case it exists for: in
  concatenation order, angle A's `Warning` on a line would otherwise silently drop angle B's
  `Blocking` on the same line.
- **An assigned check with no `CHECKS:` line is `unanswered`**, and each one prints in Phase 7 as
  `<check> assigned to lane <X>, no verdict returned`. An obligation that can be skipped silently is
  not an obligation.
- Keep every lane's `VERDICT:` line and every `not reachable here` verdict — **review-core §9 attacks
  them**. A verdict nothing reads is decoration.
- Angle C's `SCOPE:` block becomes one `Warning` naming the unaccounted regions, or nothing.
- **Record the matching itself**, and carry it into Phase 7's `👍 OK` bucket as
  `§16.4: <N> of <M> checks matched and assigned, <K> answered`. Without it a driver that matched
  **zero** checks — because Step 1 was skipped, or the triggers were read carelessly — produces a
  report byte-identical to a diff that legitimately matched none, and the step that the whole panel
  design rests on cannot red. The unanswered-verdict line below only covers checks already assigned,
  so it cannot see a match that never happened. Same reason the `§19 absent` line exists.

The panel **does not post a PR comment** — Phase 7 does.

### 4b — No third-party plugin (removed)

Every path is graded by owned lanes: `light` and `full` by the single 4a lane, `panel` by the three
4a-panel lanes. `full` differs from `light` only in Phase 6.0 — its `Blocking` findings are attacked
by the refutation pass before anything is applied.

> **Why the `code-review:code-review` plugin was removed.** Measured over the 10 PRs after the panel
> landed: it produced 7 findings, all comment-length or docs-catalog nits, and **zero** of the real
> defects — every one of those came from the owned lanes or the refuter. It cost 9+N agents per run
> on top of the lanes, it could not be scoped to a `since:` delta, a clean run posted nothing and so
> read as "unavailable", its `### Code review` header collided with this file's own comments, and
> its source was unpinned, so an upstream edit changed this pipeline with no diff in any repo. Its
> three checks worth keeping now live here: the comment-length and analytics-catalog rules moved to
> the consuming repo's audit gate, and "stale comments" is item 3c of both lane prompts. Its
> confidence cutoff is replaced by the refutation pass, which rebuilds each chain instead of scoring
> it.

**Output**: `findings[]`.

---

## Phase 5 — Project-specific checks

The Phase 4 lanes cover general quality. This phase appends project-specific findings to the same array.

### 5.1 — Audit gate

```bash
git -C "$WT" status --short  # sanity
```

**`repo-profile §5` declares whether this repo has an audit-style gate, and the exact review-side
invocation if so.** Run it as written. Each failure → a finding with severity `Blocking`: an audit
encodes absolute rules, not preferences.

**Where `§5` says the repo has none, say so** — `audit: none in this repo` — and rely on §5.2's
rule tables, which are then the entire automated-convention surface. Never report a green for a
gate that does not exist.

### 5.2 — Convention checks (single sub-agent)

Spawn 1 Haiku agent (`subagent_type: adw-reader`, `model: haiku`; wait by `review-core.md` §10). Hand it: worktree path, `changedFiles[]`, and **`repo-profile §16.1`–`§16.3`
verbatim** — the repo's rule tables. The agent runs each check against changed files only and
returns findings `{file, line, description, severity}` where severity ∈ `Blocking|Warning`, as one
fenced ```` ```json ```` block (`[]` when none). A block that does not parse → 4a's rule.

Append to `findings[]`. **Dedupe across all sources** (audit first, then the Phase 4 lanes + this phase): drop later entries where `(file, line, rule-class)` collides with an earlier entry.
**Audit goes first, and on a collision the HIGHER severity wins** — audit findings are always
`Blocking`, so a light-agent `Warning` on the same line would otherwise suppress a `Blocking`
silently. Rule-class for Phase 5 entries = the rule number from `§16`; for upstream entries, infer
from the description.

The tables live in `repo-profile §16.1`–`§16.3`, grouped by layer. Do not restate them here and do
not invent rows: a rule the profile does not carry is a **convention finding** (Phase 6.2), not a
finding you grade on the spot.

### 5.3 — Structural checks (sub-agent verification, not grep)

Spawn 1 Sonnet agent (`subagent_type: adw-reader`, `model: sonnet`; wait by `review-core.md` §10) to verify cross-file and syntactic rules that a
grep cannot express. **Under `since:`, dispatch it in the same message as the 4a lane** — the two
are independent, so the driver waits once, not twice.

**Intent coherence** (every pass, **except** a `since:` pass where every subject in
`git -C "$WT" log $SCOPE_BASE..HEAD --format=%s` starts with `fix(review):` — computed, never judged:
those commits are the review's own remediation, and the body was read against the PR in cycle 1.
The skip prints as `Phases: … 5.3 intent coherence skipped — remediation-only delta`) — hand the agent the PR `title` + `body` from Phase 1, **and** the
output of `git -C "$WT" log $SCOPE_BASE..HEAD --oneline` and `git -C "$WT" diff $SCOPE_BASE...HEAD --stat`):
- Does the diff actually do what the PR says? Flag only a real mismatch: the stated goal is
  half-implemented (promises X, ships part of X), the diff carries stray changes unrelated to the
  stated goal, or the approach plainly can't achieve the stated goal. This is a *coherence* read,
  not a style/bug pass — one finding per mismatch, severity `Warning`, `description` naming the
  intent gap. **Phase 6 adjudicates the routing** (a scope mismatch is a genuine "is this the
  intended scope?" escalation; a clear small omission is a toFix) — don't pre-route here.
- **Account for every commit.** Return one verdict per commit — `accounted` or
  `unaccounted-by-the-body`. A commit whose subject names work the body never mentions is
  `unaccounted`, **however well-argued the body is**. Report the unaccounted set as ONE `Warning`
  naming them, not one finding per commit.
- Skip the *mismatch* half silently — no finding, no note — when the diff plainly matches the body,
  or when the body is empty/`title`-only. **The per-commit accounting never skips**: an empty body
  means every commit is unaccounted, which is itself the finding.

> **Why the commit list, and why "however well-argued".** The old instruction was "skip silently
> when the diff plainly matches the PR body", against a body the author wrote to argue the PR is
> correct. Agreeing is cheaper than checking, and the check could only ever notice a
> *contradiction* — it was structurally unable to notice an *omission*, because an omission looks
> exactly like a body that matches. A commit list either covers a commit or it does not, which is
> the same question with a mechanical answer. Observed: a 17-commit PR whose ~2,300-word body never
> mentioned 14 of them, including the largest single addition in the diff.

**Everything else: hand the agent `repo-profile §16.4` verbatim — on EVERY tier, `panel` included.**
That section is the repo's list of per-trigger structural checks ("for a new endpoint…", "for a new
migration…"), and it is not restated here. Run the entries whose trigger the diff matches; report the
rest as not applicable.

> **`panel` does not move this step, it doubles it — deliberately.** 4a-panel Step 1 also matches
> `§16.4` triggers and assigns each match to the lane that owns those files, so on a panel run a
> matched check is answered twice: once by a lane reading whole files (depth), once here (floor).
> **This phase is the floor and it never narrows.** 4a-panel's matching is a judgement about which
> lane owns which files, and a judged match that misses leaves the check unrun — which would make
> `panel` *narrower* than `full` for `§16.4`, the inverse of the strict-superset property Phase 3
> claims. The duplicate costs one Sonnet pass; dropping the floor costs the detection the whole
> panel design rests on. If the two disagree, the finding stands: report both and dedupe on
> `(file, line, rule-class)` with the higher severity winning.

Intent coherence stays in this file rather than in the profile because it is a property of *pull
requests*, not of a stack — it reads the PR body against its own diff and needs no repo knowledge.

**Output**: `findings[]` extended with project-specific entries.

---


## Phase 6 — Triage + self-heal draft

### 6.0 — Refutation (gated) → review-core §9

**Run it when `panelRan == true`** — computed, never judged, and gated on the *lanes having run*
rather than on `path`, because a `since:` delta collapses `panel` to one lane without clearing
`path` and must not pay for a refuter. **Also run it when `path == "full"`, no `since:`, and at least
one `Blocking` did not come from the 5.1 audit gate** — positive claims only (review-core §9's `full` row); this is the
false-positive filter a `full` run has, since a false `Blocking` costs a whole fix-verify-push
cycle. Follow **review-core §9**: dispatch **one agent on the top tier in `adw-core §8`'s tier
table — never the driver's own tier** (two when `Blocking` > 4) with the bare claims — never the
lanes' reasoning — apply the verdicts (`REFUTED` → not applied, still reported; `OVERSTATED` →
re-severitise while keeping the original severity pinned for §6.6; `CONFIRMED` → unchanged), and
fold any new findings it surfaced into `findings[]` before triaging — including every **refuted
negative**, which is a violation a lane claimed was absent and is graded by `repo-profile §15` like
any other finding, not filed under coverage. **A downgrade rewrites `severity` only**; §6.6 keeps
reading `originalSeverity`. With no `Blocking`, the claims
are the lanes' verdicts and their `holds` / `not reachable here` checks (§9). Log one line per
verdict. Neither condition holds → skip silently.

Findings array is now complete. **Read `.agent/review-calibration.md` from the main-repo working tree (review-core §6.1/§6.3 — resolve `$MAIN_REPO`, never `$WT`) before triaging** — when a finding matches a recorded class, bias the adjudication accordingly and note `per calibration: …` in the log. The hard guard binds (§6.6): an `apply`-direction calibration line never suppresses a `Blocking` finding or a blast-radius class.

### 6.1 — Action triage

**Adjudicate every finding per review-core §3** (apply / escalate / reject). code-review's routing labels:

| Bucket | Criteria |
|---|---|
| **toFix** (§3 *apply*) | All Blocking findings |
| **toFix** (§3 *apply*) | Warnings where the fix is small (≤2 files unrelated to the original feature) AND value is real — an audit catch, or any `repo-profile §16` row whose fix is a line or two with an obvious insertion point |
| **escalate** (§3 *escalate*) | Only what clears the **§3.1 bar** — *both* gates (under-determined by the repo · two defensible answers), and neither resolution rule disposes of it (cheap+reversible → do it with an undo offer; out of scope → reject). Typically zero per review; >2 means the bar wasn't applied — re-adjudicate |
| **reject** (§3 *reject*) | Not worth it / already covered — terse reason |

**The decide-or-escalate pass IS review-core §3, applied over the triage output** (not a separate step): before any finding stays an escalation, run it through the **§3.1 bar** — fail either gate, or fall to either resolution rule, and it is a `toFix` (applied in `apply` mode subject to the §7 stops; surfaced as a recommended fix in review-only mode) or a `reject`. Most "your call" items resolve to `toFix`.

**Under `since:`, match every finding against cycle 1's review** before it is posted. The lanes
stay blind to it (`/adw:pr-ready` §3: earlier findings never enter a lane prompt); the match happens
here, after the lanes return. Cycle 1's findings are the finding lines of every `### Code review`
comment on the PR, read fresh (`gh pr view <N> --json comments`), the `— remediation` ones included:
the comment template names no sha, so the comments themselves are the record. A finding whose
`(file, rule-class)` matches one of those lines (rule-class as Phase 5.2 infers it, for both sides)
is not posted again: print it on its report line as `seen in cycle 1 — <how cycle 1 settled it:
fixed, rejected, escalated>`. When unsure whether two lines are the same finding, they are not: a
missed match costs a repeated line, a false one hides a defect. No such comment → match nothing and
say so in Coverage.
A match never drops a `Blocking` that cycle 1 marked fixed: a Blocking that is back is posted, as
`back after cycle 1's fix`.

**Under `since:`, mark every finding `on delta line` or not**, before Phase 8 removes `$WT`: a
finding is on a delta line when its `line` falls in the `+` side of
`git -C "$WT" diff -U0 $SCOPE_BASE...HEAD -- <file>`, read from each `@@ … +<start>,<count> @@`
header (`<count>` omitted means 1). Print the mark on the finding's report line. `/adw:pr-ready` §3's
closure check decides convergence from these marks and has no worktree to recompute them.

**Specifically, these are NOT escalations — decide them:** which of two correct fixes is cleaner (pick one, note the other in the commit); whether a Warning is worth fixing (apply if small, reject if not); whether a convention you can read in one of `repo-profile §2`'s standards docs applies (read it); whether to fix something cheap and reversible (fix it, and say `— say "revert <x>" to undo`); whether a nice-to-have belongs here (reject: "out of scope — file it").

**Never present findings as a chooser/menu** — an `AskUserQuestion` "which should I fix?" or a numbered "pick one" list IS handing the user a raw list (§3). Adjudicate each finding yourself. A pure-Warning / zero-Blocking result normally means *apply the real ones, reject the rest* — not *ask which to apply*. Escalate ONLY genuine product/UX/business/operational calls, and only via the §5 surface (`AskUserQuestion` solely under `interactive`).

Log decision per finding:
```
Triage:
  [toFix]     <file>:<line> — <the §16 rule it violates> → <the fix>
  [escalate]  <file>:<line> — <what must be decided> (recommend: <default>)
```

### 6.2 — Convention update draft (§3 convention/lesson sub-case)

Look across `findings[]` for a pattern worth documenting. A candidate exists when **either** a generic anti-pattern repeats across the diff, **or** a single-instance anti-pattern is generic enough that recurrence is likely (grep-detectable, applies to any future handler/component).

**Adjudicate each candidate per the review-core §3 convention/lesson bar** — surface a **verdict + recommendation**, never a raw suggestion:

1. **Pick the target doc per `repo-profile §17`** — it maps the finding's surface to the doc that owns the rule. A repo with one numbered lessons list routes almost everything there; a repo with per-domain standards docs splits by layer. §17 says which this is.
2. **Grep the target doc first.** Already covered → `[Reject]`, cite the existing entry. Never restate an existing rule.
3. **Argue both sides against the §3 bar** (generic · detectable/teachable · recurrence-likely · not-covered · worth-its-weight · not-preference). Miss one → `[Reject]`, naming the failed criterion. On the fence → default `[Reject]`.
4. **Compose only the winners** — for an `Insert`, draft the entry (short rule + ✅/❌ snippet + ref, matching the target file's verbosity).
5. **Draft the enforcer** — only when `repo-profile §17.1` names an enforcement mechanism (an architecture test, an audit script). For each `Insert`, draft the check that turns the rule red, in that mechanism's shape, or state in one line why it cannot be checked mechanically (needs runtime state, product intent, or matches correct code). Either way, draft the `repo-profile §17.1` row that records it (its check, or its reason), so the map never drifts from the docs. A check that would red on the current base ships with a path allowlist, one reason per path — never a refactor in the same draft.

A second trigger, independent of the bar above: a `toFix` finding that breaks a rule **already written** in a standards or learning doc (`repo-profile §2`), where §17.1 lists no check for that rule. The rule is proven (the doc carries it) and the recurrence is proven (this PR broke it), so the lesson bar does not apply — review-core §3's `Enforce` bar does. Draft the enforcer and its §17.1 row: `[Enforce → <mechanism file>]`.

Output each as a one-line verdict:
- `[Insert → <target file>]` <one-line rule> — <the ≤1-line rationale that cleared the bar>. *(draft entry below)*
- `[Reject]` <pattern> — <failed criterion>.
- `[Enforce → <mechanism file>]` <rule it checks> — <one-line check shape>. *(draft check below)*

**Never auto-apply, even with `apply`** (review-core §3 — learning-doc edits need human sign-off). Surface `Insert` and `Enforce` drafts + a terse `Reject` list; the user approves each draft to land it. An enforcer is code, but it reds every future PR, so it takes the same sign-off as the rule it checks. An enforcer lands in its own PR, never in the PR under review: the mechanism file is often a gate file (`repo-profile §7`), and a PR that edits one cannot earn that gate's green.

`Insert` and `Enforce` entries both go in `conventionEdits[]`.

**Output**: `{toFix[], escalate[], conventionEdits[]}`.

---

## Phase 7 — Terminal action (branched on `apply`)

Phase 7 always runs.

### Output contract (every Phase-7 surface)

**The reader has 5 seconds.** The buckets tell them what happened; the closing `Next:` line — the last thing on screen — tells them what to do. Structure, in this exact order:

1. **Header** — `PR #<N>: <title> (<url>)`. One line.
2. **✅ Done** — concrete actions taken this run (fixes committed + pushed, comment posted, PR merged). In review-only mode (no `apply`) this bucket is titled **🔧 To fix** instead, and lists the clear-answer findings (every Blocking + high-ROI Warning) as `file:line — fix`.
3. **👍 OK** — reviewed and green, no action. **One line by default** — the §4 verification result. Add a named surface only when a reader would be surprised it passed; never enumerate what you checked.
   - **A gate that did not run is not an `👍 OK` line.** Where `repo-profile §6` obligated a gate for
     this diff and it could not run — no daemon, no database, no browser — it goes under **⏳ Your
     decision** as its own line (`<gate> not run: <why> — obligated by §6 for this diff`) **and it
     appears in the `Next:` line**. `👍 OK` means *reviewed and green*; filing a gate that never
     executed there inverts the one caveat the reader most needs.
   - **CI always prints, in one of two forms, never silence**: `CI: <job> green` / `CI: <job> RED` /
     `CI: not requested — <why, per repo-profile §9>`. An absent CI run is not a failure and not a
     pass; it is a coverage fact, and omitting it lets green local gates read as full coverage.
   - These two lines are **exempt from the one-line-per-item and ~15-line limits below**. That
     pressure is what pushes them into prose under the buckets, where nothing is read.
4. **⏳ Your decision** — the ONLY bucket that needs the human: escalations that cleared the **§3.1 bar**, each **one plain sentence + a recommended default**, plus convention `Insert` and `Enforce` drafts (never auto-landed — need sign-off).
   - **Coverage gaps go in their own labelled sub-block and are NOT counted in `<M>`**: an unrun
     obligated gate, a `§16.4` check assigned to a lane that returned no verdict, and a refuted
     `Blocking`. They are mechanically generated and cleared no §3.1 bar, so counting them there
     inflates the number §3.1 reads as evidence the bar was skipped (*">2 almost always means the
     bar wasn't applied"*) — on a mixed diff obligating three unrunnable gates, the count alone
     would push a reviewer to drop real escalations. Label it `— coverage` and keep `<M>` for
     genuine decisions.
5. **`Next:` line (LAST)** — **the single most important line in the report, placed last so it is what stays on screen.** One sentence naming the ONE thing the user does now, or that nothing is needed. It is a *directive*, not a summary. E.g. `Next: nothing — 3 fixes pushed, CI green. Say "merge" to ship.` / `Next: answer the 1 decision above, then re-run with apply.` / `Next: fixes pushed, but CI is red on <job> — not mine, look before merging.` If **⏳ Your decision** is empty and gates are green, `Next:` always resolves to a merge invite or `nothing`.

**Hard limits.**
- **The report IS the final message.** Not a block embedded in a summary — the header is the first line the user sees and the `Next:` line is the last. No preamble ("I've finished reviewing PR #742…"), no recap of what you did, no closing offer ("let me know if you'd like…"). Prose wrapped around the buckets is the verbosity, even when the buckets themselves are tight.
- **One line per item.** No sub-bullets, no nested detail, no evidence dumps. An item needing a paragraph to justify gets its paragraph in the PR comment or the triage log; the report gets its one line.
- **~15 lines total.** Longer than a screen has failed regardless of structure.
- **No diagnostics** — path/score, layers, phase narration, findings counts, and the rejected list stay in the triage log. Never in the report.
- Every bucket prints its header even when empty (`— none`; *Your decision*: `— none`).
- The `Next:` line is the final line of the report; nothing follows it. **Two** things are allowed between the last bucket and the `Next:` line, each one plain line: a calibration line recorded this run (§6.4 requires the echo) — `Calibration recorded: <line> — delete if wrong` — and, when the run was dispatched into a driver (Phase 0), the `Phases:` line that replaces the ledger — `Phases: 1-8 complete`, or naming every phase that did not run and why. Nothing else.

### 7a — `apply` set

**`apply` is the commit+push consent → review-core §8 declared auto-ship.** Step 4 (commit + push) runs automatically once §4 verification is green — no gate, no "shall I push?" (step 5's comment follows it). **The merge (steps 6–7) is NOT covered**: only the explicit word "merge" (or the Merge option under `interactive`) authorizes it. A declared no-browser skip routes visual QA to the human and blocks only the merge, never the apply/commit/push. A §7 safety stop overrides all of this → fall back to comment-only (7b) and say why.

1. **Apply fixes** in `$WT`, with the Edit and Write tools, one file at a time. Never apply a fix with a script that rewrites files (`python`, `sed -i`, a heredoc): a permission check refuses it, and 6 such refusals left two PRs `blocked` with their fixes unapplied (2026-09-20 to 10-01). **If `toFix` is empty** (a clean PR run with `apply`): there is nothing to apply, verify, commit or push — skip the rest of steps 1–5 (an empty index would make `git commit` error). **If any §7 blast-radius path or unresolved escalation is in play, take the review-comment path (7b) and post nothing here** — 7b posts the one comment. Otherwise **still post a comment**, then go to the merge gate (steps 6–7). The comment is 7b's "No findings → collapse" template, header exactly `### Code review`, with one extra line after the `**👍 OK**` line: `- Reviewed at <short-sha>`, where `<short-sha>` is the `headRefOid` short SHA re-read here and confirmed equal to the one read in Phase 1 (mismatch ⟹ the branch moved under you → re-fetch and re-review once; a second mismatch → §7 stop, post nothing). **A clean review is never silent**: with no comment, the PR carries no evidence it was reviewed at all, and `/adw:pr-ready` §5's timestamp floor reads the cleanest PRs as unreviewed and returns `blocked` (Plantoes-app PR #1318, 2026-09-21). The SHA is what lets Phase 1's "already reviewed at this SHA" check match on a re-run. For each `toFix`: edit, then re-run the relevant Phase 5 detection to confirm the violation is gone. If a fix balloons in scope, re-adjudicate it to *escalate* and note why.

2. **Verify → review-core §4** (smart verification — branches on `layers[]`). Stage the touched files first (`git -C "$WT" add <files>`) — the audit's staged mode reads only the index; step 4 commits exactly that set. Run from inside the worktree; each gate must pass with zero errors before push. **A docs / `.claude` / `.agent`-only remediation reports `verification: N/A — docs-only` (§4) — never a fabricated green.** Any failure → safety stop (§7). **Run every obligated gate except the ones `repo-profile §5` marks `[slow]`.** `/adw:pr-ready` §4 runs those at the pushed head (review-core §4). Write each marked gate as `<gate> skipped: slow` in the comment's `Verified:` field, list it under **⏳ Coverage** as `<gate> skipped: slow — /adw:pr-ready <N> runs it`, and name it in the `Next:` line before any merge invite: `Next: run /adw:pr-ready <N> (<gate> skipped: slow), then say "merge"`.

3. **Browser smoke (UI changes only) → review-core §4.** If `toFix` touched `src/`, click the affected flow, or (when no browser is available) declare the skip and add "human visual QA required" to the merge gate — never let the missing browser block the apply/commit/push.

4. **Commit + push → review-core §1.3.** Stage exactly the touched files, commit, `git -C "$WT" push origin HEAD:<headRefName>`. **Unconditional once step 2 is green** — `apply` already authorized it (§8).
   ```
   fix(review): apply code-review remediation

   Address blocking findings + high-ROI warnings from /adw:code-review.
   See PR comment for full triage.

   Co-Authored-By: Claude Opus 5 (1M context) <noreply@anthropic.com>
   ```
   **Re-runs are normal.** A later `/adw:code-review <N> apply` on the same PR produces a **new** commit + push — never amend, never force-push (§1.3). Before pushing, re-check `headRefOid` against the SHA read in Phase 1; a mismatch means the branch moved under you → re-fetch and rebase (`--force-with-lease` rejection = safety stop, §7).

5. **Post review comment** (new comment, not edit) — the §Output-contract buckets:
   ```
   ### Code review — remediation

   **✅ Done** (<N>) — pushed as <short-sha>
   - file:line — what changed

   **👍 OK**
   - Verified: <§4 result — one field per obligated gate, named as `repo-profile §5` names it (`<gate> skipped: slow` for a gate §5 marks `[slow]`, step 2), OR "N/A — docs-only, no code gates apply">
   - CI: <job green | job RED | not requested — why, per repo-profile §9>

   **⏳ Your decision** (<M>) — cleared the §3.1 bar; everything engineering-clear is in Done
   - file:line — one plain sentence of what to decide + recommended default
   - `[Insert → <target file>]` <one-line rule> — convention draft, needs your sign-off (not auto-landed)
   - `[Enforce → <mechanism file>]` <rule it checks> — enforcer draft, needs your sign-off (not auto-landed)

   **⏳ Coverage** — mechanically generated, NOT counted in <M>
   - <gate> not run: <why> — obligated by repo-profile §6 for this diff
   - <gate> skipped: slow — /adw:pr-ready <N> runs it
   - <§16.4 check> assigned to lane <X>, no verdict returned
   - refuted: <file:line> <claim> — <named guard / why unreachable>
   ```
   Then, **only if** a calibration line was recorded this run (§6.4), append one final line to that comment body: `Calibration recorded: <echoed line> — delete from .agent/review-calibration.md if wrong.` — omit it entirely otherwise.

6. **Pre-merge checks.** These gate the **merge only** — the remediation is already pushed (step 4).
   - CI: `gh pr checks <N>` — failing → **merge stop, not a push stop** (§7): keep the push, skip the merge gate, and make the failing job the report's `Next:` line.
     **Read `repo-profile §9` before interpreting the result.** "no checks reported" means CI was *not requested* or does not exist — **not** *failed* — and is never a merge stop. §9 also names any standing condition that reds a run for reasons that are not the code, and how to confirm it (`gh run view <id> --json jobs`, not the rollup).
   - Merge convention: `repo-profile §3` declares it. Confirm against the base's own history rather than trusting either — `git -C "$WT" log --format='%P' origin/<baseRefName> | head -5` (the PR's actual base, never a hardcoded branch name): 1 SHA/line = squash (`--squash`); 2 SHAs = merge (`--merge`).
   - Mergeability: `gh pr view <N> --json mergeable,mergeStateStatus`.
     - `MERGEABLE` + `CLEAN` → proceed.
     - `UNKNOWN` → GitHub is still computing mergeability. Re-query with a **non-foreground** wait (the harness Monitor/until pattern) — never a foreground `sleep` loop (blocked in some environments) — until it resolves or a bounded number of attempts pass. This step is the caller's, run in the top-level session that owns the merge gate; a driver never reaches it, so `Monitor` is allowed here. If still `UNKNOWN`, soft-stop and ask to re-run the merge once GitHub settles.
     - `CONFLICTING` → likely upstream squash. Rebase + `--force-with-lease`; conflict or lease rejection → safety stop.

7. **Confirm + merge → escalation surface per review-core §5.** The merge confirmation is an escalation of the "ship it?" decision — and **it is the report's `Next:` line, not a second block.** Do not print a separate "Ready to merge" panel restating what the buckets already show; that duplication is the verbosity the Output contract exists to kill.
   - **Default (no `interactive`)** → the `Next:` line carries the whole gate, in one sentence, naming any caveat: `Next: nothing — <N> fixes pushed, gates green. Say "merge" to squash into <base>.` / `Next: say "merge" to ship (visual QA not run — no browser; eyeball <flow> first).`
   - **`interactive` set** → surface via `AskUserQuestion` (recommended default first-listed).
   On confirm, one Bash call, the reviewed head's full sha written out as a literal (the head this report reviewed; `$MERGE_FLAG`'s word from step 6):
   ```bash
   R="$(git rev-parse --show-toplevel)"; C="<plugin>/scripts/adw-merge-gate.py"
   python3 "$C" merge --owner --repo "$(gh repo view --json nameWithOwner --jq .nameWithOwner)" --pr <PR_NUMBER> --head <reviewed head sha> --base <baseRefName> --profile "$R/.claude/adw/profile" --flag <squash|merge|rebase> --delete-branch
   ```
   The script merges into any base, the production branch (`repo-profile §3`) included, because the owner said merge (typed, or forwarded quoted by an orchestrator for a PR into the default base). It refuses a moved base and a head that moved since the review, never deletes a long-lived head branch, then runs `gh pr merge --match-head-commit` and reads the PR back. `merged <sha7>` is the merge. Any `hold …` line is no merge: print it as the `Next:` line with its default (a moved head → re-run the review). Never type `gh pr merge` in its place: where the repo installed the `adw-guard` hook (README, "Installing it in a repo") it is denied, and an owner who wants it anyway types `! gh pr merge …` at the prompt. Never force-merge, never bypass branch protection.

**Safety stops (apply branch) → review-core §7.** Two tiers:
- **Stops the push** (fall back to "post review comment + leave PR open", nothing committed): unfixable Blocking, failed §4 verification, undeclared skipped browser check, blast-radius path touched, `--force-with-lease` rejected.
- **Stops only the merge** (the remediation still commits + pushes): failing remote CI, declared browser skip, an unresolved escalation.

Document the stop reason in the Remediation comment **and** in the report's `Next:` line.

### 7b — `apply` not set

Inputs: `toFix[]`, `escalate[]`, `conventionEdits[]` (all surfaced in the comment — neither push nor merge runs). **Escalations follow review-core §5** (default: the "Your decision" block below; `interactive`: `AskUserQuestion`).

Post the review comment (the §Output-contract buckets; review-only ⟹ first bucket is **🔧 To fix**):
```bash
gh pr comment <PR_NUMBER> --body "$(cat <<'EOF'
### Code review

**🔧 To fix** (<n>) — clear-answer findings; re-run with `apply` to apply
- **[Blocking]** file:line — finding — convention ref
- **[Warning]** file:line — suggestion

**👍 OK**
- Checked <the repo-profile §2 standards docs>, <the §5 audit gate, or "no audit gate in this repo">, the §16 rule tables, and the §16.4 structural checks.

**⏳ Your decision** (<n>) — genuine product/operational calls only
- file:line — one plain sentence of what to decide + recommended default
- `[Insert → <target file>]` <one-line rule> (convention, needs sign-off)  ·  `[Enforce → <mechanism file>]` <rule> (enforcer, needs sign-off)  ·  `[Reject]` <pattern> — <failed criterion>

**⏳ Coverage** — mechanically generated, not counted in (<n>)
- <gate> not run: <why> — obligated by repo-profile §6  ·  <§16.4 check> unanswered  ·  refuted: <file:line> — <guard>

Generated with [Claude Code](https://claude.ai/code)
EOF
)"
```

`/adw:pr-ready` §5 collects the `- **[Blocking]**` lines of this template from every `### Code review` comment: keep that exact prefix.

**No findings → collapse** to the OK + empty-decision buckets: `### Code review` / `**👍 OK** — no issues. Checked <the same list as above>.` / `**⏳ Your decision** — none.` **7a's empty-`toFix` path posts this same template**, plus the `- Reviewed at <short-sha>` line 7a step 1 specifies, on its own line after the `**👍 OK**` line. A clean 7b run outside 7a carries no SHA line, so Phase 1's re-run check does not match it and a re-run re-reviews. Either way a clean run leaves a visible comment.

**Every path** posts this one template — `light`, `full` and `panel` alike. There is no second
reviewer comment to supplement or defer to.

### Terminal report (both branches)

Always print to terminal in the §Output-contract shape — header, then the three buckets, then the closing `Next:` line as the final line (each bucket header always prints, even empty). One line per item, ~15 lines total, no diagnostics, no prose outside the buckets:
```
PR #<N>: <title> (<url>)

## ✅ Done (<n>)      ← review-only mode: "## 🔧 To fix (<n>) — re-run with `apply`"
- <file:line — what changed, and that it's pushed>   |   — none

## 👍 OK
- Verified: <§4 result>
- CI: <job green | RED | not requested — why (repo-profile §9)>

## ⏳ Your decision (<n>)
- <file:line — one plain sentence + recommended default>
- `[Insert → <target>]` <one-line rule> — convention, needs sign-off
- `[Enforce → <mechanism>]` <rule it checks> — enforcer, needs sign-off
   |   — none

## ⏳ Your decision — coverage (not counted above)
- <gate> not run: <why> — obligated by repo-profile §6
- <§16.4 check> assigned to lane <X>, no verdict returned
- refuted: <file:line> <claim> — <named guard / why unreachable>
   |   — none

Phases: 1-8 complete
Next: <the ONE thing the user does now — or "nothing" + why>
```
Worked example (the common case — clean apply run):
```
PR #742: <title> (https://github.com/…/742)

## ✅ Done (2)
- <file>:<line> — <what changed> · pushed (a1b2c3d)
- <file>:<line> — <what changed> · pushed (a1b2c3d)

## 👍 OK
- Verified: <one field per obligated gate — this repo's names, from repo-profile §5> · browser skipped (no display)

## ⏳ Your decision (0)
- none

Next: say "merge" to ship — 2 fixes pushed, gates green; visual QA not run (no browser), eyeball the <flow> first.
```
Between the last bucket and the `Next:` line, print — each as ONE plain line, in this order, omitting either when it does not apply:
```
Phases: 1-8 complete                                  ← driver runs only (Phase 0); name any phase that did not run and why
Calibration recorded: <line> — delete if wrong        ← only if §6.4 recorded one this run
```
The `Next:` line stays the final line; nothing follows it.

---

## Phase 8 — Cleanup

**Follow review-core §1.4** (remove worktree if clean; warn and keep if dirty).
