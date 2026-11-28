"""Headless preview: render the exported meshes from four views into one PNG.

Pure matplotlib (no OpenGL), so it runs in any container. Meant for an agent to look at
the result and catch obvious mistakes, not for pretty pictures.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import trimesh
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

from abracadabra.export import hex_to_rgb
from abracadabra.model import Model

# (title, elevation, azimuth) – matplotlib camera angles in degrees
VIEWS = [("iso", 28, -55), ("front (-Y)", 0, -90), ("right (+X)", 0, 0), ("top (+Z)", 90, -90)]
PALETTE = ["#4c8bf5", "#f5a623", "#7ed321", "#d0021b", "#9013fe", "#50e3c2"]


def _view_dir(elev: float, azim: float) -> np.ndarray:
    e, a = np.radians(elev), np.radians(azim)
    return np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])


def render(model: Model, stl_files: dict[str, Path], path: Path) -> Path:
    meshes = {name: trimesh.load_mesh(stl_files[f"stl:{name}"]) for name in model.parts}
    # matplotlib sorts faces by their center, so long slivers get drawn in the wrong order.
    # Splitting them into small triangles makes the painter's algorithm good enough.
    max_edge = max(m.extents.max() for m in meshes.values()) / 60

    tris, base_colors, normals = [], [], []
    for i, (name, mesh) in enumerate(meshes.items()):
        vertices, faces = trimesh.remesh.subdivide_to_size(mesh.vertices, mesh.faces, max_edge)
        mesh = trimesh.Trimesh(vertices, faces, process=False)
        rgb = np.array(hex_to_rgb(model.colors.get(name, PALETTE[i % len(PALETTE)])))
        tris.append(mesh.triangles)
        normals.append(mesh.face_normals)
        base_colors.append(np.tile(rgb, (len(mesh.faces), 1)))
    tris, normals, base_colors = np.concatenate(tris), np.concatenate(normals), np.concatenate(base_colors)

    pts = tris.reshape(-1, 3)
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    size = hi - lo
    pad = size.max() * 0.05 + 1e-6

    fig = plt.figure(figsize=(10, 10), dpi=110)
    for idx, (title, elev, azim) in enumerate(VIEWS, start=1):
        ax = fig.add_subplot(2, 2, idx, projection="3d")
        # Headlight slightly above the camera so vertical faces are not flat.
        light = _view_dir(elev + 25, azim + 20)
        shade = 0.35 + 0.65 * np.clip(normals @ light, 0, 1)
        ax.add_collection3d(Poly3DCollection(tris, facecolors=base_colors * shade[:, None], edgecolors="none"))
        ax.set_xlim(lo[0] - pad, hi[0] + pad)
        ax.set_ylim(lo[1] - pad, hi[1] + pad)
        ax.set_zlim(lo[2] - pad, hi[2] + pad)
        ax.set_box_aspect(size + 2 * pad)
        ax.set_proj_type("ortho")
        ax.view_init(elev=elev, azim=azim)
        ax.set_axis_off()
        ax.set_title(title, fontsize=10)

    fig.suptitle(f"{model.name} – {size[0]:.1f} × {size[1]:.1f} × {size[2]:.1f} mm", fontsize=13)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    return path
