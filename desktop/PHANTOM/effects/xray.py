from __future__ import annotations

import cv2
import numpy as np


class XRayEffect:
    """Stylized live X-ray effect: translucent body with a restrained bone overlay.

    This is an artistic computer-vision effect, not a medical X-ray.
    """
    name = "X-Ray Vision"

    NOSE = 0
    LEFT_EAR, RIGHT_EAR = 7, 8
    LEFT_SHOULDER, RIGHT_SHOULDER = 11, 12
    LEFT_ELBOW, RIGHT_ELBOW = 13, 14
    LEFT_WRIST, RIGHT_WRIST = 15, 16
    LEFT_HIP, RIGHT_HIP = 23, 24
    LEFT_KNEE, RIGHT_KNEE = 25, 26
    LEFT_ANKLE, RIGHT_ANKLE = 27, 28

    BONE = (225, 245, 255)  # BGR: cool ivory
    SOFT_BONE = (170, 205, 225)

    def __init__(self):
        try:
            import mediapipe as mp
        except ImportError as exc:
            raise RuntimeError("MediaPipe is required for X-Ray Vision. Install the PHANTOM requirements first.") from exc
        self.pose = mp.solutions.pose.Pose(
            static_image_mode=False,
            model_complexity=1,
            smooth_landmarks=True,
            enable_segmentation=True,
            smooth_segmentation=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        self.body_opacity = 0.78
        self.glow = 0.72
        self.mask_threshold = 0.42

    @staticmethod
    def _point(landmarks, idx, w, h, min_visibility=0.48):
        lm = landmarks[idx]
        if getattr(lm, "visibility", 1.0) < min_visibility:
            return None
        return (int(np.clip(lm.x, 0, 1) * (w - 1)), int(np.clip(lm.y, 0, 1) * (h - 1)))

    @staticmethod
    def _mid(a, b):
        if a is None or b is None:
            return None
        return ((a[0] + b[0]) // 2, (a[1] + b[1]) // 2)

    @staticmethod
    def _curve(canvas, points, color, width=2):
        pts = [p for p in points if p is not None]
        if len(pts) >= 2:
            cv2.polylines(canvas, [np.asarray(pts, dtype=np.int32)], False, color, width, cv2.LINE_AA)

    @staticmethod
    def _shaft(canvas, a, b, width=2):
        """Draw a narrow paired bone shaft rather than a thick pose-estimation stick."""
        if a is None or b is None:
            return
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = max(1.0, float(np.hypot(dx, dy)))
        ox, oy = int(round(-dy / length * 3)), int(round(dx / length * 3))
        cv2.line(canvas, (a[0] + ox, a[1] + oy), (b[0] + ox, b[1] + oy), XRayEffect.BONE, width, cv2.LINE_AA)
        cv2.line(canvas, (a[0] - ox, a[1] - oy), (b[0] - ox, b[1] - oy), XRayEffect.BONE, width, cv2.LINE_AA)

    def _draw_skull(self, canvas, lm, w, h, shoulder_width):
        nose = self._point(lm, self.NOSE, w, h, 0.25)
        left_ear = self._point(lm, self.LEFT_EAR, w, h, 0.25)
        right_ear = self._point(lm, self.RIGHT_EAR, w, h, 0.25)
        center = self._mid(left_ear, right_ear) or nose
        if center is None:
            return

        ear_width = int(np.hypot(left_ear[0] - right_ear[0], left_ear[1] - right_ear[1])) if left_ear and right_ear else 0
        skull_w = max(12, int((ear_width or shoulder_width * 0.40) * 0.52))
        skull_h = max(16, int(skull_w * 1.22))
        # Compact cranium and jaw: deliberately no large face-tracking rings.
        cv2.ellipse(canvas, (center[0], center[1] - int(skull_h * .08)), (skull_w, int(skull_h * .78)), 0, 195, 345, self.BONE, 2, cv2.LINE_AA)
        self._curve(canvas, [
            (center[0] - skull_w, center[1] - int(skull_h * .08)),
            (center[0] - int(skull_w * .82), center[1] + int(skull_h * .48)),
            (center[0], center[1] + int(skull_h * .82)),
            (center[0] + int(skull_w * .82), center[1] + int(skull_h * .48)),
            (center[0] + skull_w, center[1] - int(skull_h * .08)),
        ], self.BONE, 2)
        eye_y = center[1] - int(skull_h * .02)
        eye_rx = max(3, int(skull_w * .22))
        eye_ry = max(4, int(skull_h * .17))
        for sign in (-1, 1):
            cv2.ellipse(canvas, (center[0] + sign * int(skull_w * .43), eye_y), (eye_rx, eye_ry), 0, 0, 360, self.SOFT_BONE, 1, cv2.LINE_AA)
        if nose:
            cv2.line(canvas, (center[0], eye_y + eye_ry), (nose[0], nose[1] + 3), self.SOFT_BONE, 1, cv2.LINE_AA)
        jaw_y = center[1] + int(skull_h * .48)
        cv2.line(canvas, (center[0] - int(skull_w * .35), jaw_y), (center[0] + int(skull_w * .35), jaw_y), self.SOFT_BONE, 1, cv2.LINE_AA)

    def _draw_ribcage(self, canvas, neck, pelvis, shoulder_width):
        if neck is None:
            return
        cx = neck[0]
        top = neck[1] + int(shoulder_width * .12)
        bottom = pelvis[1] - int(shoulder_width * .08) if pelvis else top + int(shoulder_width * .58)
        height = max(20, bottom - top)
        half_width = max(12, int(shoulder_width * .31))

        # Sternum and vertebrae.
        cv2.line(canvas, (cx, top), (cx, bottom), self.BONE, 2, cv2.LINE_AA)
        for t in np.linspace(0.08, 0.94, 10):
            y = int(top + height * t)
            cv2.ellipse(canvas, (cx, y), (3, 2), 0, 0, 360, self.BONE, -1, cv2.LINE_AA)

        # Five paired curved ribs, each running from the spine toward the side of the chest.
        for i in range(5):
            t = 0.16 + i * 0.155
            y = int(top + height * t)
            spread = int(half_width * (0.72 + 0.28 * np.sin(np.pi * t)))
            drop = max(5, int(height * .105))
            for sign in (-1, 1):
                pts = [
                    (cx, y),
                    (cx + sign * int(spread * .38), y - 1),
                    (cx + sign * int(spread * .78), y + int(drop * .45)),
                    (cx + sign * spread, y + drop),
                ]
                self._curve(canvas, pts, self.BONE, 2)

    def _draw_pelvis(self, canvas, left_hip, right_hip):
        if left_hip is None or right_hip is None:
            return
        cx = (left_hip[0] + right_hip[0]) // 2
        cy = (left_hip[1] + right_hip[1]) // 2
        half = max(8, int(abs(left_hip[0] - right_hip[0]) * .38))
        self._curve(canvas, [
            (cx - half, cy - 5), (cx - int(half * .9), cy + 8),
            (cx - int(half * .45), cy + 17), (cx, cy + 20),
            (cx + int(half * .45), cy + 17), (cx + int(half * .9), cy + 8),
            (cx + half, cy - 5),
        ], self.BONE, 2)
        cv2.line(canvas, left_hip, (cx - int(half * .45), cy + 17), self.SOFT_BONE, 2, cv2.LINE_AA)
        cv2.line(canvas, right_hip, (cx + int(half * .45), cy + 17), self.SOFT_BONE, 2, cv2.LINE_AA)

    def _draw_anatomy(self, canvas, lm, w, h):
        p = lambda i: self._point(lm, i, w, h)
        ls, rs = p(self.LEFT_SHOULDER), p(self.RIGHT_SHOULDER)
        le, re = p(self.LEFT_ELBOW), p(self.RIGHT_ELBOW)
        lw, rw = p(self.LEFT_WRIST), p(self.RIGHT_WRIST)
        lh, rh = p(self.LEFT_HIP), p(self.RIGHT_HIP)
        lk, rk = p(self.LEFT_KNEE), p(self.RIGHT_KNEE)
        la, ra = p(self.LEFT_ANKLE), p(self.RIGHT_ANKLE)
        if ls and rs:
            shoulder_width = max(20, int(np.hypot(ls[0] - rs[0], ls[1] - rs[1])))
        else:
            shoulder_width = max(20, int(w * .18))
        neck = self._mid(ls, rs)
        pelvis = self._mid(lh, rh)

        self._draw_skull(canvas, lm, w, h, shoulder_width)
        if neck and ls and rs:
            # Clavicles, not a shoulder-width box.
            self._curve(canvas, [neck, ((neck[0] + ls[0]) // 2, neck[1] - 3), ls], self.BONE, 2)
            self._curve(canvas, [neck, ((neck[0] + rs[0]) // 2, neck[1] - 3), rs], self.BONE, 2)
        self._draw_ribcage(canvas, neck, pelvis, shoulder_width)
        self._draw_pelvis(canvas, lh, rh)

        # Long bones: slim paired shafts with small rounded joint ends.
        for a, b in ((ls, le), (le, lw), (rs, re), (re, rw),
                     (lh, lk), (lk, la), (rh, rk), (rk, ra)):
            self._shaft(canvas, a, b, 2)
            for point in (a, b):
                if point:
                    cv2.circle(canvas, point, 3, self.BONE, 1, cv2.LINE_AA)

    def process(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.pose.process(rgb)
        if not results.pose_landmarks or results.segmentation_mask is None:
            return frame

        h, w = frame.shape[:2]
        mask = cv2.resize(results.segmentation_mask, (w, h), interpolation=cv2.INTER_LINEAR)
        mask = cv2.GaussianBlur(mask, (0, 0), 2.2)
        person = np.clip((mask - self.mask_threshold) / (1.0 - self.mask_threshold), 0, 1)
        person = cv2.GaussianBlur(person, (0, 0), 1.5)

        # X-ray treatment is restricted to the detected person; the room remains natural.
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        cool = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR).astype(np.float32)
        cool *= np.array([1.12, 1.02, .82], dtype=np.float32)  # cool blue-grey in BGR
        cool = np.clip(cool, 0, 255).astype(np.uint8)
        cool = cv2.addWeighted(cool, .78, np.full_like(frame, (92, 112, 126)), .22, 0)
        alpha = (person * self.body_opacity)[:, :, None]
        output = np.clip(frame.astype(np.float32) * (1 - alpha) + cool.astype(np.float32) * alpha, 0, 255).astype(np.uint8)

        bones = np.zeros_like(frame)
        self._draw_anatomy(bones, results.pose_landmarks.landmark, w, h)
        bone_mask = cv2.cvtColor(bones, cv2.COLOR_BGR2GRAY)
        bone_mask = cv2.bitwise_and(bone_mask, (person * 255).astype(np.uint8))
        bones = cv2.bitwise_and(bones, bones, mask=bone_mask)

        glow = cv2.GaussianBlur(bones, (0, 0), 5)
        glow = cv2.convertScaleAbs(glow, alpha=self.glow * 1.35)
        output = cv2.addWeighted(output, 1.0, glow, .48, 0)
        output = cv2.addWeighted(output, 1.0, bones, .95, 0)
        return output

    def close(self):
        if self.pose:
            self.pose.close()
