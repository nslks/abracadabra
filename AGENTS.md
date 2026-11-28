# AGENTS.md

Instructions for AI coding agents (Claude Code, Codex, Cursor, …) working in this repo.
The job: turn a human's description into a **printable part** they can drop into their slicer.

## Ground rules

- **Run everything through `bin/abra`.** It executes inside the Docker image. Never `pip install`,
  `brew install` or otherwise install anything on the host. If something is missing, add it to
  `requirements.txt` / `Dockerfile` and rebuild with `bin/abra image`.
- **You don't print or slice.** The human imports the files into Bambu Studio / OrcaSlicer.
- Units are **millimetres**. Z is up, Z = 0 is the print bed.
- Generated files live in `models/<name>/out/` and are git-ignored. Only `model.py` is versioned.

## Workflow

1. **Clarify before modelling.** Ask for what you can't infer: overall dimensions, what it fits
   onto/into (measure it!), load or stress, number of colors, which side may face the bed.
   One short round of questions beats three reprints.
2. **Create the model:** `bin/abra new <name>` → edit `models/<name>/model.py`.
3. **Build:** `bin/abra build <name>`
   - exports `<name>.step`, `<name>.3mf` and one STL per part
   - checks printability against the printer profile → `out/report.json`
   - renders `out/preview.png` (iso, front, right, top)
4. **Look at `out/preview.png`** with your image-reading tool every time. Verify the shape matches the
   description, nothing floats, holes and text are where they should be. Fix and rebuild.
5. **Zero errors** before handing over. Resolve warnings or explain why they are fine.
6. **Hand over:** tell the human the path of the `.3mf` (multicolor) or `.step`, the size, the
   estimated mass, the suggested print orientation and which part gets which color.

Parameters can be tried without editing the file: `bin/abra build <name> --set width=55 --set text=Hi`.

## model.py contract

```python
from build123d import *

PARAMS = {"width": 40.0}                  # every dimension a human might want to tweak
COLORS = {"body": "#4c8bf5"}               # one entry per returned part

def build(p):                             # p = PARAMS with --set overrides applied
    return {"body": Box(p["width"], 20, 10, align=(Align.CENTER, Align.CENTER, Align.MIN))}
```

- `build()` returns one shape or a dict `{part_name: shape}`. **Each part = one filament/color.**
- Pure geometry only: no file I/O, no network, no randomness. Same params → same part.
- Start the docstring with what the part is for and its print orientation.
- Prefer named `PARAMS` over magic numbers; derive the rest from them.
- Library: [build123d](https://build123d.readthedocs.io) (algebra mode like above is the most
  compact; builder mode is fine too). `Text(..., font="DejaVu Sans")` is the font available in the image.

## Design for FDM (defaults for 0.4 mm nozzle, see printer profile)

The active printer profile lives in `abracadabra/printers/<key>.toml` (default `a1-mini`:
Bambu Lab A1 mini, 180 × 180 × 180 mm, up to 4 colors via AMS lite). `bin/abra doctor` shows it.

| Topic | Rule |
|---|---|
| Walls | ≥ 1.2 mm (3 perimeters); load-bearing ≥ 2 mm |
| Small features | ≥ 0.8 mm; text strokes ≥ 0.6 mm, raised/engraved depth ≥ 0.6 mm |
| Overhangs | ≤ 45° from vertical without supports; use chamfers instead of downward fillets |
| Bridges | ≤ 10 mm |
| Bed side | big flat face down; 0.4–0.6 mm chamfer on bottom edges (elephant's foot) |
| Holes | printed holes shrink: add 0.2 mm to diameter; horizontal holes → teardrop or flat top |
| Fits | press 0.1 mm · snug 0.2 mm · loose/sliding 0.4 mm clearance per side |
| Threads | avoid printing threads < M6; use heat-set inserts or nut traps |
| Strength | layers are the weak direction – orient so loads don't pull layers apart |

## Multicolor

- Model each color as its own part. Parts may **touch** but must **not overlap** (the check warns).
- Color changes cost purge material and time on every layer they occur in. Prefer colors that change
  in few layers (raised text on top, inlays at the top surface) over colors spanning the full height.
- Max colors = printer profile `colors.max`.
- The `.3mf` contains one object per part. In Bambu Studio: import → answer *"load as a single object
  with multiple parts?"* with **Yes** → assign a filament to each part.

## Repo map

```
abracadabra/          the `abra` tool (cli, model loading, export, check, render)
abracadabra/printers/ printer profiles (TOML)
abracadabra/template/ starting point for `abra new`
models/<name>/        one folder per part: model.py (+ out/ generated)
bin/abra              host wrapper: runs abra inside Docker
Dockerfile            the whole toolchain
.devcontainer/        same image as a VS Code / Codespaces dev container
```
