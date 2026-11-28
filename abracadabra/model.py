"""Load a model folder and run its build() function.

A model is a folder containing `model.py` with:

    PARAMS = {"width": 40.0, ...}          # optional, overridable via --set
    COLORS = {"body": "#ffffff", ...}      # optional, one entry per part
    def build(p) -> Part | dict[str, Part]

Each returned part becomes its own body (= one filament/color in the slicer).
"""

from __future__ import annotations

import importlib.util
from dataclasses import dataclass, field
from pathlib import Path

from build123d import Shape

from abracadabra.config import project_root


@dataclass
class Model:
    name: str
    folder: Path
    params: dict
    parts: dict[str, Shape]
    colors: dict[str, str] = field(default_factory=dict)

    @property
    def out(self) -> Path:
        return self.folder / "out"


def resolve(ref: str) -> Path:
    """Accept a model name (models/<name>), a folder, or a model.py path."""
    path = Path(ref)
    if path.name == "model.py":
        path = path.parent
    if not path.exists():
        path = project_root() / "models" / ref
    if not (path / "model.py").exists():
        raise SystemExit(f"No model.py found for '{ref}' (looked in {path})")
    return path.resolve()


def _coerce(raw: str, default):
    if isinstance(default, bool):
        return raw.lower() in ("1", "true", "yes", "on")
    if isinstance(default, (int, float)):
        return type(default)(raw)
    return raw


def parse_overrides(pairs: list[str], defaults: dict) -> dict:
    params = dict(defaults)
    for pair in pairs:
        key, sep, value = pair.partition("=")
        if not sep:
            raise SystemExit(f"--set expects KEY=VALUE, got '{pair}'")
        if key not in defaults:
            raise SystemExit(f"Unknown parameter '{key}'. Known: {', '.join(defaults) or '(none)'}")
        params[key] = _coerce(value, defaults[key])
    return params


def load(ref: str, overrides: list[str] | None = None) -> Model:
    folder = resolve(ref)
    spec = importlib.util.spec_from_file_location(f"abra_model_{folder.name}", folder / "model.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    params = parse_overrides(overrides or [], getattr(module, "PARAMS", {}))
    result = module.build(params)
    parts = result if isinstance(result, dict) else {"body": result}
    for name, shape in parts.items():
        if not isinstance(shape, Shape):
            raise SystemExit(f"build() returned {type(shape).__name__} for part '{name}', expected a build123d shape")

    return Model(
        name=folder.name,
        folder=folder,
        params=params,
        parts=parts,
        colors=getattr(module, "COLORS", {}),
    )
