#!/usr/bin/env python3
"""USB Microscope Viewer for Orange Pi Zero 2W.

A lightweight PyQt6/OpenCV viewer viewer for UVC USB microscopes.
Default target: /dev/video1, MJPEG, 640x480, 10 FPS.
"""

import glob
import os
import sys
from datetime import datetime

import cv2
import numpy as np
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QImage, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import QApplication, QLabel, QPushButton, QHBoxLayout, QWidget


WIDTH = int(os.getenv("MICROSCOPE_WIDTH", "640"))
HEIGHT = int(os.getenv("MICROSCOPE_HEIGHT", "480"))
FPS = int(os.getenv("MICROSCOPE_FPS", "10"))
START_DEVICE = os.getenv("MICROSCOPE_DEVICE", "/dev/video1")

# FIT     = keep aspect ratio and leave black bars
# FILL    = keep aspect ratio, fill screen, crop edges
# STRETCH = ignore aspect ratio and fill the whole screen
DISPLAY_MODE = os.getenv("MICROSCOPE_DISPLAY_MODE", "STRETCH")


class VideoLabel(QLabel):
    def __init__(self):
        super().__init__()
        self.crosshair = False
        self.current_pixmap = None
        self.setStyleSheet("background:black;")

    def set_frame(self, pixmap):
        self.current_pixmap = pixmap
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), Qt.GlobalColor.black)

        if self.current_pixmap:
            if DISPLAY_MODE == "STRETCH":
                scaled = self.current_pixmap.scaled(
                    self.size(),
                    Qt.AspectRatioMode.IgnoreAspectRatio,
                    Qt.TransformationMode.FastTransformation,
                )
                painter.drawPixmap(0, 0, scaled)

            elif DISPLAY_MODE == "FILL":
                scaled = self.current_pixmap.scaled(
                    self.size(),
                    Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                    Qt.TransformationMode.FastTransformation,
                )
                x = (self.width() - scaled.width()) // 2
                y = (self.height() - scaled.height()) // 2
                painter.drawPixmap(x, y, scaled)

            else:
                scaled = self.current_pixmap.scaled(
                    self.size(),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.FastTransformation,
                )
                x = (self.width() - scaled.width()) // 2
                y = (self.height() - scaled.height()) // 2
                painter.drawPixmap(x, y, scaled)

        if self.crosshair:
            w = self.width()
            h = self.height()
            cx = w // 2
            cy = h // 2
            size = 22
            gap = 5

            pen = QPen(Qt.GlobalColor.red)
            pen.setWidth(2)
            painter.setPen(pen)

            painter.drawLine(cx - size, cy, cx - gap, cy)
            painter.drawLine(cx + gap, cy, cx + size, cy)
            painter.drawLine(cx, cy - size, cx, cy - gap)
            painter.drawLine(cx, cy + gap, cx, cy + size)


class Microscope(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("USB Microscope Viewer")
        self.setStyleSheet("background:black;")

        self.video = VideoLabel()
        self.video.setParent(self)

        self.cap = self.open_camera()

        self.hflip = False
        self.vflip = False
        self.freeze = False
        self.sharpen = False
        self.zoom = 1.0
        self.last_frame = None

        self.controls = QWidget(self)
        self.controls.setStyleSheet(
            """
            QWidget {
                background: rgba(20, 20, 20, 95);
                border-radius: 12px;
            }
            QPushButton {
                background: rgba(255, 255, 255, 75);
                color: white;
                border: 1px solid rgba(255,255,255,80);
                border-radius: 8px;
                padding: 7px 10px;
                font-size: 13px;
            }
            QPushButton:pressed {
                background: rgba(255, 255, 255, 150);
            }
            """
        )

        row = QHBoxLayout(self.controls)
        row.setContentsMargins(8, 8, 8, 8)
        row.setSpacing(6)

        # No Fullscreen button: the app starts fullscreen automatically.
        buttons = [
            ("H Mirror", self.toggle_hflip),
            ("V Flip", self.toggle_vflip),
            ("Cross", self.toggle_cross),
            ("Freeze", self.toggle_freeze),
            ("Sharp", self.toggle_sharp),
            ("Zoom +", self.zoom_in),
            ("Zoom -", self.zoom_out),
            ("Zoom Reset", self.zoom_reset),
            ("Snapshot", self.capture),
        ]

        for text, fn in buttons:
            button = QPushButton(text)
            button.clicked.connect(fn)
            button.setMinimumHeight(40)
            row.addWidget(button)

        self.timer = QTimer()
        self.timer.timeout.connect(self.update_frame)
        self.timer.start(max(1, int(1000 / FPS)))

        self.resize(WIDTH, HEIGHT)

    def open_camera(self):
        devices = [START_DEVICE] + sorted(glob.glob("/dev/video*"))
        seen = []

        for dev in devices:
            if dev in seen:
                continue
            seen.append(dev)

            cap = cv2.VideoCapture(dev, cv2.CAP_V4L2)
            cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, WIDTH)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, HEIGHT)
            cap.set(cv2.CAP_PROP_FPS, FPS)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

            if cap.isOpened():
                ret, frame = cap.read()
                if ret and frame is not None:
                    print(f"Camera opened: {dev} {frame.shape}", flush=True)
                    return cap

            cap.release()

        print("Camera not found", flush=True)
        return cv2.VideoCapture()

    def resizeEvent(self, event):
        self.video.setGeometry(0, 0, self.width(), self.height())

        control_width = min(self.width() - 16, 900)
        control_height = 58

        self.controls.setGeometry(
            (self.width() - control_width) // 2,
            self.height() - control_height - 10,
            control_width,
            control_height,
        )

    def update_frame(self):
        if not self.cap or not self.cap.isOpened():
            return

        if not self.freeze:
            ret, frame = self.cap.read()
            if not ret:
                return
            self.last_frame = frame.copy()
        else:
            if self.last_frame is None:
                return
            frame = self.last_frame.copy()

        if self.hflip:
            frame = cv2.flip(frame, 1)

        if self.vflip:
            frame = cv2.flip(frame, 0)

        if self.zoom > 1.0:
            h, w = frame.shape[:2]
            nw = int(w / self.zoom)
            nh = int(h / self.zoom)
            x1 = (w - nw) // 2
            y1 = (h - nh) // 2
            frame = frame[y1 : y1 + nh, x1 : x1 + nw]
            frame = cv2.resize(frame, (w, h), interpolation=cv2.INTER_LINEAR)

        if self.sharpen:
            kernel = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]])
            frame = cv2.filter2D(frame, -1, kernel)

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, channels = rgb.shape
        image = QImage(rgb.data, w, h, channels * w, QImage.Format.Format_RGB888)
        self.video.set_frame(QPixmap.fromImage(image))

    def toggle_hflip(self):
        self.hflip = not self.hflip

    def toggle_vflip(self):
        self.vflip = not self.vflip

    def toggle_cross(self):
        self.video.crosshair = not self.video.crosshair
        self.video.update()

    def toggle_freeze(self):
        self.freeze = not self.freeze

    def toggle_sharp(self):
        self.sharpen = not self.sharpen

    def zoom_in(self):
        self.zoom = min(self.zoom + 0.25, 4.0)

    def zoom_out(self):
        self.zoom = max(self.zoom - 0.25, 1.0)

    def zoom_reset(self):
        self.zoom = 1.0

    def capture(self):
        if self.last_frame is None:
            return

        os.makedirs("microscope_snapshots", exist_ok=True)
        filename = datetime.now().strftime("microscope_snapshots/microscope_%Y%m%d_%H%M%S.jpg")

        frame = self.last_frame.copy()

        if self.hflip:
            frame = cv2.flip(frame, 1)

        if self.vflip:
            frame = cv2.flip(frame, 0)

        if self.zoom > 1.0:
            h, w = frame.shape[:2]
            nw = int(w / self.zoom)
            nh = int(h / self.zoom)
            x1 = (w - nw) // 2
            y1 = (h - nh) // 2
            frame = frame[y1 : y1 + nh, x1 : x1 + nw]
            frame = cv2.resize(frame, (w, h), interpolation=cv2.INTER_LINEAR)

        cv2.imwrite(filename, frame)
        print(f"Saved: {filename}", flush=True)

    def keyPressEvent(self, event):
        key = event.key()

        if key == Qt.Key.Key_H:
            self.toggle_hflip()
        elif key == Qt.Key.Key_V:
            self.toggle_vflip()
        elif key == Qt.Key.Key_Space:
            self.toggle_freeze()
        elif key == Qt.Key.Key_C:
            self.toggle_cross()
        elif key == Qt.Key.Key_P:
            self.capture()
        elif key == Qt.Key.Key_R:
            self.zoom_reset()

    def closeEvent(self, event):
        if self.cap:
            self.cap.release()
        event.accept()


def main():
    app = QApplication(sys.argv)
    window = Microscope()
    window.showFullScreen()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
