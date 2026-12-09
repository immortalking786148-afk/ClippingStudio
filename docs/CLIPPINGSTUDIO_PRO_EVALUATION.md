# ClippingStudio Pro: evaluation before integration

Status: source/documentation review only; no local GPU benchmarks have been run. This branch is an evaluation of the PeakCut fork, not a replacement of any separate existing application.

## Candidate foundations

- [PeakCut](https://github.com/ahmad-barkat/ClippingStudio): Python/FastAPI, browser UI, local or remote ASR, creator workspaces, live clipping, direct platform account integration, Roman Hindi/Urdu captions.
- [AutoClip](https://github.com/zhouxiaoka/autoclip): Tauri desktop, local-first pipeline, style templates, replay import. Inspect `backend/pipeline/` and `backend/eval/` for scoring and quality evaluation before reuse.
- [OpenShorts](https://github.com/mutonby/openshorts): transcript editor, per-scene framing and split-screen, local LLM route. Its `transcribe_backends.py` implements GPU concurrency gates and CPU retry; `active_speaker.py` combines mouth activity with audio. Inspect these algorithms and tests before adapting them.

All three root LICENSE files are MIT. OpenShorts' NOTICE explicitly excludes cloud/ from MIT; do not copy commercial code. Preserve applicable copyright notices, verify dependencies and asset/model licenses individually. No third-party source copied in this commit.

## First implementation priorities (pending baseline)

1. Preserve PeakCut's existing language support, auth, posting and project data. Do not migrate or delete any existing installation.
2. Measure existing ASR and rendering first. PeakCut already has `PEAKCUT_ASR_PROVIDER`, `PEAKCUT_ASR_THREADS`, `PEAKCUT_ASR_COPIES`, CPU/RAM admission controls in studio/load.py, and Ollama/model fallback in studio/ai.py. Avoid duplicate implementations.
3. Evaluate one active GPU-heavy phase at a time on a 6 GB GPU, optional int8 Whisper with CPU retry, model release between stages and hardware encoder fallback. Verify actual CUDA runtime and encoder support; retain CPU ASR and encoding paths. Never automatically switch to a paid model.
4. Evaluate active-speaker-aware crops, per-scene split layout and transcript-based edits against baseline.
5. Add richer templates and UI only after quality, performance and regression tests pass.

## Reproducible benchmark

Run the three applications separately, on the same Windows machine and identical source files. Use current pinned commit IDs; save them in the local report. Install from official releases/docs in separate folders, not over existing applications. Use authorized or self-created footage only. No API keys or videos in git; no publishing. Download model weights before offline testing.

Fixtures (suggested): 10-minute English interview, 10-minute Hindi/English mixed podcast, 10-minute two-speaker conversation, 10-minute gaming recording. Create a reference transcript excerpt and human-marked highlights with start/end times for each fixture. Use the same 3 target clips (30–60 seconds), 1080x1920, 30 fps where supported, equivalent subtitle settings, and same local model where compatible. Record deviations; don't silently compare cloud versus offline.

Run cold and warm tests separately, at least three warm repetitions. Record elapsed import, ASR, selection, framing and render times, GPU peak/available VRAM, system RAM peak, output count and failure/retry count. Capture GPU memory via nvidia-smi and RAM via Task Manager or a local monitor. Record model/backend/quantization, encoder, language, and input duration. Check generated files with ffprobe.

Quality: manually score each clip 1–5 for hook, standalone context, crop/speaker visibility, caption accuracy and timing, audio, and visual polish; independently review unlabeled outputs where possible. Measure transcript WER on reference excerpts and highlight overlap with the human intervals. Hindi Roman transliteration should be evaluated separately from original-script WER. Virality scores are heuristics, not observed audience retention.

| App / commit | Fixture | Mode / models | Time (s) | Peak VRAM (MB) | Peak RAM (GB) | Quality (1–5) | Failures |
|---|---|---|---|---|---|---|---|
| PeakCut | | | | | | | |
| AutoClip | | | | | | | |
| OpenShorts | | | | | | | |

Selection rule: choose the foundation that meets required language and local-only workflow, completes without OOM, and gives the best measured quality/latency tradeoff. GitHub stars are a popularity signal only.

## PeakCut validation

Before and after future runtime changes: `python tests/run.py` (see AGENTS.md). For manual tests, use an isolated data folder and spare port; keep the main branch and real user data untouched. Verify no external AI API requests in offline mode. CPU fallback and interruption recovery must be tested before merging.

This document contains no measured results and does not assert that any candidate is faster or better.
