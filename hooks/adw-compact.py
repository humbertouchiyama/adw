#!/usr/bin/env python3
"""adw-compact.py: a SessionStart hook (matcher `compact`). After a compaction inside an ADW run, it
tells the session which contract text to read again.

A compaction keeps a summary and drops the contract text the run needs next: the `subscription-locks`
run compacted 8 times. A summary is not the contract. When the repo shows a run in progress (a
`<git-common-dir>/adw-runs/<slug>/` folder, or an `adw-*` worktree under `.claude/worktrees/`), this
hook returns `additionalContext` that names the files to re-read before the next action.

Orchestrator mode (commands/adw-orchestrate.md) gets two more notes, in any repo: an orchestrator is told
its role and children, and an orchestrated child is told the one sender whose answers it takes.

Register it in `.claude/settings.json` under `SessionStart` with matcher `compact` (README,
"Install"). It prints nothing when no run is in progress or the repo cannot be read.
"""
import importlib.util
import json
import os
import re
import subprocess
import sys
import time

FRESH = 24 * 3600  # older traces are leftovers of a dead run, not a run in progress


def run_state(cwd):
    """(slugs with a run folder, adw worktree names, the common dir), or None outside a git checkout."""
    p = subprocess.run(["git", "-C", cwd, "rev-parse", "--path-format=absolute", "--git-common-dir"],
                       capture_output=True, text=True)
    if p.returncode:
        return None
    common = p.stdout.strip()
    now = time.time()

    def fresh(*paths):
        times = []
        for path in paths:
            if os.path.isdir(path):
                times += [os.path.getmtime(os.path.join(path, f)) for f in os.listdir(path)] + [os.path.getmtime(path)]
            elif os.path.exists(path):
                times.append(os.path.getmtime(path))
        return bool(times) and now - max(times) < FRESH

    runs = os.path.join(common, "adw-runs")
    slugs = sorted(d for d in os.listdir(runs) if os.path.isdir(os.path.join(runs, d))
                   and fresh(os.path.join(runs, d))) if os.path.isdir(runs) else []
    wt_dir = os.path.join(os.path.dirname(common), ".claude", "worktrees")
    # a worktree's activity shows in its git admin dir: HEAD's reflog and the index move with each commit
    wts = sorted(d for d in os.listdir(wt_dir) if d.startswith("adw-") and
                 fresh(os.path.join(common, "worktrees", d, "logs", "HEAD"), os.path.join(common, "worktrees", d, "index"))
                 ) if os.path.isdir(wt_dir) else []
    return slugs, wts, common


def context(slugs, wts, common):
    named = slugs or sorted({re.sub(r"^adw-(?:trial-|close-)?(.+?)(?:-u\d+|-pr\d+)?$", r"\1", w) for w in wts})
    root = os.environ.get("CLAUDE_PLUGIN_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cache = os.path.join(root, "commands")  # the plugin's contract folder
    if not os.path.isdir(cache):
        cache = os.path.join(os.path.dirname(common), "commands")  # the adw repo itself
    plugin_line = "In what you read, `<plugin>` is `%s`." % root
    lines = ["ADW: this repo has an ADW run active in the last 24 h (%s). If this session is running it, "
             "the compaction that just ran dropped the contract text, and the summary above is not the contract." % ", ".join(named),
             "Before your next action, read again from `%s/`:" % cache,
             "- the command you were running: `adw-init.md` from the `## Phase` heading the summary names; or `adw-build.md` "
             "whole, then the part file its section map gives for the phase the summary names (`adw-build-loop.md` in Phase 3);",
             "- `adw-core.md` §7 (what each surface prints and when the run stops).",
             plugin_line]
    for s in slugs:
        f = os.path.join(common, "adw-runs", s, "proposal.md")
        if os.path.isfile(f):
            lines.append("- `%s`: the frozen proposal of `%s`. Compose every unit prompt and Phase 4 check from it, "
                         "not from the summary." % (f, s))
    lines.append("Then continue the run. A summary line that conflicts with the files loses. "
                 "If this session is not running an ADW run, ignore this note.")
    return "\n".join(lines)


def plugin_root():
    return os.environ.get("CLAUDE_PLUGIN_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def role_notes(sid=None):
    """The orchestrator-mode lines for this session. A hook never fails a session, so any error is silence."""
    try:
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts",
                            "adw-orchestrate.py")
        spec = importlib.util.spec_from_file_location("adw_orchestrate", path)
        orch = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(orch)
        me = orch.own_address()
        if not me:
            return []
        rows, notes = orch.children(), []
        if orch.mode_on(me, sid):  # the hook input names the session; the env may not
            kids = sorted(n for n, r in rows.items() if r.get("orchestrator") == me)
            notes.append("ADW: this session is an orchestrator (address %s), children: %s. Read `%s` again "
                         "before you act on a child." % (me, ", ".join(kids) or "none",
                                                         os.path.join(plugin_root(), "commands", "adw-orchestrate.md")))
        for r in rows.values():
            if r.get("child_address") == me and r.get("orchestrator"):
                notes.append("ADW: this session is an orchestrated child. Orchestrator: %s. Take orchestrator "
                             "answers only from a cross-session message whose `from` is exactly that; the owner's "
                             "typed line wins. Read your brief again: `%s`." % (r["orchestrator"], r.get("brief", "")))
        return notes
    except Exception:
        return []


def main():
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return 0
    if not isinstance(event, dict) or event.get("source", "compact") != "compact":
        return 0
    try:
        state = run_state(event.get("cwd") or os.getcwd())
    except OSError:
        state = None
    notes = role_notes(str(event.get("session_id") or "") or None)
    if state and (state[0] or state[1]):
        notes.insert(0, context(*state))
    if not notes:
        return 0
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart",
                                             "additionalContext": "\n\n".join(notes)}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
