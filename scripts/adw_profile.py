#!/usr/bin/env python3
"""adw_profile.py: the repo profile as one text, whether it is one file or a folder.

A repo's profile is either the folder `.claude/adw/profile/` (every `*.md` in it, each keeping its
`## §N` headings) or, in a repo not yet split, the single file `.claude/repo-profile.md`. §16 and §17
may sit in `.claude/rules/` instead (`adw-rules-project.md`, `adw-rules-conventions.md`). Every script that parses the profile by section
reads it through `read_profile`, so a folder works wherever a file did.

  python3 adw_profile.py path  [--repo <root>]   the folder if it exists, else the legacy file, else the folder
  python3 adw_profile.py list  [--repo <root>]   one file per line: every file a reader reads, in order
  python3 adw_profile.py split --from <repo-profile.md> --to <repo root> [--dry-run]
                                                 cut a single-file profile into the folder layout below

Layout `split` writes (the §N ids never change, so every `repo-profile §N` citation stays true):
  .claude/adw/profile/shared.md   the header, §1 §2 §3 §4 §8 §10 §12 §18
  .claude/adw/profile/build.md    §5 §6 §7 §9 §11 §20 §21 §22 §23 §24
  .claude/adw/profile/review.md   §13 §14 §15 §19 §25
  .claude/rules/adw-rules-project.md       §16 (no `paths:`: the rules apply to every session)
  .claude/rules/adw-rules-conventions.md   §17
Exit codes: 0 ok · 1 unreadable, empty or would overwrite · 2 bad flags (argparse).
"""
from __future__ import annotations

import argparse
import glob
import os
import re
import subprocess
import sys

FOLDER = os.path.join(".claude", "adw", "profile")
LEGACY = os.path.join(".claude", "repo-profile.md")
RULES = os.path.join(".claude", "rules")
RULE_FILES = {16: "adw-rules-project.md", 17: "adw-rules-conventions.md"}
SPLIT = {
    "shared.md": (1, 2, 3, 4, 8, 10, 12, 18),
    "build.md": (5, 6, 7, 9, 11, 20, 21, 22, 23, 24),
    "review.md": (13, 14, 15, 19, 25),
}
HEADING = re.compile(r"^## §(\d+)\b", re.M)


def repo_root(start="."):
    """The checkout the caller is in (a worktree on a branch that edits the profile reads its own copy)."""
    p = subprocess.run(["git", "-C", start, "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if p.returncode == 0 and p.stdout.strip():
        return p.stdout.strip()
    return os.path.abspath(start)


def resolve(path):
    """The folder or file a --profile value names. A folder that does not exist falls back to the
    legacy single file beside it (`<repo>/.claude/repo-profile.md`): a repo not yet split."""
    path = os.path.abspath(path)
    if os.path.isfile(path) or (os.path.isdir(path) and _sections_in(path)):
        return path
    norm = os.path.normpath(path)
    tail = os.path.normpath(FOLDER)
    if norm.endswith(os.sep + tail):
        legacy = os.path.join(norm[: -len(tail)], LEGACY)
        if os.path.isfile(legacy):
            return legacy
    return path


def _has_heading(f):
    try:
        with open(f, encoding="utf-8") as fh:
            return HEADING.search(fh.read()) is not None
    except OSError:
        return False


def _sections_in(folder):
    """The `*.md` files in a profile folder that hold at least one `## §N` heading. A file with none
    (notes, a README) is not part of the profile: its lines would join the section before it."""
    return [f for f in sorted(glob.glob(os.path.join(folder, "*.md")), key=lambda f: (os.path.basename(f) != "shared.md", f))
            if _has_heading(f)]


def files(path):
    """Every file that makes up the profile at `path`, in the order they are joined."""
    path = resolve(path)
    if os.path.isfile(path):
        return [path]
    if os.path.isdir(path):
        # shared.md first: it carries the header that sits above §1. The rest by name.
        found = _sections_in(path)
        norm = os.path.normpath(path)
        rules = []
        if norm.endswith(os.path.normpath(FOLDER)):
            root = norm[: -len(os.path.normpath(FOLDER))]
            rules = [os.path.join(root, RULES, n) for n in RULE_FILES.values() if os.path.isfile(os.path.join(root, RULES, n))]
        return found + rules
    return []


def read_profile(path):
    """The profile as one text (files joined by a blank line). Raises OSError when there is none."""
    fs = files(path)
    if not fs:
        raise FileNotFoundError(2, "no profile file at %s" % path, path)
    parts = []
    for f in fs:
        with open(f, encoding="utf-8") as fh:
            text = fh.read()
        if os.path.basename(os.path.dirname(f)) == "rules":
            text = re.sub(r"\A---\n.*?\n---\n", "", text, count=1, flags=re.S)  # Claude Code's rule frontmatter (`paths:`)
        parts.append(text.rstrip("\n"))
    return "\n\n".join(parts) + "\n"


def sections(text):
    """(preamble, {n: text}) split at `## §N` headings. A section runs to the next one."""
    marks = [(int(m.group(1)), m.start()) for m in HEADING.finditer(text)]
    if not marks:
        return text, {}
    pre = text[: marks[0][1]]
    out = {}
    for i, (n, start) in enumerate(marks):
        end = marks[i + 1][1] if i + 1 < len(marks) else len(text)
        out[n] = out.get(n, "") + text[start:end]
    return pre, out


def split_profile(text):
    """{relative path: text} for the layout in the module docstring. Every section lands in exactly one
    file. A section not in the table goes to build.md."""
    pre, secs = sections(text)
    placed = {n for ns in SPLIT.values() for n in ns} | set(RULE_FILES)
    out = {}
    for name, ns in SPLIT.items():
        body = "".join(secs[n].rstrip("\n") + "\n\n" for n in ns if n in secs)
        if name == "build.md":
            body += "".join(secs[n].rstrip("\n") + "\n\n" for n in sorted(secs) if n not in placed)
        if name == "shared.md":
            body = pre.rstrip("\n") + "\n\n" + body
        if body.strip():
            out[os.path.join(FOLDER, name)] = body.rstrip("\n") + "\n"
    for n, name in RULE_FILES.items():
        if n in secs:
            out[os.path.join(RULES, name)] = secs[n].rstrip("\n") + "\n"
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("path", "list"):
        s = sub.add_parser(name)
        s.add_argument("--repo", default=".")
    s = sub.add_parser("split")
    s.add_argument("--from", dest="src", required=True)
    s.add_argument("--to", required=True)
    s.add_argument("--dry-run", action="store_true")
    a = p.parse_args(argv)
    if a.cmd in ("path", "list"):
        root = repo_root(a.repo)
        folder = os.path.join(root, FOLDER)
        if a.cmd == "path":
            print(resolve(folder))
            return 0
        fs = files(folder)
        if not fs:
            print("adw_profile: no profile at %s or %s" % (folder, os.path.join(root, LEGACY)), file=sys.stderr)
            return 1
        print("\n".join(fs))
        return 0
    try:
        with open(a.src, encoding="utf-8") as f:
            text = f.read()
    except OSError as e:
        print("adw_profile: cannot read %s: %s" % (a.src, e.strerror), file=sys.stderr)
        return 1
    out = split_profile(text)
    if not out:
        print("adw_profile: %s has no `## §N` heading" % a.src, file=sys.stderr)
        return 1
    for rel, body in out.items():
        dest = os.path.join(a.to, rel)
        print("%s  %d lines" % (rel, body.count("\n")))
        if not a.dry_run and os.path.exists(dest):
            print("adw_profile: %s exists; nothing written" % dest, file=sys.stderr)
            return 1
    if not a.dry_run:
        for rel, body in out.items():
            dest = os.path.join(a.to, rel)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, "w", encoding="utf-8") as f:
                f.write(body)
    return 0


if __name__ == "__main__":
    sys.exit(main())
