"""Printability checks against the printer profile."""

from __future__ import annotations

from dataclasses import dataclass, field
from itertools import combinations
from pathlib import Path

import trimesh

from abracadabra.config import Printer
from abracadabra.model import Model

EPS = 1e-3


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    info: dict = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.errors


def bounds(model: Model) -> tuple[tuple[float, ...], tuple[float, ...]]:
    boxes = [s.bounding_box() for s in model.parts.values()]
    lo = tuple(min(getattr(b.min, a) for b in boxes) for a in "XYZ")
    hi = tuple(max(getattr(b.max, a) for b in boxes) for a in "XYZ")
    return lo, hi


def check(model: Model, printer: Printer, stl_files: dict[str, Path]) -> Report:
    r = Report()
    parts = model.parts

    if len(parts) > printer.max_colors:
        r.errors.append(f"{len(parts)} parts but {printer.name} supports max {printer.max_colors} colors")
    missing = [n for n in parts if n not in model.colors]
    if len(parts) > 1 and missing:
        r.warnings.append(f"No COLORS entry for: {', '.join(missing)}")

    part_info = {}
    for name, shape in parts.items():
        volume = shape.volume
        solids = len(shape.solids())
        bb = shape.bounding_box()
        mesh = trimesh.load_mesh(stl_files[f"stl:{name}"])
        part_info[name] = {
            "volume_mm3": round(volume, 2),
            "solids": solids,
            "size_mm": [round(v, 2) for v in (bb.size.X, bb.size.Y, bb.size.Z)],
            "watertight": bool(mesh.is_watertight),
            "triangles": len(mesh.faces),
        }
        if not shape.is_valid:
            r.errors.append(f"[{name}] geometry is invalid (OpenCASCADE check failed)")
        if volume <= EPS:
            r.errors.append(f"[{name}] has no volume – is it a surface instead of a solid?")
        others = [s for n, s in parts.items() if n != name]
        floating = [
            solid for solid in shape.solids()
            if solid.bounding_box().min.Z > 0.01 and all(solid.distance_to(o) > 0.01 for o in others)
        ]
        if floating:
            r.errors.append(f"[{name}] {len(floating)} solid(s) float in the air – nothing below them")
        if not mesh.is_watertight:
            r.warnings.append(f"[{name}] mesh is not watertight")

    for (a, sa), (b, sb) in combinations(parts.items(), 2):
        overlap = (sa & sb).volume
        if overlap > EPS:
            r.warnings.append(f"[{a}] and [{b}] overlap by {overlap:.2f} mm³ – multicolor parts should only touch")

    lo, hi = bounds(model)
    size = tuple(h - l for l, h in zip(lo, hi))
    for axis, have, limit in zip("XYZ", size, printer.build_volume):
        if have > limit:
            r.errors.append(f"{axis} = {have:.1f} mm exceeds build volume ({limit} mm)")
    if abs(lo[2]) > 0.01:
        r.warnings.append(f"Lowest point is at Z = {lo[2]:.2f} mm, not on the bed (Z = 0)")

    total = sum(p["volume_mm3"] for p in part_info.values())
    r.info = {
        "printer": printer.name,
        "params": model.params,
        "size_mm": [round(v, 2) for v in size],
        "volume_cm3": round(total / 1000, 2),
        "mass_g_solid": round(total / 1000 * printer.density, 1),
        "parts": part_info,
    }
    return r
