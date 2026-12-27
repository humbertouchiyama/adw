# adw

An agentic development workflow. Intent goes in, reviewed pull requests come out, and a human
approves exactly once — at the unit cut, before any code is written. When nothing on the cut needs
the human, the intent they started is that approval, and the run does not wait.

This repository holds **the contract**: the prompt files a coding agent reads to run the pipeline,
and the design document that explains why each rule is there. It holds no product code and belongs
to no product. Repositories that run ADW enable it as a Claude Code plugin; they do not copy it.

## What is here

| Path | What |
|---|---|
| `commands/adw-core.md` | The shared contract. Spec headers, naming, the depth ladder, packaging, the approval and handoff surfaces. Read at Phase 0 by both commands below. |
| `commands/adw-init.md` | Intent → triage → human-approved unit cut → per-unit specs. |
| `commands/adw-build.md` | Specs → worktrees → gates → independent verification → PRs → review loop. The entry file: its section map says when to read each part file. |
| `commands/adw-build-*.md` | The parts of `/adw:build`, read when their phase starts: `start` (Phase 0 to 2), `loop` (Phase 3), `visual` (§3.2a), `smoke` (§3.8), `hunt` (§3.9), `close` (Phase 4 and 5). |
| `commands/pr-ready.md` | Independently verify an open PR is actually mergeable. |
| `commands/review-core.md` | Shared machinery for the two review skills. |
| `commands/code-review.md` | Review a PR against the consuming repo's conventions. |
| `commands/cleanup.md` | Clear stale worktrees, branches and disposable state. |
| `commands/adw-dispatch.md` | Hand an intent to a new herdr pane beside the caller, with a brief, a ledger row and an optional one-line reply. |
| `scripts/adw-dispatch.py` | The mechanics of `adw-dispatch`: pane placement, the reply, the ledger, `check` (does this line answer the approval surface?), and `prompt`, the keystroke fallback, which types the owner's line into a child's pane and refuses one that could answer its approval surface. Run from `<plugin>/scripts/`. |
| `commands/adw-orchestrate.md` | Orchestrator mode: the dispatching session answers its children's approval surfaces under a stated policy, sends the owner the rest, releases a walk or screenshot hold with a cause, and closes finished panes, which it can resume. |
| `scripts/adw-orchestrate.py` | The mechanics of that mode: who owns which child, `on` (which needs the grant the owner's typed `/adw:orchestrate` writes, and holds the mode for that session only), `signal` (which records what the owner was shown, so `answer` takes an owner quote only for it), `answer` (which refuses what only the owner may say, writes the audit file under `~/.claude/adw-dispatch/answers/`, and marks the child `answered`), `wait` (a child held until a PR merges, which `watch` reports), `close` (also a child whose PRs are all merged), `resume` (the closed child's Claude session in a new pane), and the pane duties. A guard against a slip, not a sandbox. |
| `scripts/adw-items.py` | The owner's numbered items and the board that shows them (`~/.claude/adw-dispatch/items/`). Written by `adw-orchestrate.py` only. In the orchestrator's pane you answer one per line, `#7 yes`, `#7 no`, `#7 default` or `#7: <text>`; `all defaults` settles only the questions the decide pass marked `knowledge`. |
| `scripts/adw-state.py` | `/adw:build`'s per-PR state, by code: `boundary` evaluates §3's six progress conditions on a row log in `<git-common-dir>/adw-runs/<slug>/`, `evidence` writes one evidence-block row and checks the body it reads back, `label` adds a label and reads it back. Each prints one line the orchestrator acts on. |
| `scripts/adw-spend.py` | What a run costs against what its size normally costs: `estimate` prints the approval surface's `cost` line, `check` warns once at 2× and stops new units at 4× (the owner answers `go on` or leaves it), `base` writes the baseline from the weekly analysis. 4× is against the units started so far. Without that baseline, or in a repo the analysis does not read, it prints `off` and nothing else changes. Its files stay in `~/.claude/adw-dispatch/`. |
| `scripts/adw-cleanup.py` | `/adw:cleanup`'s worktree and branch buckets (its Phase 2 table) and their removal. It prints the plan and saves it, and `--execute` deletes only what that saved plan showed, after classifying again. §18's disposable state stays in `/adw:cleanup`'s prose: its commands are repo-specific. |
| `scripts/adw-run-clean.py` | Removes what one `/adw:build` run left on disk (its worktrees, and the Xcode DerivedData they left) and nothing else. Run from `<plugin>/scripts/` at `adw-build` Phase 5. |
| `scripts/adw-merge-gate.py` | The auto-merge gate: `check` reads every merge condition fresh from GitHub and the profile and prints `pass` or `hold <n> <reason>`; `owes` says whether a PR owes a bug hunt, the answer `check` also enforces; `trial` merges a moved base into the head in a throwaway worktree; `discard` removes it; `merge` is the only way a run merges: it runs `check` again (or, with `--sub` and `--owner`, the sub-PR's and the owner's checks; `--owner` refuses a session that was ever an orchestrator unless the owner typed `merge <PR>` there for that one PR, which `hooks/adw-orchestrate-mode.py` records), and then merges. Only `--owner` merges into the production branch. Run from `<plugin>/scripts/` at `adw-build` §3.7 and `code-review` 7a. |
| `scripts/adw-e2e-pane.py` | `start`: opens a herdr pane and starts one e2e sweep's agent in it, the only route a walk launches by. `close`: closes the herdr pane of one finished e2e sweep, found by its exact agent name `e2e-<slug>`. A pane it cannot close never changes a result. Run from `<plugin>/scripts/` at `adw-build` §3.8 and §3.9. |
| `scripts/adw-walk-progress.py` | Says whether an app walk still writes files: the stall check of a walk or a hunt. Run from `<plugin>/scripts/` at `adw-build` §3.8 and §3.9. |
| `scripts/adw-gate.py` | `skip`: adw-init Phase 2's skip test. It reads the decide pass's reply, the approval surface and the profile, and prints `skip` or `wait <n> <reason>`, so the run does not judge the four conditions of the one human gate itself. Run from `<plugin>/scripts/`. |
| `scripts/adw-visual-pack.py` | Builds the design sign-off pack: one HTML page with before, after and goal images for every visual row of a run. Run from `<plugin>/scripts/` at `adw-build` Phase 5. |
| `scripts/adw-screens.py` | Pushes a walk's screen images to the app repo's `refs/adw-screens` and posts one PR comment with them. Run from `<plugin>/scripts/` at `adw-build` §3.8. |
| `scripts/adw-analyze.py` | The run analysis: reads PR bodies, session transcripts and `predicts` lines, judges each line against its baseline, and writes a dated report to the owner's private reports repo. Code in `scripts/adw_analyze/`. |
| `scripts/adw-analyze-weekly.sh` | Runs the analysis every Monday under launchd: critical pass, leak scan, commit, push, a Slack message, the baseline for `adw-spend.py`, and an issue in the reports repo. |
| `.claude/skills/adw-analyze/` | Runs the weekly analysis by hand. Used in this repo only; it is not a plugin skill. |
| `docs/00-design.md` | The design, and a frozen archive of every contract change up to the extraction. |
| `docs/repo-profile-EXAMPLE.md` | A filled-in `repo-profile.md` from a real repository, to copy and edit. |
| `.claude-plugin/` | `plugin.json` (the plugin's name and its one `version`) and `marketplace.json` (this repo as a marketplace with one plugin, `adw`). See "Installing it as a plugin". |
| `hooks/` | The plugin's hooks, registered by `hooks/hooks.json`: `adw-guard.py` (only in a repo with an ADW profile) denies `git stash`, a typed `gh pr merge`, typing into a herdr pane, and a subagent's EnterWorktree, and for an `adw-reader` agent also commits, pushes and `gh` writes; `adw-continue.py` and `adw-compact.py` keep a run going across a stop and a compaction (`adw-compact.py` also reminds an orchestrator or an orchestrated child of its role, in any repo); `adw-version.py` warns at session start when the plugin is behind this repo; `adw-orchestrate-mode.py` records the owner's typed `/adw:orchestrate`, which `adw-orchestrate.py on` needs, and a typed `merge <PR>`, which an orchestrator's `--owner` merge needs, and turns orchestrator mode off when the session ends. |
| `agents/adw-reader.md` | The read-only role the contract dispatches its lanes, refuters and read-only relays as. In the plugin it is `adw:adw-reader`. |
| `skills/` | The seven entry skills: `/adw:init`, `/adw:build`, `/adw:dispatch`, `/adw:orchestrate`, `/adw:cleanup`, `/adw:pr-ready`, `/adw:code-review`. Each prints the plugin identity and tells the session which `commands/` file to read in full. |
| `scripts/adw_profile.py` | The profile loader: `read_profile` joins a profile folder (or the single legacy file) for the scripts that parse it by section; `path`, `list` and `split` for a session and for the one-time cut. |
| `scripts/adw-contract.py` | Prints the plugin root, its version and the commit it came from: the run's `CONTRACT_SHA`. |
| `scripts/check-version-bump.py` | Fails a PR that changes a file the plugin ships without raising `version` in `plugin.json`. Run by `reviewing-contract-prs` and by CI. |
| `.claude/skills/reviewing-contract-prs/` | The skill that reviews a PR to this repo: an anchor checker, the version check and the test suite, three review lanes and one refuter on the first review (one lane for a small PR), then one delta lane, one report; `apply` fixes and reviews again; `post` puts the report on the PR. |
| `.github/workflows/checks.yml` | Runs the test suite, the anchor check and the version check on every PR. |

## The split

Nothing in `commands/` **reads** a repo-specific value. Every value that could differ between two
repositories — paths, branch names, gate commands, trap domains, review emphasis — lives in a
`repo-profile.md` **in the consuming repo**, cited from the contract as `repo-profile §N` against
frozen anchors §1–§18 (plus optional §19, §20, §21, §22, §23, §24 and §25). The test for whether a value belongs here is simple: could this sentence be
true in a repo with a different stack? If not, it names a value, and the value belongs in the
profile.

`commands/` does still carry **provenance**: rules are justified by citing the Plantoes-app PRs and
intents that produced them (`PR #751`, `team-active-seat-model`, and so on). Those are evidence for
why a rule exists, not values a run consumes, so they do not break portability — but they are noise
in another repo, and moving them into `docs/00-design.md` is an open cleanup.

## Installing it as a plugin

This repo is a Claude Code plugin marketplace (`.claude-plugin/marketplace.json`) with one plugin,
`adw`. The plugin carries the contract, the skills that start it, the agents and the hooks, so nobody
copies a contract file or registers a hook by hand. `commands/` is a plain folder of contract files the
skills point at: the manifest sets `"commands": []`, so it registers no slash commands.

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
- **`enabledPlugins` does not install the plugin.** Each person installs it once per machine, at user
  scope (see "Setting up a machine"). A project-scope install is recorded for one repo path: a second
  worktree of that repo loads it, a separate clone or another repo does not (checked 2026-12-02).
- **This repo is public**, so a machine needs no GitHub login to install or update it. A fork that is
  private needs a git credential helper, not a token variable: `gh auth login` and `gh auth setup-git`.
  With no helper the background update fails quietly and the old copy stays. (`GITHUB_TOKEN` alone does
  not authenticate it.)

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

The agent is `adw:adw-reader` (the contract's `adw-reader` means either name; the guard treats both
alike). `${CLAUDE_PLUGIN_ROOT}` expands inside skill text and hook commands, not inside a contract file
a skill reads, so the contract says `<plugin>` and the session takes the path from the identity line
the entry skill prints (`plugin-root <path>`); the SessionStart hook also puts it in every session's
context.

## Setting up a machine

Once per person and machine, from any shell. The second line adds the marketplace; without it the install
fails with `Plugin "adw" not found in marketplace "adw"`.

```bash
claude plugin marketplace add humbertouchiyama/adw
claude plugin install adw@adw --scope user
```

A user-scope install loads ADW's skills and hooks in every repo on the machine. The guard hook (all its denials)
does nothing in a repo with no ADW profile (`.claude/adw/profile/` or `.claude/repo-profile.md` in the session's
directory or a parent), so `git stash` and `gh pr merge` stay allowed there. The session-start version check still runs everywhere, and so does `adw-orchestrate-mode.py`: a prompt that is only `/adw:orchestrate`, or a line of your message that is `merge <PR>` (or a list: `merge 71, 72 and 73`), writes a grant file under `~/.claude/adw-dispatch/` (for a merge line, after one `git` and one `gh` read per PR). Update by hand with
`claude plugin update adw@adw`.

## Installing it in a repo

Commit the two `.claude/settings.json` entries shown above, add the profile (below) and nothing else: no
stubs, no hooks, no agent file, no cache. Each person who works in the repo does "Setting up a machine" once.

The hooks enforce with code the Never rules that prompts broke (the guard only in a repo with an ADW profile): `git stash` (the stash is shared by
every worktree), a `gh pr merge` the model types (every run merge goes through `adw-merge-gate.py
merge`, which checks first), typing into a herdr pane (the hook denies the typing; a line for a child goes through
the SendMessage tool after `adw-dispatch.py check`, which only the contract orders: no hook gates SendMessage. The
fallback is `adw-dispatch.py prompt`), and EnterWorktree from a subagent. `adw-continue.py` blocks a stop, once,
when the last message prints `Next: nothing — building` or `gate skipped —` and calls no tool: the
run says it goes on, so it must. `adw-compact.py` runs after a compaction inside a run (an
`adw-runs/<slug>/` folder or an `adw-*` worktree) and names the contract files to read again; in any
repo, it also prints the orchestrator or child note when this session is one. They
bind the main session and every subagent. The owner's own `! <command>` lines never reach them. A
plugin installed at user scope covers a `/adw:dispatch` run from any folder.

Then write the profile. Start from `docs/repo-profile-EXAMPLE.md`: `python3 <plugin>/scripts/adw_profile.py split --from
docs/repo-profile-EXAMPLE.md --to .` cuts it into the layout below, and you replace every value. The section numbers
are anchors and must not be renumbered. A contract file that cites a section your profile does not answer will stop
the run, which is the intended failure. The optional §19, §20, §21, §22, §23, §24 and §25 are the exception: a profile may
omit them, and `code-review.md` (§19), `adw-core.md` §2 (§20), `adw-build-smoke.md` §3.8 and `adw-build-hunt.md` §3.9 (§21), `adw-core.md` §10
(§22), `adw-build-visual.md` §3.2a (§23), `adw-core.md` §4.1 (§24) and `pr-ready.md` §2 (§25) say what the absence does. This repo's own
profile is in `.claude/adw/profile/`: its review is `reviewing-contract-prs`, and nothing auto-merges.

### The e2e level: a walk or a bug hunt

In a repo whose profile has a §21, ADW walks the cases it wrote for each PR. A **hunt** adds one full sweep of the app,
once per PR, and fixes what the PR broke before it can merge.

- ADW picks the level from the work, and the approval surface prints it on an `e2e` line.
- Force it with `/adw:init --e2e <intent>` or `/adw:dispatch --e2e <intent>`.
- At the approval surface, `e2e hunt` and `e2e walk` change it. An orchestrator sends them only with your
  words quoted, as it does `merge auto`: tell it "hunt" or "walk" and it passes them on. Typing them in the
  run's pane still works.
- To turn the hunt on in a repo, add a `Hunt` row, a `Hunt max minutes` row and, if you want, a `Hunt paths`
  row to its §21 (`docs/repo-profile-EXAMPLE.md` describes each). Without a `Hunt` row no hunt runs; a walk still closes its pane when its runner prints an `e2e-<slug>` agent name.

### When a walk is stopped

By default a walk ends at §21's `Max minutes`. To let a working walk go on and stop a stuck one early, add
`Stall minutes` and `Progress` rows to §21, and raise `Max minutes`. With a `Cases so far` row, a stopped walk still
reports the cases that passed, failed and were not reached (`docs/repo-profile-EXAMPLE.md` describes each row).

### The profile layout

The profile is a folder, `.claude/adw/profile/`, plus two rules files. Every file keeps its `## §N` headings, so each
`repo-profile §N` citation names the same section it always did, whichever file holds it.

| File | Sections |
|---|---|
| `.claude/adw/profile/shared.md` | the header, §1 identity, §2 paths, §3 branches, §4 provisioning, §8 blast radius, §10 environment faults, §12 one test, §18 disposable state |
| `.claude/adw/profile/build.md` | §5 gates, §6 layer map, §7 gate files, §9 CI coverage, §11 trap domains, §20 to §24 |
| `.claude/adw/profile/review.md` | §13 review layers, §14 risk scoring, §15 review emphasis, §19 review angles, §25 own review |
| `.claude/rules/adw-rules-project.md`, `adw-rules-conventions.md` | §16 project rule tables, §17 convention doc routing |

§16 and §17 are the repo's own rules, not ADW's, so Claude Code loads them in every session of the repo, ADW or not.
They carry no `paths:` frontmatter, because a path-scoped rule loads only when a matching file is touched and a review
must always see them. A repo may narrow a rule to a directory by adding `paths:` itself, and the contract still reads
the file by name. A repo not yet split keeps the single `.claude/repo-profile.md`; every script and every command
accepts either (`scripts/adw_profile.py` joins the files before the section parse). To split a profile that exists:
`python3 <plugin>/scripts/adw_profile.py split --from .claude/repo-profile.md --to .`, then delete the old file.

## Migrating a repo from the stubs

A repo that ran the stubs and `fetch.sh` moves once:

1. Commit the two `.claude/settings.json` entries, and do "Setting up a machine" if you have not.
2. Delete `.claude/adw/fetch.sh`, `.claude/adw/cache/`, `.claude/adw/stubs.manifest`, the stubs in
   `.claude/commands/` (`adw-init.md`, `adw-build.md`, `adw-dispatch.md`, `adw-core.md`, `pr-ready.md`,
   `review-core.md`, `code-review.md`, `cleanup.md`, `adw.md`), `.claude/adw/hooks/`, the three copied
   `hooks` entries in `settings.json` (the plugin registers them), `.claude/agents/adw-reader.md`, and
   the `.gitignore` line for `.claude/adw/cache/`. A stub the repo had customised: diff it first, and
   move what it said into the profile.
3. The commands are now `/adw:init`, `/adw:build`, `/adw:dispatch`, `/adw:cleanup`, `/adw:pr-ready`
   and `/adw:code-review`. A global `~/.claude/settings.json` entry that guarded `/adw-dispatch` points
   at the plugin's `hooks/adw-guard.py` instead.
4. Split the profile when you are ready ("The profile layout"); until then the single file keeps working.

## How a run resolves the contract

An entry skill runs `scripts/adw-contract.py` when it loads, which prints the plugin root, the plugin
version and the commit the install came from, then tells the session to read the contract file in
full. A run pins that commit at Phase 0 and finishes on it: Claude Code updates a plugin between
sessions, not during one. `hooks/adw-version.py` is the freshness check: when the installed `version`
is behind this repo's default branch, or origin does not answer, its one warning line goes on the run
report. It cannot stop a run, and it is the only check, so the version rule below is what keeps it
honest.

## The weekly Slack message

After the push, the weekly job posts the report's `slack.txt` (top waste, any owner action, verdicts,
delete candidates, report link) to Slack; a failed run posts its date and step name. Set it up once:

1. In Slack, create an app with "Incoming Webhooks" on, add a webhook to your own direct messages,
   and copy its URL.
2. Put the URL, alone, in `~/.config/adw/slack-webhook` and run `chmod 600` on it.
   `ADW_SLACK_WEBHOOK_FILE` names another file; set it before `--install`, which writes it into the
   launchd agent.

3. The dead-man check in the private reports repo (`.github/workflows/stale-report.yml`) should reach
   Slack too, since it is what speaks when this machine does not. Store the same URL as an Actions
   secret with `gh secret set ADW_SLACK_WEBHOOK -R <owner>/<reports repo>`, then add this to the step
   that opens the stale-report issue:

   ```yaml
   env:
     SLACK_URL: ${{ secrets.ADW_SLACK_WEBHOOK }}
   run: |
     printf 'url = "%s"\n' "$SLACK_URL" | curl --fail --silent --max-time 20 --config - \
       -H 'Content-Type: application/json' --data-binary '{"text":"ADW: no weekly report in over 10 days"}'
   ```

   Keep that step's existing `env` and `run` lines; these are added to them.

With no webhook file the job logs one line and carries on.

## Changing the contract

One PR here. It is live in every consuming repo once its plugin updates — no staging step, no per-repo
sync. That is the benefit and the risk in one sentence, so review a contract PR as a production
change everywhere at once.

These files are prose contracts. No linter reads them; a script only resolves their `§N`
citations. What has actually caught defects is a fresh subagent, read-only, prompted to **refute**
the change rather than approve it. Passes like this have found blocking defects. Run one:
`/reviewing-contract-prs <PR number>` runs the whole procedure: an anchor check, the version check,
the test suite, three review lanes, and a refuter that attacks their findings. A small PR (docs, commands or
tests, 40 changed lines or fewer, no hook or script) runs one lane, and a refuter only for a Blocking. A later
review of the same PR runs one delta lane. With `apply` it also fixes what survived, pushes, and reviews again, for as long as each round makes progress;
it never merges. GitHub runs the tests and both checks on every PR (`.github/workflows/checks.yml`).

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
`scripts/adw_analyze/metrics.py`. Do not predict an id the table marks `(superseded, do not predict)`.
The metrics over intents that started in the window (`outcome.intents_finished_share.v1` and the `.v2`
intent medians) need a deadline 28 to 35 days after the merge, and are judged 14 days past it. The weekly report judges each line after its deadline (worked,
failed or no data, with any confounders listed beside it), and a failed fix is listed for deletion. The reports go to the
owner's private reports repo, never to this one.

## Provenance

ADW was built inside `AXCMED/Plantoes-app` and ran ~250 units there before it was extracted. Every
measurement in `docs/00-design.md` was taken on that repository: a full-stack TypeScript monorepo.
The reasoning is meant to be portable. The numbers are not — re-measure before inheriting a
threshold.
