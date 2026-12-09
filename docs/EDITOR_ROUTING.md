# Editor and local model routing

The existing editor now supports source-transcript word trimming for completed videos. Open a clip, expand Trim using transcript words, load words, choose Start or End, and click a word. Save and re-make uses the normal ownership-checked render route. This is contiguous trimming, not multisegment editing or text correction. The original transcript may differ from final translated captions. Live recordings must finish first.

Optional PEAKCUT_LOCAL_MODEL_ROUTING=1 changes only the order of an existing Ollama model list under low free VRAM. Put the lighter model last in Settings > AI, and ensure all models are installed locally. This does not estimate actual model size, install models, select a different provider, or unload persistent Ollama models. It serializes new local text requests with opted-in GPU Whisper/NVENC within the Studio process; vision requests and external applications are not covered. Existing fallback behavior remains. No new paid provider is used.

Local fallback drafts are excluded from automatic publishing; manual posting still works. Existing already-queued posts are unchanged. The editor displays a review note for new fallback drafts.

Tests: python -m unittest discover -s tests -p test_editor_routing.py and python tests/run.py. Verify transcript ownership, bounds, clip re-render and manual review on a local instance. Actual runtime results are not claimed.
