"""Exercise GUI adapter validation and actual Qt calculation workflows."""

import time
from threading import Event

import numpy as np
import pytest

from src.gui.calculations import FORMS, CalculationCancelled, calculate


def parameters(kind):
    return {spec.key: spec.default for spec in FORMS[kind]}


def test_adapter_cancel_and_limits():
    event = Event()
    event.set()
    with pytest.raises(CalculationCancelled):
        calculate("heat", parameters("heat"), event)
    values = parameters("channel")
    values.update(time=1000, nu=10, height=.01, rows=64)
    with pytest.raises(ValueError, match="20000"):
        calculate("channel", values, Event())
    values = parameters("heat")
    values["cells"] = 2.5
    with pytest.raises(ValueError):
        calculate("heat", values, Event())


@pytest.fixture
def window(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    from src.gui.app import FluxLabWindow

    app = QApplication.instance() or QApplication([])
    widget = FluxLabWindow()
    widget.show()
    app.processEvents()
    yield widget, app
    widget.close()
    app.processEvents()


def wait_for_result(widget, app):
    deadline = time.monotonic()+15
    while widget.future is not None and time.monotonic() < deadline:
        app.processEvents()
        time.sleep(.01)
    app.processEvents()
    assert widget.future is None


@pytest.mark.parametrize("kind", ["heat", "diffusion", "channel", "vortex", "cavity", "pipe", "pump", "pump_point", "pipe_series", "obstacle"])
def test_window_calculation_and_export(window, tmp_path, monkeypatch, kind):
    from PySide6.QtWidgets import QFileDialog

    widget, app = window
    widget.selector.setCurrentIndex(widget.selector.findData(kind))
    if kind in ("channel", "cavity", "obstacle"):
        widget.inputs["time"].setValue(.02)
    widget.run_button.click()
    assert not widget.run_button.isEnabled()
    wait_for_result(widget, app)
    assert widget.result is not None, widget.status.text()
    assert widget.run_button.isEnabled()
    assert widget.export_button.isEnabled()
    assert np.all(np.isfinite(widget.result["field"]))
    if kind == "obstacle":
        assert len(widget.history_figure.axes) == 2
        assert widget.history[-1]["step"] == widget.result["steps"]

    if kind == "heat":
        np.testing.assert_allclose(widget.result["field"], widget.result["exact"], atol=1e-10)
    target = tmp_path/f"{kind}.png"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(target), "PNG"))
    widget.export_button.click()
    assert target.read_bytes().startswith(b"\x89PNG")


def test_worker_error_recovery(window):
    widget, app = window
    widget.selector.setCurrentIndex(widget.selector.findData("channel"))
    widget.inputs["height"].setValue(.01)
    widget.inputs["nu"].setValue(10)
    widget.inputs["time"].setValue(1000)
    widget.run_button.click()
    wait_for_result(widget, app)
    assert "20000" in widget.status.text()
    assert widget.run_button.isEnabled()
    assert not widget.export_button.isEnabled()


def test_stop_and_restart(window):
    widget, app = window
    widget.selector.setCurrentIndex(widget.selector.findData("channel"))
    widget.inputs["time"].setValue(30)
    widget.run_button.click()
    widget.stop_button.click()
    wait_for_result(widget, app)
    assert "stopped" in widget.status.text()
    assert widget.result is None
    widget.selector.setCurrentIndex(widget.selector.findData("heat"))
    widget.run_button.click()
    wait_for_result(widget, app)
    assert widget.result is not None


@pytest.mark.parametrize("side,amplitude", [(1., 1.), (2., .5)])
def test_vortex_adapter_accuracy(side, amplitude):
    values = parameters("vortex")
    values.update(length=side, speed=amplitude, time=.03)
    result = calculate("vortex", values, Event())
    assert result["velocity_error"] < .002
    assert result["pressure_error"] < .02
    assert result["divergence"] < 1e-10
    assert abs(result["pressure"].mean()) < 1e-12
    assert result["field"].shape == (32, 32)


def test_vortex_adapter_limit():
    values = parameters("vortex")
    values.update(length=.01, cells=96, nu=10, time=100)
    with pytest.raises(ValueError, match="20000"):
        calculate("vortex", values, Event())


@pytest.mark.parametrize("kind", list(FORMS))
def test_project_save_load_and_recalculate(window, tmp_path, monkeypatch, kind):
    from PySide6.QtWidgets import QFileDialog

    widget, app = window
    widget.selector.setCurrentIndex(widget.selector.findData(kind))
    length_key = "length_1" if kind == "pipe_series" else "length"
    widget.inputs[length_key].setValue(1.5)
    if "time" in widget.inputs:
        widget.inputs["time"].setValue(.02)
    expected = widget.parameter_values()
    target = tmp_path/"saved.json"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(target), ""))
    widget.save_project_button.click()
    widget.inputs[length_key].setValue(2)
    widget.selector.setCurrentIndex(widget.selector.findData("vortex" if kind == "heat" else "heat"))
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **k: (str(target), ""))
    widget.open_project_button.click()
    assert widget.selector.currentData() == kind
    assert widget.parameter_values() == expected
    assert widget.result is None
    assert not widget.export_button.isEnabled()
    widget.run_button.click()
    assert not widget.open_project_button.isEnabled()
    wait_for_result(widget, app)
    assert widget.result is not None, widget.status.text()
    assert widget.open_project_button.isEnabled()


def test_invalid_project_preserves_form(window, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog

    widget, _app = window
    widget.inputs["length"].setValue(3)
    target = tmp_path/"bad.json"
    target.write_text('{"calculation":"heat"}', encoding="utf-8")
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **k: (str(target), ""))
    widget.open_project_button.click()
    assert widget.selector.currentData() == "heat"
    assert widget.inputs["length"].value() == 3
    assert "Could not open project" in widget.status.text()


@pytest.mark.parametrize("kind", ["heat", "diffusion"])
def test_boundary_selectors_csv_and_live_progress(window, tmp_path, monkeypatch, kind):
    from PySide6.QtWidgets import QFileDialog

    widget, app = window
    widget.selector.setCurrentIndex(widget.selector.findData(kind))
    widget.inputs["right_bc"].setCurrentIndex(1)
    widget.inputs["right"].setValue(50)
    assert "W/m" in widget.form.labelForField(widget.inputs["right"]).text()
    if kind == "diffusion":
        widget.inputs["top_bc"].setCurrentIndex(2)
        widget.inputs["bottom_bc"].setCurrentIndex(2)
        assert not widget.inputs["top"].isEnabled()
    widget.run_button.click()
    wait_for_result(widget, app)
    assert widget.result is not None, widget.status.text()
    assert widget.csv_button.isEnabled()
    assert widget.progress_bar.value() == 100
    assert widget.history[-1]["residual"] < 1e-8
    target = tmp_path/"thermal.csv"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(target), ""))
    widget.csv_button.click()
    assert target.exists()
    data = np.genfromtxt(target, names=True, delimiter=",")
    np.testing.assert_allclose(data["temperature_C"], widget.result["field"].ravel())
    widget.inputs["right"].setValue(60)
    assert not widget.csv_button.isEnabled()


def test_gui_all_flux_error_and_restore(window):
    widget, app = window
    widget.inputs["left_bc"].setCurrentIndex(2)
    widget.inputs["right_bc"].setCurrentIndex(2)
    widget.run_button.click()
    wait_for_result(widget, app)
    assert widget.result is None
    assert "reference temperature" in widget.status.text()
    widget.inputs["left_bc"].setCurrentIndex(0)
    widget.run_button.click()
    wait_for_result(widget, app)
    assert widget.result is not None


def test_project_restores_boundary_modes(window, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog

    from src.gui.projects import save_project

    widget, _app = window
    values = parameters("diffusion")
    values.update(right_bc=1, right=30, bottom_bc=2, top_bc=2)
    target = tmp_path/"mixed.json"
    save_project(target, "diffusion", values)
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **k: (str(target), ""))
    widget.open_project_button.click()
    assert widget.parameter_values() == values
    assert widget.inputs["right_bc"].currentText() == "Outward heat flux"
    assert not widget.inputs["top"].isEnabled()


@pytest.mark.parametrize("kind", ["pipe", "pipe_losses", "pump"])
def test_fluid_presets(window, kind):
    widget, _ = window
    widget.selector.setCurrentIndex(widget.selector.findData(kind))
    widget.fluid_preset.activated.emit(2)
    assert widget.parameter_values()["density"] == pytest.approx(1.204)
    assert widget.parameter_values()["viscosity"] == pytest.approx(.0181)
    widget.fluid_preset.activated.emit(1)
    assert widget.parameter_values()["density"] == pytest.approx(998.2)
    assert widget.parameter_values()["viscosity"] == pytest.approx(1.002)
    widget.inputs["viscosity"].setValue(12.5)
    assert widget.parameter_values()["viscosity"] == 12.5



@pytest.mark.parametrize("kind", ["cavity", "channel", "vortex"])
def test_flow_animation(window, kind):
    widget, app = window
    widget.selector.setCurrentIndex(widget.selector.findData(kind))
    widget.inputs["time"].setValue(.02)
    widget.run_button.click()
    wait_for_result(widget, app)
    widget.tabs.setCurrentIndex(widget.animation_tab)
    assert widget.tabs.isTabEnabled(widget.animation_tab)
    assert widget.frame_time.text() == "t = 0 s"
    scale = widget.animation_image.get_clim()
    widget.play_button.click()
    assert widget.animation_timer.isActive()
    widget.advance_frame()
    widget.play_button.click()
    assert not widget.animation_timer.isActive()
    widget.frame_slider.setValue(widget.frame_slider.maximum())
    assert widget.frame_time.text() == "t = 0.02 s"
    np.testing.assert_allclose(widget.animation_image.get_array(),
                               np.hypot(widget.result["u"], widget.result["v"]))
    assert widget.animation_image.get_clim() == scale
    widget.inputs["time"].setValue(.03)
    assert not widget.tabs.isTabEnabled(widget.animation_tab)
