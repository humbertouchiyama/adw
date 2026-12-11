# Repo profile: adw

The values of this repo for the `/adw:*` commands. This repo holds the ADW contract itself, so a
change here reaches every repo that uses the plugin.

## §1 — What this repo is

| Area | Holds |
|---|---|
| `commands/` | the prose contract that agents execute literally |
| `scripts/` | Python tools and their tests |
| `hooks/` · `agents/` · `.claude-plugin/` | what the plugin installs |
| `.claude/skills/reviewing-contract-prs/` | the review of this repo |
| `docs/` | design notes and the example profile |

`README.md` ("Changing the contract") binds every PR that touches `commands/` or `scripts/`: `predicts`
lines in the body, and a version bump when a shipped file changes.

## §2 — Paths

| Role | Value |
|---|---|
| **specs dir** | `docs/adw/specs/` |
| **plans dir** | `docs/adw/plans/` |
| **artifact exclusion pathspec** | `':!docs/adw/**'` |
| **ADW design doc** | `<plugin>/docs/00-design.md` |
| **source roots** | `commands/` `scripts/` `hooks/` `agents/` `.claude-plugin/` `.claude/skills/` `.github/` |
| **code extensions** | `.md` `.py` `.sh` `.json` `.yml` |
| **non-code paths** (a commit confined to these is not production code) | `docs/` `README.md` |
| **standards docs** | `README.md` |

A `.md` file under `commands/` or `.claude/skills/` is production code. Where a command excludes
`*.md` or `.claude/` as non-code, use the **non-code paths** row above instead.

## §3 — Branches

| Role | Value |
|---|---|
| **default base** | `main` |
| **merge convention** | squash |
| **auto-merge default** | `off` |
| **merge-protected paths** | `**` |

The owner merges every PR here. Nothing merges by itself.

## §4 — Worktree provisioning — before any gate

None. The gates need `git` and `python3` only. The repo is public: put no app name and no local path
in a file or a PR.

## §8 — Blast-radius paths

`hooks/**` · `.claude-plugin/**` · `.github/workflows/**` · `.claude/adw/profile/**`

## §10 — Environment faults — abort, never consume a cycle

- A push that changes a file under `.github/workflows/` is refused when the token has no `workflow`
  scope. The owner pushes it.
- `git@github.com: Permission denied (publickey)` from a tool shell: use the HTTPS remote or `gh`.

## §12 — Running a single test

`python3 -m unittest discover -s scripts -p 'test_<name>.py'`

## §16 — Project rules

`README.md`, "Changing the contract".

## §17 — Doc routing

A change of a decision goes to `docs/00-design.md`. A change of what the owner installs or types goes
to `README.md`.

## §18 — Disposable state

None.
