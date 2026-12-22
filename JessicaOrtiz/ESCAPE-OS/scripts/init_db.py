#!/usr/bin/env python3
"""Inicializa la base de datos SQLite de ESCAPE OS (crea las tablas si no existen).

Uso:
    python scripts/init_db.py
    DATABASE_PATH=/var/lib/escapeos/escapeos.db python scripts/init_db.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import build_config  # noqa: E402
from database import init_schema  # noqa: E402


def main():
    config = build_config()
    path = config["DATABASE_PATH"]
    init_schema(path)
    print(f"Base de datos inicializada correctamente: {path}")


if __name__ == "__main__":
    main()
