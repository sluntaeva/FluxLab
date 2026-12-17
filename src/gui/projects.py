"""Versioned parameter-only JSON projects, independent of Qt."""

import json
import math
import os
import tempfile
from pathlib import Path

from src.gui.calculations import FORMS

MAX_PROJECT_BYTES = 1_000_000


def validate_project(document: object) -> tuple[str, dict]:
    """Validate complete schema before changing a form or writing a file."""
    if not isinstance(document, dict) or set(document) != {"format", "version", "calculation", "parameters"}:
        raise ValueError("Invalid project structure")
    if document["format"] != "FluxLabProject":
        raise ValueError("Not a FluxLab project")
    if type(document["version"]) is not int or document["version"] not in (1, 2, 3):
        raise ValueError("Unsupported project version")
    kind = document["calculation"]
    if not isinstance(kind, str) or kind not in FORMS:
        raise ValueError("Unknown calculation type")
    parameters = document["parameters"]
    if isinstance(parameters, dict) and document["version"] == 1:
        parameters = dict(parameters)
        for spec in FORMS[kind]:
            if spec.key.endswith("_bc"):
                parameters.setdefault(spec.key, 0)
    if isinstance(parameters, dict) and kind == "cavity" and document["version"] < 3:
        parameters = {"tolerance": 0, **parameters}
    if not isinstance(parameters, dict) or set(parameters) != {spec.key for spec in FORMS[kind]}:
        raise ValueError("Missing or unknown calculation parameters")
    normalized = {}
    for spec in FORMS[kind]:
        value = parameters[spec.key]
        if type(value) not in (int, float):
            raise ValueError(f"Parameter must be numeric: {spec.key}")
        if not spec.minimum <= value <= spec.maximum or not math.isfinite(value):
            raise ValueError(f"Parameter out of range: {spec.key}")
        if spec.integer and int(value) != value:
            raise ValueError(f"Integer required: {spec.key}")
        if not spec.integer and round(value, 6) != value:
            raise ValueError(f"At most six decimal places supported: {spec.key}")
        normalized[spec.key] = int(value) if spec.integer else float(value)
    return kind, normalized


def save_project(path: str | Path, kind: str, parameters: dict) -> None:
    """Atomically replace a project only after validation and complete writing."""
    document = {"format": "FluxLabProject", "version": 3,
                "calculation": kind, "parameters": parameters}
    kind, normalized = validate_project(document)
    document["parameters"] = normalized
    target = Path(path)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=target.parent,
                                         prefix=".fluxlab-", suffix=".tmp", delete=False) as handle:
            temporary = Path(handle.name)
            json.dump(document, handle, indent=2, allow_nan=False)
            handle.write("\n")
        os.replace(temporary, target)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def _unique_object(pairs: list) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def load_project(path: str | Path) -> tuple[str, dict]:
    """Read a bounded UTF-8 project and reject malformed or unsupported data."""
    with Path(path).open("rb") as handle:
        data = handle.read(MAX_PROJECT_BYTES+1)
    if len(data) > MAX_PROJECT_BYTES:
        raise ValueError("Project file is too large")
    try:
        document = json.loads(data.decode("utf-8-sig"), object_pairs_hook=_unique_object)
    except (UnicodeError, RecursionError) as error:
        raise ValueError("Invalid project encoding or nesting") from error
    return validate_project(document)
