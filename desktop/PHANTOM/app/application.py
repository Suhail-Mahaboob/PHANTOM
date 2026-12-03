from __future__ import annotations
import sys
import time
from pathlib import Path

import cv2
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFileDialog, QFrame, QHBoxLayout, QLabel,
    QMainWindow, QMessageBox, QPushButton, QSlider, QVBoxLayout, QWidget,
)

from app.camera import Camera, probe_cameras
from effects.invisibility import InvisibilityEffect
from effects.xray import XRayEffect
from ui.preview import VideoPreview

APP_DIR = Path(__file__).resolve().parent.parent

STYLE = """
QMainWindow, QWidget { background:#111; color:#f1f1f1; font-family:Arial; }
QLabel#eyebrow { color:#aaa; font-size:10px; letter-spacing:2px; }
QLabel#headline { color:#fff; font-family:Georgia,serif; font-size:30px; font-weight:bold; }
QLabel#muted { color:#aaa; font-size:11px; }
QFrame#panel { background:#1b1b1b; border:1px solid #444; }
QPushButton { background:#eee; color:#111; border:0; padding:10px 13px; font-weight:bold; }
QPushButton:hover { background:#ccc; }
QPushButton:disabled { background:#444; color:#888; }
QPushButton#secondary { background:#292929; color:#eee; border:1px solid #666; }
QPushButton#secondary:hover { background:#383838; }
QComboBox { background:#222; color:#fff; border:1px solid #666; padding:8px; min-width:150px; }
QSlider::groove:horizontal { height:5px; background:#555; }
QSlider::handle:horizontal { background:#fff; width:13px; margin:-5px 0; border-radius:6px; }
"""


class PhantomWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PHANTOM — Visual Effects Studio")
        self.resize(1280, 820)
        self.camera = None
        self.camera_index = None
        self.cloak = InvisibilityEffect()
        self.xray = None
        self.current_frame = None
        self.current_output = None
        self.recording = None
        self.record_path = None
        self.last_tick = time.perf_counter()
        self.frame_count = 0
        self.fps = 0.0
        self._build_ui()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_frame)
        self.timer.start(30)
        self.refresh_cameras(auto_open=True)

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(24, 20, 24, 18)
        root.setSpacing(14)

        top = QHBoxLayout()
        brand = QVBoxLayout()
        eyebrow = QLabel("REAL-TIME COMPUTER VISION  /  VOL. 001")
        eyebrow.setObjectName("eyebrow")
        headline = QLabel("PHANTOM")
        headline.setObjectName("headline")
        subtitle = QLabel("THE VISUAL EFFECTS STUDIO")
        subtitle.setObjectName("muted")
        brand.addWidget(eyebrow)
        brand.addWidget(headline)
        brand.addWidget(subtitle)
        top.addLayout(brand)
        top.addStretch()
        self.status_label = QLabel("● INITIALIZING")
        self.status_label.setStyleSheet("color:#bbb;font-size:11px;font-weight:bold;")
        top.addWidget(self.status_label, alignment=Qt.AlignmentFlag.AlignVCenter)
        root.addLayout(top)

        body = QHBoxLayout()
        body.setSpacing(14)
        root.addLayout(body, 1)

        left = QVBoxLayout()
        left.setSpacing(10)
        preview_title = QLabel("01 / LIVE VIEW")
        preview_title.setObjectName("eyebrow")
        left.addWidget(preview_title)
        self.preview = VideoPreview()
        self.preview.sample_clicked.connect(self.sample_cloth)
        left.addWidget(self.preview, 1)
        self.frame_info = QLabel("Waiting for camera…")
        self.frame_info.setObjectName("muted")
        left.addWidget(self.frame_info)
        body.addLayout(left, 3)

        side = QFrame()
        side.setObjectName("panel")
        side.setFixedWidth(310)
        side_layout = QVBoxLayout(side)
        side_layout.setContentsMargins(16, 16, 16, 16)
        side_layout.setSpacing(11)
        side_heading = QLabel("CONTROL DESK")
        side_heading.setStyleSheet("font-family:Georgia,serif;font-size:18px;font-weight:bold;")
        side_layout.addWidget(side_heading)
        side_layout.addWidget(self._section_label("02 / INPUT SOURCE"))
        self.camera_combo = QComboBox()
        self.camera_combo.currentIndexChanged.connect(self.change_camera)
        side_layout.addWidget(self.camera_combo)
        refresh = QPushButton("↻  SCAN CAMERAS")
        refresh.setObjectName("secondary")
        refresh.clicked.connect(lambda: self.refresh_cameras(auto_open=False))
        side_layout.addWidget(refresh)

        side_layout.addWidget(self._section_label("03 / EFFECT MODE"))
        self.effect_combo = QComboBox()
        self.effect_combo.addItems(["Original Camera", "Invisibility", "X-Ray Vision"])
        self.effect_combo.currentTextChanged.connect(self.change_effect)
        side_layout.addWidget(self.effect_combo)

        side_layout.addWidget(self._section_label("04 / INVISIBILITY CONTROLS"))
        self.sample_button = QPushButton("I. SAMPLE CLOTH COLOURS")
        self.sample_button.clicked.connect(self.begin_sample)
        side_layout.addWidget(self.sample_button)
        clear_samples = QPushButton("CLEAR CLOTH SAMPLES")
        clear_samples.setObjectName("secondary")
        clear_samples.clicked.connect(self.clear_cloth_samples)
        side_layout.addWidget(clear_samples)
        self.capture_button = QPushButton("II. CAPTURE EMPTY BACKGROUND")
        self.capture_button.setObjectName("secondary")
        self.capture_button.clicked.connect(self.capture_background)
        side_layout.addWidget(self.capture_button)
        self.tolerance_label = QLabel("COLOUR TOLERANCE · 12")
        self.tolerance_label.setObjectName("muted")
        side_layout.addWidget(self.tolerance_label)
        self.tolerance = QSlider(Qt.Orientation.Horizontal)
        self.tolerance.setRange(3, 35)
        self.tolerance.setValue(12)
        self.tolerance.valueChanged.connect(self.set_tolerance)
        side_layout.addWidget(self.tolerance)
        reset = QPushButton("RESET BACKGROUND")
        reset.setObjectName("secondary")
        reset.clicked.connect(self.reset_background)
        side_layout.addWidget(reset)

        side_layout.addWidget(self._section_label("05 / OUTPUT"))
        screenshot = QPushButton("SAVE FRAME")
        screenshot.clicked.connect(self.save_frame)
        side_layout.addWidget(screenshot)
        self.record_button = QPushButton("START VIDEO RECORDING")
        self.record_button.setObjectName("secondary")
        self.record_button.clicked.connect(self.toggle_recording)
        side_layout.addWidget(self.record_button)
        side_layout.addStretch()
        self.message_label = QLabel("Local processing · No cloud required")
        self.message_label.setWordWrap(True)
        self.message_label.setObjectName("muted")
        side_layout.addWidget(self.message_label)
        body.addWidget(side, 0)

        footer = QHBoxLayout()
        footer.addWidget(QLabel("PHANTOM LABS  ·  BUILD 004"))
        footer.addStretch()
        footer_note = QLabel("MACOS + WINDOWS  /  LOCAL-FIRST")
        footer_note.setObjectName("muted")
        footer.addWidget(footer_note)
        root.addLayout(footer)

        file_menu = self.menuBar().addMenu("File")
        exit_action = QAction("Exit", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        self.setStyleSheet(STYLE)

    @staticmethod
    def _section_label(text):
        label = QLabel(text)
        label.setObjectName("eyebrow")
        return label

    def refresh_cameras(self, auto_open=False):
        self.status_label.setText("● SCANNING CAMERAS")
        QApplication.processEvents()
        current = self.camera_index
        indices = probe_cameras(8)
        self.camera_combo.blockSignals(True)
        self.camera_combo.clear()
        for index in indices:
            self.camera_combo.addItem(f"Camera {index}", index)
        self.camera_combo.blockSignals(False)
        if not indices:
            self.status_label.setText("● NO CAMERA FOUND")
            self.message_label.setText("Connect a webcam and scan again. Check camera permissions.")
            return
        target = current if current in indices else indices[0]
        position = indices.index(target)
        self.camera_combo.setCurrentIndex(position)
        if auto_open or target != self.camera_index:
            self.open_camera(target)
        else:
            self.status_label.setText("● CAMERA LIST UPDATED")

    def change_camera(self, combo_index):
        if combo_index < 0:
            return
        index = self.camera_combo.itemData(combo_index)
        if index is not None and index != self.camera_index:
            self.open_camera(index)

    def open_camera(self, index):
        try:
            new_camera = Camera(int(index))
            if self.camera:
                self.camera.release()
            self.camera = new_camera
            self.camera_index = int(index)
            self.status_label.setText(f"● CAMERA {index} ACTIVE")
            self.message_label.setText("Camera connected. Choose an effect mode.")
        except Exception as exc:
            self.status_label.setText("● CAMERA ERROR")
            self.message_label.setText(str(exc))
            QMessageBox.warning(self, "Camera unavailable", str(exc))

    def change_effect(self, name):
        if name == "X-Ray Vision" and self.xray is None:
            try:
                self.xray = XRayEffect()
            except Exception as exc:
                QMessageBox.warning(self, "X-Ray Vision unavailable", str(exc))
                self.effect_combo.blockSignals(True)
                self.effect_combo.setCurrentText("Original Camera")
                self.effect_combo.blockSignals(False)
                return
        if name == "Invisibility":
            self.message_label.setText("Sample each distinct cloth colour, then capture the empty background.")
        elif name == "X-Ray Vision":
            self.message_label.setText("X-Ray vision active. Keep your upper body visible and use steady, even lighting.")
        else:
            self.message_label.setText("Original camera feed. Select an effect to begin.")

    def begin_sample(self):
        if self.current_frame is None:
            self.message_label.setText("No camera frame available yet.")
            return
        self.preview.sample_mode = not self.preview.sample_mode
        if self.preview.sample_mode:
            self.sample_button.setText("DONE SAMPLING")
            self.message_label.setText("CLICK EACH DISTINCT, WELL-LIT CLOTH COLOUR. CLICK DONE SAMPLING WHEN FINISHED.")
        else:
            self.sample_button.setText("I. SAMPLE CLOTH COLOURS")
            self.message_label.setText(f"{len(self.cloak.hues)} cloth colours saved. Capture the empty background next.")

    def sample_cloth(self, x, y):
        try:
            count = self.cloak.sample(self.current_frame, x, y)
            self.message_label.setText(f"Cloth colours sampled: {count}. Click another colour, or DONE SAMPLING.")
        except ValueError as exc:
            self.message_label.setText(str(exc))

    def clear_cloth_samples(self):
        self.cloak.clear_samples()
        self.message_label.setText("Cloth colour samples cleared. Sample the cloth again.")

    def capture_background(self):
        if self.current_frame is None:
            self.message_label.setText("No camera frame available.")
            return
        self.cloak.capture_background(self.current_frame)
        self.message_label.setText(f"Background captured · {len(self.cloak.hues)} cloth colours keyed. Keep camera and lighting still.")

    def reset_background(self):
        self.cloak.reset_background()
        self.message_label.setText("Background cleared.")

    def set_tolerance(self, value):
        self.cloak.tolerance = value
        self.tolerance_label.setText(f"COLOUR TOLERANCE · {value}")

    def update_frame(self):
        if self.camera is None:
            return
        ok, frame = self.camera.read()
        if not ok or frame is None:
            return
        frame = cv2.flip(frame, 1)
        self.current_frame = frame
        mode = self.effect_combo.currentText()
        if mode == "Invisibility":
            output = self.cloak.process(frame)
        elif mode == "X-Ray Vision" and self.xray:
            output = self.xray.process(frame)
        else:
            output = frame
        self.current_output = output.copy()
        self.preview.show_frame(output)
        if self.recording is not None:
            self.recording.write(output)
        self.frame_count += 1
        now = time.perf_counter()
        if now - self.last_tick >= 1.0:
            self.fps = self.frame_count / (now - self.last_tick)
            self.frame_count = 0
            self.last_tick = now
            h, w = output.shape[:2]
            self.frame_info.setText(f"{w} × {h}  ·  {self.fps:.1f} FPS  ·  CAMERA {self.camera_index}")

    def save_frame(self):
        if self.current_frame is None:
            self.message_label.setText("No frame to save yet.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save PHANTOM frame", "phantom-frame.jpg", "JPEG Image (*.jpg);;PNG Image (*.png)")
        if not path:
            return
        frame = self._current_output()
        cv2.imwrite(path, frame)
        self.message_label.setText(f"Frame saved: {Path(path).name}")

    def _current_output(self):
        return self.current_output if self.current_output is not None else self.current_frame

    def toggle_recording(self):
        if self.recording is not None:
            self.recording.release()
            self.recording = None
            self.record_button.setText("START VIDEO RECORDING")
            self.message_label.setText(f"Recording saved: {self.record_path.name}")
            return
        if self.current_frame is None:
            self.message_label.setText("Connect a camera before recording.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Record PHANTOM video", "phantom-recording.avi", "AVI Video (*.avi)")
        if not path:
            return
        h, w = self.current_frame.shape[:2]
        writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"MJPG"), 25.0, (w, h))
        if not writer.isOpened():
            writer.release()
            QMessageBox.warning(self, "Recording failed", "Could not create the video file at that location.")
            return
        self.recording = writer
        self.record_path = Path(path)
        self.record_button.setText("STOP VIDEO RECORDING")
        self.message_label.setText("Recording processed output…")

    def closeEvent(self, event):
        self.timer.stop()
        if self.recording is not None:
            self.recording.release()
        if self.camera:
            self.camera.release()
        if self.xray:
            self.xray.close()
        event.accept()


def run():
    app = QApplication(sys.argv)
    app.setApplicationName("PHANTOM")
    window = PhantomWindow()
    window.show()
    return app.exec()
