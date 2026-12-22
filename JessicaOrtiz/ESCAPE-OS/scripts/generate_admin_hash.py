#!/usr/bin/env python3
"""Genera el hash de la contraseña del panel administrativo.

Uso interactivo:
    python scripts/generate_admin_hash.py

Uso por tubería (para scripts de despliegue):
    printf '%s' "MiContraseñaSegura" | python scripts/generate_admin_hash.py

Copia el resultado en la variable ADMIN_PASSWORD_HASH del archivo de entorno
(.env en local o /etc/escape-os/escapeos.env en Ubuntu Server).
"""
import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from werkzeug.security import generate_password_hash  # noqa: E402


def read_password():
    if not sys.stdin.isatty():
        password = sys.stdin.readline().rstrip("\r\n")
        if not password:
            raise SystemExit("Error: no se recibió ninguna contraseña por la entrada estándar.")
        return password

    password = getpass.getpass("Contraseña para el panel administrativo: ")
    if len(password) < 8:
        raise SystemExit("Error: la contraseña debe tener al menos 8 caracteres.")
    confirmation = getpass.getpass("Repite la contraseña: ")
    if password != confirmation:
        raise SystemExit("Error: las contraseñas no coinciden.")
    return password


def main():
    password = read_password()
    print(generate_password_hash(password, method="pbkdf2:sha256", salt_length=16))


if __name__ == "__main__":
    main()
