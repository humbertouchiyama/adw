#!/usr/bin/env python3
"""adw-spend.py: what a run costs, against what it was expected to cost (design §4.8, §5.1).

  python3 adw-spend.py estimate --units <n>                       the approval surface's `cost` line
  python3 adw-spend.py start --slug <slug> --t0 <epoch seconds> --built <n>   this session works on this intent from T0 on
  python3 adw-spend.py check --slug <slug> --units <n> --started <k> [--before-unit | --end]
  python3 adw-spend.py raise --slug <slug> --units <n> --started <k>   the owner said go on past the limit
  python3 adw-spend.py base --reports <reports checkout>          the weekly analysis writes the baseline

For `estimate`, `--units` is the units on the surface. For the others it is every unit of the intent, `--started` how many
of them had their build started (with --before-unit, not counting the one about to start), and `--built` how many already had
a PR when this run began. `--built` counts only when it makes the state file: those units were built before anything was
recorded, so they are taken off both numbers.

expected by now = the owner's median cost per unit × (30% of the units, for the planning that comes first, + 70% of the started
ones). When every unit has started, that is units × the median. Every verb but `base` prints ONE line and exits 0, whatever
goes wrong: a broken spend check never stops a run.

  estimate  cost    about $<n> at API prices (8 of 10 runs: $<lo>–$<hi>) · <u> units · walks not included
  start     started
  check     ok <x>× expected by now · $<spent> of $<n> · walks not included
            goal <x>× …   the first time spend is at or past 2×; later checks print `ok`
            limit <x>× …  with --before-unit, when a unit was started and spend is at or past the limit (4×, or what
                          `raise` set); and with --end, when that stopped a unit
  raise     raised to <x>× expected
  any       off — <why>       no baseline on this machine for this repo: nothing to compare with, nothing to report
            unknown — <why>   it should have worked and did not

Spend is each recorded session's transcript and its subagents', from the moment the run started in it, until the run's
report (`--end`) or until another intent started there. A walk runs in a session of its own and is not counted. A model with no price of its own
makes the answer `unknown`: counting it at a guess would hide an overrun. State lives in ~/.claude/adw-dispatch, not in
adw-runs/<slug>/, because a run deletes that folder before its owner can answer. The amounts are private:
they never go into a PR, a commit or a card.
"""
from __future__ import annotations

import argparse
import contextlib
import fcntl
import glob
import json
import os
import re
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from adw_analyze import pricing  # noqa: E402
from adw_analyze.transcripts import read_session, ts_seconds  # noqa: E402

GOAL, LIMIT, RAISE = 2.0, 4.0, 2.0
PLANNING = 0.3   # replayed 2026-12-27: at 0 or 0.15, healthy runs pass 2× early, because planning is paid before the units
WEEKS, MIN_INTENTS, MAX_AGE_DAYS = 8, 20, 60
DAY = 86400
HOME = os.path.expanduser("~/.claude/adw-dispatch")
PROJECTS = os.path.expanduser("~/.claude/projects")
BASE = os.path.join(HOME, "spend-base.json")
STATES = os.path.join(HOME, "spend")
SLUG = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
UNIT = re.compile(r"\bu\d+\b")


class Unknown(Exception):
    pass


class Off(Unknown):
    """Nothing to compare with here. Not a fault."""


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Unknown(message)


def write_json(path: str, data: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        json.dump(data, f, indent=1)
    os.replace(tmp, path)


@contextlib.contextmanager
def locked():
    """Two runs of one owner may start at the same moment, and `start` also closes the other's row."""
    os.makedirs(STATES, exist_ok=True)
    with open(os.path.join(STATES, ".lock"), "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


def repo_name() -> str:
    r = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], capture_output=True, text=True)
    if r.returncode != 0:
        raise Unknown("not in a git checkout")
    return os.path.basename(os.path.dirname(r.stdout.strip()))


def read_base(now: float) -> dict:
    try:
        with open(BASE) as f:
            b = json.load(f)
        b = {**{k: float(b[k]) for k in ("per_unit", "low", "high", "written")}, "intents": int(b["intents"]),
             "prices_as_of": b["prices_as_of"], "repos": list(b["repos"])}
    except FileNotFoundError:
        raise Off("no baseline on this machine")
    except (OSError, ValueError, KeyError, TypeError):
        raise Unknown(f"{BASE} is not readable")
    if repo_name() not in b["repos"]:
        raise Off("the baseline does not cover this repo")
    if b["intents"] < MIN_INTENTS:
        raise Unknown(f"the baseline holds {b['intents']} intents, and {MIN_INTENTS} are needed")
    if now - b["written"] > MAX_AGE_DAYS * DAY:
        raise Unknown(f"the baseline is older than {MAX_AGE_DAYS} days")
    if b["prices_as_of"] != pricing.PRICES_AS_OF:
        raise Unknown("the baseline uses another price table: the next weekly analysis renews it")
    if b["per_unit"] <= 0:
        raise Unknown("the baseline is 0")
    return b


def state_path(slug: str) -> str:
    if not SLUG.fullmatch(slug):
        raise Unknown(f"bad slug {slug}")
    return os.path.join(STATES, f"{re.sub(r'[^A-Za-z0-9._-]+', '-', repo_name())}--{slug}.json")


def read_state(path: str) -> dict:
    try:
        with open(path) as f:
            s = json.load(f)
    except FileNotFoundError:
        return {"spans": [], "limit": LIMIT, "goal_told": False, "limit_hit": False, "prior": None}
    except (OSError, ValueError):
        raise Unknown(f"{path} is not readable")
    if not isinstance(s, dict) or not isinstance(s.get("spans"), list):
        raise Unknown(f"{path} is not readable")
    return s


def session_id() -> str:
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    if not sid:
        raise Unknown("no session id")
    return sid


def is_open(span: dict, sid: str) -> bool:
    return span["session"] == sid and span["end"] is None


def session_files(sid: str) -> list[str]:
    e = glob.escape(sid)
    main = glob.glob(os.path.join(PROJECTS, "*", e + ".jsonl"))
    if not main:
        raise Unknown(f"no transcript of session {sid[:8]}")
    return main + glob.glob(os.path.join(PROJECTS, "*", e, "subagents", "**", "*.jsonl"), recursive=True)


def cost_between(messages, start: float, end: float | None) -> float:
    total = 0.0
    for u in messages:
        if not u.ts or ts_seconds(u.ts) < start or (end is not None and ts_seconds(u.ts) >= end):
            continue
        if not pricing.is_exact(u.model):
            raise Unknown(f"no published price here for {u.model}")
        total += pricing.message_cost(u)
    return total


def spent(state: dict) -> float:
    by_session: dict[str, dict] = {}
    total = 0.0
    for span in state["spans"]:
        sid = span["session"]
        if sid not in by_session:
            # one message can sit in two files of a session (a resumed agent): count its id once
            by_session[sid] = merged(read_session(p, {}) for p in session_files(sid))
        total += cost_between(by_session[sid].values(), span["start"], span["end"])
    return total


def merged(sessions) -> dict:
    out: dict = {}
    for s in sessions:
        for mid, u in s.usage.items():
            if mid not in out or u.output > out[mid].output:
                out[mid] = u
    return out


def counts(a, prior: int) -> tuple[int, int]:
    """(units, started) without the units built before anything was recorded."""
    if a.units < 1 or not 0 <= a.started <= a.units:
        raise Unknown("--units must be 1 or more, and --started from 0 to --units")
    return max(1, a.units - prior), min(max(0, a.started - prior), max(1, a.units - prior))


def cmd_estimate(a) -> str:
    if a.units < 1:
        raise Unknown("--units must be 1 or more")
    b, n = read_base(time.time()), a.units
    return (f"cost    about ${n * b['per_unit']:.0f} at API prices (8 of 10 runs: ${n * b['low']:.0f}–${n * b['high']:.0f}) · "
            f"{n} unit{'s' if n > 1 else ''} · walks not included")


def cmd_start(a) -> str:
    now = time.time()
    if not now - 30 * DAY < a.t0 <= now + 60:
        raise Unknown(f"--t0 {a.t0:.0f} is not a recent `date +%s` stamp")
    if a.built < 0:
        raise Unknown("--built must be 0 or more")
    sid, path = session_id(), state_path(a.slug)
    with locked():
        state = read_state(path)
        if any(is_open(s, sid) for s in state["spans"]):
            return "started"
        for other in glob.glob(os.path.join(STATES, "*.json")):
            if other == path:
                continue
            try:
                o = read_state(other)
                mine = [s for s in o["spans"] if is_open(s, sid)]
            except (Unknown, KeyError, TypeError):
                continue
            for s in mine:
                s["end"] = max(a.t0, s["start"])
            if mine:
                write_json(other, o)
        if state["prior"] is None:
            state["prior"] = a.built
        state["limit_hit"] = False   # a new run: only its own check before a unit sets it again
        # never count the same minutes twice: a session that ended its span starts the next one after it
        start = max([a.t0] + [s["end"] for s in state["spans"] if s["session"] == sid])
        state["spans"].append({"session": sid, "start": start, "end": None})
        write_json(path, state)
    return "started"


def measure(a) -> tuple[str, dict, int, float, str]:
    path = state_path(a.slug)
    base, state = read_base(time.time()), read_state(path)
    if not state["spans"]:
        raise Unknown("no `start` row for this intent")
    prior = state["prior"] or 0
    n, k = counts(a, prior)
    if prior >= a.units:
        raise Off("every unit was built before spend was recorded")
    expected = base["per_unit"] * (PLANNING * n + (1 - PLANNING) * k)
    dollars = spent(state)
    x = dollars / expected
    return path, state, k, x, f"{x:.1f}× expected by now · ${dollars:.0f} of ${expected:.0f} · walks not included"


def cmd_check(a) -> str:
    sid = session_id()
    try:
        path, state, k, x, text = measure(a)
        if not a.end and not any(is_open(s, sid) for s in state["spans"]):
            raise Unknown("this session has no `start` row for this intent")
        hit = a.before_unit and k > 0 and x >= state["limit"]
        if hit or (a.end and state["limit_hit"] and a.started < a.units):
            word = "limit"
        else:
            # the end of a specs-only run has no report to print a goal on: leave it for the build
            word = "goal" if x >= GOAL and not state["goal_told"] and (k or not a.end) else "ok"
        if word != "ok":
            with locked():
                state = read_state(path)
                state["goal_told"], state["limit_hit"] = True, state["limit_hit"] or word == "limit"
                write_json(path, state)
        return f"{word} {text}"
    finally:
        if a.end:
            close_span(a.slug, sid)


def close_span(slug: str, sid: str) -> None:
    path = state_path(slug)
    with locked():
        state = read_state(path)
        mine = [s for s in state["spans"] if is_open(s, sid)]
        for s in mine:
            s["end"] = max(time.time(), s["start"])
        if mine:
            write_json(path, state)


def cmd_raise(a) -> str:
    path, _, _, x, _ = measure(a)
    with locked():
        state = read_state(path)
        state["limit"], state["limit_hit"] = round(max(x, state["limit"]) + RAISE, 1), False
        write_json(path, state)
    return f"raised to {state['limit']:g}× expected"


def baseline(facts, until: float) -> list[float]:
    """Cost per unit, sorted, of the intents whose last PR merged in the last WEEKS weeks, counted as `check` counts:
    whole sessions from the first /adw:init or /adw:build in them."""
    by_session: dict[str, list] = {}
    for s in facts.sessions:
        by_session.setdefault(s.session_id, []).append(s)
    ratios = []
    for i in facts.intents:
        if not i.last_merge or not until - WEEKS * 7 * DAY <= ts_seconds(i.last_merge) <= until:
            continue
        runs = [m for m in i.mains if m.run_starts]
        if not runs:
            continue
        try:
            cost = sum(cost_between(merged(by_session[m.session_id]).values(), min(map(ts_seconds, m.run_starts)), None) for m in runs)
        except Unknown:
            continue
        units = {u for p in i.prs for u in UNIT.findall(f"{p.title} {p.head}")}
        if cost > 0:
            ratios.append(cost / max(1, len(units)))
    return sorted(ratios)


def cmd_base(a) -> str:
    from adw_analyze import config
    from adw_analyze.facts import build_facts
    now = time.time()
    stamp = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
    repos = config.load_sources(config.resolve_reports_dir(a.reports))
    # an intent that merged early in the window started before it: read two more weeks of transcripts
    facts = build_facts(repos, PROJECTS, stamp(now), stamp(now - (WEEKS + 2) * 7 * DAY))
    ratios = baseline(facts, now)
    n = len(ratios)
    tenths = statistics.quantiles(ratios, n=10) if n > 1 else [0.0] * 9
    write_json(BASE, {"schema": 1, "written": now, "per_unit": statistics.median(ratios) if n else 0.0, "low": tenths[0],
                      "high": tenths[8], "intents": n, "weeks": WEEKS, "prices_as_of": pricing.PRICES_AS_OF,
                      "repos": [os.path.basename(r.checkout.rstrip("/")) for r in repos if r.role == "app" and r.checkout]})
    for p in glob.glob(os.path.join(STATES, "*.json")):
        if now - os.path.getmtime(p) > MAX_AGE_DAYS * DAY:
            os.remove(p)
    return f"spend base: {n} intents" + ("" if n >= MIN_INTENTS else f", {MIN_INTENTS} are needed: runs print no estimate")


def parse(argv):
    p = Parser(prog="adw-spend.py")
    sub = p.add_subparsers(dest="verb", required=True, parser_class=Parser)
    for verb in ("estimate", "check", "raise"):
        s = sub.add_parser(verb)
        s.add_argument("--units", type=int, required=True)
        if verb != "estimate":
            s.add_argument("--slug", required=True)
            s.add_argument("--started", type=int, required=True)
        if verb == "check":
            when = s.add_mutually_exclusive_group()
            when.add_argument("--before-unit", action="store_true")
            when.add_argument("--end", action="store_true")
    s = sub.add_parser("start")
    s.add_argument("--slug", required=True)
    s.add_argument("--t0", type=float, required=True)
    s.add_argument("--built", type=int, required=True)
    sub.add_parser("base").add_argument("--reports")
    return p.parse_args(argv)


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    try:
        a = parse(argv)
        print({"estimate": cmd_estimate, "start": cmd_start, "check": cmd_check, "raise": cmd_raise, "base": cmd_base}[a.verb](a))
        return 0
    except Exception as e:  # noqa: BLE001 — fail open: the run goes on, and the line says why
        why = " ".join(str(e).split()) if isinstance(e, Unknown) else f"{type(e).__name__}: {' '.join(str(e).split())}"
        print(f"{'off' if isinstance(e, Off) else 'unknown'} — {why}")
        return 1 if argv[:1] == ["base"] else 0


if __name__ == "__main__":
    sys.exit(main())
