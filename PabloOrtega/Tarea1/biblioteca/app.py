"""Estante: biblioteca con Flask y datos persistentes en SQLite."""
from datetime import datetime, timedelta
from functools import wraps
import os
from pathlib import Path
import re
import secrets
import sqlite3

from dotenv import load_dotenv
from flask import Flask, abort, flash, g, jsonify, redirect, render_template, request, session, url_for
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import check_password_hash, generate_password_hash

load_dotenv(Path(__file__).with_name('.env'))
DATA_DIR = Path(os.environ.get('DATA_DIR', 'instance')).expanduser().resolve()
ADMIN_USER = os.environ.get('ADMIN_USER', 'admin').strip()
ADMIN_PASSWORD = os.environ.get('ADMIN_PASSWORD')
SECRET_KEY = os.environ.get('SECRET_KEY')
if not ADMIN_PASSWORD or len(ADMIN_PASSWORD) < 12:
    raise RuntimeError('Define ADMIN_PASSWORD con al menos doce caracteres en el entorno.')
if not SECRET_KEY or len(SECRET_KEY) < 32:
    raise RuntimeError('Define una SECRET_KEY aleatoria de al menos 32 caracteres en el entorno.')
ADMIN_HASH = generate_password_hash(ADMIN_PASSWORD)
DB_PATH = DATA_DIR / 'data.db'
ESTADOS = {'disponible': 'Disponible', 'prestado': 'Prestado', 'reservado': 'Reservado'}

app = Flask(__name__)
app.config.update(
    SECRET_KEY=SECRET_KEY,
    MAX_CONTENT_LENGTH=128 * 1024,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',
    PERMANENT_SESSION_LIFETIME=timedelta(hours=2),
)
# Gunicorn solo escucha en localhost; nginx proporciona este encabezado.
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1)


def connect_db():
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute('PRAGMA foreign_keys = ON')
    connection.execute('PRAGMA busy_timeout = 10000')
    return connection


def initialize_db():
    DATA_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
    first_database = not DB_PATH.exists()
    with connect_db() as connection:
        connection.execute('PRAGMA journal_mode = WAL')
        connection.executescript('''
            CREATE TABLE IF NOT EXISTS categorias (
                id INTEGER PRIMARY KEY,
                nombre TEXT NOT NULL UNIQUE COLLATE NOCASE,
                descripcion TEXT NOT NULL DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS libros (
                id INTEGER PRIMARY KEY,
                codigo TEXT NOT NULL UNIQUE COLLATE NOCASE,
                titulo TEXT NOT NULL,
                autor TEXT NOT NULL,
                categoria_id INTEGER NOT NULL REFERENCES categorias(id) ON DELETE RESTRICT,
                anio INTEGER CHECK (anio IS NULL OR anio BETWEEN 1000 AND 2100),
                estado TEXT NOT NULL DEFAULT 'disponible'
                    CHECK (estado IN ('disponible', 'prestado', 'reservado')),
                notas TEXT NOT NULL DEFAULT '',
                creado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE INDEX IF NOT EXISTS idx_libros_categoria ON libros(categoria_id);
        ''')
        default_categories = (
            ('Literatura', 'Novelas, relatos y otras historias para descubrir.'),
            ('Tecnología', 'Programación, redes y herramientas digitales.'),
            ('Ciencia', 'Ideas para comprender el mundo que nos rodea.'),
            ('Historia', 'Personas, lugares y acontecimientos del pasado.'),
        )
        if first_database:
            for name, description in default_categories:
                connection.execute('INSERT OR IGNORE INTO categorias(nombre, descripcion) VALUES (?, ?)', (name, description))


initialize_db()


def get_db():
    if 'db' not in g:
        g.db = connect_db()
    return g.db


@app.teardown_appcontext
def close_db(_exception):
    connection = g.pop('db', None)
    if connection is not None:
        connection.close()


def authenticated():
    return session.get('admin_user') == ADMIN_USER


def login_required(view):
    @wraps(view)
    def protected(*args, **kwargs):
        if not authenticated():
            flash('Inicia sesión para administrar la biblioteca.', 'info')
            return redirect(url_for('login'), code=303)
        return view(*args, **kwargs)
    return protected


def csrf_token():
    if '_csrf' not in session:
        session['_csrf'] = secrets.token_urlsafe(32)
    return session['_csrf']


@app.before_request
def validate_csrf():
    if request.method == 'POST' and (authenticated() or request.endpoint == 'login'):
        expected = session.get('_csrf', '')
        supplied = request.form.get('_csrf', '')
        if not expected or not secrets.compare_digest(expected.encode(), supplied.encode()):
            abort(400, 'El formulario venció. Recarga la página e inténtalo nuevamente.')


@app.after_request
def response_headers(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['Referrer-Policy'] = 'same-origin'
    response.headers['Content-Security-Policy'] = "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
    if request.endpoint != 'static':
        response.headers['Cache-Control'] = 'no-store'
    return response


@app.context_processor
def template_context():
    return {'is_admin': authenticated(), 'admin_name': ADMIN_USER, 'csrf_token': csrf_token,
            'estados': ESTADOS, 'current_year': datetime.now().year}


@app.get('/api/health')
def health():
    return jsonify(ok=True)


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        valid_user = secrets.compare_digest(username.encode(), ADMIN_USER.encode())
        valid_password = check_password_hash(ADMIN_HASH, password)
        if valid_user and valid_password:
            session.clear()
            session['admin_user'] = ADMIN_USER
            session.permanent = True
            flash('Bienvenido. Ya puedes administrar tu biblioteca.', 'success')
            return redirect(url_for('catalogo'), code=303)
        flash('El usuario o la contraseña no son correctos.', 'error')
        return render_template('login.html', username=username, section='login'), 401
    if authenticated():
        return redirect(url_for('catalogo'))
    return render_template('login.html', username='', section='login')


@app.post('/logout')
@login_required
def logout():
    session.clear()
    flash('Tu sesión se cerró correctamente.', 'success')
    return redirect(url_for('catalogo'), code=303)


@app.get('/')
def catalogo():
    query = request.args.get('q', '').strip()[:120]
    category = request.args.get('categoria', '', type=str)
    status = request.args.get('estado', '')
    clauses, parameters = [], []
    if query:
        clauses.append('(l.titulo LIKE ? OR l.autor LIKE ? OR l.codigo LIKE ?)')
        parameters.extend(['%'+query+'%'] * 3)
    if category.isdigit():
        clauses.append('l.categoria_id = ?')
        parameters.append(int(category))
    if status in ESTADOS:
        clauses.append('l.estado = ?')
        parameters.append(status)
    sql = 'SELECT l.*, c.nombre AS categoria FROM libros l JOIN categorias c ON c.id=l.categoria_id'
    if clauses:
        sql += ' WHERE ' + ' AND '.join(clauses)
    books = get_db().execute(sql+' ORDER BY l.id DESC', parameters).fetchall()
    categories = get_db().execute('SELECT * FROM categorias ORDER BY nombre').fetchall()
    stats = get_db().execute("SELECT COUNT(*) AS total, COALESCE(SUM(estado='disponible'),0) AS disponibles, COALESCE(SUM(estado='prestado'),0) AS prestados FROM libros").fetchone()
    return render_template('catalogo.html', books=books, categories=categories, stats=stats,
                           filters={'q': query, 'categoria': category, 'estado': status}, section='catalogo')


def book_or_404(book_id):
    book = get_db().execute('SELECT * FROM libros WHERE id=?', (book_id,)).fetchone()
    if book is None:
        abort(404)
    return book


def validate_book(form):
    data = {name: form.get(name, '').strip() for name in ('codigo', 'titulo', 'autor', 'categoria_id', 'anio', 'estado', 'notas')}
    data['codigo'] = data['codigo'].upper() or ('BIB-'+secrets.token_hex(3).upper())
    errors = []
    if not re.fullmatch(r'[A-Z0-9-]{3,20}', data['codigo']):
        errors.append('El código debe tener entre 3 y 20 letras, números o guiones.')
    if not 2 <= len(data['titulo']) <= 160:
        errors.append('Escribe un título de entre 2 y 160 caracteres.')
    if not 2 <= len(data['autor']) <= 100:
        errors.append('Escribe un autor de entre 2 y 100 caracteres.')
    if not data['categoria_id'].isdigit() or not get_db().execute('SELECT id FROM categorias WHERE id=?', (data['categoria_id'],)).fetchone():
        errors.append('Selecciona una categoría válida.')
    if data['anio'] and (not data['anio'].isdigit() or not 1000 <= int(data['anio']) <= min(datetime.now().year+1, 2100)):
        errors.append('Escribe un año válido o deja el campo vacío.')
    if data['estado'] not in ESTADOS:
        errors.append('Selecciona un estado válido.')
    if len(data['notas']) > 500:
        errors.append('Las notas no pueden superar los 500 caracteres.')
    return data, errors


@app.route('/libros/nuevo', methods=['GET', 'POST'])
@login_required
def nuevo_libro():
    categories = get_db().execute('SELECT * FROM categorias ORDER BY nombre').fetchall()
    book = {'codigo': '', 'titulo': '', 'autor': '', 'categoria_id': '', 'anio': '', 'estado': 'disponible', 'notas': ''}
    if request.method == 'POST':
        book, errors = validate_book(request.form)
        if not errors:
            try:
                with get_db() as connection:
                    connection.execute('INSERT INTO libros(codigo,titulo,autor,categoria_id,anio,estado,notas) VALUES (?,?,?,?,?,?,?)',
                                       (book['codigo'], book['titulo'], book['autor'], int(book['categoria_id']), int(book['anio']) if book['anio'] else None, book['estado'], book['notas']))
                flash('Libro registrado correctamente.', 'success')
                return redirect(url_for('catalogo'), code=303)
            except sqlite3.IntegrityError:
                errors.append('Ya existe un libro con ese código. Utiliza otro.')
        for error in errors:
            flash(error, 'error')
        return render_template('libro_form.html', book=book, categories=categories, editing=False, section='catalogo'), 400
    return render_template('libro_form.html', book=book, categories=categories, editing=False, section='catalogo')


@app.route('/libros/<int:book_id>/editar', methods=['GET', 'POST'])
@login_required
def editar_libro(book_id):
    book = book_or_404(book_id)
    categories = get_db().execute('SELECT * FROM categorias ORDER BY nombre').fetchall()
    if request.method == 'POST':
        book, errors = validate_book(request.form)
        if not errors:
            try:
                with get_db() as connection:
                    connection.execute('UPDATE libros SET codigo=?,titulo=?,autor=?,categoria_id=?,anio=?,estado=?,notas=? WHERE id=?',
                                       (book['codigo'], book['titulo'], book['autor'], int(book['categoria_id']), int(book['anio']) if book['anio'] else None, book['estado'], book['notas'], book_id))
                flash('Los cambios del libro se guardaron correctamente.', 'success')
                return redirect(url_for('catalogo'), code=303)
            except sqlite3.IntegrityError:
                errors.append('Ya existe otro libro con ese código.')
        for error in errors:
            flash(error, 'error')
        return render_template('libro_form.html', book=book, categories=categories, editing=True, section='catalogo'), 400
    return render_template('libro_form.html', book=book, categories=categories, editing=True, section='catalogo')


@app.post('/libros/<int:book_id>/eliminar')
@login_required
def eliminar_libro(book_id):
    book_or_404(book_id)
    with get_db() as connection:
        connection.execute('DELETE FROM libros WHERE id=?', (book_id,))
    flash('Libro eliminado correctamente.', 'success')
    return redirect(url_for('catalogo'), code=303)


@app.route('/categorias', methods=['GET', 'POST'])
@login_required
def categorias():
    if request.method == 'POST':
        name = request.form.get('nombre', '').strip()
        description = request.form.get('descripcion', '').strip()
        if not 2 <= len(name) <= 45 or len(description) > 150:
            flash('La categoría debe tener entre 2 y 45 caracteres y su descripción hasta 150.', 'error')
        else:
            try:
                with get_db() as connection:
                    connection.execute('INSERT INTO categorias(nombre,descripcion) VALUES (?,?)', (name, description))
                flash('Categoría creada correctamente.', 'success')
            except sqlite3.IntegrityError:
                flash('Ya existe una categoría con ese nombre.', 'error')
        return redirect(url_for('categorias'), code=303)
    categories = get_db().execute('SELECT c.*, COUNT(l.id) AS libros FROM categorias c LEFT JOIN libros l ON l.categoria_id=c.id GROUP BY c.id ORDER BY c.nombre').fetchall()
    return render_template('categorias.html', categories=categories, section='categorias')


@app.post('/categorias/<int:category_id>/eliminar')
@login_required
def eliminar_categoria(category_id):
    if not get_db().execute('SELECT id FROM categorias WHERE id=?', (category_id,)).fetchone():
        abort(404)
    try:
        with get_db() as connection:
            connection.execute('DELETE FROM categorias WHERE id=?', (category_id,))
        flash('Categoría eliminada correctamente.', 'success')
    except sqlite3.IntegrityError:
        flash('La categoría tiene libros asociados. Reasigna esos libros antes de eliminarla.', 'error')
    return redirect(url_for('categorias'), code=303)


@app.errorhandler(400)
def bad_request(error):
    return render_template('error.html', title='Revisa el formulario', message=error.description, status=400), 400


@app.errorhandler(404)
def not_found(_error):
    return render_template('error.html', title='No encontramos esa página', message='El enlace no existe o el registro ya fue eliminado.', status=404), 404


@app.errorhandler(sqlite3.Error)
def database_error(error):
    app.logger.exception('No fue posible acceder a SQLite: %s', error)
    return render_template('error.html', title='Una pausa en la biblioteca', message='No fue posible acceder a los datos. Inténtalo nuevamente más tarde.', status=503), 503


@app.cli.command('seed-demo')
def seed_demo():
    """Añadir datos ficticios de demostración, sin duplicarlos."""
    demo = [
        ('DEMO-001','Introducción al desarrollo web','Ana Torres','Tecnología',2024,'disponible'),
        ('DEMO-002','Historias de la costa','Mateo Rivas','Literatura',2023,'prestado'),
        ('DEMO-003','El universo en preguntas','Lucía Vega','Ciencia',2025,'disponible'),
        ('DEMO-004','Memoria de una ciudad','Diego Mora','Historia',2022,'reservado'),
        ('DEMO-005','Redes que nos conectan','Carla Ruiz','Tecnología',2026,'disponible'),
        ('DEMO-006','Un viaje entre páginas','Sofía León','Literatura',2024,'disponible'),
    ]
    with get_db() as connection:
        for code, title, author, category, year, status in demo:
            category_id = connection.execute('SELECT id FROM categorias WHERE nombre=?', (category,)).fetchone()['id']
            connection.execute('INSERT OR IGNORE INTO libros(codigo,titulo,autor,categoria_id,anio,estado,notas) VALUES (?,?,?,?,?,?,?)',
                               (code,title,author,category_id,year,status,'Registro ficticio de demostración.'))
    print('Datos ficticios de demostración preparados.')


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', '5000')), debug=False)
