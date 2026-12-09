"""Tests for optional GPU paths; uses mocked hardware and models."""
import os
import unittest
from types import SimpleNamespace as NS
from unittest.mock import patch

import numpy as np
from studio import gpu, speech_hiur


class GpuTests(unittest.TestCase):
    def test_slot_exclusive_and_released(self):
        with gpu.slot() as first:
            self.assertTrue(first)
            with gpu.slot() as second:
                self.assertFalse(second)
        with gpu.slot() as third:
            self.assertTrue(third)

    def test_admission(self):
        card = {"total_mib": 6144, "used_mib": 1700}
        with patch.dict(os.environ, {}, clear=True), patch.object(gpu.performance, "gpu_sample", return_value=[card]):
            self.assertTrue(gpu.available(4096))
            self.assertFalse(gpu.available(5120))
        with patch.dict(os.environ, {"CUDA_VISIBLE_DEVICES": "0"}, clear=True):
            self.assertFalse(gpu.available(0))

    def test_cpu_only_default(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(speech_hiur, "_decode_cuda") as cuda, patch.object(speech_hiur, "_model", return_value=object()), patch.object(speech_hiur, "_decode", return_value=[{"w": "ok"}]):
            self.assertEqual(speech_hiur.transcribe(np.zeros(10), "hi"), [{"w": "ok"}])
            cuda.assert_not_called()

    def test_gpu_failure_during_iteration_retries_entire_audio(self):
        def bad_segments():
            yield NS(words=[NS(word="partial", start=0, end=.1)], end=.1)
            raise RuntimeError("CUDA out of memory")

        def good_segments():
            yield NS(words=[NS(word="complete", start=0, end=.2)], end=.2)

        cuda = NS(transcribe=lambda *args, **kwargs: (bad_segments(), None))
        cpu = NS(transcribe=lambda *args, **kwargs: (good_segments(), None))
        with patch.dict(os.environ, {"PEAKCUT_WHISPER_DEVICE": "cuda"}), patch.object(speech_hiur, "_new_model", return_value=cuda), patch.object(speech_hiur, "_model", return_value=cpu):
            words = speech_hiur.transcribe(np.zeros(16000), "ur")
            self.assertEqual(words, [{"w": "complete", "s": 0, "e": .2}])
        with gpu.slot() as available:
            self.assertTrue(available)

    def test_non_cuda_error_not_retried(self):
        with patch.dict(os.environ, {"PEAKCUT_WHISPER_DEVICE": "cuda"}), patch.object(speech_hiur, "_decode_cuda", side_effect=ValueError("invalid language")), patch.object(speech_hiur, "_model") as cpu:
            with self.assertRaises(ValueError):
                speech_hiur.transcribe(np.zeros(10), "hi")
            cpu.assert_not_called()


if __name__ == "__main__":
    unittest.main()
