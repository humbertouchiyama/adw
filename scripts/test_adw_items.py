"""Tests for adw-items.py. Run: cd scripts && python3 -m unittest -v test_adw_items"""
import datetime
import os
import shutil
import tempfile
import unittest
from importlib import util as _u

_spec = _u.spec_from_file_location("adw_items", os.path.join(os.path.dirname(os.path.abspath(__file__)), "adw-items.py"))
store = _u.module_from_spec(_spec)
_spec.loader.exec_module(store)


def row(**extra):
    return {**{"run": "kid", "pr": "", "q": "Q1", "repo": "o/r", "base": "run/kid", "text": "Who may edit it?",
               "default": "the admin"}, **extra}


class Store(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        old = store.dispatch.HOME, store.dispatch.LEDGER
        store.dispatch.HOME = self.home
        store.dispatch.LEDGER = os.path.join(self.home, "ledger.jsonl")

        def restore():
            store.dispatch.HOME, store.dispatch.LEDGER = old
            shutil.rmtree(self.home)
        self.addCleanup(restore)

    def test_ids_rise_and_are_never_reused(self):
        self.assertEqual([store.add(row())["id"], store.add(row(run="other"))["id"]], [1, 2])
        store.settle(2, "closed", "", "test")
        self.assertEqual(store.add(row(run="third"))["id"], 3)

    def test_the_same_question_is_the_same_item(self):
        self.assertEqual(store.add(row())["id"], store.add(row())["id"])
        store.settle(1, "answered", "yes", "owner")
        self.assertEqual(store.add(row())["state"], "answered")
        self.assertEqual(len(store.items()), 1)

    def test_a_changed_text_closes_the_old_item(self):
        store.add(row())
        new = store.add(row(text="Who may delete it?"))
        self.assertEqual(new["id"], 2)
        self.assertEqual([(r["id"], r["state"]) for r in store.items()], [(1, "closed"), (2, "open")])

    def test_money_and_blocks_come_from_the_kind(self):
        money = store.add(row(kind="money"))
        cost = store.add(row(run="b", kind="cost"))
        plain = store.add(row(run="c"))
        self.assertEqual([(r["money"], r["blocks"]) for r in (money, cost, plain)],
                         [(True, "develop"), (False, "spend"), (False, "develop")])
        self.assertEqual(plain["kind"], "knowledge")

    def test_settle_refuses_a_second_time_an_unknown_id_and_an_open_state(self):
        store.add(row())
        store.settle(1, "answered", "yes", "owner")
        for args in ((1, "answered", "no", "owner"), (9, "answered", "no", "owner"), (1, "open", "", "x")):
            with self.assertRaises(store.StoreError):
                store.settle(*args)
        self.assertEqual(store.items()[0]["answer"], "yes")
        self.assertEqual(store.items("open"), [])

    def test_a_torn_line_fails_closed(self):
        store.add(row())
        with open(store.path(), "a") as f:
            f.write('{"id": 2, "st')
        for call in (store.items, lambda: store.add(row(run="b")), lambda: store.settle(1, "closed", "", "x")):
            with self.assertRaisesRegex(store.StoreError, "store unreadable"):
                call()


class Board(unittest.TestCase):
    NOW = datetime.datetime(2026, 12, 21, 14, 24, tzinfo=datetime.timezone.utc)

    def item(self, id_, state="open", kind="money", **extra):
        return {**{"id": id_, "state": state, "kind": kind, "money": kind == "money", "blocks": "develop",
                   "repo": "o/r", "base": "run/kid", "text": "Who may\n`edit`?", "default": "admin", "evidence": "",
                   "answer": "", "ts": "2026-12-20T10:00Z"}, **extra}

    def test_runs_items_and_the_production_list(self):
        runs = {"kid": {"name": "kid", "status": "dispatched", "ts": "2026-12-21T14:12Z"},
                "old": {"name": "old", "status": "closed", "ts": "2026-12-19T14:24Z", "ref": "pr/1"}}
        lines = store.render("7", runs, [self.item(7, evidence="pr/9"), self.item(4, "answered", answer="no")],
                             self.NOW).splitlines()
        self.assertEqual(lines[0], "ORCH 7 · 14:24Z · 1 running · 1 yours")
        self.assertEqual([l.split() for l in lines[2:4]], [["kid", "building", "12m"], ["old", "closed", "pr/1", "2d"]])
        self.assertEqual(lines[5:], [
            "  #7   Money: yes  Blocks: develop   o/r run/kid",
            "      Who may 'edit'? default: admin",
            "      evidence: pr/9",
            "GOES TO PRODUCTION WITH THE NEXT main MERGE",
            '  #4   Money: yes  Blocks: develop   o/r run/kid  answered "no" 12-20',
        ])

    def test_nothing_of_yours(self):
        self.assertEqual(store.render("7", {}, [], self.NOW).splitlines()[2:], ["  none", "YOURS  none"])


if __name__ == "__main__":
    unittest.main()
