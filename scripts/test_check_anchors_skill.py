"""Runs the anchor checker's tests (.claude/skills/reviewing-contract-prs/test_check_anchors.py) with this
suite, so `discover -s scripts` (the review's step 1 and CI) covers the gate they test."""
import importlib.util
import os
import unittest

_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                     ".claude", "skills", "reviewing-contract-prs", "test_check_anchors.py")
_spec = importlib.util.spec_from_file_location("check_anchors_tests", _PATH)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)

globals().update({n: c for n, c in vars(_mod).items() if isinstance(c, type) and issubclass(c, unittest.TestCase)})
