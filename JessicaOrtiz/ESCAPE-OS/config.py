"""Configuración de ESCAPE OS.

Todos los valores sensibles (SECRET_KEY, contraseña administrativa) se leen
de variables de entorno. Nunca se escriben credenciales en el código.
"""
import os
import secrets
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _int_env(name, default, minimum, maximum):
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        value = int(raw)
    except ValueError:
        return default
    return max(minimum, min(maximum, value))


def build_config():
    """Devuelve el diccionario de configuración de Flask."""
    secret_key = os.environ.get("SECRET_KEY", "").strip()
    ephemeral_secret = False
    if not secret_key:
        # Clave temporal solo para desarrollo local: las sesiones se pierden al reiniciar.
        # En producción el archivo de entorno SIEMPRE define SECRET_KEY.
        secret_key = secrets.token_hex(32)
        ephemeral_secret = True

    minutes = _int_env("GAME_DURATION_MINUTES", 40, 1, 240)
    raw_seconds = os.environ.get("GAME_DURATION_SECONDS", "").strip()
    if raw_seconds:
        try:
            duration_seconds = max(5, min(24 * 3600, int(raw_seconds)))
        except ValueError:
            duration_seconds = minutes * 60
    else:
        duration_seconds = minutes * 60

    database_path = os.environ.get("DATABASE_PATH", "").strip()
    if not database_path:
        database_path = str(BASE_DIR / "instance" / "escapeos.db")

    return {
        "SECRET_KEY": secret_key,
        "EPHEMERAL_SECRET": ephemeral_secret,
        # Autenticación administrativa: se admite hash (recomendado) o texto en entorno.
        "ADMIN_PASSWORD_HASH": os.environ.get("ADMIN_PASSWORD_HASH", "").strip(),
        "ADMIN_PASSWORD": os.environ.get("ADMIN_PASSWORD", ""),
        # Temporizador configurable de la partida.
        "GAME_DURATION_SECONDS": duration_seconds,
        "GAME_DURATION_MINUTES": minutes,
        "DATABASE_PATH": database_path,
        "APP_HOST": os.environ.get("APP_HOST", "127.0.0.1").strip() or "127.0.0.1",
        "APP_PORT": _int_env("APP_PORT", 8000, 1, 65535),
        "APP_DEBUG": os.environ.get("APP_DEBUG", "0").strip() == "1",
        # Sesiones
        "SESSION_COOKIE_NAME": "escapeos_session",
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SAMESITE": "Lax",
        "SESSION_COOKIE_SECURE": False,  # El despliegue es HTTP en la red local (puerto 80).
        "PERMANENT_SESSION_LIFETIME": timedelta(hours=12),
        "MAX_CONTENT_LENGTH": 16 * 1024,
        # Panel administrativo
        "ADMIN_SESSION_SECONDS": 2 * 60 * 60,
        "ADMIN_LOGIN_MAX_ATTEMPTS": 5,
        "ADMIN_LOGIN_WINDOW_SECONDS": 60,
        "RANKING_LIMIT": 10,
    }
