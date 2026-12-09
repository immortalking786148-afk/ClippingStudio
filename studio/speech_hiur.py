"""Hindi and Urdu speech to text with local Whisper (faster-whisper). Added by Ahmad Dev.

PeakCut's own speech model (Parakeet) does not know Hindi or Urdu. When a video is set to Hindi or Urdu, this is
used instead. It runs on this machine, free. The model (about 480 MB for "small") downloads once on first use.
PEAKCUT_WHISPER_MODEL picks another size (base: faster, medium / large-v3-turbo: better, slower).
"""
import logging
import os
import threading

from . import gpu

import numpy as np

_models, _lock = {}, threading.Lock()
_cpu_decode = threading.Lock()
_log = logging.getLogger(__name__)
PROMPTS = {"hi": "तो, यार, क्या बात है! अरे भाई, चलो।", "ur": "تو، یار، کیا بات ہے! ارے بھائی، چلو۔"}


def _new_model(name, device):
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise RuntimeError("Hindi/Urdu needs faster-whisper: run  pip install faster-whisper") from None
    return WhisperModel(name, device=device, compute_type="int8_float16" if device == "cuda" else "int8")


def _model(name):
    with _lock:
        if name not in _models:
            # Keep at most one CPU model resident when the owner changes model size.
            _models.clear()
            _models[name] = _new_model(name, "cpu")
        return _models[name]


def _decode(model, audio, lang, on_progress):
    total = max(len(audio) / 16000, 1)
    segs, _ = model.transcribe(audio, language=lang, word_timestamps=True, vad_filter=True,
                              initial_prompt=PROMPTS.get(lang), condition_on_previous_text=False)
    words = []
    for seg in segs:
        for w in seg.words or []:
            t = w.word.strip()
            if t:
                words.append({"w": t, "s": round(w.start, 2), "e": round(w.end, 2)})
        if on_progress:
            on_progress(min(seg.end / total, 1.0))
    return words


def _cuda_error(error):
    message = str(error).lower()
    return any(part in message for part in (
        "cuda", "cublas", "cudnn", "out of memory", "gpu", "float16", "compute type",
        "driver version", "device ordinal", "dll load failed", "cannot load library",
    ))


def _decode_cuda(name, audio, lang, progress):
    model = _new_model(name, "cuda")
    try:
        # Materialize the entire generator before releasing the GPU slot.
        return _decode(model, audio, lang, progress)
    finally:
        del model


def transcribe(audio: np.ndarray, lang: str, on_progress=None) -> list:
    """16 kHz mono in; word timestamps out. Optional CUDA with local CPU retry."""
    audio = np.asarray(audio)
    audio = audio.astype(np.float32) / 32768.0 if np.issubdtype(audio.dtype, np.integer) else audio.astype(np.float32)
    name = os.environ.get("PEAKCUT_WHISPER_MODEL", "small").strip() or "small"
    device = gpu.mode("PEAKCUT_WHISPER_DEVICE", "cpu", {"cpu", "auto", "cuda"})
    # A retry must not send progress backwards or return partially decoded words.
    last = 0.0

    def progress(value):
        nonlocal last
        last = max(last, value)
        if on_progress:
            on_progress(last)

    if device != "cpu":
        with gpu.slot() as acquired:
            if acquired and (device == "cuda" or gpu.available(gpu.whisper_min_free_mib(name))):
                try:
                    return _decode_cuda(name, audio, lang, progress)
                except (RuntimeError, OSError, ValueError) as error:
                    if not _cuda_error(error):
                        raise
                    _log.warning("Whisper GPU unavailable; retrying this audio on CPU")
    with _cpu_decode:
        return _decode(_model(name), audio, lang, progress)
