"""Exercise STEP units, voxelization and airflow in the actual desktop dialog."""

import numpy as np
import pytest

from src.solver.airflow3d import Airflow3D


def test_uniform_empty_domain():
    solver = Airflow3D(np.zeros((12, 9, 8), dtype=bool), .004, .003)
    for _ in range(10):
        solver.step()
    u, p, mismatch = solver.fields()
    np.testing.assert_allclose(u[0], .003, atol=1e-14)
    np.testing.assert_allclose(u[1:], 0, atol=1e-14)
    np.testing.assert_allclose(p, 0, atol=1e-14)
    assert mismatch < 1e-12


def test_step_to_flow(tmp_path, monkeypatch):
    gmsh = pytest.importorskip("gmsh")
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication, QFileDialog

    from src.gui.step_airflow import StepAirflowDialog

    path = tmp_path / "sphere.step"
    gmsh.initialize(interruptible=False)
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.model.add("sample")
        gmsh.model.occ.addSphere(0, 0, 0, 20)
        gmsh.model.occ.synchronize()
        gmsh.write(str(path))
    finally:
        gmsh.finalize()
    app = QApplication.instance() or QApplication([])
    dialog = StepAirflowDialog()
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a: (str(path), ""))
    dialog.open_button.click()
    assert dialog.grid is not None, dialog.status.text()
    solid, _, spacing = dialog.grid
    assert spacing*dialog.resolution.value() == pytest.approx(.04, abs=1e-6)
    dialog.steps.setValue(20)
    dialog.solve_button.click()
    while dialog.timer.isActive():
        dialog.advance()
    velocity, pressure, _ = dialog.solver.fields()
    assert dialog.counter == 20
    assert dialog.max_balance_error < 1e-14
    assert abs(dialog.solver.mass_balance[2]) > 1e-12
    assert np.all(np.isfinite(pressure)) and np.ptp(pressure) > 0
    assert np.all(velocity[:, solid] == 0)
    assert velocity[0].max() > dialog.speed.value()
    assert dialog.slice_index.isEnabled()
    app.processEvents()
    dialog.close()
