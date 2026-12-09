"""Read-only, cached system telemetry for the owner's performance lab."""
import csv
import io
import shutil
import subprocess
import threading
import time

_lock = threading.Lock()
_cached = None
_cached_at = 0.0
CACHE_SECONDS = 5


def parse_gpus(output):
    cards = []
    for row in csv.reader(io.StringIO(output)):
        try:
            index, name, used, total, utilization = (part.strip() for part in row)
            used, total = int(used), int(total)
            if total <= 0 or not 0 <= used <= total:
                continue
            try:
                utilization = int(utilization)
                if not 0 <= utilization <= 100:
                    utilization = None
            except ValueError:
                utilization = None
            cards.append({"index": int(index), "name": name, "used_mib": used,
                          "total_mib": total, "utilization": utilization})
        except (ValueError, TypeError):
            continue
    return cards


def gpu_sample():
    exe = shutil.which("nvidia-smi")
    if not exe:
        return []
    try:
        result = subprocess.run(
            [exe, "--query-gpu=index,name,memory.used,memory.total,utilization.gpu",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=3, check=True,
        )
        return parse_gpus(result.stdout)
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return []


def _sample():
    cpu = ram = None
    try:
        import psutil
        mem = psutil.virtual_memory()
        ram = {"used_bytes": mem.total - mem.available, "total_bytes": mem.total}
        cpu = psutil.cpu_percent(interval=0.1)
    except (ImportError, OSError, RuntimeError):
        pass
    return {"sampled_at": time.time(), "cpu_percent": cpu, "ram": ram,
            "gpus": gpu_sample(), "scope": "system"}


def snapshot():
    """At most one probe per cache interval, regardless of browser count."""
    global _cached, _cached_at
    with _lock:
        if _cached is None or time.monotonic() - _cached_at >= CACHE_SECONDS:
            _cached = _sample()
            _cached_at = time.monotonic()
        return _cached
