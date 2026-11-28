"""Two-color keychain tag with raised text.

Example for multicolor printing: base and text are separate parts that touch
but don't overlap, so Bambu Studio can assign each to its own AMS slot.
Print flat, base down. Color change only happens in the top text layers.
"""

from build123d import *

PARAMS = {
    "text": "abracadabra",
    "length": 60.0,
    "width": 18.0,
    "thickness": 3.0,
    "corner_radius": 5.0,
    "hole_diameter": 4.5,
    "hole_margin": 3.0,
    "font_size": 6.0,
    "text_height": 0.8,  # 4 layers at 0.2 mm
}

COLORS = {"base": "#1f2a44", "text": "#ffd166"}


def build(p):
    length, width, t = p["length"], p["width"], p["thickness"]
    hole_r = p["hole_diameter"] / 2
    hole_x = -length / 2 + p["hole_margin"] + hole_r

    base = extrude(RectangleRounded(length, width, p["corner_radius"]), t)
    base -= Pos(hole_x, 0, 0) * Cylinder(hole_r, t, align=(Align.CENTER, Align.CENTER, Align.MIN))
    base = chamfer(base.edges().group_by(Axis.Z)[0], 0.4)

    # Center the text in the area right of the hole.
    text_center = (hole_x + hole_r + length / 2) / 2
    label = Text(p["text"], font_size=p["font_size"], font="DejaVu Sans", font_style=FontStyle.BOLD)
    text = Pos(text_center, 0, t) * extrude(label, p["text_height"])

    return {"base": base, "text": text}
