"""One Claude Code transcript (a main thread or a subagent JSONL) → SessionFacts.

Keeps counts, timestamps and short regex captures (slugs, worktree names) only: no message, prompt,
command or tool-output text survives the parse. Rules from spec §5.1:

- usage is deduped by message.id, keeping the record with the largest output_tokens; the harness
  `cost-state` record is never read (it resets per process);
- a compaction is `manual`, `idle` (a "Compacted while idle" notice within 10 s of the boundary) or
  `limit`;
- session time comes from user and assistant records only (a "Remote Control disconnected" record is
  stamped into every open session);
- background gate runs have no completion record, so only foreground gate time is measured.

Two definitions the old reader (scripts/adw-metrics.sh, design §5.1) encoded, kept for every reader of
the PR evidence block: `review N/2` counts review rounds that APPLIED findings, so `0/2` is a clean
review, not a skipped one; and `progress-conditions` is hyphenated, so a grep for the spaced form
matches nothing and reads like "none fired".
"""
from __future__ import annotations

import collections
import hashlib
import json
import os
import re
from dataclasses import dataclass, field
from datetime import datetime

from .pricing import Usage, is_exact, message_cost, price_of

KNOWN_TYPES = {
    "user", "assistant", "system", "attachment", "queue-operation", "api-request", "api-request-blob",
    "api-request-shape", "bridge-session", "last-prompt", "atis-latch", "mode", "permission-mode", "ai-title",
    "custom-title", "agent-name", "agent-color", "pr-link", "file-history-snapshot", "file-history-delta",
    "history-suppression", "relocated", "worktree-state", "tools-used", "cost-state", "summary", "progress",
    "fork-context-ref", "artifact-autoreact-ledger", "artifact-comment-monitor", "call-started", "session-owner",
    "data-flow-records", "data-flow-incomplete", "api-request-route", "derived-from", "frame-link", "continued-in",
}
CAPTURES = [
    re.compile(r"\.claude/worktrees/([A-Za-z0-9._+-]+)"),
    re.compile(r"\badw/([a-z0-9][a-z0-9.+-]+)"),
    re.compile(r"\[adw ([a-z0-9][a-z0-9.-]+)"),
    re.compile(r"/adw(?:-init|-build|-resume|-close|-smoke|:init|:build)?\s+([a-z0-9][a-z0-9-]+)"),  # the plugin names (/adw:build) and the stub names
]
DENIALS = [
    ("doesn't want to proceed", "user_rejected"),
    ("denied by the Claude Code auto mode", "auto_mode_classifier"),
    # the two hook causes also say "no verdict", so they come first
    ("a hook changed this call's input", "hook_rewrite"),
    ("another call in this response was changed", "hook_rewrite_collateral"),   # with or without "by a hook"
    ("classifier gave no verdict", "classifier_no_verdict"),
    ("built-in Claude Code safety", "builtin_safety"),
]
# What scripts/adw-dispatch.py types into a pane: a child's report line (its REPLY_MARK) and the launch prompt.
DISPATCHED = re.compile(r"\[adw-dispatch child report|Read \S+ in full, then execute it\.\s*$")
RUN_SKILL = re.compile(r"/?adw[:-](?:init|build)")
RUN_COMMAND = re.compile(r"<command-name>/?adw[:-](?:init|build)</command-name>")
IDLE_NOTICE = "Compacted while idle"
SOURCE = re.compile(r"^[a-z_]{1,32}$")
TYPE = re.compile(r"^[a-z][a-z-]{0,39}$")
TOOL = re.compile(r"^[A-Za-z_]{1,32}$")
SERVER = re.compile(r"^[A-Za-z0-9_-]{1,32}$")


def tool_key(name) -> str:
    """An MCP tool name is long and sits verbatim in transcripts, so it trips the leak scan: keep the server."""
    if isinstance(name, str) and name.startswith("mcp__"):
        return "mcp__" + safe(name.split("__")[1] if name.count("__") >= 2 else "", SERVER)
    return safe(name, TOOL)


def safe(value, rx: re.Pattern) -> str:
    """Values that become output keys come from transcripts: keep only enum-shaped ones."""
    return value if isinstance(value, str) and rx.match(value) else "other"
INTERRUPT = "[Request interrupted by user"
VERSION = re.compile(r"\d+\.\d+\.\d+")
MODEL = re.compile(r"^[a-z][a-z0-9.\[\]-]{0,63}$")
SETTINGS_KEYS = ("autoCompactWindow", "model", "hooks", "modelOverrides")
SETTINGS_ENV = re.compile(r"COMPACT|MODEL")


@dataclass
class SessionFacts:
    path: str
    project_dir: str
    session_id: str
    agent_id: str | None = None
    tool_use_id: str | None = None
    parent_agent_id: str | None = None
    cwd: str | None = None
    branches: collections.Counter = field(default_factory=collections.Counter)
    first_ts: str | None = None
    last_ts: str | None = None
    turn_ts: list = field(default_factory=list)
    usage: dict = field(default_factory=dict)
    compactions: list = field(default_factory=list)
    tool_calls: collections.Counter = field(default_factory=collections.Counter)
    tool_errors: collections.Counter = field(default_factory=collections.Counter)
    tool_errors_only: collections.Counter = field(default_factory=collections.Counter)   # errors that are not denials
    denials: collections.Counter = field(default_factory=collections.Counter)
    human_prompts: list = field(default_factory=list)
    dispatched_prompts: list = field(default_factory=list)   # those of them a script typed, not the owner
    interrupts: list = field(default_factory=list)
    pr_links: list = field(default_factory=list)
    captures: collections.Counter = field(default_factory=collections.Counter)
    dispatches: dict = field(default_factory=dict)
    gate_calls: list = field(default_factory=list)
    background_gate_calls: int = 0
    ran_analyzer: bool = False
    peak_context: int = 0
    unknown_types: collections.Counter = field(default_factory=collections.Counter)
    unknown_models: int = 0
    borrowed_prices: int = 0   # messages priced by an older version's row
    run_starts: list = field(default_factory=list)   # when /adw:init or /adw:build started here
    cc_versions: set = field(default_factory=set)
    bad_lines: int = 0

    @property
    def cost(self) -> float:
        return sum(message_cost(u) for u in self.usage.values())

    @property
    def is_main(self) -> bool:
        return self.agent_id is None


def ts_seconds(ts: str) -> float:
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()


def settings_hash(path: str) -> str | None:
    """A hash of the compaction, model and hook settings only, so a change shows without a value leaving
    the machine. None when the file cannot be read."""
    try:
        with open(os.path.expanduser(path)) as f:
            data = json.load(f)
        kept = {k: data[k] for k in SETTINGS_KEYS if k in data}
        kept["env"] = {k: v for k, v in (data.get("env") or {}).items() if SETTINGS_ENV.search(k)}
    except (OSError, ValueError, AttributeError, TypeError):
        return None
    return hashlib.sha256(json.dumps(kept, sort_keys=True).encode()).hexdigest()[:12]


def models_of(sessions: list) -> set:
    return {safe(u.model, MODEL) for s in sessions for u in s.usage.values()}


def environment(sessions: list, settings_path: str) -> dict:
    """What can move a number besides the contract: harness versions, models, settings."""
    versions = {v for s in sessions for v in s.cc_versions}
    models = models_of(sessions)
    return {"cc_versions": sorted(versions, key=lambda v: tuple(map(int, v.split(".")))), "models": sorted(models),
            "settings_hash": settings_hash(settings_path)}


def capture(text: str, into: collections.Counter) -> None:
    for rx in CAPTURES:
        for m in rx.findall(text or ""):
            into[m] += 1


def text_of(content) -> str:
    if isinstance(content, str):
        return content
    out = []
    for b in content or []:
        if isinstance(b, dict):
            if b.get("type") == "text":
                out.append(b.get("text") or "")
            elif b.get("type") == "tool_result":
                out.append(result_text(b))
    return "\n".join(out)


def result_text(block: dict) -> str:
    c = block.get("content")
    if isinstance(c, str):
        return c
    return " ".join(x.get("text") or "" for x in (c or []) if isinstance(x, dict))


def denial_source(text: str) -> str | None:
    for marker, source in DENIALS:
        if marker in text:
            return source
    if "hook error" in text and ("Block" in text or "BLOCK" in text):
        return "hook_block"
    return None


def read_meta(path: str) -> dict:
    try:
        with open(path[:-len(".jsonl")] + ".meta.json") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def read_session(path: str, gates: dict[str, str]) -> SessionFacts:
    parts = path.split(os.sep)
    if len(parts) >= 4 and parts[-2] == "subagents":
        name = parts[-1][:-len(".jsonl")]
        s = SessionFacts(path=path, project_dir=parts[-4], session_id=parts[-3],
                         agent_id=name[len("agent-"):] if name.startswith("agent-") else name)
        meta = read_meta(path)
        s.tool_use_id = meta.get("toolUseId")
        s.parent_agent_id = meta.get("parentAgentId")
        for k in ("worktreeBranch", "worktreePath"):
            capture(str(meta.get(k) or ""), s.captures)
    else:
        s = SessionFacts(path=path, project_dir=parts[-2], session_id=parts[-1][:-len(".jsonl")])
    gate_rx = {name: re.compile(rx) for name, rx in gates.items()}
    cwds = collections.Counter()
    pending = {}          # gate tool_use id -> (gate, ts)
    tool_names = {}       # tool_use id -> tool name
    boundaries = []       # (ts, trigger)
    idle_notices = []
    last_assistant = None
    with open(path, errors="replace") as f:
        for line in f:
            try:
                o = json.loads(line)
            except ValueError:
                s.bad_lines += 1
                continue
            if not isinstance(o, dict):
                s.bad_lines += 1
                continue
            t = o.get("type")
            ts = o.get("timestamp")
            if t not in KNOWN_TYPES:
                # one that carries a message or usage may hold spend the totals miss: it is named apart
                s.unknown_types[safe(t, TYPE) + ("-with-usage" if "message" in o or "usage" in o else "")] += 1
                continue
            if o.get("gitBranch"):
                s.branches[o["gitBranch"]] += 1
                capture(o["gitBranch"], s.captures)
            version = o.get("version")
            if isinstance(version, str) and VERSION.fullmatch(version):
                s.cc_versions.add(version)
            if o.get("cwd"):
                cwds[o["cwd"]] += 1
                capture(o["cwd"], s.captures)
            if t in ("user", "assistant") and ts:
                s.turn_ts.append(ts)
            if t == "assistant":
                read_assistant(s, o, ts, gate_rx, pending, tool_names)
                last_assistant = ts or last_assistant
            elif t == "user":
                read_user(s, o, ts, last_assistant, pending, tool_names)
            elif t == "system":
                st = o.get("subtype")
                if st == "compact_boundary":
                    boundaries.append((ts, (o.get("compactMetadata") or {}).get("trigger")))
                elif IDLE_NOTICE in str(o.get("content") or ""):
                    idle_notices.append(ts)
            elif t == "pr-link" and o.get("prNumber") is not None:
                s.pr_links.append((o.get("prRepository"), int(o["prNumber"])))
    s.turn_ts.sort()
    if s.turn_ts:
        s.first_ts, s.last_ts = s.turn_ts[0], s.turn_ts[-1]
    if cwds:
        s.cwd = cwds.most_common(1)[0][0]
    for ts, trigger in boundaries:
        if trigger == "manual":
            kind = "manual"
        elif ts and any(n and abs(ts_seconds(n) - ts_seconds(ts)) <= 10 for n in idle_notices):
            kind = "idle"
        else:
            kind = "limit"
        s.compactions.append((ts, kind))
    for u in s.usage.values():
        s.peak_context = max(s.peak_context, u.context)
    return s


def read_assistant(s, o, ts, gate_rx, pending, tool_names) -> None:
    m = o.get("message") or {}
    model = m.get("model")
    if model and model != "<synthetic>":
        u = m.get("usage") or {}
        mid = m.get("id") or o.get("requestId") or o.get("uuid")
        prev = s.usage.get(mid)
        if prev is None or (u.get("output_tokens") or 0) > prev.output:
            cc = u.get("cache_creation") or {}
            w5 = cc.get("ephemeral_5m_input_tokens") or 0
            w1 = cc.get("ephemeral_1h_input_tokens") or 0
            if w5 + w1 == 0:
                w5 = u.get("cache_creation_input_tokens") or 0
            if prev is None and not price_of(model):
                s.unknown_models += 1
            elif prev is None and not is_exact(model):
                s.borrowed_prices += 1
            s.usage[mid] = Usage(model=model, ts=ts or "", input=u.get("input_tokens") or 0,
                                 output=u.get("output_tokens") or 0, cache_read=u.get("cache_read_input_tokens") or 0,
                                 cache_write_5m=w5, cache_write_1h=w1)
    for b in m.get("content") or []:
        if not isinstance(b, dict) or b.get("type") != "tool_use":
            continue
        tid, name, inp = b.get("id"), b.get("name"), b.get("input") or {}
        if tid in tool_names:
            continue
        tool_names[tid] = name
        s.tool_calls[name] += 1
        if name in ("Agent", "Task"):
            caps = collections.Counter()
            capture(str(inp.get("prompt") or "") + " " + str(inp.get("description") or ""), caps)
            s.dispatches[tid] = caps
        elif name == "Skill":
            if RUN_SKILL.fullmatch(str(inp.get("skill") or "")) and ts:
                s.run_starts.append(ts)
        elif name == "Bash":
            cmd = str(inp.get("command") or "")
            capture(cmd, s.captures)
            if "adw-analyze.py" in cmd:
                s.ran_analyzer = True
            gate = next((g for g, rx in gate_rx.items() if rx.search(cmd)), None)
            if gate:
                if inp.get("run_in_background"):
                    s.background_gate_calls += 1
                elif ts:
                    pending[tid] = (gate, ts)


def read_user(s, o, ts, last_assistant, pending, tool_names) -> None:
    m = o.get("message") or {}
    c = m.get("content")
    pdc = o.get("permissionDecision") or {}
    marked = 0
    has_result = False
    if isinstance(c, list):
        for b in c:
            if not isinstance(b, dict) or b.get("type") != "tool_result":
                continue
            has_result = True
            tid = b.get("tool_use_id")
            src = denial_source(result_text(b)) if b.get("is_error") else None
            if tid in pending and ts:
                gate, start = pending.pop(tid)
                # a denied call never ran, so it is not a failed run
                failed = bool(b.get("is_error")) and not src and pdc.get("decision") != "reject"
                s.gate_calls.append((gate, start, ts_seconds(ts) - ts_seconds(start), failed))
            if b.get("is_error"):
                s.tool_errors[tool_key(tool_names.get(tid))] += 1
                if src:
                    s.denials[src] += 1
                    marked += 1
                elif pdc.get("decision") != "reject":
                    s.tool_errors_only[tool_key(tool_names.get(tid))] += 1
    if pdc.get("decision") == "reject" and not marked:
        # a rejected call usually also carries a marker in its error text; count the denial once
        s.denials["permissionDecision:" + safe(pdc.get("source"), SOURCE)] += 1
    text = text_of(c) if not has_result else ""
    if INTERRUPT in text_of(c):
        s.interrupts.append(ts)
    if ts and RUN_COMMAND.search(text):
        s.run_starts.append(ts)
    human = (o.get("origin") or {}).get("kind") == "human" or o.get("promptSource") == "typed"
    if human and not o.get("isMeta") and not has_result:
        s.human_prompts.append((ts, last_assistant))
        if DISPATCHED.match(text.lstrip()):
            s.dispatched_prompts.append((ts, last_assistant))
        capture(text, s.captures)
        if text.lstrip().startswith("/adw-analyze"):
            s.ran_analyzer = True
