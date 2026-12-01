
import sys
from pathlib import Path

import numpy as np
from astropy.io import fits
from PIL import Image

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QShortcut, QKeySequence
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFileDialog,
    QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QSlider, QSpinBox, QCheckBox, QComboBox,
    QMessageBox
)

import pyqtgraph as pg


class FITSViewer(QMainWindow):
    def __init__(self, filename=None):
        super().__init__()

        self.setWindowTitle("5D FITS Frame Viewer")
        self.resize(650, 850)

        self.hdul = None
        self.data = None
        self.filename = None
        self.frame_index = 0
        self.crop_start = 0
        self.crop_end = None
        self.channel_a = 0

        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.timeout.connect(self.next_frame)

        # Global keyboard shortcuts within the viewer
        self.shortcut_left = QShortcut(
            QKeySequence(Qt.Key_Left), self
        )
        self.shortcut_left.setContext(Qt.WindowShortcut)
        self.shortcut_left.activated.connect(self.previous_frame)

        self.shortcut_right = QShortcut(
            QKeySequence(Qt.Key_Right), self
        )
        self.shortcut_right.setContext(Qt.WindowShortcut)
        self.shortcut_right.activated.connect(self.next_frame)

        self.shortcut_space = QShortcut(
            QKeySequence(Qt.Key_Space), self
        )
        self.shortcut_space.setContext(Qt.WindowShortcut)
        self.shortcut_space.activated.connect(self.toggle_play)

        self.build_ui()

        if filename:
            self.load_fits(filename)

    def build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        # Fast image display
        self.image_view = pg.ImageView()
        layout.addWidget(self.image_view, stretch=1)

        # File controls
        file_row = QHBoxLayout()

        open_btn = QPushButton("Open FITS")
        open_btn.clicked.connect(self.open_file)
        file_row.addWidget(open_btn)

        self.file_label = QLabel("No file loaded")
        file_row.addWidget(self.file_label, stretch=1)

        layout.addLayout(file_row)

        # Frame navigation
        nav = QHBoxLayout()

        self.slider = QSlider(Qt.Horizontal)
        self.slider.valueChanged.connect(self.set_frame)
        nav.addWidget(self.slider, stretch=1)

        prev_btn = QPushButton("◀ Previous")
        prev_btn.clicked.connect(self.previous_frame)
        nav.addWidget(prev_btn)

        next_btn = QPushButton("Next ▶")
        next_btn.clicked.connect(self.next_frame)
        nav.addWidget(next_btn)

        layout.addLayout(nav)

        # Frame number and playback
        controls = QHBoxLayout()

        controls.addWidget(QLabel("Frame:"))

        self.frame_spin = QSpinBox()
        self.frame_spin.valueChanged.connect(self.set_frame)
        controls.addWidget(self.frame_spin)

        self.frame_label = QLabel("/ 0")
        controls.addWidget(self.frame_label)

        play_btn = QPushButton("Play / Pause")
        play_btn.clicked.connect(self.toggle_play)
        controls.addWidget(play_btn)

        controls.addWidget(QLabel("FPS:"))

        self.fps_spin = QSpinBox()
        self.fps_spin.setRange(1, 120)
        self.fps_spin.setValue(30)
        self.fps_spin.valueChanged.connect(self.update_fps)
        controls.addWidget(self.fps_spin)

        controls.addStretch()
        layout.addLayout(controls)

        # Data selection
        options = QHBoxLayout()

        # options.addWidget(QLabel("Axis 0:"))
        # self.channel_a = QComboBox()
        # self.channel_a.addItems(["0", "1"])
        # self.channel_a.currentIndexChanged.connect(
        #     self.update_image
        # )
        # options.addWidget(self.channel_a)

        options.addWidget(QLabel("Forward [0] / Backward [1]:"))
        self.channel_b = QComboBox()
        self.channel_b.addItems(["0", "1"])
        self.channel_b.currentIndexChanged.connect(
            self.update_image
        )
        options.addWidget(self.channel_b)
        

        self.crop_checkbox = QCheckBox("Crop flyback")
        self.crop_checkbox.setChecked(True)
        self.crop_checkbox.stateChanged.connect(
            self.update_image
        )
        options.addWidget(self.crop_checkbox)

        self.auto_levels = QCheckBox("Auto contrast")
        self.auto_levels.setChecked(False)
        self.auto_levels.stateChanged.connect(
            self.update_image
        )
        options.addWidget(self.auto_levels)

        options.addStretch()
        layout.addLayout(options)

        # Export
        export_row = QHBoxLayout()

        save_btn = QPushButton("Save Current Frame")
        save_btn.clicked.connect(self.save_frame)
        export_row.addWidget(save_btn)

        export_row.addStretch()
        layout.addLayout(export_row)

        self.statusBar().showMessage("Ready")

    def open_file(self):
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Open FITS file",
            "",
            "FITS files (*.fits *.fit *.fts);;All files (*)"
        )

        if filename:
            self.load_fits(filename)

    def load_fits(self, filename):
        try:
            # Close previous file
            if self.hdul is not None:
                self.hdul.close()
                self.hdul = None
                self.data = None

            # Memory mapping avoids an unnecessary full copy
            self.hdul = fits.open(
                filename,
                memmap=True,
                do_not_scale_image_data=True
            )
            
            for hdu in self.hdul:
                if not isinstance(hdu, (fits.PrimaryHDU, fits.ImageHDU, fits.CompImageHDU)):
                    continue

                # Check dimensions without loading the full image
                shape = hdu.shape

                if (
                    shape is not None
                    and len(shape) == 5
                    and shape[0] == 2
                    and shape[-1] == 2
                ):
                    self.data = hdu.data
                    header = hdu.header
                    break

            if self.data is None:
                raise ValueError(
                    "No 5D image HDU with shape (2, N, H, W, 2) found."
                )

            self.filename = filename

            self.crop_start = int(
                header.get("Non_flyback_start", 0)
            )
            self.crop_end = int(
                header.get(
                    "Non_flyback_end",
                    self.data.shape[2]
                )
            )

            height = self.data.shape[2]
            self.crop_start = max(
                0, min(self.crop_start, height)
            )
            self.crop_end = max(
                self.crop_start,
                min(self.crop_end, height)
            )

            n_frames = self.data.shape[1]

            self.slider.setRange(0, n_frames - 1)
            self.frame_spin.setRange(0, n_frames - 1)
            self.frame_label.setText(f"/ {n_frames - 1}")

            self.frame_index = 0
            self.slider.setValue(0)
            self.frame_spin.setValue(0)

            self.file_label.setText(
                Path(filename).name
            )

            self.image_view.getView().setAspectLocked(True)

            self.update_image(reset_levels=True)

            self.statusBar().showMessage(
                f"Loaded shape: {self.data.shape}"
            )

        except Exception as exc:
            QMessageBox.critical(
                self, "Error loading FITS", str(exc)
            )

    def get_raw_frame(self):
        if self.data is None:
            return None

        a = self.channel_a
        b = self.channel_b.currentIndex()

        frame = self.data[
            a, self.frame_index, :, :, b
        ]

        if self.crop_checkbox.isChecked():
            frame = frame[
                self.crop_start:self.crop_end, :
            ]

        return np.asarray(frame)

    def update_image(self, *args, reset_levels=False):
        frame = self.get_raw_frame()

        if frame is None or frame.size == 0:
            return

        # Display transposed for PyQtGraph's default
        # column-major image convention.
        self.image_view.setImage(
            frame.T,
            autoLevels=(
                reset_levels or
                self.auto_levels.isChecked()
            ),
            autoRange=reset_levels,
            autoHistogramRange=reset_levels
        )

        self.statusBar().showMessage(
            f"Frame {self.frame_index} | "
            f"Shape {frame.shape} | "
            f"Min {np.min(frame):.2f} | "
            f"Max {np.max(frame):.2f}"
        )

    def set_frame(self, index):
        if self.data is None:
            return

        self.frame_index = int(index)

        self.slider.blockSignals(True)
        self.frame_spin.blockSignals(True)

        self.slider.setValue(index)
        self.frame_spin.setValue(index)

        self.slider.blockSignals(False)
        self.frame_spin.blockSignals(False)

        self.update_image()

    def next_frame(self):
        if self.data is None:
            return

        n = self.data.shape[1]
        self.set_frame((self.frame_index + 1) % n)

    def previous_frame(self):
        if self.data is None:
            return

        n = self.data.shape[1]
        self.set_frame((self.frame_index - 1) % n)

    def toggle_play(self):
        if self.data is None:
            return

        if self.timer.isActive():
            self.timer.stop()
        else:
            interval_ms = round(1000 / self.fps_spin.value())
            self.timer.start(interval_ms)

    def update_fps(self, *args):
        if self.timer.isActive():
            interval_ms = round(1000 / self.fps_spin.value())
            self.timer.setInterval(interval_ms)

    def save_frame(self):
        frame = self.get_raw_frame()

        if frame is None:
            return

        default_name = (
            f"{Path(self.filename).stem}"
            f"_frame_{self.frame_index:05d}.tiff"
        )

        filename, selected_filter = QFileDialog.getSaveFileName(
            self,
            "Save current frame",
            default_name,
            "TIFF (*.tiff);;BMP (*.bmp)"
        )

        if not filename:
            return

        try:
            if selected_filter.startswith("TIFF"):
                # Preserve original pixel values
                Image.fromarray(frame).save(filename)
            else:
                # Convert to 8-bit for BMP visualization
                f = frame.astype(np.float32)
                lo, hi = np.nanpercentile(f, [1, 99])

                if hi > lo:
                    f = (f - lo) / (hi - lo)
                else:
                    f = np.zeros_like(f)

                f = np.clip(f * 255, 0, 255)
                Image.fromarray(
                    f.astype(np.uint8)
                ).save(filename)

            self.statusBar().showMessage(
                f"Saved: {filename}"
            )

        except Exception as exc:
            QMessageBox.critical(
                self, "Save error", str(exc)
            )

    # def keyPressEvent(self, event):
    #     if event.key() == Qt.Key_Right:
    #         self.next_frame()
    #     elif event.key() == Qt.Key_Left:
    #         self.previous_frame()
    #     elif event.key() == Qt.Key_Space:
    #         self.toggle_play()
    #     else:
    #         super().keyPressEvent(event)

    def closeEvent(self, event):
        self.timer.stop()

        if self.hdul is not None:
            self.hdul.close()

        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)

    filename = (
        sys.argv[1] if len(sys.argv) > 1 else None
    )

    viewer = FITSViewer(filename)
    viewer.show()

    sys.exit(app.exec())
