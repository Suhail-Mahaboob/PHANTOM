from __future__ import annotations
import cv2
import numpy as np


class InvisibilityEffect:
    """Multi-colour cloth key with a captured static background."""
    name = "Invisibility"

    def __init__(self):
        self.background = None
        self.enabled = True
        self.hues = []
        self.tolerance = 15
        self.sat_min = 45
        self.val_min = 35

    @property
    def hue(self):
        return self.hues[-1] if self.hues else 0

    def capture_background(self, frame):
        self.background = frame.copy()

    def reset_background(self):
        self.background = None

    def clear_samples(self):
        self.hues.clear()
        self.sat_min = 45
        self.val_min = 35

    def sample(self, frame, x_norm, y_norm):
        h, w = frame.shape[:2]
        px = int(np.clip(x_norm, 0, 1) * (w - 1))
        py = int(np.clip(y_norm, 0, 1) * (h - 1))
        patch = frame[max(0, py-5):min(h, py+6), max(0, px-5):min(w, px+6)]
        hsv = cv2.cvtColor(patch, cv2.COLOR_BGR2HSV)
        hh, ss, vv = np.median(hsv.reshape(-1, 3), axis=0)
        if ss < 35 or vv < 25:
            raise ValueError("Choose a visible, well-lit coloured patch. Very dark, grey or white areas are difficult to key.")
        hue = int(hh)
        if all(min(abs(hue - old), 180 - abs(hue - old)) > 4 for old in self.hues):
            self.hues.append(hue)
        self.sat_min = min(self.sat_min, max(20, int(ss * 0.35))) if len(self.hues) > 1 else max(20, int(ss * 0.35))
        self.val_min = min(self.val_min, max(18, int(vv * 0.25))) if len(self.hues) > 1 else max(18, int(vv * 0.25))
        return len(self.hues)

    def _hue_mask(self, hsv, hue):
        lo, hi = hue - self.tolerance, hue + self.tolerance
        if lo < 0:
            a = cv2.inRange(hsv, np.array([0, self.sat_min, self.val_min]), np.array([hi, 255, 255]))
            b = cv2.inRange(hsv, np.array([180 + lo, self.sat_min, self.val_min]), np.array([179, 255, 255]))
            return a | b
        if hi > 179:
            a = cv2.inRange(hsv, np.array([lo, self.sat_min, self.val_min]), np.array([179, 255, 255]))
            b = cv2.inRange(hsv, np.array([0, self.sat_min, self.val_min]), np.array([hi - 180, 255, 255]))
            return a | b
        return cv2.inRange(hsv, np.array([lo, self.sat_min, self.val_min]), np.array([hi, 255, 255]))

    def process(self, frame):
        if not self.enabled or self.background is None or not self.hues:
            return frame
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        mask = np.zeros(frame.shape[:2], dtype=np.uint8)
        for hue in self.hues:
            mask |= self._hue_mask(hsv, hue)
        kernel = np.ones((5, 5), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=1)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
        mask = cv2.GaussianBlur(mask, (11, 11), 0).astype(np.float32)[:, :, None] / 255.0
        bg = self.background
        if bg.shape[:2] != frame.shape[:2]:
            bg = cv2.resize(bg, (frame.shape[1], frame.shape[0]))
        result = frame.astype(np.float32) * (1.0 - mask) + bg.astype(np.float32) * mask
        return np.clip(result, 0, 255).astype(np.uint8)
