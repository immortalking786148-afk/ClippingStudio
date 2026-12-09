import unittest
from unittest.mock import patch
import numpy as np
from studio import speaker


class SpeakerTests(unittest.TestCase):
    def test_stable_one_and_two(self):
        left, right = (40, 40, 60, 70), (240, 40, 60, 70)
        self.assertEqual(speaker.stable_faces([[left]] * 5), [left])
        self.assertEqual(speaker.stable_faces([[right, left]] * 5), [left, right])

    def test_unstable_scene_rejected(self):
        self.assertEqual(speaker.stable_faces([[(20, 40, 60, 70)], [(200, 40, 60, 70)], [(20, 40, 60, 70)]]), [])
        self.assertEqual(speaker.stable_faces([[]] * 5), [])

    def test_audio_gate(self):
        activity = np.array([[10, 1]] * 4 + [[1, 10]] * 4)
        self.assertEqual(speaker.speaker_windows(activity, np.array([1., .01])), [0, None])

    def test_switch_requires_two_votes(self):
        self.assertEqual(speaker.plan_for_votes([0, 0, 1, 0, 1, 1], [.2, .8]), [(0, .2), (5, .8)])
        self.assertEqual(speaker.plan_for_votes([None, None, 0, 1, None], [.2, .8]), [])

    def test_safe_expression(self):
        expr = speaker.crop_expression([(0, .2), (3, .8)])
        self.assertIn("if(lt(t,3.000)", expr)
        self.assertIn("max(0,min(iw-ow", expr)
        with self.assertRaises(ValueError):
            speaker.crop_expression([(0, float("nan"))])

    def test_optional_failure(self):
        with patch.object(speaker, "_run", side_effect=OSError("missing")):
            self.assertEqual(speaker.analyze("unused.mp4", 0, 20), [])
        self.assertEqual(speaker.analyze("unused.mp4", 0, 181), [])


if __name__ == "__main__":
    unittest.main()
