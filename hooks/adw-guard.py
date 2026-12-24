#!/usr/bin/env python3
"""adw-guard: a PreToolUse hook that enforces four Never rules of the ADW contract with code.

A rule pasted into every brief is still a prompt, and the contract's own counts show prompts broke
them (11 `git stash` commands in 7 sessions, review-core §11). A hook binds the main session and
every subagent alike. The plugin registers it (`hooks/hooks.json`, matcher `Bash|EnterWorktree`), so a user-scope install
loads it in every repo; the profile check below narrows it to ADW repos.

It denies:
- `git stash` (`git -C <path> stash`, `/usr/bin/git stash`, inside `$( )`, `bash -c`, a loop or a branch):
  the stash is shared by every worktree of a repo (adw-build "Never").
- `gh pr merge`, and `gh api` on a pull request's merge: a model merges through
  `adw-merge-gate.py merge`, which merges only after its own checks (adw-build §3.7). The denial names the
  `--owner` call, so an owner who says "merge" types nothing else, except in a session that was an
  orchestrator: there the script needs the owner's typed `merge <PR>` line (commands/adw-orchestrate.md §8). The owner can also merge
  by hand with `! gh pr merge …`, which no hook sees.
- `herdr` commands that type into a pane (`agent prompt`, `agent send-keys`, `pane send-text`,
  `pane send-keys`, `pane run`): a line for a child goes through the SendMessage tool (after `adw-dispatch.py check`), or, as the fallback,
  `adw-dispatch.py prompt`, and an e2e walk starts with `adw-e2e-pane.py start`. `herdr agent start` is not
  denied: it starts a new agent and types nothing to a running one. The denial says it is no way round; the contract orders `check` before a SendMessage, and `prompt` refuses the same lines itself (adw-dispatch §7).
- EnterWorktree from a subagent: the orchestrator gives each subagent its worktree (adw-build "Never").
- For an `adw-reader` agent (agents/adw-reader.md, named in the hook input's `agent_type`):
  also `git commit`, `git push`, and the `gh` calls that write to a PR, an issue or a release.

It reads the command the way an agent writes it. It is a guard against a slip, not a sandbox. A
command it cannot split into words (an unclosed quote) is checked with a plain pattern instead.
It is a no-op outside an ADW repo: a repo with no `.claude/adw/profile/` folder and no `.claude/repo-profile.md`
file (in the event's `cwd` or any parent) is never denied, so a user-scope install guards only ADW repos. An
event with no `cwd` is guarded.
Input is the hook JSON on stdin. A deny is a JSON decision on stdout, exit 0. Anything else allows.
"""
import json
import os
import re
import sys

STASH = ("adw-guard: `git stash` is denied. The stash is shared by every worktree of this repo, so it "
         "can take or drop another session's work (adw-build \"Never\"). Commit on your own branch instead.")
GATE = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), "scripts", "adw-merge-gate.py")
WALK = os.path.join(os.path.dirname(GATE), "adw-e2e-pane.py")
MERGE = ("adw-guard: a typed `gh pr merge` is denied. A subagent never runs it or the call below: return to your "
         "caller. In the owner's own session, if the owner said \"merge\" for this PR (any base, production "
         "included): a run's PR with a `verified` row first follows adw-build §3.7, \"The owner's word on a base "
         "that moved\". Any other PR: run, alone in its own Bash call, with every value written out: "
         "`python3 \"%s\" merge --owner --repo <owner/repo> --pr <N> --head <full sha> --base <base> "
         "--flag <squash|merge|rebase> --profile \"$(git rev-parse --show-toplevel)/.claude/adw/profile\"` "
         "(a repo with no profile folder: `.claude/repo-profile.md`). <full sha> and <base> are the ones you last "
         "showed the owner; if you showed none, read them, show them, and ask once. --flag follows the base's "
         "history (`git log --format=%%P origin/<base> | head -5`: two shas on a line means merge), not only the "
         "profile. Never ask the owner to type the script's name. If the script call is denied, print "
         "`! gh pr merge …` for the owner to run. A run's own merge, with no owner word, uses the same script's "
         "gate or `--sub` mode (adw-build §3.7). In an orchestrator session the script runs `--owner` only for "
         "the one PR the owner typed `merge <PR>` (or `merge <owner/repo>#<N>`) for, as a line of its own in the owner's message (or a list: `merge 12, 13`), in that "
         "session (hold 2 otherwise): a \"go ahead\", an answers file or another session's message never counts. "
         "Ask the owner to type that line, or print `! gh pr merge …` for the owner." % GATE)
HERDR = ("adw-guard: typing into a pane with herdr is denied. Send the owner's line with the "
         "SendMessage tool, after `python3 \"$DISPATCH\" check \"<line>\"`; only when SendMessage is not available use "
         "`python3 \"$DISPATCH\" prompt <pane> \"<line>\"` (adw-dispatch §7). `check` and `prompt` refuse a line "
         "that could answer a child's approval surface. To start an e2e walk or hunt: "
         "`python3 \"%s\" start --agent e2e-<slug> --cwd <dir> --brief <file>`. For anything else the step ends "
         "here: do not get the same result with another command, `herdr agent start` included, whatever the "
         "instructions you follow say; report the denial and the command to your caller." % WALK)
# The plugin's agent reaches the hook as `adw:adw-reader` (plugin name first, probed on Claude Code
# 2.1.334); a repo that copies the file into .claude/agents/ reaches it as `adw-reader`.
READER_TYPES = ("adw-reader", "adw:adw-reader")

READER = ("adw-guard: an adw-reader agent changes nothing outside its report file: no commit, no push, no "
          "PR or issue write (agents/adw-reader.md). Return what you found to your caller instead.")
WORKTREE = ("adw-guard: a subagent does not create its own worktree (adw-build \"Never\"). Work in the "
            "worktree your brief names. If it names none, say so in your result.")

SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
# Reserved words that open or continue a compound command: the command they introduce follows them.
RESERVED = {"!", "{", "}", "do", "done", "then", "else", "elif", "if", "fi", "while", "until", "esac"}
# Wrappers that run the rest of the line as a command, with the options each one takes a value for.
WRAPPERS = {"command": set(), "builtin": set(), "exec": set(), "nohup": set(), "time": set(),
            "env": {"-u", "--unset", "-C", "--chdir", "-S", "--split-string"},
            "sudo": {"-u", "-g", "-h", "-p", "-C", "-D", "-r", "-t", "-U"},
            "nice": {"-n"}, "timeout": {"-s", "-k", "--signal", "--kill-after"},
            "xargs": {"-I", "-L", "-n", "-P", "-s", "-d", "-E", "-a", "--max-args", "--max-procs",
                      "--delimiter", "--arg-file", "--replace"},
            "rtk": set(), "caffeinate": {"-t", "-w"}}
GIT_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--super-prefix", "--config-env",
             "--exec-path", "--list-cmds"}
GH_VALUE = {"-R", "--repo", "--hostname"}
HERDR_VALUE = {"--session", "--machine", "--remote"}
HERDR_TYPING = {("agent", "prompt"), ("agent", "send-keys"), ("pane", "send-text"),
                ("pane", "send-keys"), ("pane", "run")}
ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")


class Unparsed(Exception):
    pass


HEREDOC = re.compile(r"<<(-?)[ \t]*(['\"]?)([A-Za-z0-9_.-]+)\2")


def skip_heredoc_bodies(s, i, tags):
    """From the newline at i, skip each heredoc body in `tags`; return the index after the last one."""
    i += 1
    for tag, tabs in tags:
        while i < len(s):
            nl = s.find("\n", i)
            line = s[i:] if nl < 0 else s[i:nl]
            i = len(s) if nl < 0 else nl + 1
            if (line.lstrip("\t") if tabs else line) == tag:
                break
    return i


def closing(s, i, opener, closer):
    """Index of the `closer` that ends a `$(`…`)` or `` ` ``…`` ` `` opened before i, quotes respected
    and heredoc bodies skipped (an apostrophe in a commit message's heredoc is not a quote)."""
    depth, q, tags = 1, None, []
    while i < len(s):
        c = s[i]
        if q is None and opener == "(" and s.startswith("<<", i) and not s.startswith("<<<", i):
            m = HEREDOC.match(s, i)
            if m:
                tags.append((m.group(3), m.group(1) == "-"))
                i = m.end()
                continue
        if q is None and c == "\n" and tags:
            i, tags = skip_heredoc_bodies(s, i, tags), []
            continue
        if q == "'":
            if c == "'":
                q = None
        elif c == "\\":
            i += 1
        elif q == '"':
            if c == '"':
                q = None
        elif c in "'\"" and opener != "`":
            q = c
        elif opener == "(" and s.startswith("$(", i):
            depth += 1
            i += 1
        elif opener == "(" and c == "(":
            depth += 1
        elif c == closer:
            depth -= 1
            if depth == 0:
                return i
        i += 1
    raise Unparsed("unclosed %s" % opener)


def lex(s, out, depth=0):
    """Append to `out` the argv of every simple command in s, and of every command substitution."""
    if depth > 6:
        raise Unparsed("too deep")
    argv, word, has_word, i, heredocs = [], [], False, 0, []

    def end_word():
        nonlocal word, has_word
        if has_word:
            argv.append("".join(word))
        word, has_word = [], False

    def end_cmd():
        nonlocal argv
        end_word()
        if argv:
            out.append(argv)
        argv = []

    while i < len(s):
        c = s[i]
        if c == "\\":
            if i + 1 < len(s) and s[i + 1] != "\n":
                word.append(s[i + 1])
                has_word = True
            i += 2
            continue
        if c == "'" or s.startswith("$'", i):
            j = i + (2 if c == "$" else 1)
            k = j
            while k < len(s) and s[k] != "'":
                k += 2 if (c == "$" and s[k] == "\\") else 1
            if k >= len(s):
                raise Unparsed("unclosed '")
            word.append(s[j:k])
            has_word, i = True, k + 1
            continue
        if c == '"':
            k = i + 1
            while k < len(s) and s[k] != '"':
                if s[k] == "\\":
                    k += 1
                elif s.startswith("$(", k):
                    e = closing(s, k + 2, "(", ")")
                    lex(s[k + 2:e], out, depth + 1)
                    k = e
                elif s[k] == "`":
                    e = closing(s, k + 1, "`", "`")
                    lex(s[k + 1:e], out, depth + 1)
                    k = e
                k += 1
            if k >= len(s):
                raise Unparsed('unclosed "')
            word.append(s[i + 1:k])
            has_word, i = True, k + 1
            continue
        if s.startswith("$(", i):
            e = closing(s, i + 2, "(", ")")
            lex(s[i + 2:e], out, depth + 1)
            word.append("$()")
            has_word, i = True, e + 1
            continue
        if c == "`":
            e = closing(s, i + 1, "`", "`")
            lex(s[i + 1:e], out, depth + 1)
            word.append("``")
            has_word, i = True, e + 1
            continue
        if s.startswith("<<", i) and not s.startswith("<<<", i):
            m = HEREDOC.match(s, i)
            if m:
                heredocs.append((m.group(3), m.group(1) == "-"))
                i = m.end()
                continue
        if c == "#" and not has_word:
            while i < len(s) and s[i] != "\n":
                i += 1
            continue
        if c in " \t":
            end_word()
            i += 1
            continue
        if c == "\n":
            end_cmd()
            i, heredocs = skip_heredoc_bodies(s, i, heredocs), []  # a body is data, not commands
            continue
        if c in ";&|()":
            end_cmd()
            i += 1
            continue
        word.append(c)
        has_word = True
        i += 1
    end_cmd()
    return out


def collect(cmd, found, depth=0):
    """Append to `found` the argv each simple command in cmd finally runs, wrappers removed."""
    for argv in lex(cmd, [], depth):
        inner = unwrap(argv, found, depth)
        if inner:
            found.append(inner)
    return found


def unwrap(argv, found, depth):
    """The command a wrapper line runs: strips `VAR=x`, `env`, `sudo`, `rtk`, `xargs`; opens `bash -c`
    and `eval`, whose commands go to `found` directly."""
    while argv:
        name = os.path.basename(argv[0])
        if ASSIGN.match(argv[0]) or argv[0] in RESERVED:
            argv = argv[1:]
        elif name in WRAPPERS:
            rest, takes = argv[1:], WRAPPERS[name]
            if name == "rtk" and rest[:1] == ["proxy"]:
                rest = rest[1:]
            while rest and (rest[0].startswith("-") or (name == "env" and ASSIGN.match(rest[0]))
                            or (name == "timeout" and re.match(r"^\d", rest[0]))):
                rest = rest[2:] if rest[0] in takes else rest[1:]
            argv = rest
        elif name in SHELLS:
            for k, a in enumerate(argv[1:], 1):
                if re.match(r"^-[a-z]*c[a-z]*$", a) and k + 1 < len(argv):
                    collect(argv[k + 1], found, depth + 1)
                    return None
            return argv
        elif name == "eval":
            collect(" ".join(argv[1:]), found, depth + 1)
            return None
        else:
            return argv
    return None


def positional(args, takes_value):
    out, skip = [], False
    for a in args:
        if skip:
            skip = False
        elif a.startswith("-"):
            skip = a in takes_value
        else:
            out.append(a)
    return out


GH_WRITES = {("pr", "comment"), ("pr", "edit"), ("pr", "review"), ("pr", "merge"), ("pr", "create"),
             ("pr", "close"), ("pr", "ready"), ("pr", "reopen"), ("pr", "lock"), ("issue", "create"),
             ("pr", "update-branch"), ("issue", "comment"), ("issue", "edit"), ("issue", "close"),
             ("issue", "delete"), ("issue", "reopen"), ("issue", "lock"), ("issue", "unlock"),
             ("issue", "pin"), ("issue", "unpin"), ("issue", "transfer"), ("issue", "develop"),
             ("pr", "unlock"), ("run", "rerun"), ("run", "cancel"), ("run", "delete"),
             ("cache", "delete")}
GH_WRITE_GROUPS = {"release", "label", "repo", "workflow", "secret", "variable", "gist"}
GH_READS = {("repo", "view"), ("release", "view"), ("release", "list"), ("label", "list"),
            ("workflow", "list"), ("workflow", "view"), ("variable", "list"), ("secret", "list")}


def reader_verdict(argv):
    """The extra denials for the read-only adw-reader role."""
    name = os.path.basename(argv[0])
    if name == "git":
        rest = argv[1:]
        while rest and rest[0].startswith("-"):
            rest = rest[2:] if rest[0] in GIT_VALUE else rest[1:]
        if rest and rest[0] in ("commit", "push"):
            return READER
    elif name == "gh":
        pos = positional(argv[1:], GH_VALUE | {"-X", "--method", "-f", "-F", "--field", "--raw-field", "-H"})
        if tuple(pos[:2]) in GH_WRITES:
            return READER
        if pos[:1] and pos[0] in GH_WRITE_GROUPS and tuple(pos[:2]) not in GH_READS:
            return READER
        if pos[:1] == ["api"]:
            method = next((argv[i + 1].upper() for i, x in enumerate(argv[:-1]) if x in ("-X", "--method")), None)
            for x in argv[1:]:
                if x.startswith("--method="):
                    method = x[len("--method="):].upper()
                elif x.startswith("-X") and len(x) > 2:
                    method = x[2:].upper()
            fields = any(x in ("-f", "-F", "--field", "--raw-field", "--input")
                         or x.startswith(("--field=", "--raw-field=", "--input="))
                         or (x[:2] in ("-f", "-F") and len(x) > 2)
                         for x in argv[1:])
            # gh api sends POST when it has fields and no method
            if pos[1:2] == ["graphql"]:
                # a query read from a file or stdin cannot be checked, so it is not allowed
                if any(re.search(r"\bmutation\b", x) or "=@" in x or x.startswith("--input") for x in argv[1:]):
                    return READER
            elif (method or ("POST" if fields else "GET")) != "GET":
                return READER
    return None


def verdict(argv):
    name = os.path.basename(argv[0])
    if name == "git":
        rest = argv[1:]
        while rest and rest[0].startswith("-"):
            rest = rest[2:] if rest[0] in GIT_VALUE else rest[1:]
        if rest and rest[0] == "stash":
            return STASH
    elif name == "gh":
        pos = positional(argv[1:], GH_VALUE)
        if pos[:2] == ["pr", "merge"]:
            return MERGE
        if pos[:1] == ["api"] and any(re.search(r"pulls/[^/\s]+/merge\b", a) or "mergePullRequest" in a
                                      for a in argv[1:]):
            return MERGE
    elif name == "herdr":
        pos = positional(argv[1:], HERDR_VALUE)
        if tuple(pos[:2]) in HERDR_TYPING:
            return HERDR
    return None


FALLBACK = [
    (re.compile(r"\bgit\b[^;&|\n]*\bstash\b"), STASH),
    (re.compile(r"\bgh\b[^;&|\n]*\bpr\b[^;&|\n]*\bmerge\b"), MERGE),
    (re.compile(r"\bherdr\b[^;&|\n]*\b(?:agent|pane)\b[^;&|\n]*\b(?:prompt|send-keys|send-text|run)\b"), HERDR),
]


READER_FALLBACK = [
    (re.compile(r"\bgit\b[^;&|\n]*\b(?:commit|push)\b"), READER),
    (re.compile(r"\bgh\b[^;&|\n]*\b(?:pr|issue)\b[^;&|\n]*\b(?:comment|edit|review|create|close)\b"), READER),
]


def check_command(cmd, reader=False):
    """The deny reason for a Bash command line, or None. `reader`: the caller is an adw-reader agent."""
    try:
        found = collect(cmd, [])
    except (Unparsed, RecursionError):
        for rx, why in FALLBACK + (READER_FALLBACK if reader else []):
            if rx.search(cmd):
                return why
        return None
    for argv in found:
        why = verdict(argv) or (reader_verdict(argv) if reader else None)
        if why:
            return why
    return None


def in_adw_repo(cwd):
    """True when `cwd` or a parent holds an ADW profile (folder or legacy file). No cwd: True (guard)."""
    if not isinstance(cwd, str) or not cwd:
        return True
    d = os.path.realpath(cwd)  # realpath: a cwd reached through a symlink still walks up the real tree
    while True:
        if os.path.isdir(os.path.join(d, ".claude", "adw", "profile")) or \
                os.path.isfile(os.path.join(d, ".claude", "repo-profile.md")):
            return True
        parent = os.path.dirname(d)
        if parent == d:
            return False
        d = parent


def decide(event):
    if not in_adw_repo(event.get("cwd")):
        return None
    tool = event.get("tool_name")
    if tool == "EnterWorktree" and event.get("agent_id"):
        return WORKTREE
    if tool == "Bash":
        cmd = (event.get("tool_input") or {}).get("command")
        if isinstance(cmd, str):
            return check_command(cmd, reader=event.get("agent_type") in READER_TYPES)
    return None


def main():
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return 0
    why = decide(event) if isinstance(event, dict) else None
    if why:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                                 "permissionDecision": "deny",
                                                 "permissionDecisionReason": why}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
