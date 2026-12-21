# ADW e2e levels Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** ADW runs one full e2e-sweep (a "hunt") on the PRs that call for it, fixes what the PR broke before it can auto-merge, and leaves no sweep pane open or unnamed.

**Architecture:** One function in `adw-merge-gate.py` decides whether a PR owes a hunt. The build asks it through a new `owes` subcommand and the merge gate enforces it as condition 11, so the two cannot disagree. The hunt's procedure is a new part file of `/adw:build`, read only when a PR owes a hunt. Each app turns the feature on by adding a `Hunt` row to its `repo-profile §21`.

**Tech Stack:** Python 3.12 stdlib + `unittest`; prose contracts in `commands/*.md`; bash in the two app repos; herdr CLI.

**Spec:** `docs/specs/2026-12-16-adw-e2e-levels-design.md`

## Global Constraints

- Level values are exactly `walk` and `hunt`. Header key is `e2e:`. Flag is `--e2e`. Gate verbs are `e2e hunt` and `e2e walk`.
- §21 rows are named exactly `Hunt`, `Hunt paths`, `Hunt max minutes`.
- A repo with no `Hunt` row behaves as today: nothing proposed, raised or held. Sole exception: a spec that says `e2e: hunt`.
- A PR is hunted once. Later code gets cases and a walk.
- A hunt that did not run is never a pass.
- Condition 11 is not releasable by the orchestrator. `RELEASABLE` stays `(7, 8, 9)`.
- Hunts run on a scratch database only, with the AI stub.
- Pane labels are `e2e walk #<PR>` and `e2e hunt #<PR>`; with no PR, the slug replaces `#<PR>`. A closer closes only a pane whose agent name is exactly `e2e-<slug>` of its own run.
- Every adw PR that ships: version bump, a `predicts` line in the body, `/reviewing-contract-prs`.
- Three PRs, in order: adw (Tasks 1-6), AXCMedApp (Tasks 7-8), Plantoes-app (Tasks 9-10). Task 11 is the live proof.

## Review Focus

- A PR opened before this ships, resumed after it: no `e2e:` header, no `## Bug hunt`, no `Hunt` row. It must merge as it does today. (Task 2, `test_no_hunt_row_no_header_passes`)
- A hunt fix moves the code out of `Hunt paths`, so the final diff no longer matches. An open finding must still hold. (Task 2, `test_present_section_is_judged_even_when_not_owed`)
- The sweep finishes with zero defects because a lane crashed. That is `hunt not run`, not `hunt clean`. (Task 2, `test_not_run_holds`; Task 5 writes the line)
- The owner already closed the sweep pane, or herdr is not installed. The build must go on. (Task 3, `test_no_herdr`, `test_no_such_agent`)
- A slug that resolves to someone else's agent. No other pane may close. (Task 3, `test_refuses_a_non_e2e_name`, `test_closes_only_the_exact_name`)

## Before Task 1

PR #70 (`adw/shorten-build-loop-u1`) rewrites `commands/adw-build-loop.md` and takes version 2.7.1. Tasks 1-3 can start now. Start Task 4 only after #70 is merged or closed, and rebase `e2e-levels` on `origin/main` first.

Line numbers below are not given on purpose: #70 moves them. Every edit names its section.

---

# PR 1: adw

Work in `.claude/worktrees/e2e-levels` on branch `e2e-levels` (the design and this plan are already there).

### Task 1: Who owes a hunt

**Files:**
- Modify: `scripts/adw-merge-gate.py` (`Profile.__init__`, new `hunt_owed`, new `owes` subcommand, module docstring)
- Test: `scripts/test_adw_merge_gate.py`

**Interfaces:**
- Produces: `Profile.hunt: bool` (§21 has a non-empty `Hunt` row), `Profile.hunt_paths: list[re.Pattern]` (globs in backticks on the `Hunt paths` row)
- Produces: `hunt_owed(specs: dict[str, str | None], profiles: list[Profile], names: list[str]) -> str | None`. Returns the reason when a hunt is owed, `None` when not. Raises `Hold(11, …)` on a header it cannot read.
- Produces: CLI `owes --repo <o/r> --pr <N> --profile <path> --spec-path <p> [...]`. Prints one line, `hunt <reason>` or `walk`, exit 0. A gate error prints `error: <message>`, exit 2.

- [ ] **Step 1: Write the failing tests**

`profile()` and `spec()` gain keyword arguments with defaults that leave every existing test unchanged.

```python
def profile(auto="on", ui="`src/**`", hunt=False):
    ...  # as today, then when hunt is True append:
    # "## §21 — App smoke", "", "| | |", "|---|---|",
    # "| **Hunt** | invoke the sweep with `--hunt` |",
    # "| **Hunt paths** | `src/auth/**` `api/migrations/**` |"

def spec(merge="auto", base="develop", e2e=None):
    ...  # as today; when e2e is not None, a header line "e2e: %s" % e2e


class TestOwes(Gate):
    def owes(self, hunt=True, e2e=None, diff=DIFF):
        self.local = profile(hunt=hunt)
        self.fx["contents"][".claude/repo-profile.md?ref=develop"] = profile(hunt=hunt)
        self.fx["contents"][SPEC + "?ref=" + HEAD] = spec(e2e=e2e)
        self.fx["diff"] = diff
        with open(self.env["FAKE_GH_FIXTURE"], "w") as f:
            json.dump(self.fx, f)
        with open(self.local_profile, "w") as f:
            f.write(self.local)
        p = subprocess.run([sys.executable, SCRIPT, "owes", "--repo", "o/r", "--pr", "7",
                            "--profile", self.local_profile, "--spec-path", SPEC],
                           env=self.env, capture_output=True, text=True)
        return p.returncode, p.stdout.strip()

    def test_header_hunt(self):
        self.assertEqual(self.owes(e2e="hunt"), (0, "hunt the spec says e2e: hunt"))

    def test_header_hunt_without_a_hunt_row(self):
        self.assertEqual(self.owes(hunt=False, e2e="hunt"), (0, "hunt the spec says e2e: hunt"))

    def test_header_walk_beats_hunt_paths(self):
        self.assertEqual(self.owes(e2e="walk", diff=diff_file("src/auth/login.ts")), (0, "walk"))

    def test_missing_header_matching_diff(self):
        self.assertEqual(self.owes(diff=diff_file("src/auth/login.ts")),
                         (0, "hunt src/auth/login.ts matches Hunt paths"))

    def test_missing_header_other_diff(self):
        self.assertEqual(self.owes(), (0, "walk"))

    def test_missing_header_no_hunt_row(self):
        self.assertEqual(self.owes(hunt=False, diff=diff_file("src/auth/login.ts")), (0, "walk"))

    def test_template_value_is_not_read_as_a_level(self):
        rc, out = self.owes(e2e="walk | hunt")
        self.assertEqual(rc, 1)
        self.assertTrue(out.startswith("hold 11 "), out)
```

- [ ] **Step 2: Run them and see them fail**

Run: `cd scripts && python3 -m unittest -v test_adw_merge_gate.TestOwes`
Expected: FAIL, `invalid choice: 'owes'`

- [ ] **Step 3: Implement**

Precedence, over the headers of all `--spec-path` specs: values disagree (including present on some, missing on others) → `Hold(11)`; `hunt` → owed; `walk` → not owed; missing → owed when any profile has `hunt` and any changed path matches any profile's `hunt_paths`, first matching path in sorted order named in the reason. `owes` reads the PR, both profiles and the diff with the helpers `check` already uses.

- [ ] **Step 4: Run the whole file**

Run: `cd scripts && python3 -m unittest -v test_adw_merge_gate`
Expected: OK, every earlier test included

- [ ] **Step 5: Commit** `merge gate: decide whether a PR owes an e2e hunt`

### Task 2: Merge gate condition 11

**Files:**
- Modify: `scripts/adw-merge-gate.py` (new `hunt`, `check`, module docstring's condition list)
- Test: `scripts/test_adw_merge_gate.py`

**Interfaces:**
- Consumes: `hunt_owed`, `Profile.hunt`
- Produces: `hunt(pr, owed: str | None, local: Profile) -> None`, raising `Hold(11, …)`; called last in `check`, outside `releasable`
- Produces: the PR-body format Task 5 writes:

```
## Bug hunt
CLEAN · hunt at 0123456 · audit 0 · lanes L1,L3,L4 · 48m
| D1 | worth-fixing | double submit saves two shifts | code | fix |
fixed: D1 as AC-5 in abc1234
old: D2 — the export button is off-screen at 390px
refuted: D3 — the evidence does not show it
polish: D4 — overstated
evidence: <SUMMARY.md path>, on the machine that ran the build
```

A hunt with no result is the single line `hunt not run — <reason>`. A fix not yet re-proven ends `, unconfirmed`. An open row is `valid: D<n> — …` or `unchecked: D<n>`.

- [ ] **Step 1: Write the failing tests**

```python
HUNT = """## Bug hunt
CLEAN · hunt at 0123456 · audit 0 · lanes L1,L3 · 48m
evidence: /tmp/sweep/SUMMARY.md, on the machine that ran the build
"""


class TestHunt(Gate):
    def setUp(self):
        super().setUp()
        self.local = profile(hunt=True)
        self.fx["contents"][".claude/repo-profile.md?ref=develop"] = profile(hunt=True)
        self.fx["contents"][SPEC + "?ref=" + HEAD] = spec(e2e="hunt")

    def with_hunt(self, text):
        self.set_body(extra=text + "\n")

    def test_owed_and_clean_passes(self):
        self.with_hunt(HUNT)
        self.assertPass()

    def test_owed_and_no_section_holds(self):
        self.assertHold(11)

    def test_not_run_holds(self):
        self.with_hunt("## Bug hunt\nhunt not run — L3 failed\n")
        self.assertIn("did not run", self.assertHold(11))

    def test_audit_failure_holds(self):
        self.with_hunt(HUNT.replace("audit 0", "audit 1"))
        self.assertHold(11)

    def test_valid_row_holds(self):
        self.with_hunt(HUNT + "valid: D1 — saves twice\n")
        self.assertHold(11)

    def test_unconfirmed_fix_holds(self):
        self.with_hunt(HUNT + "fixed: D1 as AC-5 in abc1234, unconfirmed\n")
        self.assertHold(11)

    def test_defect_row_with_no_check_line_holds(self):
        self.with_hunt(HUNT + "| D1 | polish | chip clips | code | decide |\n")
        self.assertIn("D1", self.assertHold(11))

    def test_every_clearing_verb_passes(self):
        for line in ("fixed: D1 as AC-5 in abc1234", "old: D1 — was on develop",
                     "refuted: D1 — no evidence", "polish: D1 — overstated"):
            with self.subTest(line=line):
                self.with_hunt(HUNT + "| D1 | blocking | x | code | fix |\n" + line + "\n")
                self.assertPass()

    def test_hunt_at_an_older_head_passes(self):
        self.with_hunt(HUNT.replace("hunt at 0123456", "hunt at fffffff"))
        self.assertPass()

    def test_header_hunt_in_a_repo_that_cannot_hunt_holds(self):
        self.local = profile()
        self.fx["contents"][".claude/repo-profile.md?ref=develop"] = profile()
        self.assertIn("cannot hunt", self.assertHold(11))

    def test_no_hunt_row_no_header_passes(self):
        self.local = profile()
        self.fx["contents"][".claude/repo-profile.md?ref=develop"] = profile()
        self.fx["contents"][SPEC + "?ref=" + HEAD] = spec()
        self.assertPass()

    def test_present_section_is_judged_even_when_not_owed(self):
        self.fx["contents"][SPEC + "?ref=" + HEAD] = spec()
        self.with_hunt(HUNT + "valid: D1 — saves twice\n")
        self.assertHold(11)

    def test_orchestrator_cannot_release_11(self):
        with open(self.env["FAKE_GH_FIXTURE"], "w") as f:
            json.dump(self.fx, f)
        p = subprocess.run([sys.executable, SCRIPT, "merge", "--orchestrator", "--release", "11", "--cause", "x",
                            "--repo", "o/r", "--pr", "7", "--head", HEAD], env=self.env, capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertIn("--release takes only 7, 8, 9", p.stdout)
```

- [ ] **Step 2: Run them and see them fail**

Run: `cd scripts && python3 -m unittest -v test_adw_merge_gate.TestHunt`
Expected: the hold tests FAIL with `pass`

- [ ] **Step 3: Implement `hunt(pr, owed, local)`**

Order: no section and not owed → return; owed and `not local.hunt` → `this repo cannot hunt yet`; no section → `the PR owes a bug hunt and has no ## Bug hunt`; then not-run, hunt line, audit, `valid`/`unchecked`, `unconfirmed`, and a clearing line for every `| D<n> |` row. Severity never matters here (unlike condition 7: an `old` blocking row passes). The hunt's sha is never compared with the head.

- [ ] **Step 4: Run the whole suite**

Run: `python3 -m unittest discover -s scripts -p 'test_*.py'`
Expected: OK

- [ ] **Step 5: Commit** `merge gate: condition 11 holds a PR that owes a bug hunt`

### Task 3: Closing a sweep pane

**Files:**
- Create: `scripts/adw-e2e-pane.py`
- Test: `scripts/test_adw_e2e_pane.py`

**Interfaces:**
- Produces: CLI `close --agent e2e-<slug>`. Reads `herdr agent list` (JSON, `result.agents[]` with `name` and `pane_id`), runs `herdr pane close <pane_id>` for the one agent whose `name` equals `--agent`. Prints `closed <pane_id>`, `no pane`, or `not closed: <why>`. **Exit 0 in every one of those cases.** A name not starting with `e2e-` exits 2 and calls nothing.

- [ ] **Step 1: Write the failing tests**

Fake `herdr` on `PATH` that serves a fixture and logs its argv, the same technique as `FAKE_GH` in `test_adw_merge_gate.py`. Cases:

```python
def test_closes_only_the_exact_name(self):
    out = self.run_close("e2e-shifts", agents=[("e2e-shifts", "w1:p9"), ("e2e-shifts-hunt", "w1:p8"), (None, "w1:p1")])
    self.assertEqual(out, (0, "closed w1:p9"))
    self.assertEqual(self.closed(), ["w1:p9"])

def test_no_such_agent(self):
    self.assertEqual(self.run_close("e2e-shifts", agents=[(None, "w1:p1")]), (0, "no pane"))
    self.assertEqual(self.closed(), [])

def test_two_agents_with_the_name_closes_neither(self):
    out = self.run_close("e2e-x", agents=[("e2e-x", "w1:p2"), ("e2e-x", "w1:p3")])
    self.assertEqual(out, (0, "not closed: 2 agents are named e2e-x"))
    self.assertEqual(self.closed(), [])

def test_refuses_a_non_e2e_name(self):
    rc, _ = self.run_close("adw-orchestrator", agents=[("adw-orchestrator", "w1:p2")])
    self.assertEqual(rc, 2)
    self.assertEqual(self.closed(), [])

def test_no_herdr(self):
    self.assertEqual(self.run_close("e2e-x", path_without_herdr=True), (0, "not closed: herdr not found"))
```

- [ ] **Step 2:** Run `cd scripts && python3 -m unittest -v test_adw_e2e_pane`. Expected: FAIL, script missing.
- [ ] **Step 3:** Implement. Stdlib only.
- [ ] **Step 4:** Run the same command. Expected: OK.
- [ ] **Step 5: Commit** `adw-e2e-pane: close the pane of one finished sweep`

### Task 4: Contract, choosing the level

Precondition: #70 merged or closed; branch rebased on `origin/main`.

**Files:**
- Modify: `commands/adw-core.md` (§2 header block and rules; §7 approval template)
- Modify: `commands/adw-init.md` (Input flags and `argument-hint`; Phase 1 triage item 9; Phase 2 verbs; Phase 3 quoted spec-writer prompt; Phase 4 validation list)
- Modify: `commands/adw-build-start.md` (Phase 0 step 4)
- Modify: `commands/adw-dispatch.md` (the `Task: adw` brief line)

**Interfaces:**
- Produces: the `e2e:` header exactly as `hunt_owed` reads it.

- [ ] **Step 1: Make each edit**

| Place | Decision |
|---|---|
| core §2 header block | `e2e: walk \| hunt                 # OPTIONAL — omitted = walk, raised per PR by repo-profile §21 Hunt paths` |
| core §2 rules | One bullet with the three states from section 7.1 of the spec. Intent-wide. Not one of the six required fields |
| core §7 approval template | After the `merge` line: `e2e     walk — <why>   ← or: e2e     hunt — <why>   (adds about <n>m); only where §21 has a Hunt row, or with --e2e`. Verb menu gains `e2e hunt` / `e2e walk` under the same condition |
| init Input | `--e2e` → `e2e: hunt`, applied to triage's proposal before the first render, like `--hold`. With no `Hunt` row the line reads `e2e     hunt — this repo cannot hunt yet; the PR will wait for you` |
| init triage item 9 | Propose `e2e: hunt` only when §21 has a `Hunt` row and the intent touches login or permissions, money, how data is written or deleted, or is a chain that changes several screens. Otherwise propose nothing. **A proposed walk writes no header** |
| init Phase 2 verbs | `e2e hunt` writes `e2e: hunt`; `e2e walk` writes `e2e: walk`; both re-render. Only the verb ever writes `walk` |
| init Phase 3 prompt, Phase 4 list | Every spec of the intent carries the same `e2e:` line, or none does |
| build-start Phase 0 step 4 | Refuse a mixed or invalid `e2e:`, in the sentence that already refuses `merge:`. The merge gate's Hold 11 is only the backstop |
| dispatch `Task: adw` | A leading `--e2e` in the dispatched intent stays the first token of the Intent section, so `/adw:init` reads it as its flag |

- [ ] **Step 2: Verify**

Run: `python3 .claude/skills/reviewing-contract-prs/check-anchors.py origin/main HEAD && python3 -m unittest discover -s scripts -p 'test_*.py'`
Expected: no `NEW` unresolved anchor; OK

- [ ] **Step 3: Commit** `contract: the e2e level, from flag to spec header`

### Task 5: Contract, running the hunt

**Files:**
- Create: `commands/adw-build-hunt.md` (§3.9)
- Modify: `commands/adw-build.md` (file count, section map row, section list)
- Modify: `commands/adw-build-loop.md` (a `### 3.9 Bug hunt — in adw-build-hunt.md` pointer after the §3.8 pointer)
- Modify: `commands/adw-build-smoke.md` (§3.8: pane close; "Back to the loop" goes to §3.9 first)
- Modify: `commands/adw-build-close.md` (the final PR runs §3.9 after its §3.8)
- Modify: `commands/adw-core.md` (§7 run-report line; §8 dispatch rows if a new relay needs naming)
- Modify: `commands/adw-orchestrate.md` (condition 11 is in the list of holds it never releases)
- Test: `scripts/test_adw_build_map.py` (add the new part file wherever it enumerates them)

**Interfaces:**
- Consumes: `adw-merge-gate.py owes` (Task 1), the `## Bug hunt` format (Task 2), `adw-e2e-pane.py close` (Task 3).

- [ ] **Step 1: Write `adw-build-hunt.md`**, in the shape of `adw-build-smoke.md`, with these decisions:

1. **Runs when:** independent or final PR, verified head, §3.8 finished with no open `valid` row, PR not `blocked`, `owes` prints `hunt …`, and the body has no `## Bug hunt` section with a `hunt at` line (once per PR). Cases are not required: a `Smoke: none` PR is hunted.
2. **No `Hunt` row:** write `hunt not run — this repo cannot hunt yet` and launch nothing.
3. **Launch:** §3.8's relay steps 1, 3, 4, 5 with three substitutions: the `Hunt` row for Launch, `Hunt max minutes` for Max minutes, no cases file and no `--screens`. Driver probe, Wait test, Audit, Abandon, Build floor, Lock and the scratch-database rule are §21's as they are.
4. **Not a pass:** any non-zero audit, or a `Lanes:` line with a failed-lane count other than 0, is `hunt not run — <reason>`.
5. **Check:** `review-core.md` §9 refuter as in §3.8, with the bar of section 7.3 of the spec in place of the `Checks` link, plus a fourth link: does `git diff <BASE>...<VSHA>` cause it? Output per row: `valid`, `old`, `refuted` or `polish`.
6. **Fix:** a `valid` row reachable from a screen is appended to `## Smoke` as the next `AC-<n>` (replacing a `Smoke: none` line, with `## Screens` per §3.5), then §3.8's fix cycle and re-walk; the re-walk that passes drops `, unconfirmed`. A `valid` row not reachable from a screen goes to the same fix agent with the obligation of a regression test that fails before and passes after; its line is `fixed: D<n> by <test path> in <sha7>` once §3.4's re-pass is green. No such test possible → the row stays `valid` and the PR is `blocked`. Same bound: two fix cycles.
7. **Record:** the `## Bug hunt` section in Task 2's format, checked with `grep -c '^## Bug hunt'` printing `1`.
8. **Run-report flag:** `· hunt clean`, `· hunt fixed <n>`, or `· ⚠ hunt not run — <why>`, after the smoke flag. `old:` rows print as `note` lines.

- [ ] **Step 2: Pane close in §3.8 and §3.9.** The relay, before every return that follows a Launch (success, deadline, probe failure, wait failure), runs:

```bash
python3 "<plugin>/scripts/adw-e2e-pane.py" close --agent "e2e-<slug>"
```

Its printed line never changes the walk's or the hunt's result.

- [ ] **Step 3: Verify**

Run: `python3 .claude/skills/reviewing-contract-prs/check-anchors.py origin/main HEAD && python3 -m unittest discover -s scripts -p 'test_*.py'`
Expected: no `NEW` unresolved anchor; OK, including `test_adw_build_map`

- [ ] **Step 4: Commit** `contract: §3.9 bug hunt, and sweep panes close when done`

### Task 6: Docs, version, review, PR

**Files:**
- Modify: `docs/repo-profile-EXAMPLE.md` (§21: the three rows, each optional, each described as the other rows are)
- Modify: `docs/00-design.md` (the decision: levels, why once per PR, why a second launch)
- Modify: `README.md` (`--e2e`; how a repo turns the hunt on; the new part file in the file table)
- Modify: `.claude-plugin/plugin.json` (next minor above what `main` has: `2.8.0`)

- [ ] **Step 1:** Make the four edits.
- [ ] **Step 2:** Run `python3 -m unittest discover -s scripts -p 'test_*.py' && python3 scripts/check-version-bump.py origin/main HEAD`. Expected: OK, bump found.
- [ ] **Step 3: Commit** `docs: e2e levels; 2.8.0`
- [ ] **Step 4:** Push, open the PR. Body carries `predicts  none — new opt-in step, inert until a profile has a Hunt row; no baseline exists`.
- [ ] **Step 5:** Run `/reviewing-contract-prs <PR> apply`. Merge when it is ready.

---

# PR 2: AXCMedApp

New worktree off `origin/develop`; the main checkout has uncommitted work and is not touched. Start after PR 1 is merged and the plugin is updated.

### Task 7: iOS runner: `--hunt`, pane name, self-close

**Files:**
- Modify: `.claude/skills/e2e-sweep/SKILL.md` (argument hint, Phase 0, Phase 3 dispatch block)
- Modify: `.claude/skills/e2e-sweep/references/orchestrator-phases.md` (Phase 7: new last step)
- Test: `scripts/e2e-sweep/selftest.sh`

**Interfaces:**
- Produces: `<PR#> --hunt`: unattended full sweep, `--fresh`, default lane cut, default devices, slug suffixed `-hunt` (so it never moves the walk's evidence directory aside). Rejects `--cases` and `--here`.

- [ ] **Step 1: Add failing selftest assertions**, extracting the bash blocks from the two docs as the selftest already does for `provision.sh` functions, with a stub `herdr` on `PATH`:
  - dispatch with `--cases`, PR 123 → stub log contains `pane rename <pane> e2e walk #123`
  - dispatch with `--hunt`, PR 123 → stub log contains `pane rename <pane> e2e hunt #123`
  - dispatch on branch `foo`, no PR → `e2e hunt foo`
  - Phase 7 step with `Caller: w1:p2` and a non-empty `SUMMARY.md` → `pane close` of the pane whose agent is `e2e-<slug>`
  - Phase 7 step with `Caller: none` → no `pane close` (ADW closes it)
  - Phase 7 step with no `SUMMARY.md` → no `pane close`
- [ ] **Step 2:** Run `bash scripts/e2e-sweep/selftest.sh`. Expected: the six new assertions FAIL.
- [ ] **Step 3:** Implement. Rename goes right after the pane or agent exists, in both branches of the dispatch block; a failed rename does not stop the sweep. The close is Phase 7's last action, after the notify.
- [ ] **Step 4:** Run `bash scripts/e2e-sweep/selftest.sh`. Expected: all PASS.
- [ ] **Step 5: Commit** `e2e-sweep: --hunt mode; name the pane and close it when done`

### Task 8: iOS profile rows, measured

**Files:**
- Modify: `.claude/adw/profile/build.md` (§21)

- [ ] **Step 1:** Run one unattended hunt by the new path on a recent merged UI PR, timed. Confirm: `SUMMARY.md` written, `verify.sh <sweep> --final` exits 0, lock released, no `axcmed-e2e-*` simulator booted.
- [ ] **Step 2:** Add the rows. `Hunt`: the Launch row's text with `<N> --hunt` as the arguments, same three departures. `Hunt paths`: globs for auth and token storage, `**/*.sq`, `SyncManager` and the offline queue, `**/data/**RepositoryImpl.kt`, taken from `review.md` §14 and checked with `git ls-files` to match at least one file each. `Hunt max minutes`: Step 1's wall time x 1.5, rounded up to 10.
- [ ] **Step 3:** Verify: `adw-merge-gate.py owes` against one past PR that touched `**/*.sq` prints `hunt …`, and against one copy-only PR prints `walk`.
- [ ] **Step 4: Commit** `profile: turn on the ADW bug hunt`, push, open the PR. `.claude/**` is merge-protected: the owner merges it.

---

# PR 3: Plantoes-app

New worktree off `origin/develop`; the main checkout has uncommitted work and is not touched.

### Task 9: Web runner: `--hunt`, pane name, self-close

**Files:**
- Modify: `.claude/commands/e2e-sweep.md` (argument hint, Phase 0, Phase 1, Phase 2 preflight text, Phase 3 dispatch block, Phase 7)
- Test: `scripts/e2e-sweep-selftest.sh`

**Interfaces:**
- Produces: `<PR#> --hunt`, as in Task 7, plus what the web's full sweep lacks today: it takes `scripts/e2e-sweep/lock.sh take <slug>` as its first act and releases it last, it provisions with `up --scratch-db --ai-stub`, it never opens Chrome (the existing DEGRADED path, by design), and a preflight failure tears down the stack and releases the lock.

- [ ] **Step 1: Add failing selftest assertions**: the six from Task 7, and:
  - the `--hunt` provision block contains `up --scratch-db --ai-stub`
  - `lock.sh take` with a lock held by another slug → exit 3, `adw-lock: held by`, and no sweep directory created
  - the `ORCHESTRATOR.md` text for `--hunt` runs Phase 7 steps 2 and 7 on a preflight failure
- [ ] **Step 2:** Run `bash scripts/e2e-sweep-selftest.sh`. Expected: the new assertions FAIL.
- [ ] **Step 3:** Implement. Reuse the case-list walk's existing lock and teardown text by making its conditions read "a case-list walk or a hunt"; do not write a second copy.
- [ ] **Step 4:** Run `bash scripts/e2e-sweep-selftest.sh`. Expected: all PASS.
- [ ] **Step 5: Commit** `e2e-sweep: --hunt mode; name the pane and close it when done`

### Task 10: Web profile rows, measured

**Files:**
- Modify: `.claude/adw/profile/build.md` (§21)

- [ ] **Step 1:** Run one unattended hunt on a recent merged UI PR, timed. Confirm: `SUMMARY.md` written, `bash scripts/e2e-sweep-verify.sh <sweep> 390 --final` exits 0, lock released, its `test-env.sh` slot down.
- [ ] **Step 2:** Add the three rows as in Task 8. `Hunt paths` globs from `review.md` §14: `api/src/middleware/**`, `api/src/db/schema/**`, `api/drizzle/**`, `api/src/handlers/**`, `api/src/services/**`, each checked with `git ls-files`.
- [ ] **Step 3:** Verify with `adw-merge-gate.py owes` against one past `api/src/services/` PR (`hunt …`) and one style-only PR (`walk`).
- [ ] **Step 4: Commit** `profile: turn on the ADW bug hunt`, push, open the PR for the owner to merge.

---

### Task 11: Live proof

- [ ] **Step 1:** In Plantoes-app, run `/adw:dispatch --e2e <a small real UI intent>`.
- [ ] **Step 2:** Confirm, and record each in the adw PR 1 thread:
  - the approval surface printed `e2e     hunt`
  - a pane labelled `e2e walk #<N>` appeared and was gone after the walk
  - a pane labelled `e2e hunt #<N>` appeared and was gone after the hunt
  - the PR body has one `## Bug hunt` section
  - the merge row is `merged …` or a `hold` whose reason is true
- [ ] **Step 3:** Any line that is false is a defect in the task that owns it. Fix it there before calling the feature done.
