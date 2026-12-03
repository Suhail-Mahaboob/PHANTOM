from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QLabel


class VideoPreview(QLabel):
    sample_clicked = Signal(float, float)

    def __init__(self):
        super().__init__()
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumSize(640, 360)
        self.setStyleSheet("background:#080808;border:1px solid #555;color:#aaa;")
        self.setText("CONNECT A CAMERA TO BEGIN")
        self._image_size = None
        self._display_rect = None
        self.sample_mode = False

    def show_frame(self, frame):
        import cv2
        h, w, channels = frame.shape
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        qimage = QImage(rgb.data, w, h, channels * w, QImage.Format.Format_RGB888).copy()
        pixmap = QPixmap.fromImage(qimage)
        scaled = pixmap.scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self.setPixmap(scaled)
        self._image_size = (w, h)
        x = (self.width() - scaled.width()) / 2
        y = (self.height() - scaled.height()) / 2
        self._display_rect = (x, y, scaled.width(), scaled.height())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # The next timer tick will redraw at the new size.

    def mousePressEvent(self, event):
        if not self.sample_mode or not self._display_rect or not self._image_size:
            return super().mousePressEvent(event)
        x, y, width, height = self._display_rect
        px, py = event.position().x(), event.position().y()
        if x <= px <= x + width and y <= py <= y + height:
            self.sample_clicked.emit((px - x) / width, (py - y) / height)
