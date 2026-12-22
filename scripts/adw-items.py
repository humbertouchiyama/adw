#!/usr/bin/env python3
"""The owner's items: one numbered list of everything that is the owner's, across repos and runs
(docs/specs/2026-12-19-orchestrator-board-design.md §1). Loaded by adw-orchestrate.py; written by scripts only.

One append-only file. The last row of an id is the item. An unreadable line fails closed: nothing here
may report an item resolved, or number a new one, while a row cannot be read.
"""
import importlib.util
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("adw_dispatch", os.path.join(HERE, "adw-dispatch.py"))
dispatch = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dispatch)  # the ledger lock and the clock

BLOCKS = {"cost": "spend", "production": "deploy", "outside": "send", "data": "real data", "hold": "merge"}
FIELDS = ("run", "pr", "q", "repo", "base", "kind", "text", "default", "if_silent", "evidence", "source",
          "orchestrator", "session")


class StoreError(Exception):
    pass


def path():
    return os.path.join(dispatch.HOME, "items", "items.jsonl")


def _read():
    """{id: last row}."""
    rows = {}
    if not os.path.exists(path()):
        return rows
    with open(path(), encoding="utf-8", errors="replace") as f:
        for number, line in enumerate(f, 1):
            try:
                r = json.loads(line)
                rows[int(r["id"])] = r
            except (ValueError, KeyError, TypeError):
                raise StoreError(f"store unreadable: {path()} line {number}")
    return rows


def items(state=None):
    return [r for _, r in sorted(_read().items()) if state is None or r.get("state") == state]


def _write(row):
    os.makedirs(os.path.dirname(path()), exist_ok=True)
    fd = os.open(path(), os.O_RDWR | os.O_APPEND | os.O_CREAT, 0o644)
    try:
        line = json.dumps(row, ensure_ascii=False) + "\n"
        os.write(fd, line.encode())
    finally:
        os.close(fd)


def _locked(change):
    fd = dispatch._open_locked()  # the ledger lock: two writers cannot give one id twice
    try:
        return change(_read())
    finally:
        os.close(fd)


def add(row):
    """The stored item for `row`. The same question of the same run is the same item; the same question with
    another text is a new one, and closes the open one. An open item takes a kind, PR or evidence it lacked."""
    def change(rows):
        same = [r for r in rows.values() if (r["run"], r["q"]) == (row.get("run"), row.get("q"))]
        for r in reversed(sorted(same, key=lambda r: r["id"])):
            if r["text"] == row.get("text") and r["source"] != "replaced":
                more = {k: row[k] for k in ("pr", "evidence") if row.get(k) and row[k] != r.get(k)}
                if r["kind"] == "knowledge" and row.get("kind") not in (None, "", "knowledge"):
                    more.update(kind=row["kind"], money=row["kind"] == "money", blocks=BLOCKS.get(row["kind"], "develop"))
                if more and r["state"] == "open":
                    r = dict(r, ts=_stamp(), **more)
                    _write(r)
                return r
        for r in same:
            if r["state"] == "open":
                _write(dict(r, ts=_stamp(), state="closed", source="replaced"))
        new = {k: row.get(k, "") for k in FIELDS}
        kind = new["kind"] = new["kind"] or "knowledge"
        new.update(id=max(rows, default=0) + 1, ts=_stamp(), money=kind == "money",
                   blocks=BLOCKS.get(kind, "develop"), state="open", answer="")
        _write(new)
        return new
    return _locked(change)


def settle(item_id, state, answer, source):
    """Resolve one open item. Refuses an unknown id, a resolved one, and a state that resolves nothing."""
    if state not in ("answered", "closed"):
        raise StoreError(f"not a resolved state: {state}")

    def change(rows):
        row = rows.get(item_id)
        if row is None:
            raise StoreError(f"no item #{item_id}")
        if row.get("state") != "open":
            raise StoreError(f"item #{item_id} is already {row.get('state')}")
        new = dict(row, ts=_stamp(), state=state, answer=answer, source=source)
        _write(new)
        return new
    return _locked(change)


def _stamp():
    return dispatch.now().strftime("%Y-%m-%dT%H:%MZ")
