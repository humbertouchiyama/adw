# A run knows what it spends: an estimate, a goal and a safe limit

Status: proposed, revised after a critical review and one follow-up check. The owner asked for the spec on 2026-12-27. Built in the same PR as this spec (plugin version 2.18.0).
Extends design §4.8, which leaves a token bound out "because nothing produces the number". Something now does.

## Intent

The owner asked whether runs should have a time or spending goal, and a safe limit. A run should say what it will cost before the
owner approves it, warn once when it costs much more, and start no new unit once it is far past that.

## What past runs show

Priced from the transcripts with the analyser's reader and the prices published on 2026-12-27. This repo is public, so only ratios
are here. Units were counted from PR titles and branches.

The sample is 89 intents of the two app repos that started on or after 2026-11-03 and had a merge by 2026-12-27. Left out: 11
with no main session, 3 with no session, 6 that started earlier and 2 with no merge.

- **Cost follows the number of units.** Median cost per unit, against the overall median: 0.88 for one-unit intents, 0.94 for 2-3
  units, 1.18 for 4-9, 1.48 for 10 or more. The dearest intent had 48 units and cost 1.33 per unit.
- **Few runs go far off.** Against "units × median cost per unit":

| Line | Intents past it | Share of all spend that lies past it |
|---|---|---|
| 1.5× | 20 of 89 | 11.2% |
| 2× | 7 of 89 | 3.9% |
| 3× | 2 of 89 | 0.7% |
| 4× | 0 of 89 | 0% |

This table was made before the build, with an older counting rule and the weekly report's attribution. The shipped rule gives 88 intents, of
which 20, 8, 2 and 0 end past the four lines.

- **The runs left out matter for the limit.** Three of the six early ones reached 3.5×, 3.9× and 4.0×. The two unmerged ones
  reached 1.6× and 1.7×. So 4× is the edge of what has happened, not far beyond it.
- **A limit saves little money.** The dearest 9 intents are 54% of the spend, mostly because they are big. The estimate, shown before
  approval, is the part that can change the bill. The goal gives an early warning. The limit is insurance.

## Decisions

### 1. The estimate, on the approval surface

`expected = units × base`. One line above the unit cut: `cost    about $<n> at API prices (8 of 10 runs: $<lo>–$<hi>) · <u> units · walks not included`. The
range is the 10th and 90th percentile, about sevenfold apart. It prints again after a re-cut.

`base` is the median cost per unit over the last 8 weeks. The weekly analysis writes it to `~/.claude/adw-dispatch/spend-base.json`, on
the owner's machine only, with its date, its count and the price table's date. There is no line, no goal and no limit when the file is missing or does not cover the repo
(`off`, and nothing is printed), and the same with one `note` line on the run report that says why (`unknown`), when: it holds fewer than 20 intents, it is older than 60 days, or its price date differs from the script's.

### 2. The goal: 2× expected by now, a warning

`expected by now = base × (30% of every unit + 70% of the units started)`. When all have started, that is units × base. The first version
compared with the whole intent, so in a two-unit chain the first unit had to cost 8× a normal one before the limit could fire. The 30% is
planning, which is paid before the units. Replayed at each PR of the 52 intents with more than one unit: with 30%, no healthy run passes 2×
early; with 15%, 3 do; with 0%, 9 do, and 5 of them would have been stopped at 4×.

It fires once per intent and changes nothing: the run goes on. The main session checks it before a unit starts, when a review driver
returns, and in Phase 5 before the run report. So a one-unit run gets it too, though late. A plain run calls PushNotification and prints one `note` line in the run
report. A dispatched child prints the `note` line only, so its orchestrator needs no new message type.

### 3. The safe limit: 4× expected by now, no new unit

Only the check before a unit's build starts can hold a run, and never before the first unit of the intent. Past the limit, that unit and the ones after it do not
start. Nothing already started is cut:

| State when the check says `limit` | What happens |
|---|---|
| A unit is being built, verified or reviewed | It finishes by the normal rules, review cycles included |
| Its sub-PR ends `ready`, or `blocked` and carried | It merges by adw-build §3.7, as today |
| Units not started | They stay `unbuilt`. A chain with such a unit halts there, with no Phase 4 and no final PR. A chain whose units all merged still runs Phase 4. Independent PRs end by §3.7 |
| Every unit already built | The limit does nothing. Phase 4 runs, final PR included |

The run report's `Next:` asks one numbered question: go on, or stop here? Default: stop here. "Go on" allows 2× expected more than is
spent at that moment (a run stopped at 7× would otherwise stop again at once) and continues at the first unbuilt unit. Only the owner answers it.
When a chain halted, the question says that its finished units are not on the base branch yet and were not walked, and the last merged sub-PR's body gets the
unbuilt units and the limit line, so the record outlives the terminal.

**What this does not stop:** a one-unit run, a last unit that loops, and units already started in parallel. Those get the goal's warning, and design §4.8's progress
conditions still bound them. A check inside the review driver was considered and left out: it would cut the verify and review of work already
paid for, which is what the old 45-minute clock did.

### 4. Time gets no limit

Time is already reported (`⏱`). Design §4.8 records why a run-level clock failed: it cannot tell a slow gate from a stuck agent.
Progress conditions, the 4-hour phase clock and the walk's own limits stay the time bounds.

## How spend is read

A new script, `scripts/adw-spend.py`, with five verbs: `estimate --units <n>`, `start --slug <slug> --t0 <stamp> --built <n>`,
`check --slug <slug> --units <n> --started <k> [--before-unit | --end]`, `raise --slug <slug> --units <n> --started <k>` and `base --reports <dir>`.
It uses `adw_analyze`'s transcript reader and price table. The weekly report attributes subagents in its own way, so its
totals can differ a little; the prices cannot.

- **What counts.** The run's main sessions and their subagents, each from the moment that run started in it (its T0), not from the
  start of the session. `base` counts past intents from the same point. It cannot see where a past run's report was, so it also counts what followed in that session.
- **`start` records the session and its T0.** `/adw:init` calls it when the owner's answer freezes the cut, with the run's own T0, and every build calls
  it again: a session already recorded keeps its first T0. The count ends at the run's report (`--end`), or when another intent starts in the same session, so later talk in it is not charged to the run. `check` with no `start` row for this session is `unknown`.
- **Units.** For `check`, `<n>` is every unit of the intent, merged ones included, because an extended intent keeps its earlier spend. Units that already had a PR when
  the state file is made were never recorded, so `start` stores how many (`--built`) and they are left out. For
  `estimate`, it is only the units on the surface. `base` counts an intent's distinct unit ids in its PR titles and branches, at least 1.
- **App walks are left out of both.** A walk in its own pane runs in its own session, which never calls `/adw:init` or `/adw:build`. The `cost` line says
  `walks not included`. The figures above may include some walks.
- **Where the state lives.** `~/.claude/adw-dispatch/spend/<repo>--<slug>.json`: session ids with their T0, the raised limit, the units built before, and whether the goal
  and the limit fired (a compaction must not lose the question). Not in `adw-runs/<slug>/`: Phase 5 and init's stopping exit delete that folder before the owner can answer. `base` deletes state
  files older than 60 days.
- **Output.** One line: `ok`, `goal` or `limit`, then the ratio and the amounts; or `off — <why>`, or `unknown — <why>`. `goal` prints once per intent. `limit` prints
  only with `--before-unit`, and again with `--end` when it stopped a unit.
- **It fails open.** `unknown` never stops a run. It prints one `note` line, so a broken check is seen.
- **A model without its own price is `unknown`.** The report's `price_of` matches by prefix, so a new version takes an older
  one's price. The check needs the exact version (a date suffix is allowed).

## Build order

All four are in one PR, at the owner's word.

1. **Fix the price table.** It had no row for the 5.6 models or Fable 5.2, and its Sonnet 5.5 cache-read price was twice the published
   one. The weekly report was wrong by the same amount. It now also counts messages priced by an older version's row.
2. The script, its tests, and `base` in the weekly analysis.
3. The estimate line.
4. The goal and the limit.

## Not in scope

- Choosing cheaper models or cutting reviews to stay under a goal. A run that saves by checking less is worse, not cheaper.
- A limit per day or per month, or across several runs.
- Runs outside `/adw:init` and `/adw:build`.

## Risks

- **A goal can push an agent to cut corners.** The text must say that a goal changes nothing in how the agent works.
- **The base drifts.** The median cost per unit rose 11% from the earlier 44 intents to the later 45. A rolling base follows slow
  growth and hides it. The weekly report keeps its own trend for that.
- **Units differ in size.** Intents of 2-3 units have the widest spread, up to 3.9×. Big intents cost more per unit, so the
  estimate is low for them.

## Done when

1. Tests cover: a resumed run, an extended intent, a session with no `start` row, a second run in the same session, an unknown model, each reason for having no base, a raised limit, and each side
   of 2× and 4×.
2. A replay of the sample, with a fixed base over the whole window and walks left out, is recorded in the build PR as ratios (done: of 88 intents, 8 pass 2×, 2 pass 3×, none passes 4×; and the mid-run replay in decision 2). If more than
   1 in 10 pass the goal, or any of the 89 passes the limit, the owner picks the lines again.
3. The contract text is in `adw-core` (approval surface, run report, and the spend limit among §7's stops that wait for the owner),
   `adw-init` (estimate, `start`), `adw-build-start` (`start`), `adw-build-loop` (the checks), `adw-build-close` (the last goal check and the
   `Next:` question) and `adw-orchestrate` §4 (a spend limit is the
   owner's). Design §4.8 and §5.1 change in the same PR, as §4.8 asks.
4. One real run prints its estimate, and its final cost is compared with it.

Judge after 8 weeks: how many runs passed the goal, and in how many the owner did something about it. If the owner never acts on a
goal, remove the goal and keep the estimate.

## The lines

Goal at 2× and limit at 4× expected. The owner said to build it on 2026-12-27; both are constants at the top of `scripts/adw-spend.py`.
