# AI Performance Lab

This branch adds a read-only owner/admin view within the existing Studio. Install updated requirements in an isolated checkout, run the server normally, then open AI Performance Lab in the sidebar. Start a manual benchmark just before clipping, navigate to the normal clipping workflow, and stop after export. Keep the browser tab visible and download the JSON report. No benchmark data is sent to another service or stored on the server.

CPU and RAM use psutil; NVIDIA statistics use nvidia-smi with a bounded timeout and five-second server cache. Missing telemetry is shown as unavailable. All readings are system-wide, not process-specific; peaks are sampled estimates. Browser reload closes the current run. This version does not change job scheduling, models, encoding, or clipping algorithms. It does not automatically benchmark other apps.

Validation commands from repo root:

    python -m unittest discover -s tests -p test_performance.py
    python tests/run.py

Manual verification: local owner can open the view; on an accounts-enabled server, ordinary users cannot access /api/admin/performance. Verify missing GPU tool, actual hardware readings, start/stop/download and continued sampling while navigating between views. Use an isolated data folder for app tests.

No local GPU benchmark or application regression test has been executed in the GitHub-only editing session.
