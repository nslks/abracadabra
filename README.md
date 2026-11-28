# abracadabra 🪄

**Say the words, get the part.** A small, container-only toolchain that lets an AI coding agent
(Claude Code, Codex, Cursor, …) turn a description into a parametric CAD model and print-ready files
for your FDM printer, including multicolor parts for an AMS.

![Two-color keychain preview](docs/keychain-preview.png)

```
you: "a keychain tag that says abracadabra, dark blue with yellow text"
agent: writes models/keychain/model.py → bin/abra build keychain → looks at the preview → fixes → done
you: drag models/keychain/out/keychain.3mf into Bambu Studio → print
```

## Why

- **Nothing installed on your machine** except Docker. Python, OpenCASCADE and the renderer live in the image.
- **Models are code** ([build123d](https://github.com/gumyr/build123d)), so they're versioned, diffable and parametric:
  `bin/abra build keychain --set text=Hi --set length=40`.
- **The agent can see what it built.** Every build renders a 4-view preview PNG and a printability report
  (build volume, floating parts, overlapping colors, watertight meshes, mass estimate).
- **Slicer stays yours.** abracadabra stops at STEP / 3MF / STL; you slice and print as usual.

## Quick start

Requirements: Docker ([OrbStack](https://orbstack.dev), Docker Desktop, Colima, …) and git.

```bash
git clone https://github.com/nslks/abracadabra && cd abracadabra
bin/abra image             # build the image (once, ~1–2 min)
bin/abra doctor            # versions + active printer
bin/abra build keychain    # build the example
```

Output lands in `models/keychain/out/`:

| File | Use |
|---|---|
| `keychain.3mf` | import into Bambu Studio / OrcaSlicer – one part per color |
| `keychain.step` | exact geometry for any CAD program |
| `keychain-<part>.stl` | fallback, one per part |
| `preview.png` | iso / front / right / top render |
| `report.json` | size, volume, mass, checks |

Then open the repo with your coding agent and describe what you need. The agent's instructions are in
[AGENTS.md](AGENTS.md) (Claude Code reads it via [CLAUDE.md](CLAUDE.md)).

## Commands

```bash
bin/abra new <name>                     # new model from template
bin/abra build <name> [--set k=v ...]   # export + check + preview
bin/abra list                           # list models
bin/abra doctor                         # environment info
bin/abra image                          # rebuild the Docker image (after changing requirements/Dockerfile)
bin/abra shell                          # shell inside the container
```

### Dev container

Open the folder in VS Code / Codespaces and choose *Reopen in Container*. Inside, `bin/abra` calls Python directly.

### Prebuilt image

Images for amd64 + arm64 are published to GHCR: every push to `main` as `sha-<commit>`,
every release as `vX.Y.Z` and `latest`.

```bash
ABRA_IMAGE=ghcr.io/nslks/abracadabra:latest bin/abra build keychain
```

## Printers

Profiles live in [`abracadabra/printers/`](abracadabra/printers). Default is the **Bambu Lab A1 mini**
(180 × 180 × 180 mm, 4 colors with AMS lite). Pick another in `abracadabra.toml`, via `--printer`,
or drop your own `printers/<name>.toml` into the repo. PRs with profiles for other printers are welcome.

## Multicolor in Bambu Studio

1. Import the `.3mf` and answer *"Load as a single object with multiple parts?"* with **Yes**.
2. In the object list, assign an AMS filament to each part.
3. Slice and print.

## License

MIT
