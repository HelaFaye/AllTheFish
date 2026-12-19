#!/usr/bin/env python3
"""Create deterministic KiCad 9 library tables and preflight schematic references."""
from __future__ import annotations
import argparse
import re
import sys
from pathlib import Path

PROJECT_SYMBOL_LIBRARY = Path("hardware/sp2-board/schematic/AllTheFish_SP2.kicad_sym")
PROJECT_FOOTPRINT_LIBRARY = Path("hardware/sp2-board/AllTheFish_SP2.pretty")
LIB_ID_RE = re.compile(r'\(lib_id\s+"([^"]+)"\)')
# KiCad property nodes include trailing position/effects children after the value.
FOOTPRINT_RE = re.compile(r'\(property\s+"Footprint"\s+"([^"]*)"')


def quote_sexpr(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def discover_symbol_libraries(directory: Path) -> dict[str, Path]:
    if not directory.is_dir():
        raise ValueError(f"KiCad symbol directory is missing: {directory}")
    libraries = {p.stem: p.resolve() for p in sorted(directory.glob("*.kicad_sym")) if p.is_file()}
    if not libraries:
        raise ValueError(f"No *.kicad_sym libraries found in {directory}")
    return libraries


def discover_footprint_libraries(directory: Path) -> dict[str, Path]:
    if not directory.is_dir():
        raise ValueError(f"KiCad footprint directory is missing: {directory}")
    libraries = {p.stem: p.resolve() for p in sorted(directory.glob("*.pretty")) if p.is_dir()}
    if not libraries:
        raise ValueError(f"No *.pretty libraries found in {directory}")
    return libraries


def referenced_nicknames(schematics: Path | list[Path]) -> tuple[set[str], set[str]]:
    if isinstance(schematics, Path):
        schematics = [schematics]
    symbols: set[str] = set()
    footprints: set[str] = set()
    for schematic in schematics:
        if not schematic.is_file():
            raise ValueError(f"Schematic is missing: {schematic}")
        source = schematic.read_text(encoding="utf-8")
        symbols.update(v.split(":", 1)[0] for v in LIB_ID_RE.findall(source) if ":" in v)
        footprints.update(v.split(":", 1)[0] for v in FOOTPRINT_RE.findall(source) if ":" in v)
    if not symbols:
        raise ValueError("No library symbol references found in the supplied schematics")
    if not footprints:
        raise ValueError("No library footprint references found in the supplied schematics")
    return symbols, footprints


def render_table(kind: str, libraries: dict[str, Path]) -> str:
    rows = [f"({kind} (version 7)"]
    for name, path in sorted(libraries.items()):
        rows.append(
            "  (lib "
            f"(name {quote_sexpr(name)}) "
            '(type "KiCad") '
            f"(uri {quote_sexpr(path.as_posix())}) "
            '(options "") (descr ""))'
        )
    return "\n".join(rows + [")"]) + "\n"


def configure_tables(symbol_dir: Path, footprint_dir: Path, config_dir: Path,
                     workspace: Path, schematics: Path | list[Path]) -> dict[str, int]:
    symbols = discover_symbol_libraries(symbol_dir)
    footprints = discover_footprint_libraries(footprint_dir)
    project_symbol = (workspace / PROJECT_SYMBOL_LIBRARY).resolve()
    project_footprint = (workspace / PROJECT_FOOTPRINT_LIBRARY).resolve()
    if not project_symbol.is_file():
        raise ValueError(f"Project symbol library is missing: {project_symbol}")
    if not project_footprint.is_dir():
        raise ValueError(f"Project footprint library is missing: {project_footprint}")
    if "AllTheFish_SP2" in symbols or "AllTheFish_SP2" in footprints:
        raise ValueError("Project library nickname conflicts with a stock library")

    symbols["AllTheFish_SP2"] = project_symbol
    footprints["AllTheFish_SP2"] = project_footprint
    used_symbols, used_footprints = referenced_nicknames(schematics)
    missing_symbols = sorted(used_symbols - symbols.keys())
    missing_footprints = sorted(used_footprints - footprints.keys())
    if missing_symbols or missing_footprints:
        details = []
        if missing_symbols:
            details.append("symbol nicknames: " + ", ".join(missing_symbols))
        if missing_footprints:
            details.append("footprint nicknames: " + ", ".join(missing_footprints))
        raise ValueError("Referenced KiCad libraries are unavailable (" + "; ".join(details) + ")")

    config_dir.mkdir(parents=True, exist_ok=True)
    sym_path = config_dir / "sym-lib-table"
    fp_path = config_dir / "fp-lib-table"
    sym_path.write_text(render_table("sym_lib_table", symbols), encoding="utf-8")
    fp_path.write_text(render_table("fp_lib_table", footprints), encoding="utf-8")

    sym_text = sym_path.read_text(encoding="utf-8")
    fp_text = fp_path.read_text(encoding="utf-8")
    absent = [f"symbol:{n}" for n in sorted(used_symbols) if f'(name "{n}")' not in sym_text]
    absent += [f"footprint:{n}" for n in sorted(used_footprints) if f'(name "{n}")' not in fp_text]
    if absent:
        raise ValueError("Generated KiCad tables are incomplete: " + ", ".join(absent))

    return {
        "stock_symbols": len(symbols) - 1,
        "stock_footprints": len(footprints) - 1,
        "referenced_symbols": len(used_symbols),
        "referenced_footprints": len(used_footprints),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--symbol-dir", type=Path, required=True)
    parser.add_argument("--footprint-dir", type=Path, required=True)
    parser.add_argument("--config-dir", type=Path, required=True)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--schematic", type=Path, action="append", required=True,
                        help="Schematic to preflight (repeat for multiple sheets)")
    args = parser.parse_args()
    try:
        counts = configure_tables(args.symbol_dir, args.footprint_dir, args.config_dir,
                                  args.workspace, args.schematic)
    except (OSError, ValueError) as exc:
        print(f"KiCad library preflight failed: {exc}", file=sys.stderr)
        return 1
    print(
        "KiCad library tables configured: "
        f"{counts['stock_symbols']} stock symbol libraries, "
        f"{counts['stock_footprints']} stock footprint libraries; "
        f"all {counts['referenced_symbols']} referenced symbol and "
        f"{counts['referenced_footprints']} footprint nicknames resolved."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
