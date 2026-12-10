# Orchestrator mode Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans, task by task, tests first.

**Goal:** a dispatching session answers its children's approval surfaces under a script-checked policy,
escalates the rest, releases some merge holds, and closes finished panes.

**Architecture:** one new script, `scripts/adw-orchestrate.py`, holds the mode, the answer policy and the
pane duties. `adw-dispatch.py` records the orchestrator and places children in a `runs` tab. The merge gate
gets one new mode. The contract says who does what.

**Tech Stack:** Python 3 standard library, `unittest`, herdr CLI faked in tests.

**Spec:** `docs/specs/2026-12-10-adw-orchestrator-design.md`

## Global Constraints

- Public repo: no app names, no local user paths.
- Every refusal fails closed: unreadable input, unknown line or unclassified question means "owner".
- Exit codes: 0 ok, 1 bad state or input, 2 bad flag, 4 refused by policy, 6 `runs` tab full.
- Never merge into the production branch. Release only gate conditions 7, 8, 9.
- `version` becomes 2.4.0. PR body carries a `predicts` line.

## Changes to the spec, made while planning

- The older word "orchestrator" (the run's own session) is not renamed: 57 sites. adw-core §8 gets one line
  that tells the two apart.
- Condition 1 (merge flag) is not releasable: the gate cannot know who set it.

## Review Focus

- An answers file with a line the parser does not know must refuse, not skip.
- An `ask` question with no class must need the owner.
- `close` must never close a `blocked` pane or a child of another orchestrator.
- `launch` without `--orchestrator` must behave exactly as today.
- A released merge must still hold on money, protected paths, checks and the production branch.

## Tasks

- [ ] **1. Question classes.** `adw-gate.py`: `decided()` reads `ask`, `ask owner`, `ask knowledge` as ask.
  Test in `test_adw_gate.py`: both new forms give `wait 1 Q1 is ask`.
- [ ] **2. Released merge.** `adw-merge-gate.py merge --orchestrator --release 7,8,9 --cause "<text>"`.
  Other numbers or no cause: gate error. Every other condition runs. On merge, one PR comment names the
  released conditions and the cause. Tests in `test_adw_merge_gate.py`.
- [ ] **3. Mode and children.** `adw-orchestrate.py address|on|off|status|seen <name> <address>|adopt <name…>`.
  State: `orchestrators.jsonl`; ledger fields `orchestrator`, `child_address`. `adopt` refuses a child held by
  another live orchestrator and prints `adw orchestrator: <address>`.
- [ ] **4. Answers.** `answer <name> --round N --surface F --decide F --answers F`. Lines
  `Q<n>: <answer> | <source>` and `verb: <verb> | <source>`; source `owner "…"`, `repo <path>`, `default`.
  Verbs: `approve`, `specs only`, `re-cut "…"`, `merge hold`; owner only: `merge auto`, `ok`, `note "…"`.
  Writes `answers/<name>-<N>.md`, prints the message line and the child's address.
- [ ] **5. Pane duties.** `signal <name> --text T | --clear`, `close <name>`, `watch [--timeout S] [--ignore name]`.
- [ ] **6. Launch.** `adw-dispatch.py launch --orchestrator <address>`: ledger field, child opens in the `runs`
  tab of the caller's workspace (create it, then split to 2x2), exit 6 at four panes.
- [ ] **7. Compaction.** `adw-compact.py` re-injects the orchestrator's role, or a child's `Orchestrator:` line.
- [ ] **8. Contract.** New `commands/adw-orchestrate.md` and `skills/orchestrate/SKILL.md`; edit
  `adw-dispatch.md` (brief rules, §7), `adw-init.md` (decide prompt classes, `⚠ owner:` line), `adw-core.md`
  (§7 line, §8 note), `README.md`, `docs/repo-profile-EXAMPLE.md` (database folders are merge-protected),
  `plugin.json` 2.4.0.
- [ ] **9. Verify.** `python3 -m unittest discover -s scripts -p 'test_adw_*.py'`, `check-anchors.py`,
  `check-version-bump.py`, one live run of tasks 3 and 4 against a throwaway child.
