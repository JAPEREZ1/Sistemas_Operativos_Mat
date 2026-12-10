import os
import secrets
import sqlite3
from pathlib import Path

from flask import (
    Flask, abort, flash, g, redirect, render_template, request, session, url_for,
)

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ["SECRET_KEY"],
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    MAX_CONTENT_LENGTH=32_768,
)
ADMIN_USER = os.environ["ADMIN_USER"]
ADMIN_PASSWORD = os.environ["ADMIN_PASSWORD"]
DATA_DIR = Path(os.environ.get("DATA_DIR", "./datos"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
STATES = ("Disponible", "En uso", "Mantenimiento")


def database():
    if "db" not in g:
        g.db = sqlite3.connect(DATA_DIR / "data.db")
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_database(_error):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


with app.app_context(), database() as db:
    db.executescript("""
        CREATE TABLE IF NOT EXISTS categorias (
            id INTEGER PRIMARY KEY, nombre TEXT NOT NULL UNIQUE
        );
        CREATE TABLE IF NOT EXISTS equipos (
            id INTEGER PRIMARY KEY,
            nombre TEXT NOT NULL,
            categoria_id INTEGER NOT NULL REFERENCES categorias(id),
            estado TEXT NOT NULL CHECK (estado IN ('Disponible', 'En uso', 'Mantenimiento')),
            ubicacion TEXT NOT NULL
        );
        INSERT OR IGNORE INTO categorias (nombre)
        VALUES ('Cómputo'), ('Redes'), ('Periféricos'), ('Otros');
    """)


@app.context_processor
def template_context():
    return {"csrf_token": lambda: session.setdefault("csrf", secrets.token_urlsafe(32))}


@app.before_request
def check_post():
    if request.method == "POST":
        token = session.get("csrf", "")
        supplied = request.form.get("csrf", "")
        if not token or not secrets.compare_digest(token.encode(), supplied.encode()):
            abort(400)
        if request.endpoint != "login" and "admin" not in session:
            abort(403)


@app.get("/")
def index():
    selected = request.args.get("estado", "")
    query = """SELECT equipos.*, categorias.nombre AS categoria FROM equipos
               JOIN categorias ON categorias.id = equipos.categoria_id"""
    equipment = database().execute(
        query + " WHERE estado = ? ORDER BY equipos.id DESC", (selected,)
    ).fetchall() if selected in STATES else database().execute(
        query + " ORDER BY equipos.id DESC"
    ).fetchall()
    return render_template("index.html", equipment=equipment, states=STATES, selected=selected)


@app.get("/api/health")
def health():
    try:
        database().execute("SELECT id FROM equipos LIMIT 1").fetchone()
    except sqlite3.Error:
        app.logger.exception("No se pudo leer la base de datos")
        return {"ok": False}, 503
    return {"ok": True}


@app.route("/ingresar", methods=("GET", "POST"))
def login():
    if request.method == "POST":
        username = request.form.get("usuario", "").strip()
        password = request.form.get("contrasena", "")
        password_ok = secrets.compare_digest(password.encode(), ADMIN_PASSWORD.encode())
        if username == ADMIN_USER and password_ok:
            session.clear()
            session["admin"] = ADMIN_USER
            return redirect(url_for("index"))
        flash("Revisa el usuario y la contraseña.", "error")
        return render_template("login.html", username=username), 401
    return render_template("login.html", username="")


@app.post("/salir")
def logout():
    session.clear()
    return redirect(url_for("index"))


def get_equipment(equipment_id):
    equipment = database().execute(
        "SELECT * FROM equipos WHERE id = ?", (equipment_id,)
    ).fetchone()
    if equipment is None:
        abort(404)
    return dict(equipment)


@app.route("/equipos/nuevo", methods=("GET", "POST"))
@app.route("/equipos/<int:equipment_id>/editar", methods=("GET", "POST"))
def equipment_form(equipment_id=None):
    if "admin" not in session:
        return redirect(url_for("login"))
    row = get_equipment(equipment_id) if equipment_id is not None else {}
    db = database()
    categories = db.execute("SELECT * FROM categorias ORDER BY nombre").fetchall()
    if request.method == "POST":
        row = {
            "nombre": request.form.get("nombre", "").strip(),
            "categoria_id": request.form.get("categoria_id", type=int),
            "estado": request.form.get("estado", ""),
            "ubicacion": request.form.get("ubicacion", "").strip(),
        }
        valid = (
            1 <= len(row["nombre"]) <= 80
            and 1 <= len(row["ubicacion"]) <= 80
            and row["categoria_id"] in {category["id"] for category in categories}
            and row["estado"] in STATES
        )
        if not valid:
            flash("Completa todos los campos con valores válidos.", "error")
            return render_template("equipment.html", row=row, categories=categories,
                                   states=STATES, editing=equipment_id is not None), 400
        values = tuple(row[key] for key in ("nombre", "categoria_id", "estado", "ubicacion"))
        with db:
            if equipment_id is None:
                db.execute("INSERT INTO equipos (nombre, categoria_id, estado, ubicacion) "
                           "VALUES (?, ?, ?, ?)", values)
                flash("Equipo agregado.", "success")
            else:
                updated = db.execute("UPDATE equipos SET nombre = ?, categoria_id = ?, "
                                     "estado = ?, ubicacion = ? WHERE id = ?", (*values, equipment_id))
                if not updated.rowcount:
                    abort(404)
                flash("Equipo actualizado.", "success")
        return redirect(url_for("index"))
    return render_template("equipment.html", row=row, categories=categories,
                           states=STATES, editing=equipment_id is not None)


@app.post("/equipos/<int:equipment_id>/eliminar")
def delete_equipment(equipment_id):
    with database() as db:
        deleted = db.execute("DELETE FROM equipos WHERE id = ?", (equipment_id,))
        if not deleted.rowcount:
            abort(404)
    flash("Equipo eliminado.", "success")
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
