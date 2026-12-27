#!/usr/bin/env python3
"""adw-walk-progress.py: say whether an app walk still writes files (adw-build §3.8 step 4, and §3.9).

  python3 adw-walk-progress.py --start <epoch> --stall <minutes> <dir>

<dir> is the folder `repo-profile §21`'s Progress row names, and <minutes> its Stall minutes. A walk is stalled
when no file under <dir>, at any depth, was written in the last <minutes> minutes. The clock never starts before
--start, so a walk whose folder is still empty has the full window from its own start. Logs count: a build or a
stack that writes its log there is progress before the first screenshot. Folders and `.DS_Store` do not count.

Prints `running`, or `STALLED <minutes since the last write> <that file, or "no file">`, and exits 0. A bad
argument, or a <dir> that is not an absolute path to a folder that exists, exits 2 and prints nothing on stdout: the
caller then reads the walk as running, and Max minutes ends it. A wrong path must never read as a stall.
"""
from __future__ import annotations

import argparse
import os
import sys
import time


def newest(folder: str):
    """(mtime, path) of the file written last under folder, or None. A file that vanishes is skipped."""
    best = None
    for root, _, names in os.walk(folder):
        for name in names:
            if name == ".DS_Store":
                continue
            path = os.path.join(root, name)
            try:
                mtime = os.lstat(path).st_mtime
            except OSError:
                continue
            if best is None or mtime > best[0]:
                best = (mtime, path)
    return best


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--start", type=int, required=True)
    ap.add_argument("--stall", type=int, required=True)
    ap.add_argument("dir")
    a = ap.parse_args(argv)
    if a.stall < 1:
        ap.error("--stall must be 1 or more")
    if not os.path.isabs(a.dir) or not os.path.isdir(a.dir):
        ap.error("not an absolute path to a folder: %r" % a.dir)
    last = newest(a.dir)
    now = time.time()
    since = max(a.start, last[0]) if last else a.start
    if now - since < a.stall * 60:
        print("running")
        return 0
    print("STALLED %d %s" % ((now - since) // 60, os.path.relpath(last[1], a.dir) if last else "no file"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
