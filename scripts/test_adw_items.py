"""Tests for adw-items.py. Run: cd scripts && python3 -m unittest -v test_adw_items"""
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


if __name__ == "__main__":
    unittest.main()
