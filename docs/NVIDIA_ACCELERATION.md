# Optional NVIDIA laptop acceleration

This change adds opt-in CUDA Whisper for the existing Hindi/Urdu path and NVIDIA H.264 encoding for normal clip rendering. Default CPU Whisper and legacy encoder behavior are retained until the owner enables the profile. No existing AI provider or account settings are changed.

For a 6 GiB NVIDIA laptop GPU, start with these settings in the local .env (not committed with personal settings or keys):

    PEAKCUT_WHISPER_DEVICE=auto
    PEAKCUT_WHISPER_MODEL=small
    PEAKCUT_VIDEO_ENCODER=auto
    PEAKCUT_JOB_WORKERS=1
    PEAKCUT_ASR_PROVIDER=cpu

Restart Studio. Auto mode checks fresh nvidia-smi memory readings, requires a single identifiable GPU, and uses conservative free-memory thresholds. If telemetry is missing, the GPU slot is occupied, or the CUDA decoder encounters a recognized device error, Whisper uses CPU int8. NVIDIA rendering falls back to libx264 on encoder failure or timeout. The existing shared slot covers only the new Whisper CUDA and NVENC paths in one Studio process; it cannot reserve VRAM against Ollama, other programs, a separate Parakeet GPU worker, or other Studio processes. FFmpeg filters and intro generation still use their existing paths. GPU model memory is not cached by this new Whisper path; CUDA runtime allocations may persist.

For local AI, use Settings > AI > Ollama with an installed, suitably quantized model such as qwen3:4b. The existing configured model list is tried in order and the current application already has a loudness fallback. This change does not switch providers or automatically send audio/transcripts to a cloud service. Keep local ASR and AI jobs sequential; verify Ollama memory independently. No new automatic LLM routing has been implemented.

Test in an isolated checkout with no real user data:

    python -m unittest discover -s tests -p test_gpu.py
    python -m unittest discover -s tests -p test_performance.py
    python tests/run.py

Check CUDA libraries compatible with installed faster-whisper/CTranslate2, NVIDIA driver and FFmpeg NVENC availability before benchmarking. Compare CPU and auto runs of identical authorized footage with the Performance Lab; confirm captions, duration, audio, output integrity, actual memory use and fallback behavior. Do not assume GPU acceleration is faster. Roll back settings to cpu/legacy if needed.

The source changes and tests were authored in GitHub; actual CUDA/NVENC and full application tests have not been executed in this editing session.
