"""Write STEP / STL / 3MF files for a model."""

from __future__ import annotations

from pathlib import Path

from build123d import Color, Compound, Mesher, export_step, export_stl

from abracadabra.model import Model

# Mesh resolution in mm / rad – fine enough that curves don't look faceted on a 0.4 mm nozzle.
LINEAR_TOL = 0.01
ANGULAR_TOL = 0.1


def hex_to_rgb(value: str) -> tuple[float, float, float]:
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) / 255 for i in (0, 2, 4))


def export(model: Model) -> dict[str, Path]:
    """Export all formats into model.out. Returns {label: path}."""
    out = model.out
    out.mkdir(parents=True, exist_ok=True)
    for stale in out.glob("*.stl"):
        stale.unlink()

    files: dict[str, Path] = {}
    for name, shape in model.parts.items():
        shape.label = name
        if name in model.colors:
            shape.color = Color(*hex_to_rgb(model.colors[name]))

    # STEP: exact geometry, all parts in one assembly.
    step = out / f"{model.name}.step"
    export_step(Compound(children=list(model.parts.values()), label=model.name), step)
    files["step"] = step

    # 3MF: one object per part – Bambu Studio imports this as a multi-part object
    # where each part can get its own AMS slot.
    mesher = Mesher()
    for name, shape in model.parts.items():
        mesher.add_shape(shape, linear_deflection=LINEAR_TOL, angular_deflection=ANGULAR_TOL, part_number=name)
    tmf = out / f"{model.name}.3mf"
    mesher.write(str(tmf))
    files["3mf"] = tmf

    # STL: one file per part as universal fallback.
    for name, shape in model.parts.items():
        stl = out / (f"{model.name}.stl" if len(model.parts) == 1 else f"{model.name}-{name}.stl")
        export_stl(shape, stl, tolerance=LINEAR_TOL, angular_tolerance=ANGULAR_TOL)
        files[f"stl:{name}"] = stl

    return files
