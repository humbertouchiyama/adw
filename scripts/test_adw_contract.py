import importlib.util
import json
import os
import subprocess
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("adw_contract", os.path.join(HERE, "adw-contract.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class ContractTests(unittest.TestCase):
    def run_script(self, *args):
        return subprocess.run(["python3", os.path.join(HERE, "adw-contract.py"), *args], capture_output=True, text=True)

    def test_default_prints_three_lines(self):
        p = self.run_script()
        self.assertEqual(p.returncode, 0)
        lines = p.stdout.splitlines()
        self.assertTrue(lines[0].startswith("plugin-root /"))
        self.assertTrue(lines[1].startswith("plugin-version "))
        self.assertRegex(lines[2], r"^contract [0-9a-f]{7}$")

    def test_sha_alone_is_seven_hex(self):
        self.assertRegex(self.run_script("sha").stdout.strip(), r"^[0-9a-f]{7}$")

    def test_installed_plugins_row_wins(self):
        with tempfile.TemporaryDirectory() as home:
            os.makedirs(os.path.join(home, ".claude", "plugins"))
            r = os.path.realpath(mod.root())
            with open(os.path.join(home, ".claude", "plugins", "installed_plugins.json"), "w") as f:
                json.dump({"plugins": {"adw@adw": [{"installPath": r, "gitCommitSha": "abcdef1234567890"}]}}, f)
            self.assertEqual(mod.sha_of(r, home=home), "abcdef1")

    def test_unknown_install_falls_back_to_git_or_none(self):
        with tempfile.TemporaryDirectory() as home, tempfile.TemporaryDirectory() as notrepo:
            self.assertIsNone(mod.sha_of(os.path.realpath(notrepo), home=home))

    def test_exit_zero_when_unknown(self):
        self.assertEqual(self.run_script("root").returncode, 0)


if __name__ == "__main__":
    unittest.main()
