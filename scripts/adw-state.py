#!/usr/bin/env python3
"""adw-state.py: /adw:build's per-PR state transitions, done by code (adw-build §3, §3.4, §3.5).

The orchestrator used to count cycles, compare error signatures, write the evidence block and add
labels from prose, and measured runs drifted: `fix-attempt-4` against a cap of 3, 13 of 28 final
PRs with no evidence block, five `blocked` PRs with no label. Each subcommand prints one line the
orchestrator acts on.

  boundary --slug S --pr N --phase <name> --gates <name=green|red|not-run,...> --wt <worktree>
           --branch <unit branch> --base <BASE> [--repeat] [--red-cmd C --red-test T --red-message M]
           [--env-fault] [--review-cycle R] [--smoke-cycle K] [--smoke-restart] [--pr-state STATE]
      Appends one row to <git-common-dir>/adw-runs/S/prN.jsonl and evaluates §3's six progress
      conditions on the rows so far. Prints
        ok boundary <b>/16 · fix <f>/3 · review <r>/2
        fire <condition> <failed|blocked|stop> — <why>
      The fix cycle is the highest `fix-attempt-N` on <BASE>..<branch> (Phase 0 step 7), never a
      count the caller passes. --repeat: this boundary closes a repeat cycle (a fix cycle, or a
      review pass that pushed); only then does condition 5 apply. --env-fault: §3.3 called this
      red an environment fault, so it is no regression (condition 3).

  evidence --pr N --row <name> --value <text>
      Replaces the `<name>` row of the PR body's evidence block (the fenced block with the
      `contract` row), or adds it before the closing fence, writes the body back, reads it back and
      checks that exactly one `contract` row and the new row are there. Prints `evidence <name>
      written` or `evidence error — <why>`.

  label --pr N --label L
      Adds the label and reads it back. Prints `label <L> on #<N>` or `label error — <why>`.

Exit codes: 0 the line printed is the result (a `fire` line included) · 2 bad input or a call
that failed (`evidence error`, `label error`, not a git checkout).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time

CAP_FIX, CAP_REVIEW, CAP_SMOKE, CAP_BOUNDARIES = 3, 2, 2, 16
STATES = {"green", "red", "not-run"}


def sh(args, cwd=None):
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    return p.returncode, p.stdout.strip(), p.stderr.strip()


def normalise(message):
    """§3 condition 2: strip numeric and quoted-string literals, so `expected 3 to be 4` and
    `expected 3 to be 5` are one signature."""
    m = re.sub(r"\"(?:[^\"\\]|\\.)*\"|'(?:[^'\\]|\\.)*'|`[^`]*`", "<s>", message)
    m = re.sub(r"\b0x[0-9a-fA-F]+\b|\b\d+(?:\.\d+)?\b", "<n>", m)
    return re.sub(r"\s+", " ", m).strip()


def parse_gates(text):
    gates = {}
    for part in filter(None, (p.strip() for p in text.split(","))):
        name, _, state = part.partition("=")
        if state not in STATES or not name:
            raise ValueError("gate %r: want <name>=green|red|not-run" % part)
        gates[name] = state
    return gates


def fix_cycle(wt, base, branch):
    rc, out, err = sh(["git", "-C", wt, "log", "--format=%s", "%s..%s" % (base, branch)])
    if rc:
        raise ValueError("git log %s..%s: %s" % (base, branch, err))
    nums = [int(n) for n in re.findall(r"fix-attempt-(\d+)", out)]
    return max(nums) if nums else 0


def oscillation(wt, base, branch):
    """§3 condition 4: a fix-attempt commit whose tree the branch already had (base included)."""
    rc, out, _ = sh(["git", "-C", wt, "log", "--reverse", "--format=%H\t%T\t%s", "%s^..%s" % (base, branch)])
    if rc:
        rc, out, _ = sh(["git", "-C", wt, "log", "--reverse", "--format=%H\t%T\t%s", "%s..%s" % (base, branch)])
        if rc:
            return None
    seen = {}
    for line in out.splitlines():
        sha, tree, subject = line.split("\t", 2)
        exempt = subject.startswith("Revert") or re.search(r"\bmutation\b.*\brestore|\brestore\b.*\bmutation\b", subject, re.I)
        if tree in seen and re.search(r"fix-attempt-\d+", subject) and not exempt:
            return "%s has the tree of %s" % (sha[:7], seen[tree][:7])
        seen.setdefault(tree, sha)
    return None


def regressed(prev, cur):
    return [g for g, s in cur["gates"].items() if s == "red" and prev["gates"].get(g) == "green"]


def same_triple(a, b):
    if a["head"] != b["head"] or a["pr_state"] != b["pr_state"]:
        return False
    for g in set(a["gates"]) | set(b["gates"]):
        x, y = a["gates"].get(g, "not-run"), b["gates"].get(g, "not-run")
        if "not-run" not in (x, y) and x != y:
            return False
    return True


def evaluate(rows, cur, osc):
    """The first §3 condition that fires, as (n, verdict, why), or None."""
    if cur["fix"] > CAP_FIX:
        return 1, "failed", "fix cycle %d started past the cap of %d" % (cur["fix"], CAP_FIX)
    if cur["review"] > CAP_REVIEW:
        return 1, "stop", "review cycle %d would start: cycle %d's verdict stands (§3.4)" % (cur["review"], CAP_REVIEW)
    if cur["smoke"] > CAP_SMOKE:
        return 1, "blocked", "smoke fix cycle %d would start: a valid row is left (§3.8)" % cur["smoke"]
    reds = [r for r in rows if r.get("sig")]
    if cur.get("sig") and len(reds) >= 2 and reds[-2]["sig"] == cur["sig"] and reds[-2]["fix"] < cur["fix"]:
        return 2, "failed", "the red at fix cycle %d repeats cycle %d's signature: %s" % (cur["fix"], reds[-2]["fix"], cur["sig"])
    if len(rows) >= 3 and not cur["env"] and not rows[-2]["env"]:
        now, before = regressed(rows[-2], cur), regressed(rows[-3], rows[-2])
        if now and before:
            return 3, "failed", "a second consecutive gate regression: %s" % ", ".join(now)
    if osc:
        return 4, "failed", "the branch returned to a tree it had: %s" % osc
    if cur["repeat"] and len(rows) >= 2 and same_triple(rows[-2], cur):
        return 5, "failed", "nothing moved since the last boundary (head, gates, PR state)"
    if cur["count"] > CAP_BOUNDARIES:
        return 6, "blocked", "boundary %d of a cap of %d: re-run /adw:build %s" % (cur["count"], CAP_BOUNDARIES, cur["slug"])
    return None


def boundary(a):
    gates = parse_gates(a.gates)
    rc, common, err = sh(["git", "-C", a.wt, "rev-parse", "--path-format=absolute", "--git-common-dir"])
    if rc:
        raise ValueError("%s is not a git checkout: %s" % (a.wt, err))
    rc, head, err = sh(["git", "-C", a.wt, "rev-parse", a.branch])
    if rc:
        raise ValueError("git rev-parse %s: %s" % (a.branch, err))
    state = a.pr_state
    if state is None:
        if a.pr:
            rc, state, err = sh(["gh", "pr", "view", str(a.pr), "--json", "state", "--jq", ".state"], cwd=a.wt)
            if rc:
                raise ValueError("gh pr view %d: %s" % (a.pr, err))
        else:
            state = "none"
    sig = None
    if a.red_cmd or a.red_test or a.red_message:
        sig = "%s | %s | %s" % ((a.red_cmd or "").strip(), (a.red_test or "").strip(), normalise(a.red_message or ""))
    folder = os.path.join(common, "adw-runs", a.slug)
    os.makedirs(folder, exist_ok=True)
    # before the PR opens, the rows are keyed by the unit branch, so two units never share them
    early = os.path.join(folder, "pre-%s.jsonl" % re.sub(r"[^A-Za-z0-9._-]", "_", a.branch))
    path = os.path.join(folder, "pr%d.jsonl" % a.pr) if a.pr else early
    if a.pr and not os.path.exists(path) and os.path.exists(early):
        os.replace(early, path)  # the boundaries before the PR opened are this PR's history
    rows = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            rows = [json.loads(l) for l in f if l.strip()]
    since = next((i for i in range(len(rows) - 1, -1, -1) if rows[i].get("restart")), None)
    count = (len(rows) - since if since is not None else len(rows)) + 1
    if a.smoke_restart:
        count = 1
    cur = {"slug": a.slug, "phase": a.phase, "epoch": int(time.time()), "head": head, "gates": gates,
           "pr_state": state, "sig": sig, "env": a.env_fault, "repeat": a.repeat,
           "fix": fix_cycle(a.wt, a.base, a.branch), "review": a.review_cycle, "smoke": a.smoke_cycle,
           "restart": a.smoke_restart, "count": count}
    key = ("phase", "head", "gates", "pr_state", "sig", "env", "repeat", "fix", "review", "smoke", "restart")
    if rows and all(rows[-1].get(k) == cur.get(k) for k in key):
        cur, rows = rows[-1], rows[:-1]  # the same call again (a retry): no new boundary
    else:
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(cur) + "\n")
    fired = evaluate(rows + [cur], cur, oscillation(a.wt, a.base, a.branch))
    if fired:
        print("fire %d %s — %s" % fired)
    else:
        print("ok boundary %d/%d · fix %d/%d · review %d/%d" % (cur["count"], CAP_BOUNDARIES, cur["fix"], CAP_FIX,
                                                               a.review_cycle, CAP_REVIEW))
    return 0


FENCE = re.compile(r"^(\s*)```")
CONTRACT = re.compile(r"^\s*contract +[0-9a-f]{7}")


def set_row(body, name, value):
    lines = body.split("\n")
    start = next((i for i, l in enumerate(lines) if CONTRACT.match(l)), None)
    if start is None:
        raise ValueError("the body has no evidence block (no `contract <sha>` row): write it first (§3.5)")
    end = next((i for i in range(start, len(lines)) if FENCE.match(lines[i])), None)
    if end is None:
        raise ValueError("the evidence block has no closing fence")
    indent = re.match(r"^(\s*)", lines[start]).group(1)
    if name == "progress-conditions":
        # a field on the `cycles` line (adw-build §3.5's template), not a row of its own
        for i in range(start, end):
            m = re.match(r"^(.*?\bprogress-conditions\s+).*$", lines[i])
            if m and re.match(r"^\s*cycles\b", lines[i]):
                lines[i] = m.group(1) + value
                return "\n".join(lines), lines[i]
    new = "%s%-10s %s" % (indent, name, value)
    rx = re.compile(r"^\s*%s(?:\s|$)" % re.escape(name))
    for i in range(start, end):
        if rx.match(lines[i]):
            lines[i] = new
            break
    else:
        lines.insert(end, new)
    return "\n".join(lines), new


def evidence(a):
    if not re.match(r"^[a-z][a-z-]*$", a.row):
        raise ValueError("bad row name %r" % a.row)
    rc, body, err = sh(["gh", "pr", "view", str(a.pr), "--json", "body", "--jq", ".body"])
    if rc:
        raise ValueError("gh pr view %d: %s" % (a.pr, err))
    body, line = set_row(body.replace("\r", ""), a.row, a.value)
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f:
        f.write(body)
    try:
        rc, _, err = sh(["gh", "pr", "edit", str(a.pr), "--body-file", f.name])
    finally:
        os.unlink(f.name)
    if rc:
        raise ValueError("gh pr edit %d: %s" % (a.pr, err))
    rc, back, err = sh(["gh", "pr", "view", str(a.pr), "--json", "body", "--jq", ".body"])
    if rc:
        raise ValueError("the body could not be read back: %s" % err)
    lines = back.replace("\r", "").split("\n")
    if sum(1 for l in lines if CONTRACT.match(l)) != 1:
        raise ValueError("the body read back has %d `contract` rows, not 1" % sum(1 for l in lines if CONTRACT.match(l)))
    if line.strip() not in (l.strip() for l in lines):
        raise ValueError("the body read back has no `%s` row as written" % a.row)
    print("evidence %s written" % a.row)
    return 0


def label(a):
    rc, _, err = sh(["gh", "pr", "edit", str(a.pr), "--add-label", a.label])
    if rc:
        raise ValueError("gh pr edit %d --add-label %s: %s" % (a.pr, a.label, err))
    rc, out, err = sh(["gh", "pr", "view", str(a.pr), "--json", "labels", "--jq", "[.labels[].name] | join(\"\\n\")"])
    if rc:
        raise ValueError("the labels could not be read back: %s" % err)
    if a.label not in out.splitlines():
        raise ValueError("%s is not on #%d after the edit" % (a.label, a.pr))
    print("label %s on #%d" % (a.label, a.pr))
    return 0


def main(argv):
    ap = argparse.ArgumentParser(prog="adw-state.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("boundary")
    b.add_argument("--slug", required=True)
    b.add_argument("--pr", type=int, required=True, help="the PR number, or 0 before the PR opens")
    b.add_argument("--phase", required=True)
    b.add_argument("--gates", required=True)
    b.add_argument("--wt", required=True)
    b.add_argument("--branch", required=True)
    b.add_argument("--base", required=True)
    b.add_argument("--repeat", action="store_true")
    b.add_argument("--red-cmd")
    b.add_argument("--red-test")
    b.add_argument("--red-message")
    b.add_argument("--env-fault", action="store_true")
    b.add_argument("--review-cycle", type=int, default=0)
    b.add_argument("--smoke-cycle", type=int, default=0)
    b.add_argument("--smoke-restart", action="store_true")
    b.add_argument("--pr-state")
    e = sub.add_parser("evidence")
    e.add_argument("--pr", type=int, required=True)
    e.add_argument("--row", required=True)
    e.add_argument("--value", required=True)
    l = sub.add_parser("label")
    l.add_argument("--pr", type=int, required=True)
    l.add_argument("--label", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "boundary" and not re.match(r"^[A-Za-z0-9][A-Za-z0-9._-]*$", a.slug):
        ap.error("bad --slug %r" % a.slug)
    try:
        return {"boundary": boundary, "evidence": evidence, "label": label}[a.cmd](a)
    except (ValueError, OSError) as err:
        print("%s error — %s" % (a.cmd, err))
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
