"""Local editorial signals for ordering clip candidates, not predicting views."""
from bisect import bisect_left, bisect_right
import math

END_MARKS = ".?!।؟！？。…"


def number(value, default=0.0):
    try:
        value = float(value)
        return value if math.isfinite(value) else default
    except (ValueError, TypeError, OverflowError):
        return default


def clamp(value):
    return max(0.0, min(1.0, value))


class Evidence:
    """Index an existing transcript once per block; no model or video decode."""

    def __init__(self, words, loudness):
        self.words = sorted(
            ((number(w.get("s"), -1), number(w.get("e"), -1), str(w.get("w") or ""))
             for w in words), key=lambda w: w[0])
        self.words = [w for w in self.words if 0 <= w[0] < w[1] and w[2].strip()]
        self.starts = [w[0] for w in self.words]
        self.loudness = [number(x) for x in loudness]

    def signals(self, start, end):
        span = max(0.001, end - start)
        first = bisect_left(self.starts, start)
        last = bisect_left(self.starts, end)
        # Include any word already in progress at the left boundary.
        if first and self.words[first - 1][1] > start:
            first -= 1
        chosen = self.words[first:last]
        covered, cursor = 0.0, start
        for a, b, _ in chosen:
            a, b = max(start, a, cursor), min(end, b)
            if b > a:
                covered += b - a
                cursor = b
        speech = clamp(covered / span / 0.65)
        opening = clamp(1 - max(0.0, chosen[0][0] - start) / 3) if chosen else 0.0
        closure = 0.0
        if chosen:
            a, b, word = chosen[-1]
            next_start = self.words[last][0] if last < len(self.words) else end + 1
            if b <= end + 0.05 and end - b <= 2.0:
                closure = 1.0 if word.rstrip().endswith(tuple(END_MARKS)) or next_start - b >= 0.5 else 0.5
        energy = self.loudness[max(0, int(start)):max(0, math.ceil(end))]
        # Moderate reaction bonus; loudness is not the main ranking signal.
        reaction = clamp(sum(clamp((x - 0.5) / 2) for x in energy) / max(1, len(energy))) if energy else 0.0
        editorial = 0.45 * speech + 0.25 * opening + 0.25 * closure + 0.05 * reaction
        return {"speech": speech, "opening": opening, "closure": closure,
                "reaction": reaction, "editorial": editorial}

    def priority(self, candidate, start, end, ai=True):
        local = self.signals(start, end)["editorial"] * 100
        # Preserve model scores in the output; never inflate posting thresholds.
        return 0.8 * number(candidate.get("score")) + 0.2 * local if ai else local


def local_candidates(lines, min_len, max_len, duration):
    """Bounded candidate windows from transcript lines, not just loud peaks.

    Select up to two endings per starting line (near middle and upper duration).
    This is a draft generator: it cannot infer semantic payoff or virality.
    """
    if min_len <= 0 or max_len < min_len or duration < min_len:
        return []
    valid = []
    for line in lines:
        a, b = number(line.get("s"), -1), number(line.get("e"), -1)
        if 0 <= a < b <= duration + 0.1:
            valid.append((a, min(b, duration)))
    valid.sort()
    ends = sorted(set(b for _, b in valid))
    candidates = []
    for start, _ in valid:
        lo = bisect_left(ends, start + min_len)
        hi = bisect_right(ends, min(duration, start + max_len))
        if lo >= hi:
            continue
        target = start + (min_len + max_len) / 2
        middle = min(hi - 1, bisect_left(ends, target, lo, hi))
        for i in sorted({middle, hi - 1}):
            candidates.append({"start": start, "end": ends[i], "score": 50,
                               "category": "other", "hook": "", "title": "Local draft",
                               "description": "", "hashtags": [], "highlight_words": [],
                               "reason": "Local draft ranked by speech coverage and natural boundaries; review before posting."})
    return candidates
