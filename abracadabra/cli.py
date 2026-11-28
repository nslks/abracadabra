"""abra – command line entry point."""

from __future__ import annotations

import argparse
import json
import platform
import shutil
import sys
import time
from pathlib import Path

from abracadabra import __version__
from abracadabra.config import BUILTIN_PRINTERS, load_printer, project_root

TEMPLATE = Path(__file__).parent / "template"


def cmd_build(args) -> int:
    from abracadabra import check, export, model, render

    printer = load_printer(args.printer)
    t0 = time.perf_counter()
    m = model.load(args.model, args.set)
    files = export.export(m)
    report = check.check(m, printer, files)
    if not args.no_render:
        files["preview"] = render.render(m, files, m.out / "preview.png")

    rel = lambda p: p.relative_to(project_root()) if p.is_relative_to(project_root()) else p  # noqa: E731
    summary = {
        "model": m.name,
        "ok": report.ok,
        "errors": report.errors,
        "warnings": report.warnings,
        **report.info,
        "files": {k: str(rel(v)) for k, v in files.items()},
        "seconds": round(time.perf_counter() - t0, 1),
    }
    (m.out / "report.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    if args.json:
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    else:
        info = report.info
        print(f"✨ {m.name}  ({printer.name})")
        print(f"   size   {' × '.join(f'{v:g}' for v in info['size_mm'])} mm")
        print(f"   volume {info['volume_cm3']} cm³  ≈ {info['mass_g_solid']} g solid (infill not counted)")
        print(f"   parts  {', '.join(m.parts)}")
        for e in report.errors:
            print(f"   ❌ {e}")
        for w in report.warnings:
            print(f"   ⚠️  {w}")
        print("   files")
        for v in files.values():
            print(f"     {rel(v)}")
        print(f"   done in {summary['seconds']} s")
    return 0 if report.ok else 1


def cmd_new(args) -> int:
    target = project_root() / "models" / args.model
    if target.exists():
        print(f"models/{args.model} already exists", file=sys.stderr)
        return 1
    shutil.copytree(TEMPLATE, target, ignore=shutil.ignore_patterns("__pycache__"))
    print(f"Created models/{args.model}/model.py")
    return 0


def cmd_list(_args) -> int:
    models = sorted(p.parent.name for p in (project_root() / "models").glob("*/model.py") if not p.parent.name.startswith("_"))
    print("\n".join(models) if models else "(no models yet – try `abra new <name>`)")
    return 0


def cmd_doctor(_args) -> int:
    import build123d
    import matplotlib
    import trimesh

    printer = load_printer()
    print(f"abracadabra {__version__}")
    print(f"python      {platform.python_version()} ({platform.machine()})")
    print(f"build123d   {build123d.__version__}")
    print(f"trimesh     {trimesh.__version__}")
    print(f"matplotlib  {matplotlib.__version__}")
    print(f"printer     {printer.key}: {printer.name}, {' × '.join(f'{v:g}' for v in printer.build_volume)} mm, {printer.max_colors} colors")
    print(f"printers    {', '.join(sorted(p.stem for p in BUILTIN_PRINTERS.glob('*.toml')))}")
    print(f"root        {project_root()}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="abra", description="Describe it, get a printable part.")
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("build", help="build a model: export STEP/3MF/STL, check printability, render preview")
    b.add_argument("model", help="model name (models/<name>) or path")
    b.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", help="override a PARAMS value")
    b.add_argument("--printer", help="printer profile (default: abracadabra.toml or a1-mini)")
    b.add_argument("--no-render", action="store_true", help="skip preview.png")
    b.add_argument("--json", action="store_true", help="print the report as JSON")
    b.set_defaults(func=cmd_build)

    n = sub.add_parser("new", help="create models/<name> from the template")
    n.add_argument("model")
    n.set_defaults(func=cmd_new)

    sub.add_parser("list", help="list models").set_defaults(func=cmd_list)
    sub.add_parser("doctor", help="show versions and active printer").set_defaults(func=cmd_doctor)

    args = ap.parse_args(argv)
    return args.func(args)
