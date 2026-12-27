"""One dated price table (spec §5.1: one window was restated after two analyses mixed price tables)."""
from __future__ import annotations

import re
from dataclasses import dataclass

PRICES_AS_OF = "2026-12-27"
# $ per million tokens by model version: input, output, cache read, from the published price page.
# Cache writes: 5 minutes 1.25 × input, 1 hour 2 × input. A model id prices by its longest matching key, so a
# new version falls back to an older one until it gets its own row: `is_exact` tells the two apart.
PRICES = {
    "claude-fable-5-2": (8.0, 40.0, 0.20),
    "claude-fable-5-1": (10.0, 50.0, 0.25),
    "claude-fable-5": (10.0, 50.0, 1.0),
    "claude-mythos-5-2": (8.0, 40.0, 0.20),
    "claude-mythos-5-1": (10.0, 50.0, 0.25),
    "claude-mythos-5": (10.0, 50.0, 1.0),
    "claude-opus-5-6": (4.0, 20.0, 0.20),
    "claude-opus-5-5": (4.0, 20.0, 0.20),
    "claude-opus-5": (5.0, 25.0, 0.50),
    "claude-opus-4-8": (5.0, 25.0, 0.50),
    "claude-opus-4-7": (5.0, 25.0, 0.50),
    "claude-opus-4-6": (5.0, 25.0, 0.50),
    "claude-opus-4-5": (5.0, 25.0, 0.50),
    "claude-opus-4": (15.0, 75.0, 1.50),
    "claude-sonnet-5-6": (2.0, 10.0, 0.10),
    "claude-sonnet-5-5": (2.0, 10.0, 0.10),
    "claude-sonnet-5": (2.0, 10.0, 0.20),
    "claude-sonnet-4": (3.0, 15.0, 0.30),
    "claude-haiku-5-5": (0.10, 0.50, 0.01),
    "claude-haiku-4": (1.0, 5.0, 0.10),
}
SAME_PRICE = ("claude-opus-4-1", "claude-sonnet-4-5", "claude-sonnet-4-6", "claude-haiku-4-5")   # priced by their family's row
LONG_PROMPT = {"claude-haiku-5-5": (100_000, (0.50, 2.50, 0.05))}   # a longer prompt pays this for the whole request
VERSION_TAIL = re.compile(r"(?:-\d{8})?(?:\[1m\])?$")
FAMILIES = ("fable", "mythos", "opus", "sonnet", "haiku")


@dataclass
class Usage:
    model: str
    ts: str
    input: int = 0
    output: int = 0
    cache_read: int = 0
    cache_write_5m: int = 0
    cache_write_1h: int = 0

    @property
    def context(self) -> int:
        return self.input + self.cache_read + self.cache_write_5m + self.cache_write_1h


def family(model: str) -> str | None:
    m = (model or "").lower()
    return next((k for k in FAMILIES if k in m), None)


def key_of(model: str) -> str | None:
    m = (model or "").lower()
    return max((k for k in PRICES if m.startswith(k)), key=len, default=None)


def price_of(model: str) -> tuple | None:
    k = key_of(model)
    return PRICES[k] if k else None


def is_exact(model: str) -> bool:
    """True when this very version has a published price here; False when it borrows an older version's."""
    bare = VERSION_TAIL.sub("", (model or "").lower())
    return bare in PRICES or bare in SAME_PRICE


def message_cost(u: Usage) -> float:
    k = key_of(u.model)
    if not k:
        return 0.0
    limit, long_price = LONG_PROMPT.get(k, (None, None))
    i, o, r = long_price if limit and u.context > limit else PRICES[k]
    return (u.input * i + u.output * o + u.cache_read * r + u.cache_write_5m * i * 1.25 + u.cache_write_1h * i * 2) / 1e6
