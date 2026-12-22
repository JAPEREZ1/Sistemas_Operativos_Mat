"""Autenticación administrativa, protección CSRF y límite de intentos."""
import hmac
import secrets
import threading
import time
from functools import wraps

from flask import current_app, jsonify, request, session
from werkzeug.security import check_password_hash

from services.errors import GameError

_attempts = {}
_attempts_lock = threading.Lock()

ADMIN_SESSION_KEYS = ("admin", "admin_csrf", "admin_since")


# --------------------------------------------------------------------------
# Límite de intentos en memoria (por IP y acción)
# --------------------------------------------------------------------------
def rate_limit_allow(key, limit, window_seconds):
    now = time.monotonic()
    with _attempts_lock:
        recent = [t for t in _attempts.get(key, []) if now - t < window_seconds]
        if len(recent) >= limit:
            _attempts[key] = recent
            return False
        recent.append(now)
        _attempts[key] = recent
    return True


def rate_limit_reset(key):
    with _attempts_lock:
        _attempts.pop(key, None)


# --------------------------------------------------------------------------
# Contraseña administrativa (desde variables de entorno)
# --------------------------------------------------------------------------
def admin_configured(config):
    return bool(config.get("ADMIN_PASSWORD_HASH") or config.get("ADMIN_PASSWORD"))


def verify_admin_password(password, config):
    if not isinstance(password, str) or not password or len(password) > 256:
        return False
    password_hash = config.get("ADMIN_PASSWORD_HASH")
    if password_hash:
        try:
            return check_password_hash(password_hash, password)
        except ValueError:
            return False
    plain = config.get("ADMIN_PASSWORD")
    if plain:
        return hmac.compare_digest(password.encode("utf-8"), plain.encode("utf-8"))
    return False


# --------------------------------------------------------------------------
# Sesión administrativa
# --------------------------------------------------------------------------
def is_admin():
    if session.get("admin") is not True:
        return False
    since = session.get("admin_since")
    if not isinstance(since, (int, float)):
        return False
    if time.time() - since > current_app.config["ADMIN_SESSION_SECONDS"]:
        for key in ADMIN_SESSION_KEYS:
            session.pop(key, None)
        return False
    return True


def admin_login_session():
    session["admin"] = True
    session["admin_since"] = time.time()
    session["admin_csrf"] = secrets.token_urlsafe(32)
    session.permanent = True
    return session["admin_csrf"]


def admin_logout_session():
    for key in ADMIN_SESSION_KEYS:
        session.pop(key, None)


def csrf_token_valid():
    expected = session.get("admin_csrf") or ""
    provided = request.headers.get("X-CSRF-Token") or ""
    if not expected or not provided:
        return False
    return hmac.compare_digest(str(expected), str(provided))


def admin_required(view):
    """Protege rutas administrativas. Exige sesión y CSRF en métodos de escritura."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not is_admin():
            return jsonify(error="Se requiere sesión de administrador.", code="unauthorized"), 401
        if request.method in ("POST", "PUT", "PATCH", "DELETE") and not csrf_token_valid():
            return jsonify(error="Token de seguridad inválido. Recarga el panel e inténtalo de nuevo.", code="csrf"), 403
        return view(*args, **kwargs)

    return wrapper


def require_json_body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise GameError(400, "Solicitud no válida: se esperaba un objeto JSON.")
    return data
