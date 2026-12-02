"""The section list in commands/adw-build.md must match the part files' headings.

Other files cite `adw-build §N`, and check-anchors.py resolves those citations against the entry's
list, not against the part files. So this test is the tripwire: each listed id must be a heading of
the file the list names, and each part heading must be listed.
"""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CMDS = os.path.join(ROOT, "commands")
ENTRY = re.compile(r"^\*\*(Phase \d+|§\d+(?:\.\d+)?[a-z]?)\b[^*]*\*\* · `(adw-build-[a-z]+\.md)`")
HEADING = re.compile(r"^(?:## (Phase \d+) —|### (\d+\.\d+[a-z]?) )")


def read(name):
    with open(os.path.join(CMDS, name)) as f:
        return f.read()


def listed():
    """{section id: file} from the entry's list, `§3` and `Phase 3` alike."""
    out = {}
    for line in read("adw-build.md").splitlines():
        m = ENTRY.match(line)
        if m:
            out[m.group(1)] = m.group(2)
    return out


def headings(name):
    """Section ids a part file holds, in the entry's spelling; outside code fences only."""
    out, fence = set(), False
    for line in read(name).splitlines():
        if line.startswith("```"):
            fence = not fence
            continue
        # a pointer heading (`### 3.8 App smoke — in `adw-build-smoke.md``) is not the section
        m = None if fence or "— in `adw-build-" in line else HEADING.match(line)
        if m and m.group(1):
            out.add(m.group(1))
        elif m:
            out.add("§" + m.group(2))
    return out


class SectionList(unittest.TestCase):
    def test_every_listed_section_is_in_its_file(self):
        table = listed()
        self.assertGreater(len(table), 10)
        for sid, name in table.items():
            self.assertIn(sid, headings(name) | ({"§3"} if "Phase 3" in headings(name) else set()), "%s is listed in %s but is no heading there" % (sid, name))

    def test_every_part_heading_is_listed(self):
        table = listed()
        for name in sorted(set(table.values())):
            for sid in headings(name):
                self.assertIn(sid, table, "%s heads a section of %s but the entry does not list it" % (sid, name))
                self.assertEqual(table[sid], name, "%s is in %s, the entry says %s" % (sid, name, table[sid]))


if __name__ == "__main__":
    unittest.main()
