"""Printer profiles and project settings."""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass
from pathlib import Path

BUILTIN_PRINTERS = Path(__file__).parent / "printers"
DEFAULT_PRINTER = "a1-mini"


@dataclass(frozen=True)
class Printer:
    key: str
    name: str
    build_volume: tuple[float, float, float]
    max_colors: int
    density: float
    rules: dict[str, float]


def project_root() -> Path:
    return Path(os.environ.get("ABRA_ROOT", Path.cwd()))


def load_printer(key: str | None = None) -> Printer:
    """Resolve the printer: explicit key > $ABRA_PRINTER > abracadabra.toml > default.

    A `printers/<key>.toml` in the project overrides the built-in profile of the same name.
    """
    root = project_root()
    if key is None:
        key = os.environ.get("ABRA_PRINTER")
    if key is None and (root / "abracadabra.toml").exists():
        key = tomllib.loads((root / "abracadabra.toml").read_text()).get("printer")
    key = key or DEFAULT_PRINTER

    for path in (root / "printers" / f"{key}.toml", BUILTIN_PRINTERS / f"{key}.toml"):
        if path.exists():
            data = tomllib.loads(path.read_text())
            break
    else:
        known = sorted(p.stem for p in BUILTIN_PRINTERS.glob("*.toml"))
        raise SystemExit(f"Unknown printer '{key}'. Built-in: {', '.join(known)}")

    vol = data["build_volume"]
    return Printer(
        key=key,
        name=data["name"],
        build_volume=(vol["x"], vol["y"], vol["z"]),
        max_colors=data.get("colors", {}).get("max", 1),
        density=data.get("material", {}).get("density", 1.24),
        rules=data.get("rules", {}),
    )
