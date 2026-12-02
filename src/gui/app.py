"""First FluxLab desktop interface; all numerical work stays in the core."""

import sys
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from matplotlib.figure import Figure
from PySide6.QtCore import QTimer
from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from src.gui.calculations import FORMS, NOTES, CalculationCancelled, calculate


class FluxLabWindow(QMainWindow):
    """Parameter form, background calculation, embedded plots and PNG export."""

    def __init__(self) -> None:
        super().__init__()
        # Load a known Windows font explicitly for offscreen and native Qt.
        import os
        from pathlib import Path

        font_path = Path(os.environ.get("WINDIR", "C:/Windows"))/"Fonts"/"segoeui.ttf"
        if font_path.is_file():
            QFontDatabase.addApplicationFont(str(font_path))
        self.setFont(QFont("Segoe UI", 10))
        self.setWindowTitle("FluxLab — Engineering calculations")
        self.resize(1150, 750)
        self.executor = ThreadPoolExecutor(max_workers=1)
        self.future = None
        self.cancel_event = Event()
        self.result = None
        self.inputs = {}
        root = QWidget()
        layout = QHBoxLayout(root)
        sidebar = QWidget()
        sidebar.setMinimumWidth(300)
        sidebar.setMaximumWidth(400)
        controls = QVBoxLayout(sidebar)
        title = QLabel("FluxLab")
        title.setStyleSheet("font-size: 28px; font-weight: bold; color: #176980")
        controls.addWidget(title)
        controls.addWidget(QLabel("Calculation"))
        self.selector = QComboBox()
        for label, key in (("1D heat conduction", "heat"),
                           ("2D diffusion", "diffusion"), ("Channel flow", "channel")):
            self.selector.addItem(label, key)
        controls.addWidget(self.selector)
        self.note = QLabel()
        self.note.setWordWrap(True)
        controls.addWidget(self.note)
        self.form_widget = QWidget()
        self.form = QFormLayout(self.form_widget)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.form_widget)
        controls.addWidget(scroll)
        self.run_button = QPushButton("Calculate")
        self.run_button.setMinimumHeight(38)
        self.run_button.clicked.connect(self.start_calculation)
        controls.addWidget(self.run_button)
        self.stop_button = QPushButton("Stop")
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self.cancel_calculation)
        controls.addWidget(self.stop_button)
        self.export_button = QPushButton("Save plot as PNG")
        self.export_button.setEnabled(False)
        self.export_button.clicked.connect(self.export_plot)
        controls.addWidget(self.export_button)
        self.status = QLabel("Set parameters and click Calculate.")
        self.status.setWordWrap(True)
        controls.addWidget(self.status)
        layout.addWidget(sidebar)
        plot_panel = QVBoxLayout()
        self.figure = Figure(figsize=(7, 5), layout="constrained")
        self.canvas = FigureCanvasQTAgg(self.figure)
        plot_panel.addWidget(NavigationToolbar2QT(self.canvas, self))
        plot_panel.addWidget(self.canvas)
        layout.addLayout(plot_panel, stretch=1)
        self.setCentralWidget(root)
        self.selector.currentIndexChanged.connect(self.rebuild_form)
        self.timer = QTimer(self)
        self.timer.setInterval(50)
        self.timer.timeout.connect(self.poll_calculation)
        self.rebuild_form()
        ax = self.figure.add_subplot()
        ax.text(.5, .5, "FluxLab\nSelect a calculation and run", ha="center", va="center",
                transform=ax.transAxes, fontsize=18, color="#176980")
        ax.set_axis_off()

    def rebuild_form(self) -> None:
        """Replace visible parameters when changing calculation type."""
        while self.form.rowCount():
            self.form.removeRow(0)
        self.inputs = {}
        kind = self.selector.currentData()
        self.note.setText(NOTES[kind])
        for spec in FORMS[kind]:
            editor = QSpinBox() if spec.integer else QDoubleSpinBox()
            if not spec.integer:
                editor.setDecimals(6)
            editor.setRange(spec.minimum, spec.maximum)
            editor.setValue(spec.default)
            editor.setKeyboardTracking(False)
            self.form.addRow(spec.label, editor)
            self.inputs[spec.key] = editor
        self.result = None
        self.export_button.setEnabled(False)
        self.status.setText("Set parameters and click Calculate.")

    def start_calculation(self) -> None:
        """Snapshot inputs and run the core in a single background worker."""
        if self.future is not None:
            return
        self.cancel_event = Event()
        kind = self.selector.currentData()
        parameters = {key: editor.value() for key, editor in self.inputs.items()}
        self.run_button.setEnabled(False)
        self.selector.setEnabled(False)
        self.form_widget.setEnabled(False)
        self.export_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.status.setText("Calculating…")
        self.future = self.executor.submit(calculate, kind, parameters, self.cancel_event)
        self.timer.start()

    def cancel_calculation(self) -> None:
        """Request cancellation without blocking the GUI thread."""
        self.cancel_event.set()
        self.stop_button.setEnabled(False)
        self.status.setText("Stopping…")

    def poll_calculation(self) -> None:
        """Transfer completed worker data to plots on the GUI thread."""
        if self.future is None or not self.future.done():
            return
        self.timer.stop()
        future, self.future = self.future, None
        try:
            result = future.result()
            if self.cancel_event.is_set():
                raise CalculationCancelled
            self.draw_result(result)
            self.result = result
            self.status.setText(result["summary"])
            self.export_button.setEnabled(True)
        except CalculationCancelled:
            self.status.setText("Calculation stopped. Change parameters and run again.")
        except Exception as error:  # noqa: BLE001 -- show worker failures without crashing the window
            self.status.setText(f"Calculation error: {error}")
        finally:
            self.run_button.setEnabled(True)
            self.selector.setEnabled(True)
            self.form_widget.setEnabled(True)
            self.stop_button.setEnabled(False)

    def draw_result(self, result: dict) -> None:
        """Render scalar profiles or a two-dimensional field."""
        self.figure.clear()
        kind = result["kind"]
        if kind == "heat":
            ax = self.figure.add_subplot()
            ax.plot(result["x"], result["exact"], label="Analytical")
            ax.plot(result["x"], result["field"], "o", label="Finite volume")
            ax.set(xlabel="x [m]", ylabel="Temperature [deg C]", title="Steady heat conduction")
            ax.grid(alpha=.3)
            ax.legend()
        else:
            mesh, field = result["mesh"], result["field"]
            ax = self.figure.add_subplot(121 if kind == "channel" else 111)
            image = ax.pcolormesh(mesh.x_faces, mesh.y_faces, field)
            self.figure.colorbar(image, ax=ax, label="u [m/s]" if kind == "channel" else "Scalar phi")
            ax.set(xlabel="x [m]", ylabel="y [m]", title="Channel velocity" if kind == "channel" else "Steady diffusion")
            if kind == "channel":
                ax.axhline(0, color="black", linewidth=3)
                ax.axhline(mesh.length_y, color="black", linewidth=3)
                profile = self.figure.add_subplot(122)
                profile.plot(result["exact"], mesh.y_centers, label="Steady reference")
                profile.plot(np.mean(field, axis=1), mesh.y_centers, "o", label="Computed")
                profile.set(xlabel="u [m/s]", ylabel="y [m]", title="Velocity profile")
                profile.legend()
        self.canvas.draw()

    def export_plot(self) -> None:
        """Save the current plotted result to a user-selected PNG file."""
        if self.result is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save plot", "fluxlab.png", "PNG (*.png)")
        if path:
            if not path.lower().endswith(".png"):
                path += ".png"
            try:
                self.figure.savefig(path, dpi=160)
                self.status.setText(f"Plot saved: {path}")
            except OSError as error:
                self.status.setText(f"Could not save: {error}")

    def closeEvent(self, event) -> None:
        """Cancel outstanding work and release the executor on window close."""
        self.timer.stop()
        self.cancel_event.set()
        self.executor.shutdown(wait=False, cancel_futures=True)
        event.accept()


def main() -> None:
    """Start the desktop application."""
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = FluxLabWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
