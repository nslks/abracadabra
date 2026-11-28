"""<What is this part? What does it attach to / hold / fit into?>

All dimensions in mm. Print orientation: <which face sits on the bed>.
"""

from build123d import *

PARAMS = {
    "width": 40.0,
    "depth": 30.0,
    "height": 10.0,
    "corner_radius": 3.0,
    "chamfer": 0.6,  # bottom edge chamfer against elephant's foot
}

# One entry per part returned by build(); delete for single-color prints.
COLORS = {"body": "#4c8bf5"}


def build(p):
    body = extrude(RectangleRounded(p["width"], p["depth"], p["corner_radius"]), p["height"])
    body = chamfer(body.edges().group_by(Axis.Z)[0], p["chamfer"])
    return {"body": body}
