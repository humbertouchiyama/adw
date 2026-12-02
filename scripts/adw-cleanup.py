#!/usr/bin/env python3
"""adw-cleanup.py: /adw:cleanup's worktree and branch classification (commands/cleanup.md Phase 2) and its
removal (Phase 5 steps 2-4 and 7), done by code. The model never decides by itself that a branch is
safe to delete.

  python3 adw-cleanup.py --repo <any checkout> --profile <profile folder or file> [--current <path>]
      [--save-plan] [--exclude <worktree dir name or branch> ...] [--execute]

Without --execute it only prints the plan, one line per item:

  remove   <name> [<branch>|detached] — <why>     removed only with --execute
  needs-you <name> [<branch>] — <why>             never removed, by any flag
  skip     <name> [<branch>] — <bucket>: <why>    protected, dirty, open PR, not stale

--save-plan writes the `remove` names to <git-common-dir>/adw-cleanup-plan.json: the set the owner
is shown. With --execute it reads that file (none → exit 2), classifies again (state can change
between the plan and the go-ahead), then removes each item that is `remove` now, was in the saved
plan and is not excluded. An item that became `remove` after the plan prints `kept <name> — ...`
and is never touched. The removal: `git worktree remove` without --force, then
`git branch -D` for its branch, then a branch with no worktree, then `git worktree prune`. Each step
prints `removed <what>` or `kept <what> — <git's error>`; one failure never stops the rest.
`repo-profile §18`'s disposable state is not touched here: /adw:cleanup Phase 3 and 5 handle it.

Exit codes: 0 the plan printed (and, with --execute, every step ran) · 1 a step failed · 2 a bad
input (not a git checkout, no profile, --execute with no saved plan).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import adw_profile  # noqa: E402

PR_READY_AGE = 2 * 3600


def git(*args, cwd):
    p = subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True)
    return p.returncode, p.stdout.strip(), p.stderr.strip()


def ticks(cell):
    return re.findall(r"`([^`]+)`", cell)


def bases_from(profile_text):
    """§3's default base and production branch, in that order, plus master."""
    rows, sec = {}, ""
    for line in profile_text.splitlines():
        m = re.match(r"^## §(\d+)\b", line)
        if m:
            sec = m.group(1)
            continue
        if sec == "3" and line.lstrip().startswith("|"):
            cells = re.split(r"(?<!\\)\|", line.strip())
            if len(cells) >= 4:
                rows[cells[1].replace("**", "").replace("`", "").strip().lower()] = cells[2]
    names = [(ticks(rows.get(k, "")) or [None])[0] for k in ("default base", "production branch")]
    if not names[0]:
        raise ValueError("repo-profile §3 has no default base row with a branch in backticks")
    return [n for n in names if n] + ["master"]


def worktrees(main):
    _, out, _ = git("worktree", "list", "--porcelain", cwd=main)
    items, cur = [], {}
    for line in out.splitlines() + [""]:
        if not line:
            if cur:
                items.append(cur)
            cur = {}
        elif line.startswith("worktree "):
            cur["path"] = line[len("worktree "):]
        elif line.startswith("branch "):
            cur["branch"] = line[len("branch refs/heads/"):]
        elif line.startswith("HEAD "):
            cur["head"] = line[len("HEAD "):]
        elif line == "detached":
            cur["detached"] = True
    return items


def gone_branches(main):
    _, out, _ = git("for-each-ref", "--format=%(refname:short)\t%(upstream:track)", "refs/heads", cwd=main)
    rows = {}
    for line in out.splitlines():
        name, _, track = line.partition("\t")
        rows[name] = track.strip() == "[gone]"
    return rows


def pr_map(main):
    p = subprocess.run(["gh", "pr", "list", "--state", "all", "--limit", "300", "--json",
                        "number,state,headRefName,baseRefName,headRefOid"], cwd=main, capture_output=True, text=True)
    if p.returncode != 0:
        return None
    try:
        return json.loads(p.stdout)
    except ValueError:
        return None


def ahead(main, base, ref):
    rc, out, _ = git("rev-list", "%s..%s" % (base, ref), cwd=main)
    return None if rc else len([l for l in out.splitlines() if l])


def resolve_base(main, name, bases):
    for b in ([("origin/" + name), name] if name else []) + [x for b in bases for x in ("origin/" + b, b)]:
        if git("rev-parse", "--verify", "-q", b, cwd=main)[0] == 0:
            return b
    return None


def classify(main, item, prs, bases, current, gone, now):
    """(bucket, why) for one worktree or branchless branch: commands/cleanup.md Phase 2, rows 0-9."""
    path, branch = item.get("path"), item.get("branch")
    ref = branch or item.get("head")
    if path and os.path.realpath(path) in {os.path.realpath(main), os.path.realpath(current)}:
        return "skip", "protected: the main checkout or the current worktree"
    if branch in bases:
        return "skip", "protected: %s is named in repo-profile §3" % branch
    if path:
        rc, out, err = git("status", "--porcelain", cwd=path)
        if rc:
            return "skip", "not stale: git status failed (%s)" % err[:60]
        if out:
            return "skip", "dirty: %d changed paths" % len(out.splitlines())
    mine = [p for p in (prs or []) if branch and p["headRefName"] == branch]
    if prs is None and branch:
        mine = None  # gh unreachable: rows 2-5 cannot be read, so they never remove
    if mine and any(p["state"] == "OPEN" for p in mine):
        return "skip", "open PR: #%d" % next(p["number"] for p in mine if p["state"] == "OPEN")
    merged = [p for p in mine or [] if p["state"] == "MERGED"]
    if merged:
        for p in merged:
            n = ahead(main, p["headRefOid"], ref)
            if n == 0:
                return "remove", "PR #%d MERGED, nothing added after the merge" % p["number"]
        p = merged[0]
        n = ahead(main, p["headRefOid"], ref)
        return "needs-you", "merged PR #%d, %s commits added after the merge would be lost" % (p["number"], n if n is not None else "unknown")
    closed = [p for p in mine or [] if p["state"] == "CLOSED"]
    if closed:
        p = closed[0]
        base = resolve_base(main, p["baseRefName"], bases)
        n = ahead(main, base, ref) if base else None
        if n == 0:
            return "remove", "PR #%d CLOSED, nothing that is not on %s" % (p["number"], base)
        return "needs-you", "closed PR #%d, %s commits not on %s would be lost" % (p["number"], n if n is not None else "unknown", base)
    base = resolve_base(main, None, bases)
    if mine is None and not gone.get(branch):
        n = ahead(main, base, ref) if base else None
        if n:
            return "needs-you", "gh unreachable, %d commits ahead of %s: the PR state is unknown" % (n, base)
    if branch and gone.get(branch):
        if mine is None:
            n = ahead(main, base, ref) if base else None
            if n == 0:
                return "remove", "remote gone, no PR readable (gh unreachable), 0 commits ahead of %s" % base
            return "needs-you", "remote gone, gh unreachable, %s local-only commits" % (n if n is not None else "unknown")
        n = ahead(main, base, ref) if base else None
        if n == 0:
            return "remove", "no PR, remote gone, 0 commits ahead of %s" % base
        return "needs-you", "remote gone, %s local-only commits" % (n if n is not None else "unknown")
    if path and item.get("detached"):
        name = os.path.basename(path)
        m = re.match(r"^pr-(\d+)$", name)
        if base and git("merge-base", "--is-ancestor", ref, base, cwd=main)[0] == 0:
            return "remove", "detached at a commit on %s" % base
        if m and prs:
            p = next((p for p in prs if p["number"] == int(m.group(1))), None)
            if p and p["state"] in ("MERGED", "CLOSED"):
                n = ahead(main, p["headRefOid"], ref)
                if n == 0:
                    return "remove", "detached, PR #%d %s, nothing past its head" % (p["number"], p["state"])
                return "needs-you", "detached, PR #%d %s, %s commits past its head are on no branch" % (
                    p["number"], p["state"], n if n is not None else "unknown")
        if name.startswith("pr-ready-") and now - os.path.getmtime(path) > PR_READY_AGE:
            return "remove", "a /adw:pr-ready verify checkout, untouched for over 2 h"
    return "skip", "not stale: no merge signal"


def key(item):
    """The saved plan's id for an item: a worktree by its path, a branchless branch by its name."""
    return "worktree " + os.path.realpath(item["path"]) if item.get("path") else "branch " + item["branch"]


def label(item):
    return os.path.basename(item["path"]) if item.get("path") else item["branch"]


def plan(main, bases, current, now):
    wts = worktrees(main)
    under = os.path.join(main, ".claude", "worktrees") + os.sep
    checked = {w.get("branch") for w in wts if w.get("branch")}
    items = [w for w in wts if os.path.realpath(w.get("path", "")).startswith(under)]
    _, local, _ = git("for-each-ref", "--format=%(refname:short)", "refs/heads", cwd=main)
    items += [{"branch": b} for b in local.splitlines() if b and b not in checked]
    prs, gone = pr_map(main), gone_branches(main)
    rows = [(item, *classify(main, item, prs, bases, current, gone, now)) for item in items]
    return rows, prs is None


def main(argv):
    ap = argparse.ArgumentParser(prog="adw-cleanup.py")
    ap.add_argument("--repo", required=True)
    ap.add_argument("--profile", required=True)
    ap.add_argument("--current", default=os.getcwd())
    ap.add_argument("--exclude", action="append", default=[])
    ap.add_argument("--save-plan", action="store_true")
    ap.add_argument("--execute", action="store_true")
    a = ap.parse_args(argv)
    rc, common, err = git("rev-parse", "--path-format=absolute", "--git-common-dir", cwd=os.path.abspath(a.repo))
    if rc:
        print("adw-cleanup: %s is not a git checkout: %s" % (a.repo, err), file=sys.stderr)
        return 2
    main_dir = os.path.realpath(os.path.dirname(common))
    plan_file = os.path.join(common, "adw-cleanup-plan.json")
    approved = None
    if a.execute:
        try:
            with open(plan_file, encoding="utf-8") as f:
                approved = set(json.load(f))
        except (OSError, ValueError):
            print("adw-cleanup: no saved plan at %s: run with --save-plan, show the plan, then --execute" % plan_file, file=sys.stderr)
            return 2
    try:
        bases = bases_from(adw_profile.read_profile(a.profile))
    except OSError as e:
        print("adw-cleanup: cannot read %s: %s" % (a.profile, e.strerror), file=sys.stderr)
        return 2
    except ValueError as e:
        print("adw-cleanup: %s" % e, file=sys.stderr)
        return 2
    git("fetch", "--prune", "-q", "origin", cwd=main_dir)
    rows, no_gh = plan(main_dir, bases, os.path.abspath(a.current), time.time())
    if no_gh:
        print("note: gh unreachable — PR states unread; only ancestry and [gone] signals were used")
    order = {"remove": 0, "needs-you": 1, "skip": 2}
    for item, bucket, why in sorted(rows, key=lambda r: (order[r[1]], label(r[0]))):
        tag = " [%s]" % item["branch"] if item.get("branch") else (" detached" if item.get("path") else "")
        print("%-9s %s%s — %s" % (bucket, label(item), tag, why))
    if a.save_plan and not a.execute:
        with open(plan_file, "w", encoding="utf-8") as f:
            json.dump(sorted(key(r[0]) for r in rows if r[1] == "remove"), f)
    if not a.execute:
        return 0
    failed = False
    todo = []
    for r in rows:
        if r[1] != "remove" or label(r[0]) in a.exclude or r[0].get("branch") in a.exclude:
            continue
        if key(r[0]) not in approved:
            print("kept %s — it became remove after the plan was shown; run /adw:cleanup again" % label(r[0]))
            continue
        todo.append(r)
    for item, _, _ in sorted(todo, key=lambda r: 0 if r[0].get("path") else 1):
        if item.get("path"):
            rc, _, err = git("worktree", "remove", item["path"], cwd=main_dir)
            print("removed worktree %s" % item["path"] if rc == 0 else "kept worktree %s — %s" % (item["path"], err))
            failed |= rc != 0
            if rc:
                continue
        if item.get("branch"):
            rc, _, err = git("branch", "-D", item["branch"], cwd=main_dir)
            print("removed branch %s" % item["branch"] if rc == 0 else "kept branch %s — %s" % (item["branch"], err))
            failed |= rc != 0
    git("worktree", "prune", cwd=main_dir)
    os.remove(plan_file)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
