#!/usr/bin/env python3
"""adw-merge-gate.py: the auto-merge gate of adw-build §3.7 (design docs/specs/2026-10-30-adw-auto-merge-design.md §4.2).

  python3 adw-merge-gate.py check --repo <owner/repo> --pr <N> --profile <profile folder or file>
      --spec-path <repo path> [--spec-path ...]

  python3 adw-merge-gate.py owes --repo <owner/repo> --pr <N> --profile <profile folder or file>
      --spec-path <repo path> [--spec-path ...]

`owes` says which e2e level the PR gets (adw-build §3.9): `hunt <reason>` or `walk` (exit 0), `hold 11 <reason>`
(exit 1) for an `e2e:` header it cannot read, `error: <message>` (exit 2). An `e2e:` line in the specs'
header decides; with none, the PR owes a hunt when a changed path matches §21 `Hunt paths` of a profile and a
profile has a `Hunt` row.

Every condition is read fresh from GitHub or the profile, never from the run's memory. It prints one line:
`pass` (exit 0), or `hold <n> <reason>` (exit 1) for the first condition that fails, in this order:
1 flag (the specs' `merge: auto`, both profiles' `auto-merge default`, no `adw:hold`), 2 base, 3 verified head,
10 the design sign-off (the evidence block's `visual` row still reads `sign-off pending`, adw-build §3.2a),
4 paths (merge-protected, money lines outside the test sources), 5 GitHub (mergeable, checks), 7 the walk, 8 the screenshots,
9 `Smoke: none` / `Screens: none` against the UI paths,
11 the bug hunt (a PR that owes one, see `owes`, or carries a `## Bug hunt`; adw-build §3.9). Every input fails closed: the merge-protected,
UI and money rows are read from both the local profile and the base's copy, the stricter wins, and a
missing merge-protected row holds; paths come from the full diff (both sides of a rename); `merge:` and
`base:` are read from the spec header only; a walk `D` row that is not `polish` holds unless a `refuted:`
or `polish:` line clears it. Condition 6 is the base trial:

  python3 adw-merge-gate.py trial --checkout <main checkout> --pr <N> --slug <slug> --base <branch> --head <sha>
  python3 adw-merge-gate.py discard --checkout <main checkout> --tree <path>

`trial` prints `base unmoved` (exit 0) when origin/<base> is still the fork point; `hold 6 overlap: <files>`
(exit 1) when the base's new commits touch a file the PR touches; else it merges origin/<base> into the head
in a detached worktree `.claude/worktrees/adw-trial-<slug>-pr<N>` and prints `tree <path> base <sha>` (exit 0),
or aborts, removes the tree and prints `hold 6 conflict: <files>` (exit 1). The PR head never moves, so
`ready`, the walk and the screenshots still hold. The caller runs the gates in the tree, then `discard`
removes it, never with --force: a tree with any change past the merge stays, and discard exits 1.
The merge itself is the script's too, so no merge into a base runs without the gate:

  python3 adw-merge-gate.py merge --repo <owner/repo> --pr <N> --head <full sha> --base <branch>
      --profile <profile folder or file> --spec-path <repo path> [--spec-path ...] [--flag squash|merge|rebase]
  python3 adw-merge-gate.py merge --sub --repo <owner/repo> --pr <N> --head <full sha> --slug <slug>
  python3 adw-merge-gate.py merge --owner --repo <owner/repo> --pr <N> --head <full sha>
      --profile <profile folder or file> [--base <branch>] [--flag squash|merge|rebase] [--delete-branch]
  python3 adw-merge-gate.py merge --orchestrator --release 7,8,9 --cause "<why>" <the gate mode's flags>

The gate mode (independent and final PRs, adw-build §3.7) runs `check` again, then needs the base to equal
--base, the head to equal --head and no `adw:hold` label. `--sub` (a sub-PR into its integration branch)
needs the base `adw/<slug>` and the evidence block's `verified` row to equal the head and --head; it always
squashes. `--owner` (the owner said "merge") needs the head to equal --head, and --base when it is given;
it runs no `check`, because the owner's word overrides the flag. It is the one mode that merges into the
production branch; the gate and `--sub` modes refuse it (the gate mode: a base that either copy of the profile
names). An orchestrator session (commands/adw-orchestrate.md §8) — one that turned orchestrator mode on at any
time, also after `off` — runs `--owner` only for a PR the owner typed `merge <PR>` for in that session:
hooks/adw-orchestrate-mode.py writes the grant, and the merge spends it once. With no grant for this
session, --repo and --pr, a grant older than 30 minutes, or a grant whose head is not the PR's head, it
prints `hold 2 …` and merges nothing. With --delete-branch it never deletes a long-lived head branch (the default base, the production
branch, `main`, `master`, `develop`, and
the profile's `long-lived integration branches` globs). The merge is `gh pr merge --match-head-commit <head>`, then a
`gh pr view` that must read MERGED (its exit code is not reliable when a worktree holds the branch); a
failed call is retried once, and a read-back that fails three times is never retried as a merge. It prints
`merged <merge sha7>` (exit 0), `hold <n> <reason>` (exit 1), or `hold call — <gh error>` (exit 1) when the
merge call or its read-back fails.
`--orchestrator` (an ADW orchestrator, commands/adw-orchestrate.md) is the gate mode with some of
conditions 7, 8 and 9 released: it runs every other condition, and when a released one held it writes the
hold and the cause in a PR comment after the merge (a failed comment prints a warning; the merge stands).
Condition 9 is released only for a `Smoke: none` line against the UI paths: a body with no Smoke section
at all still holds.
A gh call that fails, or a bad flag, prints `hold 0 gate error: <message>` and exits 2: the contract
treats it as a hold. ADW_GATE_POLL_SECONDS (default 30) spaces the re-queries: 5 for an UNKNOWN
mergeable state, 16 for a pending check, and all polling stops after
ADW_GATE_BUDGET_SECONDS (default 420), so the line prints inside a 600000 ms Bash call.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import subprocess
import sys
import time
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import adw_profile  # noqa: E402

PROFILE_PATH = ".claude/repo-profile.md"          # a repo not yet split
PROFILE_DIR = ".claude/adw/profile"                 # the split profile: every *.md in it
RULES_DIR = ".claude/rules"                         # §16 and §17 may sit here as adw-rules-project.md and adw-rules-conventions.md
POLL = float(os.environ.get("ADW_GATE_POLL_SECONDS", "30"))
UNKNOWN_QUERIES = 5
PENDING_QUERIES = 16
# All polling stops once this many seconds have passed, so the line prints inside adw-build §3.7's
# 600000 ms Bash timeout with room for the gh calls that follow.
BUDGET = float(os.environ.get("ADW_GATE_BUDGET_SECONDS", "420"))
START = time.monotonic()


def over_budget() -> bool:
    return time.monotonic() - START + POLL > BUDGET


class Hold(Exception):
    def __init__(self, n: int, reason: str):
        super().__init__(reason)
        self.n, self.reason = n, reason


class GateError(Exception):
    pass


def run_gh(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["gh", *args], capture_output=True, text=True)


def gh(*args: str, missing_ok: bool = False) -> str | None:
    p = run_gh(*args)
    if p.returncode != 0:
        if missing_ok and "404" in p.stderr:
            return None
        raise GateError("gh %s: %s" % (" ".join(args[:2]), (p.stderr.strip().splitlines() or ["exit %d" % p.returncode])[-1]))
    return p.stdout


def read_local_profile(path: str) -> str:
    """--profile names a file or the profile folder (adw_profile.read_profile)."""
    try:
        return adw_profile.read_profile(path)
    except OSError as e:
        raise GateError("cannot read %s: %s" % (path, e.strerror or e))


def contents(repo: str, path: str, ref: str) -> str | None:
    return gh("api", "-H", "Accept: application/vnd.github.raw", "repos/%s/contents/%s?ref=%s" % (repo, quote(path), ref),
              missing_ok=True)


# ---- repo-profile tables --------------------------------------------------------------------------

def glob_re(glob: str) -> re.Pattern:
    """`**/` = any directories (none included), `**` = anything, `*` = within one segment; anchored."""
    out, i = "", 0
    while i < len(glob):
        if glob.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif glob.startswith("**", i):
            out, i = out + ".*", i + 2
        elif glob[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif glob[i] == "?":
            out, i = out + "[^/]", i + 1
        else:
            out, i = out + re.escape(glob[i]), i + 1
    return re.compile(out + r"\Z")


def ticks(cell: str) -> list[str]:
    return re.findall(r"`([^`]+)`", cell)


class Profile:
    def __init__(self, text: str):
        self.sections: dict[str, dict[str, str]] = {}
        sec = ""
        for line in text.splitlines():
            m = re.match(r"^## §(\d+)\b", line)
            if m:
                sec = m.group(1)
                continue
            if line.lstrip().startswith("|"):
                cells = re.split(r"(?<!\\)\|", line.strip())
                if len(cells) < 4:
                    continue
                role = cells[1].replace("**", "").replace("`", "").strip().lower()
                if role and not set(role) <= set("-: "):
                    self.sections.setdefault(sec, {}).setdefault(role, cells[2].strip())
        s3 = self.sections.get("3", {})
        auto = s3.get("auto-merge default")
        self.auto = auto.replace("`", "").strip().lower() if auto is not None else None
        # A row whose cell holds no glob in backticks protects nothing, so it counts as no row.
        self.has_protected = bool(ticks(s3.get("merge-protected paths", "")))
        self.protected = [glob_re(g) for g in ticks(s3.get("merge-protected paths", ""))]
        ui = s3.get("ui paths")
        self.ui = [glob_re(g) for g in ticks(ui)] if ui is not None and ticks(ui) else None
        # §3 test sources: their added lines are no money lines. No row, or no glob in it, exempts nothing.
        self.tests = [glob_re(g) for g in ticks(s3.get("test sources", ""))]
        self.production = (ticks(s3.get("production branch", "")) or [None])[0]
        self.long_lived = ticks(s3.get("long-lived integration branches", ""))
        convention = s3.get("merge convention", "").replace("`", "").strip().lower().split()
        self.convention = convention[0] if convention else None
        self.default_base = (ticks(s3.get("default base", "")) or [None])[0]
        self.excluded = [glob_re(g) for g in re.findall(r"':!([^']+)'", self.sections.get("2", {}).get("artifact exclusion pathspec", ""))]
        s21 = self.sections.get("21", {})
        self.hunt = bool(s21.get("hunt", "").strip())
        self.hunt_paths = [glob_re(g) for g in ticks(s21.get("hunt paths", ""))]
        money = self.sections.get("11", {}).get("money", "")
        self.money_unreadable = "money" in self.sections.get("11", {}) and not ticks(money)
        self.money_prefix = ticks(money)[0] if "path prefix" in money and ticks(money) else None
        pattern = ticks(money)[0].replace("\\|", "|") if ticks(money) and not self.money_prefix else None
        self.money = re.compile(pattern) if pattern else None


def matches(globs: list[re.Pattern], path: str) -> bool:
    return any(g.match(path) for g in globs)


# ---- the PR body ----------------------------------------------------------------------------------

def section(body: str, heading: str, stop_marker: str | None = None) -> str | None:
    lines, out, on = body.splitlines(), [], False
    for line in lines:
        if not on:
            if re.match(r"^## %s[ \t]*$" % re.escape(heading), line):
                on = True
            continue
        if line.startswith("## ") or (stop_marker and line.startswith(stop_marker)):
            break
        out.append(line)
    return "\n".join(out) if on else None


# ---- the conditions -------------------------------------------------------------------------------

def header(spec: str) -> str:
    """The spec's header: every line before its first `## ` heading. merge: and base: live there."""
    out = []
    for line in spec.splitlines():
        if line.startswith("## "):
            break
        out.append(line)
    return "\n".join(out)


def flag(pr, local: Profile, basep: Profile | None, specs: dict[str, str | None]) -> None:
    labels = {l["name"] for l in pr["labels"]}
    if "adw:hold" in labels:
        raise Hold(1, "the PR has the adw:hold label")
    values = {}
    for path, text in specs.items():
        if text is None:
            raise Hold(1, "spec %s is not at the head %s" % (path, pr["headRefOid"][:7]))
        m = re.search(r"^merge:[ \t]*(auto|hold)[ \t]*(#.*)?$", header(text), re.M)
        if not m:
            raise Hold(1, "spec %s has no merge: line (omitted = hold)" % path)
        values[path] = m.group(1)
    if len(set(values.values())) > 1:
        raise Hold(1, "the specs disagree on merge: (%s)" % ", ".join("%s %s" % (p, v) for p, v in values.items()))
    if "hold" in values.values():
        raise Hold(1, "the spec says merge: hold")
    for where, prof in (("the local profile", local), ("the profile on %s" % pr["baseRefName"], basep)):
        if prof is None:
            raise Hold(1, "%s is missing" % where)
        if prof.auto is None:
            raise Hold(1, "%s has no auto-merge default row" % where)
        if prof.auto != "on":
            raise Hold(1, "auto-merge default is %s in %s" % (prof.auto, where))


def listing(repo: str, path: str, ref: str, pattern: re.Pattern) -> list[str]:
    """File paths in one directory of `repo` at `ref` whose name matches `pattern`; none when it is absent."""
    out = gh("api", "repos/%s/contents/%s?ref=%s" % (repo, quote(path), ref), missing_ok=True)
    if out is None:
        return []
    try:
        rows = json.loads(out)
    except ValueError:
        return []
    return sorted(r["path"] for r in rows if isinstance(r, dict) and r.get("type") == "file" and pattern.match(r.get("name", "")))


def base_profile(a, pr) -> Profile | None:
    """The profile as the PR's base branch has it: the split folder (plus the rules files) when that
    exists, else the single file."""
    ref = pr["baseRefName"]
    paths = listing(a.repo, PROFILE_DIR, ref, re.compile(r".*\.md$"))
    paths.sort(key=lambda p: (not p.endswith("/shared.md"), p))  # shared.md first, as adw_profile.files does
    if paths:
        paths += sorted(listing(a.repo, RULES_DIR, ref, re.compile(r"adw-rules-(?:project|conventions)\.md$")), reverse=True)  # project, then conventions
        texts = [contents(a.repo, p, ref) for p in paths]
        return Profile("\n\n".join(t for t in texts if t is not None))
    text = contents(a.repo, PROFILE_PATH, ref)
    return Profile(text) if text is not None else None


def base(pr, local: Profile, specs: dict[str, str | None]) -> None:
    bases = {m.group(1) for t in specs.values() if t for m in [re.search(r"^base:[ \t]*(\S+)", header(t), re.M)] if m}
    if len(bases) > 1:
        raise Hold(2, "the specs disagree on base: (%s)" % ", ".join(sorted(bases)))
    intent = bases.pop() if bases else local.default_base
    if pr["baseRefName"] != intent:
        raise Hold(2, "the PR's base %s is not the intent's base %s" % (pr["baseRefName"], intent))
    if local.production and pr["baseRefName"] == local.production:
        raise Hold(2, "the PR's base %s is the production branch" % pr["baseRefName"])


def verified(pr) -> None:
    bad = {"adw:blocked", "adw:failed"} & {l["name"] for l in pr["labels"]}
    if bad:
        raise Hold(3, "the PR has the %s label" % sorted(bad)[0])
    m = re.search(r"^[ \t]*verified[ \t]+([0-9a-f]{40})\b", pr["body"], re.M)
    if not m:
        raise Hold(3, "the evidence block has no verified row")
    if m.group(1) != pr["headRefOid"]:
        raise Hold(3, "verified %s is not the head %s" % (m.group(1)[:7], pr["headRefOid"][:7]))


def signoff(pr) -> None:
    """10: the owner signs the design off once per run, before any merge into a base (adw-build §3.2a)."""
    if re.search(r"^[ \t]*visual[ \t]+rows\b.*\bsign-off[ \t]+pending\b", pr["body"], re.M):
        raise Hold(10, "the design sign-off is pending")


def unquote(p: str) -> str:
    """A path as git prints it: plain, or C-quoted ("b/pre\\303\\247o.ts") when it has unusual bytes."""
    if len(p) >= 2 and p[0] == '"' and p[-1] == '"':
        import codecs
        return codecs.escape_decode(p[1:-1].encode("latin-1", "backslashreplace"))[0].decode("utf-8", "replace")
    return p


def side(p: str) -> str | None:
    p = unquote(p.strip())
    if p == "/dev/null":
        return None
    return p[2:] if p[:2] in ("a/", "b/") else p


def parse_diff(text: str) -> list[dict]:
    """Each file of a unified diff: every path it names (both sides of a rename or copy) and its added
    lines. Header lines count only before the file's first hunk, so an added line that reads `++ x`
    is content, never a header."""
    files, cur, hunk = [], None, False
    for line in text.splitlines():
        if line.startswith("diff --git "):
            cur, hunk = {"paths": set(), "path": None, "added": []}, False
            files.append(cur)
            rest = line[len("diff --git "):]
            q = re.findall(r'"(?:[^"\\]|\\.)*"', rest)
            halves = q if len(q) == 2 else ([rest[:len(rest) // 2], rest[len(rest) // 2 + 1:]]
                                            if rest[:len(rest) // 2][2:] == rest[len(rest) // 2 + 1:][2:] else [])
            if not halves:
                m = re.match(r"(a/.+) (b/.+)$", rest)
                halves = [m.group(1), m.group(2)] if m else []
            cur["paths"].update(x for x in map(side, halves) if x)
            continue
        if cur is None:
            continue
        if not hunk:
            if line.startswith("@@"):
                hunk = True
            elif line.startswith(("--- ", "+++ ")):
                p = side(line[4:])
                if p:
                    cur["paths"].add(p)
                    if line.startswith("+++ "):
                        cur["path"] = p
            else:
                m = re.match(r"(?:rename|copy) (?:from|to) (.+)$", line)
                if m:
                    cur["paths"].add(unquote(m.group(1)))
            continue
        if line.startswith("+"):
            cur["added"].append(line[1:])
    return files


def read_diff(a) -> list[dict]:
    d = run_gh("pr", "diff", str(a.pr), "--repo", a.repo)
    if d.returncode != 0:
        raise Hold(4, "the diff cannot be read: %s" % (d.stderr.strip().splitlines() or ["exit %d" % d.returncode])[-1])
    return parse_diff(d.stdout)


def paths(profiles: list[Profile], files: list[dict]) -> None:
    """Every safety row is read from both the local and the base copy of the profile, the stricter wins."""
    for prof in profiles:
        if not prof.has_protected:
            raise Hold(4, "the profile has no merge-protected paths row with a glob in backticks")
        if prof.money_unreadable:
            raise Hold(4, "the profile's money row has no pattern in backticks")
    for f in files:
        for p in sorted(f["paths"]):
            if any(matches(prof.protected, p) for prof in profiles):
                raise Hold(4, "%s is a merge-protected path" % p)
            if all(matches(prof.excluded, p) for prof in profiles):
                continue
            # Every path, either side of a rename, deletions and binary files included: the money row
            # names files too (`money\.ts`), and a change there needs no money word in its lines.
            for prof in profiles:
                if prof.money_prefix and p.startswith(prof.money_prefix):
                    raise Hold(4, "%s is under the money path %s" % (p, prof.money_prefix))
                if prof.money and prof.money.search(p):
                    raise Hold(4, "%s is a money file" % p)
    for f in files:
        path = f["path"]
        if path is not None and all(matches(prof.excluded, path) for prof in profiles):
            continue
        # A test source never ships, so a money word in it (an assertion, a test name) changes no money:
        # AXCMedApp #807 and #768 held for one. Every path of the file (both sides of a move) must be a test
        # source in every profile (the stricter wins); a money file name above still holds.
        if f["paths"] and all(matches(prof.tests, p) for prof in profiles for p in f["paths"]):
            continue
        for line in f["added"]:
            for prof in profiles:
                if prof.money and prof.money.search(line):
                    raise Hold(4, "%s adds a money line: %s" % (path or "a file", line.strip()[:80]))


def github(a, pr) -> None:
    state = pr.get("mergeable")
    for n in range(UNKNOWN_QUERIES):
        if state == "MERGEABLE":
            break
        if state != "UNKNOWN":
            raise Hold(5, "GitHub says the PR is %s" % state)
        if n == UNKNOWN_QUERIES - 1 or over_budget():
            raise Hold(5, "mergeable is still UNKNOWN after %d queries" % (n + 1))
        time.sleep(POLL)
        state = json.loads(gh("pr", "view", str(a.pr), "--repo", a.repo, "--json", "mergeable,mergeStateStatus"))["mergeable"]
    for n in range(PENDING_QUERIES):
        p = run_gh("pr", "checks", str(a.pr), "--repo", a.repo, "--json", "name,bucket")
        if not p.stdout.strip():
            if "no checks reported" in p.stderr:
                return
            raise GateError("gh pr checks: %s" % (p.stderr.strip().splitlines() or ["exit %d" % p.returncode])[-1])
        checks = json.loads(p.stdout)
        failed = [c["name"] for c in checks if c["bucket"] in ("fail", "cancel")]
        if failed:
            raise Hold(5, "check %s failed" % ", ".join(failed))
        pending = [c["name"] for c in checks if c["bucket"] == "pending"]
        if not pending:
            return
        if n == PENDING_QUERIES - 1 or over_budget():
            raise Hold(5, "check %s still pending after %d queries" % (", ".join(pending), n + 1))
        time.sleep(POLL)


def walk(pr) -> None:
    body, head7 = pr["body"], pr["headRefOid"][:7]
    result = section(body, "Smoke result")
    if result is None or not result.strip():
        raise Hold(7, "the PR has cases and no ## Smoke result")
    first = next(l for l in result.splitlines() if l.strip())
    if re.search(r"^\W*(smoke )?not run(nable)?\b", result, re.M) or re.search(r"\bnot run(nable)?\b", first):
        raise Hold(7, "the walk did not run: %s" % first.strip()[:100])
    m = re.search(r"\bwalk (\d+) at ([0-9a-f]{7})\b", first)
    if not m:
        raise Hold(7, "## Smoke result has no walk line")
    if m.group(2) != head7:
        raise Hold(7, "the last walk is at %s, not the head %s" % (m.group(2), head7))
    if "unaudited" in first:
        raise Hold(7, "the walk is unaudited: %s" % first.split("unaudited", 1)[1].strip(" :")[:80])
    rows = re.findall(r"^[ \t]*smoke[ \t]+(walk \d+ .*)$", body, re.M)
    if not rows:
        raise Hold(7, "the evidence block has no smoke walk row")
    audit = re.search(r"\baudit (\S+)", rows[-1])
    if not audit or audit.group(1) != "0":
        raise Hold(7, "the smoke row's audit is %s" % (audit.group(1) if audit else "missing"))
    checked = {}
    for line in result.splitlines():
        m = re.match(r"^[ \t]*(?:(?:[-*+]|\d+[.)])[ \t]+)?(valid|unchecked|refuted|polish|fixed):[ \t]*(\S*)", line)
        if not m:
            continue
        if m.group(1) in ("valid", "unchecked"):
            raise Hold(7, "a defect is not cleared: %s" % line.strip()[:80])
        if m.group(1) == "fixed" and "unconfirmed" in line:
            raise Hold(7, "a fix is not confirmed by a walk: %s" % line.strip()[:80])
        checked.setdefault(m.group(2).rstrip(",:"), set()).add(m.group(1))
    devices = re.search(r" · devices ([^·]+?)[ \t]*(?: · |$)", first)
    if not devices:
        raise Hold(7, "the walk line names no devices")
    tokens = [t for t in re.split(r"[,\s]+", devices.group(1)) if t]
    for line in result.splitlines():
        r = re.match(r"^\s*(?:[-*+]\s+)?\|?\s*([DG])(\d+)\s*\|", line)
        if not r:
            continue
        rid = r.group(1) + r.group(2)
        if r.group(1) == "D":
            if re.search(r"\bblocking\b", line):
                raise Hold(7, "%s was called blocking by the walk" % rid)
            # A defect passes only as polish, or with a refuted: or polish: line; anything else holds.
            if not re.search(r"\|\s*polish\s*\|", line) and not checked.get(rid, set()) & {"refuted", "polish"}:
                raise Hold(7, "%s has no check line that clears it" % rid)
        if r.group(1) == "G":
            ac = re.search(r"\bAC-\d+\b", line)
            if ac:
                raise Hold(7, "%s is a gap on %s" % (rid, ac.group(0)))
            for t in tokens:
                if re.search(r"(?<![\w-])%s(?![\w-])" % re.escape(t), line, re.I):
                    raise Hold(7, "%s is a gap on the walked device %s" % (rid, t))


def ui_test(profiles: list[Profile], names: list[str], why: str) -> None:
    for prof in profiles:
        if prof.ui is None:
            raise Hold(9, "%s, and the profile has no UI paths row" % why)
    for p in names:
        if any(matches(prof.ui, p) for prof in profiles):
            raise Hold(9, "%s, but the diff touches the UI path %s" % (why, p))


def screens(a, pr, profiles: list[Profile], names: list[str]) -> None:
    body = pr["body"]
    listed = section(body, "Screens")
    none = re.search(r"^Screens: none — +\S", listed if listed is not None else body, re.M)
    if none:
        ui_test(profiles, names, "Screens: none")
        return
    if listed is None:
        raise Hold(8, "the PR has cases and no ## Screens list")
    rows = re.findall(r"^- (SCREEN-\d+) · .+ · ([^·\n]+)$", listed, re.M)
    for line in listed.splitlines():
        if re.match(r"^\s*[-*+]?\s*SCREEN-\d+", line) and not re.match(r"^- SCREEN-\d+ · .+ · [^·]+$", line):
            raise Hold(8, "a ## Screens line is not a row: %s" % line.strip()[:80])
    if not rows:
        raise Hold(8, "the ## Screens list is empty")
    out = gh("api", "repos/%s/issues/%d/comments" % (a.repo, a.pr), "--paginate", "--jq", ".[] | {id: .id, body: .body}")
    comments = parse_comments(out)
    marked = [c for c in comments if str(c.get("body", "")).startswith("<!-- adw-screens head=")]
    if not marked:
        raise Hold(8, "no screens comment on the PR")
    text = marked[-1]["body"]
    m = re.match(r"<!-- adw-screens head=([0-9a-f]{40})", text)
    if not m or m.group(1) != pr["headRefOid"]:
        raise Hold(8, "the screens comment is for %s, not the head %s" % ((m.group(1)[:7] if m else "no head"), pr["headRefOid"][:7]))
    for sid, devs in rows:
        for d in [x.strip().lower() for x in devs.split(",") if x.strip()]:
            if "![%s · %s](" % (sid, d) not in text:
                raise Hold(8, "no image for %s · %s" % (sid, d))


def parse_comments(out: str) -> list[dict]:
    out = out.strip()
    if not out:
        return []
    try:
        data = json.loads(out)
        return data if isinstance(data, list) else [data]
    except ValueError:
        return [json.loads(line) for line in out.splitlines() if line.strip()]


def no_cases() -> None:
    raise Hold(9, "the body has neither ## Smoke cases nor a Smoke: none line")


def hunt_owed(specs: dict[str, str | None], profiles: list[Profile], names: list[str]) -> str | None:
    """11: why the PR owes a bug hunt, or None. The spec header decides; with no `e2e:` line, Hunt paths do."""
    levels = {}
    for path, text in specs.items():
        if text is None:
            raise Hold(11, "spec %s is not at the head" % path)
        lines = re.findall(r"^e2e:(.*)$", header(text), re.M)
        values = [re.match(r"[ \t]*(walk|hunt)[ \t]*(#.*)?$", line) for line in lines]
        if len(lines) > 1 or not all(values):
            raise Hold(11, "spec %s needs one e2e: line that reads walk or hunt" % path)
        levels[path] = values[0].group(1) if values else None
    if len(set(levels.values())) > 1:
        raise Hold(11, "the specs disagree on e2e: (%s)"
                   % ", ".join("%s %s" % (p, v or "none") for p, v in levels.items()))
    level = next(iter(levels.values()), None)
    if level:
        return "the spec says e2e: hunt" if level == "hunt" else None
    if not any(prof.hunt for prof in profiles):
        return None
    for name in sorted(names):
        if any(matches(prof.hunt_paths, name) for prof in profiles):
            return "%s matches Hunt paths" % name
    return None


def owes(a) -> int:
    """The build asks here (adw-build §3.9), so it and the gate cannot disagree."""
    pr = view(a, "baseRefName,headRefOid")
    local = Profile(read_local_profile(a.profile))
    specs = {p: contents(a.repo, p, pr["headRefOid"]) for p in a.spec_path}
    basep = base_profile(a, pr)
    try:
        files = read_diff(a)
    except Hold as h:
        raise GateError(h.reason)
    names = sorted({p for f in files for p in f["paths"]})
    why = hunt_owed(specs, [p for p in (local, basep) if p is not None], names)
    print("hunt %s" % why if why else "walk")
    return 0


def hunt(pr, owed: str | None, local: Profile) -> None:
    """11: a PR that owes a hunt has one that ran and left nothing of its own open (adw-build §3.9).
    A PR is hunted once, so the hunt's sha is never compared with the head."""
    result = section(pr["body"], "Bug hunt")
    if result is None and not owed:
        return
    if owed and not local.hunt:
        raise Hold(11, "the PR owes a bug hunt (%s) and this repo cannot hunt yet" % owed)
    if result is None:
        raise Hold(11, "the PR owes a bug hunt (%s) and has no ## Bug hunt" % owed)
    not_run = re.search(r"^\W*hunt not run\b.*$", result, re.M)
    if not_run:
        raise Hold(11, "the hunt did not run: %s" % not_run.group(0).strip()[:100])
    first = next((l for l in result.splitlines() if l.strip()), "")
    if not re.search(r"\bhunt at [0-9a-f]{7}\b", first):
        raise Hold(11, "## Bug hunt has no hunt line")
    audit = re.search(r"\baudit (\S+)", first)
    if not audit or audit.group(1) != "0":
        raise Hold(11, "the hunt's audit is %s" % (audit.group(1) if audit else "missing"))
    cleared = set()
    for line in result.splitlines():
        m = re.match(r"^[ \t]*(?:(?:[-*+]|\d+[.)])[ \t]+)?(valid|unchecked|refuted|polish|fixed|old):[ \t]*(\S*)", line)
        if not m:
            continue
        if m.group(1) in ("valid", "unchecked"):
            raise Hold(11, "a hunt defect is not cleared: %s" % line.strip()[:80])
        if m.group(1) == "fixed" and "unconfirmed" in line:
            raise Hold(11, "a hunt fix is not confirmed: %s" % line.strip()[:80])
        cleared.add(m.group(2).rstrip(",:"))
    # Severity never matters here, unlike condition 7: an `old` blocking row passes.
    for line in result.splitlines():
        r = re.match(r"^\s*(?:[-*+]\s+)?\|?\s*(D\d+)\s*\|", line)
        if r and r.group(1) not in cleared:
            raise Hold(11, "hunt row %s has no check line that clears it" % r.group(1))


RELEASABLE = (7, 8, 9)  # the walk, the screenshots, and `none` lines against the UI paths


def releasable(released: dict, test, *args) -> None:
    """Run one condition. A hold the orchestrator released is noted, not raised; any other one raises."""
    try:
        test(*args)
    except Hold as h:
        if h.n not in released["numbers"]:
            raise
        released["held"].append("%d: %s" % (h.n, h.reason))


def check(a) -> None:
    pr = json.loads(gh("pr", "view", str(a.pr), "--repo", a.repo, "--json",
                       "number,baseRefName,headRefOid,labels,body,mergeable,mergeStateStatus"))
    local = Profile(read_local_profile(a.profile))
    specs = {p: contents(a.repo, p, pr["headRefOid"]) for p in a.spec_path}
    basep = base_profile(a, pr)
    flag(pr, local, basep, specs)
    profiles = [local, basep]
    base(pr, basep, specs)
    verified(pr)
    signoff(pr)
    files = read_diff(a)
    names = sorted({p for f in files for p in f["paths"]})
    paths(profiles, files)
    github(a, pr)
    released = getattr(a, "released", None) or {"numbers": set(), "held": []}
    smoke = section(pr["body"], "Smoke", stop_marker="<!-- /smoke -->")
    if smoke is not None and re.search(r"^### AC-\d+", smoke, re.M):
        releasable(released, walk, pr)
        releasable(released, screens, a, pr, profiles, names)
    elif re.search(r"^Smoke: none — +\S", pr["body"], re.M):
        releasable(released, ui_test, profiles, names, "Smoke: none")
    else:
        no_cases()  # a body with no Smoke section at all is never released: there is nothing to judge
    hunt(pr, hunt_owed(specs, profiles, names), local)  # never released


FLAGS = {"squash": "--squash", "merge": "--merge", "rebase": "--rebase"}


def merge_flag(a, prof: Profile) -> str:
    word = a.flag or prof.convention
    if word not in FLAGS:
        raise GateError("no merge convention: pass --flag, or give repo-profile §3 a merge convention row")
    return FLAGS[word]


def view(a, fields: str) -> dict:
    return json.loads(gh("pr", "view", str(a.pr), "--repo", a.repo, "--json", fields))


def needs(a, *names: str) -> None:
    missing = ["--" + n.replace("_", "-") for n in names if not getattr(a, n)]
    if missing:
        raise GateError("merge%s needs %s" % (" --sub" if a.sub else " --owner" if a.owner else "", " ".join(missing)))


def release_request(a) -> None:
    """--orchestrator takes the held conditions to release and why. It never runs without both."""
    if not a.orchestrator:
        if a.release is not None or a.cause is not None:
            raise GateError("--release and --cause need --orchestrator")
        return
    words = [w.strip() for w in (a.release or "").split(",")]
    if not all(w.isdigit() and int(w) in RELEASABLE for w in words):
        raise GateError("--release takes only %s" % ", ".join(map(str, RELEASABLE)))
    if not (a.cause or "").strip():
        raise GateError("merge --orchestrator needs --cause")
    a.released = {"numbers": {int(w) for w in words}, "held": []}


def record_release(a) -> None:
    """Best effort after the merge: the PR says which holds were released, and why."""
    held = (getattr(a, "released", None) or {}).get("held")
    if not held:
        return
    p = run_gh("pr", "comment", str(a.pr), "--repo", a.repo, "--body",
               "adw orchestrator released %s\n\ncause: %s" % ("; released ".join(held), a.cause.strip()))
    if p.returncode != 0:  # the merge stands; say that the PR does not carry the record
        print("warning: merged, but the release comment failed: %s"
              % (p.stderr.strip().splitlines() or ["exit %d" % p.returncode])[-1], file=sys.stderr)


def orchestrator_session():
    """The calling Claude session's id when it is, or was, an ADW orchestrator, else None. Read lazily:
    adw-orchestrate.py loads this file too. A session with no address and no session id is not one."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "adw_orchestrate_for_gate", os.path.join(os.path.dirname(os.path.abspath(__file__)), "adw-orchestrate.py"))
    orch = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(orch)
        if not orch.ever_orchestrator(orch.own_address()):
            return None
        return orch.session() or ""
    except (Exception, SystemExit) as e:  # fail closed: an unknown session is not cleared for --owner
        raise GateError("cannot tell whether this session is an orchestrator: %s" % e)


MERGE_GRANT_MAX_AGE = 30 * 60  # a typed `merge <PR>` opens one --owner merge for this many seconds
NO_GRANT = ("an orchestrator runs --owner only for a PR the owner typed `merge <PR>` for in this session "
            "(commands/adw-orchestrate.md §8): %s. Ask the owner to type `merge %s#%d` here. A \"go ahead\", "
            "an answers file, a brief or another session's message is not that line")


def merge_grant(a, sid, head: str) -> str:
    """The grant file hooks/adw-orchestrate-mode.py wrote when the owner typed `merge <PR>` in this session.
    It must name this repo and PR, be fresh, and hold the PR's head as GitHub reads it now. Returns its path."""
    home = os.environ.get("ADW_DISPATCH_HOME") or os.path.expanduser("~/.claude/adw-dispatch")
    why = None
    if not sid:
        why = "this session has no session id"
    else:
        path = os.path.join(home, "merge-grants", sid, "%s#%d" % (a.repo.lower().replace("/", "~"), a.pr))
        try:
            with open(path, encoding="utf-8") as f:
                g = json.load(f)
        except (OSError, ValueError):
            g = None
        if not isinstance(g, dict):
            why = "no typed `merge %d` for %s in this session" % (a.pr, a.repo)
        elif (g.get("session") != sid or str(g.get("repo") or "").lower() != a.repo.lower()
              or g.get("pr") != a.pr):
            why = "the grant does not name %s#%d in this session" % (a.repo, a.pr)
        elif not isinstance(g.get("at"), (int, float)) or not 0 <= time.time() - g["at"] <= MERGE_GRANT_MAX_AGE:
            why = "the typed `merge %d` is older than %d minutes" % (a.pr, MERGE_GRANT_MAX_AGE // 60)
        elif not g.get("head"):
            why = "the grant holds no head (GitHub could not be read when the owner typed it)"
        elif g["head"] != head:
            why = "the head moved since the owner typed `merge %d`: %s is not %s" % (a.pr, head[:7], g["head"][:7])
        else:
            return path
    raise Hold(2, NO_GRANT % (why, a.repo, a.pr))


def spend(path: str) -> None:
    """A grant merges once: it is gone before the merge call, so a second call finds none."""
    try:
        os.remove(path)
    except OSError as e:
        raise GateError("cannot spend the merge grant: %s" % e)


def merge(a) -> int:
    release_request(a)
    orch_sid = orchestrator_session() if a.owner else None
    if not re.fullmatch(r"[0-9a-f]{40}", a.head or ""):
        raise GateError("--head must be a full 40-character sha")
    if a.sub:
        needs(a, "slug")
        pr = view(a, "baseRefName,headRefOid,body")
        if pr["baseRefName"] != "adw/%s" % a.slug:
            raise Hold(2, "the sub-PR's base %s is not adw/%s" % (pr["baseRefName"], a.slug))
        if pr["headRefOid"] != a.head:
            raise Hold(3, "head moved: %s is not %s" % (pr["headRefOid"][:7], a.head[:7]))
        m = re.search(r"^[ \t]*verified[ \t]+([0-9a-f]{40})\b", pr["body"], re.M)
        if not m:
            raise Hold(3, "the evidence block has no verified row")
        if m.group(1) != a.head:
            raise Hold(3, "verified %s is not the head %s" % (m.group(1)[:7], a.head[:7]))
        return do_merge(a, "--squash")
    needs(a, "profile") if a.owner else needs(a, "profile", "spec_path", "base")
    local = Profile(read_local_profile(a.profile))
    if not a.owner:
        check(a)
    pr = view(a, "baseRefName,headRefName,headRefOid,labels")
    if not a.owner:
        basep = base_profile(a, pr)
        production = {prof.production for prof in (local, basep) if prof is not None and prof.production}
        if not production:
            raise Hold(2, "no copy of the profile names the production branch, so the base cannot be cleared")
        if pr["baseRefName"] in production:
            raise Hold(2, "the PR's base %s is the production branch" % pr["baseRefName"])
    if a.base and pr["baseRefName"] != a.base:
        raise Hold(2, "base changed: %s is not %s" % (pr["baseRefName"], a.base))
    if pr["headRefOid"] != a.head:
        raise Hold(3, "head moved: %s is not %s" % (pr["headRefOid"][:7], a.head[:7]))
    if not a.owner and "adw:hold" in {l["name"] for l in pr["labels"]}:
        raise Hold(1, "the PR has the adw:hold label")
    head = pr.get("headRefName") or ""
    keep = [local.default_base, local.production, "main", "master", "develop", *local.long_lived]
    if any(k and fnmatch.fnmatchcase(head, k) for k in keep):
        a.delete_branch = False  # a release PR's head is a long-lived branch
    flag = merge_flag(a, local)
    if orch_sid is not None:
        spend(merge_grant(a, orch_sid, pr["headRefOid"]))
    code = do_merge(a, flag)
    if code == 0:
        record_release(a)
    return code


def do_merge(a, flag: str) -> int:
    cmd = ["pr", "merge", str(a.pr), "--repo", a.repo, flag, "--match-head-commit", a.head]
    if a.owner and a.delete_branch:
        cmd.append("--delete-branch")
    err = ""
    for _ in range(2):
        p = run_gh(*cmd)
        err = (p.stderr.strip().splitlines() or ["exit %d" % p.returncode])[-1] if p.returncode else ""
        state = read_back(a)
        if state is None:
            # The merge may have landed: never call it a gate error, and never merge again blind.
            print("hold call — the merge call %s, and the PR could not be read back: check it before anything else"
                  % ("exited 0" if not err else "failed (%s)" % err))
            return 1
        if state.get("state") == "MERGED":
            print("merged %s" % ((state.get("mergeCommit") or {}).get("oid") or "unknown")[:7])
            return 0
        if not err:
            err = "the PR is %s after the merge call" % state.get("state")
            break
    print("hold call — %s" % err)
    return 1


def read_back(a) -> dict | None:
    """The PR's state after a merge call, or None when gh cannot read it three times."""
    for n in range(3):
        try:
            return view(a, "state,mergeCommit")
        except (GateError, ValueError):
            if n < 2:
                time.sleep(min(POLL, 10))
    return None


def git(checkout: str, *args: str) -> str:
    p = subprocess.run(["git", "-C", checkout, *args], capture_output=True, text=True)
    if p.returncode != 0:
        raise GateError("git %s: %s" % (args[0], (p.stderr.strip().splitlines() or ["exit %d" % p.returncode])[-1]))
    return p.stdout


def changed(checkout: str, a: str, b: str) -> set[str]:
    return {n for n in git(checkout, "diff", "--no-renames", "--name-only", a, b).splitlines() if n}


def trial(a) -> int:
    co = a.checkout
    git(co, "fetch", "-q", "origin")
    if subprocess.run(["git", "-C", co, "cat-file", "-e", a.head + "^{commit}"], capture_output=True).returncode != 0:
        git(co, "fetch", "-q", "origin", a.head)
    tip = git(co, "rev-parse", "origin/" + a.base).strip()
    fork = git(co, "merge-base", tip, a.head).strip()
    if tip == fork:
        print("base unmoved")
        return 0
    overlap = sorted(changed(co, fork, tip) & changed(co, fork, a.head))
    if overlap:
        print("hold 6 overlap: %s" % ", ".join(overlap))
        return 1
    tree = os.path.join(co, ".claude", "worktrees", "adw-trial-%s-pr%d" % (a.slug, a.pr))
    if os.path.exists(tree):
        # a run that died before Phase 5 left it: remove it when clean, never with --force
        if git(tree, "status", "--porcelain").strip():
            raise GateError("%s exists from an earlier trial with changes past the merge; /adw:cleanup it" % tree)
        git(co, "worktree", "remove", tree)
    git(co, "worktree", "add", "-q", "--detach", tree, a.head)
    m = subprocess.run(["git", "-C", tree, "merge", "--no-edit", "-q", tip], capture_output=True, text=True)
    if m.returncode != 0:
        files = sorted(n for n in git(tree, "diff", "--name-only", "--diff-filter=U").splitlines() if n)
        subprocess.run(["git", "-C", tree, "merge", "--abort"], capture_output=True)
        git(co, "worktree", "remove", tree)
        print("hold 6 conflict: %s" % (", ".join(files) or (m.stdout + m.stderr).strip().splitlines()[-1]))
        return 1
    print("tree %s base %s" % (tree, tip))
    return 0


def discard(a) -> int:
    status = git(a.tree, "status", "--porcelain")
    if status.strip():
        print("kept %s: it has changes past the merge (%s)" % (a.tree, ", ".join(l[3:] for l in status.splitlines()[:3])))
        return 1
    git(a.checkout, "worktree", "remove", a.tree)
    print("discarded %s" % a.tree)
    return 0


class Parser(argparse.ArgumentParser):
    def error(self, message):
        print("hold 0 gate error: %s" % message)
        sys.exit(2)


def main(argv: list[str]) -> int:
    p = Parser(prog="adw-merge-gate.py")
    sub = p.add_subparsers(dest="cmd", required=True, parser_class=Parser)
    for name in ("check", "owes"):
        c = sub.add_parser(name)
        c.add_argument("--repo", required=True)
        c.add_argument("--pr", type=int, required=True)
        c.add_argument("--profile", required=True)
        c.add_argument("--spec-path", action="append", required=True)
    t = sub.add_parser("trial")
    t.add_argument("--checkout", required=True)
    t.add_argument("--pr", type=int, required=True)
    t.add_argument("--slug", required=True)
    t.add_argument("--base", required=True)
    t.add_argument("--head", required=True)
    d = sub.add_parser("discard")
    d.add_argument("--checkout", required=True)
    d.add_argument("--tree", required=True)
    m = sub.add_parser("merge")
    mode = m.add_mutually_exclusive_group()
    mode.add_argument("--sub", action="store_true")
    mode.add_argument("--owner", action="store_true")
    mode.add_argument("--orchestrator", action="store_true")
    m.add_argument("--release")
    m.add_argument("--cause")
    m.add_argument("--repo", required=True)
    m.add_argument("--pr", type=int, required=True)
    m.add_argument("--head", required=True)
    m.add_argument("--base")
    m.add_argument("--slug")
    m.add_argument("--profile")
    m.add_argument("--spec-path", action="append")
    m.add_argument("--flag", choices=sorted(FLAGS))
    m.add_argument("--delete-branch", action="store_true")
    a = p.parse_args(argv)
    try:
        if a.cmd == "merge":
            return merge(a)
        if a.cmd == "trial":
            return trial(a)
        if a.cmd == "discard":
            return discard(a)
        if a.cmd == "owes":
            return owes(a)
        check(a)
    except Hold as h:
        print("hold %d %s" % (h.n, h.reason))
        return 1
    except (GateError, OSError, ValueError, KeyError) as e:
        print("%s: %s" % ("error" if a.cmd == "owes" else "hold 0 gate error", e))
        return 2
    print("pass")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
