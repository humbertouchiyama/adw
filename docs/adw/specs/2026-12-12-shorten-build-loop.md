```yaml
unit: u1
intent: shorten-build-loop
depth: D2
packaging: independent
after: []
verify: python3 -c "import json,re,subprocess;p='commands/adw-build-loop.md';b=open(p,'rb').read();t=b.decode();o=subprocess.check_output(['git','show','d898c00:'+p]).decode();n=' '.join(t.split());L=open('docs/adw-build-loop-rules.md').read();q=re.findall('⟦(.+?)⟧',L);v=json.load(open('.claude-plugin/plugin.json'))['version'];F=r'(?ms)^[ \t]*\x60{3}.*?^[ \t]*\x60{3}[ \t]*(?=\n|\Z)';H=lambda s:[l for l in re.sub(F,'',s).split('\n') if re.match('#{1,6} ',l)];B=re.findall(F,o);E=[e for e in re.split('(?m)^(?=- |#)',L) if e.startswith('- R')];assert len(b)<106306 and tuple(map(int,v.split('.')))>(2,7,0) and q and all(' '.join(x.split()) in n for x in q);assert E and all(re.search('⟦.{15,}?⟧',e) for e in E);assert H(o)==H(t);assert B and all(f in t for f in B)"
merge: hold
```

# Shorten `commands/adw-build-loop.md`, keeping every rule

## Problem

The file is 106,306 bytes and 1,328 lines at `d898c00`. One Read call does not return all of it, and an
orchestrator re-reads it on every later turn. Much of it is why a rule exists, past incidents, counts and
PR numbers, mixed into the same sentences and paragraphs as the rules.

## Change

Move history and reasons out to `docs/00-design.md`, shorten rule sentences where the meaning cannot
move, and prove that no rule was lost. One file is shortened, in one PR.

**Size.** The target is under 60 KB (60,000 bytes). It will probably not be met: fenced blocks alone are
7,829 bytes and stay, and history markers cover only 10 to 20 KB. Never drop or weaken a rule to reach
it. Stop above it and say so in the PR body.

## Approaches

- Move history and reasons only, no rewording: safest, smallest cut.
- Move them and shorten rule sentences: chosen, by the owner's answer to Q2.
- Split the file: rejected. One file is shortened, the headings and section map would change, and a run
  would read the same bytes.

## Owner answers

- **Q1**: a short reason stays next to a rule only where an agent needs it to apply the rule. Incidents,
  counts and PR numbers all move to `docs/00-design.md`. The other long files follow the same line later.
- **Q2**: "yes, just make sure we don't lose quality". Rule sentences may be rewritten shorter. Commands
  and pasted briefs stay word for word. Where shortening a sentence risks its meaning, it stays as it is.

## What stays, what moves

- **Rule** (stays): any sentence or clause that says what an agent or a script does or must not do, when,
  with what value, what an output means, or that fixes a format, a name or a number. Exceptions,
  carve-outs, defaults and fallbacks are rules.
- **Reason** (moves): why. Q1 is the one case where it stays, in a few words. Test: without it, would an
  agent apply the rule wrongly or to the wrong case? "The restore replays a real commit" stays under
  "Commit first". "Why a driver" and "Wall-clock cannot tell…" move.
- **History** (moves): incidents, dates, run names, counts, percentages, version tags, PR numbers,
  retro and `design §10` pointers cited as evidence.
- A sentence that holds both keeps its rule and loses the rest.

## Must survive unchanged

- Frontmatter, every heading line, and every fenced block, byte for byte, indentation included.
- The double-quoted brief lines of §3.1, §3.4, §3.6 and §3.7 (c) (the brief to `adw-reader`), the bold
  driver question of §3.6 (`does the PR body's ## Screens list every screen … renders?`), the driver's
  return block, the evidence-block rows (fenced and inline), and the `## Smoke` / `## Screens` template.
  Scripts parse PR-body formats.
- "The owner's word on a base that moved" (quoted by `hooks/adw-guard.py` and `adw-core.md`), and the
  names "registry sync", "registry resolution" and "overlap test".
- Numbering cited from outside: §3 conditions 1-6, the merge-gate condition numbers 1-10, §3.7's steps
  0-5 and (a)-(f) with (c2), §3.8's step numbers as cited here.
- §3.1's gate-mode wait, from `**The gate-mode wait.**` to `### 3.2`: same order, not split.
  `commands/adw-init.md` pastes "both commands and the paragraph after them".
- §3's 4-hour single-phase ceiling (`review-core.md` §10 cites it).

## Out of scope

No rule changes, no other file shortened, no README change (the owner installs and types nothing new). A
contradiction or stale rule found on the way is listed in the PR body and left as it is. Step-by-step
guidance that current models may not need is listed for the owner and not cut.

## The rule list: `docs/adw-build-loop-rules.md`

It sits outside `docs/adw/**` on purpose: that path is the review's artifact exclusion. It is taken from
`git show d898c00:commands/adw-build-loop.md`. Format, one entry per rule:

```
- R001 · §3 · L27-31 — <the rule in one line, own words>
  ⟦<verbatim quote from the new file>⟧
- no-rule · L1-3 — frontmatter
```

- `L<a>-<b>` are line numbers in the old file. Every non-blank old line falls in a rule's range or in a
  `no-rule` range. A line that holds two rules appears in two entries.
- Each rule carries at least one quote from the **new** file between ⟦ ⟧. That quote is where the rule
  now lives, and it is what `verify` checks. The quote carries the obligation, not only the topic, and is
  at least 15 characters.
- One quote is on one physical line. `verify` does not see a quote that wraps: it would pass unchecked.
  The script in step 8 rejects that. The brackets appear nowhere else in the list file, its intro included.
- `verify` collapses whitespace on both sides, so a quote may run across wrapped lines of the new file,
  including lines of a code block joined by single spaces. It matches case and punctuation exactly.
  Backticks, square brackets, quotes and pipes inside a quote are fine. The old file holds no ⟦ or ⟧.
- A list, not a table: a table would need `|` escaped, which breaks the match.
- After its first commit the list only grows. A rule found missing is appended with the next id. No entry
  line is edited or removed. An entry that turns out to be no rule quotes the rule it explains.

`verify` proves that each rule entry has a quote, that each quote is in the new file, that headings and
fenced blocks match `d898c00`, that the file shrank and that the version rose. It does not prove that the
list is complete or that a reworded rule means the same. AC 2 to AC 5 cover that.

## Acceptance criteria

- **AC 1** `verify` exits 0.
- **AC 2** The script in step 8 exits 0 and prints `old lines not accounted for: []`. Its
  `quoted strings gone` holds nothing except the rhetorical question that starts
  `did the cheaper tier`.
- **AC 3** The rule list is committed before the first commit that changes `adw-build-loop.md`, and the
  `grep -vxFf` command of step 9 prints nothing.
- **AC 4** A fresh read-only agent that did not write the cut compared old and new in both directions,
  rule by rule, and its last pass ends `open: 0` (step 11). The PR body holds that pass's full output,
  with the head sha it compared, and `git diff <that sha> HEAD -- commands docs/00-design.md
  docs/adw-build-loop-rules.md` prints nothing. Exception: later edits that change no rule text of
  `adw-build-loop.md` (the AC 9 citation word in `commands/pr-ready.md`, review fixes to the list's intro).
- **AC 5** Every code span and number that step 8 prints as gone belonged only to moved history or a moved
  reason (read by the agent of step 11).
- **AC 6** `grep -nE '20[0-9]{2}-[0-9]{2}-[0-9]{2}|#[0-9]{3}|design §10|run-log|run-[0-9]|v2\.[0-9]|retro' commands/adw-build-loop.md`
  prints nothing, and the last pass of step 11 lists no leftover history or unneeded reason.
- **AC 7** `git diff --numstat d898c00 HEAD -- docs/00-design.md` shows 0 deletions; the addition is one
  entry at the end that opens "A new entry; nothing above is rewritten." and holds what left the file.
- **AC 8** The lines this PR adds to `docs/00-design.md` and the rule list name no consuming app, no run
  or screen of one, no local path and no personal detail (read `git diff d898c00 HEAD -- docs/`).
- **AC 9** Every citation of §3 or §3.x from another file still finds its content in that section (read by
  the agent of step 11), and all of "Must survive unchanged" holds (check 8 of step 11).
- **AC 10** The three repo checks of step 12 pass, `version` is `2.7.1`, and the PR changes only the four
  files below plus this spec, and the one word in `commands/pr-ready.md` that AC 9 needs.
- **AC 11** The PR body carries: bytes before and after, under or over 60,000 and why; the output AC 4
  and AC 12 name; the owner's list of possibly unneeded guidance (section, first words of the passage, why a
  current model may not need it); any defect left alone; and the `predicts` line of step 13.
- **AC 12** (merge trap domain, profile §11) Every sentence of §3.7 that matches `adw-merge|gh pr merge`
  keeps its obligation: the merge goes through the script only, `gh pr merge` is never typed or
  re-shaped, and there is no `--auto` and no `--delete-branch`. The step 11 report lists them, old against
  new, and the PR body holds that list.

## Implementation

Run in the unit's worktree, from its root. `<scratch>` is a directory from `mktemp -d`.

| # | File | Change and command |
|---|---|---|
| 1 | none | `git diff --quiet d898c00 HEAD -- commands/adw-build-loop.md` must exit 0. Otherwise the base moved under the file: stop `blocked`. |
| 2 | none | Read `commands/adw-build-loop.md` whole, in parts with `offset` and `limit`, to line 1328. |
| 3 | `docs/adw-build-loop-rules.md` (new) | Write every rule and every `no-rule` range in the format above, with no quotes yet and no ⟦ anywhere. Go section by section: §3, §3.1 … §3.8. Commit alone: `docs(rules): list the rules of adw-build-loop at d898c00`. |
| 4 | `commands/adw-build-loop.md` | Cut §3 and §3.1 by the "What stays, what moves" rules. Edit passage by passage; never rewrite the file whole. Note each removed passage, under its section, in `<scratch>/removed.md`. |
| 5 | same | The same for §3.2, §3.2a, §3.3 and §3.4. |
| 6 | same | The same for §3.5 and §3.6, then §3.7 and §3.8. Commit: `docs(build-loop): move history and reasons out`. |
| 7 | `docs/adw-build-loop-rules.md` | Add each rule's ⟦quote⟧ from the new file. A rule with nothing to quote was lost: put it back in the file. Commit: `docs(rules): where each rule lives now`. |
| 8 | none | Run the script below. Fix every assert and every unexpected item, then run it again. |
| 9 | none | Run the append-only check below the table. It prints nothing. |
| 10 | `docs/00-design.md`, `.claude-plugin/plugin.json` | Append at the end `### <date of the commit> — adw-build-loop keeps its rules; history and reasons move here (plugin version 2.7.1)`. It opens "A new entry; nothing above is rewritten.", then holds `removed.md` grouped by section, with app, run and screen names taken out. Where an earlier entry already records a fact, one pointer line. Set `version` from `2.7.0` to `2.7.1`. Commit. |
| 11 | as found | Dispatch the comparison below. Fix every item by editing the file (the list, append only) or the entry. Commit the fixes, then a new agent re-reads them (same brief; checks 1 to 6 on the fixed passages only, 7 to 9 whole). A rule still open after two re-reads gets its old rule clause back verbatim, without its history citation. Repeat steps 8 and 9. |
| 12 | none | `python3 .claude/skills/reviewing-contract-prs/check-anchors.py origin/main HEAD`, `python3 scripts/check-version-bump.py origin/main HEAD`, `python3 -m unittest discover -s scripts -p 'test_*.py'` (`timeout: 600000`), then `verify`. |
| 13 | none | Return for the PR body everything AC 11 names, with `predicts  none — text-only shortening of one contract file; its effect on a run's cost is too small for a run metric to separate from other changes`. |

The rule list and the design entry sit under `docs/`, which `check-anchors.py` reads. A `NEW` line from a
quote or a moved sentence is fixed by quoting another span, or by rewording the citation in the entry.

Step 8, not committed:

```bash
python3 - <<'EOF'
import re,subprocess
old=subprocess.check_output(['git','show','d898c00:commands/adw-build-loop.md']).decode()
new=open('commands/adw-build-loop.md',encoding='utf-8').read()
L=open('docs/adw-build-loop-rules.md',encoding='utf-8').read()
F=r'^[ \t]*```.*?^[ \t]*```[ \t]*$'
prose=lambda t:re.sub(F,'',t,flags=re.M|re.S)
flat=lambda t:' '.join(t.split())
heads=lambda t:[l for l in prose(t).split('\n') if re.match(r'#{1,6} ',l)]
assert heads(old)==heads(new),'headings changed'
assert not [f for f in re.findall(F,old,re.M|re.S) if f not in new],'code block changed'
E=re.findall(r'^- (R\d+) · [^·\n]+ · L(\d+)-(\d+) — (.*(?:\n(?!- |#).*)*)',L,re.M)
assert E and len(E)==len({e[0] for e in E})==len(re.findall(r'^- R',L,re.M)),'entry format or duplicate id'
assert all(re.search('⟦.{15,}?⟧',e[3]) for e in E),'entry without a quote'
assert L.count('⟦')==L.count('⟧')==len(re.findall('⟦(.+?)⟧',L)),'a quote wraps a line or is unpaired'
seen={i for a,b in [e[1:3] for e in E]+re.findall(r'^- no-rule · L(\d+)-(\d+)',L,re.M) for i in range(int(a),int(b)+1)}
print('old lines not accounted for:',[i for i,l in enumerate(old.split('\n'),1) if l.strip() and i not in seen])
def briefs(t):
    return [q for s in re.split(r'^(?=#{2,3} )',prose(t),flags=re.M) if s.startswith(('### 3.1 ','### 3.4 ','### 3.6 ','### 3.7 '))
            for q in flat(s).split('"')[1::2] if len(q)>=30]+re.findall(r'\*\*(does the PR body[^*]+)\*\*',flat(t))
print('quoted strings gone:',[q for q in briefs(old) if q not in flat(new)])
spans=lambda t:{s for p in prose(t).split('\n\n') for s in re.findall('`([^`]+)`',flat(p))}
nums=lambda t:set(re.findall(r'\d+(?:\.\d+)*',t))
print('code spans gone:',sorted(spans(old)-spans(new)))
print('numbers gone:',sorted(nums(old)-nums(new)))
EOF
```

Step 9:

```bash
C=$(git log --reverse --format=%h d898c00..HEAD -- docs/adw-build-loop-rules.md | head -1)
git show "${C}:docs/adw-build-loop-rules.md" | grep '^- R' | grep -vxFf docs/adw-build-loop-rules.md
```

Step 11: one `Agent` call, `subagent_type: adw:adw-reader`, `model: sonnet` (`adw-core` §8's Find row), with `review-core.md` §11's
brief floor pasted. Give it the worktree path, the report path `<scratch>/compare.md`, step 8's "gone"
lines, and this brief:

> Compare `git show d898c00:commands/adw-build-loop.md` (old) with `commands/adw-build-loop.md` (new).
> Read both whole, in parts, to the last line. The readers of this file execute it literally.
> (1) Old to new, rule by rule, without relying on `docs/adw-build-loop-rules.md`: is each rule still
> there with the same actor, trigger, condition, exception, default, value, order and strength?
> (2) New to old: does any sentence add, widen or narrow an obligation?
> (3) Is each rule you found in the rule list, and does its quote carry that rule?
> (4) Is each "gone" code span, number and quoted string only history or a reason? Did a removed reason
> leave a rule an agent can no longer apply correctly?
> (5) Is everything that left the file in the last entry of `docs/00-design.md`?
> (6) Search `commands/`, `hooks/`, `scripts/`, `.claude/skills/`, `README.md` and
> `docs/repo-profile-EXAMPLE.md` for citations of §3 and §3.x of the build contract: does each still
> find what it cites in that section?
> (7) List every incident, count of past events, percentage, run or app name and reason an agent does not
> need that is still in the new file.
> (8) Does each of these hold? Frontmatter, heading lines and fenced blocks are byte for byte the old
> ones. Word for word: the double-quoted briefs of §3.1, §3.4, §3.6 and §3.7 (c), §3.6's bold driver
> question, the driver's return block, the evidence-block rows (fenced and inline), the `## Smoke` /
> `## Screens` template. Present: "The owner's word on a base that moved", "registry sync", "registry
> resolution", "overlap test". Unchanged numbering: §3 conditions 1-6, merge-gate condition numbers 1-10,
> §3.7's steps 0-5 and (a)-(f) with (c2), §3.8's step numbers. §3.1's gate-mode wait, from
> `**The gate-mode wait.**` to `### 3.2`, is in the same order and not split. §3 keeps the 4-hour
> single-phase ceiling.
> (9) List, old against new, every sentence of §3.7 that matches `adw-merge|gh pr merge` or names `--auto`
> or `--delete-branch`. Does each keep its obligation: script-only merge, never a typed or re-shaped
> `gh pr merge`, no `--auto`, no `--delete-branch`?
> First line of the report: `head <git rev-parse HEAD>`. One line per defect, an item of (7) included:
> `LOST|WEAKENED|CHANGED|ADDED|UNLISTED|DANGLING|LEFTOVER|BROKEN · old L<n> · new L<n> · what`.
> End with `open: <count>` over those lines.
