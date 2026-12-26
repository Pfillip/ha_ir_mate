"""Handling of raw IR timings (no Home Assistant imports)."""

from __future__ import annotations

import re

# Shorter frames are noise or "key still held" repeats (NEC: 3 values).
MIN_LENGTH = 10
REPEAT_GAP_US = 40000


def parse_raw(value: object) -> list[int]:
    """Turn the event payload "9000,-4500,...,-10000," into timings.

    Positive values are pulses, negative values are pauses. The trailing pause
    is only the receiver's idle timeout and not part of the signal.
    """
    try:
        if isinstance(value, str):
            code = [int(part) for part in value.split(",") if part.strip()]
        else:
            code = [int(part) for part in value]  # type: ignore[union-attr]
    except (TypeError, ValueError):
        return []
    while code and code[-1] < 0:
        code.pop()
    return code


def parse_edited(text: str) -> list[int]:
    """Parse timings typed or pasted by the user. Returns [] if unusable.

    Accepts "9000,-4500,..." as well as a YAML list with one "- value" per line.
    """
    text = re.sub(r"^\s*-\s+", "", text, flags=re.MULTILINE)
    parts = [part for part in re.split(r"[\s,\[\]]+", text) if part]
    if not all(re.fullmatch(r"[+-]?\d{1,7}", part) for part in parts):
        return []
    code = parse_raw(parts)
    if not code or code[0] <= 0 or 0 in code:
        return []
    return code


def matches(first: list[int], second: list[int]) -> bool:
    """Whether two recordings are the same signal, allowing for jitter."""
    if len(first) != len(second):
        return False
    return all(
        (a > 0) == (b > 0) and abs(a - b) <= max(200, 0.3 * min(abs(a), abs(b)))
        for a, b in zip(first, second)
    )


def repeated(code: list[int], times: int) -> list[int]:
    """Return the signal sent several times in one transmission."""
    result = list(code)
    for _ in range(times - 1):
        result += [-REPEAT_GAP_US, *code]
    return result
