# adw

An agentic development workflow. Intent goes in, reviewed pull requests come out, and a human
approves exactly once — at the unit cut, before any code is written. When nothing on the cut needs
the human, the intent they started is that approval, and the run does not wait.

This repository holds **the contract**: the prompt files a coding agent reads to run the pipeline,
and the design document that explains why each rule is there. It holds no product code and belongs
to no product. Repositories that run ADW fetch it; they do not copy it.

## What is here

| Path | What |
|---|---|
| `commands/adw-core.md` | The shared contract. Spec headers, naming, the depth ladder, packaging, the approval and handoff surfaces. Read at Phase 0 by both commands below. |
| `commands/adw-init.md` | Intent → triage → human-approved unit cut → per-unit specs. |
| `commands/adw-build.md` | Specs → worktrees → gates → independent verification → PRs → review loop. The entry file: its section map says when to read each part file. |
| `commands/adw-build-*.md` | The parts of `/adw-build`, read when their phase starts: `start` (Phase 0 to 2), `loop` (Phase 3), `visual` (§3.2a), `smoke` (§3.8), `close` (Phase 4 and 5). |
| `commands/pr-ready.md` | Independently verify an open PR is actually mergeable. |
| `commands/review-core.md` | Shared machinery for the two review skills. |
| `commands/code-review.md` | Review a PR against the consuming repo's conventions. |
| `commands/cleanup.md` | Clear stale worktrees, branches and disposable state. |
| `commands/adw-dispatch.md` | Hand an intent to a new herdr pane beside the caller, with a brief, a ledger row and an optional one-line reply. |
| `scripts/adw-dispatch.py` | The mechanics of `adw-dispatch`: pane placement, the reply, the ledger, and `prompt`, which types the owner's line into a child's pane and refuses one that could answer its approval surface. Run from the fetch cache. |
| `scripts/adw-state.py` | `/adw-build`'s per-PR state, by code: `boundary` evaluates §3's six progress conditions on a row log in `<git-common-dir>/adw-runs/<slug>/`, `evidence` writes one evidence-block row and checks the body it reads back, `label` adds a label and reads it back. Each prints one line the orchestrator acts on. |
| `scripts/adw-cleanup.py` | `/cleanup`'s worktree and branch buckets (its Phase 2 table) and their removal. It prints the plan and saves it, and `--execute` deletes only what that saved plan showed, after classifying again. §18's disposable state stays in `/cleanup`'s prose: its commands are repo-specific. |
| `scripts/adw-run-clean.py` | Removes what one `/adw-build` run left on disk (its worktrees, and the Xcode DerivedData they left) and nothing else. Run from the fetch cache at `adw-build` Phase 5. |
| `scripts/adw-merge-gate.py` | The auto-merge gate: `check` reads every merge condition fresh from GitHub and the profile and prints `pass` or `hold <n> <reason>`; `trial` merges a moved base into the head in a throwaway worktree; `discard` removes it; `merge` is the only way a run merges: it runs `check` again (or, with `--sub` and `--owner`, the sub-PR's and the owner's checks), refuses the production branch, and then merges. Run from the fetch cache at `adw-build` §3.7 and `code-review` 7a. |
| `scripts/adw-gate.py` | `skip`: adw-init Phase 2's skip test. It reads the decide pass's reply, the approval surface and the profile, and prints `skip` or `wait <n> <reason>`, so the run does not judge the four conditions of the one human gate itself. Run from the fetch cache. |
| `scripts/adw-visual-pack.py` | Builds the design sign-off pack: one HTML page with before, after and goal images for every visual row of a run. Run from the fetch cache at `adw-build` Phase 5. |
| `scripts/adw-screens.py` | Pushes a walk's screen images to the app repo's `refs/adw-screens` and posts one PR comment with them. Run from the fetch cache at `adw-build` §3.8. |
| `scripts/adw-analyze.py` | The run analysis: reads PR bodies, session transcripts and `predicts` lines, judges each line against its baseline, and writes a dated report to the owner's private reports repo. Code in `scripts/adw_analyze/`. |
| `scripts/adw-analyze-weekly.sh` | Runs the analysis every Monday under launchd: critical pass, leak scan, commit, push, and an issue in the reports repo. |
| `.claude/skills/adw-analyze/` | Runs the weekly analysis by hand. Used in this repo only; it has no loader stub. |
| `docs/00-design.md` | The design, and a frozen archive of every contract change up to the extraction. |
| `docs/repo-profile-EXAMPLE.md` | A filled-in `repo-profile.md` from a real repository, to copy and edit. |
| `.claude-plugin/` | `plugin.json` (the plugin's name and its one `version`) and `marketplace.json` (this repo as a marketplace with one plugin, `adw`). See "Installing it as a plugin". |
| `hooks/` | The plugin's hooks, registered by `hooks/hooks.json`: `adw-guard.py` denies `git stash`, a typed `gh pr merge`, typing into a herdr pane, and a subagent's EnterWorktree, and for an `adw-reader` agent also commits, pushes and `gh` writes; `adw-continue.py` and `adw-compact.py` keep a run going across a stop and a compaction; `adw-version.py` warns at session start when the plugin is behind this repo. |
| `agents/adw-reader.md` | The read-only role the contract dispatches its lanes, refuters and read-only relays as. In the plugin it is `adw:adw-reader`. |
| `install/` | The loader stubs and the fetch script, for a repo that has not moved to the plugin yet. They retire with the contract's move into the plugin. |
| `scripts/check-version-bump.py` | Fails a PR that changes a file the plugin ships without raising `version` in `plugin.json`. Run by `reviewing-contract-prs`. |
| `.claude/skills/reviewing-contract-prs/` | The skill that reviews a PR to this repo: an anchor checker, three review lanes and one refuter on the first review, then one delta lane, one report. |

## The split

Nothing in `commands/` **reads** a repo-specific value. Every value that could differ between two
repositories — paths, branch names, gate commands, trap domains, review emphasis — lives in a
`repo-profile.md` **in the consuming repo**, cited from the contract as `repo-profile §N` against
frozen anchors §1–§18 (plus optional §19, §20, §21, §22, §23 and §24). The test for whether a value belongs here is simple: could this sentence be
true in a repo with a different stack? If not, it names a value, and the value belongs in the
profile.

`commands/` does still carry **provenance**: rules are justified by citing the Plantoes-app PRs and
intents that produced them (`PR #751`, `team-active-seat-model`, and so on). Those are evidence for
why a rule exists, not values a run consumes, so they do not break portability — but they are noise
in another repo, and moving them into `docs/00-design.md` is an open cleanup.

## Installing it as a plugin

This repo is a Claude Code plugin marketplace (`.claude-plugin/marketplace.json`) with one plugin,
`adw`. The plugin carries the agents and the hooks, so nobody copies or registers a hook by hand.
(The contract itself still loads through the stubs below until it moves into the plugin.)

In the consuming repo's committed `.claude/settings.json`:

```json
{
  "extraKnownMarketplaces": {
    "adw": { "source": { "source": "github", "repo": "humbertouchiyama/adw" }, "autoUpdate": true }
  },
  "enabledPlugins": { "adw@adw": true }
}
```

Three facts from the Claude Code docs (`plugins/host-marketplace`, `plugins/loading`, `plugins/org`)
decide how this behaves:

- **Auto-update is off for a marketplace by default**, and `marketplace.json` cannot turn it on.
  `"autoUpdate": true` on the `extraKnownMarketplaces` entry does. It runs after the first message of
  an interactive session, with a random delay of up to ten minutes. Without it, update by hand:
  `/plugin marketplace update adw`, or `claude plugin update adw@adw` from a shell.
- **`enabledPlugins` does not install the plugin.** Each person runs
  `claude plugin install adw@adw --scope user` once per machine, so every clone and every `adw-*`
  worktree has it. (A `--scope project` install must be repeated in each clone, and a worktree is
  its own checkout.)
- **A private repo needs a git credential helper**, not a token variable: run `gh auth login` and
  `gh auth setup-git` once per machine. With no helper the background update fails quietly and the old
  copy stays. (`GITHUB_TOKEN` alone does not authenticate it.)

A new version is picked up by the `version` in `.claude-plugin/plugin.json` and nothing else. Push a
change without raising it and nobody receives it. So **every PR that changes what the plugin ships
(`commands/`, `contract/`, `skills/`, `agents/`, `hooks/`, `scripts/` except tests) raises `version`**,
and `scripts/check-version-bump.py <base> <head>` fails the PR that does not. `marketplace.json`
carries no `version` of its own.

`hooks/adw-version.py` runs at every session start (not at a compaction). In one call with a 3 second
timeout it compares the installed version with `plugin.json` on this repo's default branch and prints
one line to the user, and the run report carries it:

```
⚠ ADW plugin 1.0.0 is behind 1.1.0: run /plugin marketplace update
⚠ ADW plugin 1.0.0: could not check for updates (no answer from origin)
```

It prints nothing when the plugin is current, and it never blocks a session.

A repo uses the plugin **or** the copied hooks, never both: both would register the guard, the Stop
hook and the compaction hook twice. `fetch.sh` reads `"adw@adw"` in `.claude/settings.json`: when the
plugin is enabled it stops checking the copied hooks and the copied agent, and it reports a settings
file that still registers `.claude/adw/hooks/`. The copy install copies only `adw-guard.py`,
`adw-continue.py` and `adw-compact.py`; `adw-version.py` and `hooks/hooks.json` belong to the plugin.
A repo whose `fetch.sh` predates this change looks for hooks under `install/` and finds none: recopy
`fetch.sh` (the old script prints the command, because the file differs).

Two names differ from a repo that copies the files. The agent is `adw:adw-reader`, and the guard
treats both names alike (probed on Claude Code 2.1.334: a plugin agent reaches the hook as
`adw:adw-reader`). `${CLAUDE_PLUGIN_ROOT}` expands inside skill text, as it does in a hook command.

## Installing it in a repo

```bash
# from the root of the consuming repo
mkdir -p .claude/adw .claude/commands
curl -fsSL https://raw.githubusercontent.com/humbertouchiyama/adw/main/install/fetch.sh \
  -o .claude/adw/fetch.sh && chmod +x .claude/adw/fetch.sh
bash .claude/adw/fetch.sh
cp .claude/adw/cache/install/stubs/*.md .claude/commands/
mkdir -p .claude/adw/hooks && cp .claude/adw/cache/hooks/adw-guard.py .claude/adw/cache/hooks/adw-continue.py .claude/adw/cache/hooks/adw-compact.py .claude/adw/hooks/
mkdir -p .claude/agents && cp .claude/adw/cache/agents/*.md .claude/agents/
echo '.claude/adw/cache/' >> .gitignore
```

Then register the hook in the repo's `.claude/settings.json`. Add the entry to the `hooks` object
the file already has; do not replace the file:

```json
{
  "hooks": {
    "PreToolUse": [
      { "matcher": "Bash|EnterWorktree",
        "hooks": [{ "type": "command", "command": "python3 \"$CLAUDE_PROJECT_DIR/.claude/adw/hooks/adw-guard.py\"" }] }
    ],
    "Stop": [
      { "hooks": [{ "type": "command", "command": "python3 \"$CLAUDE_PROJECT_DIR/.claude/adw/hooks/adw-continue.py\"" }] }
    ],
    "SessionStart": [
      { "matcher": "compact",
        "hooks": [{ "type": "command", "command": "python3 \"$CLAUDE_PROJECT_DIR/.claude/adw/hooks/adw-compact.py\"" }] }
    ]
  }
}
```

The hook enforces with code the Never rules that prompts broke: `git stash` (the stash is shared by
every worktree), a `gh pr merge` the model types (every run merge goes through `adw-merge-gate.py
merge`, which checks first), typing into a herdr pane (a line for a child goes through
`adw-dispatch.py prompt`), and EnterWorktree from a subagent. `adw-continue.py` blocks a stop, once,
when the last message prints `Next: nothing — building` or `gate skipped —` and calls no tool: the
run says it goes on, so it must. `adw-compact.py` runs after a compaction inside a run (an
`adw-runs/<slug>/` folder or an `adw-*` worktree) and names the contract files to read again. It binds the main session and every
subagent. The owner's own `! <command>` lines never reach it. `/adw-dispatch` often runs from a
global command (`~/.claude/commands/`), in a session that has no repo settings: to cover those
sessions, register the same entry in `~/.claude/settings.json`, with the absolute path of a copy
of the hook.

**If `.claude/commands/` already holds real command files, diff before you overwrite.** The `cp`
above replaces them. A repo that had customised one of these — a `code-review.md` carrying its own
convention rules, say — loses that content silently. AXCMedApp's was 297 lines of Kotlin rules; they
had to be rehomed into its `audit.sh` and `repo-profile §16` before the stub could land.

Then write `.claude/repo-profile.md`. Start from `docs/repo-profile-EXAMPLE.md` and replace every
value; the section numbers are anchors and must not be renumbered. A contract file that cites a
section your profile does not answer will stop the run, which is the intended failure. The
optional §19, §20, §21, §22, §23 and §24 are the exception: a profile may omit them, and `code-review.md` (§19),
`adw-core.md` §2 (§20), `adw-build-smoke.md` §3.8 (§21), `adw-core.md` §10 (§22), `adw-build-visual.md` §3.2a (§23)
and `adw-core.md` §4.1 (§24) say what the absence does.

### The loader is a copy, and copies drift

`fetch.sh`, the stubs, the hooks and the agent definitions are the one part of ADW that is **not** fetched — they are tracked
files in your repo mirroring `install/` here. The hooks have to be: `settings.json` runs them before
any fetch, so a hook that lived in the gitignored cache would be missing on a fresh clone. So they drift exactly the way the contract used to. AXCMedApp
ran a revision-old loader for a day: its stubs did not know exit 2 existed, so an unverified cache
would have run as verified.

`fetch.sh` now compares itself and your stubs against the freshly-fetched `install/`, and your three
hooks and your agent against `hooks/` and `agents/` (and
checks that `.claude/settings.json` runs each hook) on every
successful fetch and prints one line when they differ. It never rewrites them — diff first, then
copy. This is a report, not a gate: it is the honest residual of keeping a bootstrap out-of-band.

## How a run resolves the contract

The stub in `.claude/commands/` is a short loader. It runs `fetch.sh`, which clones or updates
`.claude/adw/cache/` (gitignored), and then tells the agent to read the real file out of that
cache. **The fetch happens before the contract is read.** A run pins one commit sha at Phase 0 and
finishes on it; the cache is not re-fetched mid-run.

`fetch.sh` exits **0** when it fetched, **2** when the fetch failed and it fell back to an existing
cache of unknown age, and **1** when there is no usable contract at all. A fetch lock another run
still holds after 60 seconds is exit 2 with a cache and exit 1 without one, never a fetch without the
lock; a lock older than 10 minutes is a killed run's, and the next fetch removes it. The stub branches on all
three: exit 2 proceeds but must carry `⚠ contract from cache, not verified against origin` onto
every surface the run prints; exit 1 stops. `ADW_REPO` and `ADW_REF` are honoured on every run, not
only the first clone.

The previous design copied these files into each repo and compared them against `origin` at
Phase 0. That check ran *after* the text had loaded, could not correct itself, and shipped inside
the file that might be stale. Two runs executed a superseded contract with it in place. Fetching
first moves the question to a point where the answer still changes what happens.

## Changing the contract

One PR here. It is live in every consuming repo on their next run — no staging step, no per-repo
sync. That is the benefit and the risk in one sentence, so review a contract PR as a production
change everywhere at once.

These files are prose contracts. No linter reads them; a script only resolves their `§N`
citations. What has actually caught defects is a fresh subagent, read-only, prompted to **refute**
the change rather than approve it. Passes like this have found blocking defects. Run one:
`/reviewing-contract-prs <PR number>` runs the whole procedure: an anchor check, three review
lanes, and a refuter that attacks their findings. A later review of the same PR runs one delta lane.

Every PR that changes what the plugin ships raises `version` in `.claude-plugin/plugin.json` (see
"Installing it as a plugin"); `python3 scripts/check-version-bump.py origin/main HEAD` says whether
it did.

Every PR that changes `commands/` or `scripts/` says, in its body, what it should move and by when:

```
predicts  <metric-id> <down|up> <N%|N|to-zero> by <YYYY-MM-DD> for <path>[ §<section>] [repo <name>]
predicts  none — <reason>
```

One line per fix the PR bundles. The amount is a change against the baseline before the merge, the
deadline is at most 49 days after it, and the metric is a full id with its version suffix, as the
report's Metrics table prints it (`friction.denials_per_1k_calls.v1`): a rate, ratio or median from
`scripts/adw_analyze/metrics.py`. The weekly report judges each line after its deadline (worked,
failed, confounded or no data), and a failed fix is listed for deletion. The reports go to the
owner's private reports repo, never to this one.

## Provenance

ADW was built inside `AXCMED/Plantoes-app` and ran ~250 units there before it was extracted. Every
measurement in `docs/00-design.md` was taken on that repository: a full-stack TypeScript monorepo.
The reasoning is meant to be portable. The numbers are not — re-measure before inheriting a
threshold.
