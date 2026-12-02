#!/usr/bin/env python3
"""adw-version.py: the ADW plugin's version check, run by SessionStart (hooks/hooks.json).

It compares the installed plugin version (`<plugin root>/.claude-plugin/plugin.json`) with the one
on the default branch of the adw repo, in one network call with a 3 second timeout, and prints the plugin root into the session's context and, at
most, one warning line:

  ⚠ ADW plugin <installed> is behind <latest>: run /plugin marketplace update
  ⚠ ADW plugin <installed>: could not check for updates (no answer from origin)

The line goes to the user (`systemMessage`) and to the model (`additionalContext`), which puts it
on every ADW run report. Silent when the plugin is current or ahead (a development checkout).
It never blocks a session: every failure ends in exit 0. A SessionStart for a compaction makes no
network call: it repeats the answer cached at the session's start, so a run that compacts keeps the
line.

Environment (tests and forks): ADW_PLUGIN_REPO (owner/name), ADW_PLUGIN_REF (branch),
ADW_VERSION_URL (a URL, `file://` too; skips `gh`), ADW_RAW_BASE (the public raw host), CLAUDE_PLUGIN_ROOT,
CLAUDE_PLUGIN_DATA.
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
FAILED_SECONDS = 5 * 60  # a failed check is remembered too: panes start in bursts and each would wait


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
        # gh carries the owner's credentials, so a private fork answers too. When it fails (not logged
        # in, no network), the public raw URL below is the one more try.
        try:
            p = subprocess.run(["gh", "api", f"repos/{repo}/contents/.claude-plugin/plugin.json?ref={ref}", "--jq", ".content"],
                               capture_output=True, text=True, timeout=TIMEOUT)
            if p.returncode == 0:
                return version_of(base64.b64decode(p.stdout.strip()).decode("utf-8"))
        except (subprocess.SubprocessError, OSError, ValueError):
            pass
    base = os.environ.get("ADW_RAW_BASE", "https://raw.githubusercontent.com")
    raw = f"{base}/{repo}/{ref}/.claude-plugin/plugin.json"
    with urllib.request.urlopen(raw, timeout=TIMEOUT) as r:
        return version_of(r.read().decode("utf-8"))


def write_cache(path, row):
    if not path:
        return
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(row, f)
    except OSError:
        pass


def cached_latest(now, network=True):
    """The latest version. A fresh answer, or a fresh failure, is reused (15 and 5 minutes).
    With network=False (a compaction) any answer in the cache counts, however old, and no cache is a
    failure that is not retried. Raises when there is no answer."""
    data = os.environ.get("CLAUDE_PLUGIN_DATA")
    path = os.path.join(data, "latest-version.json") if data else None
    row = None
    if path:
        try:
            with open(path, encoding="utf-8") as f:
                row = json.load(f)
        except (OSError, ValueError):
            row = None
    if isinstance(row, dict):
        try:
            age = now - float(row["at"])
            ok = isinstance(row.get("version"), str) and re.fullmatch(r"\d+(\.\d+){0,3}", row["version"])
            if ok and (age < CACHE_SECONDS or not network):
                return row["version"]
            if row.get("failed") and age < FAILED_SECONDS:
                raise RuntimeError("a recent check failed")
        except (KeyError, TypeError, ValueError):
            pass
    if not network:
        raise RuntimeError("no cached answer")
    try:
        latest = fetch_latest()
    except Exception:
        write_cache(path, {"at": now, "failed": True})
        raise
    write_cache(path, {"at": now, "version": latest})
    return latest


def warning(now=None, network=True):
    """The one warning line, or None when the plugin is current."""
    now = time.time() if now is None else now
    try:
        with open(os.path.join(plugin_root(), ".claude-plugin", "plugin.json"), encoding="utf-8") as f:
            installed = version_of(f.read())
    except (OSError, ValueError):
        return "⚠ ADW plugin: the installed version is unreadable, so it cannot be checked"
    try:
        latest = cached_latest(now, network)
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
    compact = isinstance(event, dict) and event.get("source") == "compact"
    line = warning(network=not compact)
    if compact and line and "could not check" in line:
        line = None  # nothing cached at the session's start: a compaction does not add noise
    context = ("ADW plugin root (what the contract calls `<plugin>`): %s" % plugin_root())
    out = {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": context}}
    if line:
        out["systemMessage"] = line
        out["hookSpecificOutput"]["additionalContext"] = (
            context + "\nADW version check. If this session runs an ADW command, print this line, as it "
            "is, on that run's report: " + line)
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BaseException:  # nothing here may block a session
        sys.exit(0)
