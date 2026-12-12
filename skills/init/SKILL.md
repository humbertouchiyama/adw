---
name: init
description: "ADW entry point: intent (or a Trello/Linear card ref) → triage → human-approved unit cut → per-unit specs/plans → builds them. `approve` at the gate runs /adw:build in the same session; `specs only` stops after the specs. Usage: /adw:init [--hold] [--followup <slug>] [--design <path-or-url>] [--force-closed] <intent | card ref>"
argument-hint: "[--hold] [--followup <slug>] [--design <path-or-url>] [--force-closed] <intent | card ref>"
---

# /adw:init: entry

Plugin identity (run by this skill when it loaded; print nothing for it yourself):

!`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/adw-contract.py"`

The repo's profile files (`<profile>`, adw-core §9):

!`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/adw_profile.py" list 2>&1 | sed '/^\//s/^/profile /'`

`<plugin>` below is the `plugin-root` path above. The contract for this command is in the plugin, not
in this repo.

1. Read `<plugin>/commands/adw-init.md` **in full** before doing anything else. One Read
   call can stop before the end of a long file: when it says the view is partial, Read on from the next
   line to the last. This holds for every contract file. That file is the
   contract; this one only points at it and binds nothing. Reading a summary of it, or acting on what
   you remember of it, is the one failure this design cannot detect.
2. While reading it: every `repo-profile §N` resolves to the profile files above (`<profile>`) in THIS repo, every
   `design §N` to `<plugin>/docs/00-design.md`, and `CONTRACT_SHA` is the `contract` line above (when that line did not expand, take `<plugin>` from the `ADW plugin root` line the SessionStart hook put in this session's context and run `python3 "<plugin>/scripts/adw-contract.py" sha`).
3. No line above starts with `profile /`, and an `adw_profile:` message stands in its place: this repo has no profile. Print `⚠ no repo profile: add `.claude/adw/profile/` (README, "The profile layout")` and stop.
4. When the session context carries a line that starts `⚠ ADW plugin`, the run report carries it as it
   is (adw-core §9).

Never edit anything under `<plugin>`: a change the contract needs is a PR to the `adw` repo.

Input: `$ARGUMENTS`
