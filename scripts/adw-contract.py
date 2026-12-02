#!/usr/bin/env python3
"""adw-contract.py: which ADW contract is running. The entry skills run it when they load.

  adw-contract.py            three lines: `plugin-root <abs path>`, `plugin-version <x.y.z>`, `contract <sha7>`
  adw-contract.py sha        the sha7 alone (the run's CONTRACT_SHA)
  adw-contract.py root       the plugin root alone (what the contract calls `<plugin>`)

The plugin root is this file's folder's parent. The sha is the commit the install came from:
`gitCommitSha` of the matching row of `~/.claude/plugins/installed_plugins.json` (matched by
`installPath`), else `git rev-parse` when the root is a checkout (a development run), else
`0000000` and a warning line, so a run never stops on it. Exit 0 always.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

UNKNOWN = "0000000"


def root():
    return os.path.dirname(os.path.dirname(os.path.realpath(os.path.abspath(__file__))))


def version(r):
    try:
        with open(os.path.join(r, ".claude-plugin", "plugin.json"), encoding="utf-8") as f:
            v = json.load(f).get("version")
        return v if isinstance(v, str) and v else "unknown"
    except (OSError, ValueError):
        return "unknown"


def sha_of(r, home=None):
    path = os.path.join(home or os.path.expanduser("~"), ".claude", "plugins", "installed_plugins.json")
    try:
        with open(path, encoding="utf-8") as f:
            plugins = json.load(f).get("plugins", {})
        for rows in plugins.values():
            for row in rows if isinstance(rows, list) else []:
                ip = row.get("installPath")
                if ip and os.path.realpath(ip) == r and isinstance(row.get("gitCommitSha"), str):
                    return row["gitCommitSha"][:7]
    except (OSError, ValueError, AttributeError):
        pass
    try:
        p = subprocess.run(["git", "-C", r, "rev-parse", "--short=7", "HEAD"], capture_output=True, text=True, timeout=5)
        out = p.stdout.strip()
        if p.returncode == 0 and len(out) == 7:
            return out
    except (subprocess.SubprocessError, OSError):
        pass
    return None


def main(argv):
    r = root()
    sha = sha_of(r)
    what = argv[1] if len(argv) > 1 else ""
    if what == "sha":
        print(sha or UNKNOWN)
    elif what == "root":
        print(r)
    else:
        print("plugin-root " + r)
        print("plugin-version " + version(r))
        print("contract " + (sha or UNKNOWN))
        if not sha:
            print("⚠ ADW plugin: contract sha unknown: the install is not in installed_plugins.json and the folder is not a git checkout")
    return 0


if __name__ == "__main__":
    try:
        code = main(sys.argv)
    except Exception:
        print("⚠ contract identity unreadable")
        code = 0
    sys.exit(code)
