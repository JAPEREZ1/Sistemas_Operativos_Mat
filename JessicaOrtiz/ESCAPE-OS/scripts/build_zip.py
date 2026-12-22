#!/usr/bin/env python3
"""Empaqueta el proyecto completo en un ZIP (excluye entorno virtual y artefactos).

Uso:
    python scripts/build_zip.py                 # crea ../escape-os.zip
    python scripts/build_zip.py salida.zip      # ruta personalizada
"""
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXCLUDED_DIRS = {".venv", "venv", "instance", "__pycache__", ".git", ".pytest_cache"}
EXCLUDED_SUFFIXES = {".pyc", ".pyo", ".zip", ".db", ".sqlite", ".sqlite3", ".log"}
# Archivos con secretos reales que nunca deben entrar en el ZIP.
EXCLUDED_NAMES = {".env"}
ALLOWED_ENV_FILES = {".env.example", "escapeos.env.example"}


def main():
    destination = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT.parent / "escape-os.zip"
    files = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(ROOT)
        if any(part in EXCLUDED_DIRS for part in relative.parts):
            continue
        if path.suffix.lower() in EXCLUDED_SUFFIXES:
            continue
        if path.name.startswith(".env") and path.name not in ALLOWED_ENV_FILES:
            continue
        if path.name in EXCLUDED_NAMES:
            continue
        files.append(path)

    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in files:
            relative = path.relative_to(ROOT)
            archive.write(path, Path("escape-os") / relative)

    with zipfile.ZipFile(destination) as archive:
        bad = archive.testzip()
        count = len(archive.namelist())
    if bad:
        raise SystemExit(f"ZIP corrupto: {bad}")
    size_kb = destination.stat().st_size / 1024
    print(f"ZIP creado: {destination}")
    print(f"Archivos: {count} · Tamaño: {size_kb:.1f} KB")


if __name__ == "__main__":
    main()
