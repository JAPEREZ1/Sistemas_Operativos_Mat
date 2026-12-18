import csv
import io
import os
import re
import secrets
import sqlite3
import time
import unicodedata
from datetime import timedelta
from functools import wraps
from pathlib import Path

from flask import Flask, Response, abort, g, jsonify, redirect, render_template, request, session, url_for
from werkzeug.exceptions import HTTPException

from challenges import ROOMS, check_answer, public_room


def create_app(config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY"),
        CLAVE_ADMIN=os.environ.get("CLAVE_ADMIN"),
        DB_PATH=os.environ.get("DB_PATH", str(Path(__file__).parent / "data" / "juego.db")),
        DURACION_MIN=int(os.environ.get("DURACION_MIN", "40")),
        ANSWER_COOLDOWN=0.6,
        MAX_CONTENT_LENGTH=8192,
        SESSION_COOKIE_NAME="tuxito_escape",
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=False,  # La actividad exige HTTP dentro de la red local.
        PERMANENT_SESSION_LIFETIME=timedelta(days=7),
    )
    if config:
        app.config.update(config)
    if not app.config["SECRET_KEY"] or len(app.config["SECRET_KEY"]) < 32:
        raise RuntimeError("Configura SECRET_KEY con al menos 32 caracteres en el entorno.")
    if not app.config["CLAVE_ADMIN"]:
        raise RuntimeError("Configura CLAVE_ADMIN en el entorno; no se incluye una clave predeterminada.")
    if not 1 <= app.config["DURACION_MIN"] <= 180:
        raise RuntimeError("DURACION_MIN debe estar entre 1 y 180.")
    Path(app.config["DB_PATH"]).parent.mkdir(parents=True, exist_ok=True)

    def db():
        if "db" not in g:
            connection = sqlite3.connect(app.config["DB_PATH"], timeout=30)
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("PRAGMA busy_timeout=30000")
            g.db = connection
        return g.db

    @app.teardown_appcontext
    def close_db(_error):
        connection = g.pop("db", None)
        if connection is not None:
            connection.close()

    with app.app_context():
        db().execute("PRAGMA journal_mode=WAL")
        db().executescript("""
            CREATE TABLE IF NOT EXISTS games (
                id TEXT PRIMARY KEY, nickname TEXT NOT NULL, nickname_key TEXT UNIQUE NOT NULL,
                room INTEGER NOT NULL DEFAULT 0, errors INTEGER NOT NULL DEFAULT 0,
                hints INTEGER NOT NULL DEFAULT 0, score INTEGER NOT NULL DEFAULT 1000,
                started REAL NOT NULL, expires REAL NOT NULL, ended REAL,
                status TEXT NOT NULL DEFAULT 'playing', last_attempt REAL NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY, game_id TEXT NOT NULL REFERENCES games(id) ON DELETE CASCADE,
                room INTEGER NOT NULL, kind TEXT NOT NULL, answer TEXT, created REAL NOT NULL
            );
            CREATE UNIQUE INDEX IF NOT EXISTS one_hint ON events(game_id,room) WHERE kind='hint';
            CREATE TABLE IF NOT EXISTS login_attempts (ip TEXT NOT NULL, created REAL NOT NULL);
            CREATE INDEX IF NOT EXISTS login_window ON login_attempts(ip,created);
        """)
        db().commit()

    def csrf_token():
        if "csrf" not in session:
            session["csrf"] = secrets.token_urlsafe(32)
        return session["csrf"]

    def json_body():
        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            abort(400, description="La petición debe contener un objeto JSON.")
        return body

    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def protect_writes():
        if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
            supplied = request.headers.get("X-CSRF-Token") if request.is_json else request.form.get("csrf_token")
            expected = session.get("csrf")
            if not expected or not supplied or not secrets.compare_digest(supplied, expected):
                abort(403, description="Recarga la página e inténtalo de nuevo.")

    @app.after_request
    def headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
        if request.path.startswith(("/api/", "/admin")):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(HTTPException)
    def errors(error):
        if request.path.startswith("/api/"):
            return jsonify(error=error.description), error.code
        return render_template("error.html", message=error.description), error.code

    def expire(game, now):
        if game and game["status"] == "playing" and now >= game["expires"]:
            db().execute("UPDATE games SET status='expired', ended=expires WHERE id=? AND status='playing'", (game["id"],))
            game = db().execute("SELECT * FROM games WHERE id=?", (game["id"],)).fetchone()
        return game

    def current_game():
        game_id = session.get("game_id")
        if not game_id:
            return None
        return db().execute("SELECT * FROM games WHERE id=?", (game_id,)).fetchone()

    def state_payload(game, now=None):
        now = time.time() if now is None else now
        payload = {"csrf": csrf_token(), "duration_minutes": app.config["DURACION_MIN"], "total_rooms": len(ROOMS),
                   "rooms": [{"title": r["title"], "icon": r["icon"]} for r in ROOMS], "game": None}
        if game:
            hint = db().execute("SELECT 1 FROM events WHERE game_id=? AND room=? AND kind='hint'", (game["id"], game["room"])).fetchone()
            payload["game"] = {k: game[k] for k in ["nickname", "room", "errors", "hints", "score", "status"]}
            payload["game"].update(remaining_seconds=max(0, int(game["expires"] - now)),
                                   elapsed_seconds=int((game["ended"] or now) - game["started"]),
                                   hint_used=bool(hint), hint=ROOMS[game["room"]]["hint"] if hint and game["room"] < len(ROOMS) else None,
                                   challenge=public_room(game["room"]) if game["status"] == "playing" else None)
        return payload

    @app.get("/")
    def index():
        csrf_token()
        return render_template("index.html")

    @app.get("/api/health")
    def health():
        db().execute("SELECT 1").fetchone()
        return jsonify(ok=True)

    @app.get("/api/state")
    def get_state():
        game = expire(current_game(), time.time())
        db().commit()
        return jsonify(state_payload(game))

    @app.post("/api/start")
    def start():
        body = json_body()
        nickname = unicodedata.normalize("NFC", str(body.get("nickname", "")).strip())
        if not re.fullmatch(r"[\w -]{3,24}", nickname, re.UNICODE):
            abort(400, description="El apodo debe tener entre 3 y 24 letras, números, espacios, guiones o guiones bajos.")
        connection = db()
        connection.execute("BEGIN IMMEDIATE")
        existing = expire(current_game(), time.time())
        if existing:
            connection.commit()
            return jsonify(state_payload(existing))
        now = time.time()
        game_id = secrets.token_urlsafe(32)
        try:
            connection.execute("INSERT INTO games(id,nickname,nickname_key,started,expires) VALUES(?,?,?,?,?)",
                               (game_id, nickname, nickname.casefold(), now, now + app.config["DURACION_MIN"] * 60))
            connection.commit()
        except sqlite3.IntegrityError:
            connection.rollback()
            abort(409, description="Ese apodo ya está ocupado. Elige otro; si era tu partida, usa el mismo navegador.")
        session["game_id"] = game_id
        session.permanent = True
        return jsonify(state_payload(current_game())), 201

    def require_active_room():
        connection = db()
        connection.execute("BEGIN IMMEDIATE")
        game = expire(current_game(), time.time())
        if not game:
            connection.rollback()
            abort(401, description="Inicia una partida para jugar.")
        if game["status"] != "playing":
            connection.commit()
            abort(409, description="La partida terminó. Consulta tu resultado.")
        body = json_body()
        if type(body.get("room")) is not int or body["room"] != game["room"]:
            connection.rollback()
            abort(409, description="Esa sala está cerrada o ya fue superada. Actualiza la partida.")
        return game, body

    @app.post("/api/answer")
    def answer():
        game, body = require_active_room()
        value = str(body.get("answer", "")).strip()
        if not value or len(value) > 100:
            db().rollback()
            abort(400, description="Escribe una respuesta de hasta 100 caracteres.")
        now = time.time()
        if now - game["last_attempt"] < app.config["ANSWER_COOLDOWN"]:
            db().rollback()
            abort(429, description="Espera un momento antes de volver a intentar.")
        correct = check_answer(game["room"], value)
        if correct:
            next_room = game["room"] + 1
            won = next_room == len(ROOMS)
            db().execute("UPDATE games SET room=?, last_attempt=?, status=?, ended=? WHERE id=?",
                         (next_room, now, "won" if won else "playing", now if won else None, game["id"]))
        else:
            db().execute("UPDATE games SET errors=errors+1, score=MAX(0,score-10), last_attempt=? WHERE id=?", (now, game["id"]))
        db().execute("INSERT INTO events(game_id,room,kind,answer,created) VALUES(?,?,?,?,?)",
                     (game["id"], game["room"], "solved" if correct else "error", value, now))
        db().commit()
        return jsonify(correct=correct, message=ROOMS[game["room"]]["explanation"] if correct else "El candado sigue cerrado. Revisa tu respuesta o pide una pista.", **state_payload(current_game()))

    @app.post("/api/hint")
    def hint():
        game, _ = require_active_room()
        already = db().execute("SELECT 1 FROM events WHERE game_id=? AND room=? AND kind='hint'", (game["id"], game["room"])).fetchone()
        if not already:
            db().execute("INSERT INTO events(game_id,room,kind,created) VALUES(?,?,?,?)", (game["id"], game["room"], "hint", time.time()))
            db().execute("UPDATE games SET hints=hints+1, score=MAX(0,score-25) WHERE id=?", (game["id"],))
        db().commit()
        return jsonify(hint=ROOMS[game["room"]]["hint"], **state_payload(current_game()))

    @app.post("/api/leave")
    def leave():
        # Se conserva el resultado en el servidor. Solo se abandona esta sesión de jugador.
        session.pop("game_id", None)
        return jsonify(ok=True)

    def admin_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if session.get("admin_until", 0) < time.time():
                if request.method == "GET":
                    return redirect(url_for("admin"))
                abort(401, description="Vuelve a iniciar sesión como administrador.")
            return view(*args, **kwargs)
        return wrapped

    def ranking():
        rows = db().execute("""SELECT *, CASE WHEN status='playing' AND expires<=? THEN 'expired' ELSE status END AS current_status,
                            CAST(COALESCE(ended,MIN(?,expires))-started AS INTEGER) AS elapsed
                            FROM games ORDER BY CASE WHEN status='won' THEN 0 ELSE 1 END, score DESC, elapsed ASC, started ASC""", (time.time(), time.time())).fetchall()
        return rows

    @app.get("/admin")
    def admin():
        csrf_token()
        logged = session.get("admin_until", 0) >= time.time()
        return render_template("admin.html", logged=logged, games=ranking() if logged else [], error=None)

    @app.post("/admin/login")
    def admin_login():
        now = time.time()
        ip = request.remote_addr or "unknown"
        connection = db()
        connection.execute("BEGIN IMMEDIATE")
        connection.execute("DELETE FROM login_attempts WHERE created<?", (now - 60,))
        count = connection.execute("SELECT COUNT(*) FROM login_attempts WHERE ip=?", (ip,)).fetchone()[0]
        if count >= 5:
            connection.commit()
            abort(429, description="Demasiados intentos. Espera un minuto.")
        supplied = request.form.get("password", "")
        if not secrets.compare_digest(supplied.encode(), app.config["CLAVE_ADMIN"].encode()):
            connection.execute("INSERT INTO login_attempts(ip,created) VALUES(?,?)", (ip, now))
            connection.commit()
            return render_template("admin.html", logged=False, games=[], error="La clave no es correcta."), 401
        connection.execute("DELETE FROM login_attempts WHERE ip=?", (ip,))
        connection.commit()
        session["admin_until"] = now + 1800
        return redirect(url_for("admin"))

    @app.post("/admin/logout")
    def admin_logout():
        session.pop("admin_until", None)
        return redirect(url_for("admin"))

    @app.get("/admin/resultados.csv")
    @admin_required
    def export_csv():
        stream = io.StringIO(newline="")
        writer = csv.writer(stream)
        writer.writerow(["Apodo", "Estado", "Salas", "Errores", "Pistas", "Puntaje", "Segundos"])
        for row in ranking():
            nickname = row["nickname"]
            if nickname.startswith(("=", "+", "-", "@", "\t", "\r")):
                nickname = "'" + nickname
            writer.writerow([nickname, row["current_status"], row["room"], row["errors"], row["hints"], row["score"], row["elapsed"]])
        return Response("\ufeff" + stream.getvalue(), mimetype="text/csv; charset=utf-8", headers={"Content-Disposition": 'attachment; filename="resultados_tuxito.csv"'})

    @app.post("/admin/delete")
    @admin_required
    def delete_games():
        if request.form.get("confirm") != "BORRAR":
            abort(400, description="Escribe BORRAR para confirmar la eliminación.")
        game_id = request.form.get("game_id")
        if game_id == "ALL":
            db().execute("DELETE FROM games")
        elif game_id:
            db().execute("DELETE FROM games WHERE id=?", (game_id,))
        else:
            abort(400, description="Selecciona una partida.")
        db().commit()
        return redirect(url_for("admin"))

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "8000")), threaded=True)
