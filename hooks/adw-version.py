#!/usr/bin/env python3
"""adw-version.py: the ADW plugin's version check, run by SessionStart (hooks/hooks.json).

It compares the installed plugin version (`<plugin root>/.claude-plugin/plugin.json`) with the one
on the default branch of the adw repo, in one network call with a 3 second timeout, and prints at
most one warning line:

  ⚠ ADW plugin <installed> is behind <latest>: run /plugin marketplace update
  ⚠ ADW plugin <installed>: could not check for updates (no answer from origin)

The line goes to the user (`systemMessage`) and to the model (`additionalContext`), which puts it
on every ADW run report. Silent when the plugin is current or ahead (a development checkout).
It never blocks a session: every failure ends in exit 0, and a SessionStart for a compaction does
not check at all.

Environment (tests and forks): ADW_PLUGIN_REPO (owner/name), ADW_PLUGIN_REF (branch),
ADW_VERSION_URL (a URL, `file://` too; skips `gh`), CLAUDE_PLUGIN_ROOT, CLAUDE_PLUGIN_DATA.
"""
from __future__ import annotations

import base64
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request

REPO = "humbertouchiyama/adw"
REF = "main"
TIMEOUT = 3
CACHE_SECONDS = 15 * 60


def plugin_root():
    return os.environ.get("CLAUDE_PLUGIN_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def version_of(text):
    v = json.loads(text).get("version")
    if not isinstance(v, str) or not re.fullmatch(r"\d+(\.\d+){0,3}", v):
        raise ValueError("no usable version")
    return v


def parse(v):
    return tuple(int(x) for x in v.split("."))


def fetch_latest():
    """The `version` field of plugin.json on origin's default branch. One call. Raises on any failure."""
    repo = os.environ.get("ADW_PLUGIN_REPO", REPO)
    ref = os.environ.get("ADW_PLUGIN_REF", REF)
    url = os.environ.get("ADW_VERSION_URL")
    if url:
        with urllib.request.urlopen(url, timeout=TIMEOUT) as r:
            return version_of(r.read().decode("utf-8"))
    if shutil.which("gh"):
        # gh carries the owner's credentials, so a private repo answers too.
        p = subprocess.run(["gh", "api", f"repos/{repo}/contents/.claude-plugin/plugin.json?ref={ref}", "--jq", ".content"],
                           capture_output=True, text=True, timeout=TIMEOUT)
        if p.returncode != 0:
            raise RuntimeError("gh api failed")
        return version_of(base64.b64decode(p.stdout.strip()).decode("utf-8"))
    raw = f"https://raw.githubusercontent.com/{repo}/{ref}/.claude-plugin/plugin.json"
    with urllib.request.urlopen(raw, timeout=TIMEOUT) as r:
        return version_of(r.read().decode("utf-8"))


def cached_latest(now):
    """(version, was_cached). A fresh answer is reused for 15 minutes: panes start in bursts."""
    data = os.environ.get("CLAUDE_PLUGIN_DATA")
    path = os.path.join(data, "latest-version.json") if data else None
    if path:
        try:
            with open(path, encoding="utf-8") as f:
                row = json.load(f)
            if now - float(row["at"]) < CACHE_SECONDS and re.fullmatch(r"\d+(\.\d+){0,3}", row["version"]):
                return row["version"], True
        except (OSError, ValueError, KeyError, TypeError):
            pass
    latest = fetch_latest()
    if path:
        try:
            os.makedirs(data, exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"at": now, "version": latest}, f)
        except OSError:
            pass
    return latest, False


def warning(now=None):
    """The one warning line, or None when the plugin is current."""
    now = time.time() if now is None else now
    try:
        with open(os.path.join(plugin_root(), ".claude-plugin", "plugin.json"), encoding="utf-8") as f:
            installed = version_of(f.read())
    except (OSError, ValueError):
        return "⚠ ADW plugin: the installed version is unreadable, so it cannot be checked"
    try:
        latest, _ = cached_latest(now)
    except Exception:  # a failed check is a warning, never an error
        return f"⚠ ADW plugin {installed}: could not check for updates (no answer from origin)"
    if parse(installed) < parse(latest):
        return f"⚠ ADW plugin {installed} is behind {latest}: run /plugin marketplace update"
    return None


def main():
    try:
        event = json.load(sys.stdin)
    except ValueError:
        event = {}
    if isinstance(event, dict) and event.get("source") == "compact":
        return 0
    line = warning()
    if line:
        print(json.dumps({
            "systemMessage": line,
            "hookSpecificOutput": {
                "hookEventName": "SessionStart",
                "additionalContext": "ADW version check. If this session runs an ADW command, print this line, as it "
                                     "is, on that run's report: " + line,
            },
        }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BaseException:  # nothing here may block a session
        sys.exit(0)
