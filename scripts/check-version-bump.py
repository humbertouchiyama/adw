#!/usr/bin/env python3
"""check-version-bump.py: a PR that changes what the ADW plugin ships must raise its version.

  python3 check-version-bump.py <base-ref> <head-ref>

Claude Code picks up a new plugin version by the `version` in `.claude-plugin/plugin.json`: push
changes without raising it and nobody receives them (plugins/host-marketplace). So between
`<base>...<head>`, if any file the plugin ships changed (commands/, contract/, skills/, agents/,
hooks/, scripts/ except tests, .claude-plugin/marketplace.json's plugin entries), the head's version
must be greater than the base's. Also: no plugin entry in marketplace.json may carry its own
`version` (two sources for one number).

Exit 0 ok (prints one line) · 1 a bump is missing or a second version exists · 2 could not run.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys

SHIPPED = ("commands/", "contract/", "skills/", "agents/", "hooks/", "scripts/")
MANIFEST = ".claude-plugin/plugin.json"
MARKET = ".claude-plugin/marketplace.json"


def git(*args):
    p = subprocess.run(["git", *args], capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.strip() or "git failed")
    return p.stdout


def version_at(ref):
    try:
        v = json.loads(git("show", f"{ref}:{MANIFEST}")).get("version")
    except RuntimeError:
        return None  # the base has no plugin yet: any version is a bump
    if not isinstance(v, str) or not re.fullmatch(r"\d+(\.\d+){0,3}", v):
        raise RuntimeError(f"{ref}:{MANIFEST} has no usable `version`")
    return tuple(int(x) for x in v.split("."))


def shipped(path):
    if path.startswith("scripts/") and (re.search(r"(^|/)test_[^/]*$", path) or "__pycache__" in path):
        return False
    return path.startswith(SHIPPED)


def main(argv):
    if len(argv) != 2:
        print(__doc__.split("\n\n")[0], file=sys.stderr)
        return 2
    base, head = argv
    try:
        changed = [l for l in git("diff", "--name-only", f"{base}...{head}").splitlines() if l]
        new, old = version_at(head), version_at(base)
        market = json.loads(git("show", f"{head}:{MARKET}")) if MARKET in git("ls-tree", "-r", "--name-only", head).split("\n") else {}
    except (RuntimeError, ValueError) as e:
        print(f"check-version-bump: {e}", file=sys.stderr)
        return 2
    if new is None:
        print(f"check-version-bump: {head} has no {MANIFEST}", file=sys.stderr)
        return 2
    second = [p.get("name") for p in market.get("plugins", []) if "version" in p]
    if second:
        print(f"check-version-bump: marketplace.json entry {second} carries its own `version`; "
              f"plugin.json is the only source", file=sys.stderr)
        return 1
    files = [p for p in changed if shipped(p)]
    if files and old is not None and not new > old:
        print(f"check-version-bump: {len(files)} shipped file(s) changed (first: {files[0]}) but `version` "
              f"in {MANIFEST} is still {'.'.join(map(str, new))}: raise it, or nobody receives this change",
              file=sys.stderr)
        return 1
    print("check-version-bump: ok" + (f" ({len(files)} shipped files, version raised)" if files else " (nothing shipped changed)"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
