# The rules of `commands/adw-build-loop.md`

A record of one change (plugin version 2.7.1), not a file to keep up to date: later changes to the contract
do not update it. It lists every rule of the file as it stood at `d898c00`. `L<a>-<b>` are line numbers in that
version (`git show d898c00:commands/adw-build-loop.md`), and each description is the old rule, sometimes with
its old reason in it. Under each rule are quotes from the file as this change left it: where the rule lives.
`no-rule` marks lines that hold none (frontmatter, headings, history, reasons). While the change was made the
list only grew: a rule found missing was appended with the next id, and no entry line was edited or removed.

## Preamble

- no-rule · L1-3 — frontmatter
- no-rule · L5-5 — title heading
- R001 · preamble · L7-8 — This file is part of the /adw:build contract: adw-build.md is its entry and its section map says when to read it; bare §N and Phase N mean that contract's sections, whichever file holds them.
  ⟦Part of the `/adw:build` contract; `adw-build.md` is its entry and its section map says when to read > this file. Bare `§N` and `Phase N` here mean that contract's sections, whichever file holds them.⟧

## §3 — the per-PR loop

- no-rule · L10-10 — heading
- R002 · §3 · L12-16 — The loop is implement with gates, verify, open PR, review, re-verify, then ready, blocked or failed; at most 3 fix cycles and 2 review cycles.
  ⟦implement ⟲ gates → verify → open PR → /adw:code-review ⟲ → re-verify → ready | blocked | failed⟧
  ⟦max 3 cycles max 2 cycles⟧
- R003 · §3 · L18-19 — A unit whose spec has a Visual scope table runs §3.2a between its gates and verify: render, compare and fix.
  ⟦A unit whose spec has a `## Visual scope` table runs §3.2a between its gates and verify: render, compare and fix.⟧
- R004 · §3 · L19-20 — The owner's visual sign-off, where repo-profile §23 asks for it, comes once, after the last unit.
  ⟦The owner's sign-off, where `repo-profile §23` asks for it, comes once, after the last unit (§3.2a).⟧
- R005 · §3 · L22-23 — An independent or final PR runs §3.8's smoke on its verified head after the state is decided; never a sub-PR.
  ⟦An independent PR or a final PR then runs §3.8's app smoke on its verified head, after the state above is decided, and never on a sub-PR.⟧
- R006 · §3 · L23-25 — A confirmed smoke defect starts a smoke fix cycle, at most two per PR (final PR: per code-changing owner reply), and each comes back through gates, verify and review.
  ⟦A defect the smoke's check confirms starts a smoke fix cycle, at most two per PR (on a final PR, per code-changing owner reply: Phase 4), and each cycle comes back through gates → verify → review.⟧
- R007 · §3 · L27-28 — Progress, not elapsed time, terminates a loop.
  ⟦**Progress, not elapsed time, terminates a loop.**⟧
- R008 · §3 · L28-30 — Record date +%s at PR start, which is this loop's first implementer dispatch, never gh pr create; the number is reported and never a trigger.
  ⟦Record `date +%s` at **PR start = this loop's first implementer dispatch (3.1)**, never `gh pr create` (3.5). That number is **reported, never a trigger**.⟧
- no-rule · L32-43 — history and reasons for having no clock
- R009 · §3 · L45-47 — At every phase boundary (gates, verify, PR open, review, re-verify) evaluate the six progress conditions and stamp date +%s; the evidence block's phase split is these stamps.
  ⟦**At every phase boundary (gates → verify → PR open → review → re-verify), evaluate the six progress conditions, and stamp `date +%s` at each** (the phase split the PR-body evidence block reports is exactly these stamps).⟧
- R010 · §3 · L48-49 — When a condition fires, finish the phase in flight, then abort to failed if the PR is not terminal, or to the verdict the script's line names.
  ⟦**Any one fires → finish the phase in flight, then abort → `failed` if the PR is not terminal** (or the verdict the script's line names, below)**:**⟧
- R011 · §3 · L51-51 — adw-state.py boundary evaluates the conditions, never a reading of the list.
  ⟦**`adw-state.py boundary` evaluates them, never a reading of this list.**⟧
- R012 · §3 · L51-54 — At each boundary make one Bash call with every value written out: the gate vector from the gates that ran (green, red or not-run) and the first red's command, test id and message, raw.
  ⟦At each boundary, one Bash call, every value written out (the gate vector from the gates that ran: `green`, `red` or `not-run` for each; `--red-cmd`, `--red-test` and `--red-message` the first red's gate command, test id or `TSxxxx`, and assertion message, raw: the script normalises it;⟧
- R013 · §3 · L54-56 — Pass --repeat on a boundary closing a fix cycle or a pushing review pass, --env-fault for a §3.3 environment fault, --smoke-restart at a smoke fix cycle's first boundary, --pr 0 before the PR opens.
  ⟦`--repeat` when the boundary closes a fix cycle or a review pass that pushed; `--env-fault` when §3.3 called the red an environment fault; `--smoke-restart` at a §3.8 smoke fix cycle's first boundary; `--pr 0` before the PR opens):⟧
- R014 · §3 · L58-61 — The boundary call is the fenced command.
  ⟦python3 "$S" boundary --slug <slug> --pr <N> --phase <gates|verify|pr-open|review|reverify> --gates <name=state,...>⟧
- R015 · §3 · L63-65 — The script reads the fix cycle from fix-attempt-N commits, keeps rows in adw-runs/<slug>/pr<N>.jsonl (--pr 0 rows per unit branch, moved when the PR opens), adds no row for a repeated call and prints one line.
  ⟦It reads the fix cycle from the branch's `fix-attempt-N` commits itself, keeps its rows in `<git-common-dir>/adw-runs/<slug>/pr<N>.jsonl` (adw-core §1; before the PR opens, `--pr 0` rows are kept per unit branch and move into it when the PR opens; the same call made twice adds no row), and prints one line.⟧
- R016 · §3 · L65-69 — ok means go on; fire <n> failed means finish the phase then failed; fire <n> blocked means blocked; fire 1 stop means the review cycle does not start and cycle 2's verdict stands; the why is the progress-conditions value.
  ⟦`ok boundary <b>/16 · …` → go on. `fire <n> failed — <why>` → finish the phase in flight, then `failed`. `fire <n> blocked — <why>` → `blocked`. `fire 1 stop — <why>` → the review cycle does not start, and cycle 2's verdict stands (§3.4). The `<why>` is the evidence block's `progress-conditions` value.⟧
- R017 · §3 · L69-71 — boundary error (exit 2) means the boundary is unchecked: print it as a note line and evaluate the list by hand at this one boundary against the file's earlier rows.
  ⟦`boundary error — <why>` (exit 2) → the boundary is unchecked: print it as a `note` line, and evaluate the list below by hand at this one boundary, against the earlier rows of that file (`cat` it).⟧
- R018 · §3 · L73-74 — Condition 1: fix cycle 4 never starts; cycle 3 runs and its exhaustion is failed.
  ⟦Fix cycle **4 never starts** — cycle 3 runs, and its exhaustion is `failed` (§3.2).⟧
- R019 · §3 · L74-78 — Condition 1: review cycle 3 never starts; cycle 2's verdict stands as /adw:pr-ready §3 returns it: ready when its report-only closure check finds nothing to apply, else blocked, not failed; that check cannot push and is no cycle.
  ⟦Review cycle **3 never starts** — cycle 2 runs, and its verdict stands as `/adw:pr-ready` §3 returns it: `ready` when its report-only closure check finds nothing to apply, otherwise **`blocked`**, not `failed` (§3.4 verdict routing). The closure check is not a cycle — it cannot push, so it crosses no boundary.⟧
- R020 · §3 · L78-80 — Condition 1: smoke fix cycle 3 never starts; a valid smoke row left after cycle 2 is blocked; the caps permit the cycle they name.
  ⟦Smoke fix cycle **3 never starts** (§3.8): a `valid` smoke row left after cycle 2 is `blocked`. The caps permit the cycle they name; this condition stops the one after it.⟧
- R021 · §3 · L80-83 — Condition 2: the same (gate command, first failing test id or TSxxxx, normalised message) at cycle N and N-1 fires, ahead of the 3-cap.
  ⟦The red at cycle N carries the same `(gate command, first failing test id or `TSxxxx`, NORMALISED assertion message)` as cycle N−1. Two consecutive matches fire it, *ahead* of the 3-cap.⟧
- R022 · §3 · L83-87 — Condition 2: normalise before comparing by stripping numeric and quoted-string literals; the test id must match too.
  ⟦**Normalise before comparing** — strip numeric and quoted-string literals, so `expected 3 to be 4` and `expected 3 to be 5` are the same signature. The test id must match too: a different test of the same gate does not fire it.⟧
- R023 · §3 · L88-92 — Condition 3: a gate green at N-1 and red at N is re-run alone once, then classified by §3.3 like any red; only a genuine red costs a fix cycle and an environment fault costs none.
  ⟦A gate **green** at cycle N−1 is **red** at cycle N. Re-run that gate alone once first, then route the red through **§3.3's environment classifier like any other** — a shared-cache flake between worktrees is an environment fault (`repo-profile §10`) and costs no cycle. Only a red §3.3 calls genuine consumes a fix cycle⟧
- R024 · §3 · L92-93 — Condition 3 terminates only on a second consecutive genuine regression.
  ⟦the condition terminates only on a *second consecutive* genuine regression (a single one is an ordinary fix cascade).⟧
- R025 · §3 · L93-98 — The gate vector is three-valued: §3.2 stops at the first red so later gates are not-run, and only green to red is a regression.
  ⟦The vector is **three-valued** (`green | red | not-run`): §3.2 stops at the first red, so downstream gates are `not-run`, and `not-run → red` is not a regression. Only `green → red` is.⟧
- R026 · §3 · L98-105 — Condition 4: any two fix-attempt commits with an empty diff fire; use the pairwise diff (the log tree form catches only A-B-A), with -C "$WT", the unit branch by name, never bare HEAD, and <BASE>^.
  ⟦For any two `fix-attempt` commits on the unit branch, `git -C "$WT" diff <ci> <cj>` is empty — the branch has returned to a tree it already had.⟧
  ⟦prefer the pairwise diff. **`-C "$WT"` and the unit branch by name, never bare `HEAD`.** `<BASE>^`, not `<BASE>`, so a revert all the way back to the base tree is visible.⟧
- R027 · §3 · L106-107 — Condition 4 exempts a deliberate git revert of a reviewer-rejected fix and a mutation-check restore.
  ⟦Exempt a deliberate `git revert` of a reviewer-rejected fix and a mutation-check restore.⟧
- R028 · §3 · L108-111 — Condition 5: two consecutive boundaries with an unchanged (HEAD, gate vector, PR state) triple; not-run counts as unchanged; a PR-body edit or base assertion is not advancement.
  ⟦Two consecutive boundaries at which the triple `(git rev-parse HEAD, gate exit-code vector, gh PR state)` is unchanged (`not-run` slots count as unchanged). Bookkeeping — a PR-body edit, a base assertion — is not advancement: it moves none of the three.⟧
- R029 · §3 · L112-119 — Evaluate condition 5 only at a boundary closing a repeat cycle, never on a first pass, which may legitimately change nothing.
  ⟦**Evaluate this ONLY at a boundary closing a REPEAT cycle** — a fix cycle, or a review pass that pushed. A first pass is a completion, and a completion may legitimately change nothing⟧
- R030 · §3 · L120-122 — Condition 6: 16 boundary crossings for one PR is blocked, not failed, with default re-run /adw:build <slug>; it is the last resort.
  ⟦**Boundary cap: 16 boundary crossings for one PR** → `blocked` (not `failed` — the work is gate-green, just unconverged), `default: re-run /adw:build <slug>`. It is the last resort, behind the other five.⟧
- R031 · §3 · L122-130 — Count boundaries, not minutes; the cap is sized above the legitimate maximum.
  ⟦Count boundaries, not minutes.⟧
- R032 · §3 · L130-133 — A smoke fix cycle restarts the boundary count (as Phase 4's answer commit does): its fix gates, verify and review count from zero, walks and check are not boundaries, and the smoke cap bounds the restarts.
  ⟦A §3.8 smoke fix cycle starts the count again, as Phase 4's answer commit does: its fix gates, 3.4 verify and 3.6 review are boundaries counted from zero, and §3.8's walks and check are not boundaries. Condition 1's smoke cap bounds how many times the count restarts.⟧
- R033 · §3 · L135-137 — The first pass of a mandatory stage always runs and no condition suppresses it: the 3.4 verify, the single 3.6 review and Phase 4's composition review.
  ⟦**The FIRST pass of a mandatory stage always runs, and no condition above suppresses it:** the 3.4 verify, the single 3.6 review, **and Phase 4's composition review**.⟧
- no-rule · L138-138 — history of skipped reviews
- R034 · §3 · L140-141 — 4 hours inside a single phase with no boundary crossed is failed, classified as an environment fault under §3.3.
  ⟦**One clock applies: 4 hours inside a single phase with no boundary crossed** → `failed`, classified as an environment fault under §3.3.⟧
- R035 · §3 · L141-144 — Never re-size the ceiling from per-PR totals.
  ⟦Never re-size it from per-PR totals.⟧
- R036 · §3 · L146-150 — The ceiling is evaluated at the next boundary as a post-hoc failed; it does not bound a subagent that never returns.
  ⟦The ceiling is evaluated at the *next* boundary, as a post-hoc `failed` classification rather than a live trigger: a subagent that never returns leaves the orchestrator waiting, and no check of any kind runs. It bounds a phase built of many returning calls, **not** a true hang.⟧
- R037 · §3 · L150-152 — A hung gate is bounded by the Bash timeout of 600000 ms and a port unit's backgrounded gate-mode build by its own deadline.
  ⟦A hung *gate* is already bounded — the `Bash` timeout maxes at 600000 ms, and a port unit's backgrounded gate-mode build by its own deadline (§3.1).⟧
- R038 · §3 · L152-154 — A live bound on subagent hangs, if ever wanted, is a Monitor poll from this top-level session, not a number here.
  ⟦A live bound on subagent hangs, if ever wanted, is a `Monitor` poll from this top-level session (`review-core.md` §10 exempts it), not a number in this paragraph.⟧
- no-rule · L155-156 — history of stalled subagents
- R039 · §3 · L158-159 — Every run-report PR line carries the minutes, and §3.4 puts it in the PR body; reported, not enforced.
  ⟦Every run-report PR line carries `· ⏱ <N>m`, and §3.4 lands it in the **PR body** (adw-core §7.2). Reported, not enforced.⟧
- R040 · §3 · L161-165 — Reading discipline: a file read in order to edit it stays inline; a read made to answer something is what a subagent returns.
  ⟦A file read in order to **edit** it stays inline, you need the content; a file read to **answer** something (does this symbol survive, which surfaces does this rename touch) is what a subagent returns in ~2 KB.⟧
- R041 · §3 · L165-168 — Check size first and narrow with offset, limit or grep; a small read stays inline rather than being dispatched.
  ⟦Check size first (`wc -c`/`wc -l`) and narrow with `offset`/`limit` or `grep` — a small read stays inline.⟧
- R042 · §3 · L168-169 — This governs the orchestrator's own reads; subagent spend is ruled by adw-core §8 by tier, not volume.
  ⟦This governs the orchestrator's own reads; subagent-internal spend is ruled by **adw-core §8** by tier, not by volume.⟧
- R043 · §3 · L169-170 — When measuring this, dedup by message.id.
  ⟦When measuring any spend here, dedup by `message.id`.⟧
- no-rule · L171-173 — reasons about re-reading the window
- R044 · §3 · L175-176 — Orchestrator discipline: dispatch, classify, count, record, nothing else.
  ⟦**Orchestrator discipline — dispatch, classify, count, record. Nothing else.** Three things this session never does:⟧
- no-rule · L177-178 — where the three behaviours were measured
- R045 · §3 · L179-181 — The orchestrator never runs a gate: the implementer runs §3.2's gates and returns an exit-code vector with tails, and 3.4's verifier re-executes them.
  ⟦**It never runs a gate.** 3.2's gates are run by the implementer in its worktree and returned as an exit-code vector with output tails; 3.4's verifier re-executes them;⟧
- R046 · §3 · L181-182 — §3.3's reproduce-at-base check goes to a model: sonnet relay.
  ⟦3.3's reproduce-at-base check goes to a `model: sonnet` relay.⟧
- R047 · §3 · L183-185 — It never reads the diff to second-guess a returned finding; a missing fact goes to a model: haiku look-up; no sed or grep over the worktree from this session.
  ⟦**It never reads the diff to second-guess a returned finding.** A finding names its file and line; if a fact is missing, a `model: haiku` look-up returns it in ~2 KB. `sed`/`grep` over the worktree from this session is the reading-discipline failure above, one level up.⟧
- R048 · §3 · L186-188 — Exception: the orchestrator itself runs and reads Phase 4's composition read (git show --cc or git merge-file replay); the rule above covers per-PR findings only.
  ⟦**Phase 4's composition read is the deliberate exception** — the `git show --cc` / `git merge-file` replay of a hand-resolved merge is the orchestrator's own act and is read by the one who did it; this bullet scopes per-PR findings only.⟧
- R049 · §3 · L189-190 — It never runs or reads /adw:code-review or /adw:pr-ready in its own window, except a repo-profile §25 review.
  ⟦**It never runs `/adw:code-review` or `/adw:pr-ready` in its own window, and never reads them** (a `repo-profile §25` review is the one exception: §3.6).⟧
- R050 · §3 · L190-193 — 3.4 and 3.6 each dispatch a driver.
  ⟦3.4 and 3.6 each dispatch a driver.⟧
- R051 · §3 · L195-196 — Every Agent call this loop makes declares model:; adw-core §8 owns the table: look it up, do not restate it or reason per dispatch.
  ⟦**Every `Agent` call this loop makes declares `model:` — adw-core §8 owns the table.** Do not restate it here and do not reason about the tier per dispatch: look it up.⟧
- no-rule · L197-199 — why the pin rule exists

## §3.1 — Implement

- no-rule · L201-201 — heading
- R052 · §3.1 · L203-204 — One implementer subagent per PR, in the provisioned worktree, pinned by the unit's depth: opus at D3, sonnet at D0-D2.
  ⟦One implementer subagent per PR, working in the provisioned worktree, **pinned by the unit's `depth:` per adw-core §8** — `model: opus` at D3, `model: sonnet` at D0–D2.⟧
- R053 · §3.1 · L205-207 — Its brief carries the wait line and the absolute path of review-core.md in the main plugin's commands folder.
  ⟦Its brief carries the same wait line as 3.6's driver brief ("wait for every agent you dispatch by `review-core.md` §10, never by polling") and the **absolute path** of `review-core.md` in the main plugin's `commands/` folder⟧
- R054 · §3.1 · L207-208 — Its brief ends, like every brief this contract dispatches, with review-core §11's brief floor, pasted.
  ⟦It ends, like every brief this contract dispatches, with `review-core.md` §11's brief floor, pasted (adw-core §8).⟧
- R055 · §3.1 · L209-209 — A grouped sub-PR takes the tier of its deepest unit.
  ⟦A grouped sub-PR takes the tier of its deepest unit.⟧
- R056 · §3.1 · L209-210 — D3 follows the plan file, D2 the spec's Implementation section, D0 and D1 the spec.
  ⟦D3 → follow the plan file; D2 → follow the spec's `## Implementation` section (adw-core §3); D0/D1 → implement from the spec.⟧
- R057 · §3.1 · L210-212 — A unit with a Visual scope table also gets §3.2a's loop, its table and repo-profile §23 in the brief.
  ⟦A unit whose spec has a `## Visual scope` table also gets §3.2a's loop, its table and `repo-profile §23` in the brief.⟧
- R058 · §3.1 · L213-213 — Units sharing a sub-PR: one commit each, in dependency order.
  ⟦Units sharing a sub-PR: **one commit each, dependency order**.⟧
- R059 · §3.1 · L213-214 — Keep the same implementer across fix cycles via SendMessage; the orchestrator counts the cycles.
  ⟦Keep the SAME implementer across fix cycles via SendMessage — the ORCHESTRATOR counts cycles.⟧
- R060 · §3.1 · L214-217 — A fix cycle reuses the implementer at its tier and is never re-dispatched higher; a second consecutive genuine regression is §3's stop condition.
  ⟦A fix cycle re-uses that implementer at the tier it was dispatched on; never re-dispatch a cycle at a higher tier to "try harder" — a second consecutive genuine regression is §3's stop condition, not a tier signal.⟧
- R061 · §3.1 · L219-220 — Where the profile has §24 the brief carries its Paths, its Regenerate command and the registry rule, which wins over any spec or plan step that says otherwise.
  ⟦Where the profile has §24, the brief carries its Paths and its Regenerate command, and this rule, which wins over any spec or plan step that says otherwise:⟧
- R062 · §3.1 · L221-223 — Never write by hand a count Regenerate writes; after the last edit and before each gate run, run Regenerate in the worktree and commit what it changed with the work (fix cycle: that cycle's commit).
  ⟦never write by hand a count that Regenerate writes. After the last edit and before each gate run, run Regenerate in the worktree, and commit what it changed with the work it follows (in a fix cycle, in that cycle's commit).⟧
- R063 · §3.1 · L223-224 — Regenerate only reads and writes files, so it is not a gate and needs no slot.
  ⟦Regenerate only reads and writes files, so it is not a gate and needs no slot (Phase 1).⟧
- no-rule · L224-225 — why registry files let units build in parallel
- R064 · §3.1 · L227-229 — The spec and plan live uncommitted in the main tree: pass their absolute main-repo paths in the implementer prompt; read-only access.
  ⟦The unit's spec/plan live UNCOMMITTED in the MAIN repo tree (`/adw:init` writes documents only): pass their absolute main-repo paths in the implementer prompt — read-only access breaks no isolation.⟧
- R065 · §3.1 · L229-231 — The implementer's first commit copies the spec (and the plan, D3 only) into the worktree at the same repo-relative paths.
  ⟦The implementer's FIRST commit copies the spec (and its plan file, D3 only) into the worktree at the same repo-relative paths⟧
- R066 · §3.1 · L233-234 — Once that commit exists the orchestrator deletes the unit's main-tree originals: rm of the exact spec and plan paths.
  ⟦**Once that commit exists, the orchestrator DELETES the unit's main-tree originals** (`rm` the exact spec/plan paths — untracked by contract, so no git surgery).⟧
- R067 · §3.1 · L234-238 — The PR branch carries them from then on, also for a failed or blocked PR.
  ⟦The PR branch is the carrier from here; a failed/blocked PR still holds them.⟧
- R068 · §3.1 · L238-240 — A unit with a PR is resumed by Phase 0 step 7, not its main-tree spec; extending an intent reads merged units' specs from git.
  ⟦a unit with a PR is enumerated via Phase 0 step 7, not via its main-tree spec — and extending an intent (adw-core §1.1) reads merged units' specs from git rather than the main tree.⟧
- R069 · §3.1 · L242-245 — D0 and D1 depth-envelope check after implement, before gates: a diff touching any trap domain of adw-core §3's D1 negative list halts blocked with the depth-escalation PR body.
  ⟦After implement, before gates: if the unit's diff touches any trap domain from adw-core §3's D1 negative list (`repo-profile §11` — any path prefixes plus the grep proxies, as pinned there), the depth promise is broken — halt `blocked`, PR body: `depth escalation — diff touched <path>; re-run /adw:init at plan`.⟧
- no-rule · L246-246 — why the envelope check reads the diff
- R070 · §3.1 · L247-247 — The envelope check counts production files only.
  ⟦Count **production** files only, as adw-core §3 does.⟧
- R071 · §3.1 · L247-250 — Exceeding the 4-production-file bound without a trap domain does not bounce; the run-report line carries the depth-envelope flag.
  ⟦A diff exceeding the ≤4-production-file bound WITHOUT touching a trap domain does not bounce — it carries `· ⚠ depth envelope: N source files (spec promised ≤4)` on its run-report PR line.⟧
- R072 · §3.1 · L252-253 — A port unit's check replaces the D0 and D1 envelope check.
  ⟦**Port units (`shape: port`, adw-core §3).** This replaces the D0/D1 depth-envelope check above for a port unit.⟧
- R073 · §3.1 · L253-254 — A port unit's implementer brief carries repo-profile §20, the spec's Screens table and the port loop.
  ⟦The implementer's brief carries `repo-profile §20` and the spec's `## Screens` table, and this loop:⟧
- R074 · §3.1 · L254-258 — With deferred rows, first one gate-mode run of §20 Renders then Score on each of those rows, joined with ;, never the fail-closed verify, measures them into the table; a missing score stays deferred, never guessed.
  ⟦if the table has `deferred` rows, first one gate-mode run of §20's Renders command and then its Score command on each of those rows (joined with `;`, never the fail-closed `verify`, which stops at its first miss) measures each into the table (a row whose score is missing from the log stays `deferred`, never a guessed number)⟧
- R075 · §3.1 · L258-258 — The baselines are committed on their own as docs(spec): baselines after the spec-copy commit.
  ⟦committed on its own as `docs(spec): baselines` after the spec-copy commit;⟧
- R076 · §3.1 · L258-261 — Then render every screen in one fast-mode build, score all, fix every independent cause and repeat until each passes or §20's stop rule stops; then one gate-mode round, which is the grade.
  ⟦then render every screen in one fast-mode build, score them all, fix every independent cause the images show, repeat until each screen passes, or §20's stop rule (which names a round cap) stops the loop; then one gate-mode round, which is the grade.⟧
- R077 · §3.1 · L261-262 — The implementer returns the number of rounds across all fix cycles, for the evidence block.
  ⟦The implementer returns the number of rounds it ran across all fix cycles, for the evidence block.⟧
- R078 · §3.1 · L262-264 — Every gate-mode run of a port unit (baseline, grade verify, mutation fallback, §3.4 verifier) goes through the gate-mode wait, with the verify command being whichever command that run is.
  ⟦**Every gate-mode run of a port unit** — the baseline measurement, the grade round's `verify`, §3.2's mutation fallback (aggregate check) and §3.4's verifier run — goes through the gate-mode wait below (`<the verify command>` there is whichever command that run is).⟧
- R079 · §3.1 · L264-267 — A screen still over its ceiling after the grade round halts blocked with the port-not-converged line: an owner decision, not a fix cycle.
  ⟦A screen still over its ceiling after the grade round halts `blocked` — `port not converged — <every screen over its ceiling, with its mismatch and ceiling>; default: re-run /adw:init to extend this intent with a fix-up unit for those screens`, an owner decision, not a fix cycle.⟧
- R080 · §3.1 · L267-267 — The unit does not skip review: it goes through 3.4, 3.5 and 3.6.
  ⟦**It does not skip the review.** The unit goes on through 3.4, 3.5 and 3.6 like any unit.⟧
- R081 · §3.1 · L267-269 — Its render gate is red by construction: never fed back as a fix cycle, never classified by 3.3, and the unit lands blocked with that reason whatever the verifier and driver return.
  ⟦Its render gate is red by construction: that red is never fed back as a fix cycle and never classified by 3.3, and the unit lands `blocked` with this reason whatever the verifier and the driver return.⟧
- no-rule · L270-270 — history of PRs merged without review
- R082 · §3.1 · L270-272 — To name every such screen run Score on each row once more, joined with ;; a missing score is unmeasured and the halt says so.
  ⟦To name every such screen, run §20's Score command on each row once more, joined with `;`. A row whose score is missing from the log is unmeasured, and the halt says so instead of guessing a number.⟧
- R083 · §3.1 · L272-274 — A port unit's envelope check swaps the file bound for §20's port surface: a production path outside it, or any trap domain, halts blocked with the shape-escalation line.
  ⟦The envelope check swaps the file bound for §20's port surface: a production path outside it, or any trap domain, halts `blocked` — `shape escalation — diff touched <path>; re-cut the behaviour as a D2 unit`.⟧
- R084 · §3.1 · L276-277 — A gate-mode build runs in the background and its exit code is read from a file.
  ⟦A gate-mode build can outlast the `Bash` timeout (600000 ms), so it runs in the background and its exit code is read from a file.⟧
- R085 · §3.1 · L277-279 — Launch in one Bash call that prints the directory, pid and start time; copy all three as literals into every later call.
  ⟦Launch, in one Bash call that prints the directory, the pid and the start time — copy all three as literals into every later call, since shell variables do not survive between calls:⟧
- R086 · §3.1 · L281-283 — The launch command is the fenced block.
  ⟦D="$(mktemp -d)"; ( ( <the verify command> ); echo $? >"$D/exit.tmp" && mv "$D/exit.tmp" "$D/exit" ) >"$D/log" 2>&1 & echo "$D $! $(date +%s)"⟧
- R087 · §3.1 · L285-288 — Wait in one Bash call with timeout 600000, re-issued until it prints exit or DEADLINE; one call ends within 270 s; <n> is §20's Gate mode maximum minutes written as a number.
  ⟦Then wait, in one Bash call with `timeout: 600000`, re-issued until it prints `exit`, or `DEADLINE` (one call ends within 270 s, as in `review-core.md` §10 step 3; `<n>` is §20's Gate mode maximum minutes, written in as a number):⟧
- R088 · §3.1 · L289-291 — The wait command is the fenced block.
  ⟦lim=$(( <start> + <n> * 60 )); end=$(( $(date +%s) + 270 )); [ "$end" -gt "$lim" ] && end=$lim; until [ -s "<D>/exit" ]⟧
- R089 · §3.1 · L293-294 — exit <code> is the result; scores are in the log tail and more of the log is read when a row is missing.
  ⟦`exit <code>` is the result, and the scores are in the log tail; read more of `<D>/log` if a row is missing.⟧
- R090 · §3.1 · L294-299 — On DEADLINE kill the whole process tree in one Bash call with the fenced command.
  ⟦On `DEADLINE`, kill the whole tree, in one Bash call:⟧
  ⟦tree() { echo "$1"; for c in $(pgrep -P "$1"); do tree "$c"; done; }; kill $(tree <pid>) 2>/dev/null⟧
- R091 · §3.1 · L301-302 — Then return gate-mode build exceeded <n> min, which the orchestrator classifies as an environment fault, not a red.
  ⟦and return `gate-mode build exceeded <n> min`: the orchestrator classifies it an environment fault (§3.3), not a red.⟧
- R092 · §3.1 · L302-303 — Never poll with echo calls.
  ⟦Never poll with `echo` calls.⟧
- R093 · §3.1 · L303-306 — Every agent running a gate-mode build (implementer, 3.4 verifier briefed by the verify or review driver from this session's brief, adw-init port author) pastes these commands and §20's Gate mode row and needs no other file.
  ⟦The brief of every agent that runs a gate-mode build — the implementer, the §3.4 verifier (its brief is written by the §3.4 verify driver, or by the §3.6 driver on the post-review pass, each from the brief this session gave it) and `/adw:init`'s port author — pastes these commands and §20's Gate mode row, and needs no other file for it.⟧

## §3.2 — Gates

- no-rule · L308-308 — heading
- R094 · §3.2 · L310-312 — Gate list and order live in repo-profile §5, obligations in §6, single-test traps in §12, environment faults in §10, provisioning in §4; read them before the first gate.
  ⟦The gate list and its ordering live in `repo-profile §5`; which gates a given diff obligates lives in `§6`; the single-test invocation traps in `§12`; the environment-fault list in `§10`; worktree provisioning in `§4`. Read them before the first gate — they are the contract.⟧
- R095 · §3.2 · L312-313 — <BASE> is adw/<slug> for a sub-PR, otherwise the chain's origin base.
  ⟦`<BASE>` is `adw/<slug>` for a sub-PR, otherwise the chain's origin base.⟧
- R096 · §3.2 · L315-316 — The implementer runs the gates, and its brief carries the list, order, obligation rule, slow rule and, when §5 names a gate script, review-core §4's gate-script rule read alone; it returns the exit-code vector with each red's tail.
  ⟦**The implementer runs them** — the list, the order, the obligation rule, the `[slow]` rule below and, when `repo-profile §5` names a gate script, review-core §4's gate-script rule (read that section alone, as the entry file says) go in its brief — and returns the exit-code vector with the tail of each red.⟧
- R097 · §3.2 · L316-319 — The orchestrator classifies, counts and feeds back and does not re-run a gate to check the report; independence is 3.4's job.
  ⟦The orchestrator classifies (3.3), counts, and feeds back; it does not re-run a gate to check the report. Independence is 3.4's job.⟧
- R098 · §3.2 · L319-319 — The mutation check is the implementer's too, and 3.4's verifier repeats it.
  ⟦The mutation check below is the implementer's too; 3.4's verifier repeats it.⟧
- R099 · §3.2 · L321-322 — A gate marked [slow] belongs to 3.4's verifier; the implementer runs every other obligated gate.
  ⟦**A gate `repo-profile §5` marks `[slow]` belongs to 3.4's verifier, not to the implementer.** The implementer runs every other gate the diff obligates.⟧
- R100 · §3.2 · L323-325 — The implementer returns <gate> skipped: slow for each, counted as not-run for §3, iterates on the unit's verify meanwhile, and the verifier runs the marked gate.
  ⟦It returns each marked gate as `<gate> skipped: slow` in its vector, and that slot counts as `not-run` for §3's conditions. The unit's `verify` is what the implementer iterates on meanwhile (adw-core §2). 3.4's verifier runs the marked gate (`/adw:pr-ready` §4.3).⟧
- R101 · §3.2 · L325-327 — Exception: in a fix cycle started by a marked gate's genuine red, the implementer runs that gate after its fix.
  ⟦**One exception:** in a fix cycle that a marked gate's genuine red started, the implementer runs that gate after its fix, to confirm the fix.⟧
- R102 · §3.2 · L327-328 — A red that starts no fix cycle starts no such run: port render red, pr-ready §4.2 clean-checkout evidence, baseline red.
  ⟦A red that starts no fix cycle starts no such run: a port unit's render red (§3.1), `/adw:pr-ready` §4.2's clean-checkout evidence, and a baseline red (§3.3).⟧
- R103 · §3.2 · L328-331 — A skipped: slow slot is not a missing row (that rule is for the verifier's report) and does not hold back the mutation check.
  ⟦A `skipped: slow` slot is not "a report missing an obligated gate's row". That rule is for the verifier's report (§3.4), not for the implementer's vector. A `skipped: slow` slot does not hold back the mutation check below either⟧
  ⟦"the gates first go green" means every gate the implementer runs.⟧
- R104 · §3.2 · L333-336 — Cheapest gate first.
  ⟦**Cheapest first.**⟧
- R105 · §3.2 · L337-338 — Conditional gates are computed from git diff --name-only <BASE>...HEAD, never judged; a gate the diff reaches is not optional.
  ⟦**Conditional gates are computed from `git diff --name-only <BASE>...HEAD`, never judged.** A gate the diff reaches is not optional because it looks unrelated to the change.⟧
- R106 · §3.2 · L339-341 — A gate that inspected nothing is not a pass; §5 states how to opt into an empty scope, and the opt-in is never used to turn a real code change green.
  ⟦**A gate that inspected nothing is not a pass.** Where a repo's audit-style gate can be handed an empty scope, `repo-profile §5` states how to opt in explicitly. Never use that opt-in to turn a real code change green.⟧
- R107 · §3.2 · L342-342 — Mutation check: the unit's verify must be able to fail.
  ⟦**Mutation check (design §2.2(5)) — the unit's `verify` must be able to fail.**⟧
- R108 · §3.2 · L343-347 — Commit first and never neutralise uncommitted work, because the restore replays a real commit and would silently replay <BASE>.
  ⟦**Commit first — never neutralise uncommitted work.** The restore step below is `git checkout <unit-branch> -- <path>`, which replays a real commit; run it against a `<unit-branch>` that never received the WIP and it silently replays `<BASE>` instead⟧
- R109 · §3.2 · L347-350 — git stash is not the fix: it is banned, and with no commit yet it empties the diff and skips the check.
  ⟦`git stash` is not the fix: `adw-build.md` bans it (repo-global, shared across worktrees).⟧
- R110 · §3.2 · L350-354 — Commit the current state; a wip: commit is fine if squashed or amended into the implementation commit before §3.4 derives $VSHA, never after; the prefix keeps it out of the cycle counters.
  ⟦Commit the unit's current state instead — a throwaway `wip:`-prefixed commit is fine (squash or amend it into the unit's implementation commit before §3.4 derives `$VSHA` — never after, or the rewrite mismatches the pinned head and the unit goes `blocked` at merge; the `wip:` prefix keeps it out of the `fix-attempt-N` / `fix(review):` counters).⟧
- no-rule · L355-358 — the incident that lost a file
- R111 · §3.2 · L358-361 — Once the gates first go green and the state is committed, neutralise the changed production files (tests stay), scoped by git diff --name-status <BASE>...HEAD.
  ⟦Once the gates first go green **and the unit's current state is committed**, neutralise the unit's changed PRODUCTION files (tests stay), scoped by `git diff --name-status <BASE>...HEAD`⟧
- R112 · §3.2 · L362-364 — M and D paths: git checkout <BASE> --. A paths: git rm -qf in the worktree.
  ⟦`M`/`D` paths → `git checkout <BASE> -- <path>` · `A` paths → `git -C <worktree path> rm -qf -- <path>`.⟧
- R113 · §3.2 · L364-365 — Re-run the unit's verify: it must go red.
  ⟦Re-run the unit's `verify` command — it MUST go red.⟧
- R114 · §3.2 · L365-367 — Restore: M and A by checkout <unit-branch> (verify worktree: $VSHA), D by git rm again; then status --porcelain must print nothing.
  ⟦Then restore the mirror image: `M`/`A` → `git checkout <unit-branch> -- <path>` (in a verify worktree: `$VSHA`) · `D` → `git -C <worktree path> rm -qf -- <path>` again. After the restore, `git -C <worktree path> status --porcelain` must print nothing.⟧
- R115 · §3.2 · L367-369 — Write the worktree path as a literal and never delete with rm.
  ⟦**Write the worktree path out as a literal, and never delete with `rm`.**⟧
- R116 · §3.2 · L369-371 — Neutralisation is file-level, accepted for grouped units sharing a file: the check asserts only that each verify can fail.
  ⟦(Neutralisation is file-level, also for grouped units that share a file: the check asserts only that each verify CAN fail.)⟧
- R117 · §3.2 · L372-373 — A port unit runs the check and the sweep with verify in §20's fast mode.
  ⟦**A port unit runs this check, and the per-file sweep, with its `verify` in `repo-profile §20`'s fast mode.**⟧
- R118 · §3.2 · L373-376 — Run fast-mode verify on the unneutralised code first; if not green, run the whole check in gate mode, aggregate only, skip the sweep, and the PR line carries the sweep-skipped flag.
  ⟦Run the fast-mode `verify` on the unneutralised code first: if it is not green there, run the whole check in gate mode instead, aggregate check only: the per-file sweep is skipped and the PR line carries `· ⚠ sweep skipped (gate mode)`.⟧
- R119 · §3.2 · L376-377 — §3.4's verifier repeats the check the same way and still runs verify once in gate mode; gate-mode runs use §3.1's wait.
  ⟦§3.4's verifier repeats the check the same way and still runs the unit's `verify` once in gate mode. Each gate-mode run uses §3.1's wait.⟧
- R120 · §3.2 · L378-379 — A verify still green against neutralised code is a genuine red fed to the implementer: the test is wrong and it counts as a fix cycle.
  ⟦A verify still green against neutralised code is vacuous — feed it to the implementer as a genuine red (the test, not the code, is wrong; it counts as a fix cycle).⟧
- R121 · §3.2 · L380-381 — Skip the check only for verify forms with no test to mutate (tsc or grep proofs); the 3.4 verifier's re-run includes it.
  ⟦Skip only for verify forms with no test to mutate (tsc/grep proofs — design §5.2's human-owned residue); the 3.4 verifier's re-run includes this check.⟧
- no-rule · L382-383 — why the gate makes D0 and D1 safe
- R122 · §3.2 · L384-385 — Then iterate per file, skipped only in a port unit's gate-mode fallback: neutralise each production file alone and re-run verify.
  ⟦**Then iterate per file** (skipped only in a port unit's gate-mode fallback, above): neutralise each changed production file ALONE and re-run `verify`⟧
- R123 · §3.2 · L385-388 — A file that stays green alone is mutation-blind: carry the flag on the PR and run-report line; aggregate green is the hard red, per-file blindness is a flag.
  ⟦a file whose lone neutralisation leaves verify green is mutation-blind; carry `· ⚠ mutation-blind: <path>` on the PR/run-report line. Aggregate-green stays the hard red; per-file blindness is a flag, not a bounce.⟧
- no-rule · L389-390 — how often mutation-blind fires
- R124 · §3.2 · L391-391 — No clock may cut this check; the port gate-mode fallback is the one flagged carve-out.
  ⟦**No clock may cut this check** (a port unit's gate-mode fallback is the one flagged carve-out).⟧
- no-rule · L392-395 — why no clock cuts the sweep
- R125 · §3.2 · L396-396 — Bound by file count: the sweep is mandatory at D0 and D1, port fallback excepted.
  ⟦**Bound it by file count instead: mandatory at D0/D1** (a port unit's gate-mode fallback excepted)⟧
- R126 · §3.2 · L396-398 — Above 2 changed production files (the count, not the depth) iterate 8 files and report what was covered with the per-file flag.
  ⟦above **2 changed production files** (the count, not the depth) iterate **8 files** and report what you covered — `· ⚠ mutation per-file 8/31`.⟧
- R127 · §3.2 · L399-401 — Select the 8 by inverse test proximity, never diff size: files with no sibling __tests__ entry and no same-name test file first, remaining slots by delta.
  ⟦**Select those 8 by inverse test proximity, never by diff size:** changed production files with no sibling `__tests__` entry and no same-name `*.test.*` first, remaining slots by delta.⟧
- no-rule · L402-404 — why proximity and not size
- R128 · §3.2 · L405-407 — The covered/total ratio goes in the PR body's evidence block, never terminal-only.
  ⟦The covered/total ratio goes in the PR body's evidence block (§3.4), never terminal-only.⟧
- R129 · §3.2 · L408-411 — Narrow the e2e spec selection to the touched surfaces rather than dropping the gate, and carry the e2e-narrowed flag.
  ⟦**narrow the spec selection to the touched surfaces rather than dropping the gate** (design §4.2), and carry `· ⚠ e2e narrowed to <specs>`.⟧
- R130 · §3.2 · L411-415 — An e2e red that reproduces at <BASE> skips the e2e gate for this unit, carries both flags, and never terminates a unit.
  ⟦Baseline-red e2e (the red reproduces at `<BASE>`, by §3.3's test) ⇒ skip the e2e gate for this unit and carry `· ⚠ no trustworthy gate sees this unit's correctness` beside §3.3's `· ⚠ baseline red` flag; a baseline-broken suite never terminates a unit.⟧
- R131 · §3.2 · L416-417 — Gate commands with cd run as subshells against the worktree path, never a bare persistent cd.
  ⟦Gate commands with `cd` run as subshells against the worktree path — never a bare persistent `cd`.⟧
- R132 · §3.2 · L418-419 — Each red gate goes to the 3.3 classifier first; a genuine one is fed to the implementer.
  ⟦Each red gate → Phase 3.3 classifier FIRST → if genuine, feed the output to the implementer⟧
- R133 · §3.2 · L419-421 — Each fix is its own commit fix-attempt-N: <what>, re-run from the failed gate; the third cycle exhausted is failed.
  ⟦fix lands as its own commit `fix-attempt-N: <what>`⟧
  ⟦re-run from the failed gate. Third cycle exhausted → `failed`.⟧
  ⟦(a failed PR must be reviewable as `feat` + `fix-attempt-1..3`, never one blob)⟧

## §3.2a — Visual verify

- no-rule · L423-423 — heading
- R134 · §3.2a · L425-426 — Where §23 exists and a unit's spec has a Visual scope table with at least one row, §3.2a runs between the gates and verify.
  ⟦Where `repo-profile §23` exists and a unit's spec has a `## Visual scope` table with at least one row, §3.2a runs between this unit's gates and its verify.⟧
- R135 · §3.2a · L426-428 — Read adw-build-visual.md in full before writing the implementer brief, which carries the loop, unless read and not compacted since.
  ⟦Its text is in `adw-build-visual.md`: read that file in full before you write the unit's implementer brief (§3.1), which carries §3.2a's loop, unless this session read it already and has not been compacted since.⟧
- R136 · §3.2a · L428-429 — With no §23 or no table, skip §3.2a and read nothing.
  ⟦With no §23, or no such table, skip §3.2a and read nothing.⟧

## §3.3 — Environment faults

- no-rule · L431-431 — heading
- R137 · §3.3 · L433-435 — Classify every red before feeding it back; an environment fault is failed, the PR body names it, and no fix cycle is spent.
  ⟦Classify every red BEFORE feeding it back. Abort as environment fault (`failed`, PR body names the fault, no fix cycle spent):⟧
- R138 · §3.3 · L437-438 — Environment faults: anything in repo-profile §10 (dependency or link failures, a database or service down, a missing env file, a build or port unavailable).
  ⟦any fault in the per-repo list at `repo-profile §10` — dependency/link resolution failures, a database or service that is down, a missing env file, a served-build or port unavailable⟧
- R139 · §3.3 · L439-440 — A port gate-mode build outlasting §20's minutes is an environment fault.
  ⟦a port unit's gate-mode build that outlasts §20's Gate mode minutes (`gate-mode build exceeded <n> min`, §3.1)⟧
- R140 · §3.3 · L442-445 — A baseline red is neither a fault nor a fix cycle: red at <BASE> too and the unit added nothing (every failing test id, or normalised error line, also fails there).
  ⟦**A baseline red is neither a fault nor a fix cycle: the unit goes on.** A gate is *baseline red* when it is red at `<BASE>` too and the unit added nothing to it: every failing test id in the unit's run (for a gate with no test ids, every error line, normalised as §3 condition 2 normalises) also fails at `<BASE>`.⟧
- R141 · §3.3 · L445-448 — A model: sonnet relay runs that one gate once against a base checkout and returns failing ids, whether or not it is [slow]; the orchestrator runs no gate.
  ⟦a `model: sonnet` relay runs that one gate once against a base checkout and returns its failing ids — the orchestrator runs no gate, §3. The relay runs the gate whether or not `repo-profile §5` marks it `[slow]`.⟧
- R142 · §3.3 · L449-451 — If every id fails at <BASE>, skip the gate for the unit, flag it on the run-report line and body; never failed, blocked or a fix cycle.
  ⟦every id also fails at `<BASE>` → skip that gate for this unit and carry `· ⚠ baseline red: <gate>` on the PR's run-report line and in its body. Never `failed`, never `blocked`, never a fix cycle;⟧
- R143 · §3.3 · L452-452 — An id that does not fail at <BASE> is the unit's own genuine red.
  ⟦an id that does not fail at `<BASE>` is the unit's own: a genuine red, fed back as one.⟧
- R144 · §3.3 · L454-456 — Run the relay once per gate per <BASE> and paste the known-baseline-red line into every later brief that runs gates.
  ⟦Run that relay once per gate per `<BASE>`, and paste `known baseline red: <gate> — <failing ids>` into every later brief that runs gates (implementer, 3.4 verify driver, 3.6 driver).⟧
- R145 · §3.3 · L456-458 — A verifier's baseline red row is the same proof; paste its line so the gate is not run at <BASE> again.
  ⟦A verifier's `baseline red` row (`/adw:pr-ready` §4.3) is the same proof: the verifier ran the gate at `<BASE>` and every id matched. Paste its line the same way, so the next pass of the unit does not run that gate at `<BASE>` again.⟧
- R146 · §3.3 · L458-459 — After a sub-PR merges <BASE> is the new tip: re-run the relay for listed gates before pasting and drop a gate that is green there.
  ⟦After a sub-PR merges, `<BASE>` is the new integration tip: run the relay again for any gate on the list before pasting, and drop the line for a gate that is green there.⟧
- no-rule · L459-461 — history of one baseline red
- R147 · §3.3 · L463-464 — Faults can look like test failures (connection refused); classifying is the orchestrator's job, not the implementer's.
  ⟦These wear a test-failure disguise — connection-refused output reads like a red test. The classifier is the orchestrator's job, not the implementer's.⟧

## §3.4 — Verify

- no-rule · L466-466 — heading
- R148 · §3.4 · L468-468 — 3.4 runs /adw:pr-ready §4, the independence pass, which owns the mechanism.
  ⟦**Runs `/adw:pr-ready` §4 — the independence pass.** That file owns the mechanism:⟧
- R149 · §3.4 · L469-471 — $VSHA is resolved by fetch then rev-parse of origin/<unit-branch> (the local branch never advances) and is what 3.6 and 3.7 key on.
  ⟦resolution of the verified head **`$VSHA`** (`git fetch origin` → `git rev-parse origin/<unit-branch>`; the reviewer pushes to origin and the local unit branch never advances — `$VSHA` is the symbol 3.6 and 3.7 both key on)⟧
- R150 · §3.4 · L471-475 — pr-ready owns the gate-file tripwire with its A/B clean-checkout evidence, the fresh checkout, the sonnet relay verifier, the evidence table, and a missing obligated row being red.
  ⟦the gate-file tripwire and its `clean-checkout evidence` fallback — on a hit that is the **A/B pair**, the PR's own gate files and base's restored, never one run — the detached fresh checkout and its gate-file restore, the sonnet-pinned relay verifier, the per-gate evidence table, and the rule that a report missing an obligated gate's row is a red, never a green.⟧
- R151 · §3.4 · L475-476 — Do not restate that mechanism here.
  ⟦Do not restate any of it here.⟧
- R152 · §3.4 · L478-480 — Every 3.4 pass is run by one verify driver, never in this session: model sonnet, subagent_type general-purpose.
  ⟦**Dispatched, never run in this session.** Every 3.4 pass is run by ONE verify driver, `model: sonnet` (adw-core §8's Drive row), `subagent_type: general-purpose` (it dispatches the verifier).⟧
- R153 · §3.4 · L480-482 — That covers v1 and every later pass with no review cycle; the pass after a review is run by §3.6's driver.
  ⟦That is the `v1` pass before 3.5 opens the PR, and every later pass this contract runs with no review cycle (§3.2a's `ok`, Phase 4's docs-only answer commit). The pass after a review is not this one: §3.6's driver runs it inside `/adw:pr-ready <N> apply`.⟧
- R154 · §3.4 · L482-484 — This session reads neither pr-ready.md nor review-core.md for it.
  ⟦This session reads neither `pr-ready.md` nor `review-core.md` for it: the driver does.⟧
- R155 · §3.4 · L486-487 — The brief carries the absolute paths of pr-ready.md, review-core.md and every profile file.
  ⟦the absolute paths of `pr-ready.md` and `review-core.md` in the plugin's `commands/` folder (`<plugin>/commands/`, absolute), and of every profile file (the `profile` lines this session was given, written out as absolute paths)⟧
- R156 · §3.4 · L488-490 — The brief carries the quoted order to read §1, §4 and §8 and run nothing else.
  ⟦and this order: "Read `pr-ready.md` §1, §4 and §8, then `review-core.md` and the profile, as §1 says. Run §1's setup, §4 and §8 with the values below, and nothing else of that file.⟧
  ⟦Before the PR exists there is no `<N>`: skip §1's `gh pr view` and its state check, and use the head branch as `<headRefName>`.⟧
- R157 · §3.4 · L491-492 — After 3.5 the brief gives <N>, adds §5 with its quoted words and drops the missing-<N> sentence.
  ⟦On a pass after 3.5, the brief gives `<N>`, adds §5 to the list ("then §5, and print its open-findings lines"), and drops the sentence about a missing `<N>`;⟧
- R158 · §3.4 · L493-495 — The brief carries BASE, PASS, REF and the head branch (final PR: adw/<slug>) written out, and no PRIOR: a 3.4 pass runs in full.
  ⟦`BASE`, `PASS` and `REF` (below) and the head branch (the unit branch; `adw/<slug>` for a final PR), written out, and no `PRIOR`: a 3.4 pass runs in full;⟧
- R159 · §3.4 · L496-498 — The brief carries the unit's verify and the three extra report items for the driver to paste to its verifier.
  ⟦the unit's `verify` command and the three items below that the verifier's report must ALSO carry (the mutation check, a port unit's render grade, a unit's visual rows), written out with what each needs, for the driver to paste into its verifier's brief;⟧
- R160 · §3.4 · L499-499 — The brief carries every known baseline red line.
  ⟦every `known baseline red` line (§3.3);⟧
- R161 · §3.4 · L500-502 — The brief carries the quoted wait, brief-floor, no-Layer-1 and return lines.
  ⟦"Wait for every agent you dispatch by `review-core.md` §10, the verifier's long form, never by polling, and end every brief you write with `review-core.md` §11's lines. Print no Layer 1 (`/adw:pr-ready` §7). Return exactly the block below, nothing around it.";⟧
- R162 · §3.4 · L503-503 — The brief carries the return block and review-core §11's brief floor, pasted.
  ⟦the return block below, and `review-core.md` §11's brief floor, pasted (adw-core §8).⟧
- R163 · §3.4 · L505-515 — The return is the fenced block, in that order.
  ⟦The return, in this order:⟧
  ⟦pass <PASS id> <40-char $VSHA, from /adw:pr-ready §4.1> verify green | red — <first red gate> | blocked — <reason: the §4.2 tripwire with its files, or another>⟧
- R164 · §3.4 · L517-518 — Or one line VERIFY NOT COMPLETE when the verifier did not report.
  ⟦or one line, `VERIFY NOT COMPLETE — <why>`, when the verifier did not report (`review-core.md` §10 step 5).⟧
- R165 · §3.4 · L520-522 — Check the return: pass, verify and cleanup lines present and its sha equal to the pushed head, by one Bash call with values written out.
  ⟦**Check the return, then use it.** It has its `pass`, `verify` and cleanup lines, and its sha equals the pushed head: `git fetch origin && [ "<the sha>" = "$(git rev-parse origin/<head branch>)" ]`, one Bash call, the sha and the head branch written out.⟧
- R166 · §3.4 · L522-524 — A failed check or VERIFY NOT COMPLETE is a pass that did not run: dispatch once more with the next PASS id; a second one is blocked with default re-run /adw:build <slug>.
  ⟦A return that fails the check, or reads `VERIFY NOT COMPLETE`, is a pass that did not run: dispatch the driver once more, with the next `PASS` id. A second such return → the unit is `blocked`, `default: re-run /adw:build <slug>`.⟧
- R167 · §3.4 · L525-526 — The return's sha is $VSHA from then on; a CLEANUP INCOMPLETE line goes on a run-report note line.
  ⟦The return's sha is `$VSHA` from here on. A `CLEANUP INCOMPLETE` line goes on a run-report `note` line.⟧
- R168 · §3.4 · L526-526 — Each red row goes to §3.3's classifier; this session never re-runs a gate.
  ⟦Each red row goes to §3.3's classifier; this session never re-runs a gate to check one (§3).⟧
- R169 · §3.4 · L528-530 — A tripwire hit routes to blocked whichever way A and B land, and the PR body says which run disagreed or that both were green and it needs a signature.
  ⟦A tripwire hit still routes to `blocked` (3.7) whichever way A and B land; what the pair changes is the PR body, which must say **which** run disagreed, or that both were green and the PR therefore needs a signature rather than a fix.⟧
- R170 · §3.4 · L532-535 — The verifier runs every obligated gate including [slow] ones; a missing obligated row is its red; skipped: slow is not one.
  ⟦**The verifier runs every gate the diff obligates, including the ones `repo-profile §5` marks `[slow]`** (`/adw:pr-ready` §4.3).⟧
  ⟦A report missing an obligated gate's row is the verifier's red. The implementer's `skipped: slow` slot (§3.2) is not one.⟧
- R171 · §3.4 · L537-539 — The driver's brief supplies pr-ready §1's parameters and the pipeline additions; from the evidence landing item on, the list is what this session does with the return.
  ⟦The driver's brief supplies the parameters `/adw:pr-ready` §1 declares, and adds what only the pipeline knows. The list starts with those brief items; from "Where the evidence lands" on, it is what this session does with the return:⟧
- R172 · §3.4 · L541-546 — BASE is per PR type: independent and final from origin/<INTENT_BASE> (final: full-branch diff), sub-PR the merge-base with adw/<slug>; it is not INTENT_BASE.
  ⟦independent → `origin/<INTENT_BASE>` head · sub-PR → `git merge-base origin/adw/<slug> <unit-branch>` · final PR → `origin/<INTENT_BASE>` head with the full-branch diff (`git diff origin/<INTENT_BASE>...origin/adw/<slug>`). Do not conflate this per-PR-type `BASE` with `INTENT_BASE` (Phase 0 step 5).⟧
- R173 · §3.4 · L547-547 — PASS is v1, v2 post-review, v3+ for a void re-pass.
  ⟦**`PASS`** — `v1`, `v2` for the post-review re-pass, `v3+` for a void re-pass (3.6).⟧
- R174 · §3.4 · L548-549 — REF is <slug>-uNN (grouped <slug>-uNN+uMM), or <slug>-close for a chain's final PR.
  ⟦**`REF`** — `<slug>-uNN` (grouped: `<slug>-uNN+uMM`); for a chain's final PR (Phase 4), `<slug>-close`.⟧
- R175 · §3.4 · L549-552 — The first pass runs before the PR exists so REF names the worktree and sweep; same value on every PASS of a unit; Phase 5 cleanup finds them only by these shapes.
  ⟦This pass runs BEFORE 3.5 opens the PR, so `/adw:pr-ready` §1's default `<N>` does not exist yet; §4.3 names the worktree and §8 sweeps it, both off `$REF`. Pass the same value to every `PASS` of the same unit. Phase 5's cleanup finds a verify worktree, and its DerivedData, only by these two shapes.⟧
- R176 · §3.4 · L553-558 — The verifier's report also carries the mutation red-and-restored pair, the per-file sweep where mandatory and a port unit's mode (fast or gate, gate meaning sweep skipped); missing is a red.
  ⟦The verifier's report must ALSO carry §3.2's red-then-restored pair, plus the per-file iteration where §3.2 makes it mandatory, and for a port unit the mode the check ran in (`fast` or `gate`; `gate` means the per-file sweep was skipped). A report missing it is a red, by the same rule as a missing gate row.⟧
- R177 · §3.4 · L559-562 — A port unit's report also carries verify run once in gate mode at $VSHA with exit code, waited with §3.1's block and §20's row pasted in its brief; missing is a red except the exceeded line, an environment fault.
  ⟦**A port unit's render grade.** The verifier's report must ALSO carry the unit's `verify` run once in gate mode at `$VSHA`, with its exit code, waited on with §3.1's wait block and §20's Gate mode row, both pasted in its brief. A report missing it is a red, by the same rule as a missing gate row — except `gate-mode build exceeded <n> min`, which is an environment fault (§3.3).⟧
- R178 · §3.4 · L563-565 — A visual unit's report also carries §3.2a's result table at $VSHA, one row per Visual scope row; its brief carries §23 and the table (final PR: V rows only, or every row with Sign-off end of run).
  ⟦**A unit's visual rows (§3.2a).** The verifier's report must ALSO carry §3.2a's result table at `$VSHA`, one row per row of the spec's `## Visual scope`. Its brief carries `repo-profile §23` and that table, pasted (a final PR: its `V` rows only, Phase 4; with Sign-off `end of run`, every row, for the pack's images below).⟧
- R179 · §3.4 · L566-569 — Right after the gates at $VSHA, render with §23 Renders, copy each image outside $VWT at once, and compare the V rows.
  ⟦In `$VWT`, right after the gates at `$VSHA`, render the states with §23 Renders and copy each image to a directory outside `$VWT` (§23 Guard capture) at once: Renders writes to one path per state and the next render would overwrite it. Compare the `V` rows.⟧
- R180 · §3.4 · L569-574 — G rows last, after the mutation check and everything needing $VWT at $VSHA: checkout the fork point (not the base tip), render, copy outside under another name (absent state: no image), compare head crop with base crop.
  ⟦Do the `G` rows last: after §3.2's mutation check and every other step that needs `$VWT` at `$VSHA`, run `git -C "$VWT" checkout --detach "$(git -C "$VWT" merge-base "$BASE" "$VSHA")"` (the fork point, the commit the implementer's base render used, not the base's tip), render the states of the `G` rows, copy those images outside `$VWT`⟧
  ⟦(a state that does not exist at the fork point: the `G` row is `no image`, as §23 Guard capture says), and compare each `G` row's crop of the head copy with its crop of the base copy.⟧
  ⟦copy those images outside `$VWT`, in the directory of §23 Guard capture under another name⟧
- R181 · §3.4 · L575-575 — Then check out $VSHA again; the verifier opens no image.
  ⟦Then run `git -C "$VWT" checkout --detach "$VSHA"` again. The verifier opens no image.⟧
- R182 · §3.4 · L575-580 — A fail row is a red like a gate, except one §3.2a landed visual not converged, or under Sign-off end of run (or before verify) one already fail in the last result table; the brief carries that table and the exception in these words.
  ⟦A `fail` row is a red, by the same rule as a red gate, except a row that §3.2a already landed `visual not converged`, and, under `repo-profile §23` Sign-off `end of run` (or `before verify`, which reads the same, §3.2a), a row that was already `fail` in the unit's last result table: it waits for the sign-off. The brief carries that table and this exception, in these words.⟧
- R183 · §3.4 · L580-581 — unscored or no image is reported, not a red; a missing table is a red.
  ⟦An `unscored` or `no image` row is reported and is not a red. A report missing the table is a red, by the same rule as a missing gate row.⟧
- R184 · §3.4 · L583-586 — Pack images (Sign-off end of run, independent or final PR only): also render at the fork point every row not yet rendered there (final PR: units' G rows too, images only) and copy every image into the pack.
  ⟦**The pack's images (Sign-off `end of run`, on an independent PR or a final PR only).** This verifier also renders, at the fork point, the state of every row it did not render there yet (a final PR: the states of its units' `G` rows too, for the images only; it still grades its `V` rows only), and it copies every image it rendered, at `$VSHA` and at the fork point, into the pack, not into a scratch directory.⟧
- R185 · §3.4 · L587-592 — Make the pack's head and base directories in one Bash call before the first render, with the fenced command and its .gitignore.
  ⟦Make the two directories in one Bash call, before the first render (the `.gitignore` keeps the pack out of `git status`):⟧
  ⟦.claude/adw/visual/<slug>"; P="$K/renders/<REF>-<PASS>"; mkdir -p "$P/head" "$P/base"⟧
- R186 · §3.4 · L594-597 — After its table the verifier returns one image line per row with absolute paths, before none for a state absent at the fork point; a final PR's ids carry the unit.
  ⟦It returns, after its table, one line for each row of every unit's table: `image <id> · before <path or none> · after <path or none> · goal <design image path, or base>`, each path absolute (a state that does not exist at the fork point is `before none`). On a final PR, `<id>` carries its unit⟧
- R187 · §3.4 · L598-599 — The evidence lands in the PR body, not only a comment: copy the per-gate table and mutation row at 3.5 and edit the body on a re-pass.
  ⟦**Where the evidence lands: the PR body, not only a comment.** Copy the per-gate table and the mutation row into the PR body at 3.5 (re-pass → edit the body).⟧
- no-rule · L600-605 — history of rows lost in comments
- R188 · §3.4 · L606-608 — The body also carries one fenced evidence block, the whole durable record of the build, updated by one gh pr edit per pass.
  ⟦**The evidence block.** Alongside the table, the body carries one fenced block — the whole durable record of how this PR was built.⟧
  ⟦Every later edit of one row of the block is one call, which rewrites the row and runs this check on the body it reads back⟧
- no-rule · L608-610 — why the block exists
- R189 · §3.4 · L612-624 — The evidence block's rows are the fenced block.
  ⟦contract <CONTRACT_SHA> depth D2 resumed-from 0 tier orchestrator sonnet · author sonnet · impl sonnet · level u2+u3⟧
  ⟦open-findings none — read 4 comments pass v1 <40-char sha>⟧
- R190 · §3.4 · L626-628 — A port unit's block reads depth D1 shape port, adds rounds N to cycles, fast or gate to mutation and render gate-mode to gates.
  ⟦A port unit's block reads `depth D1 · shape port`, its `cycles` row adds `rounds N` (the unit's total across fix cycles), its `mutation` row ends `· fast` or `· gate` (the mode that graded discrimination; `gate` means the per-file sweep was skipped), and its `gates` field adds `render gate-mode <exit code>`.⟧
- R191 · §3.4 · L630-633 — A visual unit gets a visual row from the last pass's table and the implementer's rounds (kept from the body after compaction), replaced by each later pass.
  ⟦A unit with a `## Visual scope` table (§3.2a) gets one more row, written from the last pass's table and the implementer's rounds (the orchestrator holds them from the implementer's return, and keeps the earlier `visual` row of the body as its record after a compaction), and replaced by each later pass:⟧
  ⟦`visual rows <n> · pass <p> · fail <f> · unscored <u> · no image <i> · rounds <r> · sign-off <state>`⟧
- R192 · §3.4 · L633-636 — Its sign-off state is none when §23 Sign-off is none; with end of run pending on a covered PR until the owner's ok then the docs(spec): visual limits sha7, and final on a sub-PR.
  ⟦`<state>` is `none` when `repo-profile §23` Sign-off is `none`. With `end of run` (§3.2a) it is `pending` on a PR the pack covers (an independent PR, a final PR) until the owner's `ok`, then the `<sha7>` of its `docs(spec): visual limits` commit; and `final` on a sub-PR, whose sign-off is its final PR's.⟧
- R193 · §3.4 · L636-638 — §3.7's merge gate holds a sign-off pending row (condition 10); a final PR's row sums the units' rounds and their rows stay in their own bodies.
  ⟦§3.7's merge gate holds a PR whose row reads `sign-off pending` (condition 10). A final PR's row reads `rounds <sum of the units' rounds>`, and the units' own rows stay in their PR bodies.⟧
- R194 · §3.4 · L640-641 — A reused pass writes reverify reused <PASS id> and keeps that pass's gates and mutation rows.
  ⟦A re-pass that `/adw:pr-ready` §4.0 reused writes `reverify reused <PASS id>` in place of `reverify <N>m` in `phases`, and keeps the reused pass's `gates` and `mutation` rows.⟧
- R195 · §3.4 · L643-646 — A PR §3.8 applies to gets one smoke row after each walk, replaced by the next, in one of the three forms.
  ⟦A PR that §3.8 applies to gets one more row after each walk, written by one more `gh pr edit` and replaced by the next walk's:⟧
  ⟦`smoke not runnable: <reason> · fixed <f>`, or `smoke not run — <reason> · fixed <f>`.⟧
  ⟦`smoke walk <k> · <d> defects (<b> blocking) · <g> gaps · valid <v> · refuted <r> · fixed <f> (<u> unconfirmed) · cases <passed>/<total> · audit <exit> · <m>m`⟧
- R196 · §3.4 · L646-649 — Counts are the last walk's except fixed (all fixed rows, u still unconfirmed) and m (minutes of every walk); no other PR carries the row.
  ⟦The counts are the last walk's, except `fixed`, which counts every row a smoke fix cycle fixed (`<u>` of them with a `fixed:` line still ending `, unconfirmed`, §3.8), and `<m>`, the minutes of every walk. No other PR carries the row.⟧
- R197 · §3.4 · L651-653 — The pass row is in the body from the start: the last pass that ran gates and its $VSHA, written at 3.5 from the driver's pass line.
  ⟦One row from the first body on: `pass <PASS id> <40-char sha>`, the last pass that ran its gates and the `$VSHA` it checked. 3.5 writes it with the body, from the `pass` line of 3.4's driver return.⟧
- R198 · §3.4 · L653-655 — Each later pass that runs replaces it (a 3.6 re-pass from the head §3.6's assertion matched); a reused pass leaves it.
  ⟦Each later pass that runs replaces it by one `gh pr edit`: a 3.4 pass, and a 3.6 re-pass that returned no `pass: reused` line (from the 40-char head that §3.6's assertion matched). A reused pass leaves it.⟧
- R199 · §3.4 · L655-656 — Never write it from a rev-parse taken at another time; §3.6 reads PRIOR from it.
  ⟦Never write it from a `git rev-parse` of the branch taken at any other time. §3.6 reads `PRIOR` from this row.⟧
- R200 · §3.4 · L658-661 — The verified row is written at §3.7 at ready or blocked with a driver-returned sha, from $VSHA, never freshly derived; the merge gate and sub-PR procedure compare the head against it.
  ⟦`verified <40-char sha>`: written at §3.7 when the PR reaches `ready`, or `blocked` with a driver-returned `verified <sha7>`, from `$VSHA`, never from a fresh derivation. §3.7's merge gate and its sub-PR procedure compare the head against it.⟧
- R201 · §3.4 · L662-667 — The merge row has the merged, hold and owner-merged forms; n is the gate condition 1-10 or call.
  ⟦`merge merged <merge sha7> · base unmoved`, `· base trial ok at <base sha7>` or `· registry overlap ok at <base sha7>`, or `merge hold <n> — <reason> · at <head sha7>`: written by §3.7's merge gate on an independent or final PR. `<n>` is the gate's condition number 1–10, or `call` for a denied or failed merge call.⟧
  ⟦§3.7's owner-word merge writes `merge owner-merged <merge sha7> · base unmoved`⟧
  ⟦`· base trial ok at <base sha7>`, `· registry overlap ok at <base sha7>` or `· overlap re-reviewed at <base sha7>` instead⟧
- R202 · §3.4 · L668-670 — An owner-merged row is not an auto-merge: metrics.py must not count it (merged match anchored at row start), and it stays in the auto_merged_share denominator.
  ⟦it is not an auto-merge, and `scripts/adw_analyze/metrics.py` must not count it as one (its `merged` match is anchored at the start of the row). It stays in the denominator of `outcome.auto_merged_share`.⟧
- R203 · §3.4 · L672-678 — owner-wait is measured, not defaulted to 0m: every halt waiting on the owner while the PR is in flight stamps its own T1/T2 pair charged to the unit; sum them and subtract from the per-PR minutes.
  ⟦**Measure `owner-wait`, do not default it to `0m`:** any halt that waits on the owner *while this PR is in flight* stamps its own `T1`/`T2` pair (adw-core §7.1's mechanism, charged to the unit rather than to the run) and `owner-wait = Σ(T2ᵢ − T1ᵢ)` over that PR's pairs; subtract it from the per-PR `⏱`.⟧
- no-rule · L679-679 — why a measured field matters
- R204 · §3.4 · L680-680 — resumed-from is the recovered cycle count, not 0 by default.
  ⟦`resumed-from` is the recovered cycle count, not `0` by default — see Phase 0 step 7.⟧
- R205 · §3.4 · L681-682 — asks is the init handoff's asks line verbatim, the same in every PR of the intent, or one of the two n/a forms; never rebuild it.
  ⟦`asks` is the init handoff's `asks` line (adw-core §7), copied verbatim, the same in every PR of the intent;⟧
  ⟦writes `asks n/a — fresh /adw:build`, and one whose handoff is no longer in context writes `asks n/a — handoff not in context`. Never rebuild the line.⟧
  ⟦a build not reached through adw-init Phase 5 step 3 (`approve`, or a gate adw-init Phase 2 skipped)⟧
- R206 · §3.4 · L683-684 — open-findings is pr-ready §5's result: none with count, or one closed line per graded finding, copied verbatim from the driver.
  ⟦`open-findings` is `/adw:pr-ready` §5's result: `none — read <n> comments`, or one `closed: <file:line> — <guard>` per graded finding, copied verbatim from the driver's return.⟧
- R207 · §3.4 · L685-688 — tier records ORCH_TIER and the tiers §8's depth gate selected; level the sibling units built alongside, level none alone.
  ⟦`tier` records the session's own tier (`ORCH_TIER`, Phase 0) and the tiers adw-core §8's depth gate actually selected, and `level` the sibling units this one built alongside (Phase 1) — `level none` when it built alone.⟧
- R208 · §3.4 · L689-691 — The run report's note tier and note level lines mirror them; the body is the copy that survives.
  ⟦The run report's `note tier` / `note level` lines mirror these for the terminal; the body is the copy that survives.⟧
- R209 · §3.4 · L692-693 — The block is not a run database: no file and no directory.
  ⟦This block is **not** a run database: no file, no directory, nothing to maintain.⟧
- R210 · §3.4 · L694-695 — On a blocked or failed PR the block goes inside the details fold, never above the decision line.
  ⟦On a `blocked`/`failed` PR the body is the PR body template — put the block inside the `<details>` fold, never above the decision line (adw-core §7's PR body template).⟧
- R211 · §3.4 · L696-697 — pr-ready blocked maps to adw blocked; a red gate goes to the 3.3 classifier first and only a genuine red is a fix cycle.
  ⟦**Verdict routing.** `/adw:pr-ready`'s `blocked` maps to adw `blocked` (3.7). A red gate goes to the 3.3 environment classifier FIRST; only a genuine red becomes a fix cycle.⟧
- R212 · §3.4 · L699-700 — An independent or final PR is verified against its fork point and never re-synced to a moved base.
  ⟦an independent/final PR is verified against its fork point, never re-synced to a base that moved afterwards (3.5 declares that EXPECTED).⟧
- R213 · §3.4 · L701-703 — With merge: hold the human merge gate owns the residual semantic-conflict risk; with merge: auto the run does, through §3.7's trial (steps 2 and 3).
  ⟦With `merge: hold`, the human merge gate owns the residual semantic-conflict risk. With `merge: auto`, the run owns it, through §3.7's trial against the base (step 2 and 3 of the merge gate).⟧

## §3.5 — Open the PR

- no-rule · L705-705 — heading
- R214 · §3.5 · L707-711 — Bases and titles for sub, independent (grouped) and final PRs; the PR is always non-draft.
  ⟦### 3.5 Open the PR (always non-draft)⟧
  ⟦Sub-PR: base `adw/<slug>`, title `[adw <slug> uNN] <unit title>`. Independent: base `<INTENT_BASE>` (Phase 0 step 5), title `[adw <slug> uNN] <unit title>` (grouped: `[adw <slug> u2+u3] <title>`). Final PR: base `<INTENT_BASE>`, title `[adw <slug>] <intent title>`.⟧
- R215 · §3.5 · L711-712 — Every adw PR carries the bracket prefix; resume and extend-mode parse it.
  ⟦Every adw PR carries the bracket prefix — resume (Phase 0 step 7) AND extend-mode's id/state recovery (adw-core §1.1) both parse it.⟧
- R216 · §3.5 · L713-718 — Assert the base asked for is the base got, with the fenced commands, since gh pr create can default it.
  ⟦**Assert the base you asked for is the base you got** — `gh pr create` silently defaults to the repo's default branch when `--base` is omitted or misspelled:⟧
  ⟦gh pr view <N> --json baseRefName --jq .baseRefName # must equal the base above⟧
- no-rule · L719-721 — history of a wrong base
- R217 · §3.5 · L722-725 — If INTENT_BASE merged into the default base mid-run, retargeting is right but is a decision: name it on the run report note row.
  ⟦**If `INTENT_BASE` merged into the default base mid-run** — `git merge-base --is-ancestor origin/<INTENT_BASE> origin/<default base>` succeeds — retargeting the remaining PRs to the default base is correct, but it is a decision, not a default: name it on the run report `note` row.⟧
- R218 · §3.5 · L726-730 — Recheck the base at open: a moved INTENT_BASE is expected, proceed; blocked only when the target is no longer an ancestor of HEAD.
  ⟦Stale-base recheck at open: `git fetch origin`, then a moved `origin/<INTENT_BASE>` is EXPECTED — proceed and let `/adw:code-review` handle the moved base at its end. Abort to `blocked` only on the pathological case: the PR's target branch is no longer an ancestor of HEAD⟧
- R219 · §3.5 · L731-736 — Measure the artifact ratio at open: code lines from diff --shortstat <PR-BASE>...HEAD with the §2 exclusion (PR-BASE is the base just opened against, not 3.4's BASE), artifact lines from wc -l of spec plus D3 plan.
  ⟦**Measure the artifact ratio at open:** CODE diff lines = `git diff --shortstat <PR-BASE>...HEAD -- <repo-profile §2 artifact exclusion pathspec>` added+deleted, where `<PR-BASE>` is the base this PR was just opened against (sub-PR → `origin/adw/<slug>` · else `<INTENT_BASE>`), NOT §3.4's `<BASE>`; artifact lines = `wc -l` of the unit's spec, **plus its plan when D3 has one**⟧
- R220 · §3.5 · L736-737 — More artifact than code lines: carry the artifact-heavy flag on the run-report line.
  ⟦`artifact_lines > code_lines` → carry `⚠ artifact-heavy: uNN <artifact>L docs / <code>L diff` onto the PR's run-report line.⟧
- R221 · §3.5 · L738-743 — Re-count the guard rail here on the committed artifacts: over it flag over-guard-rail; over the 2x hard stop add a needs-you note that the unit was mis-cut.
  ⟦**Re-count the flat guard rail here too**, on the artifacts as COMMITTED in this PR. Over the depth's guard rail (adw-init Phase 3's budget table — D0/D1 spec 200 · D2 spec 250 · D3 spec 200 / plan 300) → `⚠ over-guard-rail: uNN <spec>L[/<plan>L]`; over the 2× hard stop → the same line plus a `needs you` note that the unit was mis-cut.⟧
- R222 · §3.5 · L743-746 — Measure, never block.
  ⟦Measure, never block.⟧
- R223 · §3.5 · L747-748 — blocked and failed PRs open too, labelled, with a PR body; nothing dies silently in a worktree.
  ⟦`blocked`/`failed` PRs open too — labelled, PR body. Nothing dies silently in a worktree.⟧
- R224 · §3.5 · L749-752 — Every adw PR body carries the per-gate table and evidence block; on blocked or failed both go inside the details fold.
  ⟦**Every adw PR body carries §3.4's per-gate table and evidence block.** On `blocked`/`failed` PRs both go inside the PR body `<details>` fold, never above the decision line.⟧
- R225 · §3.5 · L753-757 — Check it right after gh pr create and again after the 3.6 driver's edits, with the fenced grep that must print 1.
  ⟦**Check it, do not remember it** — right after `gh pr create`, and again after the 3.6 driver returns and the block's `cycles` and `phases` rows are edited to what the driver reported:⟧
  ⟦grep -cE '^[[:space:]]*contract +[0-9a-f]{7}' || true # must print 1⟧
- R226 · §3.5 · L758-762 — Every later row edit (also each named gh pr edit: smoke, visual, verified, merge) is one adw-state.py evidence call that must print evidence <name> written.
  ⟦Every later edit of one row of the block is one call, which rewrites the row and runs this check on the body it reads back: `S="<plugin>/scripts/adw-state.py"; python3 "$S" evidence --pr <N> --row <name> --value "<the row's text after its name>"`, in one Bash call, must print `evidence <name> written`. This holds for every row edit this contract names as "one more `gh pr edit`" (the `smoke`, `visual`, `verified` and `merge` rows): make it with this call.⟧
- R227 · §3.5 · L763-765 — On evidence error write the body by hand once and check; on 0 write the block before any other step.
  ⟦`evidence error — <why>` → the row is not written: write the body by hand once, then run the check above. `0` → write the block now, before any other step.⟧
- no-rule · L765-766 — history of missing blocks
- R228 · §3.5 · L767-769 — A body whose change a user can see or trigger carries a Smoke section: at least one case from the acceptance criteria, more than five only where Screens needs it.
  ⟦**Every adw PR body whose change a user can see or trigger carries a `## Smoke` section:** at least one case a person, or §3.8's runner, walks to see the change work, written from the spec's acceptance criteria; more than five only where `## Screens` needs it.⟧
- R229 · §3.5 · L769-770 — Each case has the fenced shape, and Screens and For your check follow the closing marker.
  ⟦Each case has this shape, and `## Screens` and `## For your check` follow the closing marker:⟧
- R230 · §3.5 · L771-791 — The Smoke, Screens and For your check template.
  ⟦## Smoke ### AC-1 <screen> — <what the user sees> - **Checks**: <the spec criteria it covers, as `u1 AC 3`>⟧
  ⟦## For your check ### CHECK-1 <what to try> Checks: <the spec criteria it covers, as `u1 AC 3`>⟧
- R231 · §3.5 · L792-795 — In the body the headings and closing marker start at column 0, because §3.8 finds the cases by them and stops at the marker.
  ⟦In the body, drop this file's two-space indent: the `##` and `###` headings and the closing `<!-- /smoke -->` line start at column 0, because §3.8 finds the cases by them and stops at that line.⟧
- R232 · §3.5 · L795-796 — The marker closes the section once after the last case; final PR: after the last renumbered case, unit markers dropped.
  ⟦The marker closes the whole section once, after the last case, never after each case; on a final PR it follows the last renumbered case, and a unit's own marker is dropped.⟧
- R233 · §3.5 · L796-798 — Every criterion only a look at the running app can check has a case or a CHECK; a case when no §21 device runs its change.
  ⟦Every acceptance criterion that only a look at the running app can check (it names a simulator, a device or a manual check, or says no gate covers it) has a case or a CHECK; a case, when no §21 device runs its change (below).⟧
- R234 · §3.5 · L798-800 — A case whose rule holds on several screens ends with a step repeating the check on each by name.
  ⟦**A case whose rule holds on more than one screen ends with a step that repeats the check on each of them, by name** (`On <screen>, <screen>: repeat step 2; expect the same`).⟧
- R235 · §3.5 · L800-802 — Name there only screens that should match; a screen whose change differs gets its own step and Expected.
  ⟦Name there only the screens that should match. A screen whose change differs from its siblings gets its own step and its own `Expected`.⟧
- R236 · §3.5 · L802-803 — Preconditions name data, never any record; §3.8's runner makes what its fixture lacks.
  ⟦Preconditions name data, never "any record": §3.8's runner makes what its fixture lacks (`repo-profile §21`'s Data row).⟧
- R237 · §3.5 · L803-808 — The final PR's cases, Screens list and For your check join its units', renumbered, with every unit's device tokens and screens still named by title.
  ⟦The final PR's cases are its units' cases, in unit order, renumbered `AC-1`, `AC-2`, … in one sequence, each with its `Checks` line. Its `## Screens` joins its units' lists: one line per screen, with the device tokens of every unit that lists it, renumbered `SCREEN-1`, `SCREEN-2`, …, and each case step that names a screen keeps naming it by title. Its `## For your check` joins its units' CHECKs, renumbered the same way.⟧
- R238 · §3.5 · L808-809 — A unit with nothing to see says Smoke: none; a PR with cases that changes no screen writes Screens: none.
  ⟦A unit with nothing to see says `Smoke: none — <why>`. A PR with cases that changes no screen writes `Screens: none — <why>` in place of the list.⟧
- no-rule · L809-811 — history of unwalked screens
- R239 · §3.5 · L812-814 — Screens lists every screen the change alters, one line each: id, title as the app shows it, device tokens (no §21: the device a person would use).
  ⟦**`## Screens` lists every screen the change alters**, one line each: `SCREEN-<n>`, the screen's title as the app shows it, and the devices to see it on, as `repo-profile §21` Devices tokens (with no §21, the device a person would use).⟧
- R240 · §3.5 · L814-817 — A token is §21 Devices' runner device name, never a case's Device word; the walk, Audit and §3.7's gate read it as a token.
  ⟦A token is the name §21's Devices row gives a runner device (`iphone17`, `phone-width`). It is never the word a case's `Device` line uses (`iPhone`, `phone`): §21 maps those words to tokens for the cases only, and the walk, its Audit and §3.7's gate read a `## Screens` device as a token.⟧
- R241 · §3.5 · L817-818 — List only tokens some case's Device line walks.
  ⟦List only tokens a case's `Device` line walks: the walk runs no other device.⟧
- R242 · §3.5 · L818-820 — §3.8 checks the list before each walk and keeps and posts an image of each listed screen on each listed device, passed or failed.
  ⟦§3.8 checks the list before each walk, and keeps an image of each listed screen on each listed device, passed or failed, and posts them on the PR.⟧
- R243 · §3.5 · L820-822 — Each listed screen a case can reach appears in a case's steps; an unreachable changed screen is still listed, gets no image and the PR waits for the owner.
  ⟦each listed screen a case can reach appears in a case's steps. A changed screen no case can reach (behind the camera, say) is still listed: it gets no image, and the PR waits for the owner.⟧
- R244 · §3.5 · L822-824 — With a §3 UI paths row every changed file under it renders on a listed screen; add the missing line before the PR opens.
  ⟦When `repo-profile §3` has a `UI paths` row, every changed file under it renders on at least one listed screen; a changed UI file no listed screen shows is a missing line, added before the PR opens.⟧
- R245 · §3.5 · L825-827 — For your check holds what a walk cannot do, each a CHECK with Checks line and steps; a CHECK is not a case and §3.8 never reads it.
  ⟦**`## For your check` holds what a walk cannot do**: a camera capture, a push notification, a real network, what a real AI answer looks like. Each is a `### CHECK-<n>` with its `Checks` line and its steps. A CHECK is not a case: §3.8 never reads it, and the owner finds it on the PR after the merge.⟧
- R246 · §3.5 · L828-828 — A CHECK does not excuse a changed screen; a PR with nothing for the owner has no such section.
  ⟦**A CHECK does not excuse a changed screen:** the screen is still listed. A PR with nothing for the owner to check has no such section.⟧
- R247 · §3.5 · L829-830 — With §23, For your check also holds what its Blind spots row says a render cannot show.
  ⟦Where `repo-profile §23` exists, `## For your check` also holds what its Blind spots row says a render cannot show, for the screens this PR changes.⟧
- R248 · §3.5 · L831-834 — A visual unit's body has a Visual result section after For your check: the last result table with graded on PR and pass.
  ⟦**A unit with a `## Visual scope` table (§3.2a) carries a `## Visual result` section** after `## For your check`: the last pass's result table, one row per crop, `| id | state | crop | RMSE | limit | result | graded on |`, where `graded on` is the PR and pass that measured the row (`#98 v2`).⟧
- R249 · §3.5 · L834-837 — With Sign-off none the side-by-side path of each non-pass row follows; with end of run on a covered PR the image lines verbatim and the pack path once built.
  ⟦With `repo-profile §23` Sign-off `none`, the side-by-side path of each row that is not `pass` follows, on the machine that made it. With `end of run`, on a PR the pack covers (§3.2a), the verifier's `image` lines (§3.4) follow, verbatim, and the pack's path heads the section once the pack is built.⟧
- R250 · §3.5 · L837-838 — A final PR joins its units' tables with prefixed ids: V rows from its own verify, G rows from the sub-PRs.
  ⟦A final PR joins its units' tables, each id prefixed with its unit (`u2 V1`): its `V` rows from its own verify, and its units' `G` rows from their sub-PRs, `graded on` that sub-PR.⟧
- R251 · §3.5 · L839-841 — Before cases are final read the code at the PR head for every field, control and screen a step names, and rewrite a case naming what is not there.
  ⟦**Before the cases are final, read the code at the PR head** for every field, control and screen a step names. A case that names what the code does not have is rewritten.⟧
- R252 · §3.5 · L841-842 — Code lacking what its criterion asks is a defect fixed before the walk, back through §3.1.
  ⟦Code that lacks what its criterion asks for is a defect: fix it before the walk, back through §3.1.⟧
- R253 · §3.5 · L843-846 — A case checks code its devices run; a change only in an implementation no walked device runs proves nothing.
  ⟦**A case checks code its devices run.** A walk sees only the code a §21 device runs: where a screen has two implementations and the PR changes only the one no walked device runs, the walk sees the old screen and its `pass` proves nothing.⟧
- R254 · §3.5 · L846-849 — With a §21 Renders row run its command on the diff before cases are final, in the not-open-PR form; non-zero exit clears no file: run again or treat every file as printed.
  ⟦when §21 has a Renders row, run its command on the diff before the cases are final, in the form the row gives for a PR that is not open yet. It prints each changed file it cannot show a §21 device runs. A non-zero exit means a step failed and clears no file: run it again, or treat every changed file as printed.⟧
- R255 · §3.5 · L849-853 — A criterion only in printed files still gets its case with a device showing the screen, screen stays listed; the walk marks it blocked with a gap row and no image, so the PR waits (conditions 7 and 8).
  ⟦A criterion whose change is only in printed files still gets its case, with a §21 `Device` that shows its screen, and its screen stays on `## Screens`. The walk then marks that case `blocked`, with a gap row that names its `AC-<n>`, and takes no image of that screen, so the PR waits for the owner (§3.7's gate, conditions 7 and 8).⟧
- R256 · §3.5 · L853-855 — Never only a CHECK or Smoke: none for it; add a CHECK for the device that runs the change; with no Renders row judge from the diff.
  ⟦Never give such a criterion only a CHECK, which holds nothing, and never write `Smoke: none` for it, which is for a change with nothing to see. Add a CHECK for the device that runs the change as well. With no Renders row, judge from the diff which device runs what.⟧
- R257 · §3.5 · L856-865 — Every body carries the depth-conditional line: the D3, D2, or D0 and D1 form.
  ⟦Every adw PR body carries one depth-conditional line, naming the spec/plan dirs (`repo-profile §2`) — D3:⟧
  ⟦D2 (one artifact, critical-passed whole — adw-core §3): `… = the unit's contract; the spec and its `## Implementation` were critical-passed at init — review surface is the code diff.` · D0/D1 (no critical pass runs at these depths):⟧
  ⟦`<specs-dir>/<plans-dir> in this PR = the unit's contract, authored and critical-passed at init (design + spec + plan) — review surface is the code diff.`⟧
  ⟦`… = the unit's contract, authored at init and approval-approved — review surface is the code diff; verify discrimination is carried by the mutation gate.`⟧
- R258 · §3.5 · L865-867 — A port unit's line replaces the mutation gate with the render score and mutation mode.
  ⟦A port unit takes that line with "the mutation gate" replaced by "the render score, and the mutation check ran in `<fast|gate>` mode" (the mode its `mutation` row records).⟧
- R259 · §3.5 · L867-868 — Never claim a critical pass a depth did not run.
  ⟦Never claim a critical pass a depth did not run.⟧
- no-rule · L868-869 — why the line exists

## §3.6 — Review loop

- no-rule · L871-871 — heading
- R260 · §3.6 · L873-875 — In a §25 repo, for every PR including the final one, this session runs <own> <N> post apply at top level before the driver.
  ⟦One thing differs, for every PR this section reviews, the final PR included. Before the driver, this session runs the review itself, `<own> <N> post apply`, at the top level⟧
- R261 · §3.6 · L876-878 — Then dispatch the driver with one added line REVIEW: <report first line> or REVIEW: incomplete; its pr-ready runs no review.
  ⟦Then dispatch the driver below as written, with one line added to its brief: `REVIEW: <the report's first line>`, or `REVIEW: incomplete` when the call gave no report. The driver's `/adw:pr-ready` reads that line and runs no review (`pr-ready.md` §2).⟧
- R262 · §3.6 · L878-882 — Before and after the own call: fetch, stamp date, run the boundary call with phase review, branch origin/<unit-branch>, last gate vector, this call's review cycle, and --repeat on the second run only when the review pushed.
  ⟦Before the call and again after it, it runs `git fetch -q origin`, stamps `date +%s`, and runs §3's `adw-state.py boundary` with `--phase review`, `--branch origin/<unit-branch>` (the review pushes from its own worktree, so the local branch does not move), the last gate vector, `--review-cycle` set to this call's number, and, on the second run only and only when the review pushed, `--repeat`.⟧
- R263 · §3.6 · L882-883 — A fire 1 stop on the first run means no review call.
  ⟦A `fire 1 stop` line on the first run means no review call.⟧
- R264 · §3.6 · L883-884 — One call is one review cycle, the two stamps give the review duration and the tier is own.
  ⟦One call is one review cycle (`review n/2`), the two stamps give the `review` duration, and the tier is `own`.⟧
- R265 · §3.6 · L884-885 — Wherever /adw:build names /adw:code-review <N> <tier> apply it names <own> <N> post apply there.
  ⟦Wherever `/adw:build` names `/adw:code-review <N> <tier> apply`, it names `<own> <N> post apply` in that repo.⟧
- R266 · §3.6 · L887-889 — Dispatch one model: sonnet review driver per PR with the quoted wait and brief-floor line.
  ⟦**Dispatch ONE `model: sonnet` review driver per PR** (adw-core §8's Drive row). Its brief carries "wait for every agent you dispatch by `review-core.md` §10, never by polling, and end every brief you write with `review-core.md` §11's lines"⟧
- R267 · §3.6 · L889-894 — Its brief also carries the port wait block and §20 row, and the visual §23, table, last result table, fail-row exception and pack image step, for the driver to paste to its verifier.
  ⟦(for a port unit also §3.1's wait block and `repo-profile §20`'s Gate mode row, which the driver pastes into the verifier's brief for its gate-mode `verify`; for a unit with a `## Visual scope` table also `repo-profile §23`, that table, the unit's last result table and §3.4's `fail`-row exception, which the driver pastes into the verifier's brief for its visual rows, and the pack's image step on a PR the pack covers, §3.4)⟧
- R268 · §3.6 · L895-897 — Its brief says run /adw:pr-ready <N> apply with BASE, PASS=v2 or next, REF, the unit's verify, the mutation obligation and PRIOR set to the last pass.
  ⟦run `/adw:pr-ready <N> apply` with `BASE`, `PASS=v2` (the next `PASS` id when 3.4 already used `v2`) and `REF` set to 3.4's values, carrying the unit's `verify` command and 3.2's mutation obligation for the §4 re-pass inside it, and `PRIOR` (`/adw:pr-ready` §1) set to this unit's last pass.⟧
- R269 · §3.6 · L897-903 — PRIOR's PASS id and sha come from the evidence block's pass row by the fenced command, never from the branch or memory.
  ⟦Its `PASS` id and its 40-character `$VSHA` come from the evidence block's `pass` row (§3.4), never from the branch and never from memory:⟧
  ⟦gh pr view <N> --json body --jq .body | grep -m1 -oE '^[[:space:]]*pass[[:space:]]+v[0-9]+[[:space:]]+[0-9a-f]{40}' || echo "no pass row"⟧
- R270 · §3.6 · L904-904 — With no pass row the driver gets no PRIOR and its re-pass runs in full.
  ⟦`no pass row` → hand the driver no `PRIOR`; its re-pass runs in full.⟧
- R271 · §3.6 · L904-907 — PRIOR's rows are copied from the PR body: per-gate table (both A/B on a tripwire), mutation, render grade, visual table.
  ⟦Its rows are copied from the PR body: the per-gate table (on a `/adw:pr-ready` §4.2 tripwire hit, both A/B tables under their `clean-checkout evidence — NOT verifier-green` header), the mutation row, a port unit's render-grade row, and a unit's visual table (§3.4).⟧
- R272 · §3.6 · L907-909 — The brief asks for Layer 2 only plus open-findings, Layer 1 suppressed.
  ⟦Return **Layer 2 only, plus the open-findings lines below** (`/adw:pr-ready` §7 — suppress Layer 1 in the brief):⟧
- R273 · §3.6 · L909-914 — The return carries the ready or blocked line with verified sha7, review cycle count and tier, gate table, mutation and visual rows or reused line, §5 count and open-findings, §8 cleanup line and on blocked the question with default.
  ⟦the `ready|blocked` machine line with `verified <sha7>`, the review cycle count and tier, the per-gate table and mutation row (and a unit's visual table, with its `image` lines) from the re-pass (or the reused ones, with `/adw:pr-ready` §7's `pass: reused <PASS id> at <sha7>` line), the §5 review-evidence count, the `/adw:pr-ready` §5 open-findings lines (`closed:` / `open:`, or `open-findings: none` / `fetch failed` / `NOT RUN`), the §8 cleanup line, and on `blocked` the question with its default.⟧
- R274 · §3.6 · L914-916 — Before pr-ready the brief asks the driver the bold Screens question.
  ⟦The brief also asks the driver one question before `/adw:pr-ready`: **does the PR body's `## Screens` list every screen that a changed file under `repo-profile §3`'s `UI paths` renders?**⟧
- R275 · §3.6 · L916-919 — A missed screen is a finding: the driver adds its line with tokens and a reaching step when possible, and returns one of the three screens lines.
  ⟦A screen it misses is a finding like any other: the driver adds its line to `## Screens`, its devices as §21 Devices tokens (§3.5), and, when a case can reach it, a step that reaches it to that case (`gh pr edit <N> --body-file`), and returns `screens: +<n> <SCREEN ids>`, `screens: complete`, or `screens: no UI paths row`.⟧
- R276 · §3.6 · L919-921 — A ready return without open-findings lines has not returned: blocked with default run /adw:pr-ready <N>, not /adw:build.
  ⟦**A `ready` return without the open-findings lines has not returned:** the PR is `blocked` with `default: run /adw:pr-ready <N>` — not `/adw:build <slug>`, which halts at Phase 0 on the still-open PR.⟧
- R277 · §3.6 · L921-922 — A blocked decided before pr-ready §5 carries no lines and needs none.
  ⟦A `blocked` decided before `/adw:pr-ready` §5 (a red gate, an escalation, a count of `0`) carries no lines and needs none.⟧
- R278 · §3.6 · L922-924 — ready needs open-findings: none or closed: lines only; any open, fetch failed or NOT RUN is blocked.
  ⟦**`ready` needs `open-findings: none`, or `closed:` lines only:** any `open:`, `fetch failed` or `NOT RUN` beside a `ready` line is `blocked`.⟧
- R279 · §3.6 · L924-925 — The orchestrator copies the closed lines into the evidence block's open-findings field.
  ⟦The orchestrator copies the `closed:` lines into the evidence block's `open-findings` field.⟧
- R280 · §3.6 · L925-928 — The return also carries a boundary log, one row per boundary crossed: date, head, gate vector, PR state.
  ⟦**Plus the boundary log**, one row per boundary the driver crossed (each review cycle's end, the §4 re-pass's end): `date +%s` at the crossing, `git rev-parse origin/<unit-branch>` after it, the gate exit-code vector, and `gh pr view --json state`.⟧
- R281 · §3.6 · L928-930 — The orchestrator evaluates conditions 5 and 6 over the rows on return and fills the review and reverify durations.
  ⟦The orchestrator evaluates §3's conditions 5 and 6 over those rows **on return** and fills the evidence block's `review` / `reverify` durations from the stamps.⟧
- R282 · §3.6 · L930-933 — Inside the driver the bounds are the 2-cycle cap and review-core §7's stops; a return without the log is blocked, default re-run /adw:build.
  ⟦Inside the driver the live bounds are `/adw:pr-ready` §3's 2-cycle cap and `review-core.md` §7's stops; a driver that returns without the log has not returned, and the PR is `blocked` with `default: re-run /adw:build <slug>`.⟧
- R283 · §3.6 · L933-936 — The driver runs pr-ready §2 to §8 in the main checkout and everything it dispatches nests under it.
  ⟦The driver runs `/adw:pr-ready` §2, §3, §4, §5, §6, §7 and §8 in the main checkout; `/adw:code-review`, its lanes, §4's relay verifier and §5's grader all nest under the driver's window⟧
- R284 · §3.6 · L936-937 — A subagent can invoke skills and dispatch agents, each pinned by §8.
  ⟦a subagent can invoke skills and dispatch agents, and every one of those dispatches is pinned by adw-core §8 as it would be here.⟧
- R285 · §3.6 · L938-942 — A driver that cannot invoke a skill says so first: dispatch once more with the quoted line and put the note on the run report; a second is blocked with default run /adw:pr-ready <N> apply.
  ⟦A driver that cannot invoke a skill at all returns that as its first line. Dispatch it once more, its brief adding:⟧
  ⟦Put `note review #NNN — driver could not run /adw:pr-ready` on the run report. A second such return → the PR is `blocked`, `default: run /adw:pr-ready <N> apply`.⟧
  ⟦"Read `pr-ready.md` from `<plugin>/commands/` (absolute path) and follow it as the command, and `code-review.md` the same way where its §3 invokes `/adw:code-review`."⟧
- R286 · §3.6 · L942-942 — This session never runs §3.6 inline.
  ⟦This session never runs §3.6 inline.⟧
- no-rule · L942-943 — status of the nesting proof
- R287 · §3.6 · L945-950 — pr-ready owns the mechanism: tier scoring from code-only diff, 2-cycle cap, since delta scope, unconverged not ready, review-evidence gate, open-findings grade, $VSHA void rule, re-pass.
  ⟦`/adw:pr-ready` owns the mechanism (and, through it, `repo-profile §7`'s gate-file list and `§9`'s CI coverage): tier scoring from the code-only diff, the 2-cycle cap, the `since:<sha>` delta scope that makes cycle 2 grade only the fix, the unconverged → not-`ready` rule, the fetched review-evidence gate (with the `submittedAt` / UTC-normalisation facts it depends on) and its open-findings grade, the `$VSHA` void rule, and the post-review re-pass.⟧
- R288 · §3.6 · L951-951 — Do not restate or run any of it here.
  ⟦One copy; do not restate, and do not run any of it here.⟧
- no-rule · L953-961 — why a driver
- R289 · §3.6 · L961-963 — What only this session knows (BASE, PASS, REF, verify, cycle counters, evidence block, chain) goes in the brief and comes back in the return.
  ⟦What only this session knows — `BASE`/`PASS`/`REF`, the unit's `verify`, the cycle counters, the evidence block, the chain — is what the brief carries in and the return carries out.⟧
- R290 · §3.6 · L965-966 — /adw:code-review is the review (<own> in a §25 repo); own review subagents are no substitute or supplement.
  ⟦**`/adw:code-review <N> <tier> apply` IS the review (in a `repo-profile §25` repo, `<own>` is, above). Dispatching your own review subagents is not a substitute for it, and not a supplement to it.**⟧
- no-rule · L967-972 — what code-review carries and the history of skipping it
- R291 · §3.6 · L972-973 — A PR whose review did not run /adw:code-review is said so on the report.
  ⟦If a PR's review did not run `/adw:code-review`, say so on the report (adw-core §7's `note review #NNN` line).⟧
- R292 · §3.6 · L973-976 — Prefer fixing tier or scope to hand-rolling; a lens code-review lacks belongs in code-review.md.
  ⟦Prefer fixing the tier or the scope over hand-rolling a replacement — and if a diff genuinely needs a lens `/adw:code-review` lacks, that belongs in `code-review.md`.⟧
- R293 · §3.6 · L978-979 — adw-build always passes apply: push consent, never merge consent.
  ⟦adw-build always passes `apply` — the recorded push-consent carve-out, and NEVER merge consent⟧
- R294 · §3.6 · L981-983 — Review cycle 2 is bounded by pr-ready §3's cap and §3's progress conditions, never elapsed time.
  ⟦**Cycle cap only.** Review cycle 2 is bounded by `/adw:pr-ready` §3's cap and by §3's five progress conditions — never by elapsed time.⟧
- R295 · §3.6 · L983-983 — The single first review always runs.
  ⟦The single first review always runs regardless: it is a completion, not a loop.⟧
- no-rule · L983-985 — why code-only tier scoring
- R296 · §3.6 · L986-988 — Every review-driven fix is its own commit prefixed fix(review):, with no exception for copy, docs or plan-card edits; Phase 0 step 7 reads the prefix.
  ⟦**Every review-driven fix lands as its own commit prefixed `fix(review):`** — no exceptions for copy, docs, or plan-card touch-ups. Phase 0 step 7 uses that prefix as the review-cycle tripwire.⟧
- no-rule · L988-991 — history of unprefixed commits
- R297 · §3.6 · L991-993 — Several fix(review): commits in one cycle are fine; the cycle count comes from the evidence block, not from counting commits.
  ⟦Several `fix(review):` commits in ONE cycle are fine and expected; the cycle count comes from the evidence block §3.4 writes into the PR body, not from counting these (Phase 0 step 7).⟧
- R298 · §3.6 · L994-996 — Escalation is blocked with label and PR body carrying question and default; a blocked sub-PR is carried, not asked about.
  ⟦**Escalation → `blocked`**: label, PR body carrying the question + recommended default. A blocked sub-PR is carried, not asked about: §3.7 merges it and the chain builds on the default.⟧
- R299 · §3.6 · L997-999 — After the review loop 3.4 runs against the pushed head, inside the driver, as pr-ready §4 and §5 with PASS=v2, which is why the brief carries verify and mutation.
  ⟦**After the review loop, 3.4 runs against the PUSHED head** — inside the driver, as `/adw:pr-ready` §4 and §5 with `PASS=v2` (the next id on a re-run), which is why the brief carries the unit's `verify` and the mutation obligation.⟧
- no-rule · L999-1001 — why the re-pass is needed
- R300 · §3.6 · L1001-1003 — A head equal to PRIOR's $VSHA reuses that pass and §5 still runs; any moved commit gets a full pass.
  ⟦**A head equal to `PRIOR`'s `$VSHA` reuses that pass** (`/adw:pr-ready` §4.0): no commit landed after it, so the tree is the one that pass checked, and §5 still runs. A head that moved by any commit gets a full pass.⟧
- R301 · §3.6 · L1003-1006 — The orchestrator asserts the returned verified sha7 against origin/<unit-branch> before printing anything, and $VSHA is the returned value.
  ⟦**The orchestrator asserts the returned `verified <sha7>` against `git rev-parse origin/<unit-branch>` before printing anything** — one `rev-parse`, the single check this session does run itself, and the `$VSHA` 3.7 keys on is the returned value, never a fresh derivation.⟧
- R302 · §3.6 · L1007-1011 — A void the session cannot re-earn (review cap spent, boundary cap fired, run ending) is blocked, never failed, for gate-green but unconverged shapes only.
  ⟦**A void the session cannot re-earn** — the review cap is spent, the boundary cap (§3 condition 6) fired, or the run is ending — lands `blocked`, never `failed`. (Conditions 1–5 route to `failed` per §3; this bullet covers only the gate-green-but-unconverged shapes.)⟧
- R303 · §3.6 · L1011-1013 — Its line is the quoted blocked line; blocked is terminal so the not-terminal abort no longer applies.
  ⟦The line: `blocked #NNN <unit> — amended post-review (head ≠ reviewed <sha>); default: re-run /adw:build <slug> · ⏱ <N>m`. `blocked` is terminal, so Phase 3's not-terminal abort stops applying to it.⟧
- no-rule · L1014-1015 — history of an unreviewed amendment
- R304 · §3.6 · L1015-1016 — Commits landing after the session ends move the head off its verified row, so no run merges that PR.
  ⟦Commits landing after the session ends move the head off its `verified` row, so no run merges that PR (§3.7).⟧
- R305 · §3.6 · L1017-1018 — The blocked default names adw: run code-review then re-run /adw:build.
  ⟦**The `blocked` default line names adw**, not `/adw:pr-ready`: `default: run /adw:code-review <N> <tier> apply, then re-run /adw:build <slug>`.⟧
- R306 · §3.6 · L1018-1022 — Exception: for a §5 open-findings reason keep pr-ready's own default.
  ⟦**One exception:** when `/adw:pr-ready`'s reason is one of §5's open-findings reasons (`open:`, `fetch failed`, `NOT RUN`), keep its own default (`fix <finding> on <headRefName>, then re-run /adw:pr-ready <N>`, or `re-run /adw:pr-ready <N>`).⟧

## §3.7 — Terminal states

- no-rule · L1024-1024 — heading
- R307 · §3.7 · L1026-1028 — ready: write the verified row from $VSHA; independent or final PR goes to the merge gate after §3.8 and the relay, merges on pass, else stays open for the human or an orchestrator release on 7, 8 or 9.
  ⟦| **ready** | write the `verified` row (§3.4) from `$VSHA`. Independent/final PR: after §3.8 and its screenshot relay, the merge gate below; it merges on `pass`, else the PR stays open and the human reviews, previews, merges (or an orchestrator releases a hold on 7, 8 or 9 with a cause: adw-core §6, `adw-orchestrate.md` §8).⟧
- R308 · §3.7 · L1028-1028 — A PR waiting for §3.2a's sign-off holds 10 until the owner's ok; a ready sub-PR merges now without asking.
  ⟦A PR that waits for §3.2a's sign-off holds `10` until the owner's `ok`. Sub-PR: merge it now, without asking (adw-core §6) — the merge procedure below, with the `verified` row as the head |⟧
- R309 · §3.7 · L1029-1029 — blocked: label, body and verified row when a sha was returned; independent or final left open; sub-PR carried and the next unit built on the default, or the chain halts listing unbuilt units.
  ⟦| **blocked** | label `adw:blocked`, PR body, and the `verified` row (§3.4) when the driver returned `verified <sha7>`. Independent/final PR: leave open. Sub-PR → **carried**: merge it by the procedure below and build the next unit on its recommended default; the final PR answers for it (Phase 4). Sub-PR that cannot be carried (below) → chain halts; the halting PR's body lists every unbuilt unit of its chain |⟧
- R310 · §3.7 · L1030-1030 — failed: label, body with the last red output, non-draft; a sub-PR halts the chain the same way.
  ⟦| **failed** | label `adw:failed`, PR body with the last red gate output, non-draft. Sub-PR → chain halts, same bookkeeping |⟧
- R311 · §3.7 · L1032-1035 — A blocked or failed PR's label is added and read back by one adw-state.py label call; on label error retry once, then report it.
  ⟦**A `blocked` or `failed` PR wears its label, checked.** One call adds and reads it back: `S="<plugin>/scripts/adw-state.py"; python3 "$S" label --pr <n> --label adw:<blocked|failed>`⟧
  ⟦must print `label adw:<…> on #<n>`; `label error — <why>` → retry once, then put the line on the run report.⟧
- no-rule · L1035-1037 — history of missing labels
- R312 · §3.7 · L1039-1039 — The sub-PR merge procedure is step 0 then one Bash call.
  ⟦**Sub-PR merge procedure (adw-core §6 carve-out).** Step 0, then one Bash call:⟧
- R313 · §3.7 · L1041-1045 — Step 0, with §24: run the overlap test; only registry lines means sync then restart at step 0; no line, a code line or test failed goes to step 1.
  ⟦Where the profile has `repo-profile §24`: the overlap test (the registry sync, below), with `<B>` = `adw/<slug>` and the `verified` row's sha. Only `registry` lines → the registry sync of a sub-PR first, then this procedure from step 0 again, at the `verified` row its re-pass wrote. No line, a `code` line or `test failed` → step 1: a conflict there fails step 1's merge (`hold call`) as any conflict does.⟧
- R314 · §3.7 · L1046-1048 — Step 1: merge by the gate script, alone in its own Bash call, with the verified row's sha as a literal.
  ⟦The merge, by the merge gate script (`<plugin>/scripts/adw-merge-gate.py`), alone in its own Bash call, with the sha written out as a literal: the evidence block's `verified` row (§3.4), which a run wrote from `$VSHA`.⟧
- R315 · §3.7 · L1049-1052 — The sub-PR merge command is the fenced block.
  ⟦python3 "$C" merge --sub --repo "$(gh repo view --json nameWithOwner --jq .nameWithOwner)" --pr <n> --slug <slug> --head <full sha>⟧
- R316 · §3.7 · L1053-1055 — The script re-asserts base and head equal the verified sha, squash-merges with --match-head-commit and reads the PR back.
  ⟦The script re-asserts provenance before it merges: the base is still `adw/<slug>`, and the head and the `verified` row both equal `<full sha>`. Then it squash-merges with `--match-head-commit <full sha>` and reads the PR back.⟧
- R317 · §3.7 · L1055-1058 — It prints merged, hold <n> (provenance, nothing merged) or hold call; on hold call the body names the line and nobody merges again before reading the PR.
  ⟦It prints `merged <sha7>`, `hold <n> <reason>` (a provenance mismatch: nothing merged) or `hold call — <gh error>` (the merge call failed twice, the PR did not read `MERGED`, or it could not be read back: the PR body names the line, and nobody merges again before reading the PR).⟧
- R318 · §3.7 · L1058-1060 — The row survives compaction and sessions, so a resumed run merges a ready sub-PR or carries a blocked one the same way.
  ⟦The row survives a compaction and a new session, so a resumed run merges a `ready` sub-PR, or carries a `blocked` one with a verified head, the same way.⟧
- R319 · §3.7 · L1060-1064 — A carried blocked sub-PR needs a driver-returned verified sha (port not converged returns one); with none it is not carried and the chain halts, never merge.
  ⟦For a carried `blocked` sub-PR the driver must have returned `verified <sha7>` (a port unit that is `port not converged` returns one too). A `blocked` sub-PR whose driver returned no `verified <sha7>` (a void such as `REVIEW NOT COMPLETE`, a driver that returned without its log, a stale-base abort) has no sha to pass: it is not carried, the chain halts `blocked`, never merge.⟧
- R320 · §3.7 · L1064-1064 — Any hold line halts the chain blocked, never merge, and the body names the line.
  ⟦Any `hold` line → the chain halts `blocked`, never merge (PR body names the line).⟧
- R321 · §3.7 · L1064-1067 — The call's description is the stated squash-merge text and its shape matches the gate's check call with values written out.
  ⟦The call's `description` is `Squash-merge sub-PR #<n> into adw/<slug> (integration branch, not <INTENT_BASE>)`. The call has the same shape as the merge gate's `check` call (step 1 below), with every value but `$R` and `$C` written out.⟧
- no-rule · L1067-1069 — history of denied typed merges
- R322 · §3.7 · L1069-1069 — A denial of this call is handled below.
  ⟦A denial of this call is handled below.⟧
- R323 · §3.7 · L1071-1074 — A typed gh pr merge is never the merge: every merge goes through the script; a guard denial of a typed one is not a merge failure, run the script.
  ⟦**A typed `gh pr merge` is never the merge.** Every merge this contract makes goes through the script, which runs `gh pr merge` itself after its own checks. Where the consuming repo installed the `adw-guard` hook (README, "Installing it in a repo"), a `gh pr merge` the model types is denied, and that denial is not a merge failure: run the script instead.⟧
- R324 · §3.7 · L1074-1076 — A denied script call halts the chain blocked with the ! gh pr merge default; never re-shape the command.
  ⟦A permission denial of the script call → the chain halts `blocked` with `default: run ! gh pr merge <n> --squash --match-head-commit <full sha>, then re-run /adw:build <slug>`. Never re-shape the command to get a denied merge through.⟧
- R325 · §3.7 · L1077-1079 — After the merge fetch origin and continue from origin/adw/<slug>; the local ref is never truth.
  ⟦After the merge, `git fetch origin` — the chain continues from `origin/adw/<slug>` (the merge advanced origin only; the local ref is never a source of truth).⟧
- R326 · §3.7 · L1079-1081 — Squash or the §3 convention keeps the integration branch linear; feat and fix-attempt commits stay reviewable in the sub-PR.
  ⟦Squash (or `repo-profile §3`'s merge convention) keeps the integration branch linear; the `feat` + `fix-attempt-N` commits stay reviewable inside the sub-PR itself.⟧
- R327 · §3.7 · L1083-1084 — A blocked sub-PR is merged without asking unless one of the listed exceptions, which halt the chain.
  ⟦A `blocked` sub-PR is merged, and the owner is not asked, unless one of these holds — then the chain halts at it:⟧
- R328 · §3.7 · L1086-1087 — Exception: depth escalation or shape escalation.
  ⟦its reason is a `depth escalation` or a `shape escalation` (§3.1);⟧
- R329 · §3.7 · L1088-1090 — Exception: a gate red on its pushed head, except port not converged for that parity result only.
  ⟦a gate is red on its pushed head. One exception: a port unit that is `port not converged` (§3.1) is carried for that unconverged parity result. Any other red gate on that unit still halts;⟧
- R330 · §3.7 · L1091-1091 — Exception: no verified sha returned.
  ⟦the driver returned no `verified <sha7>`.⟧
- R331 · §3.7 · L1093-1095 — After a carried merge edit Next: to the carried form and keep the adw:blocked label, which Phase 4 reads; the label alone suffices if the edit fails.
  ⟦After the merge, edit the sub-PR body's `Next:` line to the carried form (adw-core §7), and keep the `adw:blocked` label: the label on a merged sub-PR is the record Phase 4 reads. If the edit fails or the run ends before it, the label alone is the record.⟧
- R332 · §3.7 · L1095-1096 — The run neither prints the block as a question nor ends its turn on it.
  ⟦The run does not print the block as a question and does not end its turn on it.⟧
- R333 · §3.7 · L1096-1099 — Review cap Warnings, escalated finding, gate-file diff and unclosed findings are all carried; the gate-file tripwire fires again on the final PR where the owner signs.
  ⟦Review cap with Warnings left, an escalated finding, a gate-file diff, open findings `/adw:pr-ready` §5 could not close: all carried. A carried gate-file diff is still in the final PR's diff, so §3.4's gate-file tripwire fires on the final PR and the owner signs it there.⟧
- R334 · §3.7 · L1101-1105 — The registry sync needs §24, else nothing in it runs; B, head sha, globs, x-globs and Regenerate are as defined.
  ⟦**The registry sync — a merge whose only overlap is registry paths (adw-core §4.1).** It needs `repo-profile §24`; with none, no path is a registry path and nothing in this paragraph runs.⟧
  ⟦Below, `<B>` is the PR's base branch, `<head sha>` the 40-character sha of its `verified` row, `<globs>` §24's Paths, each one quoted, `<x-globs>` the same globs, each written `':!<glob>'`, and `<Regenerate>` §24's Regenerate command.⟧
- R335 · §3.7 · L1107-1111 — The overlap test is one Bash call from the main checkout, the fenced command.
  ⟦**The overlap test**, one Bash call, from the main checkout:⟧
  ⟦git fetch -q origin && F=$(git merge-base "origin/<B>" <head sha>) && RB=$(git diff --no-renames --name-only "$F" "origin/<B>" -- <globs>)⟧
- R336 · §3.7 · L1113-1115 — No line: no shared path; only registry lines: registry overlap; any code line or test failed: not one.
  ⟦No line: the base's new commits share no path with the PR. Only `registry` lines: a registry overlap. Any `code` line, or `test failed`: not one. A `git diff` that fails (a bad glob, an unfetched sha) prints `test failed`, never a partial list.⟧
- R337 · §3.7 · L1117-1120 — The registry resolution runs in a tree stopped in a no-commit merge; Regenerate settles, the block proves nothing else moved, and prints resolved or stop.
  ⟦**The registry resolution**, one Bash call, in a `<tree>` where a `git merge --no-commit` of `origin/<B>` has stopped, with conflicts or without. Regenerate settles the conflicted registry files and recounts; the block then proves that nothing else moved. It prints `resolved <sha>` (it committed the merge) or `stop <reason>` (it aborted the merge):⟧
- R338 · §3.7 · L1122-1137 — The resolution block.
  ⟦( T="<tree>"; L="$(mktemp)" stop() { git -C "$T" merge --abort 2>/dev/null; echo "stop $*"; exit 1; }⟧
  ⟦git -C "$T" commit -q -m "chore(registry): sync <B> at $(git -C "$T" rev-parse --short MERGE_HEAD)" || stop "commit failed"⟧
- R339 · §3.7 · L1139-1141 — The sub-PR registry sync is three Bash calls with the head branch and number defined.
  ⟦**The registry sync of a sub-PR** (step 0 above), three Bash calls. `<head branch>` is `adw/<slug>-uNN`, `<N>` the sub-PR's number:⟧
- R340 · §3.7 · L1142-1150 — Call 1 makes the tree and starts the merge, printing tree or stop.
  ⟦The tree, and the merge started in it. It prints `tree <path>` or `stop <reason>`:⟧
  ⟦git -C "$R" worktree add -q --detach "$S" "<head sha>" || { echo "stop no tree"; exit 1; }⟧
- R341 · §3.7 · L1151-1151 — Call 2 is the registry resolution in the printed tree.
  ⟦The registry resolution, with `<tree>` the printed path.⟧
- R342 · §3.7 · L1152-1157 — Call 3, on resolved, pushes and removes the tree, printing synced.
  ⟦`resolved` → push it and remove the tree; this prints `synced <sha>`:⟧
  ⟦git -C "$S" push -q origin "HEAD:refs/heads/<head branch>" && echo "synced $(git -C "$S" rev-parse HEAD)"⟧
- R343 · §3.7 · L1158-1161 — Any stop removes a printed tree and halts the chain blocked with the registry sync default; a kept line goes on a note line.
  ⟦`stop` at any step → `git -C "<main checkout>" worktree remove "<tree>" || echo "kept <tree>"` when a tree was printed, and the chain halts `blocked`: `registry sync — <reason>; default: merge adw/<slug> into <head branch>, settle the conflict, then /adw:pr-ready <PR number>, then re-run /adw:build <slug>`. A `kept` line goes on a run-report `note` line for `/adw:cleanup`.⟧
- R344 · §3.7 · L1163-1165 — After synced the PR runs §3.4 and §3.6 again at the pushed head with the next PASS id and fresh counters.
  ⟦After `synced`, the head is no longer the `verified` row, and the merge brought code into it: the PR runs §3.4 and §3.6 again at the pushed head, with the next `PASS` id and fresh review-cycle and boundary counters (`/adw:pr-ready` §6), as §3.8 step 5 does after a smoke fix.⟧
- R345 · §3.7 · L1165-1166 — Every gate run on that head includes §24's Check gate.
  ⟦Every gate run on that head includes §24's Check gate, obligated or not.⟧
- R346 · §3.7 · L1166-1170 — A fix cycle there first fast-forwards the unit worktree and checks it; non-zero starts no cycle and halts blocked.
  ⟦A fix cycle on that head first brings the unit's worktree to it, in one Bash call: `git -C "<unit worktree>" fetch -q origin && git -C "<unit worktree>" merge --ff-only origin/<head branch>⟧
  ⟦A non-zero exit starts no cycle: the chain halts `blocked`, `registry sync — the unit worktree is not at the synced head`.⟧
  ⟦merge --ff-only origin/<head branch> && [ "$(git -C "<unit worktree>" rev-parse HEAD)" = "$(git -C "<unit worktree>" rev-parse origin/<head branch>)" ]`⟧
- R347 · §3.7 · L1170-1171 — A blocked sub-PR stays blocked with its earlier reason and is carried or halts as above.
  ⟦A `blocked` sub-PR stays `blocked`, with its earlier reason, whatever the re-pass returns, and is carried or halts by the rules above.⟧
- R348 · §3.7 · L1171-1173 — At most two syncs per PR, counted before each; at 2 the chain halts.
  ⟦A PR gets at most two syncs: count them before each one with `git log --format=%s origin/adw/<slug>..origin/<head branch> | grep -c '^chore(registry): sync' || true`, and at `2` the chain halts as on a `stop`.⟧
- R349 · §3.7 · L1175-1177 — An independent PR and an open final PR are never synced by the run; the close sync runs before the final PR exists.
  ⟦An independent PR, and a final PR once it is open, is never synced by the run. (Phase 4's close sync runs before the final PR exists.)⟧
- R350 · §3.7 · L1177-1179 — The merge gate takes a registry overlap that merges cleanly; a conflicting one waits for the owner.
  ⟦The merge gate below takes a registry overlap that merges without a conflict. One that conflicts waits for the owner.⟧
- R351 · §3.7 · L1181-1184 — The gate runs on a ready independent or final PR after §3.8 and the relay, on every PR of the intent whatever its flag, never on a sub-PR, blocked or failed PR.
  ⟦It runs on a `ready` independent or final PR, after §3.8 and its screenshot relay, on every PR of the intent whatever its flag: the gate reads the flag itself (condition 1). Never on a sub-PR, never on a `blocked` or `failed` PR.⟧
- R352 · §3.7 · L1184-1188 — Every step writes the merge row by one gh pr edit; a hold ends the gate, the PR stays open, the report line says held, no label, and the run goes on.
  ⟦Every step below writes the result as the evidence block's `merge` row (§3.4) with one `gh pr edit`, and a `hold` ends the gate: the PR stays open, the run-report line ends `· held <n>: <reason>` (adw-core §7), and the run goes on to its next unit. No label is added for a hold.⟧
- R353 · §3.7 · L1189-1192 — Step 1 check: one Bash call with timeout 600000, naming every carried unit's spec path (final PR: every unit of the chain).
  ⟦**Check**, in one Bash call with `timeout: 600000` (the script stops polling after 7 minutes), naming as a repo path the spec of every unit this PR carries: its title's unit field, and for a final PR every unit of its chain.⟧
- R354 · §3.7 · L1192-1193 — Every later call of the gate starts with the block's first line again.
  ⟦Every later call of this gate starts with this block's first line again: shell variables do not survive between Bash calls.⟧
- R355 · §3.7 · L1194-1197 — The check command is the fenced block.
  ⟦python3 "$C" check --repo "$(gh repo view --json nameWithOwner --jq .nameWithOwner)" --pr <N> --profile "$R/.claude/adw/profile" --spec-path <spec path>⟧
- R356 · §3.7 · L1198-1200 — pass goes to step 2; hold writes the row and stops; a gate error or no line at all is a hold 0.
  ⟦One line comes back. `pass` → step 2. `hold <n> <reason>` → write `merge hold <n> — <reason> · at <head sha7>` and stop. `hold 0 gate error: …` (exit 2) is a hold like any other, and so is no line at all (the call was cut off): `hold 0 gate error: no line`.⟧
- R357 · §3.7 · L1201-1203 — Step 2 trial: one Bash call with the trial command; base unmoved goes to step 4 with that row ending.
  ⟦**Trial against the base**, one Bash call: step 1's first line, then `python3 "$C" trial --checkout "$R" --pr <N> --slug <slug> --base <INTENT_BASE> --head <the verified row's sha>`. `base unmoved` → step 4, and the row will end `· base unmoved`.⟧
- R358 · §3.7 · L1203-1207 — hold 6 overlap with §24 and only registry lines: make the merge tree with (c)'s block and run step 3 there, row ending registry overlap ok.
  ⟦`hold 6 overlap: <files>` and, where the profile has `repo-profile §24`, the overlap test (the registry sync, above, with `<B>` = `<INTENT_BASE>`) prints only `registry` lines → a registry overlap: make the merge-result tree with the block in (c) of "The owner's word on a base that moved" (below). Its `tree <path> base <sha>` → step 3 in that tree, and the row will end `· registry overlap ok at <base sha7>`⟧
- R359 · §3.7 · L1208-1209 — Its conflict writes hold 6 registry conflict and stops; its no tree goes to (f).
  ⟦its `conflict` → write the row as `hold 6 — overlap: <files> (registry conflict)` and stop; its `no tree` → (f) of that section, with the reason it gives there.⟧
- R360 · §3.7 · L1209-1210 — Any other hold 6 writes the row and stops; tree goes to step 3 there.
  ⟦Any other `hold 6 …` → write the row and stop. `tree <path> base <sha>` → step 3 in that tree.⟧
- R361 · §3.7 · L1211-1214 — Step 3: with a §21 Lock row take the lock first and release after; a held lock is waited on as §3.8 queues, then hold 6 lock held.
  ⟦**Gates in the trial tree.** On a repo whose §21 has a Lock row, take the lock first with the row's take command for `<slug>`, and release it with the row's release command when the gates end; a lock another walk holds is waited on as §3.8 step 3's Queued step waits, and still held at its deadline is `hold 6 lock held by <s>`.⟧
- R362 · §3.7 · L1214-1217 — Provision per §4 and dispatch one sonnet agent with tree, base and obligated gates including [slow] ones.
  ⟦Provision the tree as `repo-profile §4` says, then dispatch ONE agent, `model: sonnet`, with the tree path, `origin/<INTENT_BASE>` as the base and the `repo-profile §5` gates the PR's diff obligates (`repo-profile §6`), including the ones §5 marks `[slow]`: no pass has checked this tree.⟧
- R363 · §3.7 · L1217-1218 — On a registry overlap add §24's Check gate.
  ⟦On a registry overlap (step 2), add §24's Check gate, obligated or not.⟧
- R364 · §3.7 · L1218-1221 — It runs each gate in the tree (through the gate script when named, its rule pasted), writes outside the tree, edits nothing, returns one line per gate.
  ⟦It runs each gate in the tree (through the gate script, when `repo-profile §5` names one: review-core §4, that section read alone and pasted in the brief), writes every output under a `mktemp -d` directory outside the tree, edits nothing, and returns one line per gate: `<gate> <exit code>`.⟧
- R365 · §3.7 · L1221-1222 — A non-zero exit or a missing line is hold 6 gate red.
  ⟦Any non-zero exit, or a gate with no line → `hold 6 gate <name> red`.⟧
- R366 · §3.7 · L1222-1225 — Green or red, then discard in one Bash call; exit 1 leaves the tree for cleanup with a note line and changes nothing.
  ⟦Then, gates green or red, run step 1's first line, then `python3 "$C" discard --checkout "$R" --tree <path>`, in one Bash call. Exit 1 leaves the tree for `/adw:cleanup`; print it on a `note` line, and it does not change the result.⟧
- R367 · §3.7 · L1225-1226 — A later trial removes a clean leftover and holds 0 on a dirty one; red writes the row and stops; green goes to step 4 with the row ending.
  ⟦A later trial of the same PR removes a leftover tree that is clean, and holds `0` on one that is not. Gates red → write the row and stop. Green → step 4, and the row will end `· base trial ok at <base sha7>` (after a registry overlap, `· registry overlap ok at <base sha7>`).⟧
- R368 · §3.7 · L1227-1228 — Step 4: one Bash call, the script's merge alone with the verified sha literal.
  ⟦**The merge, one Bash call**: step 1's first line, then the script's `merge`, alone, with the sha written out as a literal (the `verified` row's):⟧
- R369 · §3.7 · L1229-1231 — The gate merge command is the fenced block.
  ⟦python3 "$C" merge --repo "$(gh repo view --json nameWithOwner --jq .nameWithOwner)" --pr <N> --head <full sha> --base <INTENT_BASE> --profile "$R/.claude/adw/profile" --spec-path <spec path>⟧
- R370 · §3.7 · L1232-1232 — With timeout 600000 and the same spec-path list as step 1.
  ⟦with `timeout: 600000`, and the same `--spec-path` list as step 1.⟧
- R371 · §3.7 · L1232-1235 — The script runs step 1's check again, since the owner may have switched off, added adw:hold or changed the profile.
  ⟦The script runs step 1's check again first: the owner may have turned the switch `off`, added `adw:hold` or changed the profile meanwhile (`off` also stops a run already in flight).⟧
- R372 · §3.7 · L1235-1238 — It re-reads the PR: base equals INTENT_BASE and is not production, head equals the sha, no adw:hold label.
  ⟦Then it re-reads the PR: the base must equal `<INTENT_BASE>` and must not be the production branch, the head must equal `<full sha>`, and no `adw:hold` label (`hold 2 base changed`, `hold 3 head moved`, `hold 1 the PR has the adw:hold label`).⟧
- R373 · §3.7 · L1238-1240 — Only then gh pr merge with §3's convention flag and --match-head-commit, no --auto and no --delete-branch.
  ⟦Only then does it run `gh pr merge <N> <flag> --match-head-commit <full sha>`, where `<flag>` is `repo-profile §3`'s merge convention (`squash` → `--squash`, `merge` → `--merge`, `rebase` → `--rebase`), with no `--auto` and no `--delete-branch`⟧
- R374 · §3.7 · L1240-1242 — It reads back MERGED (exit code unreliable) and retries a failed call once.
  ⟦and read the PR back: it must be `MERGED` (`gh pr merge`'s exit code is not reliable when a worktree holds the branch). A failed call is retried once.⟧
- R375 · §3.7 · L1242-1243 — The call's description is the stated merge text.
  ⟦Its `description` is `Merge #<N> into <INTENT_BASE> (auto-merge gate passed)`.⟧
- R376 · §3.7 · L1243-1245 — merged goes to step 5; hold writes the row and stops; hold call writes its row and stops.
  ⟦One line comes back: `merged <merge sha7>` → step 5. `hold <n> <reason>` → write the row as step 1 says and stop. `hold call — <the gh error>` → write `merge hold call — <the gh error> · at <head sha7>` and stop.⟧
- R377 · §3.7 · L1245-1246 — A hold call with failed read-back may have merged: never call merge again before the PR reads open.
  ⟦A `hold call` whose read-back failed may have merged: never call `merge` again before `gh pr view <N> --json state` shows the PR still open.⟧
- R378 · §3.7 · L1247-1249 — Step 5: add adw:auto-merged by the label call and write the merge row as step 2 or 3 said; report line merged.
  ⟦**After `merged`**: `S="<plugin>/scripts/adw-state.py"; python3 "$S" label --pr <N> --label adw:auto-merged`, in one Bash call (§3.5), and write `merge merged <merge sha7> · base unmoved`, `· base trial ok at <base sha7>` or `· registry overlap ok at <base sha7>`, as step 2 or 3 said. The run-report line is `merged` (adw-core §7).⟧
- R379 · §3.7 · L1251-1253 — A denied merge call on an independent or final PR is a hold: write the denied row, add no blocked label, report the held call command for the owner.
  ⟦**A denied merge call** on an independent or final PR is a hold, not a block: write `merge hold call — denied · at <head sha7>`, add no `adw:blocked` label, and the run-report line names the command for the owner to run: `held call: run ! gh pr merge <N> <flag> --match-head-commit <full sha>`.⟧
- R380 · §3.7 · L1253-1255 — Never re-shape a denied merge call or type gh pr merge in its place; sub-PR denial text is unchanged.
  ⟦The denied call is the script's. Never re-shape a denied merge call, and never type `gh pr merge` in its place (above). Sub-PR denial text is unchanged (above).⟧
- R381 · §3.7 · L1257-1259 — When the owner says merge for an independent or final PR with a verified row, the head stays the verified head.
  ⟦When the owner says "merge" for an independent or final PR that has a `verified` row (a `merge: hold` PR, or one the gate held), the head stays the verified head.⟧
- R382 · §3.7 · L1259-1261 — Never merge or rebase the base into the head branch to update it.
  ⟦**Never merge or rebase the base into the head branch to bring it up to date:** that commit moves the head off its `verified` row and voids `ready` (`/adw:pr-ready` §6).⟧
- R383 · §3.7 · L1261-1262 — Test the merge result without moving the head; "the gate" is the merge gate and every call starts with its first line.
  ⟦Test the merge result instead, without moving the head. "The gate" below is the merge gate above, and every Bash call starts with the first line of the gate's step 1:⟧
- R384 · §3.7 · L1264-1264 — (a) Run step 2's trial with the verified sha; base unmoved goes to (e).
  ⟦**(a)** Run the trial of the gate's step 2, with the `verified` row's sha. `base unmoved` → (e).⟧
- R385 · §3.7 · L1265-1266 — (b) A tree: step 3's gates there then discard; green goes to (e), red to (f).
  ⟦**(b)** `tree <path> base <sha>` (the base's new commits touch no file that the PR touches) → the gates of the gate's step 3 in that tree, then `discard`. All green → (e). A red → (f).⟧
- R386 · §3.7 · L1267-1272 — (c) hold 6 overlap: only those files need new review; make the merge result at the trial path with the block, discarding a clean leftover first.
  ⟦**(c)** `hold 6 overlap: <files>` → only these files need a new review. The trial made no tree, so make the merge result at the trial's path, in one Bash call, with the `verified` sha and the PR number written out (a clean tree left there by an earlier trial: `discard` it first):⟧
- R387 · §3.7 · L1273-1276 — A dirty leftover or failed fetch prints no tree: go to (f) with that reason; never run gates or review in a tree not printed as tree.
  ⟦makes `worktree add` fail: the block prints `no tree`, and so does a failed `fetch`. `no tree` → (f), with the reason `no merge-result tree: <the git error>`. Never run the gates or the review in a tree that the block did not print as `tree`.⟧
- R388 · §3.7 · L1276-1277 — conflict goes to (d); tree runs step 3's gates there.
  ⟦`conflict` → (d). `tree <path> base <sha>` → run the gates of the gate's step 3 in that tree.⟧
- R389 · §3.7 · L1277-1280 — Then re-review only the listed files with one adw-reader agent at §15's lane tier or sonnet, given tree, fork point, base sha, files, brief floor and the question.
  ⟦Then re-review only the listed files: dispatch one `adw-reader` agent (adw-core §8), `model:` the `Lane tier` of `repo-profile §15`, else `sonnet` (adw-core §8's Find row), with the tree path, the fork point (`git merge-base <verified sha> <base sha>`), the base sha, the file list, `review-core.md` §11's brief floor, and this question:⟧
- R390 · §3.7 · L1280-1283 — The reviewer's question is the quoted text.
  ⟦"Read each listed file whole in the tree, then `git diff <fork> <base sha> -- <file>` and `git diff <fork> <verified sha> -- <file>`. Does the merged file still do what each side changed it to do? Return one line per defect: `Blocking or Warning | file:line | consequence | the input that shows it`."⟧
- R391 · §3.7 · L1283-1287 — All Blocking lines go to one opus refuter with review-core §9's prompt block naming the tree and the claim format; then discard.
  ⟦Send all the `Blocking` lines to one refuter, `model: opus` (adw-core §8's Clear a `Blocking` row), with `review-core.md` §9's quoted prompt block (read that section alone, as the entry file says), its first sentence naming the tree in place of the review worktree, and the claim as `POSITIVE | <file:line> | <consequence>`. Then `discard`.⟧
- R392 · §3.7 · L1287-1288 — All green and no Blocking left goes to (e), otherwise (f).
  ⟦All gates green and no `Blocking` left after the refuter → (e). Otherwise → (f).⟧
- R393 · §3.7 · L1288-1291 — With §24 run the overlap test first: registry files leave the review list (the Check gate proves them) and with none left no review agent runs.
  ⟦Where the profile has `repo-profile §24`, run the overlap test (the registry sync, above) first: a file it prints as `registry` leaves the review's file list, since the gates, with §24's Check gate added, prove it. When no file is left, no review agent is dispatched.⟧
- R394 · §3.7 · L1292-1295 — (c2) Any other trial line means no merge: print the not merged line; the same holds at later gate calls in (b) and (e).
  ⟦**(c2)** Any other trial line (`hold 0 gate error: …`, `hold 6 lock held by <s>`, `hold 2`, `hold 3`, or no line) → no merge. Print `not merged #<N> — <the line>; default: say merge again when the cause is gone, or /adw:pr-ready <N>`. The same holds for those lines at any later call of the gate's steps in (b) and (e).⟧
- R395 · §3.7 · L1296-1298 — (d) A conflict means no merge, since a resolution commit voids ready: print the conflict line.
  ⟦**(d)** `hold 6 conflict: <files>`, or `conflict` from (c) → no merge. A conflict needs a resolution commit on the head branch, and that commit voids `ready`. Print `not merged #<N> — conflict in <files>; default: resolve it on <head branch>, then /adw:pr-ready <N>`.⟧
- R396 · §3.7 · L1298-1301 — When every conflicted file is a registry path the default names the mechanical fix.
  ⟦When every file in the conflict is a registry path (`repo-profile §24`), the default names the mechanical fix: `default: merge <INTENT_BASE> into <head branch> and run repo-profile §24's Regenerate, then /adw:pr-ready <N>`.⟧
- R397 · §3.7 · L1302-1304 — (e) The merge is step 4's call with --owner in place of the check's inputs and the verified sha, alone.
  ⟦**(e)** The merge: the gate's step 4 call with `--owner` in place of the check's inputs, and the `verified` row's sha, alone in its own Bash call: `python3 "$C" merge --owner --repo⟧
  ⟦python3 "$C" merge --owner --repo "$(gh repo view --json nameWithOwner --jq .nameWithOwner)" --pr <N> --head <full sha> --base <INTENT_BASE> --profile "$R/.claude/adw/profile"⟧
- R398 · §3.7 · L1305-1306 — Into the production branch add --flag with the word code-review 7a's convention check reads.
  ⟦Where `<INTENT_BASE>` is the production branch, add `--flag <word>`, the word that `/adw:code-review` 7a's merge-convention check reads from the base's history.⟧
- R399 · §3.7 · L1307-1308 — It runs no check or label test, merges into any base, still refuses a moved base or head.
  ⟦It runs no check and no label test (the owner's word is the consent), it merges into any base, the production branch included, and it still refuses a moved base and a moved head.⟧
- R400 · §3.7 · L1308-1311 — merged writes the merge row as step 5 without its label, with owner-merged and the matching ending.
  ⟦`merged <sha7>` → write the `merge` row as the gate's step 5 does, without its label, and with `owner-merged` in place of `merged`; after (c) it ends `· overlap re-reviewed at <base sha7>`, or `· registry overlap ok at <base sha7>` when no file was left to review.⟧
- R401 · §3.7 · L1311-1312 — Any other line prints not merged with the say-merge-again default.
  ⟦Any other line → print `not merged #<N> — <the line>; default: say merge again when the cause is gone, or /adw:pr-ready <N>`.⟧
- R402 · §3.7 · L1313-1314 — (f) No merge: print the line with the red gate or Blocking and its default.
  ⟦**(f)** No merge. Print `not merged #<N> — <the red gate, or the Blocking with its file:line>; default: fix it on <head branch>, then /adw:pr-ready <N>`.⟧
- R403 · §3.7 · L1316-1317 — No overlap means no new review.
  ⟦No overlap means no new review.⟧
- R404 · §3.7 · L1317-1318 — A discard that exits 1 leaves the tree for cleanup.
  ⟦A `discard` that exits 1 leaves the tree for `/adw:cleanup`, as in the gate's step 3.⟧

## §3.8 — App smoke

- no-rule · L1320-1320 — heading
- R405 · §3.8 · L1322-1323 — Where §21 exists an independent or final PR runs §3.8 after its §3.7 state is decided and before the merge gate.
  ⟦Where `repo-profile §21` exists, an independent PR or a final PR runs §3.8 after its §3.7 state is decided and before §3.7's merge gate.⟧
- R406 · §3.8 · L1323-1325 — Read adw-build-smoke.md in full before §3.8 starts unless read and not compacted since; with no §21 skip and read nothing.
  ⟦Its text is in `adw-build-smoke.md`: read that file in full before §3.8 starts on the first such PR, unless this session read it already and has not been compacted since. With no §21, skip §3.8 and read nothing.⟧
- R407 · §3.8 · L1327-1328 — A chain with all units at a §3.7 state goes to Phase 4, a run with no chain left to close goes to Phase 5; read adw-build-close.md in full then.
  ⟦**Next.** A chain whose units have all reached a §3.7 state goes to Phase 4; a run with no chain left to close goes to Phase 5. Both are in `adw-build-close.md`: read it in full then.⟧
