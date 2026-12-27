---
description: "Part of /adw:build: Phase 4 and 5, chain close and run report. Read when adw-build.md says; not invoked directly."
---

# /adw:build — Phase 4 and 5: chain close, run report

> Part of the `/adw:build` contract; `adw-build.md` is its entry and its section map says when to read
> this file. Bare `§N` and `Phase N` here mean that contract's sections, whichever file holds them.

## Phase 4 — chain close

**Phase 4 runs the Phase 3 loop on the final PR, so `adw-build-loop.md` must be in context.** Read it
first, in full, unless this session read it already and has not been compacted since, and `adw-build-smoke.md` too
before §3.8 runs on the final PR (where `repo-profile §21` exists), and `adw-build-hunt.md` before §3.9
does.

All units merged → sync the integration branch with `origin/<INTENT_BASE>` in a dedicated
close worktree. The LOCAL ref MUST be refreshed from origin first — sub-PR merges
advanced origin only, and rebasing the stale local ref would force-erase every merged
sub-PR:

**Do not re-check the contract here.** Until the extraction this was the one point in a run far
enough from Phase 0 for the contract to have moved under it, and a re-compare lived here. The
contract now comes from the plugin, which does not change under a run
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
the rule below for an answer commit that changes code, once per cycle (§3.8 step 5). Then §3.9's bug
hunt, when the final PR is `ready` and owes one; one that a carried block keeps `blocked` is hunted
when an owner reply takes it out of `blocked`.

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
commit needs the 3.4 verify alone (its driver runs `/adw:pr-ready` §4 and §5) at the new head with the next `PASS` id, and no review cycle (`/adw:pr-ready` §6: any commit voids `ready`). §3.8 runs again once per owner reply whose answer commits change code, after the last of them is verified, and that reply starts its smoke fix count again at cycle 1; a docs-only reply keeps the smoke result, whose `walk <k> at <sha7>` names the head it walked. If a re-pass ends `blocked`, the final PR stays `blocked` with that
reason on its body and the owner decides; the carried lines stay. Then
`gh pr edit <n> --remove-label adw:blocked` on that sub-PR; the final PR leaves `blocked` when
the list is empty, its own loop, at the current head, is `ready`, and §3.8 left no `valid` row
unfixed and §3.9 left no bound block (`hunt: <v> valid defects`). The escalation rate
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

So gate the consent request on the mechanism, not on intent — **print `/adw:pr-ready` §5's
count for the final PR on the run-report line; `0` → `blocked`, never `ready`,** with
`default: run /adw:code-review <N> <tier> apply on the composition, then re-run /adw:build <slug>`
(a `repo-profile §25` repo names `<own> <N> post apply`, §3.6).
The final PR is reviewed through §3.6's driver, so its return carries §5's open-findings lines:
any `open:`, `fetch failed` or `NOT RUN` → `blocked` the same way, with `/adw:pr-ready`'s own default
(§3.6's exception).

**§5's count, not a fresh one.** §5 filters on `(.createdAt // .submittedAt) > "$CODE_TS"`;
an unfiltered `gh pr view --json comments,reviews | length` is a *different, weaker* number
that any comment of any age satisfies — including one this run posted itself. One number,
one owner. The rationalization this closes is specific and sounds correct: *"§3.6 already
ran `/adw:pr-ready`, which ran §5 and returned ≥1."* It did — **for a unit PR**. The final PR is
a different PR and has its own count.

`repo-profile §9` states what `gh pr view --json reviews` is worth in this repo — where
`/adw:code-review` posts an issue comment rather than a GitHub review object, that field reads `0` on
every pipeline PR and keying on it scores every PR unreviewed.

**A red repo status check is a note, not a gate — but it is never silent.** `gh pr checks <N>` may
be red for reasons that are not the code; `repo-profile §9` names any such standing condition and
how to confirm it (`gh pr checks` returns only the rollup and cannot tell you — `gh run view <id>
--json jobs` can). Then name it on the run report: the standing-condition wording **only when the
run actually shows that shape**, else `note  CI red — verify before merge`. #853 merged over a
`FAILURE` rollup with nothing recorded either way, and "red because of the standing condition" and
"red because broken" are indistinguishable at a glance — which is the problem.

## Phase 5 — run report

**The spend check, before anything else:** `python3 "<plugin>/scripts/adw-spend.py" check --slug <slug> --units <n> --started <k> --end`
(adw-core §7.3). Its line is the report's `cost` line; on `limit`, §7.3's question is the report's `Next:`.

**Then remove what this run left on disk, and nothing else.** A unit worktree holds 1 to 3 GB
of build output, and an IDE build can leave a cache directory outside the worktree (Xcode does,
one per worktree). No step of the run removed either, so they stayed until the owner ran `/adw:cleanup`.
One Bash call with `timeout` 600000 (it deletes several GB), with the slug, one `--pr` per PR this run opened (the final PR included), and one
`--provisioned` per path on the `Provisioned files` line of `repo-profile §18` (no line, or
`none`: no flag):

```bash
R="$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")"   # the main checkout, wherever the shell is
python3 "<plugin>/scripts/adw-run-clean.py" --repo "$R" --slug <slug> --pr <N> --pr <M> --provisioned <path>
```

The script's scope is the names this run gives what it creates, and the run's own state folder
`<git-common-dir>/adw-runs/<slug>/` (adw-core §1), which it deletes and names in a `removed run
state` line: `adw-<slug>-uNN` (Phase 2),
`adw-close-<slug>` (Phase 4), `pr-ready-<slug>-uNN-v<k>` and `pr-ready-<slug>-close-v<k>`
(§3.4's `REF`, `/adw:pr-ready` §4.3) and `pr-<N>` for each `--pr` (review-core §1.1), plus the build
cache each of them that is gone left outside itself (the script knows Xcode's DerivedData). It keeps a
worktree, and prints `kept <name> <why>`, when a process works in it, when its HEAD is on no
remote ref and is no PR's head, when it is a unit or close worktree whose branch has no PR, or
when it holds any change but a provisioned file. A verify worktree is reset first, as
`/adw:pr-ready` §4.3 does. It never uses `--force` and never deletes a branch. Put its last line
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

**Then the design pack (§3.2a; read `adw-build-visual.md` first if it is not in context)**, when `repo-profile §23` Sign-off is `end of run` and a PR of this
intent that the pack covers (one this run built, or one Phase 0 step 7 found open) has a `visual`
row that reads `sign-off pending`: build it as §3.2a says,
and link it from those PRs' bodies. The run report then asks the sign-off (adw-core §7). It is built
after the cleanup on purpose: its images are in the pack directory, which the cleanup does not
touch, and the report is the owner's longest wait.

**Card first (adw-core §10).** When the headers carry `card:`, run §10's connection read again (do not
rely on Phase 0's result: the context may have been compacted since). When the tracker is on, move the
card to `repo-profile §22` `done` when every PR of the run is `merged` and the spending limit left no unit unbuilt, else to `review` if at least one
PR is `ready` or (some PR `merged` and another `blocked`), and post or skip the comment as adw-core
§10's skip rule says. Blocked-only or failed with nothing merged, or all merged with units left unbuilt by the limit: comment, no move. Then print the report. A `note card` line goes on the
report only for an off tracker or a failed call.

Print the **run report exactly** (adw-core §7): one line per PR, merged → ready → blocked → failed →
unbuilt; `Next:` asks §7.3's spending question when Phase 5's check printed `limit`, else the design sign-off when the pack was built (§3.2a), else names the merge order, or, when every PR merged, `Next: when you test, gh pr list
--state merged --label adw:auto-merged`. The report is the whole message — nothing else is printed, except that second cleanup's `note` lines.
