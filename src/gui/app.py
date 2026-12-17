"""First FluxLab desktop interface; all numerical work stays in the core."""

import sys
import time
from concurrent.futures import ThreadPoolExecutor
from queue import Empty, Queue
from threading import Event

import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from matplotlib.figure import Figure
from PySide6.QtCore import Qt, QTimer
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
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSlider,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from src.gui.calculations import (
    FORMS,
    NOTES,
    CalculationCancelled,
    calculate,
    obstacle_geometry,
)
from src.gui.export import export_csv
from src.gui.projects import load_project, save_project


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
        self.updates = Queue()
        self.history = []
        self.last_history_draw = 0.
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
        self.step_airflow_button = QPushButton("3D STEP airflow…")
        self.step_airflow_button.clicked.connect(self.open_step_airflow)
        controls.addWidget(self.step_airflow_button)
        project_row = QHBoxLayout()
        self.open_project_button = QPushButton("Open project")
        self.save_project_button = QPushButton("Save project")
        self.open_project_button.clicked.connect(self.open_project)
        self.save_project_button.clicked.connect(self.save_current_project)
        project_row.addWidget(self.open_project_button)
        project_row.addWidget(self.save_project_button)
        controls.addLayout(project_row)
        controls.addWidget(QLabel("Calculation"))
        self.selector = QComboBox()
        for label, key in (("1D heat conduction", "heat"),
                           ("2D diffusion", "diffusion"), ("Channel flow", "channel"),
                           ("2D Navier-Stokes vortex", "vortex"),
                           ("Lid-driven cavity", "cavity"), ("Pipe flow", "pipe"),
                           ("Pipe pressure losses", "pipe_losses"), ("Pump sizing", "pump"),
                           ("Pump operating point", "pump_point"), ("Pipes in series", "pipe_series"),
                           ("Flow around a cylinder", "obstacle")):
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
        self.mesh_button = QPushButton("Preview mesh")
        self.mesh_button.clicked.connect(self.preview_mesh)
        controls.addWidget(self.mesh_button)
        controls.addWidget(self.run_button)
        self.stop_button = QPushButton("Stop")
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self.cancel_calculation)
        controls.addWidget(self.stop_button)
        self.export_button = QPushButton("Save plot as PNG")
        self.export_button.setEnabled(False)
        self.export_button.clicked.connect(self.export_plot)
        controls.addWidget(self.export_button)
        self.csv_button = QPushButton("Export results CSV")
        self.csv_button.setEnabled(False)
        self.csv_button.clicked.connect(self.export_results)
        controls.addWidget(self.csv_button)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        controls.addWidget(self.progress_bar)
        self.step_label = QLabel("Not running")
        self.step_label.setWordWrap(True)
        controls.addWidget(self.step_label)
        self.status = QLabel("Set parameters and click Calculate.")
        self.status.setWordWrap(True)
        controls.addWidget(self.status)
        layout.addWidget(sidebar)
        plot_panel = QVBoxLayout()
        self.figure = Figure(figsize=(7, 5), layout="constrained")
        self.canvas = FigureCanvasQTAgg(self.figure)
        plot_panel.addWidget(NavigationToolbar2QT(self.canvas, self))
        self.tabs = QTabWidget()
        self.tabs.addTab(self.canvas, "Result")
        self.history_figure = Figure(figsize=(7, 5), layout="constrained")
        self.history_canvas = FigureCanvasQTAgg(self.history_figure)
        self.tabs.addTab(self.history_canvas, "Convergence / diagnostics")
        animation_panel = QWidget()
        animation_layout = QVBoxLayout(animation_panel)
        self.animation_figure = Figure(layout="constrained")
        self.animation_canvas = FigureCanvasQTAgg(self.animation_figure)
        animation_layout.addWidget(self.animation_canvas)
        playback = QHBoxLayout()
        self.play_button = QPushButton("Play")
        self.play_button.clicked.connect(self.toggle_playback)
        playback.addWidget(self.play_button)
        self.frame_slider = QSlider(Qt.Orientation.Horizontal)
        self.frame_slider.valueChanged.connect(self.show_frame)
        playback.addWidget(self.frame_slider, stretch=1)
        self.frame_time = QLabel()
        playback.addWidget(self.frame_time)
        animation_layout.addLayout(playback)
        self.animation_tab = self.tabs.addTab(animation_panel, "Animation")
        self.animation_timer = QTimer(self)
        self.animation_timer.setInterval(100)
        self.animation_timer.timeout.connect(self.advance_frame)
        self.animation_frames = []
        self.tabs.setTabEnabled(self.animation_tab, False)
        self.tabs.currentChanged.connect(self.pause_playback)
        plot_panel.addWidget(self.tabs)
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

    def open_step_airflow(self) -> None:
        """Launch the independent STEP workflow."""
        from src.gui.step_airflow import StepAirflowDialog

        StepAirflowDialog(self).exec()

    def rebuild_form(self) -> None:
        """Replace visible parameters when changing calculation type."""
        while self.form.rowCount():
            self.form.removeRow(0)
        self.inputs = {}
        kind = self.selector.currentData()
        self.note.setText(NOTES[kind])
        self.mesh_button.setVisible(kind == "obstacle")
        if kind in ("pipe", "pipe_losses", "pump", "pump_point", "pipe_series"):
            self.fluid_preset = QComboBox()
            self.fluid_preset.addItem("Custom / load preset")
            self.fluid_preset.addItem("Water at 20 °C", (998.2, 1.002))
            self.fluid_preset.addItem("Dry air at 20 °C, 1 atm", (1.204, .0181))
            self.fluid_preset.setToolTip("Air calculations assume constant density.")
            self.fluid_preset.activated.connect(self.apply_fluid_preset)
            self.form.addRow("Fluid", self.fluid_preset)
        else:
            self.fluid_preset = None
        specs = {spec.key: spec for spec in FORMS[kind]}
        ordered = []
        for spec in FORMS[kind]:
            if spec.key.endswith("_bc"):
                continue
            if f"{spec.key}_bc" in specs:
                ordered.append(specs[f"{spec.key}_bc"])
            ordered.append(spec)
        for spec in ordered:
            if spec.choices:
                editor = QComboBox()
                for index, label in enumerate(spec.choices):
                    editor.addItem(label, index)
                editor.setCurrentIndex(int(spec.default))
            else:
                editor = QSpinBox() if spec.integer else QDoubleSpinBox()
                if not spec.integer:
                    editor.setDecimals(6)
                editor.setRange(spec.minimum, spec.maximum)
                editor.setValue(spec.default)
                editor.setKeyboardTracking(False)
            self.form.addRow(spec.label, editor)
            self.inputs[spec.key] = editor
            if spec.choices:
                editor.currentIndexChanged.connect(self.update_boundary_labels)
            elif spec.key in ("left", "right", "bottom", "top"):
                editor.valueChanged.connect(self.invalidate_result)
        self.update_boundary_labels()
        for key, editor in self.inputs.items():
            if isinstance(editor, QComboBox):
                editor.currentIndexChanged.connect(self.invalidate_result)
            elif key not in ("left", "right", "bottom", "top"):
                editor.valueChanged.connect(self.invalidate_result)
        self.reset_animation()
        self.result = None
        self.export_button.setEnabled(False)
        self.csv_button.setEnabled(False)
        self.history = []
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.step_label.setText("Not running")
        self.draw_history()
        self.status.setText("Set parameters and click Calculate.")

    def apply_fluid_preset(self, index: int) -> None:
        """Copy reference properties into the editable and saved fields."""
        properties = self.fluid_preset.itemData(index)
        if properties is not None:
            density, viscosity = properties
            self.inputs["density"].setValue(density)
            self.inputs["viscosity"].setValue(viscosity)
            self.fluid_preset.setCurrentIndex(0)

    def parameter_values(self) -> dict:
        """Snapshot typed values, including stable numeric boundary choices."""
        return {key: editor.currentData() if isinstance(editor, QComboBox) else editor.value()
                for key, editor in self.inputs.items()}

    def invalidate_result(self) -> None:
        """Avoid exporting a result that belongs to previous form settings."""
        self.reset_animation()
        self.result = None
        self.export_button.setEnabled(False)
        self.csv_button.setEnabled(False)
        self.status.setText("Parameters changed. Click Calculate to update results.")

    def update_boundary_labels(self) -> None:
        """Make the selected side quantity and its units explicit."""
        for side in ("left", "right", "bottom", "top"):
            selector = self.inputs.get(f"{side}_bc")
            if selector is None or side not in self.inputs:
                continue
            mode = selector.currentData()
            label = ("Temperature [°C]", "Flux [W/m²]", "Insulated (zero flux)")[mode]
            self.form.labelForField(self.inputs[side]).setText(f"{side.title()}: {label}")
            self.inputs[side].setEnabled(mode != 2)

    def draw_history(self) -> None:
        """Display actual diagnostics without inventing iterations for direct solves."""
        self.history_figure.clear()
        ax = self.history_figure.add_subplot()
        if self.history and "mass_error" in self.history[-1]:
            ax.remove()
            rates, residual = self.history_figure.subplots(2, 1, sharex=True)
            times = [sample["time"] for sample in self.history]
            difference = [sample["mass_in"]-sample["mass_out"] for sample in self.history]
            rates.plot(times, difference, label="Inlet minus outlet")
            rates.plot(times, [sample["mass_storage"] for sample in self.history],
                       "--", label="Mass storage rate")
            rates.set(ylabel="kg/(m s)", title="Mass balance per unit depth")
            rates.legend()
            residual.plot(times, [sample["mass_error"] for sample in self.history])
            residual.set(xlabel="Time [s]", ylabel="kg/(m s)", title="Discrete balance residual")
            for panel in (rates, residual):
                panel.grid(alpha=.3)
        elif self.history:
            samples = [sample for sample in self.history if "residual" in sample]
            if samples:
                ax.semilogy([s["step"] for s in samples],
                            [max(s["residual"], 1e-30) for s in samples], "o-", markersize=3)
                ax.set(xlabel="Step (direct solve: one final sample)",
                       ylabel=samples[-1]["label"], title="Calculation diagnostics")
                ax.grid(alpha=.3)
                if "divergence" in samples[-1]:
                    mass_axis = ax.twinx()
                    mass_axis.semilogy([s["step"] for s in samples],
                        [max(s.get("divergence", 0), 1e-30) for s in samples],
                        color="tab:red", alpha=.7)
                    mass_axis.set_ylabel("Max |div u| [1/s]", color="tab:red")
        self.history_canvas.draw_idle()

    def receive_update(self, sample: dict) -> None:
        """Apply one worker update to progress and diagnostic controls."""
        step, total = sample["step"], sample["total"]
        if total:
            self.progress_bar.setRange(0, total)
            self.progress_bar.setValue(step)
            self.step_label.setText(f"Step {step}/{total}; time = {sample['time']:.6g} s")
        else:
            self.progress_bar.setRange(0, 0)
            self.step_label.setText(sample["label"])
        if "residual" in sample or "mass_error" in sample:
            self.history.append(sample)

    def start_calculation(self) -> None:
        """Snapshot inputs and run the core in a single background worker."""
        if self.future is not None:
            return
        self.cancel_event = Event()
        kind = self.selector.currentData()
        parameters = self.parameter_values()
        self.open_project_button.setEnabled(False)
        self.save_project_button.setEnabled(False)
        self.run_button.setEnabled(False)
        self.selector.setEnabled(False)
        self.form_widget.setEnabled(False)
        self.export_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.csv_button.setEnabled(False)
        self.reset_animation()
        self.result = None
        self.updates = Queue()
        self.history = []
        self.progress_bar.setRange(0, 0)
        self.draw_history()
        self.status.setText("Calculating…")
        self.future = self.executor.submit(calculate, kind, parameters, self.cancel_event, self.updates.put)
        self.timer.start()

    def cancel_calculation(self) -> None:
        """Request cancellation without blocking the GUI thread."""
        self.cancel_event.set()
        self.stop_button.setEnabled(False)
        self.status.setText("Stopping…")

    def poll_calculation(self) -> None:
        """Transfer completed worker data to plots on the GUI thread."""
        received = False
        while True:
            try:
                self.receive_update(self.updates.get_nowait())
                received = True
            except Empty:
                break
        if received and time.monotonic()-self.last_history_draw >= .5:
            self.draw_history()
            self.last_history_draw = time.monotonic()
        if self.future is None or not self.future.done():
            return
        self.timer.stop()
        future, self.future = self.future, None
        try:
            result = future.result()
            if self.cancel_event.is_set():
                raise CalculationCancelled
            self.history = list(result.get("history", []))
            if self.history:
                self.receive_update(self.history[-1])
                self.history = result["history"]
            self.draw_history()
            self.draw_result(result)
            self.result = result
            if "frames" in result:
                self.prepare_animation(result)
            self.status.setText(result["summary"])
            self.export_button.setEnabled(True)
            self.csv_button.setEnabled(True)
        except CalculationCancelled:
            self.status.setText("Calculation stopped. Change parameters and run again.")
        except Exception as error:  # noqa: BLE001 -- show worker failures without crashing the window
            self.status.setText(f"Calculation error: {error}")
        finally:
            self.open_project_button.setEnabled(True)
            self.save_project_button.setEnabled(True)
            self.run_button.setEnabled(True)
            self.selector.setEnabled(True)
            self.form_widget.setEnabled(True)
            self.stop_button.setEnabled(False)
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(100 if self.result is not None else 0)
            self.update_boundary_labels()

    def reset_animation(self) -> None:
        """Discard frames that no longer match the current calculation."""
        self.pause_playback()
        self.animation_frames = []
        self.animation_figure.clear()
        self.tabs.setTabEnabled(self.animation_tab, False)

    def prepare_animation(self, result: dict) -> None:
        """Use one color scale for all sampled flow velocities."""
        self.reset_animation()
        solid = result.get("solid")
        self.animation_frames = (result["frames"] if solid is None else
                                 [(t, np.ma.array(field, mask=solid)) for t, field in result["frames"]])
        mesh = result["mesh"]
        upper = max(float(field.max()) for _, field in self.animation_frames)
        ax = self.animation_figure.add_subplot()
        self.animation_image = ax.pcolormesh(
            mesh.x_faces, mesh.y_faces, self.animation_frames[0][1],
            vmin=0, vmax=upper or 1,
        )
        self.animation_figure.colorbar(self.animation_image, ax=ax, label="Speed [m/s]")
        title = {"cavity": "Cavity speed", "channel": "Channel speed",
                 "vortex": "Taylor-Green vortex speed", "obstacle": "Cylinder flow speed"}[result["kind"]]
        ax.set(xlabel="x [m]", ylabel="y [m]", aspect="equal", title=title)
        self.frame_slider.setRange(0, len(self.animation_frames)-1)
        self.frame_slider.setValue(0)
        self.show_frame(0)
        self.tabs.setTabEnabled(self.animation_tab, True)

    def show_frame(self, index: int) -> None:
        """Update the existing color mesh and show its physical time."""
        if self.animation_frames:
            time_s, field = self.animation_frames[index]
            self.animation_image.set_array(field)
            self.frame_time.setText(f"t = {time_s:.4g} s")
            self.animation_canvas.draw_idle()

    def pause_playback(self) -> None:
        self.animation_timer.stop()
        self.play_button.setText("Play")

    def toggle_playback(self) -> None:
        if self.animation_timer.isActive():
            self.pause_playback()
        elif self.animation_frames:
            if self.frame_slider.value() == self.frame_slider.maximum():
                self.frame_slider.setValue(0)
            self.play_button.setText("Pause")
            self.animation_timer.start()

    def advance_frame(self) -> None:
        self.frame_slider.setValue(self.frame_slider.value()+1)
        if self.frame_slider.value() == self.frame_slider.maximum():
            self.pause_playback()

    def preview_mesh(self) -> None:
        """Show square cells and the solid mask before solving."""
        if self.future is not None:
            return
        try:
            mesh, solid = obstacle_geometry(self.parameter_values())
        except ValueError as error:
            self.status.setText(f"Mesh error: {error}")
            return
        self.invalidate_result()
        self.figure.clear()
        ax = self.figure.add_subplot()
        ax.pcolormesh(mesh.x_faces, mesh.y_faces, solid, cmap="Greys", vmin=0,
                      vmax=1, edgecolors="#aab7bf", linewidth=.2)
        ax.set(xlabel="x [m]", ylabel="y [m]", aspect="equal", title="Channel mesh")
        self.tabs.setCurrentIndex(0)
        self.canvas.draw()
        self.status.setText(f"Mesh: {mesh.nx} × {mesh.ny}; actual length: {mesh.length_x:g} m")

    def draw_result(self, result: dict) -> None:
        """Render scalar profiles or a two-dimensional field."""
        self.figure.clear()
        kind = result["kind"]
        if kind == "obstacle":
            mesh, solid = result["mesh"], result["solid"]
            ax, pressure_ax = self.figure.subplots(2, 1)
            for panel, key, label in ((ax, "field", "Speed [m/s]"),
                                      (pressure_ax, "pressure", "Gauge pressure [Pa]")):
                image = panel.pcolormesh(mesh.x_faces, mesh.y_faces,
                                         np.ma.array(result[key], mask=solid))
                self.figure.colorbar(image, ax=panel, label=label)
                panel.set(xlabel="x [m]", ylabel="y [m]", aspect="equal", title=label)
            ax.streamplot(mesh.x_centers, mesh.y_centers,
                          np.ma.array(result["u"], mask=solid), np.ma.array(result["v"], mask=solid),
                          color="white", density=.8)
        elif kind == "pipe_series":
            ax = self.figure.add_subplot()
            labels = ["Section 1", "Section 2"]
            field = result["field"]
            ax.bar(labels, field[:, 1], label="Straight pipe")
            ax.bar(labels, field[:, 2], bottom=field[:, 1], label="Fittings")
            ax.set(ylabel="Pressure loss [Pa]", title="Losses by pipe section")
            ax.legend()
        elif kind == "pump_point":
            ax = self.figure.add_subplot()
            ax.plot(*result["pump_curve"], "o-", label="Pump curve")
            ax.plot(*result["system_curve"], label="Pipe demand")
            flow, head, _ = result["field"]
            ax.plot(flow, head, "o", label="Operating point", zorder=5)
            ax.set(xlabel="Flow [L/min]", ylabel="Head [m]", title="Pump operating point")
            ax.grid(alpha=.3)
            ax.legend()
        elif kind == "pump":
            ax = self.figure.add_subplot(211)
            bars = ax.bar(["Pipe", "Fittings", "Static", "Net"], result["field"]/1000)
            ax.bar_label(bars, fmt="%.4g", padding=3)
            ax.margins(y=.2)
            ax.axhline(0, color="black", linewidth=.8)
            ax.set(ylabel="Pressure [kPa]", title="Pump pressure budget")
            profile = self.figure.add_subplot(212)
            length = result["length"]
            straight, fittings = result["field"][:2]/1000
            profile.plot([0, length], [0, straight], label="Straight pipe")
            if fittings > 0:
                profile.plot([length, length], [straight, straight + fittings],
                             "o--", label="Fittings (lumped at outlet)", markersize=4)
            profile.set(xlabel="Distance along pipe [m]", ylabel="Loss [kPa]",
                        title="Cumulative friction and fitting losses")
            profile.grid(alpha=.3)
            profile.legend()
        elif kind == "pipe_losses":
            ax = self.figure.add_subplot()
            bars = ax.bar(["Straight pipe", "Fittings", "Total"], result["field"])
            ax.bar_label(bars, fmt="%.4g", padding=3)
            ax.margins(y=.15)
            ax.set(ylabel="Pressure loss [Pa]", title="Pipe pressure losses")
        elif kind == "pipe":
            ax = self.figure.add_subplot()
            ax.plot(result["x"]*1000, result["field"])
            ax.set(xlabel="Radius from center [mm]", ylabel="Axial speed [m/s]",
                   title="Laminar pipe velocity profile", ylim=(0, None))
            ax.grid(alpha=.3)
        elif kind == "heat":
            ax = self.figure.add_subplot()
            ax.plot(result["x"], result["exact"], label="Analytical")
            ax.plot(result["x"], result["field"], "o", label="Finite volume")
            ax.set(xlabel="x [m]", ylabel="Temperature [deg C]", title="Steady heat conduction")
            ax.grid(alpha=.3)
            ax.legend()
        elif kind in ("vortex", "cavity"):
            mesh = result["mesh"]
            ax = self.figure.add_subplot(121)
            image = ax.pcolormesh(mesh.x_faces, mesh.y_faces, result["field"])
            self.figure.colorbar(image, ax=ax, label="Speed [m/s]")
            ax.streamplot(mesh.x_centers, mesh.y_centers, result["u"], result["v"],
                          color="white", density=.7)
            ax.set(title=f"{'Taylor-Green' if kind == 'vortex' else 'Lid-driven cavity'}, t={result['time']:g} s", xlabel="x [m]",
                   ylabel="y [m]", aspect="equal")
            pressure_ax = self.figure.add_subplot(122)
            image = pressure_ax.pcolormesh(mesh.x_faces, mesh.y_faces, result["pressure"],
                                          cmap="coolwarm")
            self.figure.colorbar(image, ax=pressure_ax, label="Pressure [Pa]")
            pressure_ax.set(title="Step-average pressure", xlabel="x [m]", ylabel="y [m]",
                            aspect="equal")
        else:
            mesh, field = result["mesh"], result["field"]
            ax = self.figure.add_subplot(121 if kind == "channel" else 111)
            image = ax.pcolormesh(mesh.x_faces, mesh.y_faces, field)
            self.figure.colorbar(image, ax=ax, label="u [m/s]" if kind == "channel" else "Temperature [°C]")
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

    def save_current_project(self) -> None:
        """Save current form parameters, independently of computed results."""
        if self.future is not None:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Save project", "fluxlab_project.json", "FluxLab project (*.json)",
        )
        if not path:
            return
        if not path.lower().endswith(".json"):
            path += ".json"
        try:
            save_project(path, self.selector.currentData(),
                         self.parameter_values())
            self.status.setText(f"Project saved: {path}")
        except (OSError, ValueError) as error:
            self.status.setText(f"Could not save project: {error}")

    def open_project(self) -> None:
        """Validate a complete project before replacing the current form."""
        if self.future is not None:
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Open project", "", "FluxLab project (*.json)",
        )
        if not path:
            return
        try:
            kind, parameters = load_project(path)
        except (OSError, ValueError) as error:
            self.status.setText(f"Could not open project: {error}")
            return
        self.selector.blockSignals(True)
        self.selector.setCurrentIndex(self.selector.findData(kind))
        self.selector.blockSignals(False)
        self.rebuild_form()
        for key, value in parameters.items():
            editor = self.inputs[key]
            if isinstance(editor, QComboBox):
                editor.setCurrentIndex(int(value))
            else:
                editor.setValue(value)
        self.update_boundary_labels()
        self.figure.clear()
        ax = self.figure.add_subplot()
        ax.text(.5, .5, "Project loaded. Click Calculate.", ha="center", va="center",
                transform=ax.transAxes)
        ax.set_axis_off()
        self.canvas.draw()
        self.status.setText(f"Project loaded: {path}. Click Calculate to run.")

    def export_results(self) -> None:
        """Write coordinates and applicable numerical fields to CSV."""
        if self.result is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export results", "fluxlab_results.csv", "CSV (*.csv)")
        if not path:
            return
        if not path.lower().endswith(".csv"):
            path += ".csv"
        try:
            export_csv(path, self.result)
            self.status.setText(f"Results exported: {path}")
        except (OSError, ValueError) as error:
            self.status.setText(f"Could not export results: {error}")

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
        self.pause_playback()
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
