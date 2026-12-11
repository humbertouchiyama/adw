## §5 — Gates, cheapest first

Run in the worktree. `<BASE>` is the caller's diff anchor.

| # | Command | Runs when | Notes |
|---|---|---|---|
| 1 | `python3 .claude/skills/reviewing-contract-prs/check-anchors.py <BASE> HEAD` | always | commit first: it reads the commit, not the tree |
| 2 | `python3 scripts/check-version-bump.py <BASE> HEAD` | always | commit first |
| 3 | `python3 -m unittest discover -s scripts -p 'test_*.py'` | always | a few minutes: give the Bash call `timeout: 600000` |

A spec's `verify:` first token is one of `python3` `bash` `grep` `git`.

## §6 — Layer map

Every diff obligates every §5 gate.

## §7 — Gate files — the tripwire list

```
.claude/skills/reviewing-contract-prs/check-anchors.py
scripts/check-version-bump.py
```

## §9 — CI coverage

`.github/workflows/checks.yml` runs the three §5 gates on every PR. Where this section and that file
disagree, the file wins.

## §11 — Trap domains

| Domain | Match |
|---|---|
| hooks | path prefix `hooks/` |
| merge | `adw-merge\|gh pr merge` |
