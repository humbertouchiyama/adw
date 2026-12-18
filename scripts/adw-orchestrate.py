#!/usr/bin/env python3
"""The mechanics of orchestrator mode (commands/adw-orchestrate.md).

An orchestrator is a dispatching session that answers its children's approval surfaces. The contract
decides WHAT to answer; this script keeps who owns which child, refuses an answer the policy does not
allow, writes the audit file, and does the pane duties.

  address                                    this session's messaging address
  on | off | status                          the mode, and this orchestrator's children
  adopt <name…>                              take over children already dispatched
  seen <name> <address>                      record a child's address (the `from` of its report)
  answer <name> --round N --answers F [--surface F --decide F]   (a merge word also: --base B --profile P --repo O/R)
  signal <name> (--text T | --clear)         mark the child's pane and notify the owner
  close <name> [--wait S]                    close a finished child's pane, once it has gone idle
  watch [--timeout S] [--ignore NAME]        wait for a child that sits at a dialog, with no model

Exit codes: 0 ok · 1 bad state or input · 2 bad flag · 4 refused by policy. Every check fails closed.
It guards against a slip, not a hostile process: any process of this user can edit the files it reads.
"""
import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, filename))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


dispatch = load("adw_dispatch", "adw-dispatch.py")  # the ledger and herdr
gate = load("adw_gate", "adw-gate.py")  # how a surface line reads
mergegate = load("adw_merge_gate", "adw-merge-gate.py")  # how a profile names the production branch

MODE = os.path.join(dispatch.HOME, "orchestrators.jsonl")
ANSWERS = os.path.join(dispatch.HOME, "answers")
SURFACES = os.path.join(dispatch.HOME, "surfaces")
TITLE_MAX = 28  # the herdr sidebar cuts a long title
SOCKS = os.environ.get("ADW_SOCKS_DIR") or "/tmp/cc-socks"

ADDRESS = re.compile(r"^uds:\S+/(\d+)\.sock$")
QUESTION = re.compile(r"^(Q\d+)(?:\s*\(u\d+\))?\s*[—–-]")  # `Q1 — …` and the unit-tagged `Q1 (u4) — …`


def die(msg, code=1):
    print(f"adw-orchestrate: {msg}", file=sys.stderr)
    sys.exit(code)


def stamp():
    return dispatch.now().strftime("%Y-%m-%dT%H:%MZ")


# --- addresses and the mode ---------------------------------------------------------------

def own_address(pid=None):
    """The socket of the first process above this one that has one: the Claude session itself."""
    pid = pid or os.getpid()
    while pid > 1:
        path = os.path.join(SOCKS, "%d.sock" % pid)
        if os.path.exists(path):
            return "uds:" + path
        p = subprocess.run(["ps", "-o", "ppid=", "-p", str(pid)], capture_output=True, text=True)
        if p.returncode or not p.stdout.strip().isdigit():
            return None
        pid = int(p.stdout.strip())
    return None


def alive(address):
    """A socket file can outlive its session, so the process must exist too."""
    m = ADDRESS.match(address or "")
    if not m or not os.path.exists(address[4:]):
        return False
    try:
        os.kill(int(m.group(1)), 0)
    except ProcessLookupError:
        return False
    except OSError:
        pass
    return True


def mode_on(address):
    state = "off"
    if os.path.exists(MODE):
        with open(MODE, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if isinstance(r, dict) and r.get("address") == address:
                    state = r.get("state")
    return state == "on"


def set_mode(address, state):
    os.makedirs(dispatch.HOME, exist_ok=True)
    with open(MODE, "a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": stamp(), "address": address, "state": state}) + "\n")


def me():
    address = own_address()
    if not address:
        die("this session has no messaging address (no socket in %s)" % SOCKS)
    return address


def need_mode():
    address = me()
    if not mode_on(address):
        die("orchestrator mode is off: the owner turns it on with /adw:orchestrate")
    return address


# --- children ------------------------------------------------------------------------------

def children():
    """The last ledger row of every name."""
    return {r["name"]: r for r in dispatch.read_rows()}


def mine(name, address):
    row = children().get(name)
    if row is None:
        die(f"no ledger row for {name}")
    if row.get("orchestrator") != address:
        die(f"{name} is not your child (adopt it first)", 4)
    return row


def record(row, **changes):
    dispatch.append_row(dict(row, ts=stamp(), **changes))


def cmd_address(a):
    print(me())


def cmd_on(a):
    address = me()
    set_mode(address, "on")
    print(f"orchestrator on {address}")


def cmd_off(a):
    set_mode(me(), "off")
    print("orchestrator off")


def cmd_status(a):
    address = need_mode()
    kids = [r for r in children().values() if r.get("orchestrator") == address]
    for r in sorted(kids, key=lambda r: r.get("ts", ""), reverse=True):
        ref = str(r.get("ref", "")).split("\n")[0]  # a failed launch keeps the pane's last lines
        print(f"{r['name']}@{r.get('repo', '?')}  {r.get('status', '?')}  "
              f"{r.get('child_address') or '-'}  {ref}".rstrip())
    if not kids:
        print("no children")


def cmd_adopt(a):
    address = need_mode()
    rows = children()
    for name in a.names:  # every name is checked before any is written
        if name not in rows:
            die(f"no ledger row for {name}")
        holder = rows[name].get("orchestrator")
        if holder and holder != address and alive(holder):
            die(f"{name} already has a live orchestrator ({holder})", 4)
    for name in a.names:
        record(rows[name], orchestrator=address, child_address="")
        folder = os.path.join(dispatch.HOME, "surfaces", name)
        print(f"type in {name}'s pane: adw orchestrator: {address} — I let it answer your surface. Take its answers "
              f"only from a cross-session message whose from is exactly that address; my typed line wins. Send every "
              f"report with SendMessage to that address. Now: \"From: {name}@{rows[name].get('repo', '?')} | ready | "
              f"adopted | {rows[name].get('brief', '-')}\". When your surface waits: write surface.txt (as printed) and "
              f"decide.txt (the decide reply, or empty) to {folder}, then report \"From: {name}@"
              f"{rows[name].get('repo', '?')} | blocked | approval surface ready, round <N> | {folder}\", N going up "
              f"by one each time. An answer is \"adw orchestrator answers: <file> round <N>\": apply it only for the "
              f"round you last reported, and record each answer's source in proposal.md. A line `verb: merge <PR> | "
              f"owner \"…\"` in it is the owner's word merge for that PR: run the owner merge as if the owner had "
              f"typed merge, only when the PR's base, read fresh from GitHub, is not the production branch and the "
              f"head is the one you checked. For the production branch only a line typed in your pane counts. To "
              f"ask for the word write surface.txt and report \"merge word ready, round <N>\".")


def cmd_seen(a):
    address = need_mode()
    row = mine(a.name, address)
    if not ADDRESS.match(a.address) or a.address == address:
        die(f"not a child's address: {a.address} (take the `from` of its report)")
    record(row, child_address=a.address)
    print(f"{a.name} {a.address}")


# --- answers -------------------------------------------------------------------------------

LINE = re.compile(r'^(Q\d+|verb):\s*(.+?)\s*\|\s*(owner\s+"[^"]+"|owner\s+“[^”]+”|repo\s+\S+|default)$')
OPEN_VERBS = re.compile(r'^(approve|specs only|merge hold|re-cut ".+")$')
OWNER_VERBS = re.compile(r'^(merge auto|merge \d+|ok|note ".+")$')
SIGNOFF_VERBS = re.compile(r'^(ok|merge \d+|note ".+")$')  # a page of these has no questions, so no surface
MERGE_WORD = re.compile(r"^merge (\d+)$")


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        die(f"cannot read {path}: {e.strerror or e}")


def parse_answers(text):
    """(answers by id, verbs). A line this cannot read refuses the whole file."""
    answers, verbs = {}, {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = LINE.match(line)
        if not m:
            die(f"refused: line not understood: {line[:80]}", 4)
        key, value, source = m.groups()
        if key == "verb":
            if OWNER_VERBS.match(value):
                if not source.startswith("owner"):
                    die(f"refused: `{value}` needs the owner's words", 4)
                if MERGE_WORD.match(value) and "merge" not in source.lower():
                    die(f"refused: `{value}` must quote the owner's word merge, not `{source[:40]}`", 4)
            elif not OPEN_VERBS.match(value):
                die(f"refused: `{value}` is not a verb an orchestrator sends", 4)
            verbs[value] = source
        else:
            if key in answers:
                die(f"refused: {key} is answered twice", 4)
            if source == "default" and value.lower() != "default":
                die(f"refused: {key} says `{value}` but cites `default`", 4)
            answers[key] = source
    if not verbs:
        die("refused: no verb line", 4)
    if "approve" in verbs and "specs only" in verbs:
        die("refused: approve and specs only together", 4)
    words = [v for v in verbs if MERGE_WORD.match(v)]
    if words and (len(words) > 1 or answers or any(v not in words and not v.startswith("note ") for v in verbs)):
        die("refused: a merge word stands alone: one PR, no questions, no other verb", 4)
    return answers, verbs


# A base whose first segment reads like a release, deploy or production branch. Such a base is the
# owner's to type in the child's pane, whatever the profile says: a wrong or old profile must not open it.
RELEASE_LIKE = re.compile(r"^(main|master|trunk|live|stable|hotfix(es)?|(prod|production|release|releases|deploy|"
                          r"deployment|staging|stage)([-_.].*)?)$", re.I)


def gh_json(*args):
    try:
        p = subprocess.run(["gh", *args], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as e:
        die(f"refused: gh {' '.join(args[:2])} did not run: {e}", 4)
    if p.returncode != 0:
        die(f"refused: gh {' '.join(args[:2])}: {(p.stderr.strip().splitlines() or ['exit %d' % p.returncode])[-1]}", 4)
    try:
        return json.loads(p.stdout)
    except ValueError:
        die(f"refused: gh {' '.join(args[:2])} gave no JSON", 4)


def clear_merge_base(pr, base, profile, repo, row):
    """The owner's merge word may travel through an orchestrator for a PR into the default base or into a
    feature branch. The production branch, and any base that reads like a release or deploy branch, is
    typed by the owner in the child's pane. Every check fails closed."""
    if not base:
        die("--base is needed with a merge word", 2)
    if not profile:
        die("--profile is needed with a merge word", 2)
    if not repo or not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
        die("--repo OWNER/REPO is needed with a merge word", 2)
    home = row.get("repo_path") or ""
    real = os.path.realpath(profile)
    if not home or not (real + os.sep).startswith(os.path.realpath(home) + os.sep):
        die(f"refused: the profile {profile} is not in the child's repo ({home or 'none recorded'})", 4)
    try:
        prof = mergegate.Profile(mergegate.read_local_profile(profile))
    except mergegate.GateError as e:
        die(f"refused: {e}", 4)
    if not prof.production:
        die("refused: the profile names no production branch, so the base cannot be cleared", 4)
    remote = subprocess.run(["git", "-C", home, "remote", "get-url", "origin"], capture_output=True, text=True)
    url = remote.stdout.strip().lower()
    if remote.returncode != 0 or not re.search(r"[:/]" + re.escape(repo.lower()) + r"(\.git)?/?$", url):
        die(f"refused: {repo} is not the child's repo ({url or 'no origin'})", 4)
    fresh = gh_json("pr", "view", pr, "-R", repo, "--json", "baseRefName").get("baseRefName")
    if fresh != base:
        die(f"refused: the PR's base on GitHub is {fresh}, not {base}", 4)
    if base == prof.production:
        die(f"refused: {base} is the production branch: the owner types merge in the child's pane", 4)
    if base == prof.default_base:
        return
    if not prof.default_base:
        die("refused: the profile names no default base, so it cannot tell a feature branch from it", 4)
    if RELEASE_LIKE.match(base.split("/")[0]):
        die(f"refused: {base} reads like a release or deploy branch: the owner types merge in the child's pane", 4)
    default = (gh_json("repo", "view", repo, "--json", "defaultBranchRef").get("defaultBranchRef") or {}).get("name")
    if not default:
        die(f"refused: GitHub names no default branch for {repo}", 4)
    if base == default:
        die(f"refused: {base} is GitHub's default branch, but the profile's default base is {prof.default_base}: "
            f"the profile may be wrong", 4)


def open_questions(lines, reply):
    """{id: 'owner' | 'knowledge'}. Only a line that says `knowledge` leaves the owner out."""
    head = [l for l in lines if l.startswith("needs you")]
    if not head:
        die("refused: the surface has no needs you line", 4)
    shown = [m.group(1) for l in lines for m in [QUESTION.match(l)] if m]
    count = re.match(r"^needs you\s+(none|\d+)\b", head[0])
    if not count or len(set(shown)) != (0 if count.group(1) == "none" else int(count.group(1))):
        die("refused: the questions shown do not match the surface's needs you line", 4)
    said = {}
    for line in gate.surface_lines(reply):
        m = re.match(r"^\W*(Q\d+)(?:\s*\(u\d+\))?\W*\|\s*ask(?:\s+(owner|knowledge))?\s*$",
                     line.strip().strip("`").strip())
        if m:
            said.setdefault(m.group(1), set()).add(m.group(2) or "owner")
    return {q: "knowledge" if said.get(q) == {"knowledge"} else "owner" for q in set(shown) | set(said)}


def owner_risks(lines):
    """Surface lines only the owner can approve past."""
    for l in lines:
        if l.startswith(("⚠ owner:", "⚠ no trustworthy gate sees ")) \
                or re.match(r"^(base|extends)\b", l):
            yield l
        elif l.startswith("⚠ spec criteria covered by no unit:") \
                and l.split(":", 1)[1].split("←")[0].strip() != "none":
            yield l


def cmd_answer(a):
    address = need_mode()
    row = mine(a.name, address)
    if not re.fullmatch(r"[A-Za-z0-9._-]+", a.name):
        die(f"bad name: {a.name}")
    if not row.get("child_address"):
        die(f"no address for {a.name} yet: run `seen` with the `from` of its report")
    text = read(a.answers)
    answers, verbs = parse_answers(text)
    words = [m.group(1) for v in verbs for m in [MERGE_WORD.match(v)] if m]
    merging = bool(words)
    if merging:
        clear_merge_base(words[0], a.base, a.profile, a.repo, row)
    if not all(SIGNOFF_VERBS.match(v) for v in verbs):  # a sign-off page has no questions
        if not a.surface or not a.decide:
            die("--surface and --decide are needed to answer an approval surface")
        lines = gate.surface_lines(read(a.surface))
        questions = open_questions(lines, read(a.decide))
        for q, who in sorted(questions.items(), key=lambda kv: int(kv[0][1:])):
            if q not in answers:
                die(f"refused: {q} has no answer", 4)
            if who == "owner" and not answers[q].startswith("owner"):
                die(f"refused: {q} is the owner's, and the answer does not quote the owner", 4)
        if "approve" in verbs and not verbs["approve"].startswith("owner"):
            for risk in owner_risks(lines):
                die(f"refused: approve needs the owner's words while this stands: {risk[:90]}", 4)
    used = [int(m.group(1)) for f in (os.listdir(ANSWERS) if os.path.isdir(ANSWERS) else [])
            for m in [re.fullmatch(re.escape(a.name) + r"-(\d+)\.md", f)] if m]
    if a.round <= max(used, default=0):
        die(f"refused: round {a.round} is not above the last round {max(used)}", 4)
    os.makedirs(ANSWERS, exist_ok=True)
    path = os.path.join(ANSWERS, f"{a.name}-{a.round}.md")
    with open(path, "x", encoding="utf-8") as f:
        f.write(f"# adw orchestrator answers · {a.name} · round {a.round}\n"
                f"# orchestrator {address} · {stamp()}\n" + (f"# base {a.base}\n" if merging else "")
                + f"\n{text.strip()}\n")
    print(f"send to: {row['child_address']}")
    print(f"adw orchestrator answers: {path} round {a.round}")


# --- panes ---------------------------------------------------------------------------------

def agent(name):
    """(status, pane id) of the child's agent, or (None, None) when herdr has no such agent."""
    ok, data, _ = dispatch.herdr("agent", "get", name)
    if not ok:
        return None, None
    return dispatch.dig(data, "result", "agent", "agent_status"), dispatch.dig(data, "result", "agent", "pane_id")


def pane_title(name, text):
    """What a waiting pane says: the question or the risk itself, so the owner can pick it out of a list.
    `text` is `<name> Q<n>` or `<name> approve`. The subject is read from the child's surface file: it is
    data, so only printable characters, cut short. Anything unreadable gives `waits: <name>`."""
    fallback = f"waits: {name}"
    m = re.fullmatch(re.escape(name) + r" (Q\d+|approve|merge \d+)\b.*", text.strip())
    if not m or not re.fullmatch(r"[A-Za-z0-9._-]+", name):
        return fallback
    if m.group(1).startswith("merge "):
        return f"merge PR {m.group(1)[6:]}"
    try:
        with open(os.path.join(SURFACES, name, "surface.txt"), encoding="utf-8", errors="replace") as f:
            lines = gate.surface_lines(f.read())
    except OSError:
        return fallback
    key = m.group(1)
    if key == "approve":
        risk = next(owner_risks(lines), None)
        subject = re.sub(r"^⚠\s*(owner:)?\s*", "", risk) if risk else None
    else:
        subject = next((q.group(1) for l in lines for q in [re.match(rf"^{key}(?:\s*\(u\d+\))?\s*[—–-]\s*(.+?)(?:\s+default:.*)?$", l)] if q), None)
    subject = " ".join("".join(c for c in (subject or "") if c.isprintable()).split())
    if not subject:
        return fallback
    title = f"{key} {subject}"
    return title if len(title) <= TITLE_MAX else title[:TITLE_MAX - 1].rstrip() + "…"


def cmd_signal(a):
    mine(a.name, need_mode())
    _, pane = agent(a.name)
    if pane:
        label = ["--clear-title"] if a.clear else ["--title", pane_title(a.name, a.text)]
        dispatch.herdr("pane", "report-metadata", pane, "--source", "adw", *label)
    if a.clear:
        return print("cleared")
    ok, _, raw = dispatch.herdr("notification", "show", f"adw: {a.name} waits for you", "--body", a.text)
    print("signalled" if pane else "signalled (no pane found)", end="")
    print("" if ok else f"; the notification failed: {raw[:120]}")


def cmd_close(a):
    row = mine(a.name, need_mode())
    if row.get("status") != "done" or not row.get("ref"):
        die(f"kept: {a.name} has not finished with a result (status {row.get('status')})", 4)
    end = time.time() + a.wait
    status, pane = agent(a.name)
    while status == "working" and time.time() < end:  # its `done` report is sent before its turn ends
        time.sleep(a.interval)
        status, pane = agent(a.name)
    if status not in ("idle", "done") or not pane:
        die(f"kept: {a.name}'s pane is {status or 'not found'}", 4)
    ok, _, raw = dispatch.herdr("pane", "close", pane)
    if not ok:
        die(f"pane close {pane}: {raw[:200]}")
    print(f"closed {a.name} ({pane})")


def cmd_watch(a):
    address = need_mode()
    end = time.time() + a.timeout
    ignore = set(a.ignore)  # a name stays ignored only until its child leaves the dialog it was ignored at
    while True:
        running = {n: r for n, r in children().items()
                   if r.get("orchestrator") == address and r.get("status") in ("dispatched", "blocked")}
        if not running:
            return print("quiet")
        for name in sorted(running):
            status, _ = agent(name)
            if name in ignore:
                if status == "blocked":
                    continue
                ignore.discard(name)
            if status in (None, "unknown"):
                return print(f"lost {name}")
            if status == "blocked":
                return print(f"blocked {name}")
        if time.time() >= end:
            return print("quiet")
        time.sleep(a.interval)


def main(argv=None):
    p = argparse.ArgumentParser(prog="adw-orchestrate.py")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, fn in (("address", cmd_address), ("on", cmd_on), ("off", cmd_off), ("status", cmd_status)):
        sub.add_parser(name).set_defaults(fn=fn)
    s = sub.add_parser("adopt")
    s.add_argument("names", nargs="+")
    s.set_defaults(fn=cmd_adopt)
    s = sub.add_parser("seen")
    s.add_argument("name")
    s.add_argument("address")
    s.set_defaults(fn=cmd_seen)
    s = sub.add_parser("answer")
    s.add_argument("name")
    s.add_argument("--round", type=int, required=True)
    s.add_argument("--answers", required=True)
    s.add_argument("--surface")
    s.add_argument("--decide")
    s.add_argument("--base")  # with a merge word: the PR's base branch
    s.add_argument("--profile")  # with a merge word: the target repo's profile folder
    s.add_argument("--repo")  # with a merge word: OWNER/REPO, where the script reads the PR's base fresh
    s.set_defaults(fn=cmd_answer)
    s = sub.add_parser("signal")
    s.add_argument("name")
    group = s.add_mutually_exclusive_group(required=True)
    group.add_argument("--text")
    group.add_argument("--clear", action="store_true")
    s.set_defaults(fn=cmd_signal)
    s = sub.add_parser("close")
    s.add_argument("name")
    s.add_argument("--wait", type=int, default=100)  # under the Bash tool's 120 s default
    s.add_argument("--interval", type=int, default=5)
    s.set_defaults(fn=cmd_close)
    s = sub.add_parser("watch")
    s.add_argument("--timeout", type=int, default=540)
    s.add_argument("--interval", type=int, default=20)
    s.add_argument("--ignore", action="append", default=[])
    s.set_defaults(fn=cmd_watch)
    a = p.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
