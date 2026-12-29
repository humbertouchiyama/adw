#!/usr/bin/env python3
"""adw-orchestrate-mode: proof that the owner typed /adw:orchestrate, and the mode's end with its session.

- UserPromptSubmit: when the prompt the owner submitted starts with `/adw:orchestrate` (or `/orchestrate`)
  with no argument or with `adopt …`, it writes a grant for this session id. `adw-orchestrate.py on` spends
  the grant, once, within 30 minutes. A model that calls the skill itself submits no prompt, so it gets no
  grant and `on` refuses (commands/adw-orchestrate.md, "Only a line the owner typed").
- UserPromptSubmit: for each line of the prompt that is `merge <PR>` (`merge 72`, `merge #72`, `merge owner/repo#72` or
  `merge https://github.com/owner/repo/pull/72`), or a list of them (`merge 72, 73 and 74`), it writes a merge
  grant for this session id and each PR: the repo (a bare number takes the GitHub repo of the session's folder),
  the PR, and its head read from GitHub now. Other lines of the message are ignored. A prompt that starts with
  `<` or `[` is another session's wrapped message, and writes none.
  `adw-merge-gate.py merge --owner` in an orchestrator session needs it, spends it once, within 30 minutes,
  for that repo, PR and head only (commands/adw-orchestrate.md §8). A grant it cannot fill (no repo, gh
  fails or times out) is written without a head, and the gate refuses it, saying so.
- UserPromptSubmit: each line `#<id> <answer>`, or `all defaults`, of the same kind of prompt writes an item
  grant (`adw-orchestrate.py resolve` spends it): the answer of an owner's item is the owner's text.
- SessionEnd: runs `adw-orchestrate.py ended --session <id>`, so the mode of a session that ended is off,
  and a later session that reuses the pid does not inherit it.

Input is the hook JSON on stdin. It prints nothing and always exits 0: it never blocks a prompt.
It guards against a slip, not a hostile process: any process of this user can write a grant file.
"""
import json
import os
import re
import subprocess
import sys
import time

HOME = os.environ.get("ADW_DISPATCH_HOME") or os.path.expanduser("~/.claude/adw-dispatch")
ORCH = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), "scripts", "adw-orchestrate.py")
TYPED = re.compile(r"^/(?:adw:)?orchestrate(?:\s+adopt\b.*|\s*)$", re.S)
SESSION_ID = re.compile(r"^[A-Za-z0-9._-]{1,128}$")
_NUM = r"[A-Za-z0-9_.-]+"
REF = (r"(?:#?\d+|" + _NUM + "/" + _NUM + r"#\d+|https://github\.com/" + _NUM + "/" + _NUM + r"/pull/\d+/?)")
SEP = r"(?:[ \t]*[,;&][ \t]*|[ \t]+and[ \t]+|[ \t]+)(?:merge[ \t]+)?"
# One line of the owner's message: `merge`, then 1 to 12 PR references split by commas, `and`, `&` or spaces
# (each may repeat `merge`). Other text on the same line, or "merge them all", matches nothing.
# A typed list marker is not part of the line.
BULLET = re.compile(r"^(?:[-*+•]|\d{1,2}[.)])[ \t]+")
MERGE_LINE = re.compile(r"^merge[ \t]+" + REF + "(?:" + SEP + REF + r"){0,11}\.?$", re.I)
# Qualified forms come before the bare number, and no ref starts inside a name: `12factor/app#5` is one ref.
REF_ONE = re.compile(r"(?<![A-Za-z0-9_.#/-])(?:(" + _NUM + "/" + _NUM + r")#(\d+)|https://github\.com/(" + _NUM + "/"
                     + _NUM + r")/pull/(\d+)/?|#?(\d+))(?![A-Za-z0-9_/#-])", re.I)
REMOTE = re.compile(r"github\.com[:/]([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+?)(?:\.git)?/?$")


def folder_repo(cwd):
    """OWNER/REPO of the GitHub `origin` of the session's folder, or None."""
    if not cwd:
        return None
    try:
        p = subprocess.run(["git", "-C", cwd, "remote", "get-url", "origin"], capture_output=True, text=True,
                           timeout=5)
    except (OSError, subprocess.SubprocessError):
        return None
    m = REMOTE.search(p.stdout.strip()) if p.returncode == 0 else None
    return m.group(1) if m else None


def merge_grant(sid, m, cwd, line=""):
    """The owner typed `merge <PR>`: record which PR of which repo, and its head now."""
    number = int(m.group(2) or m.group(4) or m.group(5))
    repo = m.group(1) or m.group(3) or folder_repo(cwd)
    head = None
    if repo:
        try:  # a gh that fails or hangs still leaves a grant: the gate then names the missing head
            p = subprocess.run(["gh", "pr", "view", str(number), "--repo", repo, "--json", "headRefOid"],
                               capture_output=True, text=True, timeout=8)
            if p.returncode == 0:
                head = json.loads(p.stdout).get("headRefOid")
        except (OSError, ValueError, AttributeError, subprocess.SubprocessError):
            head = None
    folder = os.path.join(HOME, "merge-grants", sid)
    os.makedirs(folder, exist_ok=True)
    name = "%s#%d" % ((repo or "unknown").lower().replace("/", "~"), number)
    with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
        json.dump({"repo": repo, "pr": number, "head": head, "session": sid, "at": time.time(),
                   "line": (line or m.group(0))[:200]}, f)


def merge_lines(sid, prompt, cwd):
    """A line of the owner's message that is `merge <PR>[, <PR>…]` writes one grant per PR it names. A prompt
    that starts with `<` or `[` is a wrapped message (another session's, a child's report), never the owner's
    own words: its lines write none."""
    if prompt[:1] in ("<", "[") or "<cross-session-message" in prompt:
        return
    for raw in prompt.splitlines():
        line = raw.strip()
        if MERGE_LINE.match(line):
            for m in REF_ONE.finditer(line[len("merge"):]):
                merge_grant(sid, m, cwd, line)


# `#7 <answer>`, the colon optional. Without a colon, a line that ends in `?` or is indented is not an answer.
ITEM_LINE = re.compile(r"^#(\d{1,6})(?:[ \t]*:[ \t]*(\S.*)|[ \t]+([^\s:].*(?<!\?)))$")


def item_lines(sid, prompt):
    """`#7 yes` and `all defaults`, one grant each; the last line for an id wins. Wrapped messages write none."""
    if prompt[:1] in ("<", "[") or "<cross-session-message" in prompt:
        return
    for raw in prompt.splitlines():
        line = BULLET.sub("", raw.strip())
        m = ITEM_LINE.match(line)
        if m and m.group(3) and raw[:1] in (" ", "\t"):
            m = None
        key, answer = (m.group(1), m.group(2) or m.group(3)) if m else ("all", "") if line.lower().rstrip(".") == "all defaults" else (None, "")
        if key:
            folder = os.path.join(HOME, "item-grants", sid)
            os.makedirs(folder, exist_ok=True)
            with open(os.path.join(folder, key), "w", encoding="utf-8") as f:
                json.dump({"id": key, "answer": answer, "at": time.time(), "line": line[:500]}, f)


def main():
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return
    if not isinstance(event, dict):
        return
    sid = str(event.get("session_id") or "")
    if not SESSION_ID.match(sid):
        return
    kind = event.get("hook_event_name")
    if kind == "UserPromptSubmit":
        prompt = str(event.get("prompt") or "").strip()
        if TYPED.match(prompt):
            folder = os.path.join(HOME, "orchestrate-grants")
            os.makedirs(folder, exist_ok=True)
            with open(os.path.join(folder, sid), "w", encoding="utf-8") as f:
                f.write(prompt.splitlines()[0][:200] + "\n")
        item_lines(sid, prompt)
        merge_lines(sid, prompt, str(event.get("cwd") or ""))
    elif kind == "SessionEnd":
        subprocess.run([sys.executable, ORCH, "ended", "--session", sid], capture_output=True, timeout=20)


if __name__ == "__main__":
    try:
        main()
    except Exception:  # a hook that fails must never block the owner's prompt
        pass
    sys.exit(0)
