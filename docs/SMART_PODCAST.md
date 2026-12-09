# Smart podcast layout (beta)

Select Smart podcast from the Layout picker after installing the optional CPU OpenCV dependency documented in SPEAKER_FOCUS.md. Existing layouts and defaults remain unchanged. The new mode uses the same bounded local face/mouth/audio analysis, with a conservative frame-difference gate that rejects large visual changes and a face-size consistency check.

- One stable face: use speaker-focused portrait crop.
- Two stable faces and sufficient evidence that both speak: stack two bounded crops, with captions near the seam. If safe independent crops cannot be calculated, use full-frame blur.
- Two faces with enough evidence for only one speaker: use the existing speaker focus plan.
- Missing OpenCV, busy analysis, unstable shots, uncertain activity or large frame changes: preserve the full frame in a blurred layout for landscape input.
- Portrait/square input: existing center crop.

The detector uses anonymous face geometry and rough motion/audio votes, not diarization or identification. The scene gate is a heuristic and does not segment or track across cuts. Full continuous tracking, multi-camera handling and scene-specific layout switching remain unimplemented. The new filter is built from numeric normalized regions; actual FFmpeg output and caption placement still require visual tests. All work stays local.

Test from repository root:

    python -m unittest discover -s tests -p test_speaker.py
    python tests/run.py

Manual evaluation: two stable participants, one speaker with a silent listener, hard scene changes, moving camera, closely spaced participants, portrait source, and missing OpenCV. Verify ffprobe output dimensions/duration/audio, inspect panel crop and caption readability, and record the Performance Lab report. Keep auto-post off while evaluating. No actual FFmpeg render, application or GPU test was run in the GitHub-only editing session.
