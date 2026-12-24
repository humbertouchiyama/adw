"""The predicts line every contract PR carries (spec §5.2):

    predicts  <metric-id> <down|up> <N%|N|to-zero> by <YYYY-MM-DD> for <path>[ §<section>] [repo <name>]
    predicts  none — <reason>

A line that starts with `predicts` and breaks the grammar or names a bad metric, path or deadline is
rejected and counted, so a typo shows up in the next report instead of silently never being judged."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import Callable

from .github import PR
from .facts import COHORT_AGE_DAYS
from .metrics import COHORT_IDS, REGISTRY
from .transcripts import ts_seconds

MAX_DAYS = 49
# A cohort verdict waits COHORT_AGE_DAYS past the deadline. The after span must be long enough to hold one,
# and the baseline must still be inside the 90 days of transcripts when the weekly run reaches it.
COHORT_MIN_DAYS, COHORT_MAX_DAYS = 2 * COHORT_AGE_DAYS, 35
LEAD = r"^\s*(?:[-*]\s+)?`?predicts\s"
START = re.compile(LEAD)
LINE = re.compile(LEAD + r"*(?P<metric>[a-z0-9_.-]+)\s+(?P<dir>down|up)\s+(?P<amt>to-zero|\d+(?:\.\d+)?%?)"
                  r"\s+by\s+(?P<by>\d{4}-\d{2}-\d{2})\s+for\s+(?P<path>[^\s`]+)(?:\s+§(?P<sec>[^\s`]+))?"
                  r"(?:\s+repo\s+(?P<repo>[^\s`]+))?\s*`?\s*$")
NONE = re.compile(LEAD + r"*none\s*(?:—|--|-)\s*(?P<reason>.*?[^\s`])\s*`?\s*$")


@dataclass
class Prediction:
    pr: int
    key: str
    line: str
    metric: str
    direction: str
    amount: float
    unit: str
    by: str
    for_path: str
    section: str | None
    repo: str | None
    merged: str
    merge_sha: str
    kind = "prediction"


@dataclass
class NoPrediction:
    pr: int
    reason: str
    kind = "none"


@dataclass
class Rejected:
    pr: int
    line: str
    reason: str
    kind = "rejected"


def read_predictions(pr: PR, path_exists: Callable[[str, str], bool], repos: set | None = None) -> list:
    if not pr.merged:
        return []
    out = []
    for raw in (pr.body or "").splitlines():
        if not START.match(raw):
            continue
        line = re.sub(r"^[-*]\s+", "", raw.strip()).strip("`").strip()
        n = NONE.match(raw)
        if n:
            out.append(NoPrediction(pr=pr.number, reason=n.group("reason")))
            continue
        m = LINE.match(raw)
        if not m or (m.group("amt") == "to-zero" and m.group("dir") == "up"):
            out.append(Rejected(pr=pr.number, line=line, reason="bad grammar"))
            continue
        reason = check(m, pr, path_exists, repos)
        if reason:
            out.append(Rejected(pr=pr.number, line=line, reason=reason))
            continue
        amt = m.group("amt")
        unit = "zero" if amt == "to-zero" else "pct" if amt.endswith("%") else "abs"
        out.append(Prediction(pr=pr.number, key=f"{pr.number}:{hashlib.sha1(line.encode()).hexdigest()[:8]}", line=line,
                              metric=m.group("metric"), direction=m.group("dir"),
                              amount=0.0 if unit == "zero" else float(amt.rstrip("%")), unit=unit, by=m.group("by"),
                              for_path=m.group("path"), section=m.group("sec"), repo=m.group("repo"),
                              merged=pr.merged, merge_sha=pr.merge_sha or ""))
    return out


def check(m: re.Match, pr: PR, path_exists: Callable[[str, str], bool], repos: set | None) -> str | None:
    metric = REGISTRY.get(m.group("metric"))
    if metric is None:
        return "unknown metric"
    if not metric.predictable:
        return "metric not predictable"
    if m.group("repo") and repos is not None and m.group("repo") not in repos:
        return "unknown repo"
    if not path_exists(pr.merge_sha or "", m.group("path")):
        return "path not at merge commit"
    days = (ts_seconds(m.group("by") + "T00:00:00Z") - ts_seconds(pr.merged)) / 86400
    if metric.id in COHORT_IDS and not COHORT_MIN_DAYS <= days <= COHORT_MAX_DAYS:
        return f"cohort metric needs a deadline of {COHORT_MIN_DAYS} to {COHORT_MAX_DAYS} days"
    if days < 0:
        return "deadline before merge"
    if days > MAX_DAYS:
        return "deadline over 49 days"
    return None
