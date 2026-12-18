#!/usr/bin/env python3
"""adw-orchestrate-mode: proof that the owner typed /adw:orchestrate, and the mode's end with its session.

- UserPromptSubmit: when the prompt the owner submitted starts with `/adw:orchestrate` (or `/orchestrate`)
  with no argument or with `adopt …`, it writes a grant for this session id. `adw-orchestrate.py on` spends
  the grant, once, within 30 minutes. A model that calls the skill itself submits no prompt, so it gets no
  grant and `on` refuses (commands/adw-orchestrate.md, "Only a line the owner typed").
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

HOME = os.environ.get("ADW_DISPATCH_HOME") or os.path.expanduser("~/.claude/adw-dispatch")
ORCH = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), "scripts", "adw-orchestrate.py")
TYPED = re.compile(r"^/(?:adw:)?orchestrate(?:\s+adopt\b.*|\s*)$", re.S)
SESSION_ID = re.compile(r"^[A-Za-z0-9._-]{1,128}$")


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
    elif kind == "SessionEnd":
        subprocess.run([sys.executable, ORCH, "ended", "--session", sid], capture_output=True, timeout=20)


if __name__ == "__main__":
    try:
        main()
    except Exception:  # a hook that fails must never block the owner's prompt
        pass
    sys.exit(0)
