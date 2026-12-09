"""Bounded source transcript excerpts for word-based trimming."""
import math


def excerpt(words, start, end, limit=2000):
    result = []
    for row in words:
        if not isinstance(row, dict):
            continue
        try:
            a, b = float(row["s"]), float(row["e"])
        except (KeyError, ValueError, TypeError, OverflowError):
            continue
        if not math.isfinite(a) or not math.isfinite(b) or a < 0 or b <= a:
            continue
        if b <= start or a >= end:
            continue
        word = str(row.get("w") or "").strip()[:150]
        if word:
            result.append({"w": word, "s": round(a, 2), "e": round(b, 2)})
    result.sort(key=lambda w: w["s"])
    return result[:limit]
