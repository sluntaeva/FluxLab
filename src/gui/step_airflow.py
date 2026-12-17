"""Desktop workflow for STEP import and experimental 3D airflow."""

from pathlib import Path

import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from matplotlib.figure import Figure
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
)

from src.mesh.step_voxels import load_step_grid
from src.solver.airflow3d import Airflow3D


class StepAirflowDialog(QDialog):
    """Import a STEP solid, preview its voxel grid, and inspect an airflow slice."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("FluxLab | 3D STEP airflow")
        self.resize(1000, 720)
        self.grid = None
        self.solver = None
        self.path = None
        layout = QVBoxLayout(self)
        controls = QHBoxLayout()
        layout.addLayout(controls)
        self.open_button = QPushButton("Open STEP…")
        self.open_button.clicked.connect(self.open_step)
        controls.addWidget(self.open_button)
        self.solve_button = QPushButton("Calculate")
        self.solve_button.setEnabled(False)
        self.solve_button.clicked.connect(self.start)
        controls.addWidget(self.solve_button)
        self.stop_button = QPushButton("Stop")
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self.finish)
        controls.addWidget(self.stop_button)
        form = QFormLayout()
        layout.addLayout(form)
        self.resolution = QSpinBox()
        self.resolution.setRange(8, 24)
        self.resolution.setValue(12)
        self.resolution.valueChanged.connect(self.rebuild_grid)
        form.addRow("Cells along longest part dimension", self.resolution)
        self.speed = QDoubleSpinBox()
        self.speed.setDecimals(8)
        self.speed.setRange(.00000001, 100)
        form.addRow("Inlet speed in +X [m/s]", self.speed)
        self.steps = QSpinBox()
        self.steps.setRange(1, 2000)
        self.steps.setValue(300)
        form.addRow("Time steps", self.steps)
        self.slice_index = QSpinBox()
        self.slice_index.setEnabled(False)
        self.slice_index.valueChanged.connect(self.draw_slice)
        form.addRow("XY slice index", self.slice_index)
        self.status = QLabel("Open a STEP file with one closed solid. Flow enters along the CAD +X axis.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.progress = QProgressBar()
        layout.addWidget(self.progress)
        self.figure = Figure(layout="constrained")
        self.canvas = FigureCanvasQTAgg(self.figure)
        layout.addWidget(NavigationToolbar2QT(self.canvas, self))
        layout.addWidget(self.canvas, stretch=1)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.advance)
        self.finished.connect(self.timer.stop)

    def open_step(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open STEP solid", "", "STEP files (*.step *.stp)")
        if path:
            self.path = Path(path)
            self.rebuild_grid(reset_speed=True)

    def rebuild_grid(self, _value=None, *, reset_speed=False):
        if self.path is None:
            return
        self.grid = self.solver = None
        self.solve_button.setEnabled(False)
        self.slice_index.setEnabled(False)
        self.progress.setValue(0)
        self.figure.clear()
        try:
            self.grid = load_step_grid(self.path, self.resolution.value())
        except Exception as error:  # noqa: BLE001 -- Gmsh raises bare Exception for invalid CAD
            self.status.setText(f"Could not open STEP: {error}")
            self.canvas.draw_idle()
            return
        solid, axes, dx = self.grid
        if reset_speed:
            self.speed.setValue(np.clip(.6*Airflow3D.air_viscosity/dx, self.speed.minimum(),
                                        self.speed.maximum()))
        self.slice_index.setRange(0, solid.shape[2]-1)
        self.slice_index.setValue(solid.shape[2]//2)
        ax = self.figure.add_subplot(projection="3d")
        i, j, k = np.nonzero(solid)
        ax.scatter(axes[0][i], axes[1][j], axes[2][k], marker="s", s=7)
        ax.set(xlabel="X [m]", ylabel="Y [m]", zlabel="Z [m]", title="STEP solid on the Cartesian grid")
        self.canvas.draw_idle()
        self.status.setText(f"{self.path.name} | grid {solid.shape} | voxel size {dx:.4g} m")
        self.solve_button.setEnabled(True)

    def start(self):
        solid, _, spacing = self.grid
        try:
            self.solver = Airflow3D(solid, spacing, self.speed.value())
        except ValueError as error:
            self.status.setText(str(error))
            return
        self.slice_index.setEnabled(False)
        self.counter = 0
        self.max_balance_error = 0.
        self.progress.setRange(0, self.steps.value())
        self.progress.setValue(0)
        self.stop_button.setEnabled(True)
        for control in (self.solve_button, self.open_button, self.resolution, self.speed, self.steps):
            control.setEnabled(False)
        self.status.setText("Calculating 3D airflow…")
        self.timer.start(1)

    def advance(self):
        try:
            self.solver.step()
        except ValueError as error:
            self.finish()
            self.status.setText(str(error))
            return
        inlet, outlet, storage = self.solver.mass_balance
        self.max_balance_error = max(self.max_balance_error, abs(inlet-outlet-storage))
        self.counter += 1
        self.progress.setValue(self.counter)
        if self.counter == self.steps.value():
            self.finish()

    def finish(self):
        self.timer.stop()
        self.stop_button.setEnabled(False)
        for control in (self.solve_button, self.open_button, self.resolution, self.speed, self.steps):
            control.setEnabled(True)
        if self.counter:
            self.slice_index.setEnabled(True)
            self.draw_slice()

    def draw_slice(self):
        if self.solver is None:
            return
        solid, (x, y, z), dx = self.grid
        k = self.slice_index.value()
        velocity, pressure, mismatch = self.solver.fields()
        speed = np.linalg.norm(velocity, axis=0)
        self.figure.clear()
        axes = self.figure.subplots(1, 2)
        for ax, field, label in zip(axes, (speed, pressure), ("Speed [m/s]", "Gauge pressure [Pa]"), strict=True):
            plane = np.ma.array(field[:, :, k].T, mask=solid[:, :, k].T)
            image = ax.pcolormesh(x, y, plane, shading="nearest")
            ax.set(xlabel="X [m]", ylabel="Y [m]", aspect="equal", title=f"{label} at Z = {z[k]:.4g} m")
            self.figure.colorbar(image, ax=ax)
        axes[0].streamplot(x, y, np.ma.array(velocity[0, :, :, k].T, mask=solid[:, :, k].T),
                           np.ma.array(velocity[1, :, :, k].T, mask=solid[:, :, k].T),
                           color="white", density=.7)
        self.canvas.draw_idle()
        self.status.setText(f"Step {self.counter}/{self.steps.value()} | t = {self.counter*self.solver.dt:.3g} s | "
                            f"voxel {dx:.3g} m | endpoint estimate mismatch {mismatch:.1%}\n"
                            f"Boundary in/out: {self.solver.mass_balance[0]:.3e} / "
                            f"{self.solver.mass_balance[1]:.3e} kg/s | storage: "
                            f"{self.solver.mass_balance[2]:+.3e} kg/s | "
                            f"max balance residual: {self.max_balance_error:.2e} kg/s")
