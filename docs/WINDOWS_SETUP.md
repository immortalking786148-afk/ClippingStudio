# ClippingStudio development setup (Windows)

This is the existing PeakCut-based repository, with experimental enhancements on the evaluation branch. Do not replace a separate local application or copy its secrets into Git.

For a fresh test checkout, choose a short permanent path, e.g. C:\ClippingStudio-test (do not overwrite an existing folder). Clone the evaluation branch into that folder. From the repo root, run:

    powershell -NoProfile -File scripts/setup_windows.ps1 -WithOpenCV

This creates a local virtual environment and installs dependencies; it does not change .env, delete files, or install GPU drivers. If PowerShell execution policy blocks it, run the Python commands manually rather than weakening your machine-wide policy. Install FFmpeg separately if needed. Run the new unit test groups and full tests/run.py before starting with real data. The app normally opens at http://127.0.0.1:8765. For isolation, use a separate PEAKCUT_DATA path and port. Do not copy saved credentials into a test instance.

For a 6 GiB NVIDIA laptop, see NVIDIA_ACCELERATION.md and EDITOR_ROUTING.md. Start with the small Whisper model, one job worker, and optional GPU paths. If using Ollama, install a suitable quantized model first and set the lighter fallback last. Do not assume model downloads, CUDA libraries, NVENC or local model inference are working until tested.

Smart podcast now optionally tracks horizontal movement in continuous single-face shots; it rejects missing detections, sudden jumps, large visual changes and excessive vertical movement. It does not follow identities across edits or track several moving people. Three original caption presets (Studio Neon, Editorial and Impact) use the existing caption renderer and fonts. Full reference-video AI style cloning and multi-segment transcript editing are not implemented.

No local setup or media deletion was performed by these GitHub commits. Keep main untouched until tests and a real sample clip have passed.
