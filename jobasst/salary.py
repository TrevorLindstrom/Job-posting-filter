"""Parse the (messy, free-text) salary field and decide whether a job clears
your pay floor. Handles ranges, 'k' shorthand, and hourly vs yearly."""
from __future__ import annotations

import re

from . import config

_HOURLY_HINTS = ("/hr", "/ hr", "per hour", "an hour", "hourly", "hour")
_NUM = re.compile(r"\$?\s*(\d+(?:\.\d+)?)\s*(k)?", re.I)


def parse(text: str | None):
    """Return (top_amount, kind) where kind is 'year', 'hour', or None."""
    if not text:
        return None, None
    t = text.lower().replace(",", "")
    nums = []
    for value, k in _NUM.findall(t):
        n = float(value)
        if k:                       # '120k' -> 120000
            n *= 1000
        if n > 0:
            nums.append(n)
    if not nums:
        return None, None

    top = max(nums)                 # use the top of a range, so we only drop
                                    # jobs whose whole range is below the floor
    is_hourly = any(h in t for h in _HOURLY_HINTS) or top < 500
    return top, ("hour" if is_hourly else "year")


def annual_value(text: str | None) -> float:
    """A comparable yearly number for sorting (hourly × 2080). 0 if no pay stated."""
    amount, kind = parse(text)
    if kind is None:
        return 0.0
    return amount * 2080 if kind == "hour" else amount


def passes_floor(text: str | None) -> bool:
    """True if the job clears your pay floor (or has no stated pay, by default)."""
    amount, kind = parse(text)
    if kind is None:
        return config.SALARY_SHOW_UNKNOWN
    if kind == "hour":
        return amount >= config.SALARY_MIN_HOUR
    return amount >= config.SALARY_MIN_YEAR
