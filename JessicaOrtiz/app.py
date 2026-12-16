"""Sistema web de gestión de inventario - Jessica Ortiz.

Aplicación Flask con base de datos SQLite.
Los datos se guardan en la carpeta indicada por la variable de entorno DATA_DIR.
Las credenciales del administrador se leen de ADMIN_USER y ADMIN_PASSWORD.
"""

import math
import os
import re
import secrets
import sqlite3
from pathlib import Path

from flask import (
    Flask,
    abort,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("DATA_DIR", str(BASE_DIR / "datos")))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "inventario.db"

ADMIN_NAME = "Jessica Ortiz"
ADMIN_USER = os.environ.get("ADMIN_USER", "admin")
# La contraseña nunca se escribe en el código: se lee de la variable de entorno.
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")

CODIGO_RE = re.compile(r"^[A-Z0-9][A-Z0-9_-]*$")


def _load_secret_key():
    """Usa SECRET_KEY del entorno o una clave persistente guardada en DATA_DIR."""
    env_key = os.environ.get("SECRET_KEY")
    if env_key:
        return env_key
    key_file = DATA_DIR / ".secret_key"
    try:
        if key_file.exists():
            stored = key_file.read_text(encoding="utf-8").strip()
            if stored:
                return stored
        key = secrets.token_hex(32)
        key_file.write_text(key, encoding="utf-8")
        try:
            os.chmod(key_file, 0o600)
        except OSError:
            pass
        return key
    except OSError:
        # Último recurso: clave aleatoria por proceso.
        return secrets.token_hex(32)


app = Flask(__name__)
app.config.update(
    SECRET_KEY=_load_secret_key(),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    MAX_CONTENT_LENGTH=64 * 1024,
)


# ---------------------------------------------------------------------------
# Base de datos
# ---------------------------------------------------------------------------

def database():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH, timeout=10)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_database(_error):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def init_db():
    connection = sqlite3.connect(DB_PATH, timeout=10)
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS categorias (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL UNIQUE,
                descripcion TEXT NOT NULL DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS productos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                codigo TEXT NOT NULL COLLATE NOCASE UNIQUE,
                nombre TEXT NOT NULL,
                descripcion TEXT NOT NULL DEFAULT '',
                categoria_id INTEGER NOT NULL,
                precio REAL NOT NULL CHECK (precio >= 0),
                stock INTEGER NOT NULL CHECK (stock >= 0),
                stock_minimo INTEGER NOT NULL DEFAULT 0 CHECK (stock_minimo >= 0),
                creado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                actualizado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (categoria_id) REFERENCES categorias (id)
                    ON UPDATE CASCADE ON DELETE RESTRICT
            );

            CREATE INDEX IF NOT EXISTS idx_productos_categoria
                ON productos (categoria_id);
            CREATE INDEX IF NOT EXISTS idx_productos_nombre
                ON productos (nombre);

            INSERT OR IGNORE INTO categorias (nombre, descripcion) VALUES
                ('Abarrotes', 'Alimentos y productos de consumo diario'),
                ('Bebidas', 'Bebidas frías y calientes'),
                ('Limpieza', 'Artículos de aseo para el hogar'),
                ('Papelería', 'Útiles escolares y de oficina'),
                ('Electrónica', 'Accesorios y equipos electrónicos');
            """
        )
        connection.commit()
    finally:
        connection.close()


init_db()


# ---------------------------------------------------------------------------
# Seguridad: CSRF, sesión y contexto de plantillas
# ---------------------------------------------------------------------------

def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


@app.template_filter("moneda")
def moneda(valor):
    """Formatea un número como moneda: 1.234,56"""
    try:
        numero = float(valor or 0)
    except (TypeError, ValueError):
        numero = 0.0
    return f"{numero:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


@app.context_processor
def template_context():
    return {
        "csrf_token": csrf_token,
        "admin_name": ADMIN_NAME,
        "admin_logged": "admin" in session,
    }


@app.before_request
def protect_requests():
    if request.method == "POST":
        expected = session.get("csrf", "")
        supplied = request.form.get("csrf", "")
        if not expected or not secrets.compare_digest(
            expected.encode("utf-8"), supplied.encode("utf-8")
        ):
            abort(400)
    if request.endpoint in ("static", "health", "login"):
        return None
    if "admin" not in session:
        if request.method == "GET":
            return redirect(url_for("login"))
        abort(403)
    return None


# ---------------------------------------------------------------------------
# Rutas principales
# ---------------------------------------------------------------------------

@app.get("/")
def index():
    return redirect(url_for("productos"))


@app.get("/api/health")
def health():
    try:
        database().execute("SELECT 1").fetchone()
    except sqlite3.Error:
        app.logger.exception("No se pudo consultar la base de datos")
        return {"ok": False}, 503
    return {"ok": True}


@app.route("/login", methods=("GET", "POST"))
def login():
    next_url = request.args.get("next", "")
    if "admin" in session:
        return redirect(url_for("productos"))

    if request.method == "POST":
        username = request.form.get("usuario", "").strip()
        password = request.form.get("contrasena", "")
        if not ADMIN_PASSWORD:
            flash(
                "El servidor no tiene configurada la contraseña del administrador (ADMIN_PASSWORD).",
                "error",
            )
            return render_template("login.html", usuario=username), 503
        user_ok = secrets.compare_digest(
            username.encode("utf-8"), ADMIN_USER.encode("utf-8")
        )
        password_ok = secrets.compare_digest(
            password.encode("utf-8"), ADMIN_PASSWORD.encode("utf-8")
        )
        if user_ok and password_ok:
            session.clear()
            session["admin"] = ADMIN_USER
            session["csrf"] = secrets.token_urlsafe(32)
            flash(f"Bienvenida, {ADMIN_NAME}. Sesión iniciada correctamente.", "success")
            if next_url.startswith("/") and not next_url.startswith("//"):
                return redirect(next_url)
            return redirect(url_for("productos"))
        flash("Usuario o contraseña incorrectos. Verifica tus datos.", "error")
        return render_template("login.html", usuario=username), 401

    return render_template("login.html", usuario="")


@app.post("/logout")
def logout():
    session.clear()
    flash("Sesión cerrada correctamente.", "success")
    return redirect(url_for("login"))


def _categorias(db):
    return db.execute("SELECT id, nombre, descripcion FROM categorias ORDER BY nombre").fetchall()


@app.get("/productos")
def productos():
    db = database()
    q = request.args.get("q", "").strip()
    categoria = request.args.get("categoria", "").strip()
    filtro_stock = request.args.get("stock", "").strip()

    conditions = []
    params = []

    if q:
        like = f"%{q}%"
        conditions.append(
            "(p.codigo LIKE ? OR p.nombre LIKE ? OR p.descripcion LIKE ?)"
        )
        params.extend([like, like, like])

    categorias = _categorias(db)
    cat_ids = {str(row["id"]) for row in categorias}
    if categoria in cat_ids:
        conditions.append("p.categoria_id = ?")
        params.append(int(categoria))
    else:
        categoria = ""

    if filtro_stock == "bajo":
        conditions.append("p.stock <= p.stock_minimo")
    elif filtro_stock == "agotado":
        conditions.append("p.stock = 0")
    else:
        filtro_stock = ""

    where = ("WHERE " + " AND ".join(conditions)) if conditions else ""
    filas = db.execute(
        f"""
        SELECT p.*, c.nombre AS categoria_nombre
        FROM productos p
        JOIN categorias c ON c.id = p.categoria_id
        {where}
        ORDER BY p.nombre COLLATE NOCASE ASC, p.id ASC
        """,
        params,
    ).fetchall()

    resumen = db.execute(
        """
        SELECT
            COUNT(*) AS total_productos,
            COALESCE(SUM(stock), 0) AS total_unidades,
            COALESCE(SUM(precio * stock), 0) AS valor_inventario,
            COALESCE(SUM(CASE WHEN stock <= stock_minimo THEN 1 ELSE 0 END), 0) AS stock_bajo
        FROM productos
        """
    ).fetchone()

    return render_template(
        "productos.html",
        productos=filas,
        categorias=categorias,
        filtros={"q": q, "categoria": categoria, "stock": filtro_stock},
        resumen=resumen,
        total_categorias=len(categorias),
    )


def _validar_producto(form, db, producto_id=None):
    """Valida los datos del formulario. Devuelve (valores, errores, datos_limpios)."""
    valores = {
        "codigo": form.get("codigo", "").strip().upper(),
        "nombre": form.get("nombre", "").strip(),
        "descripcion": form.get("descripcion", "").strip(),
        "categoria_id": form.get("categoria_id", "").strip(),
        "precio": form.get("precio", "").strip().replace(",", "."),
        "stock": form.get("stock", "").strip(),
        "stock_minimo": form.get("stock_minimo", "").strip(),
    }
    errores = []

    codigo = valores["codigo"]
    if not (2 <= len(codigo) <= 20) or not CODIGO_RE.match(codigo):
        errores.append(
            "El código debe tener entre 2 y 20 caracteres y usar solo letras, números, guion o guion bajo."
        )

    nombre = valores["nombre"]
    if not (2 <= len(nombre) <= 80):
        errores.append("El nombre debe tener entre 2 y 80 caracteres.")

    descripcion = valores["descripcion"]
    if len(descripcion) > 300:
        errores.append("La descripción no puede superar los 300 caracteres.")

    categoria_id = None
    if valores["categoria_id"].isdigit():
        categoria_id = int(valores["categoria_id"])
    categorias_validas = {
        row["id"] for row in db.execute("SELECT id FROM categorias")
    }
    if categoria_id not in categorias_validas:
        errores.append("Selecciona una categoría válida.")

    precio = None
    try:
        precio = float(valores["precio"])
    except ValueError:
        errores.append("El precio debe ser un número válido, por ejemplo 12.50.")
    else:
        if not math.isfinite(precio) or precio < 0 or precio > 1_000_000:
            errores.append("El precio debe estar entre 0 y 1 000 000.")
            precio = None

    stock = None
    if re.fullmatch(r"\d{1,7}", valores["stock"]):
        stock = int(valores["stock"])
    if stock is None or stock > 1_000_000:
        errores.append("El stock debe ser un número entero entre 0 y 1 000 000.")
        stock = None

    stock_minimo = None
    if re.fullmatch(r"\d{1,7}", valores["stock_minimo"]):
        stock_minimo = int(valores["stock_minimo"])
    if stock_minimo is None or stock_minimo > 1_000_000:
        errores.append(
            "El stock mínimo debe ser un número entero entre 0 y 1 000 000."
        )
        stock_minimo = None

    if codigo and 2 <= len(codigo) <= 20 and CODIGO_RE.match(codigo):
        if producto_id is None:
            duplicado = db.execute(
                "SELECT id FROM productos WHERE codigo = ?", (codigo,)
            ).fetchone()
        else:
            duplicado = db.execute(
                "SELECT id FROM productos WHERE codigo = ? AND id != ?",
                (codigo, producto_id),
            ).fetchone()
        if duplicado is not None:
            errores.append(f"Ya existe un producto con el código «{codigo}».")

    datos = {
        "codigo": codigo,
        "nombre": nombre,
        "descripcion": descripcion,
        "categoria_id": categoria_id,
        "precio": precio,
        "stock": stock,
        "stock_minimo": stock_minimo,
    }
    return valores, errores, datos


@app.route("/productos/nuevo", methods=("GET", "POST"))
def nuevo_producto():
    db = database()
    categorias = _categorias(db)

    if request.method == "POST":
        valores, errores, datos = _validar_producto(request.form, db)
        if errores:
            for error in errores:
                flash(error, "error")
            return (
                render_template(
                    "producto_form.html",
                    valores=valores,
                    categorias=categorias,
                    modo="crear",
                    producto=None,
                ),
                400,
            )
        try:
            with db:
                db.execute(
                    """
                    INSERT INTO productos
                        (codigo, nombre, descripcion, categoria_id, precio, stock, stock_minimo)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        datos["codigo"],
                        datos["nombre"],
                        datos["descripcion"],
                        datos["categoria_id"],
                        datos["precio"],
                        datos["stock"],
                        datos["stock_minimo"],
                    ),
                )
        except sqlite3.IntegrityError:
            flash(f"Ya existe un producto con el código «{datos['codigo']}».", "error")
            return (
                render_template(
                    "producto_form.html",
                    valores=valores,
                    categorias=categorias,
                    modo="crear",
                    producto=None,
                ),
                409,
            )
        flash(f"Producto «{datos['nombre']}» registrado correctamente.", "success")
        return redirect(url_for("productos"))

    valores = {
        "codigo": "",
        "nombre": "",
        "descripcion": "",
        "categoria_id": "",
        "precio": "",
        "stock": "",
        "stock_minimo": "1",
    }
    return render_template(
        "producto_form.html",
        valores=valores,
        categorias=categorias,
        modo="crear",
        producto=None,
    )


def _obtener_producto(db, producto_id):
    producto = db.execute(
        "SELECT * FROM productos WHERE id = ?", (producto_id,)
    ).fetchone()
    if producto is None:
        abort(404)
    return producto


@app.route("/productos/<int:producto_id>/editar", methods=("GET", "POST"))
def editar_producto(producto_id):
    db = database()
    producto = _obtener_producto(db, producto_id)
    categorias = _categorias(db)

    if request.method == "POST":
        valores, errores, datos = _validar_producto(request.form, db, producto_id)
        if errores:
            for error in errores:
                flash(error, "error")
            return (
                render_template(
                    "producto_form.html",
                    valores=valores,
                    categorias=categorias,
                    modo="editar",
                    producto=producto,
                ),
                400,
            )
        try:
            with db:
                db.execute(
                    """
                    UPDATE productos
                    SET codigo = ?, nombre = ?, descripcion = ?, categoria_id = ?,
                        precio = ?, stock = ?, stock_minimo = ?,
                        actualizado_en = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (
                        datos["codigo"],
                        datos["nombre"],
                        datos["descripcion"],
                        datos["categoria_id"],
                        datos["precio"],
                        datos["stock"],
                        datos["stock_minimo"],
                        producto_id,
                    ),
                )
        except sqlite3.IntegrityError:
            flash(f"Ya existe otro producto con el código «{datos['codigo']}».", "error")
            return (
                render_template(
                    "producto_form.html",
                    valores=valores,
                    categorias=categorias,
                    modo="editar",
                    producto=producto,
                ),
                409,
            )
        flash(f"Producto «{datos['nombre']}» actualizado correctamente.", "success")
        return redirect(url_for("productos"))

    valores = {
        "codigo": producto["codigo"],
        "nombre": producto["nombre"],
        "descripcion": producto["descripcion"],
        "categoria_id": str(producto["categoria_id"]),
        "precio": f"{producto['precio']:.2f}",
        "stock": str(producto["stock"]),
        "stock_minimo": str(producto["stock_minimo"]),
    }
    return render_template(
        "producto_form.html",
        valores=valores,
        categorias=categorias,
        modo="editar",
        producto=producto,
    )


@app.post("/productos/<int:producto_id>/eliminar")
def eliminar_producto(producto_id):
    db = database()
    producto = _obtener_producto(db, producto_id)
    with db:
        db.execute("DELETE FROM productos WHERE id = ?", (producto_id,))
    flash(f"Producto «{producto['nombre']}» eliminado correctamente.", "success")
    return redirect(url_for("productos"))


# ---------------------------------------------------------------------------
# Manejo de errores
# ---------------------------------------------------------------------------

@app.errorhandler(400)
def error_400(_error):
    return (
        render_template(
            "error.html",
            codigo=400,
            titulo="Solicitud inválida",
            mensaje="La solicitud no es válida o el token de seguridad expiró. Vuelve a intentarlo.",
        ),
        400,
    )


@app.errorhandler(403)
def error_403(_error):
    return (
        render_template(
            "error.html",
            codigo=403,
            titulo="Acceso denegado",
            mensaje="No tienes permiso para realizar esta acción. Inicia sesión como administrador.",
        ),
        403,
    )


@app.errorhandler(404)
def error_404(_error):
    return (
        render_template(
            "error.html",
            codigo=404,
            titulo="Página no encontrada",
            mensaje="El recurso que buscas no existe o fue eliminado.",
        ),
        404,
    )


@app.errorhandler(405)
def error_405(_error):
    return (
        render_template(
            "error.html",
            codigo=405,
            titulo="Método no permitido",
            mensaje="La acción solicitada no está permitida en esta dirección.",
        ),
        405,
    )


@app.errorhandler(500)
def error_500(_error):
    return (
        render_template(
            "error.html",
            codigo=500,
            titulo="Error del servidor",
            mensaje="Ocurrió un problema inesperado. Inténtalo de nuevo en unos momentos.",
        ),
        500,
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
