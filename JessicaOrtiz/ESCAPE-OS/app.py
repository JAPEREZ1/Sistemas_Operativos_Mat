"""ESCAPE OS: El desafío del sistema — aplicación Flask.

Rutas de páginas, API del juego y API del panel administrativo.
Toda la validación de respuestas y de permisos ocurre en el servidor.
"""
from datetime import datetime, timezone

from flask import Flask, Response, g, jsonify, render_template, request, session
from werkzeug.middleware.proxy_fix import ProxyFix

from config import build_config
from database import get_db
from database import init_app as init_database
from services import admin_service, game_service, security
from services.errors import GameError

CSP_POLICY = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; "
    "font-src 'self'; "
    "connect-src 'self'; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "form-action 'self'; "
    "frame-ancestors 'none'"
)


def create_app(config_overrides=None):
    app = Flask(__name__)
    app.config.from_mapping(build_config())
    if config_overrides:
        app.config.update(config_overrides)
    app.json.ensure_ascii = False

    # Detrás de Nginx (127.0.0.1) se confía en una cabecera X-Forwarded-For para
    # obtener la IP real del jugador (límite de intentos por IP). En local no
    # cambia nada si la cabecera no existe.
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)

    init_database(app)

    if app.config.get("EPHEMERAL_SECRET"):
        app.logger.warning(
            "SECRET_KEY no está definida: se usa una clave temporal. "
            "Define SECRET_KEY en el entorno o en el archivo .env."
        )

    # ------------------------------------------------------------------
    # Utilidades internas
    # ------------------------------------------------------------------
    def clear_player_session():
        session.pop("player_token", None)
        session.pop("game_id", None)

    def session_game():
        token = session.get("player_token")
        game_id = session.get("game_id")
        conn = get_db()
        loaded = None
        if token and game_id is not None:
            loaded = game_service.load_session_game(conn, token, game_id)
        if loaded is None:
            if token is not None or game_id is not None:
                clear_player_session()
            raise GameError(401, "No hay una partida activa. Vuelve al inicio para empezar.", code="no_session")
        return loaded

    # ------------------------------------------------------------------
    # Páginas
    # ------------------------------------------------------------------
    @app.get("/")
    def page_index():
        return render_template("index.html")

    @app.get("/jugar")
    def page_game():
        return render_template("game.html")

    @app.get("/victoria")
    def page_victory():
        return render_template("victory.html")

    @app.get("/admin")
    def page_admin():
        return render_template("admin.html")

    # ------------------------------------------------------------------
    # API del juego
    # ------------------------------------------------------------------
    @app.post("/api/players/start")
    def api_start_game():
        data = security.require_json_body()
        ip = request.remote_addr or "unknown"
        if not security.rate_limit_allow(f"start:{ip}", 30, 60):
            raise GameError(429, "Demasiadas partidas desde esta conexión. Espera un momento.", code="rate_limited")
        conn = get_db()
        result = game_service.start_game(conn, data.get("nickname"), app.config["GAME_DURATION_SECONDS"])
        clear_player_session()
        session["player_token"] = result["token"]
        session["game_id"] = result["game_id"]
        session.permanent = True
        player, game = game_service.load_session_game(conn, result["token"], result["game_id"])
        return jsonify(game_service.build_state(conn, player, game)), 201

    @app.get("/api/game/state")
    def api_game_state():
        player, game = session_game()
        return jsonify(game_service.build_state(get_db(), player, game))

    @app.get("/api/game/summary")
    def api_game_summary():
        """Resumen ligero de la partida de la sesión (siempre 200; útil para la portada)."""
        token = session.get("player_token")
        game_id = session.get("game_id")
        conn = get_db()
        loaded = None
        if token and game_id is not None:
            loaded = game_service.load_session_game(conn, token, game_id)
        if loaded is None:
            if token is not None or game_id is not None:
                clear_player_session()
            return jsonify({"has_game": False})
        player, game = loaded
        state = game_service.build_state(conn, player, game)
        return jsonify(
            {
                "has_game": True,
                "status": state["game"]["status"],
                "rooms_solved": state["game"]["rooms_solved"],
                "total_rooms": state["game"]["total_rooms"],
                "remaining_seconds": state["remaining_seconds"],
                "next_room_id": state["game"]["next_room_id"],
            }
        )

    @app.post("/api/game/answer")
    def api_game_answer():
        data = security.require_json_body()
        player, game = session_game()
        result = game_service.submit_answer(
            get_db(),
            player,
            game,
            data.get("room_id"),
            data.get("answer"),
            app.config["GAME_DURATION_SECONDS"],
        )
        return jsonify(result)

    @app.post("/api/game/hint")
    def api_game_hint():
        data = security.require_json_body()
        player, game = session_game()
        result = game_service.use_hint(get_db(), player, game, data.get("room_id"))
        return jsonify(result)

    @app.post("/api/game/restart")
    def api_game_restart():
        player, game = session_game()
        conn = get_db()
        new_game_id = game_service.restart_game(conn, player, game, app.config["GAME_DURATION_SECONDS"])
        session["game_id"] = new_game_id
        player, new_game = game_service.load_session_game(conn, session.get("player_token"), new_game_id)
        return jsonify(game_service.build_state(conn, player, new_game))

    @app.get("/api/ranking")
    def api_ranking():
        limit = min(50, max(1, int(app.config["RANKING_LIMIT"])))
        return jsonify({"ranking": game_service.get_ranking(get_db(), limit)})

    # ------------------------------------------------------------------
    # API del panel administrativo
    # ------------------------------------------------------------------
    @app.post("/api/admin/login")
    def api_admin_login():
        data = security.require_json_body()
        ip = request.remote_addr or "unknown"
        limit_key = f"admin-login:{ip}"
        if not security.rate_limit_allow(
            limit_key,
            app.config["ADMIN_LOGIN_MAX_ATTEMPTS"],
            app.config["ADMIN_LOGIN_WINDOW_SECONDS"],
        ):
            raise GameError(
                429,
                "Demasiados intentos fallidos. Espera un minuto antes de volver a intentarlo.",
                code="rate_limited",
            )
        if not security.admin_configured(app.config):
            raise GameError(
                503,
                "La contraseña administrativa no está configurada en el servidor.",
                code="admin_disabled",
            )
        if not security.verify_admin_password(data.get("password"), app.config):
            raise GameError(401, "Contraseña incorrecta.", code="bad_credentials")
        security.rate_limit_reset(limit_key)
        csrf = security.admin_login_session()
        return jsonify({"authenticated": True, "csrf_token": csrf, "admin_configured": True})

    @app.post("/api/admin/logout")
    @security.admin_required
    def api_admin_logout():
        security.admin_logout_session()
        return jsonify({"authenticated": False})

    @app.get("/api/admin/session")
    def api_admin_session():
        authenticated = security.is_admin()
        return jsonify(
            {
                "authenticated": authenticated,
                "admin_configured": security.admin_configured(app.config),
                "csrf_token": session.get("admin_csrf") if authenticated else None,
            }
        )

    @app.get("/api/admin/overview")
    @security.admin_required
    def api_admin_overview():
        return jsonify(admin_service.build_overview(get_db()))

    @app.delete("/api/admin/games/<int:game_id>")
    @security.admin_required
    def api_admin_delete_game(game_id):
        deleted = admin_service.delete_game(get_db(), game_id)
        if not deleted:
            raise GameError(404, "La partida no existe.", code="not_found")
        return jsonify({"deleted": True, "game_id": game_id})

    @app.get("/api/admin/export.csv")
    @security.admin_required
    def api_admin_export_csv():
        content, rows = admin_service.build_csv(get_db())
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        filename = f"escape-os-resultados-{stamp}.csv"
        response = Response(content, headers=admin_service.csv_download_headers(filename))
        response.headers["X-Export-Rows"] = str(rows)
        return response

    # ------------------------------------------------------------------
    # Manejo de errores
    # ------------------------------------------------------------------
    @app.errorhandler(GameError)
    def handle_game_error(err):
        return jsonify(error=err.message, code=err.code), err.status

    @app.errorhandler(400)
    def handle_bad_request(_err):
        if request.path.startswith("/api/"):
            return jsonify(error="Solicitud no válida.", code="bad_request"), 400
        return "Solicitud no válida.", 400

    @app.errorhandler(404)
    def handle_not_found(_err):
        if request.path.startswith("/api/"):
            return jsonify(error="Recurso no encontrado.", code="not_found"), 404
        return "Página no encontrada.", 404

    @app.errorhandler(405)
    def handle_method_not_allowed(_err):
        if request.path.startswith("/api/"):
            return jsonify(error="Método no permitido.", code="method_not_allowed"), 405
        return "Método no permitido.", 405

    @app.errorhandler(413)
    def handle_too_large(_err):
        if request.path.startswith("/api/"):
            return jsonify(error="La solicitud es demasiado grande.", code="too_large"), 413
        return "La solicitud es demasiado grande.", 413

    @app.errorhandler(500)
    def handle_server_error(_err):
        if "db" in g:
            try:
                g.db.rollback()
            except Exception:
                pass
        if request.path.startswith("/api/"):
            return jsonify(error="Error interno del servidor.", code="server_error"), 500
        return "Error interno del servidor.", 500

    # ------------------------------------------------------------------
    # Cabeceras de seguridad
    # ------------------------------------------------------------------
    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "same-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        if not request.path.startswith("/static/"):
            response.headers.setdefault("Content-Security-Policy", CSP_POLICY)
            if response.mimetype in ("text/html", "application/json", "text/csv"):
                response.headers.setdefault("Cache-Control", "no-store")
        return response

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(
        host=application.config["APP_HOST"],
        port=application.config["APP_PORT"],
        debug=application.config["APP_DEBUG"],
    )
