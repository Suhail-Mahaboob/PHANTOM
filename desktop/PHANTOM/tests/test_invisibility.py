import unittest
import numpy as np
from effects.invisibility import InvisibilityEffect


class InvisibilityTests(unittest.TestCase):
    def test_no_background_returns_original_frame(self):
        frame = np.zeros((32, 32, 3), dtype=np.uint8)
        effect = InvisibilityEffect()
        result = effect.process(frame)
        self.assertTrue(np.array_equal(frame, result))

    def test_capture_and_reset_background(self):
        frame = np.full((32, 32, 3), 127, dtype=np.uint8)
        effect = InvisibilityEffect()
        effect.capture_background(frame)
        self.assertIsNotNone(effect.background)
        effect.reset_background()
        self.assertIsNone(effect.background)


if __name__ == "__main__":
    unittest.main()
