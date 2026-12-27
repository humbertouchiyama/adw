# A run knows what it spends: an estimate, a goal and a safe limit

Status: proposed. The owner asked for the spec on 2026-12-27; the numbers below wait for the owner's yes on Q1. Not built.
Extends design §4.8, which leaves a token bound out "because nothing produces the number". Something now does.

## Intent

The owner asked whether runs should have a time or spending goal, and a safe limit. A run should say what
it will cost before the owner approves it, warn once when it costs much more than that, and stop at a clean point before
it runs away.

## What past runs show

89 intents of the two app repos that merged between 2026-11-03 and 2026-12-27, priced by the weekly analyser's own code.
This repo is public, so only ratios are here. Units were counted from PR titles and branches.

- **Cost follows the number of units.** The median cost per unit is close to flat: 0.93 of the overall median for one-unit
  intents, 0.95 for 2-3 units, 1.11 for 4-9, 1.34 for 10 or more. The dearest intent of all had 48 units and a normal cost per unit.
- **Few runs go far off.** Against "units × median cost per unit":

| Line | Intents past it | Share of all spend that lies past it |
|---|---|---|
| 1.5× | 18 of 89 | 8.4% |
| 2× | 9 of 89 | 2.4% |
| 3× | 1 of 89 | 0.4% |
| 4× | 0 of 89 | 0% |

- **So a limit saves little money.** The dearest 9 intents are 52% of the spend, mostly because they are big. The estimate,
  shown before approval, is the part that can change the bill. The goal gives an early warning. The limit is insurance.

## Decisions

### 1. The estimate, on the approval surface

`expected = units × base`. One line, next to the unit cut: `cost     about $<n> · <u> units`. It prints again after a re-cut.
`base` is the median cost per unit over the last 8 weeks. The weekly analysis writes it to
`~/.claude/adw-dispatch/spend-base.json`, on the owner's machine only, with its date, its count and the price table's date. No file,
fewer than 20 intents, or a file older than 60 days → no line, no goal, no limit, and one `note` line that says so.

### 2. The goal: 2× expected, a warning

One notification and one `note` line in the run report. The run goes on and changes nothing. It fires once per run. An orchestrated
child sends it to its orchestrator, which passes it on and does not answer it.

### 3. The safe limit: 4× expected, a clean stop

Checked at the phase boundaries `adw-state.py boundary` already marks, never in the middle of a phase. Past the limit:

- No new unit and no new fix cycle starts.
- A PR already open finishes its first verify and its first review. Those are the most valuable phases and they come last: the old
  45-minute clock cut exactly them.
- Everything is committed and pushed. PRs that are ready stay ready. A PR that still needed a fix cycle is `blocked`.
- The run report's `Next:` asks one numbered question: go on, or stop here? Default: stop here. "Go on" raises the limit by
  2× expected. It is a question about money, so only the owner answers it.

No past run would have reached 4×.

### 4. Time gets no limit

Time is already reported (`⏱`). Design §4.8 records why a run-level clock failed: it cannot tell a slow gate from a stuck agent.
Progress conditions, the 4-hour phase clock and the walk's stall rule stay the time bounds.

## How spend is read

A new script, `scripts/adw-spend.py`, with three verbs: `estimate --units <n>`, `check --slug <slug> --units <n>` and
`base --write`. It reuses `adw_analyze`'s transcript reader and price table, so a run and the weekly report cannot disagree.

- `check` adds up this session and its subagents (`CLAUDE_CODE_SESSION_ID`), plus every earlier session of the same run. Their
  ids are kept in the run's folder under `adw-runs/<slug>/`, so a resumed run does not start again at zero.
- It prints one line: `ok <x>× expected`, `goal <x>×`, `limit <x>×`, or `unknown — <why>`.
- **It fails open.** `unknown` never stops a run. It prints one `note` line, so a broken check is seen.
- A model the price table does not know makes the result `unknown`. Counting it as free would hide the overrun.
- App walks run in their own session. The first version leaves them out and says so on the `cost` line. The baseline must leave them out too.

## Not in scope

- Choosing cheaper models or cutting reviews to stay under a goal. A run that saves by checking less is worse, not cheaper.
- A limit per day or per month, or across several runs.
- Runs outside `/adw:init` and `/adw:build`.

## Risks

- **A goal can push an agent to cut corners.** So the agent sees only the `check` line, and the text must say that a goal changes nothing in how it works.
- **The base drifts.** The median cost per unit rose 15% from the first half of this window to the second. The rolling base follows
  slow growth and hides it. The weekly report keeps its own trend for that.
- **Units differ in size.** Three-unit intents have the widest spread, up to 3.6×. That is why the goal only warns.

## Done when

1. `estimate`, `check` and `base` have tests: a resumed run, an unknown model, a missing or old base, and each side of 2× and 4×.
2. A replay of the 89 intents gives 9 past the goal and none past the limit, give or take what leaving out the walks changes.
3. The contract text is in `adw-core` (surface and report lines), `adw-init` (estimate) and `adw-build-loop` (check at a boundary),
   and design §4.8 and §5.1 record the change together, as §4.8 asks.
4. One real run prints its estimate, and its final cost is compared with it.

Judge after 8 weeks: how many runs passed the goal, and in how many the owner did something about it. If the owner never acts on
a goal, remove the goal and keep the estimate.

## Question for the owner

Q1: goal at 2× and limit at 4× expected? Default: yes.
