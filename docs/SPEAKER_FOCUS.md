# Speaker focus (experimental)

Select Speaker focus (beta) under video layout. The feature is optional and does not alter existing layouts or job defaults. Install the optional CPU OpenCV wheel in the same Python environment as Studio:

    python -m pip install "opencv-python-headless>=4.10,<5"

No external AI service or new model download is required by this layout. It uses the wheel's frontal face cascade and short, low-resolution local FFmpeg analysis. One stable face is horizontally centered; two stable faces can switch after two consecutive confident mouth-motion/audio votes. Uncertain face counts, changing positions, low audio, optional dependency failures and busy analysis fall back to existing full-frame/blur layout. The selected layout is retained for re-editing; framing_used records the effective framing. Portrait sources use the existing center crop.

This is inspired by OpenShorts active_speaker.py (mouth motion plus audio evidence), but is an original implementation adapted to PeakCut. It is not diarization, identity recognition, continuous face tracking, split-screen or a scene-aware tracker. Frontal face detection may miss profiles; stable shots only, and audio/mouth motion may misattribute a speaker. Do not use it as evidence of who said something. Inspect the output before posting. The layout adds CPU decode work and is limited to 180-second clips and one concurrent analysis per process. Existing NVENC/CPU rendering remains in use.

Run:

    python -m unittest discover -s tests -p test_speaker.py
    python tests/run.py

Manual validation: compare single-person interview, two-person static shot, moving camera, no face, and missing OpenCV. Check framing, timing, audio, captions and output with ffprobe. No real video or runtime tests have been executed in this GitHub-only edit.
