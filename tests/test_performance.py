"""Unit tests for performance telemetry; no GPU or model required."""
import unittest
from unittest.mock import patch
from studio import performance


class PerformanceTests(unittest.TestCase):
    def test_parse(self):
        cards = performance.parse_gpus('0, NVIDIA RTX 3050, 1024, 6144, 20\n1, Other, 10, 100, N/A\nmalformed\n2, Bad, 200, 100, 10')
        self.assertEqual(len(cards), 2)
        self.assertEqual(cards[0]["used_mib"], 1024)
        self.assertEqual(cards[0]["utilization"], 20)
        self.assertIsNone(cards[1]["utilization"])

    def test_missing_gpu_tool(self):
        with patch.object(performance.shutil, "which", return_value=None):
            self.assertEqual(performance.gpu_sample(), [])

    def test_cache(self):
        with patch.object(performance, "_cached", None), patch.object(performance, "_cached_at", 0), patch.object(performance, "_sample", return_value={"scope": "system"}) as probe:
            self.assertEqual(performance.snapshot(), performance.snapshot())
            probe.assert_called_once()


if __name__ == "__main__":
    unittest.main()
