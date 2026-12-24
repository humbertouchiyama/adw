#!/usr/bin/env python3
"""adw-e2e-pane.py: start and close the herdr pane of one e2e sweep (adw-build §3.8 and §3.9).

  python3 adw-e2e-pane.py start --agent e2e-<slug> --cwd <dir> --brief <file> [--model sonnet]
  python3 adw-e2e-pane.py close --agent e2e-<slug>

`start` opens a pane beside the caller's (HERDR_PANE_ID) and starts a Claude agent in it whose prompt is
"read <file>, then execute it". It is the one route a walk launches by: `herdr agent start` with the prompt as
an argument, never a line typed into a pane, which adw-guard denies. It prints `started <pane_id>` (exit 0)
or `not started: <why>` (exit 1); a pane it opened and could not start an agent in is closed again.

`close` closes the pane of the one agent whose name is exactly --agent, and prints `closed <pane_id>`, `no pane`
or `not closed: <why>`. Exit 0 in all three: a pane left open never changes a walk's or a hunt's result.
A name that does not start with `e2e-` exits 2 and calls nothing. A name herdr cannot give an agent (more
than 32 characters, or a character it refuses) prints `not closed:`, so a runner that had to shorten or
change its name shows up, and no other name is guessed.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys


AGENT_NAME = re.compile(r"[a-z][a-z0-9_-]{0,31}\Z")  # herdr's own rule (0.9.5)


def herdr(*args: str, timeout: int = 30) -> str:
    """herdr's stdout. Raises RuntimeError with the one line that says why it failed."""
    try:
        p = subprocess.run(["herdr", *args], capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        raise RuntimeError("herdr not found")
    except (OSError, subprocess.TimeoutExpired) as e:
        raise RuntimeError("herdr did not run: %s" % e)
    if p.returncode != 0:
        raise RuntimeError((p.stderr.strip().splitlines() or ["herdr exit %d" % p.returncode])[-1])
    return p.stdout


def start(name: str, cwd: str, brief: str, model: str) -> str:
    if not AGENT_NAME.match(name):
        return "not started: %s is not a herdr agent name (32 characters max; a-z, 0-9, - and _)" % name
    caller = os.environ.get("HERDR_PANE_ID")
    if not caller:
        return "not started: not inside a herdr pane"
    cwd, brief = os.path.abspath(cwd), os.path.abspath(brief)
    if not os.path.isfile(brief) or not os.path.getsize(brief):
        return "not started: no brief at %s" % brief
    prompt = ("Read %s in full, then execute it. You are running unattended: ask nothing, make every call "
              "yourself, run to completion." % brief)
    try:
        for a in json.loads(herdr("agent", "list"))["result"]["agents"]:
            if a.get("name") == name:
                if a.get("agent_status") not in ("idle", "done"):
                    return "not started: %s already runs in %s (%s)" % (name, a["pane_id"], a.get("agent_status"))
                herdr("agent", "rename", a["pane_id"], "--clear")  # a finished sweep: its pane stays readable
        # Beside the caller by id, never the focused pane. A herdr pane gets no login shell, so PATH is passed.
        pane = json.loads(herdr("pane", "split", "--pane", caller, "--direction", "right", "--no-focus",
                                "--cwd", cwd, "--env", "PATH=" + os.environ.get("PATH", "")))["result"]["pane"]["pane_id"]
    except (ValueError, KeyError, TypeError, AttributeError):
        return "not started: herdr printed no agent list or no pane id"
    except RuntimeError as e:
        return "not started: %s" % e
    try:
        herdr("agent", "start", name, "--kind", "claude", "--pane", pane, "--timeout", "60000",
              "--", "--model", model, prompt, timeout=90)
    except RuntimeError as e:
        # An agent that starts on its prompt is busy at once: herdr 0.9.5 reports a timeout and leaves it
        # unnamed. The rename works only when an agent is in the pane, so it tells the two cases apart.
        try:
            herdr("agent", "rename", pane, name)
        except RuntimeError:
            try:
                herdr("pane", "close", pane)
            except RuntimeError as left:
                return "not started: %s; pane %s is still open: %s" % (e, pane, left)
            return "not started: %s" % e
    return "started %s" % pane


def close(name: str) -> str:
    if not AGENT_NAME.match(name):
        return "not closed: %s is not a herdr agent name (32 characters max; a-z, 0-9, - and _)" % name
    try:
        out = herdr("agent", "list")
        try:
            panes = [a["pane_id"] for a in json.loads(out)["result"]["agents"] if a.get("name") == name]
        except (ValueError, KeyError, TypeError, AttributeError):
            return "not closed: herdr agent list printed no agent list"
        if not panes:
            return "no pane"
        if len(panes) > 1:
            return "not closed: %d agents are named %s" % (len(panes), name)
        herdr("pane", "close", panes[0])
    except RuntimeError as e:
        return "not closed: %s" % e
    return "closed %s" % panes[0]


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("close")
    c.add_argument("--agent", required=True)
    s = sub.add_parser("start")
    s.add_argument("--agent", required=True)
    s.add_argument("--cwd", required=True)
    s.add_argument("--brief", required=True)
    s.add_argument("--model", default="sonnet")
    a = p.parse_args(argv)
    if not a.agent.startswith("e2e-") or a.agent == "e2e-":
        p.error("--agent takes e2e-<slug> only")
    if a.cmd == "start":
        line = start(a.agent, a.cwd, a.brief, a.model)
        print(line)
        return 0 if line.startswith("started ") else 1
    print(close(a.agent))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
