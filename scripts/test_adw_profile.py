import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import adw_profile  # noqa: E402

SAMPLE = """# Repo profile

Intro line.

## §1 — Identity
one
## §2 — Paths
two
## §3 — Branches
| default base | `develop` |
## §5 — Gates
five
## §13 — Review layers
thirteen
## §16 — Project rule tables
sixteen
## §17 — Convention doc routing
seventeen
## §18 — Disposable state
eighteen
## §21 — App smoke
twentyone
"""


def run(*args):
    return subprocess.run([sys.executable, os.path.join(HERE, "adw_profile.py"), *args], capture_output=True, text=True)


class ProfileTests(unittest.TestCase):
    def split_into(self, d):
        with open(os.path.join(d, "old.md"), "w") as f:
            f.write(SAMPLE)
        os.makedirs(os.path.join(d, "repo"))
        r = run("split", "--from", os.path.join(d, "old.md"), "--to", os.path.join(d, "repo"))
        self.assertEqual(r.returncode, 0, r.stderr)
        return os.path.join(d, "repo")

    def test_every_section_lands_in_exactly_one_file_and_survives_the_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            repo = self.split_into(d)
            joined = adw_profile.read_profile(os.path.join(repo, adw_profile.FOLDER))
            _, before = adw_profile.sections(SAMPLE)
            _, after = adw_profile.sections(joined)
            self.assertEqual({n: t.strip() for n, t in before.items()}, {n: t.strip() for n, t in after.items()})
            self.assertTrue(os.path.isfile(os.path.join(repo, ".claude", "rules", "adw-rules-project.md")))
            self.assertTrue(os.path.isfile(os.path.join(repo, ".claude", "rules", "adw-rules-conventions.md")))
            with open(os.path.join(repo, ".claude", "adw", "profile", "shared.md")) as f:
                shared = f.read()
            self.assertIn("Intro line.", shared)
            self.assertIn("## §3", shared)
            self.assertNotIn("## §16", shared)

    def test_a_split_never_overwrites(self):
        with tempfile.TemporaryDirectory() as d:
            repo = self.split_into(d)
            r = run("split", "--from", os.path.join(d, "old.md"), "--to", repo)
            self.assertEqual(r.returncode, 1)
            self.assertIn("exists", r.stderr)

    def test_dry_run_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "old.md"), "w") as f:
                f.write(SAMPLE)
            r = run("split", "--from", os.path.join(d, "old.md"), "--to", os.path.join(d, "x"), "--dry-run")
            self.assertEqual(r.returncode, 0)
            self.assertFalse(os.path.exists(os.path.join(d, "x")))

    def test_a_missing_folder_falls_back_to_the_legacy_file(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, ".claude"))
            with open(os.path.join(d, ".claude", "repo-profile.md"), "w") as f:
                f.write(SAMPLE)
            folder = os.path.join(d, ".claude", "adw", "profile")
            self.assertEqual(adw_profile.resolve(folder), os.path.join(d, ".claude", "repo-profile.md"))
            self.assertIn("## §1", adw_profile.read_profile(folder))

    def test_no_profile_at_all_is_an_error_not_an_empty_text(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(OSError):
                adw_profile.read_profile(os.path.join(d, ".claude", "adw", "profile"))

    def test_a_file_path_still_works(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "p.md")
            with open(p, "w") as f:
                f.write(SAMPLE)
            self.assertEqual(adw_profile.read_profile(p).strip(), SAMPLE.strip())

    def test_an_empty_folder_does_not_shadow_the_legacy_file(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, ".claude", "adw", "profile"))
            with open(os.path.join(d, ".claude", "repo-profile.md"), "w") as f:
                f.write(SAMPLE)
            self.assertIn("## §1", adw_profile.read_profile(os.path.join(d, ".claude", "adw", "profile")))

    def test_a_relative_path_falls_back_too(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, ".claude"))
            with open(os.path.join(d, ".claude", "repo-profile.md"), "w") as f:
                f.write(SAMPLE)
            old = os.getcwd()
            os.chdir(d)
            try:
                self.assertIn("## §1", adw_profile.read_profile(".claude/adw/profile"))
                self.assertIn("## §1", adw_profile.read_profile(".claude/adw/profile/"))
            finally:
                os.chdir(old)

    def test_a_file_with_no_section_heading_is_not_part_of_the_profile(self):
        with tempfile.TemporaryDirectory() as d:
            repo = self.split_into(d)
            folder = os.path.join(repo, adw_profile.FOLDER)
            with open(os.path.join(folder, "notes.md"), "w") as f:
                f.write("| default base | `evil` |\n")
            self.assertNotIn("evil", adw_profile.read_profile(folder))

    def test_rules_frontmatter_is_dropped_and_only_the_two_known_rules_files_join(self):
        with tempfile.TemporaryDirectory() as d:
            repo = self.split_into(d)
            rules = os.path.join(repo, ".claude", "rules")
            with open(os.path.join(rules, "adw-rules-project.md"), "w") as f:
                f.write("---\npaths:\n  - src/**\n---\n## §16 — Project rule tables\nsixteen\n")
            with open(os.path.join(rules, "adw-rules-extra.md"), "w") as f:
                f.write("## §16 — other\nextra\n")
            text = adw_profile.read_profile(os.path.join(repo, adw_profile.FOLDER))
            self.assertNotIn("paths:", text)
            self.assertNotIn("extra", text)
            self.assertIn("sixteen", text)

    def test_the_cut_matches_the_documented_table(self):
        self.assertEqual(sorted([n for ns in adw_profile.SPLIT.values() for n in ns] + list(adw_profile.RULE_FILES)),
                         sorted([1, 2, 3, 4, 8, 10, 12, 18, 5, 6, 7, 9, 11, 20, 21, 22, 23, 24, 13, 14, 15, 19, 25, 16, 17]))


if __name__ == "__main__":
    unittest.main()
