"""Measure a manual clipping run without launching apps or uploading data."""
import argparse
import json
import math
import platform
import shutil
import subprocess
import threading
import time
from pathlib import Path


def gpu_sample():
    exe = shutil.which("nvidia-smi")
    if not exe:
        return {}
    try:
        result = subprocess.run(
            [exe, "--query-gpu=index,name,memory.used,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=3, check=True,
        )
        rows = {}
        for line in result.stdout.splitlines():
            index, name, used, total = (v.strip() for v in line.split(",", 3))
            rows[index] = {"name": name, "used_mib": int(used), "total_mib": int(total)}
        return rows
    except (OSError, subprocess.SubprocessError, ValueError):
        return {}


def sample(psutil):
    ram = psutil.virtual_memory()
    return {"ram_used_bytes": ram.total - ram.available, "ram_total_bytes": ram.total,
            "gpus": gpu_sample()}


def summarize(samples):
    gpus = {}
    for s in samples:
        for index, gpu in s["gpus"].items():
            record = gpus.setdefault(index, {"name": gpu["name"], "total_mib": gpu["total_mib"],
                                            "peak_used_mib": 0, "samples": 0})
            record["peak_used_mib"] = max(record["peak_used_mib"], gpu["used_mib"])
            record["samples"] += 1
    return {"sample_count": len(samples), "peak_system_ram_used_bytes": max(
        (s["ram_used_bytes"] for s in samples), default=None), "gpus": gpus}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--app", required=True, choices=["PeakCut", "AutoClip", "OpenShorts"])
    p.add_argument("--fixture", required=True, help="Non-sensitive fixture label, not a path or URL")
    p.add_argument("--mode", required=True, help="Model/backend and cold/warm label; no secrets")
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--interval", type=float, default=1.0)
    p.add_argument("--seconds", type=float, help="Timed smoke test instead of manual start/stop")
    args = p.parse_args()
    if not math.isfinite(args.interval) or args.interval < 0.5:
        p.error("--interval must be finite and at least 0.5 seconds")
    if args.seconds is not None and (not math.isfinite(args.seconds) or args.seconds <= 0):
        p.error("--seconds must be finite and positive")
    if args.out.exists():
        p.error("Output already exists; choose a new filename")
    try:
        import psutil
    except ImportError:
        p.error("Install the measurement dependency: python -m pip install psutil")
    baseline = sample(psutil)
    if args.seconds is None:
        input("Prepare the app and fixture. Press Enter immediately before starting clipping: ")
    stop = threading.Event()
    samples = []

    def monitor():
        while not stop.is_set():
            samples.append(sample(psutil))
            stop.wait(args.interval)

    worker = threading.Thread(target=monitor, daemon=True)
    start = time.monotonic()
    worker.start()
    status = "completed"
    try:
        if args.seconds is None:
            input("Press Enter when the last clip finishes exporting (Ctrl+C for aborted run): ")
        else:
            stop.wait(args.seconds)
    except (KeyboardInterrupt, EOFError):
        status = "aborted"
    finally:
        elapsed = time.monotonic() - start
        stop.set()
        worker.join()
    report = {"app": args.app, "fixture": args.fixture, "mode": args.mode,
              "os": platform.system(), "elapsed_seconds": round(elapsed, 3),
              "status": status, "timing": "manual" if args.seconds is None else "smoke-test",
              "requested_interval_seconds": args.interval, "baseline": baseline,
              "measurements": summarize(samples),
              "notes": "System-wide sampled memory, not app-only usage; empty GPU data means unavailable. Manual timing includes operator delay. No clip quality or output validation."}
    with args.out.open("x", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
        f.write("\n")
    print(f"Saved {args.out}; {elapsed:.2f}s; {status}")
    return 0 if status == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
