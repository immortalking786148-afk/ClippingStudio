# Release validation

The evaluation branch includes focused tests on Windows and Linux, a synthetic FFmpeg filter smoke test, UI JavaScript syntax validation, and the original isolated application regression suite. Consult GitHub Actions for actual results, not this document. None of these uses your laptop GPU.

Reference palette matching is available in the clip editor. Choose a local caption screenshot (PNG, JPG, WebP under 10 MB), then Suggest preset. The browser samples saturated pixels in the lower portion, compares three included accents, and selects a preset when there is a clear match. The screenshot is not uploaded. Background colors may mislead this heuristic. This is limited palette matching, not full AI reference-video style cloning.

Remaining acceptance tests: install dependencies on the intended Windows machine, verify CUDA/NVENC and Ollama, render identical real clips in legacy and experimental modes, confirm manual review behavior, and check caption readability. Full style cloning, scene-by-scene multi-person tracking and discontinuous/multi-segment editing remain out of scope for this beta. Do not merge until test results and real-device checks are reviewed.
