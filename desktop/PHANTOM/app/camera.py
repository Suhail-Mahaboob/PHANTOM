from __future__ import annotations
import platform
import cv2


def backend_candidates():
    system = platform.system()
    if system == "Darwin":
        return [cv2.CAP_AVFOUNDATION, cv2.CAP_ANY]
    if system == "Windows":
        return [cv2.CAP_DSHOW, cv2.CAP_MSMF, cv2.CAP_ANY]
    return [cv2.CAP_ANY]


def probe_cameras(max_index: int = 8):
    """Return camera indices that can be opened; indices are portable across OSes."""
    found = []
    for index in range(max_index):
        cap = None
        try:
            for backend in backend_candidates():
                cap = cv2.VideoCapture(index, backend)
                if cap.isOpened():
                    ok, _ = cap.read()
                    if ok:
                        found.append(index)
                        break
                cap.release()
                cap = None
        finally:
            if cap is not None:
                cap.release()
    return found


class Camera:
    def __init__(self, index: int, width: int = 960, height: int = 540):
        self.index = index
        self.cap = None
        errors = []
        for backend in backend_candidates():
            cap = cv2.VideoCapture(index, backend)
            if cap.isOpened():
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
                cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                ok, _ = cap.read()
                if ok:
                    self.cap = cap
                    break
            errors.append(str(backend))
            cap.release()
        if self.cap is None:
            raise RuntimeError(
                f"Could not open camera {index}. Close apps using the camera and check OS camera permissions."
            )

    def read(self):
        if self.cap is None:
            return False, None
        return self.cap.read()

    def release(self):
        if self.cap is not None:
            self.cap.release()
            self.cap = None
