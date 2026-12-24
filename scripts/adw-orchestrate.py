#!/usr/bin/env python3
"""The mechanics of orchestrator mode (commands/adw-orchestrate.md).

An orchestrator is a dispatching session that answers its children's approval surfaces. The contract
decides WHAT to answer; this script keeps who owns which child, refuses an answer the policy does not
allow, writes the audit file, and does the pane duties.

  address                                    this session's messaging address
  on | off | status                          the mode, and this orchestrator's children
  ended --session ID                         the SessionEnd hook: that session's mode goes off
  adopt <name…>                              take over children already dispatched
  seen <name> <address>                      record a child's address (the `from` of its report), or check it
  ingest <name> [--pr O/R#N] [--result P]     write the child's surface questions as the owner's items
  resolve                                    settle the items the owner answered by number (`#7 yes`)
  board [--watch] [--json]                   the runs and the owner's items
  answer <name> --round N --answers F [--surface F --decide F]   (a merge word also: --base B --profile P --repo O/R)
  signal <name> (--text T | --clear)         record what the owner is shown and notify the owner
  close <name> [--wait S] [--pr O/R#N…]      close a finished child's pane, once it has gone idle
  resume <name>                              open a closed child's session again in a new pane
  wait <name> (--until-merged O/R#N | --done)   hold a child until a PR merges; `watch` says when
  watch [--timeout S] [--ignore NAME]        wait for a child that sits at a dialog, or a PR a child waits for

Exit codes: 0 ok · 1 bad state or input · 2 bad flag · 4 refused by policy. Every check fails closed.
It guards against a slip, not a hostile process: any process of this user can edit the files it reads.
"""
import argparse
import datetime
import importlib.util
import json
import os
import re
import shlex
import signal as signals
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
itemstore = load("adw_items", "adw-items.py")  # the owner's numbered items

MODE = os.path.join(dispatch.HOME, "orchestrators.jsonl")
GRANTS = os.path.join(dispatch.HOME, "orchestrate-grants")  # hooks/adw-orchestrate-mode.py writes them
SIGNALS = os.path.join(dispatch.HOME, "signals.jsonl")  # every escalation `signal` showed the owner
GRANT_MAX_AGE = 30 * 60  # a typed /adw:orchestrate opens `on` for this many seconds, once
ANSWERS = os.path.join(dispatch.HOME, "answers")
SURFACES = os.path.join(dispatch.HOME, "surfaces")
WATCHES = os.path.join(dispatch.HOME, "watch")  # <address pid>.json: the one watch of that session
SOCKS = os.environ.get("ADW_SOCKS_DIR") or "/tmp/cc-socks"

ADDRESS = re.compile(r"^uds:\S+/(\d+)\.sock$")
TAG = gate.TAG  # `(u4)`, `(procedures)`: a tag in brackets after a question's id
QUESTION = re.compile(r"^(Q\d+)" + TAG + r"\s*[—–-]")  # `Q1 — …`, `Q1 (u4) — …`, `Q12 (procedures) — …`
# A line shaped like a question row (an id, maybe marks or a tag, then a dash) that QUESTION cannot read:
# `Q4 [u4] —`, `**Q4** —`. A prose line that starts with an id (`Q2 depends on Q1`) is not one.
ROW_LIKE = re.compile(r"^\W*Q\d+\W*(?:\[[^\]]*\]|\([^)]*\))?\W*?[—–-]\s")
UNTIL = re.compile(r"^([\w.-]+/[\w.-]+)#(\d+)$")
SIGNAL_EVERY = 60 * 60  # a pending owner item is shown again at most this often
UNSEEN_AFTER = 3  # GitHub failures in a row before `watch` says it cannot see a waited PR
PR_REF = re.compile(r"(?:https://github\.com/([\w.-]+/[\w.-]+)/pull/|(?<![\w./-])([\w.-]+/[\w.-]+)#)(\d+)")
SESSION_ID = re.compile(r"^[A-Za-z0-9._-]{1,128}$")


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


def session():
    """This Claude session's id. A pid is reused after a session ends; a session id is not."""
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    return sid if SESSION_ID.match(sid) else None


def mode_rows():
    rows = []
    if os.path.exists(MODE):
        with open(MODE, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if isinstance(r, dict):
                    rows.append(r)
    return rows


def last_mode(address):
    rows = [r for r in mode_rows() if r.get("address") == address]
    return rows[-1] if rows else {}


def mode_on(address, sid=None):
    """On only for the session that turned it on: a later session that reuses the pid starts off, and a
    row written before session ids were stored counts as off."""
    r = last_mode(address)
    sid = sid or session()
    return r.get("state") == "on" and bool(sid) and r.get("session") == sid


def holder_on(address):
    """Another orchestrator still holds its children: its process lives and its session did not end."""
    r = last_mode(address)
    return alive(address) and r.get("state") == "on" and bool(r.get("session"))


def ever_orchestrator(address=None, sid=None):
    """True when this session has been an orchestrator at any time, also after `off`, or when its address
    holds a mode row from before session ids were stored. adw-merge-gate.py then refuses `--owner` without the owner's typed `merge <PR>`."""
    sid = sid or session()
    rows = mode_rows()
    if sid and any(r.get("session") == sid and r.get("state") == "on" for r in rows):
        return True
    if address:
        mine = [r for r in rows if r.get("address") == address]
        if mine and mine[-1].get("state") == "on" and not mine[-1].get("session"):
            return True
    return False


def set_mode(address, state, sid=None):
    os.makedirs(dispatch.HOME, exist_ok=True)
    with open(MODE, "a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": stamp(), "address": address, "session": sid or session() or "",
                            "state": state}) + "\n")


def take_grant(sid):
    """The hook wrote the grant when the owner typed /adw:orchestrate in this session. `on` spends it."""
    path = os.path.join(GRANTS, sid)
    try:
        age = time.time() - os.stat(path).st_mtime
        os.remove(path)
    except OSError:
        return False
    return 0 <= age <= GRANT_MAX_AGE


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


def record(name, address, **changes):
    """Append the child's last row with `changes`, under the ledger lock, while it is still this
    orchestrator's: a `finish` the child writes at the same moment is never dropped. Every row written here
    drops the child's `finished` mark: it stands only while the child's own `finish` is the last row, and
    only then may `watch` close the pane."""
    def change(last):
        row = last.get(name)
        if row is None:
            die(f"no ledger row for {name}")
        if row.get("orchestrator") != address:
            die(f"{name} is not your child (adopt it first)", 4)
        new = dict(row, ts=stamp(), **changes)
        new.pop("finished", None)
        if row.get("status") in ("done", "failed") and changes.get("status") == "answered":
            new["status"] = row["status"]  # the child's own end wins over an answer sent beside it
        return [new]
    return dispatch.update_rows(change)[0]


def cmd_address(a):
    print(me())


def cmd_on(a):
    address = me()
    sid = session()
    if not sid:
        die("no session id (CLAUDE_CODE_SESSION_ID): the mode is tied to the session that turned it on")
    granted = take_grant(sid)  # spent also when the mode is on already, so no grant lies unused
    if mode_on(address, sid):
        return print(f"orchestrator on {address}")
    if not granted:
        die("refused: only a line the owner types turns the mode on. Ask the owner to type /adw:orchestrate "
            "in this session; a skill call, a brief or a message never does", 4)
    set_mode(address, "on", sid)
    print(f"orchestrator on {address}")
    open_board(address)


def cmd_off(a):
    set_mode(me(), "off")
    print("orchestrator off")


def cmd_ended(a):
    """The SessionEnd hook: every address this session turned on goes off."""
    on = {r.get("address") for r in mode_rows() if r.get("session") == a.session and r.get("state") == "on"}
    for address in sorted(x for x in on if x):
        r = last_mode(address)
        if r.get("state") == "on" and r.get("session") == a.session:
            set_mode(address, "off", a.session)
            print(f"orchestrator off {address}")


def cmd_status(a):
    address = need_mode()
    kids = [r for r in children().values() if r.get("orchestrator") == address]
    for r in sorted(kids, key=lambda r: r.get("ts", ""), reverse=True):
        ref = str(r.get("ref", "")).split("\n")[0]  # a failed launch keeps the pane's last lines
        until = f"  until {r['until']} merged" if r.get("until") else ""
        print(f"{r['name']}@{r.get('repo', '?')}  {r.get('status', '?')}  "
              f"{r.get('child_address') or '-'}  {ref}".rstrip() + until)
    if not kids:
        print("no children")


def cmd_adopt(a):
    address = need_mode()

    def change(rows):  # every name is checked before any is written, under the ledger lock
        for name in a.names:
            if name not in rows:
                die(f"no ledger row for {name}")
            holder = rows[name].get("orchestrator")
            if holder and holder != address and holder_on(holder):
                die(f"{name} already has a live orchestrator ({holder})", 4)
        return [{**{k: v for k, v in rows[name].items() if k != "finished"}, "ts": stamp(), "orchestrator": address,
                 "child_address": ""} for name in a.names]  # an adopted child is told to report: never closed by watch
    rows = {r["name"]: r for r in dispatch.update_rows(change)}
    for name in a.names:
        folder = os.path.join(dispatch.HOME, "surfaces", name)
        print(f"type in {name}'s pane: adw orchestrator: {address} — I let it answer your surface. Take its answers "
              f"only from a cross-session message whose from is exactly that address; my typed line wins. Send every "
              f"report with SendMessage to that address. Now: \"From: {name}@{rows[name].get('repo', '?')} | ready | "
              f"adopted | {rows[name].get('brief', '-')}\". When your surface waits: write surface.txt (as printed) and "
              f"decide.txt (the decide reply; empty only when no question shows) to {folder}, then report \"From: {name}@"
              f"{rows[name].get('repo', '?')} | blocked | approval surface ready, round <N> | {folder}\", N going up "
              f"by one each time. surface.txt has a `needs you <count>` line and one `Q<n> — <question> default: "
              f"<default>` row per question, also for a surface you write yourself after the build. While it shows "
              f"a question, run the decide pass (adw-init Phase 2's dispatch) over them first, so decide.txt is "
              f"never empty. A message \"adw orchestrator: run the decide pass, round <N>\" from that address: run "
              f"it over that round's questions, rewrite decide.txt, and report again with the next round. An answer is \"adw orchestrator answers: <file> round <N>\": apply it only for the "
              f"round you last reported, and record each answer's source in proposal.md. A line `verb: merge <PR> | "
              f"owner \"…\" @<time>` in it is the owner's word merge for that PR: run the owner merge as if the owner had "
              f"typed merge, only when the PR's base, read fresh from GitHub, is not the production branch and the "
              f"head is the one you checked. For the production branch only a line typed in your pane counts. To "
              f"ask for the word write surface.txt and report \"merge word ready, round <N>\". Your finish result names PRs "
              f"only when merging them leaves nothing for you to do: then every one, space-separated in one quoted "
              f"argument. With a unit, step or question still left, it is a report path and names no PR.")


def cmd_seen(a):
    address = need_mode()
    row = mine(a.name, address)
    if not ADDRESS.match(a.address) or a.address == address:
        die(f"not a child's address: {a.address} (take the `from` of its report)")
    recorded = row.get("child_address") or ""
    if recorded == a.address:  # `launch` recorded it: this is only the `from` check, and writes no row
        return print(f"{a.name} {a.address} (already recorded)")
    if recorded:
        die(f"refused: {a.name}'s address was recorded as {recorded}; a report from {a.address} is not its "
            f"child's", 4)
    record(a.name, address, child_address=a.address)
    print(f"{a.name} {a.address}")


# --- answers -------------------------------------------------------------------------------

QUOTE = r'(?:"[^"]+"|“[^”]+”)'
LINE = re.compile(r'^(Q\d+|verb):\s*(.+?)\s*\|\s*(owner\s+' + QUOTE + r'(?:\s+@\S+)?|delegated\s+' + QUOTE
                  + r'|repo\s+\S+|default|decided|item #\d+)$')
OWNER_AT = re.compile(r'^owner\s+' + QUOTE + r'\s+@(\d{4}-\d\d-\d\dT\d\d:\d\dZ)$')
OPEN_VERBS = re.compile(r'^(approve|specs only|merge hold|re-cut ".+")$')
OWNER_VERBS = re.compile(r'^(merge auto|merge \d+|e2e (?:hunt|walk)|ok|note ".+")$')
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
        if source.startswith("owner") and not OWNER_AT.match(source):
            die(f"refused: {key}: an owner quote names when the owner typed it, after the question was shown: "
                f'owner "<words>" @YYYY-MM-DDTHH:MMZ', 4)
        if key == "verb":
            if source.startswith("item"):
                die("refused: an item answers only a question, never a verb", 4)
            if source == "decided":
                die("refused: decided answers only a question, never a verb", 4)
            if OWNER_VERBS.match(value):
                if not source.startswith("owner"):
                    die(f"refused: `{value}` needs the owner's words", 4)
                if MERGE_WORD.match(value) and "merge" not in source.lower():
                    die(f"refused: `{value}` must quote the owner's word merge, not `{source[:40]}`", 4)
                if value.startswith("e2e ") and value[4:] not in source.lower():
                    die(f"refused: `{value}` must quote the owner's word {value[4:]}, not `{source[:40]}`", 4)
            elif not OPEN_VERBS.match(value):
                die(f"refused: `{value}` is not a verb an orchestrator sends", 4)
            verbs[value] = source
        else:
            if key in answers:
                die(f"refused: {key} is answered twice", 4)
            if source == "default" or source.startswith("repo"):
                die(f"refused: {key}: the source `{source.split()[0]}` answers no question (repo and default never do); "
                    f"a question the decide reply decided takes `decided`, any other the owner's words", 4)
            answers[key] = source
    if not verbs:
        die("refused: no verb line", 4)
    if "approve" in verbs and "specs only" in verbs:
        die("refused: approve and specs only together", 4)
    if "e2e hunt" in verbs and "e2e walk" in verbs:
        die("refused: e2e hunt and e2e walk together", 4)
    words = [v for v in verbs if MERGE_WORD.match(v)]
    if words and (len(words) > 1 or answers or any(v not in words and not v.startswith("note ") for v in verbs)):
        die("refused: a merge word stands alone: one PR, no questions, no other verb", 4)
    return answers, verbs


# A base whose first segment reads like a release, deploy or production branch. Unless the profile names it
# as the default base, it is the owner's to type in the child's pane: a profile that forgot it must not open it.
RELEASE_LIKE = re.compile(r"^(main|master|trunk|live|stable|uat|qa|prd|rc|(hotfix|prod|release|deploy|staging|stage).*)$",
                          re.I)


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
    """{id: 'decided' | 'owner' | 'ask' | 'undecided'}, read only by adw-gate's `decided()`. `decided`: the
    decide reply decided it, so the source `decided` (or the owner's words) answers it. `owner`: the reply
    says `ask`, `ask owner` or `ask knowledge`, so only the owner's own words answer it. `ask`: the reply does
    not list it: the owner's words, or the owner's delegation. `undecided`: the reply is empty."""
    head = [l for l in lines if l.startswith("needs you")]
    shown = [m.group(1) for l in lines for m in [QUESTION.match(l)] if m]
    for l in lines:  # a question row in a shape this cannot read is refused, never dropped
        if ROW_LIKE.match(l) and not QUESTION.match(l):
            die(f"refused: a question row this cannot read: {l[:80]} (write it `Q<n> — …` or `Q<n> (tag) — …`)", 4)
    if head:
        count = re.match(r"^needs you\s+(none|\d+)\b", head[0])
        if not count or len(set(shown)) != (0 if count.group(1) == "none" else int(count.group(1))):
            die("refused: the questions shown do not match the surface's needs you line", 4)
    elif not shown:  # a surface written after the build may have no needs you line: its Q rows count
        die("refused: the surface has no needs you line and shows no question", 4)
    if shown and not reply.strip():  # no decide pass ran: every question is the owner's, and only the owner's words answer it
        return {q: "undecided" for q in set(shown)}
    done, ask = gate.decided(reply)  # an id both asked and decided is asked
    kind = {**{q: "decided" for q in done}, **{q: "owner" for q in ask}}
    return {q: kind.get(q, "ask") for q in set(shown) | ask}


def signal_key(value):
    """The escalation an owner-quoted verb answers: `merge <PR>`, the sign-off, or the surface's approve."""
    if MERGE_WORD.match(value):
        return value
    if value == "ok" or value.startswith("note "):
        return "signoff"
    return "approve"


def last_answer_time(name):
    times = [os.stat(os.path.join(ANSWERS, f)).st_mtime for f in (os.listdir(ANSWERS) if os.path.isdir(ANSWERS) else [])
             if re.fullmatch(re.escape(name) + r"-\d+\.md", f)]
    return max(times, default=0)


def shown(name, address):
    """{key: epoch} of what `signal` showed the owner for this child since the last answer sent to it."""
    since, out, sid = last_answer_time(name), {}, session()
    if os.path.exists(SIGNALS):
        with open(SIGNALS, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if (isinstance(r, dict) and r.get("name") == name and r.get("orchestrator") == address
                        and r.get("session") == sid and isinstance(r.get("epoch"), (int, float)) and r["epoch"] > since):
                    out.setdefault(r.get("key"), r["epoch"])
    return out


def check_bound(key, source, signals):
    """An owner quote answers only what the owner was shown: `signal` recorded the escalation before the
    time the quote names, and that time is not in the future."""
    when = OWNER_AT.match(source).group(1)
    try:
        typed = datetime.datetime.strptime(when, "%Y-%m-%dT%H:%MZ").replace(tzinfo=datetime.timezone.utc).timestamp()
    except ValueError:
        die(f"refused: {key}: @{when} is not a time", 4)
    if typed > time.time() + 60:
        die(f"refused: {key}: @{when} is in the future", 4)
    if key not in signals:
        die(f"refused: {key} quotes the owner, but it was never escalated to the owner since the last answer: "
            f"print its needs you line and run signal for it first (§5)", 4)
    if signals[key] // 60 * 60 > typed:
        die(f"refused: {key}: the quote @{when} is older than the escalation the owner saw", 4)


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
    if row.get("status") == "closed":
        die(f"{a.name} is closed: `resume {a.name}` opens its session again")
    if not row.get("child_address"):
        die(f"no address for {a.name} yet: run `seen` with the `from` of its report")
    text = read(a.answers)
    answers, verbs = parse_answers(text)
    signals = shown(a.name, address)
    for key, source in [*answers.items(), *((signal_key(v), s) for v, s in verbs.items())]:
        if source.startswith("owner"):
            check_bound(key, source, signals)
    words = [m.group(1) for v in verbs for m in [MERGE_WORD.match(v)] if m]
    merging = bool(words)
    if merging:
        clear_merge_base(words[0], a.base, a.profile, a.repo, row)
    questions, lines = {}, []
    if not all(SIGNOFF_VERBS.match(v) for v in verbs):  # a sign-off page has no questions
        if not a.surface or not a.decide:
            die("--surface and --decide are needed to answer an approval surface")
        lines = gate.surface_lines(read(a.surface))
        reply = read(a.decide)
        questions = open_questions(lines, reply)
        if reply.strip():  # with no decide pass the child is asked for one, and nothing is the owner's yet
            ingest(a.name, row, lines, reply)
        for q, who in sorted(questions.items(), key=lambda kv: int(kv[0][1:])):
            if q not in answers:
                die(f"refused: {q} has no answer", 4)
            if who == "undecided" and not answers[q].startswith(("owner", "item")):
                die(f"refused: decide.txt is empty, but the surface shows {' '.join(sorted(questions, key=lambda x: int(x[1:])))}: "
                    f"send the child \"adw orchestrator: run the decide pass, round <N>\" and answer its next round; "
                    f"when it comes back empty again, every question is the owner's (§4)", 4)
            if answers[q] == "decided" and who != "decided":
                die(f"refused: {q} is not decided by the decide reply: the source decided does not answer it", 4)
            if who == "decided" and not (answers[q] == "decided" or answers[q].startswith(("owner", "item"))):
                die(f"refused: {q} is decided by the decide reply: answer it with the source decided, or with the "
                    f"owner's words", 4)
            if who == "owner" and not answers[q].startswith(("owner", "item")):
                die(f"refused: {q} is the owner's (the decide reply says ask, ask owner or ask knowledge), and the "
                    f"answer does not quote the owner"
                    f"{': a delegation does not answer it' if answers[q].startswith('delegated') else ''}", 4)
            if who == "ask" and not answers[q].startswith(("owner", "delegated", "item")):
                die(f"refused: {q} is the owner's, and the answer quotes neither the owner nor the owner's delegation", 4)
        for q, source in answers.items():
            row_line = next((l for l in lines for m in [QUESTION.match(l)] if m and m.group(1) == q), "")
            ids = {r["id"] for r in itemstore.items()
                   if row_line and (r["run"], r["q"]) == (a.name, q)
                   and (r["text"], r["default"]) == question_parts(row_line)}
            if source.startswith("owner") and row_line and not answers_question(source, row_line, ids):
                die(f"refused: {q}: the quote does not answer the question: the owner types `{q}: <answer>`, or the "
                    f"item's `#<id> yes|no|default` or `#<id>: <text>`", 4)
            if source.startswith("item"):
                value = item_answer(a.name, q, source, lines)
                text = re.sub(r"(?m)^\s*%s:.*$" % q, lambda _: f"{q}: {value} | {source}", text)
        if "approve" in verbs and not verbs["approve"].startswith("owner"):
            for risk in owner_risks(lines):
                die(f"refused: approve needs the owner's words while this stands: {risk[:90]}", 4)
    for q, source in answers.items():  # also an answer to an id the surface does not ask
        if source == "decided" and q not in questions:
            die(f"refused: {q}: the surface shows no such question: the source decided answers only a question "
                f"the surface shows", 4)
        if source == "decided" and questions.get(q) != "decided":
            die(f"refused: {q} is not decided by the decide reply: the source decided does not answer it", 4)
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
    record(a.name, address, status="answered", round=a.round)
    if lines:
        settle_quoted(a.name, lines, answers, verbs)
    print(f"send to: {row['child_address']}")
    print(f"adw orchestrator answers: {path} round {a.round}")


# --- the owner's items ----------------------------------------------------------------------

DEFAULT = re.compile(r"\s+default:\s*")


def repo_of(row):
    """OWNER/REPO of the child's origin, or the ledger's folder name when it has none."""
    home = row.get("repo_path") or ""
    if home:
        p = subprocess.run(["git", "-C", home, "remote", "get-url", "origin"], capture_output=True, text=True)
        m = re.search(r"github\.com[:/]([\w.-]+/[\w.-]+?)(?:\.git)?/?$", p.stdout.strip())
        if p.returncode == 0 and m:
            return m.group(1)
    return row.get("repo", "?")


def screens_url(pr):
    """The URL of the PR's screenshot comment, or `none`: evidence only, so a failure never delays an item."""
    m = UNTIL.match(pr)
    if not m:
        return "none"
    try:
        p = subprocess.run(["gh", "pr", "view", m.group(2), "-R", m.group(1), "--json", "comments"],
                           capture_output=True, text=True, timeout=30)
        found = [c["url"] for c in json.loads(p.stdout)["comments"] if c["body"].startswith("<!-- adw-screens ")]
    except (OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError, AttributeError):
        return "none"
    return found[-1] if p.returncode == 0 and found else "none"


def question_parts(line):
    """(text, default) of a surface question row."""
    body = line[QUESTION.match(line).end():].strip()
    parts = DEFAULT.split(body, 1)
    return parts[0].strip(), parts[1].strip() if len(parts) > 1 else ""


def ingest(name, row, lines, reply, pr="", result=""):
    """One item per question only the owner may answer and per `⚠ owner:` line. A second run adds nothing."""
    kinds = gate.ask_kinds(reply)
    found = []
    for q, who in open_questions(lines, reply).items():
        line = next((l for l in lines for m in [QUESTION.match(l)] if m and m.group(1) == q), None)
        if who != "decided" and line:
            text, default = question_parts(line)
            # a row the decide pass did not classify is never `knowledge`: it may be money
            found.append({"q": q, "text": text, "default": default, "kind": kinds.get(q, "unsorted")})
    done, _ = gate.decided(reply)
    shown = {m.group(1): question_parts(l)[0] for l in lines for m in [QUESTION.match(l)] if m}
    for r in itemstore.items("open"):
        # A plain question a later pass decided is no longer the owner's. One with a kind stays: a `decided`
        # row under items 1 to 7 of the contract's §4 is still the owner's.
        if r["run"] == name and r["q"] in done and shown.get(r["q"]) == r["text"] \
                and r["kind"] in ("knowledge", "unsorted"):
            itemstore.settle(r["id"], "closed", "", itemstore.DECIDED)
    for l in lines:
        if l.startswith("⚠ owner:"):
            text = l.split(":", 1)[1].strip()
            found.append({"q": "risk " + text, "text": text, "default": "", "kind": "risk"})
    if not found:
        return []
    evidence = ""
    if pr or result:
        url = "https://github.com/%s/pull/%s" % UNTIL.match(pr).groups() if UNTIL.match(pr) else "none"
        evidence = f"{url} · screens {screens_url(pr)} · result {result or 'none'}"
    common = {"run": name, "pr": pr, "repo": repo_of(row), "base": row.get("feature") or f"run/{name}",
              "evidence": evidence, "source": "surface", "orchestrator": row.get("orchestrator", ""),
              "session": session() or ""}
    order = lambda i: (0, int(i["q"][1:])) if i["q"].startswith("Q") else (1, 0)
    return [itemstore.add({**common, **i}) for i in sorted(found, key=order)]


def surface_of(name):
    """(surface lines, decide reply). A surface with no decide.txt has an empty reply."""
    folder = os.path.join(SURFACES, name)
    decide = os.path.join(folder, "decide.txt")
    return gate.surface_lines(read(os.path.join(folder, "surface.txt"))), read(decide) if os.path.exists(decide) else ""


def cmd_ingest(a):
    row = mine(a.name, need_mode())
    if a.pr and not UNTIL.match(a.pr):
        die(f"not OWNER/REPO#N: {a.pr}", 2)
    lines, reply = surface_of(a.name)
    if not any(QUESTION.match(l) or ROW_LIKE.match(l) or l.startswith("⚠ owner:") for l in lines):
        return print("no items")  # a merge-word surface asks no question
    out = ingest(a.name, row, lines, reply, a.pr, a.result)
    for r in out:
        print(f"item #{r['id']} {a.name} {r['q'].split()[0]} {r['kind']} {r['state']}: {r['text']}")
    if not out:
        print("no items")


ITEM_GRANTS = lambda: os.path.join(dispatch.HOME, "item-grants")
# `all defaults` settles only these: every other kind needs a line of its own.
BY_ALL = ("knowledge",)


def answerable(item, address):
    """An item of this orchestrator's child, or of a child no live orchestrator holds: whoever settles an
    item must be able to send its answer."""
    holder = (children().get(item["run"]) or {}).get("orchestrator")
    return not holder or holder == address or not holder_on(holder)


def settle_quoted(name, lines, answers, verbs):
    """An owner quote that answered a `knowledge` question resolves its item (spec §4), and the owner's
    `approve` resolves the run's `⚠ owner:` items. Any other answered question stays open, and says so."""
    if verbs.get("approve", "").startswith("owner"):
        for r in itemstore.items("open"):
            if (r["run"], r["kind"]) == (name, "risk"):
                itemstore.settle(r["id"], "answered", "approve", verbs["approve"])
    for q, source in answers.items():
        line = next((l for l in lines for m in [QUESTION.match(l)] if m and m.group(1) == q), None)
        if source.startswith("owner") and line:
            for r in itemstore.items("open"):
                if (r["run"], r["q"], r["text"]) != (name, q, question_parts(line)[0]):
                    continue
                if r["kind"] == "knowledge":
                    itemstore.settle(r["id"], "answered", QUOTED.match(source).group(1), source)
                else:
                    print(f"item #{r['id']} stays open: the owner answers it by number")


def cmd_resolve(a):
    """Spend this session's item grants. The answer is the owner's line, never a file the model wrote."""
    address = need_mode()
    folder = os.path.join(ITEM_GRANTS(), session() or "none")
    names = sorted(os.listdir(folder), key=lambda n: (n == "all", int(n) if n.isdigit() else 0)) \
        if os.path.isdir(folder) else []
    refused = []
    for name in names:
        path = os.path.join(folder, name)
        try:
            with open(path, encoding="utf-8") as f:
                grant = json.load(f)
            os.remove(path)  # spent before it is used: a grant settles once
            fresh = 0 <= time.time() - grant["at"] <= GRANT_MAX_AGE
            answer = str(grant["answer"])
        except (OSError, ValueError, KeyError, TypeError):
            refused.append(f"#{name}: the grant cannot be read")
            continue
        if not fresh:
            refused.append(f"#{name}: the line is older than 30 minutes: the owner types it again")
            continue
        open_items = {r["id"]: r for r in itemstore.items("open")}
        if name == "all":
            picked = [(r, r["default"]) for r in open_items.values()
                      if r["kind"] in BY_ALL and r["default"] and answerable(r, address)]
        elif int(name) in open_items:
            r = open_items[int(name)]
            is_default = answer.strip().lower() in ("default", "default.")
            if not answerable(r, address):
                refused.append(f"#{name}: {r['run']} belongs to another orchestrator: type it in that pane")
                continue
            if is_default and not r["default"]:
                refused.append(f"#{name}: it has no default: the owner types `#{name}: <answer>`")
                continue
            picked = [(r, r["default"] if is_default else answer)]
        else:
            refused.append(f"#{name}: no open item with that number")
            continue
        for r, value in picked:
            done = itemstore.settle(r["id"], "answered", value, "all defaults" if name == "all" else grant["line"])
            print(f"answered #{done['id']} {done['run']} {done['q'].split()[0]}: {value}")
    if not names:
        print("nothing to resolve: a line `#<id> yes|no|default` or `#<id>: <text>` or `all defaults` that the owner types here")
    if refused:
        die("refused: " + "; ".join(refused), 4)


def item_answer(name, q, source, lines):
    """The owner's stored answer behind `item #<id>`, for this run's question as the surface shows it now."""
    number = int(source.split("#")[1])
    row = next((r for r in itemstore.items() if r["id"] == number), None)
    line = next((l for l in lines for m in [QUESTION.match(l)] if m and m.group(1) == q), None)
    if row is None or row["run"] != name or row["q"] != q or line is None or question_parts(line) != (row["text"], row["default"]):
        die(f"refused: {q}: item #{number} is not this question of {name}", 4)
    if row["state"] != "answered":
        die(f"refused: {q}: item #{number} is {row['state']}, not answered", 4)
    return row["answer"]


QUOTED = re.compile(r'^owner\s+["“](.+)["”]')
NAMES_AN_ANSWER = re.compile(r"(?<![\w#])(yes|no|default|approve|Q\d+)(?![\w])", re.I)
ITEM_NUMBER = re.compile(r"(?<![\w#])#(\d+)(?!\w)")


def answers_question(source, row_line, ids=()):
    """An owner quote answers its question: it says yes, no, default, approve, the question's `Q<n>` or one of
    its item numbers `ids`, or it
    is words of the question's own options. A quote of anything else is context."""
    quote = QUOTED.match(source).group(1)
    flat = lambda t: " ".join(t.lower().split()).strip(" .!?")
    numbers = [int(n) for n in ITEM_NUMBER.findall(quote)]
    if numbers:  # `#1 default` answers item 1's question and no other
        return all(n in ids for n in numbers)
    return bool(NAMES_AN_ANSWER.search(quote)) or (len(flat(quote)) >= 3 and flat(quote) in flat(row_line or ""))


def board_text(address):
    runs = {n: r for n, r in children().items() if r.get("orchestrator") == address}
    rows = itemstore.items()
    return itemstore.render(ADDRESS.match(address).group(1), runs, rows, dispatch.now()), runs, rows


def stamps():
    return [os.stat(f).st_mtime_ns if os.path.exists(f) else 0 for f in (dispatch.LEDGER, itemstore.path())]


def cmd_board(a):
    """Read only, so it needs no mode: the board pane is a plain shell that names its orchestrator."""
    address = a.orchestrator or me()
    if not ADDRESS.match(address):
        die(f"not an address: {address}", 2)
    end = time.time() + a.timeout
    seen = None
    while True:
        current = stamps()
        if current != seen:
            seen = current
            try:
                text, runs, rows = board_text(address)
            except itemstore.StoreError as e:
                if not a.watch:
                    raise
                text, runs, rows = str(e), {}, []
            if a.json:
                folder = os.path.join(dispatch.HOME, "board")
                os.makedirs(folder, exist_ok=True)
                with open(os.path.join(folder, ADDRESS.match(address).group(1) + ".json"), "w", encoding="utf-8") as f:
                    json.dump({"at": stamp(), "runs": list(runs.values()), "items": rows}, f, ensure_ascii=False)
            print(("\033[2J\033[H" if a.watch else "") + text, flush=True)
        if not a.watch or time.time() >= end:
            return
        time.sleep(a.interval)


def open_board(address):
    """One herdr pane beside the orchestrator that reprints the board. Best effort: the mode is on without it."""
    pane = os.environ.get("HERDR_PANE_ID")
    if os.environ.get("HERDR_ENV") != "1" or not pane:
        return
    label = "board " + ADDRESS.match(address).group(1)
    ok, data, _ = dispatch.herdr("pane", "list")
    panes = dispatch.dig(data, "result", "panes")
    if not ok or not isinstance(panes, list):
        return print("board pane not opened: herdr did not list the panes")
    if any(isinstance(p, dict) and p.get("label") == label for p in panes):
        return
    ok, data, raw = dispatch.herdr("pane", "split", "--pane", pane, "--direction", "right", "--no-focus")
    new = dispatch.dig(data, "result", "pane", "pane_id")
    if not ok or not isinstance(new, str):
        return print(f"board pane not opened: {raw[:120]}")
    dispatch.herdr("pane", "rename", new, label)
    command = " ".join(shlex.quote(x) for x in (sys.executable, os.path.realpath(__file__), "board", "--watch",
                                                  "--orchestrator", address))
    ok, _, raw = dispatch.herdr("pane", "run", new, command)
    print("board pane opened" if ok else f"board pane not started: {raw[:120]}")


# --- panes ---------------------------------------------------------------------------------

def agent(name):
    """(status, pane id) of the child's agent, or (None, None) when herdr has no such agent."""
    ok, data, _ = dispatch.herdr("agent", "get", name)
    if not ok:
        return None, None
    return dispatch.dig(data, "result", "agent", "agent_status"), dispatch.dig(data, "result", "agent", "pane_id")


def signal_subject(name, key):
    """The question's row as the child's surface.txt shows it now, so a changed question is shown again."""
    if not key.startswith("Q"):
        return ""
    try:
        with open(os.path.join(SURFACES, name, "surface.txt"), encoding="utf-8", errors="replace") as f:
            lines = gate.surface_lines(f.read())
    except OSError:
        return ""
    return next((l for l in lines for m in [QUESTION.match(l)] if m and m.group(1) == key), "")


def signal_key_of(name, text):
    m = re.fullmatch(re.escape(name) + r" (Q\d+|approve|merge \d+|signoff)\b.*", text.strip())
    return m.group(1) if m else None


def recent_signal(name, key, address):
    """The time `signal` last showed the owner this item, within the hour and since the last answer."""
    since = max(last_answer_time(name), time.time() - SIGNAL_EVERY)
    hits = []
    if os.path.exists(SIGNALS):
        with open(SIGNALS, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if (isinstance(r, dict) and r.get("name") == name and r.get("key") == key
                        and r.get("subject", "") == signal_subject(name, key) and r.get("orchestrator") == address and r.get("session") == session()
                        and isinstance(r.get("epoch"), (int, float)) and r["epoch"] > since):
                    hits.append(r)
    return hits[-1] if hits else None


def record_signal(name, text, address):
    """What the owner was shown, so an answer can quote the owner only for it (check_bound)."""
    m = re.fullmatch(re.escape(name) + r" (Q\d+|approve|merge \d+|signoff)\b.*", text.strip())
    if not m:
        return False
    os.makedirs(dispatch.HOME, exist_ok=True)
    with open(SIGNALS, "a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": stamp(), "epoch": time.time(), "orchestrator": address, "session": session(),
                            "name": name, "key": m.group(1), "subject": signal_subject(name, m.group(1))}) + "\n")
    return True


def cmd_signal(a):
    address = need_mode()
    mine(a.name, address)
    key = None if a.clear else signal_key_of(a.name, a.text)
    earlier = key and recent_signal(a.name, key, address)
    if earlier:
        return print(f"not shown again: {a.name} {key} was signalled at {earlier.get('ts')}; a pending item is "
                     f"shown at most once an hour. Say nothing about it in this turn")
    recorded = a.clear or record_signal(a.name, a.text, address)
    if not recorded:
        print(f"recorded no key: the text is not `{a.name} Q<n>`, `{a.name} approve`, `{a.name} merge <PR>` or "
              f"`{a.name} signoff`, so no owner quote can answer it", file=sys.stderr)
    if a.clear:
        return print("cleared")
    _, pane = agent(a.name)  # the pane keeps the name it was given at launch: the owner knows it by that name
    ok, _, raw = dispatch.herdr("notification", "show", f"adw: {a.name} waits for you", "--body", a.text)
    print("signalled" if pane else "signalled (no pane found)", end="")
    print("" if ok else f"; the notification failed: {raw[:120]}")


def prs_of(row):
    """Every PR the ledger row names, as `OWNER/REPO#N`: in its `ref`, and in `prs` (`close --pr`)."""
    text = " ".join([str(row.get("ref") or ""), *map(str, row.get("prs") or [])])
    return sorted({f"{url or short}#{n}" for url, short, n in PR_REF.findall(text)})


def all_merged(prs):
    return bool(prs) and all(pr_state(p) == "MERGED" for p in prs)


def close_child(name, row, wait, interval, extra=()):
    """(0, "closed <name> (<pane>)") once the pane is closed and `closed` is written; (4, "kept: …") when the
    child has not finished or its pane is not idle; (1, "pane close …") when herdr refuses. Never exits."""
    prs = sorted(set(prs_of(row)) | set(extra))
    done = row.get("status") == "done" and row.get("ref")
    if row.get("status") == "closed" or not (done or all_merged(prs)):
        return 4, (f"kept: {name} has not finished (status {row.get('status')}; PRs not all merged: "
                   f"{' '.join(prs) or 'none named'})")
    if row.get("until"):
        return 4, f"kept: {name} waits until {row['until']} merges (`wait {name} --done` ends the wait)"
    end = time.time() + wait
    status, pane = agent(name)
    while status == "working" and time.time() < end:  # its `done` report is sent before its turn ends
        time.sleep(interval)
        status, pane = agent(name)
    if status not in ("idle", "done") or not pane:
        return 4, f"kept: {name}'s pane is {status or 'not found'}"
    sid = dispatch.claude_session(name) or row.get("session_id")  # read now: /clear gives a new one
    ok, _, raw = dispatch.herdr("pane", "close", pane)
    if not ok:
        return 1, f"pane close {pane}: {raw[:200]}"
    record(name, row["orchestrator"], status="closed", **({"session_id": sid} if sid else {}),
           **({"prs": prs} if prs else {}))
    return 0, f"closed {name} ({pane})" + ("" if sid else "; no session id: it cannot be resumed")


def cmd_close(a):
    row = mine(a.name, need_mode())
    for pr in a.pr:
        if not UNTIL.match(pr):
            die(f"not OWNER/REPO#N: {pr}", 2)
    code, msg = close_child(a.name, row, a.wait, a.interval, a.pr)
    if code:
        die(msg, code)
    print(msg)


def cmd_resume(a):
    address = need_mode()
    row = mine(a.name, address)
    if row.get("status") != "closed":
        die(f"{a.name} is {row.get('status')}, not closed: its pane is not to be opened twice", 4)
    if not SESSION_ID.match(str(row.get("session_id") or "")):
        die(f"{a.name} has no session id in the ledger: it cannot be resumed (brief: {row.get('brief', '-')})")
    dispatch.need_herdr()
    beside = os.environ.get("HERDR_PANE_ID")
    if not beside:
        die("HERDR_PANE_ID is not set")
    pane, child, status = dispatch.resume(row, beside, a.timeout_ms)
    # `ref` and `prs` are the finished run's: left in place they would close the follow-up as merged.
    record(a.name, address, status="dispatched", child_address=child or "", kept="", ref="", prs=[])
    print(f"resumed {a.name} ({pane}); send to: {child or f'unknown: find {a.name} with ListAgents, then run `seen`'}")
    if status not in ("idle", "done", "working"):
        print(f"its pane is at a prompt ({status}): the owner answers it there before it takes a message")


def escalated_since_answer(name, moot=()):
    """Any escalation `signal` recorded for this child since the last answer sent to it, by any session:
    the owner may still be about to answer it (a merge word, a question)."""
    since = last_answer_time(name)
    if os.path.exists(SIGNALS):
        with open(SIGNALS, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if isinstance(r, dict) and r.get("name") == name and isinstance(r.get("epoch"), (int, float)) \
                        and r["epoch"] > since and r.get("key") not in moot:
                    return True
    return False


def merge_candidate(name, row):
    """A child that stopped as `blocked` with PRs in its result: `watch` closes it once all of them merged.
    A `merge <PR>` escalation for one of those PRs is moot then; any other escalation keeps the pane."""
    prs = prs_of(row)
    moot = ["merge " + p.rsplit("#", 1)[1] for p in prs]
    return row.get("status") == "blocked" and bool(prs) and untouched(name, row, moot)


def closable(name, row):
    """`watch` closes only a child whose last ledger row is its own `finish` (the `finished` mark, which every
    orchestrator write drops) with status `done`, a result and no PR to wait for; no escalation since its
    last answer; no answer written and no surface written after that `finish`."""
    return row.get("status") == "done" and bool(row.get("ref")) and untouched(name, row)


def untouched(name, row, moot=()):
    """Nothing happened after the child's own `finish` that its pane is still needed for."""
    fin = row.get("finished")
    if row.get("until") or isinstance(fin, bool) or not isinstance(fin, (int, float)):
        return False
    if escalated_since_answer(name, moot) or last_answer_time(name) > fin:
        return False
    try:
        return os.stat(os.path.join(SURFACES, name, "surface.txt")).st_mtime <= fin
    except OSError:
        return True


def pr_state(until):
    """MERGED, CLOSED or OPEN for `OWNER/REPO#N`; None when GitHub does not answer (keep waiting)."""
    repo, pr = UNTIL.match(until).groups()
    try:
        p = subprocess.run(["gh", "pr", "view", pr, "-R", repo, "--json", "state"], capture_output=True,
                           text=True, timeout=30)
        return json.loads(p.stdout).get("state") if p.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired, ValueError, AttributeError):
        return None


def cmd_wait(a):
    address = need_mode()
    row = mine(a.name, address)
    if a.done:
        record(a.name, address, until="")
        return print(f"{a.name} waits for no PR")
    if not UNTIL.match(a.until_merged):
        die(f"not OWNER/REPO#N: {a.until_merged}", 2)
    if row.get("status") in ("failed", "closed"):
        die(f"{a.name} is {row['status']}: no pane is left to start", 4)
    record(a.name, address, until=a.until_merged)
    print(f"{a.name} waits until {a.until_merged} merges; `watch` prints `ready {a.name}` then")


def pid_command(pid):
    """The command line of a live process, or "" when there is none."""
    try:
        p = subprocess.run(["ps", "-p", str(pid), "-o", "command="], capture_output=True, text=True)
    except OSError:
        return ""
    return p.stdout.strip() if p.returncode == 0 else ""


def is_watch_command(cmd):
    """A python process whose arguments hold `adw-orchestrate.py` then `watch`. A shell that runs one
    (`zsh -c python3 … watch`) is not: stopping it would leave the watch running."""
    argv = cmd.split()
    if not argv or not os.path.basename(argv[0]).lower().startswith("python"):
        return False
    return any(argv[i].endswith("adw-orchestrate.py") and argv[i + 1] == "watch" for i in range(1, len(argv) - 1))


def stop_watch(pid, why):
    try:
        os.kill(pid, signals.SIGTERM)
    except OSError:
        return
    print(f"stopped an older watch (pid {pid}, {why})", flush=True)


def claim_watch(address):
    """One watch per session address. `already <pid>` when a watch of this session and this script runs;
    a watch left by another plugin path or an earlier session of this address is stopped, and so is any
    unrecorded watch whose session is this address (2.10.0 recorded none). Then this watch is recorded."""
    path = os.path.join(WATCHES, ADDRESS.match(address).group(1) + ".json")
    me_pid, script, sid = os.getpid(), os.path.realpath(__file__), session() or ""
    fd = dispatch._open_locked()  # the ledger lock: two watches starting at once cannot stop each other
    try:
        try:
            with open(path, encoding="utf-8") as f:
                rec = json.load(f)
        except (OSError, ValueError):
            rec = {}
        pid = rec.get("pid") if isinstance(rec, dict) else None
        recorded = None
        if isinstance(pid, int) and not isinstance(pid, bool) and pid > 1 and pid != me_pid \
                and is_watch_command(pid_command(pid)):
            if rec.get("script") == script and rec.get("session") == sid:
                return f"already {pid}"
            stop_watch(pid, "another plugin path" if rec.get("script") != script else "another session")
            recorded = pid
        try:
            p = subprocess.run(["ps", "-A", "-o", "pid=,command="], capture_output=True, text=True)
            listing = p.stdout.splitlines() if p.returncode == 0 else []
        except OSError:
            listing = []
        for line in listing:
            parts = line.strip().split(None, 1)
            if len(parts) < 2 or not parts[0].isdigit():
                continue
            other = int(parts[0])
            if other not in (me_pid, recorded) and is_watch_command(parts[1]) and own_address(other) == address:
                stop_watch(other, "unrecorded")
        os.makedirs(WATCHES, exist_ok=True)
        tmp = f"{path}.{me_pid}"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"pid": me_pid, "script": script, "session": sid}, f)
        os.replace(tmp, path)
        return None
    finally:
        os.close(fd)


def release_watch(address):
    """Remove the watch record only while it still names this process."""
    path = os.path.join(WATCHES, ADDRESS.match(address).group(1) + ".json")
    try:
        with open(path, encoding="utf-8") as f:
            if json.load(f).get("pid") == os.getpid():
                os.remove(path)
    except (OSError, ValueError, AttributeError):
        pass


def cmd_watch(a):
    address = need_mode()
    msg = claim_watch(address)
    if msg:  # exit 0: a second watch is no refusal of the owner's (exit 4 is the owner's)
        return print(msg)
    signals.signal(signals.SIGTERM, lambda *_: sys.exit(0))  # a newer watch stops this one: release the record
    try:
        watch(a, address)
    finally:
        release_watch(address)


def watch(a, address):
    """A child is `blocked` only when two samples at least --confirm seconds apart both find it at a dialog:
    a prompt that clears by itself is no owner item. A finished child (`closable`) whose pane two samples in
    a row find idle is closed here, and the watch goes on: `closed <name>`, or `kept <name>: <why>` once."""
    end = time.time() + a.timeout
    ignore = set(a.ignore)  # a name stays ignored only until its child leaves the dialog it was ignored at
    since, polled, idle = {}, {}, {}  # name: [first blocked sample, samples] · name: when GitHub was last asked · name: idle samples in a row
    missed = {}  # name: failed `agent get` calls in a row for a closable child
    merged = {}  # (name, its PRs): (when GitHub was last asked, all of them merged) for a merge candidate

    def keep(name, why):
        print(f"kept {name}: {why}", flush=True)
        record(name, address, kept=why)  # drops `finished`: no later watch tries this child again

    while True:
        rows = {n: r for n, r in children().items() if r.get("orchestrator") == address}
        running = {n: r for n, r in rows.items() if r.get("status") in ("dispatched", "blocked", "answered")}
        waiting = {n: r for n, r in rows.items() if UNTIL.match(r.get("until") or "")
                   and r.get("status") not in ("failed", "closed")}
        closing = {n: r for n, r in rows.items() if closable(n, r)}
        for name, row in rows.items():
            if merge_candidate(name, row):
                key = name, tuple(prs_of(row))
                asked, yes = merged.get(key, (-a.pr_interval, False))
                if not yes and time.time() - asked >= a.pr_interval:
                    merged[key] = asked, yes = time.time(), all_merged(key[1])
                if yes:
                    closing[name] = row
        for name in list(idle):
            if name not in closing:
                del idle[name]
        for name in list(missed):
            if name not in closing:
                del missed[name]
        if not running and not waiting and not closing:
            return print("quiet")
        now, changed, recheck = time.time(), False, False  # a child closed or kept: read the ledger again at once
        for name in sorted(waiting):
            if now - polled.get(name, -a.pr_interval) >= a.pr_interval:
                polled[name] = now
                until, row = waiting[name]["until"], waiting[name]
                state = pr_state(until)
                fails = 0 if state else int(row.get("unseen") or 0) + 1
                if state in ("MERGED", "CLOSED"):  # said once: the wait ends here, so no watch says it again
                    record(name, address, until="", unseen=0, released=f"{until} {state.lower()}")
                    return print(f"{'ready' if state == 'MERGED' else 'unmerged'} {name} {until}")
                before = int(row.get("unseen") or 0)
                if (fails == 0 < before) or 0 < fails <= UNSEEN_AFTER:  # no row per poll in a long outage
                    record(name, address, unseen=fails)
                if fails == UNSEEN_AFTER:  # said once per outage; a good answer from GitHub resets it
                    return print(f"unseen {name} {until}")
        for name in sorted(closing):
            status, _ = agent(name)
            if status in (None, "unknown"):
                missed[name] = missed.get(name, 0) + 1
                if missed[name] < 2:  # one failed `agent get` is no gone pane: ask again after a short wait
                    idle[name], recheck = 0, True
                    continue
                keep(name, "its pane is gone")
                running.pop(name, None)
                idle.pop(name, None)
                missed.pop(name, None)
                changed = True
                continue
            missed.pop(name, None)
            idle[name] = idle.get(name, 0) + 1 if status in ("idle", "done") else 0
            if idle[name] < 2:
                continue
            idle.pop(name, None)
            fresh = children().get(name) or {}  # an answer or a wait written since this sample keeps it
            if fresh.get("orchestrator") != address or not (closable(name, fresh) or merge_candidate(name, fresh)):
                continue
            code, msg = close_child(name, fresh, 0, 0)
            changed = True
            running.pop(name, None)  # its pane is closed or kept: not `lost`
            if code == 0:
                print(f"closed {name}" + (f";{msg.split(';', 1)[1]}" if ";" in msg else ""), flush=True)
            else:
                keep(name, msg[len("kept: "):] if msg.startswith("kept: ") else msg)
        for name in sorted(running):
            status, _ = agent(name)
            if name in ignore:
                if status == "blocked":
                    continue
                ignore.discard(name)
            if status in (None, "unknown"):
                return print(f"lost {name}")
            if status != "blocked":
                since.pop(name, None)
                continue
            seen = since.setdefault(name, [now, 0])
            seen[1] += 1
            if seen[1] >= 2 and now - seen[0] >= a.confirm:
                return print(f"blocked {name}")
        if time.time() >= end:
            return print("quiet")
        if recheck:  # a missed child is asked again after a short wait, also when another was closed
            time.sleep(min(a.interval, 1))
        elif not changed:
            time.sleep(a.interval)


def main(argv=None):
    p = argparse.ArgumentParser(prog="adw-orchestrate.py")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, fn in (("address", cmd_address), ("on", cmd_on), ("off", cmd_off), ("status", cmd_status)):
        sub.add_parser(name).set_defaults(fn=fn)
    s = sub.add_parser("ended")
    s.add_argument("--session", required=True)
    s.set_defaults(fn=cmd_ended)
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
    s = sub.add_parser("ingest")
    s.add_argument("name")
    s.add_argument("--pr", default="")  # OWNER/REPO#N, for the evidence line
    s.add_argument("--result", default="")  # the child's Result or report path
    s.set_defaults(fn=cmd_ingest)
    s = sub.add_parser("board")
    s.add_argument("--watch", action="store_true")
    s.add_argument("--json", action="store_true")
    s.add_argument("--orchestrator", default="")  # the board pane: whose runs to show
    s.add_argument("--interval", type=int, default=5)
    s.add_argument("--timeout", type=int, default=7 * 24 * 60 * 60)
    s.set_defaults(fn=cmd_board)
    sub.add_parser("resolve").set_defaults(fn=cmd_resolve)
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
    s.add_argument("--pr", action="append", default=[])  # a PR of the child the ledger does not name
    s.set_defaults(fn=cmd_close)
    s = sub.add_parser("resume")
    s.add_argument("name")
    s.add_argument("--timeout-ms", type=int, default=60000)
    s.set_defaults(fn=cmd_resume)
    s = sub.add_parser("watch")
    s.add_argument("--timeout", type=int, default=540)
    s.add_argument("--interval", type=int, default=20)
    s.add_argument("--ignore", action="append", default=[])
    s.add_argument("--confirm", type=int, default=180)  # a dialog must last this long to count
    s.add_argument("--pr-interval", type=int, default=300)  # how often GitHub is asked about a waited PR
    s.set_defaults(fn=cmd_watch)
    s = sub.add_parser("wait")
    s.add_argument("name")
    group = s.add_mutually_exclusive_group(required=True)
    group.add_argument("--until-merged")
    group.add_argument("--done", action="store_true")
    s.set_defaults(fn=cmd_wait)
    a = p.parse_args(argv)
    try:
        a.fn(a)
    except itemstore.StoreError as e:
        die(str(e))


if __name__ == "__main__":
    main()
