#!/usr/bin/env python3
"""adw-e2e-pane.py: close the herdr pane of one finished e2e sweep (adw-build §3.8 and §3.9).

  python3 adw-e2e-pane.py close --agent e2e-<slug>

It closes the pane of the one agent whose name is exactly --agent, and prints `closed <pane_id>`, `no pane`
or `not closed: <why>`. Exit 0 in all three: a pane left open never changes a walk's or a hunt's result.
A name that does not start with `e2e-` exits 2 and calls nothing. A name herdr cannot give an agent (more
than 32 characters, or a character it refuses) prints `not closed:`, so a runner that had to shorten or
change its name shows up, and no other name is guessed.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys


AGENT_NAME = re.compile(r"[a-z][a-z0-9_-]{0,31}\Z")  # herdr's own rule (0.9.5)


def herdr(*args: str) -> str:
    """herdr's stdout. Raises RuntimeError with the one line that says why it failed."""
    try:
        p = subprocess.run(["herdr", *args], capture_output=True, text=True, timeout=30)
    except FileNotFoundError:
        raise RuntimeError("herdr not found")
    except (OSError, subprocess.TimeoutExpired) as e:
        raise RuntimeError("herdr did not run: %s" % e)
    if p.returncode != 0:
        raise RuntimeError((p.stderr.strip().splitlines() or ["herdr exit %d" % p.returncode])[-1])
    return p.stdout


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
    a = p.parse_args(argv)
    if not a.agent.startswith("e2e-") or a.agent == "e2e-":
        p.error("--agent takes e2e-<slug> only")
    print(close(a.agent))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
