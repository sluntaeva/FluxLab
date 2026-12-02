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


@pytest.mark.parametrize("kind", ["heat", "diffusion", "channel"])
def test_window_calculation_and_export(window, tmp_path, monkeypatch, kind):
    from PySide6.QtWidgets import QFileDialog

    widget, app = window
    widget.selector.setCurrentIndex(widget.selector.findData(kind))
    if kind == "channel":
        widget.inputs["time"].setValue(.02)
    widget.run_button.click()
    assert not widget.run_button.isEnabled()
    wait_for_result(widget, app)
    assert widget.result is not None, widget.status.text()
    assert widget.run_button.isEnabled()
    assert widget.export_button.isEnabled()
    assert np.all(np.isfinite(widget.result["field"]))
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
