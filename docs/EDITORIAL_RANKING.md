# Experimental editorial highlight ranking

The AutoClip source review (backend/pipeline/step3_scoring.py and local_fallback_slicer.py) suggested separating candidate generation from ranking and using natural boundaries and speech density as fallback signals. The implementation here is original code using existing PeakCut word timestamps, audio loudness and sentence snapping; no upstream source files copied.

Set PEAKCUT_CLIP_RANKING=editorial in the local .env and restart. Legacy remains the default. Applies to ordinary imported/uploaded video jobs, not live clipping. No additional AI request, dependency, paid API or GPU workload is introduced. Existing model scores remain unchanged; ordering blends model score (80%) with local editorial evidence (20%). The local evidence combines speech coverage, early speech, plausible ending and modest audio reaction. These are heuristics, not measured virality or semantic understanding.

If all AI windows fail, the optional fallback proposes bounded transcript-line windows and orders them by local evidence. The original loudness fallback remains if no such windows are possible. A valid empty AI response is respected. Local fallback scores remain 50, as before; automatic publishing is not disabled by this change, so keep it off while evaluating draft clips. Existing sentence snapping and overlap filtering still apply. Malformed AI timestamps no longer invalidate otherwise usable candidates.

The existing Settings > AI model list already supports ordered model fallbacks within one configured provider. No new cross-provider routing or automatic selection of models is introduced. No additional network calls are added.

Compare legacy and editorial using the same local model and same fixture, with auto-post disabled. Review standalone context, boundary quality, caption accuracy and duplicate count; log the Performance Lab report. Progressive processing ranks per block, not globally across a multi-hour video. The existing renderer and language choices are preserved.

Test from repository root:

    python -m unittest discover -s tests -p test_ranking.py
    python tests/run.py

OpenShorts active speaker detection depends on detected and tracked face boxes and a scene-aware crop renderer; PeakCut's existing facecam detector finds gaming webcam borders, not podcast faces. Do not treat those boxes as interchangeable. Speaker tracking and automatic model routing remain future separate changes.

No runtime or GPU tests were executed in the GitHub editing session.
