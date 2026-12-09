"""Conservative, process-local coordination for optional NVIDIA acceleration."""
from contextlib import contextmanager
import logging
import os
import threading

from . import performance

_log = logging.getLogger(__name__)
_gate = threading.Lock()


def mode(variable, default, allowed):
    value = os.environ.get(variable, default).strip().lower()
    if value not in allowed:
        _log.warning("Invalid %s; using %s", variable, default)
        return default
    return value


def whisper_min_free_mib(model):
    # Conservative admission thresholds, not guaranteed runtime requirements.
    name = model.lower()
    if "large" in name or "medium" in name:
        return 5120 if "large" in name and "turbo" not in name else 4096
    return 3072


def available(min_free_mib):
    """Auto mode only targets an unambiguous single NVIDIA device."""
    if os.environ.get("CUDA_VISIBLE_DEVICES") is not None:
        return False  # NVML and CUDA device numbering may differ
    cards = performance.gpu_sample()
    return len(cards) == 1 and cards[0]["total_mib"] - cards[0]["used_mib"] >= min_free_mib


@contextmanager
def slot(wait_seconds=0):
    """One optional GPU operation per Studio process; optional bounded wait."""
    acquired = _gate.acquire(timeout=wait_seconds) if wait_seconds > 0 else _gate.acquire(blocking=False)
    try:
        yield acquired
    finally:
        if acquired:
            _gate.release()
