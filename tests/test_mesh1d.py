"""Mathematical checks for the uniform finite-volume mesh."""

import numpy as np
import pytest

from src.mesh.mesh1d import Mesh1D


@pytest.mark.parametrize("length,n", [(1.0, 4), (2.5, 10), (3.0, 1)])
def test_geometry(length, n):
    mesh = Mesh1D(length, n)
    assert mesh.dx == pytest.approx(length / n)
    assert mesh.faces.shape == (n + 1,)
    assert mesh.centers.shape == (n,)
    np.testing.assert_allclose(mesh.faces, np.arange(n + 1) * length / n)
    np.testing.assert_allclose(mesh.centers, (np.arange(n) + 0.5) * length / n)
    np.testing.assert_allclose(np.diff(mesh.faces), mesh.dx)
    assert np.sum(np.diff(mesh.faces)) == pytest.approx(length)
    assert np.all(mesh.faces[:-1] < mesh.centers)
    assert np.all(mesh.centers < mesh.faces[1:])


@pytest.mark.parametrize("length", [0, -1, np.nan, np.inf, -np.inf])
def test_invalid_length_value(length):
    with pytest.raises(ValueError):
        Mesh1D(length, 4)


@pytest.mark.parametrize("length", [True, "1", None, 1j])
def test_invalid_length_type(length):
    with pytest.raises(TypeError):
        Mesh1D(length, 4)


@pytest.mark.parametrize("n", [0, -1])
def test_invalid_count_value(n):
    with pytest.raises(ValueError):
        Mesh1D(1, n)


@pytest.mark.parametrize("n", [True, 1.5, 2.0, np.nan, np.inf, -np.inf, "2", None])
def test_invalid_count_type(n):
    with pytest.raises(TypeError):
        Mesh1D(1, n)


def test_numpy_scalars():
    assert Mesh1D(np.float64(1), np.int64(2)).dx == 0.5


def test_underflow():
    with pytest.raises(ValueError):
        Mesh1D(np.nextafter(0.0, 1.0), 2)
