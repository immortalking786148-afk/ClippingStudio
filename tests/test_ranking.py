"""Deterministic editorial ranking tests: no models, API or media needed."""
import unittest
from studio import ranking


class RankingTests(unittest.TestCase):
    def test_dense_complete_speech_beats_loud_dead_air(self):
        words = [{"s": i * .5, "e": i * .5 + .4, "w": "word." if i == 19 else "word"}
                 for i in range(20)]
        evidence = ranking.Evidence(words, [0] * 10 + [3] * 10)
        self.assertGreater(evidence.priority({"score": 50}, 0, 10, False),
                           evidence.priority({"score": 50}, 10, 20, False))

    def test_candidates_fit_bounds(self):
        lines = [{"s": i, "e": i + 4} for i in range(0, 60, 5)]
        candidates = ranking.local_candidates(lines, 15, 30, 60)
        self.assertTrue(candidates)
        self.assertLessEqual(len(candidates), len(lines) * 2)
        for c in candidates:
            self.assertTrue(0 <= c["start"] < c["end"] <= 60)
            self.assertTrue(15 <= c["end"] - c["start"] <= 30)
            self.assertEqual(c["score"], 50)

    def test_score_not_mutated(self):
        evidence = ranking.Evidence([], [])
        clip = {"score": 72}
        evidence.priority(clip, 0, 20)
        self.assertEqual(clip["score"], 72)

    def test_missing_and_nonfinite(self):
        evidence = ranking.Evidence([{"s": float("nan"), "e": 1, "w": "bad"}], [float("inf")])
        self.assertEqual(evidence.signals(0, 10)["editorial"], 0)
        self.assertEqual(ranking.local_candidates([], 15, 30, 60), [])

    def test_unicode_sentence_end(self):
        evidence = ranking.Evidence([{"s": 0, "e": 4, "w": "है।"}], [])
        self.assertEqual(evidence.signals(0, 4.2)["closure"], 1)


if __name__ == "__main__":
    unittest.main()
