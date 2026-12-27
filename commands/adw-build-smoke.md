---
description: "Part of /adw:build: §3.8, the app smoke. Read when adw-build.md says; not invoked directly."
---

# /adw:build — §3.8: app smoke

> Part of the `/adw:build` contract; `adw-build.md` is its entry and its section map says when to read
> this file. Bare `§N` and `Phase N` here mean that contract's sections, whichever file holds them.

### 3.8 App smoke — independent and final PRs: walk, check, fix

**No gate looks at the running app.** On AXCMedApp #580 (units #577, #579) every gate, both
verifier passes and a full review were green. A simulator walk the owner asked for afterwards found
three defects: a button floating mid-screen on one tab, a control missing on a sibling tab, and a
button on the wrong side of another screen. The PR body's own `Smoke` list named all three screens,
and nobody walked it. This step walks it with `repo-profile §21`'s runner, checks each defect the
walk reports, and fixes the ones that hold up. Rework that began at the owner's own device check
cost about 52 agent hours in 2026-10-02..22, and each fix there was ordered by hand. **A TRIAL**
(design §4.2): each PR's `smoke` evidence row records how many rows the check found `valid` and how
many it `refuted`, the measure this step has not had.

**It runs when all four hold, and only then:**

- `repo-profile §21` exists. Absent → this section does not run, and nothing about it prints.
- The PR is an independent PR or a final PR. **Never a sub-PR:** a sub-PR merges unseen, nothing acts
  on its result before the final PR, and the final PR's cases include every unit's (§3.5). A chain of
  N units pays for one smoke.
- Its 3.7 state is `ready`, or `blocked` with a `verified <sha7>` from its driver. A `failed` PR, or a
  `blocked` one with no verified head (Phase 4's unsynced final PR is one), is not smoked: its
  run-report line carries `· ⚠ smoke not run — no verified head`.
- Its body's `## Smoke` section has at least one `### AC-<n>` case. `Smoke: none — <why>` → no
  smoke and no flag.

**A walk costs tens of minutes, and past an hour on a long case list:** one app build, then every
case on every device. `repo-profile §21`'s Max minutes is the ceiling of one walk; with a Stall minutes
row, a walk that stops writing files ends sooner (step 4). A PR walks at
most three times (on a final PR, three per code-changing owner reply: Phase 4): once, then once
after each of at most two smoke fix cycles, and each cycle also pays
for a 3.4 verify and a 3.6 review. It is machine time: it counts in the PR's `⏱`, and the run report
prints after the last walk returns.

**A walk changes nothing by itself.** A smoke that could not run is a reported gap
(`review-core.md` §4), never a pass. A defect row changes the PR only through the check and the fix
cycle below: a row the check confirms is fixed, and one still there at the bound makes the PR
`blocked`. A smoke is never `failed` and never §3.3's environment fault. The walk and the check run
on a terminal PR, so §3's progress conditions do not count them; a smoke fix cycle re-enters the loop, and
its own boundaries count from zero (step 5 below).

**A device that reads but cannot act is the silent pass, so the runner proves a tap first.** On
2026-10-19 one long-running iPadOS 27.0 simulator let the UI driver launch the app and read the
screen, and refused every tap; fresh simulators of the same runtime and model, and of iOS 18.3 and
26.5, tapped normally. A walk on that device asserts what it can read and fails nothing it cannot
reach. So before the walk, §21's Driver probe runs on every device the smoke uses: one tap that must
change the screen, then a read that proves it did. A read alone (an assert, a hierarchy dump) proves
nothing about taps. A probe that fails, or a driver the runner reports lost mid-walk, ends the smoke
as `smoke not runnable: <reason>`: a reported gap, never a pass and never a defect. §21's Devices row
names the runtimes the runner is valid on.

**Check the `## Screens` devices before each walk.** One listed device the walk does not run spends a
whole walk: a case word (`iPhone` for `iphone17`), or a token no case walks. The runner names each
image by its token and walks only the devices the cases name, the Audit finds no image for the rest,
and §3.7's gate holds the walk as unaudited. Two Bash calls, with `<N>` written in. First, the walk's
devices:
```bash
gh pr view <N> --json body --jq .body | tr -d '\r' | awk '/^## Smoke[[:space:]]*$/ {f=1; next} f && (/^## / || /^<!-- \/smoke -->/) {exit} f && /^### AC-[0-9]+/ {if (id != "") print id ": " (d == "" ? "none" : d); id = $2; d = ""} f && /^- \*\*Device\*\*:/ {sub(/^- \*\*Device\*\*:[ \t]*/, ""); d = $0} END {if (id != "") print id ": " (d == "" ? "none" : d)}'
```
It prints `AC-<n>: <its Device line>` for each case, and `none` for a case with no `Device` line. The
walk's devices are the tokens §21's Devices row maps those words to, each once; `none` takes the
row's set for a case with no `Device` line. Second, with one `-e '<token>'` for each walk device:
```bash
gh pr view <N> --json body --jq .body | tr -d '\r' | awk '/^## Screens[[:space:]]*$/ {f=1; next} f && /^## / {exit} f && /^- SCREEN-[0-9]+ · /' | awk -F' · ' '{n = split($NF, d, ","); for (i = 1; i <= n; i++) {gsub(/^[ \t]+|[ \t]+$/, "", d[i]); if (d[i] != "") print d[i]}}' | grep -vxF -e '<token>' -e '<token>' | sort -u
```
It prints each listed device the walk does not run. Nothing printed → dispatch the relay. A printed
word that §21's Devices row maps for a case's `Device` line → replace it on the `- SCREEN-` rows with
the tokens it maps to that the walk runs (`all` takes every walk device), each token once per row, in
one `gh pr edit <N> --body-file`, then run the second call again. Any other device (a word that maps
to no walk device, a token no case walks, a word the row does not map), or one the second run still
prints → dispatch no relay: the walk's return is `smoke not run — screens: '<device>' is not a device
this walk runs`, recorded as below.

**Dispatch one `model: sonnet` smoke relay** (adw-core §8's Re-execute and relay row,
`subagent_type: general-purpose`: §21's Launch can invoke a skill, dispatch its own runner and write
run folders, which `adw-reader` forbids), and never two smokes at once: a runner owns its devices. Its
brief carries the PR number `<N>`, `$VSHA` written out in full, the walk's devices from the check
above, `repo-profile §21` pasted whole,
steps 1 to 6 below pasted (`<plugin>` written out), and `review-core.md` §11's brief floor. The relay and its runner edit no
code, commit nothing, push nothing and post nothing on the PR. The relay:

1. Checks the head: `gh pr view <N> --json headRefOid --jq .headRefOid` must print `$VSHA`. If it
   does not, return `smoke not run — head moved` and stop.
2. Extracts the cases, in one Bash call that prints the directory, and copies that path as a literal
   into every later call:
   ```bash
   D="$(mktemp -d)"; gh pr view <N> --json body --jq .body | tr -d '\r' > "$D/body.md"; awk '/^## Smoke[[:space:]]*$/ {f=1; next} f && (/^## / || /^<!-- \/smoke -->/) {exit} f' "$D/body.md" > "$D/cases.md"; awk '/^## Screens[[:space:]]*$/ {f=1; print; next} f && /^## / {exit} f' "$D/body.md" > "$D/screens.md"; [ -s "$D/screens.md" ] || grep -m1 '^Screens: none — ' "$D/body.md" > "$D/screens.md"; echo "$D"
   ```
   `<D>/screens.md` holds the PR's `## Screens` list (§3.5), or its `Screens: none` line, or nothing.
   Before it runs anything from §21, it checks §21's Cases check, Devices, Launch, Driver probe, Wait
   test, Result, Evidence, Audit, Max minutes, Abandon and Build floor rows (the Lock, Second
   account and Renders rows are optional): a row that is missing or empty →
   return `smoke not run — §21 <row> is empty` and stop; a Max minutes that is not a whole number →
   return `smoke not run — §21 Max minutes is not a whole number` and stop. The Stall minutes, Progress and Cases so far
   rows are optional: with no Stall minutes row, step 4 has no stall check. A Stall minutes that is not a whole number of 1 or
   more, or one with no Progress row → return `smoke not run — §21 Stall minutes is not usable` and stop. Nothing has launched, so
   there is nothing to abandon. Then it compares the case counts:
   `grep -c '^### AC-' "<D>/cases.md"` must equal the same `grep -c` on the whole body
   (`gh pr view <N> --json body --jq .body`); unequal → return `smoke not run — cases: the section
   is cut short` and stop. Then it runs §21's Cases check on `<D>/cases.md`. A non-zero exit →
   return `smoke not run — cases: <the check's message>` and stop.
3. Runs §21's Build floor, after `date +%s` printed once. Exit 0 → go on. Non-zero → wait as step 4
   does, without its stall check, with Build floor as `<test>`, `sleep 60` in place of `sleep 5`, that epoch as `<start>`
   and, as `<n>`, the smaller of 120 and Max minutes. `DEADLINE` → run Build floor once more and return `smoke not run — build
   floor: <what it printed>` and stop; nothing has launched. Two of six walks died of a host that could not
   finish the build. Then it starts §21's Launch with `<N>`, `$VSHA`, `<D>/cases.md`,
   `--screens <D>/screens.md` when that file is not empty, and the walk's devices its brief names (the
   tokens §21's Devices row maps the cases' `Device` lines to), and keeps every value §21's Wait test, Result, Evidence, Audit,
   Abandon, Progress and Cases so far rows name, as literals. **When that launch starts its walker in a herdr pane, this command
   starts it**, in place of the runner's own `herdr` lines (split, rename, `pane run`, `agent start`),
   whatever its instructions say; `<cwd>` and `<brief file>` are the ones the runner gives its walker:
   ```bash
   python3 "<plugin>/scripts/adw-e2e-pane.py" start --agent "e2e-<slug>" --cwd "<cwd>" --brief "<brief file>"
   ```
   It prints `started <pane_id>`. `not started: <why>` is a launch that stopped (below): run no other
   command to start the walker. **A denied command ends the launch too**, in this step or any other: do
   not reach its result with another command, tool or agent. Run §21's Abandon and step 6 when something
   launched, then return `smoke not run — denied: <the command's first words>`, with the denial's text. **`<start>`** is the `<epoch>` of the runner's `adw-lock: taken
   <epoch>` line, so a walk that waited for the lock does not spend its own Max minutes; a runner
   that prints no lock line takes `date +%s`, printed once just before Launch. **Queued:** a runner
   that prints `adw-lock: held by <s> since <e>` has not started its walk. Run §21's Abandon (it
   releases what this launch took; a lock this walk does not hold stays). With a §21 Lock row, wait
   as step 4 does, without its stall check, with `[ ! -e <the Lock row's file> ]` as `<test>`, `sleep 30`, `<e>` as `<start>`
   and Max minutes as `<n>`; on `done`, Launch once more. Held again, or `DEADLINE` → return
   `smoke not run — queued behind <s>` and stop. Without a Lock row → return `smoke not run — lock
   held` and stop. Any other launch that stops before the runner runs (its stack will not come up,
   the build fails, a Bash call of it is cut off at the 600000 ms limit) → run §21's Abandon, then
   return `smoke not run — <the runner's own reason>`, with what Abandon printed, and stop. A
   launch that stops leaves what it took (a lock, booted devices, a stack) held, and the next walk
   would find them. §21's Driver probe
   runs on each device at the point §21's Launch row names, before the walk; a non-zero exit →
   run §21's Abandon, return `smoke not runnable: <device> — <the probe's failing line>` and stop.
4. Waits, in one Bash call with `timeout: 600000`, re-issued only while it prints `running` (and once after a first `STALLED`, below). A call
   that prints anything else but `done`, `DEADLINE` or a `STALLED` line (nothing, an error, a cut at the 600000 ms
   limit) is not re-issued: run §21's Abandon and return `smoke not run — the wait failed: <what it
   printed>`, with the cases so far (below) when it was this step's wait.
   `<test>` is §21's Wait test and `<n>` its Max minutes, both written in:
   ```bash
   lim=$(( <start> + <n> * 60 )); end=$(( $(date +%s) + 270 )); [ "$end" -gt "$lim" ] && end=$lim; until { <test>; } >/dev/null 2>&1 || [ "$(date +%s)" -ge "$end" ]; do sleep 5; done; if { <test>; } >/dev/null 2>&1; then echo done; elif [ "$(date +%s)" -ge "$lim" ]; then echo DEADLINE; else echo running; fi
   ```
   **With a Stall minutes row**, replace the command's last branch, `else echo running; fi`, with this one,
   `<stall>` being that row's number and `<progress folder>` the Progress row's folder as an absolute path, `$HOME`
   and `~` written out. Before the first wait, `[ -d "<progress folder>" ]` must exit 0; if it does not, keep the
   command as it is and add `stall check off: no folder <progress folder>` to the return, whichever step returns:
   ```bash
   else python3 "<plugin>/scripts/adw-walk-progress.py" --start <start> --stall <stall> "<progress folder>" 2>/dev/null || echo running; fi
   ```
   It prints `running` while any file under that folder is newer than `<stall>` minutes, and `STALLED <m> <the last
   file written>` when none is. It is asked once per call, so a stall ends the walk up to about 540 s late (two calls).
   **One `STALLED` never ends a walk:** re-issue the call, and only a second `STALLED` in a row is the stall; any other word in between
   starts the count again. The ages are wall time, so the first reading after the machine slept finds old files under a healthy walk. A check that
   breaks reads as `running`, and Max minutes still ends the walk.
   This is `review-core.md` §10's wait with §21's test in place of the file count, and the same
   270 s per call. The braces keep a test that holds `&&` or `||` in one piece, and only its exit status counts: a test
   that prints would otherwise turn `running` into another word and Abandon a healthy walk. Paste §21's test
   unchanged, a lock clause included: it reads a lock the runner itself takes and releases, which
   Phase 1's ban on lock files and wait-for-lock loops (locks a run writes to order its own agents)
   does not reach. Without that clause the wait ends before the runner lets go of its devices. On `DEADLINE`, it
   runs §21's Abandon and returns `smoke not run — exceeded <n> min`, with what Abandon printed. On the second `STALLED` in a row, it
   does the same and returns `smoke not run — stalled: no new file for <m> min, last <file>`.
   **The cases so far.** These three returns follow a walk that ran and has no result; the waits of step 3 come before the walk and
   never run this. When §21 has a Cases
   so far row, run its command once, after Abandon, and add everything it printed to the return, verbatim: which
   cases passed, failed and were not reached. A command that fails adds `cases so far: not read — <its last line>`. It
   changes nothing else: the walk still did not run to its end, so the return stays `smoke not run`.
5. Runs §21's Audit, then runs step 6, then returns this and nothing else: the Result file's path; the directory §21's Evidence row's
   image paths are relative to; the `screens/` directory that row names for the listed screens, as an
   absolute path, or `none`; `<D>`; the devices passed to Launch; its verdict line;
   every row of its table, verbatim; the Audit's exit code and its failing lines; the case count as
   `<passed>/<total>`, `<passed>` counted as §21's Result row says and `<total>` the number of ids
   step 2's check printed; and the minutes from `<start>` to `done`; and step 4's `stall check off` line when it has one. When §21's Result row says the
   file shows the driver lost mid-walk, the first line of the return is `smoke not runnable: <what
   the file says>`, and the rest follows it.
6. Closes the sweep's pane. Every return of steps 3 to 5 that follows a Launch (a result, `DEADLINE`, `STALLED`, a
   failed probe, a failed wait, a denial) runs this first: after §21's Abandon when the return runs it, before the
   return itself. One Bash call:
   ```bash
   python3 "<plugin>/scripts/adw-e2e-pane.py" close --agent "e2e-<slug>"
   ```
   `<slug>` is the slug of the sweep this launch started, which §21's Launch row says where it prints
   (`e2e-<slug>` is the runner's herdr agent name). A launch that printed no agent name closes nothing. Not when the
   launch never got the lock (`adw-lock: held by`): an agent of that name may then be the run that holds
   it. The evidence is on disk. The line the command prints never changes the return.

**Then the screenshot relay posts the images**, after the smoke relay returns and before the record
below is written. It runs when the walk ran (a Result exists), the return names a `screens/`
directory, and `<D>/screens.md` holds a `- SCREEN-` row; otherwise its line is `screens none — <the
condition that failed>`. **Images leave the machine only from a scratch database:** unless §21's
Data row says the walk runs on a scratch database, never on a copy of real data, no screenshot relay
runs, and its line is `screens none — §21 Data names no scratch database`. Otherwise dispatch one `model: sonnet` relay
(adw-core §8's Re-execute and relay row, `subagent_type: general-purpose`: its script pushes and posts, so it is not an `adw-reader`). Its brief carries `<N>`,
`$VSHA` in full, the walk number `<k>`, the command below with every value written in, and
`review-core.md` §11's brief floor. It runs the command once, in one Bash call, and returns the line
the command printed and its exit code. This relay alone pushes to the screens ref; the smoke relay
still posts nothing.

```bash
R="$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")"   # the main checkout
python3 "<plugin>/scripts/adw-screens.py" --repo "$(gh repo view --json nameWithOwner --jq .nameWithOwner)" --checkout "$R" --pr <N> --head <VSHA> --walk <k> --screens "<D>/screens.md" --dir "<the screens/ directory>" --ref refs/adw-screens
```

It prints `screens <comment url> · <n> images` or `screens none — <why>`, and exits 0. Any other exit
(1: the push or the comment failed after one retry) makes the line `screens not posted — <the last
line it printed>`. The
images go to `refs/adw-screens`, a ref a default `git fetch` does not download, and the comment
links each one by its commit, so it never changes under the owner. A walk with no images is a
reported gap, never a pass.

**Which rows can lead to a fix.** Only rows of a walk that ran and passed its audit. A `smoke not
run` or `smoke not runnable` return, or an Audit exit other than `0`, has no defect anyone can
check: it fixes nothing and changes no state. A failed case among the cases so far (step 4) is reported
only, for the same reason: no audit read its evidence. In a walk that passed:

| row | what happens |
|---|---|
| `D<n>`, severity `blocking` or `worth-fixing` | checked (below); a `valid` row is fixed |
| `D<n>`, severity `polish` | reported only: no spec criterion asks for it, and a fix would re-open a verified head for taste |
| `G<n>` | reported only: the runner could not walk that case, so no row says the app is wrong |
| `S`, `P`, `I` | neither, as §21's Result row says |

A row reported here and not fixed can still hold the merge: a `G<n>` that names an `AC-<n>` or a
device a case needs, any row the walk called `blocking`, whatever the check finds, and a `D<n>` that
is not `polish` with no `refuted:` or `polish:` line (§3.7's merge gate, condition 7).

**A `pass` needs the changed code to run.** A case passes only when its walked devices ran the code
the PR changed for it (§3.5). The runner runs the command of §21's Renders row before the walk: it
prints each changed file it cannot show a walked device runs, and a run that fails clears no file.
With no such row, the runner judges from the diff. A case whose change is only in such files is
`blocked`, and its `G<n>` names its `AC-<n>`, so condition 7 holds the PR (design C20). A listed
screen whose change is only in such files gets no image and a `G<n>` that names its `SCREEN-<n>`, so
condition 8 holds. A `G` row is never checked or fixed, so neither row reaches the refuter below.

**Check each row before anyone fixes it: `review-core.md` §9's refutation pass.** Read that section
alone before the first refuter brief (the entry file says how). The walk's
verdict is a model reading a simulator screen, and no run has measured how often its `blocking` rows
hold up. A second walk by the same runner is the same reading again. So when a walk has rows to
check, dispatch a refuter: `model: opus` (adw-core §8's Clear a `Blocking` row),
`subagent_type: adw-reader`, one agent, or two with the rows split evenly when there are more
than 4. Its brief is §9's quoted prompt block, not §9's dispatch rules, with four changes:

- The sentence "Your cwd is the review worktree at the PR head" becomes: "Read-only: edit, push
  and post nothing. Read code and specs at `<VSHA>` with `git show <VSHA>:<path>` and
  `git grep <pattern> <VSHA>`. The cases are the `### AC-<n>` sections under `## Smoke` in
  `gh pr view <N> --json body --jq .body`."
- The claims are the rows to check, one per line, each as the relay returned it:
  `POSITIVE | <row id> | <the row>`. Add `$VSHA` in full, `<N>`, the Result path, `repo-profile
  §21`'s Evidence row pasted, the evidence directory the relay returned, and the spec path of every unit in the PR. Nothing else from the
  relay's return.
- The chain to rebuild for a row has three links. (1) The evidence §21's Evidence row locates for
  it shows the state the row states: open each image with the Read tool and judge from it. A row
  with no image is judged from the code alone. (2) The spec criterion its case's `Checks` line
  names asks for a different state. (3) The code at `<VSHA>` that renders that state, as
  `file:line`, or `cause not found`. A `REFUTED` names the link that breaks: the evidence does not
  show it; the spec does not ask for the expected state (the case is wrong, not the app); or the
  state is a run artefact, named (a keyboard over the control, an animation, missing data, the
  driver).
- The output: "One line per row id: `<id> | CONFIRMED, OVERSTATED or REFUTED | <the three links>`.
  An `OVERSTATED` line also names the severity the row should have: `worth-fixing` or `polish`."

Then its brief ends with `review-core.md` §11's brief floor. A row is **`valid`** when it is
`CONFIRMED`, or `OVERSTATED` to `worth-fixing`. `OVERSTATED` to `polish` is reported only. A
`REFUTED` row is not fixed and never dropped: the body prints it. A row with no verdict line goes to
one more refuter dispatch with the other missing ids; with still none, it is `unchecked`: reported,
never fixed.

**The orchestrator records the walk and the check; it reads nothing else.** It writes the body
section and the evidence row before anything moves the head (smoke fix cycle step 1).

- **PR body:** a `## Smoke result` section. On a `ready` PR it goes right after the PR's opening
  summary. On a `blocked` PR it goes right after the reason line, above the `<details>` fold: the
  owner decides the merge on it. Its first line is `<verdict line> · walk <k> at <sha7> · devices
  <token>,<token> · <m>m`, the devices passed to Launch, with `· unaudited: <failing check>` appended
  when the Audit exit is not `0`. Then the returned
  rows, as they came. Then one line per checked row: `valid: <id> — <the three links>`,
  `refuted: <id> — <the link that breaks>`, `polish: <id> — overstated` (an `OVERSTATED` to
  `polish`) or `unchecked: <id>`. Every `D` row that is not `polish` needs one of these lines: §3.7's
  gate holds a `D` row with no `refuted:` or `polish:` line, so a lost line never reads as cleared. Then one `fixed: <id> (walk <k>)
  in <sha7>, unconfirmed` line per row a smoke fix cycle fixed, `<sha7>` being the head that cycle
  pushed; a later walk that passes its audit and leaves no `valid` row drops `, unconfirmed` from
  every such line. Then `smoke fix cycle <c> running — the head moves past <sha7>` while a cycle
  runs. Then `evidence: <Result path>, on the machine that ran the build · <the screenshot relay's
  line>`. A
  `smoke not run` or `smoke not runnable` return with no Result writes the section with that one
  line, then the cases so far when the return has them, as they came, plus any `fixed:` lines; one with a Result puts that line first. A later walk of the same
  PR replaces the section, never adds one, and keeps every `fixed:` line.
- **Evidence block:** the `smoke` row (§3.4), counted from the rows by §21's Result row.
- **Run-report PR line:** the last walk has no defect rows, no gap rows, Audit `0`, no `not
  runnable` line, `<passed>` equal to `<total>`, and a screenshot relay line that does not start
  `screens not posted` → `· smoke clean` after `review clean` (a `blocked` line has none:
  after its default).
  Otherwise one trailing flag, the first that applies: `· ⚠ smoke not runnable: <reason>`,
  `· ⚠ smoke not run — <reason>`, `· ⚠ smoke unaudited — <failing check>`, or `· ⚠ smoke: <d>
  defects (<b> blocking, <v> valid), <g> gaps, cases <passed>/<total>`. A screenshot relay line
  `screens not posted — <reason>` adds `· ⚠ screens not posted — <reason>` after that flag, or alone
  when no other flag applies. Either form ends
  `· fixed <f>` when smoke fix cycles fixed `<f>` rows, and `· fixed <f>, <u> unconfirmed` when `<u>`
  of those `fixed:` lines still end `, unconfirmed`. A PR §3.7's merge gate then merges prints on
  the `merged` row instead (adw-core §7), with `walk clean` in place of `smoke clean`.

After each edit, check it, as §3.5 checks the evidence block:
`gh pr view <N> --json body --jq .body | grep -c '^## Smoke result' || true` must print `1`.

**Fix the valid rows.** A smoke fix cycle `<c>` (1 or 2) runs when the walk has a `valid` row and
the PR's state is `ready`, or `blocked` with no gate red on its pushed head (a §3.3 baseline red is
not red). One cycle:

1. The record above is written, with its `smoke fix cycle <c> running` line. A session that dies
   inside the cycle leaves a body that says the head moved past what was verified.
2. Bring the PR's worktree to `$VSHA`: Phase 2's worktree for an independent PR, Phase 4's close
   worktree for a final PR (after Phase 5 removed it, re-create it first, as Phase 5 says). One
   Bash call, the path and the full sha written out:
   ```bash
   git -C "<worktree>" fetch origin && git -C "<worktree>" merge --ff-only <VSHA> && [ "$(git -C "<worktree>" rev-parse HEAD)" = "<VSHA>" ]
   ```
   The last test is not redundant: a branch with a local commit on top of `<VSHA>` passes
   `merge --ff-only` as "Already up to date". A non-zero exit → no cycle; the PR is `blocked` by
   the bound below, with `smoke fix not run — <worktree> is not at <sha7>`.
3. Dispatch one fix agent: `model: sonnet` (adw-core §8's Apply a diagnosed finding row),
   `subagent_type: general-purpose`. Its brief carries the worktree path and the head branch,
   written out; `<BASE>` (§3.2); each `valid` row with its three links; the gate list, order and
   obligation rule §3.2 puts in an implementer's brief, without its `[slow]` skip; every `known baseline red` line (§3.3); for
   a port unit, §3.1's wait block and `repo-profile §20`'s Gate mode row; where the profile has §24,
   §3.1's Registry files rule, written out; and `review-core.md` §11's
   brief floor. The agent fixes the app, never the spec and never the case, and edits no gate file.
   One commit per row: `smoke-fix-<c>: <row id> <what>`. Then it runs every gate §3.2 obligates for
   `git diff --name-only <BASE>...HEAD`, including the ones `repo-profile §5` marks `[slow]` (§3.2's
   skip is the implementer's alone), and returns the exit-code vector with each red's tail. Only
   when every obligated gate is green does it push (`git -C "<worktree>" push origin <head branch>`)
   and return the pushed sha.
4. A red goes to §3.3's classifier. A genuine red goes back to the same agent once, by SendMessage;
   its fix is one more `smoke-fix-<c>:` commit, then the gates again. A second red, or an
   environment fault: nothing is pushed, and the PR is `blocked` by the bound below, with `smoke fix
   red: <gate>; its commits are on smoke-red/<head branch>-<sha7>-<c>`. Move them off the head branch
   first, in one Bash call, so that no later push from this worktree (Phase 4's answer commit is
   one) carries them:
   ```bash
   git -C "<worktree>" branch "smoke-red/<head branch>-<sha7>-<c>" && git -C "<worktree>" reset --keep <VSHA> && [ "$(git -C "<worktree>" rev-parse HEAD)" = "<VSHA>" ]
   ```
   `<sha7>` is `$VSHA`'s first seven characters: a final PR restarts `<c>` at 1 on each code-changing
   owner reply, and each reply's head is a new `$VSHA`, so the name is new each time.
   `--keep`, not `--hard`: it refuses, rather than discards, an uncommitted edit. A non-zero exit
   adds `; <worktree> is not back at <sha7>` to the reason.
5. After the push, `ready` no longer holds: a code commit voids it (`/adw:pr-ready` §6). So the
   cycle's pushed head takes Phase 4's rule for an answer commit that changes code, once per cycle,
   on an independent PR too: 3.4 verify at the new head with the next `PASS` id, then 3.6's review,
   with fresh review-cycle and boundary counters. §3.7 then decides the state again, from that
   re-pass, and `$VSHA` is the head that re-pass verified (§3.6's assertion). The re-pass's body edits keep the `## Smoke result` section. When the re-pass ends `failed` or with
   no verified head, no walk follows and the bound may not fire: write the cycle's `fixed: …,
   unconfirmed` lines and replace its `running` line then. A PR that was
   `blocked` before the cycle stays `blocked`, with its earlier reason and label, whatever the
   re-pass returns; a reason the re-pass adds goes below it. The cycle fixed a screen, not the
   question that blocked the PR. Then the next walk, when this
   section's four conditions still hold.

**The bound.** Smoke fix cycle 3 never starts. A `valid` row that no smoke fix cycle fixed makes the PR
`blocked`: one still in the walk after the second cycle, one whose cycle did not start (step 2) or
went red (step 4), and one on a PR whose state allows no cycle. `blocked`, never `failed`: the code
is gate-green and reviewed, and a person must look at the screen. The reason is `smoke: <v> valid
defects — <the first row's id and claim>` (plus the step 2 or step 4 text when that applies), with
`default: fix them on <head branch>, then re-run /adw:pr-ready <N>`. A PR already `blocked` keeps its
own reason and adds this one as a second line. The body write that records the bound replaces the
`smoke fix cycle <c> running` line, since the head did not move, and writes the `fixed: …,
unconfirmed` line of every row a pushed cycle fixed: when the re-pass ended `failed` or with no
verified head, no walk follows to write it. A PR the bound turns from `ready`
to `blocked` gets §3.7's label, checked as §3.7 checks it, and its body re-laid in the `blocked`
layout (§3.4, §3.5): the reason line and its default first, `## Smoke result` right after it, and
the per-gate table and evidence block inside the `<details>` fold.


**Back to the loop.** When the last walk of the PR is recorded, go on with §3.9 (`adw-build-hunt.md`)
where it applies, then §3.7 (`adw-build-loop.md`): the merge gate, or the PR stays open.
