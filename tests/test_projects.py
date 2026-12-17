"""Project schema, round trips, atomic writes and malformed input checks."""

import json

import pytest

from src.gui.calculations import FORMS
from src.gui.projects import load_project, save_project, validate_project


def document(kind="heat"):
    return {"format": "FluxLabProject", "version": 1, "calculation": kind,
            "parameters": {spec.key: spec.default for spec in FORMS[kind]}}


@pytest.mark.parametrize("kind", list(FORMS))
def test_round_trip(tmp_path, kind):
    path = tmp_path/"project.json"
    data = document(kind)
    save_project(path, kind, data["parameters"])
    assert load_project(path) == (kind, data["parameters"])


@pytest.mark.parametrize("mutation", ["version", "kind", "missing", "extra", "bool",
    "nan", "range", "fraction", "precision", "root"])
def test_invalid_schema(mutation):
    data = document()
    if mutation == "version":
        data["version"] = True
    elif mutation == "kind":
        data["calculation"] = "unknown"
    elif mutation == "missing":
        del data["parameters"]["k"]
    elif mutation == "extra":
        data["parameters"]["unknown"] = 1
    elif mutation == "root":
        data = []
    else:
        key, value = {"bool": ("k", True), "nan": ("k", float("nan")),
                      "range": ("length", -1), "fraction": ("cells", 2.5),
                      "precision": ("length", .12345678)}[mutation]
        data["parameters"][key] = value
    with pytest.raises(ValueError):
        validate_project(data)


@pytest.mark.parametrize("content", [b"{", b"\xff", b"{}"*500001,
    b'{"version":1,"version":2}', b'{"format":"Other"}'])
def test_bad_file(tmp_path, content):
    path = tmp_path/"bad.json"
    path.write_bytes(content)
    with pytest.raises(ValueError):
        load_project(path)


def test_atomic_failure_preserves_old_file(tmp_path, monkeypatch):
    from src.gui import projects

    path = tmp_path/"saved.json"
    original = json.dumps(document())
    path.write_text(original, encoding="utf-8")

    def fail(*args):
        raise OSError("simulated replacement failure")

    monkeypatch.setattr(projects.os, "replace", fail)
    with pytest.raises(OSError):
        save_project(path, "heat", document()["parameters"])
    assert path.read_text(encoding="utf-8") == original
    assert list(tmp_path.iterdir()) == [path]
