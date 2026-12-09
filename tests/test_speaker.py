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

    def test_cut_gate(self):
        black = np.zeros((speaker.HEIGHT, speaker.WIDTH), np.uint8)
        white = np.full_like(black, 255)
        self.assertTrue(speaker.scene_change(np.stack([black, black, white])))
        self.assertFalse(speaker.scene_change(np.stack([black, black])))

    def test_conversation_gate(self):
        self.assertTrue(speaker.conversation([0, 0, 1, 1, None]))
        self.assertFalse(speaker.conversation([0, 0, 0, 0, 0, 1, None]))
        self.assertFalse(speaker.conversation([None] * 10))
        self.assertFalse(speaker.conversation([0, 0, 0, 0, 0, 0, 0, 0, 0, 1]))

    def test_split_regions_and_filter(self):
        faces = [(40, 40, 50, 50), (250, 40, 50, 50)]
        regions = speaker.split_regions(faces, 16 / 9)
        self.assertEqual(len(regions), 2)
        for x, y, w, h in regions:
            self.assertTrue(0 <= x <= 1 - w + 1e-8)
            self.assertTrue(0 <= y <= 1 - h + 1e-8)
            self.assertAlmostEqual(w / h * 16 / 9, 1080 / 960)
        self.assertIn("vstack=inputs=2[v0]", speaker.split_filter(regions, 1080, 1920, 30))
        self.assertEqual(speaker.split_regions(faces, 1), [])
        with self.assertRaises(ValueError):
            speaker.split_filter([(0,0,2,1), (0,0,1,1)], 1080, 1920, 30)

    def test_tracking_plan(self):
        samples = [[(30 + i * 9, 40, 60, 70)] for i in range(10)]
        plan = speaker.tracking_plan(samples)
        self.assertTrue(plan)
        self.assertEqual(plan[0][0], 0)
        self.assertGreater(plan[-1][1], plan[0][1])
        self.assertIn("max(0,min(1", speaker.crop_expression(plan, smooth=True))
        self.assertEqual(speaker.tracking_plan(samples[:4] + [[]] + samples[5:]), [])
        self.assertEqual(speaker.tracking_plan([[(10, 40, 60, 70)], [(200, 40, 60, 70)], [(10, 40, 60, 70)]]), [])

    def test_optional_failure(self):
        with patch.object(speaker, "_run", side_effect=OSError("missing")):
            self.assertEqual(speaker.analyze("unused.mp4", 0, 20), [])
        self.assertEqual(speaker.analyze("unused.mp4", 0, 181), [])


if __name__ == "__main__":
    unittest.main()
