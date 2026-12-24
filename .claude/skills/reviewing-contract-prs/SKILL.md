---
name: reviewing-contract-prs
description: Use when reviewing, critiquing, refuting or approving a pull request to the adw repository (commands/*.md, skills/, hooks/, docs/), or before merging any change to the ADW prose contract. Use this, not /adw:code-review or code-review:code-review, for adw PRs; for a PR in a consuming repo use /adw:code-review.
argument-hint: "<PR number or URL> [apply] [post] [full|small]"
---

# Reviewing contract PRs

## Overview

A PR here is a production change in every consuming repo at once, and no linter reads it. The
reader is a cheap model that follows the text **literally**. So the question is never "is this
well argued?" It is: **what does an agent do when it executes this text word for word, and what
does every other file still say?**

One reviewer reading the diff tends to find one instance of a defect and stop. Nothing makes it
sweep the class, check the other open PRs, resolve anchors, run the tests, or attack its own findings.
This skill makes each of those a separate, required step. With `apply` it also fixes what it found and
reviews again (step 5).

## Procedure

Run this at the top level of a session, never inside a dispatched agent. There an `Agent` call runs
in the background and each completion arrives as a notification: dispatch, end your turn, and act
only when every dispatched agent has reported. Never poll.

**1. Setup.** From inside the adw repo. `<skill dir>` is the base directory shown when this skill
loads. `<N>` is the PR number in the skill's argument: strip a leading `#`, or take it from a URL. The
word `apply` anywhere in the argument turns on step 5, and `post` turns on the comment (step 4). `full` or `small` sets the size (see "Size the review").

```bash
git fetch -q origin '+refs/pull/*/head:refs/remotes/pr/*'
git fetch -q origin
gh pr view <N> --json title,body,baseRefName,commits,files
gh pr list --state open --limit 100 --json number,headRefName,headRefOid \
  --jq '.[] | "\(.number) \(.headRefOid) \(.headRefName)"' |
  while read -r n oid branch; do
    echo "#$n $branch"
    test "$(git rev-parse --verify -q pr/$n)" = "$oid" || echo "STALE: pr/$n is not the PR head"
  done
PRDIR="$(mktemp -d)" && git archive pr/<N> | tar -x -C "$PRDIR" && echo "pr dir: $PRDIR"
python3 <skill dir>/check-anchors.py origin/<base> pr/<N>
python3 scripts/check-version-bump.py origin/<base> pr/<N>
```

Then start the test suite on the PR head (two to three minutes) with the Bash tool's
`run_in_background: true`, so the lanes run beside it. It also runs the anchor checker's own tests,
through `scripts/test_check_anchors_skill.py`:

```bash
cd "<pr dir>" && python3 -m unittest discover -s scripts -p 'test_*.py' > "<pr dir>.tests.log" 2>&1; echo "tests exit $?"
```

Dispatch step 2 without waiting for it; its completion arrives as a notification like a lane's. Read
the log's `Ran <n> tests` line and its last line:

- No `Ran` line: the suite did not run (a failed `cd`, no `python3`). That is no finding. Coverage says
  `tests did not run`, and the verdict can be no better than `incomplete`.
- Exit 0: Coverage says `tests <n> OK`, plus `, <k> skipped` when the last line says `skipped=<k>`.
- Any other exit: a `Blocking` finding that names each `FAIL:` and `ERROR:` line of the log. Coverage
  says `tests <n> run, <f> failed`. A failed test is a gate result like a `NEW` anchor line: it skips the
  refuter.

On any `STALE` line, run the first two lines and the loop once more. If it persists, stop: no lane
may read a head that is not the PR head. `<pr dir>` below is the printed `$PRDIR`. `<M>` is each
other `#` number the loop printed. `check-anchors.py` exits 2 when it could not run (unreadable ref,
no contract files, no merge-base): the anchor check `failed`. That is not a pass.

Every `NEW` line from `check-anchors.py` is a `Blocking` finding: a contract that cites an anchor
the reader cannot find stops the run. It is a deterministic gate result, so it skips the refuter
(`commands/review-core.md` §9: audit findings are never claims). The exception is an anchor in
`OPTIONAL` in `check-anchors.py`: the contract documents a fallback for it, so a `NEW` line for it
is a `Warning` when the citing line itself carries that fallback, and `Blocking` when it does not.
`check-version-bump.py` exits 1 when the PR changes a file the plugin ships and does not raise
`version` in `.claude-plugin/plugin.json`, or when `marketplace.json` carries a second version: a
`Blocking` finding, because nobody receives the change (a run degrades silently, and the gate
skips the refuter like a `NEW` anchor line). Exit 2 means it could not run: Coverage says `failed`.
`OLD` lines were already broken at the merge-base. `OPT` lines are old citations of an `OPTIONAL`
anchor. Neither is a finding. Print both under Coverage.

**Size the review.** Choose it once, for the PR, after step 1's commands, and print it in the report header.
**Small** means both: (1) every changed file is `README.md`, a file under `commands/` or `docs/`, a file under
`.claude/skills/` other than `check-anchors.py`, a `test_*.py`, or `.claude-plugin/plugin.json`; (2) at most 40
changed lines, insertions plus deletions, from `git diff --numstat origin/<base>...pr/<N> -- . ':!docs/00-design.md'
':!.claude-plugin/plugin.json'` (add up columns 1 and 2). Anything else is **full**: a hook, an agent, a gate or
other script, a workflow, the anchor checker. The user's word `full` or `small` in the argument wins, except that
`small` for a PR that fails (1) or (2) is refused: print `small refused: <which test>` and run the full review.
A small review runs ONE lane (step 2S) and a refuter only for a `Blocking`; a full review runs steps 2 and 3
whole. A delta review keeps its own header word `delta` and is the same for both sizes. Steps 1 and 4 are the same.

**Cost rule.** A full review (three lanes, refuter) runs once per PR: 4 to 6 agents. Every later
review of the same PR is a **delta review**, and it needs a base. The base is the `reviewed <sha>`
in the header of the newest report on the PR (`gh pr view <N> --comments`), the report file an
`apply` cycle wrote (step 5), or a sha the user names. A report in which a lane or the refuter `failed`
is no base: take the newest one without. With none, run the review at the size above. Inside an `apply`
run the re-review is always a delta. Otherwise run the sized review again only when the user says so, or
when the fix commits are more than half of the PR (`git diff --shortstat <sha>..pr/<N>` against
`git diff --shortstat origin/<base>...pr/<N>`, insertions plus deletions).

A delta review runs step 1 whole (the anchor check, the tests and the open-PR loop still run), then ONE lane
and no others: `general-purpose`, `model: sonnet`, brief from step 2, lane label `delta`. Its
question is: "(1) For each Blocking in the last report, is it fixed at the PR head? One line each:
`fixed` or `open`, with `file:line`. (2) For each rule the new commits (`git diff <sha>..pr/<N>`)
add or change, search the repo at the PR head for stale or missing sites, and walk each changed
step as written. (3) For every other open PR `<M>`: `git merge-tree --write-tree pr/<N> pr/<M>`,
report a conflict. (4) If the PR touches `commands/` or `scripts/`, does its body now carry
`predicts` lines in README's grammar ("Changing the contract"), one per fix it bundles, including
each fix the new commits add, or `predicts  none — <reason>`? A missing or malformed line is a
Warning. Before your `VERDICT:` line write `PRS CHECKED: <the #M whose merge-tree ran>`."
Read only the changed files whole, and grep the rest. Step 3 hands over that lane's `POSITIVE`
claims and every `open` line as a `POSITIVE`, and skips `NEGATIVE` ones. A delta review with no
claim and no `open` line skips step 3.

**2S. Small review: one lane. Only when the review is small; a full review skips this step.** Dispatch ONE agent (`general-purpose`, `model: sonnet`, label `S`) with the
brief in step 2 and the three questions of its table pasted in one after another (A, then B, then C), at most 40
tool calls (60 on a retry; this replaces the brief's own cap). It returns one claim list and one `VERDICT:`, plus C's `PRS CHECKED:` and `UNVERIFIED:` lines. Step 3
then refutes only its `Blocking` claims, with the same refuter, and nothing else. A lane that fails is retried
once, as below. Skip step 2.

**2. Three lanes, in parallel, in ONE message. Only when the review is full.** (`general-purpose`, `model: sonnet`; a retry keeps
the pin). **Never put your own suspicions in a brief.** A lane told what to find returns it, and
that proves nothing. Each brief is this text, with the lane's question from the table pasted in:

> Read-only review of pull request #<N> in the adw repo at <repo root> (a repo of prose prompt
> contracts that coding agents execute literally). Base ref: `origin/<base>`. The PR head is
> extracted, whole, at `<pr dir>`: read whole files there, not hunks. The checked-out tree is not
> the PR head. Other open PR heads are refs `pr/<M>` (fetched). Also available: `git diff
> origin/<base>...pr/<N>`, `gh pr view`. Do not edit, push or comment. Never dispatch an agent,
> start a wait loop, or load the `reviewing-contract-prs` skill. Use at most 30 tool calls (50 on
> a retry), then return what you have. Every turn re-reads your whole context, so do not read a
> file you do not need.
>
> Your question (<lane letter and name>): <the lane's question>
>
> Return as your final message: (1) any table your question asks for; (2) claims, one per line:
> `SEVERITY | file:line | consequence, one sentence | reachable scenario`, where SEVERITY is
> `Blocking` (a run breaks, loops, degrades silently, or a gate lies) or `Warning`; (3) any closing
> lines your question asks for; (4) last, one line: `VERDICT: holds` or `VERDICT: does not hold`.

| Lane | Question |
|---|---|
| **A — ripple** | List every rule this diff adds, removes or changes. For each one, search the **whole repo at the PR head** (`commands/`, `skills/`, `hooks/`, `agents/`, `README.md`, `docs/00-design.md`, `docs/repo-profile-EXAMPLE.md`, `.claude/skills/`) for every site that states, quotes, depends on or should now carry it. Use `grep -rn <pattern> <pr dir>/<paths>`. Quoted `>` prompt blocks count as sites: an agent copies them verbatim, so a requirement missing from one is missing at runtime. Return a table: site `file:line` · consistent / stale / missing. Also report contradictions inside one file. |
| **B — literal execution** | You are a `sonnet` driver. Walk every changed procedure step by step, as written, by reading it. To test whether a command works, run it read-only, or in a scratch repo under `$TMPDIR`. Where do you stall, spin, wait forever, time out, read a field no template ever writes, branch on a fact you cannot know in a fresh session, or silently skip work while the report still claims it ran? Name any dispatch with no pinned `model:`. For each hit give `file:line` and the concrete run that breaks. |
| **C — claims and context** | (1) Match the PR body to the diff, per commit (`git log --stat origin/<base>..pr/<N>`): work in the diff the body never names, and body claims the diff does not make. (2) Mark every number and every "X does not work" or "X is ignored" claim as re-derived (show how) or unverified. (3) List repo-specific values a run would consume, added to `commands/`: repo names, paths, branch names, stack nouns. They belong in `repo-profile`. A PR number or repo name cited as the evidence for a rule is provenance, not a value (`README.md`, "The split"): leave it out. (4) For every other open PR `<M>`: `git merge-tree --write-tree pr/<N> pr/<M>` (two branches only; exit 1 is a conflict, report it), then read both diffs. Does one reintroduce what the other removes, or depend on text the other changes? (5) Is `docs/00-design.md` now wrong? (6) If the diff touches `commands/` or `scripts/`, does the body carry `predicts` lines in README's grammar ("Changing the contract"), one per fix it bundles, or `predicts  none — <reason>`? A missing or malformed line is a Warning. Before your `VERDICT:` line, write two lines: `PRS CHECKED: <the #M whose merge-tree ran>` and `UNVERIFIED: <the body claims you marked unverified, or none>`. |

A lane that errors, returns no `VERDICT:` line (for lane C, lane S and a delta lane, also no `PRS CHECKED:` line), or
returns `does not hold` with no claim line is dispatched once more, with its brief unchanged and one
line added at the end that names what was wrong: `Your last return <had no VERDICT: line | had no
PRS CHECKED: line | said VERDICT: does not hold with no claim line | ended in an error: <the
error>>. End your report as the brief says.` If it fails again, Coverage says `failed` for it.

**3. Refute.** A small review hands over only its `Blocking` claims, as `POSITIVE`, and no `NEGATIVE` ones; its
`Warning`s are printed under Warning marked `(unrefuted)`. With no `Blocking` it skips this step: Coverage says
`refuter skipped (small, no Blocking)`; a `Blocking` from a gate (an anchor line, a failed test, a missing
version bump) is not a lane claim and does not start the refuter. In a small review, a `stale` or `missing` row
of the lane's table is printed as a `Warning (unrefuted)`. From here the rules are the full review's. After all lanes and the test run have reported, number every claim: `P1`, `P2`, … for defects and
`N1`, … for assurances. Merge duplicates across lanes first. **Never hand over the lane's
reasoning.** Hand over as `POSITIVE | P<n> | file:line | consequence`: every lane claim, `Warning`s
included, and every `stale` or `missing` row of lane A's table. Hand over as `NEGATIVE | N<n> |
file:line | assurance`: each lane `VERDICT: holds`, every "no X remains" or "every X is pinned"
statement a lane made, and lane A's `consistent` rows, one claim per rule with its sites listed.

Dispatch one agent per 40 claims, all in one message: `model: opus` (the top tier in `adw-core
§8`), read-only, at most 40 tool calls. Use the quoted prompt block in `commands/review-core.md` §9, not its dispatch
rules, with three changes. The claim is about what an agent executing the text does, not about
product code. The sentence "Your cwd is the review worktree at the PR head" becomes: "Read-only:
do not edit, push or comment. The PR head is extracted at `<pr dir>`: read whole files there."
And add: "Output one line per claim id, `<id> | verdict | chain`, then one line per new defect you
find: `NEW | Blocking or Warning | file:line | consequence | run`."

A claim id with no verdict line means that refuter `failed`: dispatch it once more with the
missing ids. If it fails again, Coverage says `failed`.

Verdicts are `CONFIRMED`, `OVERSTATED` or `REFUTED`. A `REFUTED` must name the line that breaks
the chain. What each does:

| | `CONFIRMED` | `OVERSTATED` | `REFUTED` |
|---|---|---|---|
| **POSITIVE** (a defect is asserted) | the finding stays | it stays at the refuter's consequence: a `Blocking` that is not a run that breaks, loops, degrades silently or lies becomes a `Warning` | it moves to Refuted |
| **NEGATIVE** (safety is asserted) | nothing to report | a `Warning` | a new finding: `Blocking` if it names a run that breaks, loops, degrades silently or a gate that lies, else `Warning` |

A `NEW` line is a finding at the severity it names. This differs from `commands/review-core.md`
§9, which takes severity from a repo profile and pins it to an apply step: this repo has neither,
so the table above is the whole rule.

**4. Report.** Print this, and nothing else:

```
PR #<N> — <merge | fix first | do not merge | incomplete>   (<one clause: why>) · reviewed <short sha of pr/<N>> · <full | small | delta>

Blocking
- file:line — defect — the run that breaks — fix
Warning
- file:line — defect — fix
Refuted (<n>)
- file:line — claim — the line that breaks it
Coverage
- anchors: <n> NEW, <n> OLD, <n> OPT (output lines of check-anchors.py), or `failed` · lanes: A <ran|failed> B <ran|failed> C <ran|failed> (a small review prints `S <ran|failed>` and `A, B, C merged into S`; a delta prints `delta <ran|failed>`, and B, C `skipped (delta)`) · version bump <ok|missing|failed> · tests <<n> OK[, <k> skipped] | <n> run, <f> failed | did not run> · refuter <ran|failed|skipped (small, no Blocking)> · open PRs checked: <lane C's, lane S's or the delta lane's PRS CHECKED line, or `none: failed`>
- OLD and OPT lines: <the lines from check-anchors.py, verbatim, or none>
- unverified claims in the PR body: <lane C's (or lane S's) UNVERIFIED line, or `none: C failed`; `not checked (delta)` on a delta>
```

`merge` means no `Blocking` survived and nothing `failed`. `fix first` means at least one
`Blocking` survived and an edit to this PR fixes it. `do not merge` means a `Blocking` survived
that no edit to this PR fixes: it needs another PR to land first, or the approach is wrong.
`incomplete` means the anchor check, a lane or the refuter `failed`, or the tests did not run, and no `Blocking` survived:
re-run before merging. A `failed` component never allows `merge`; `skipped (delta)` and `skipped (small, no Blocking)` are not `failed`. On a delta, an `open` earlier Blocking is a surviving `Blocking`. A PR with zero surviving
findings still prints Coverage. **Do not post to the PR, push or edit the branch** unless the user
asks or the argument says `apply` (step 5) or `post`. When they ask to post, post this report as one `gh pr comment`.

**`post`** (`/adw:build` and `/adw:pr-ready` pass it, `repo-profile §25`): a run that reached step 4 adds
exactly one PR comment, as the last thing it does. A run that stopped earlier posts nothing. With `apply` it is about the last review, after the last
push. Its body is the line `### Code review`, the report, then the line `🔧 To fix` and under it one line
per finding still open: `- **[Blocking]** file:line — defect` or `- **[Warning]** file:line — defect`,
or `none`. Write it to a file and run `gh pr comment <N> --body-file <file>`.

**5. Apply** (only with `apply`). `<root>` is the repo root; `<wt>` is `<root>/.claude/worktrees/review-apply-<N>`.
A cycle fixes the report and reviews again:

1. Stop and print the report when no `Blocking` or `Warning` survived, or the verdict is `incomplete`.
   A `merge` verdict with Warnings left goes on. Never merge: the owner merges every PR to this repo.
2. `mkdir -p <root>/.git/adw-review`, write the report to `<root>/.git/adw-review/pr-<N>-<short sha>.md`
   (inside `.git`, so no checkout sees it) and print its path.
3. If `gh pr view <N> --json isCrossRepository` says `true`, stop: `apply` never pushes to a fork. If
   `<wt>` already exists, an earlier run left it: stop and print its path, for the owner to inspect. Else
   `git -C <root> worktree add --detach <wt> pr/<N>` (never the PR author's worktree) and fix every
   surviving `Blocking` and `Warning` in the files they name, inside `<wt>`. Leave `Refuted` alone. A
   finding no edit to this PR fixes (`do not merge`), or one that needs the owner's choice, stays: name it
   when you stop.
4. Commit the fixes in `<wt>` (`git -C <wt> commit -am "fix(review): …"`, plus `git -C <wt> add` for a new file). Nothing
   is pushed yet. Then run the gates against that commit: step 1's test command with `<wt>` as its
   directory and `<root>/.git/adw-review/pr-<N>-apply.tests.log` as its log, again with
   `run_in_background: true`; `python3 <wt>/.claude/skills/reviewing-contract-prs/check-anchors.py
   origin/<base> HEAD` and `python3 <wt>/scripts/check-version-bump.py origin/<base> HEAD`, both run with
   `<wt>` as the directory, so `HEAD` is the fix commit. A failing test that the PR's diff does not touch
   may be older than the PR: `BASEDIR="$(mktemp -d)" && git -C <root> archive origin/<base> | tar -x -C
   "$BASEDIR" && cd "$BASEDIR" && python3 -m unittest discover -s scripts -p '<that test file>'`. If it
   fails there too, it is not this PR's: stop, push nothing, and name it. Any other failing gate gets at
   most two more fix attempts, each committed in `<wt>` with the same `fix(review):` prefix and checked again; if it still fails, stop, push
   nothing, and name it.
5. With `post`, first run `git -C <wt> diff --name-only pr/<N> HEAD`. When it names a path of
   `repo-profile §8` (in this repo, the list under `## §8` in `.claude/adw/profile/shared.md`), push nothing and stop: the findings stay
   open. Else `git -C <wt> push origin HEAD:<branch>`, where `<branch>` is what step 1's open-PR loop printed for
   `#<N>`. Never force-push. A PR body claim the fix changes is edited with `gh pr edit <N> --body-file`.
6. Run a delta review (step 1 whole, the delta lane, step 3, step 4) with the head reviewed before the
   fixes as its base. Add one line to the end of the delta lane's brief: `The last report is <the file
   from 5.2>.` A `STALE` line right after the push is GitHub's ref catching up: run the fetch and the loop
   up to three times before you stop.
7. `git -C <root> worktree remove <wt>`. That is one cycle; the next one makes its worktree afresh at the
   new head.

Cycles have no fixed number: they go on while they make progress. After a cycle, stop when a stop named above
applies, when a `Blocking` it fixed is still open, when it left as many `Blocking`s as the report before it or
more, or when neither that report nor the new one has a `Blocking` (Warnings get one fix pass of their own). Stop
too when a cycle has nothing it can fix (what is left needs the owner's choice, or no edit to this PR fixes it).
A stop after 5.3 made `<wt>` ends with `git -C <root> worktree remove <wt>`;
if it refuses because of uncommitted edits, keep `<wt>` and print its path. **Except** a stop with a commit
in `<wt>` that was never pushed (a gate still fails, a `repo-profile §8` path under `post`, or `git push` is
rejected because the author pushed meanwhile): keep `<wt>`, and print its path and `git -C <wt> rev-parse HEAD`. That commit exists nowhere
else. A stop before 5.3 made `<wt>` removes nothing.

## Common mistakes

| Mistake | What to do |
|---|---|
| Report one site of a defect | Lane A sweeps the class. One stale site of a rule means every site that states or quotes the rule must be checked. |
| Call a cited anchor "unverifiable" | Run `check-anchors.py`. It resolves the citation forms listed in its docstring; a form it does not read is not checked. |
| Review the PR alone | Open PRs land in either order. Lane C, or a delta's question (3), checks every pair. |
| Trust the PR body's numbers | Unverified numbers go under Coverage, by name. |
| Print lane findings unrefuted | In a full review every lane finding goes through step 3 (a small review refutes only its `Blocking` ones). A reviewer re-reading its own claim agrees with itself. |
| Put a hypothesis in a lane brief | The lane returns it and it reads as confirmation. Keep briefs to the question. |
